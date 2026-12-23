"""Deney koşucusu (Proje Planı, Bölüm 5 ve 9.2).

3 senaryo (S1 ani engel, S2 araç takibi, S3 yavaş araç) x öğrenme kapalı/açık x 50 tohum.
Öğrenme açıkken aynı ajan 50 bölümü art arda sürer; öğrenilen chunk'lar bölümler
arasında korunur (H2: tekrarlarda karar başına döngü sayısı azalır mı?).

  python run_experiments.py                       # tam deney (yaklaşık 25 dk)
  python run_experiments.py --seeds 5             # hızlı deneme
  python run_experiments.py --scenarios follow --learning on
Sonra:  python analysis/summarize.py results/experiments
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agents.soar.soar_agent import SoarDriverAgent  # noqa: E402
from env.scenarios import make_env  # noqa: E402
from run_soar import RESULTS_DIR, run_episode  # noqa: E402

TARGET_SPEED = 25.0   # m/s (90 km/h)
START_SPEED = 15.0
DURATION = 30.0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--scenarios", nargs="+", default=["obstacle", "follow", "slowlead"])
    p.add_argument("--learning", nargs="+", choices=["off", "on"], default=["off", "on"])
    p.add_argument("--seeds", type=int, default=50, help="tohum sayısı (0..N-1)")
    p.add_argument("--no-delay", action="store_true",
                   help="kontrol koşusu: model süresi sürüşe yansıtılmaz")
    p.add_argument("--out", default=None)
    args = p.parse_args()
    args.out = args.out or os.path.join(
        RESULTS_DIR, "experiments_no_delay" if args.no_delay else "experiments")
    os.makedirs(args.out, exist_ok=True)

    for scenario in args.scenarios:
        for learning in args.learning:
            tag = f"{scenario}_learn-{learning}"
            env = make_env(scenario, duration=DURATION)
            agent = SoarDriverAgent(learning=learning == "on")
            rows = []
            t0 = time.time()
            with open(os.path.join(args.out, f"{tag}.jsonl"), "w", encoding="utf-8") as log:
                for seed in range(args.seeds):
                    ep = run_episode(env, agent, seed, TARGET_SPEED, scenario, log,
                                     start_speed=START_SPEED, use_delay=not args.no_delay)
                    ep["episode_index"] = seed
                    rows.append(ep)
                    print(f"[{tag}] seed={seed:2d} {'ÇARPIŞMA' if ep['crashed'] else 'güvenli'} "
                          f"döngü/çatışma={ep['cycles_per_conflict']} chunk={ep['chunks_total']}",
                          flush=True)
            with open(os.path.join(args.out, f"{tag}_learned_rules.soar"), "w",
                      encoding="utf-8") as f:
                f.write(agent.learned_rules() or "# öğrenilen kural yok\n")
            env.close()
            agent.close()
            with open(os.path.join(args.out, f"{tag}.csv"), "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                w.writeheader()
                for r in rows:
                    w.writerow({**r, "rules": json.dumps(r["rules"])})
            print(f"[{tag}] bitti, {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
