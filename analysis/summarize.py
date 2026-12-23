"""Deney sonuçlarını özetler (Proje Planı, Tablo 7 ve H2).

  python analysis/summarize.py results/experiments

Çıktılar (aynı klasöre):
  summary.md          senaryo x öğrenme tablosu (ortalama ± std), başarı kriterleri, Wilcoxon testleri
  h2_cycles.png       H2: çatışmalı kararlarda karar başına döngü, ilk 20 çatışma (öğrenme açık/kapalı)
"""
from __future__ import annotations

import csv
import glob
import json
import math
import os
import sys

SCEN_NAMES = {"obstacle": "S1 Ani engel", "follow": "S2 Araç takibi", "slowlead": "S3 Yavaş araç"}
TARGET_SPEED = 25.0


def load(folder):
    data = {}
    for path in sorted(glob.glob(os.path.join(folder, "*_learn-*.csv"))):
        name = os.path.basename(path)[:-4]
        scenario, learning = name.split("_learn-")
        with open(path, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        data[(scenario, learning)] = rows
    return data


def col(rows, key):
    out = []
    for r in rows:
        v = r.get(key)
        if v in (None, "", "None"):
            out.append(None)
        elif v in ("True", "False"):
            out.append(v == "True")
        else:
            out.append(float(v))
    return out


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else float("nan")


def std(xs):
    xs = [x for x in xs if x is not None]
    if len(xs) < 2:
        return 0.0
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def ms(xs, fmt="{:.2f}"):
    xs = [x for x in xs if x is not None]
    if not xs:
        return "-"
    return f"{fmt.format(mean(xs))} ± {fmt.format(std(xs))}"


def wilcoxon(a, b):
    """Eşleştirilmiş Wilcoxon işaretli sıra testi (normal yaklaşım, iki yönlü). (n, W, p)"""
    d = [x - y for x, y in zip(a, b) if x is not None and y is not None and x != y]
    n = len(d)
    if n < 6:
        return n, float("nan"), float("nan")
    order = sorted(range(n), key=lambda i: abs(d[i]))
    ranks = [0.0] * n
    i = 0
    while i < n:  # eşit değerlere ortalama sıra
        j = i
        while j + 1 < n and abs(d[order[j + 1]]) == abs(d[order[i]]):
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    w_plus = sum(r for r, x in zip(ranks, d) if x > 0)
    mu = n * (n + 1) / 4
    sigma = math.sqrt(n * (n + 1) * (2 * n + 1) / 24)
    z = (w_plus - mu) / sigma
    p = math.erfc(abs(z) / math.sqrt(2))
    return n, w_plus, p


def mcnemar(a, b):
    """Eşleştirilmiş çarpışma sonuçları için kesin McNemar testi. (yalnız a, yalnız b, p)"""
    x = sum(1 for p, q in zip(a, b) if p and not q)
    y = sum(1 for p, q in zip(a, b) if q and not p)
    n = x + y
    p = min(1.0, 2 * sum(math.comb(n, k) for k in range(min(x, y) + 1)) / 2 ** n) if n else 1.0
    return x, y, p


METRICS = [
    ("Çarpışma oranı", "crashed", "rate"),
    ("Min. TTC (s)", "min_ttc", "{:.2f}"),
    ("Ort. takip süresi (s)", "mean_headway", "{:.2f}"),
    ("Ort. hız (m/s)", "mean_speed", "{:.1f}"),
    ("Hız dalgalanması, std (m/s)", "speed_std", "{:.2f}"),
    ("Şerit değişimi", "lane_changes", "{:.2f}"),
    ("Kabul edilen boşluk (m)", "mean_accepted_gap", "{:.1f}"),
    ("Tepki süresi (s)", "reaction_time", "{:.2f}"),
    ("Döngü / karar", "cycles_per_decision", "{:.3f}"),
    ("Döngü / çatışmalı karar", "cycles_per_conflict", "{:.2f}"),
    ("Model süresi / karar (ms)", "model_ms_per_decision", "{:.1f}"),
    ("Wall-clock / karar (ms)", "wall_ms_per_decision", "{:.2f}"),
]


def summary_md(data):
    lines = ["# SOAR deney sonuçları", "",
             f"Hedef hız {TARGET_SPEED:.0f} m/s, başlangıç 15 m/s, bölüm 30 s, "
             "her koşul için aynı tohumlar (0..N-1). Değerler ortalama ± std.", ""]
    scenarios = [s for s in SCEN_NAMES if any(k[0] == s for k in data)]
    for sc in scenarios:
        off, on = data.get((sc, "off")), data.get((sc, "on"))
        lines += [f"## {SCEN_NAMES[sc]}", "",
                  f"| Metrik | Öğrenme kapalı (n={len(off) if off else 0}) "
                  f"| Öğrenme açık (n={len(on) if on else 0}) |", "|---|---|---|"]
        for label, key, fmt in METRICS:
            cells = []
            for rows in (off, on):
                if not rows:
                    cells.append("-")
                elif fmt == "rate":
                    c = col(rows, key)
                    cells.append(f"{sum(c)}/{len(c)} (%{100 * sum(c) / len(c):.0f})")
                else:
                    cells.append(ms(col(rows, key), fmt))
            lines.append(f"| {label} | {cells[0]} | {cells[1]} |")
        if on:
            lines.append(f"| Öğrenilen chunk sayısı | 0 | {int(col(on, 'chunks_total')[-1])} |")
        lines.append("")
        if off and on:
            lines += ["Eşleştirilmiş Wilcoxon (aynı tohum, kapalı vs açık):", ""]
            x, y, p = mcnemar(col(off, "crashed"), col(on, "crashed"))
            lines.append(f"- Çarpışma (kesin McNemar): yalnız kapalıyken {x}, yalnız açıkken {y}, p={p:.3g}")
            for label, key in [("Döngü / çatışmalı karar", "cycles_per_conflict"),
                               ("Min. TTC", "min_ttc"), ("Tepki süresi", "reaction_time"),
                               ("Ort. hız", "mean_speed"), ("Şerit değişimi", "lane_changes")]:
                n, w, p = wilcoxon(col(off, key), col(on, key))
                lines.append(f"- {label}: n={n}, W+={w:.0f}, p={p:.3g}" if n >= 6
                             else f"- {label}: fark eden çift sayısı yetersiz (n={n})")
            lines.append("")

    # Önceden tanımlı başarı kriterleri (Tablo 7)
    lines += ["## Başarı kriterleri (Proje Planı, Tablo 7)", "",
              "| Kriter | Koşul | Sonuç | Durum |", "|---|---|---|---|"]
    for sc in scenarios:
        for lr in ("off", "on"):
            rows = data.get((sc, lr))
            if not rows:
                continue
            cond = f"{SCEN_NAMES[sc]}, öğrenme {'açık' if lr == 'on' else 'kapalı'}"
            crash = col(rows, "crashed")
            rate = sum(crash) / len(crash)
            if sc in ("follow", "slowlead"):
                lines.append(f"| Çarpışma ≤ %5 | {cond} | %{100 * rate:.0f} | "
                             f"{'✓' if rate <= 0.05 else '✗'} |")
            if sc in ("obstacle", "follow"):
                ttc = [x for x in col(rows, "min_ttc") if x is not None]
                share = sum(1 for x in ttc if x >= 1.0) / len(ttc) if ttc else float("nan")
                lines.append(f"| Min. TTC ≥ 1 s | {cond} | bölümlerin %{100 * share:.0f}'inde | "
                             f"{'✓' if share == 1 else '✗'} |")
            if sc == "follow":
                hw = mean(col(rows, "mean_headway"))
                lines.append(f"| Ort. takip ≥ 1.5 s | {cond} | {hw:.2f} s | {'✓' if hw >= 1.5 else '✗'} |")
            if sc in ("follow", "slowlead"):
                sp = mean(col(rows, "mean_speed"))
                lines.append(f"| Ort. hız ≥ hedefin %80'i | {cond} | %{100 * sp / TARGET_SPEED:.0f} | "
                             f"{'✓' if sp >= 0.8 * TARGET_SPEED else '✗'} |")
    lines += ["", "H2 (chunking ile karar başına döngü azalır) için `h2_cycles.png` grafiğine bakın."]
    return "\n".join(lines) + "\n"


def conflict_sequence(folder, scenario, learning, limit=20):
    """Koşudaki ilk `limit` çatışmalı kararın (birden çok aday) döngü sayıları, sırayla."""
    out = []
    with open(os.path.join(folder, f"{scenario}_learn-{learning}.jsonl"), encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if sum(x.startswith("aday:") for x in r["trace"]) > 1:
                out.append(r["cycles"])
                if len(out) == limit:
                    break
    return out


def plot_h2(data, folder, path):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib yok, grafik atlandı")
        return
    scenarios = [s for s in SCEN_NAMES if (s, "off") in data and (s, "on") in data]
    fig, axes = plt.subplots(1, len(scenarios), figsize=(3.8 * len(scenarios), 3.6),
                             sharey=True, squeeze=False)
    colors = {"off": "#f47230", "on": "#257de0"}
    labels = {"off": "Öğrenme kapalı", "on": "Öğrenme açık"}
    for ax, sc in zip(axes[0], scenarios):
        for lr in ("off", "on"):
            y = conflict_sequence(folder, sc, lr)
            ax.plot(range(1, len(y) + 1), y, color=colors[lr], lw=2, marker="o", ms=5,
                    markeredgecolor="white", markeredgewidth=0.8, label=labels[lr])
        ax.set_title(SCEN_NAMES[sc], fontsize=11)
        ax.set_xlabel("Çatışmalı karar sırası")
        ax.set_xticks([1, 5, 10, 15, 20])
        ax.grid(axis="y", color="#e5e5e5", lw=0.8)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0][0].set_ylabel("Karar döngüsü sayısı")
    axes[0][0].set_ylim(0, None)
    handles, names = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, names, loc="upper center", bbox_to_anchor=(0.5, 0.93), ncol=2,
               frameon=False, fontsize=9)
    fig.suptitle("Chunking, ilk çatışmadan sonra kararı tek döngüye indiriyor", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(path, dpi=150)
    print("Grafik:", path)


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "experiments")
    data = load(folder)
    if not data:
        sys.exit(f"{folder} içinde *_learn-*.csv bulunamadı")
    md = summary_md(data)
    with open(os.path.join(folder, "summary.md"), "w", encoding="utf-8") as f:
        f.write(md)
    print(md)
    plot_h2(data, folder, os.path.join(folder, "h2_cycles.png"))


if __name__ == "__main__":
    main()
