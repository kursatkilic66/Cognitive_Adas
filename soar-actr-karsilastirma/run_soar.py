"""SOAR ajanını highway-env'de farklı hızlarda koşturur (Proje Planı, Bölüm 6.3).

Örnekler:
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
from agents.soar.soar_agent import SoarDriverAgent  # noqa: E402
from env.adapter import INF, adapter  # noqa: E402
from env.scenarios import POLICY_FREQ, ObstacleInjector, make_env, reset_env  # noqa: E402

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
AVOID_ACTIONS = {"SLOWER", "LANE_LEFT", "LANE_RIGHT"}


def run_episode(env, agent, seed, target_speed, scenario, log, verbose=False, use_delay=True,
                start_speed=None, realtime=False):
    reset_env(env, seed, target_speed if start_speed is None else start_speed)
    agent.reset(seed)
    injector = ObstacleInjector(seed) if scenario == "obstacle" else None

    done = truncated = False
    t = 0.0
    prev_action = "IDLE"
    speeds, ttcs, headways, cycles, wall = [], [], [], [], []
    rules = Counter()
    lane_changes = 0
    reaction_time = None
    info = {"crashed": False}

    while not (done or truncated):
        if injector and injector.maybe_spawn(env, t) and verbose:
            print(f"  !!! t={t:.1f}s ENGEL ortaya çıktı ({injector.distance:.0f} m önde)")

        obs = adapter(env, target_speed)
        t0 = time.perf_counter()
        action, t_model, trace = agent.decide(obs)
        wall.append((time.perf_counter() - t0) * 1000)

        # Model süresi kadar eski eylem sürer (gecikme uygulayıcı)
        delay_steps = round(t_model * POLICY_FREQ) if use_delay else 0
        for _ in range(delay_steps):
            if done or truncated:
                break
            _, _, done, truncated, info = env.step(ACTIONS[prev_action])
            t += 1 / POLICY_FREQ
        if done or truncated:
            break
        t_step = time.perf_counter()
        _, _, done, truncated, info = env.step(ACTIONS[action])
        t += 1 / POLICY_FREQ
        if realtime:  # pencerede gerçek zamanlı izlemek için adımı 1/POLICY_FREQ s'ye uzat
            time.sleep(max(0.0, 1 / POLICY_FREQ - (time.perf_counter() - t_step)))

        rule = trace[0].split("->")[0]
        rules[rule] += 1
        speeds.append(obs["ego_speed"])
        if obs["ttc_front"] < INF:
            ttcs.append(obs["ttc_front"])
        if obs["headway"] < INF:
            headways.append(obs["headway"])
        cycles.append(t_model / 0.05)
        if action in ("LANE_LEFT", "LANE_RIGHT"):
            lane_changes += 1
        if injector and injector.spawned and reaction_time is None and action in AVOID_ACTIONS \
                and obs["obstacle_ahead"]:
            reaction_time = t - injector.t_seen
        if verbose:
            print(f"t={t:5.1f}s hız={obs['ego_speed']:5.1f} şerit={obs['lane']} "
                  f"ön={obs['front_distance']:6.1f}m ttc={obs['ttc_front']:6.1f} "
                  f"L={'boş' if obs['left_lane_free'] else 'dolu'} R={'boş' if obs['right_lane_free'] else 'dolu'} "
                  f"-> {action:10s} [{', '.join(trace)}]")
        log.write(json.dumps({"seed": seed, "target_speed": target_speed, "t": round(t, 2),
                              "obs": obs, "action": action, "t_model": t_model,
                              "trace": trace, "crashed": bool(info["crashed"])}) + "\n")

    ep = {
        "scenario": scenario, "target_speed": target_speed, "seed": seed,
        "crashed": bool(info["crashed"]),
        "duration_s": round(t, 1),
        "mean_speed": round(sum(speeds) / max(len(speeds), 1), 2),
        "min_ttc": round(min(ttcs), 2) if ttcs else None,
        "mean_headway": round(sum(headways) / len(headways), 2) if headways else None,
        "lane_changes": lane_changes,
        "reaction_time": round(reaction_time, 2) if reaction_time is not None else None,
        "cycles_per_decision": round(sum(cycles) / max(len(cycles), 1), 2),
        "wall_ms_per_decision": round(sum(wall) / max(len(wall), 1), 3),
        "rules": dict(rules),
    }
    return ep


def main():
    p = argparse.ArgumentParser(description="SOAR sürüş ajanı")
    p.add_argument("--scenario", choices=["highway", "obstacle"], default="highway")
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
    log_path = os.path.join(RESULTS_DIR, f"soar_{args.scenario}_{stamp}.jsonl")
    csv_path = os.path.join(RESULTS_DIR, f"soar_{args.scenario}_{stamp}_summary.csv")

    env = make_env(args.scenario, render=args.render, traffic=args.traffic, duration=args.duration)
    agent = SoarDriverAgent(watch=args.watch, debugger=args.debugger)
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
                      f"tepki={ep['reaction_time']} kurallar={ep['rules']}")
    env.close()
    agent.close()

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(episodes[0].keys()))
        w.writeheader()
        for ep in episodes:
            w.writerow({**ep, "rules": json.dumps(ep["rules"])})

    print("\n=== Hıza göre özet ===")
    print(f"{'hedef hız':>10} {'bölüm':>6} {'çarpışma':>9} {'ort.hız':>8} {'min.TTC':>8} "
          f"{'şerit.değ':>9} {'tepki(s)':>9}")
    for speed in args.speeds:
        eps = [e for e in episodes if e["target_speed"] == speed]
        crash = sum(e["crashed"] for e in eps)
        mspeed = sum(e["mean_speed"] for e in eps) / len(eps)
        ttcs = [e["min_ttc"] for e in eps if e["min_ttc"] is not None]
        lcs = sum(e["lane_changes"] for e in eps) / len(eps)
        rts = [e["reaction_time"] for e in eps if e["reaction_time"] is not None]
        print(f"{speed:>10.0f} {len(eps):>6} {crash:>4}/{len(eps):<4} {mspeed:>8.1f} "
              f"{(min(ttcs) if ttcs else float('nan')):>8.2f} {lcs:>9.1f} "
              f"{(sum(rts) / len(rts) if rts else float('nan')):>9.2f}")
    print(f"\nAyrıntılı log: {log_path}\nÖzet CSV:      {csv_path}")


if __name__ == "__main__":
    main()
