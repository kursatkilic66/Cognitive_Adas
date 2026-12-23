"""SOAR ajanını highway-env'de farklı hızlarda koşturur (Proje Planı, Bölüm 6.3).

Örnekler:
  python run_soar.py --scenario follow --learning on --episodes 50   # S2, öğrenme açık, 50 tohum
  python run_soar.py --render                          # 15 m/s ile başla, 25 m/s'ye çık, 30 s izle
  python run_soar.py --render --start-speed 10 --duration 60   # daha yavaş başla, 60 s sürsün
  python run_soar.py --render --scenario obstacle      # S1 ani engel
  python run_soar.py --speeds 15 20 25 30 35 --episodes 10        # hız deneyi (görüntüsüz)
  python run_soar.py --render --verbose --speeds 30    # her adımda kararı ve kuralı yazdır
  python run_soar.py --traffic light --speeds 20 30 40 --episodes 5   # seyrek trafikte hız
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agents.base import ACTIONS  # noqa: E402
from agents.soar.soar_agent import CYCLE_TIME, PROFILES, SoarDriverAgent  # noqa: E402
from env.adapter import INF, adapter  # noqa: E402
from env.scenarios import (DECISION_FRAMES, FRAME_DT, make_env, make_event,  # noqa: E402
                           reset_env)

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
AVOID_ACTIONS = {"SLOWER", "LANE_LEFT", "LANE_RIGHT"}
SCENARIO_CHOICES = ["highway", "obstacle", "follow", "slowlead"]


def _mean(xs):
    return sum(xs) / len(xs) if xs else None


def _std(xs):
    if len(xs) < 2:
        return 0.0
    m = _mean(xs)
    return (sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5


def run_episode(env, agent, seed, target_speed, scenario, log, verbose=False, use_delay=True,
                start_speed=None, realtime=False):
    """Bir bölüm koşturur.

    Zamanlama (ortak koşturucu, ACT-R ajanı da aynısını kullanır):
      - Simülasyon 50 ms'lik karelerle ilerler; ajan her DECISION_FRAMES karede (0.2 s) bir karar verir.
      - Gecikme uygulayıcı: kararın model süresi t_model ise eylem round(t_model / 50 ms) kare
        SONRA uygulanır. O zamana kadar araç önceki eylemin hedefini (hız/şerit) korur.
        Böylece 1 döngülük (50 ms) farklar bile sürüşe yansır.
      - Karar döngüsü SERİDİR: ajan bir kararı uygulamadan yenisine başlamaz. Karar 200 ms'yi
        aşarsa sıradaki karar, eylem uygulandıktan sonraki ilk 0.2 s'lik ana kayar.
    """
    reset_env(env, seed, target_speed if start_speed is None else start_speed)
    agent.reset(seed)
    event = make_event(scenario, seed)

    done = truncated = False
    frame = 0
    t = 0.0
    pending = None        # (uygulanacağı kare, eylem); aynı anda en çok bir karar
    next_decision = 0
    speeds, ttcs, headways, cycles, model_ms, wall = [], [], [], [], [], []
    rules = Counter()
    lane_change_cmds = 0
    lane_changes = 0
    accepted_gaps = []
    prev_lane = None
    reaction_time = None
    deliberations = 0
    conflict_cycles = []  # birden çok adayın önerildiği (çatışmalı) kararların döngü sayısı
    n_decisions = 0
    info = {"crashed": False}

    while not (done or truncated):
        if event.maybe_trigger(env, t) and verbose:
            print(f"  !!! t={t:.2f}s {event.describe()}")

        if frame >= next_decision:
            obs = adapter(env, target_speed)
            t0 = time.perf_counter()
            action, t_model, trace = agent.decide(obs)
            wall.append((time.perf_counter() - t0) * 1000)
            n_cycles = round(t_model / CYCLE_TIME)
            delay_frames = n_cycles if use_delay else 0
            apply_frame = frame + delay_frames
            pending = (apply_frame, action)
            # eylemin uygulandığı kareden sonraki ilk karar anı
            next_decision = (apply_frame // DECISION_FRAMES + 1) * DECISION_FRAMES
            n_decisions += 1

            rules[trace[0].split("->")[0]] += 1
            speeds.append(obs["ego_speed"])
            if obs["ttc_front"] < INF:
                ttcs.append(obs["ttc_front"])
            if obs["headway"] < INF:
                headways.append(obs["headway"])
            cycles.append(n_cycles)
            model_ms.append(t_model * 1000)
            if n_cycles > 1:
                deliberations += 1
            if sum(1 for x in trace if x.startswith("aday:")) > 1:
                conflict_cycles.append(n_cycles)
            if action in ("LANE_LEFT", "LANE_RIGHT"):
                lane_change_cmds += 1
                accepted_gaps.append(obs["left_gap"] if action == "LANE_LEFT" else obs["right_gap"])
            if event.t_event is not None and reaction_time is None and t >= event.t_event \
                    and action in AVOID_ACTIONS and not trace[0].startswith("K8") \
                    and (scenario != "obstacle" or obs["obstacle_ahead"]):
                # eylemin fiilen uygulandığı an (gecikme dahil)
                reaction_time = t + delay_frames * FRAME_DT - event.t_event
            if prev_lane is not None and obs["lane"] != prev_lane:
                lane_changes += 1
            prev_lane = obs["lane"]
            if verbose:
                print(f"t={t:5.1f}s hız={obs['ego_speed']:5.1f} şerit={obs['lane']} "
                      f"ön={obs['front_distance']:6.1f}m ttc={obs['ttc_front']:6.1f} "
                      f"L={'boş' if obs['left_lane_free'] else 'dolu'} "
                      f"R={'boş' if obs['right_lane_free'] else 'dolu'} "
                      f"-> {action:10s} {n_cycles} döngü [{', '.join(trace)}]"
                      f"{'  <<< IMPASSE' if n_cycles > 1 else ''}")
            log.write(json.dumps({"scenario": scenario, "seed": seed, "target_speed": target_speed,
                                  "t": round(t, 2), "obs": obs, "action": action,
                                  "t_model": round(t_model, 3), "cycles": n_cycles,
                                  "trace": trace}) + "\n")

        # Bu karede uygulanacak eylem var mı? Yoksa IDLE (mevcut hedefi koru).
        frame_action = "IDLE"
        if pending is not None and frame >= pending[0]:
            frame_action, pending = pending[1], None

        t_frame = time.perf_counter()
        _, _, done, truncated, info = env.step(ACTIONS[frame_action])
        frame += 1
        t += FRAME_DT
        if realtime:
            time.sleep(max(0.0, FRAME_DT - (time.perf_counter() - t_frame)))

    ep = {
        "scenario": scenario, "target_speed": target_speed, "seed": seed,
        "learning": getattr(agent, "learning", None),
        "crashed": bool(info["crashed"]),
        "duration_s": round(t, 2),
        "mean_speed": round(_mean(speeds), 2),
        "speed_std": round(_std(speeds), 2),
        "min_ttc": round(min(ttcs), 2) if ttcs else None,
        "mean_headway": round(_mean(headways), 2) if headways else None,
        "lane_changes": lane_changes,
        "lane_change_commands": lane_change_cmds,
        "mean_accepted_gap": round(_mean(accepted_gaps), 2) if accepted_gaps else None,
        "reaction_time": round(reaction_time, 2) if reaction_time is not None else None,
        "decisions": n_decisions,
        "cycles_per_decision": round(_mean(cycles), 3) if cycles else None,
        "max_cycles": max(cycles) if cycles else None,
        "deliberations": deliberations,
        "conflict_decisions": len(conflict_cycles),
        "cycles_per_conflict": round(_mean(conflict_cycles), 3) if conflict_cycles else None,
        "model_ms_per_decision": round(_mean(model_ms), 1) if model_ms else None,
        "chunks_total": agent.chunk_count() if hasattr(agent, "chunk_count") else None,
        "wall_ms_per_decision": round(_mean(wall), 3),
        "rules": dict(rules),
    }
    return ep


def print_summary(episodes, speeds):
    print(f"\n{'hedef hız':>10} {'bölüm':>6} {'çarpışma':>9} {'ort.hız':>8} {'min.TTC':>8} "
          f"{'şerit.değ':>9} {'tepki(s)':>9} {'döngü/karar':>12} {'chunk':>6}")
    for speed in speeds:
        eps = [e for e in episodes if e["target_speed"] == speed]
        crash = sum(e["crashed"] for e in eps)
        ttcs = [e["min_ttc"] for e in eps if e["min_ttc"] is not None]
        rts = [e["reaction_time"] for e in eps if e["reaction_time"] is not None]
        cyc = [e["cycles_per_decision"] for e in eps if e["cycles_per_decision"] is not None]
        print(f"{speed:>10.0f} {len(eps):>6} {crash:>4}/{len(eps):<4} "
              f"{_mean([e['mean_speed'] for e in eps]):>8.1f} "
              f"{(min(ttcs) if ttcs else float('nan')):>8.2f} "
              f"{_mean([e['lane_changes'] for e in eps]):>9.1f} "
              f"{(_mean(rts) if rts else float('nan')):>9.2f} "
              f"{(_mean(cyc) if cyc else float('nan')):>12.2f} {eps[-1]['chunks_total']:>6}")


def main():
    p = argparse.ArgumentParser(description="SOAR sürüş ajanı")
    p.add_argument("--scenario", choices=SCENARIO_CHOICES, default="highway",
                   help="highway | obstacle (S1) | follow (S2) | slowlead (S3)")
    p.add_argument("--learning", choices=["on", "off"], default="off",
                   help="SOAR chunking (öğrenme) açık/kapalı")
    p.add_argument("--profile", choices=list(PROFILES), default="normal",
                   help="close: yakın takip, risky: çok yakın takip ve geç fren (gösterim için, deneylerde kullanılmaz)")
    p.add_argument("--speeds", type=float, nargs="+", default=[25.0], help="hedef hızlar (m/s)")
    p.add_argument("--episodes", type=int, default=1, help="her hız için bölüm sayısı")
    p.add_argument("--seed", type=int, default=0, help="ilk tohum (seed)")
    p.add_argument("--traffic", choices=["light", "normal", "dense"], default=None,
                   help="trafik yoğunluğu (varsayılan: senaryonun kendi ayarı)")
    p.add_argument("--start-speed", type=float, default=15.0,
                   help="ego aracın başlangıç hızı (m/s); kurallar onu hedef hıza getirir")
    p.add_argument("--duration", type=float, default=30.0, help="bölüm süresi (simülasyon saniyesi)")
    p.add_argument("--render", action="store_true", help="pencerede göster (gerçek zamanlı)")
    p.add_argument("--fast", action="store_true", help="--render ile birlikte: beklemeden, hızlı oynat")
    p.add_argument("--verbose", action="store_true", help="her kararı yazdır")
    p.add_argument("--watch", type=int, default=0, help="Soar iz seviyesi (0-5)")
    p.add_argument("--no-delay", action="store_true", help="model süresi gecikmesini kapat")
    p.add_argument("--debugger", action="store_true", help="Soar Java Debugger'ı aç")
    args = p.parse_args()

    os.makedirs(RESULTS_DIR, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    tag = f"soar_{args.scenario}_learn-{args.learning}_{stamp}"
    log_path = os.path.join(RESULTS_DIR, f"{tag}.jsonl")
    csv_path = os.path.join(RESULTS_DIR, f"{tag}_summary.csv")

    env = make_env(args.scenario, render=args.render, traffic=args.traffic, duration=args.duration)
    agent = SoarDriverAgent(watch=args.watch, debugger=args.debugger,
                            learning=args.learning == "on", profile=args.profile)
    episodes = []
    with open(log_path, "w", encoding="utf-8") as log:
        for speed in args.speeds:
            for i in range(args.episodes):
                seed = args.seed + i
                ep = run_episode(env, agent, seed, speed, args.scenario, log,
                                 verbose=args.verbose, use_delay=not args.no_delay,
                                 start_speed=args.start_speed,
                                 realtime=args.render and not args.fast)
                episodes.append(ep)
                print(f"[{args.scenario}] hız={speed:4.0f} m/s seed={seed:3d} "
                      f"{'ÇARPIŞMA' if ep['crashed'] else 'güvenli '} "
                      f"süre={ep['duration_s']:5.1f}s ort.hız={ep['mean_speed']:5.1f} "
                      f"min.TTC={ep['min_ttc']} şerit.değ={ep['lane_changes']} "
                      f"tepki={ep['reaction_time']} döngü/karar={ep['cycles_per_decision']} "
                      f"chunk={ep['chunks_total']} impasse={ep['deliberations']}/{ep['decisions']} karar "
                      f"kurallar={ep['rules']}")
    env.close()
    agent.close()

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(episodes[0].keys()))
        w.writeheader()
        for ep in episodes:
            w.writerow({**ep, "rules": json.dumps(ep["rules"])})

    print("\n=== Hıza göre özet ===")
    print_summary(episodes, args.speeds)
    print(f"\nAyrıntılı log: {log_path}\nÖzet CSV:      {csv_path}")


if __name__ == "__main__":
    main()
