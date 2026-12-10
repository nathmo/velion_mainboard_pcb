"""Figures for the three-method LCA comparison (reads results.json + mc.npy)."""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "figures")
os.makedirs(OUT, exist_ok=True)
R = json.load(open(os.path.join(HERE, "data", "results.json")))
MC = np.load(os.path.join(HERE, "data", "mc.npy"))

# tokens (reference palette, light)
SURF, TXT, TXT2, GRID = "#ffffff", "#191919", "#666666", "#e7e7e7"
GROUPS = ["ICs", "Bare PCB + assembly", "Discrete semis", "Passives", "Power modules", "Connectors"]
GCOL = dict(zip(GROUPS, ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]))
METHODS = ["A", "B", "C"]
MNAME = {"A": "A  Naive: mass × populated-board factor",
         "B": "B  Area-based: board area + package area",
         "C": "C  Detailed: per-chip die area × process"}
MSHORT = {"A": "A  naive (mass)", "B": "B  area-based", "C": "C  detailed (per chip)"}
MCOL = {"A": "#b0b0b0", "B": "#6f6f6f", "C": "#257de0"}   # emphasis: detailed method in blue

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": TXT,
    "axes.edgecolor": GRID, "axes.labelcolor": TXT2, "xtick.color": TXT2, "ytick.color": TXT,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False,
    "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
})

def hgrid(ax):
    ax.xaxis.grid(True, color=GRID, linewidth=1)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)

def title(fig, t, sub):
    fig.text(0.012, 0.975, t, fontsize=13, fontweight="bold", va="top", color=TXT)
    fig.text(0.012, 0.915, sub, fontsize=9.5, va="top", color=TXT2)

def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=160)
    plt.close(fig)

# ---------------------------------------------------------------- fig 1
fig, ax = plt.subplots(figsize=(10, 4.2))
fig.subplots_adjust(left=0.34, right=0.97, top=0.74, bottom=0.14)
H = 0.5
for y, M in enumerate(reversed(METHODS)):
    left = 0
    for g in GROUPS:
        v = R["central"][M]["groups"].get(g, 0)
        ax.barh(y, v, left=left, height=H, color=GCOL[g], edgecolor=SURF, linewidth=2)
        left += v
    ax.text(left + 0.3, y, f"{left:.1f}", va="center", fontsize=10.5, fontweight="bold", color=TXT)
ax.set_yticks(range(3), [MNAME[M] for M in reversed(METHODS)])
ax.set_xlabel("kg CO₂e per board (cradle-to-gate, central values)")
ax.set_xlim(0, 26)
hgrid(ax)
handles = [plt.Rectangle((0, 0), 1, 1, color=GCOL[g]) for g in GROUPS]
fig.legend(handles, GROUPS, ncol=6, loc="upper left", bbox_to_anchor=(0.12, 0.86), frameon=False, fontsize=9,
           handlelength=1, columnspacing=1.2)
title(fig, "The more detailed the model, the smaller and better-placed the footprint",
      "VELION main board, 4-layer FR-4, 170 × 120 mm, 591 fitted parts. Method A splits its total by mass share.")
save(fig, "fig1_methods_breakdown.png")

# ---------------------------------------------------------------- fig 2
mass = R["mass_by_group"]; mt = sum(mass.values())
imp = R["central"]["C"]["groups"]; it = sum(imp.values())
fig, ax = plt.subplots(figsize=(10, 3.4))
fig.subplots_adjust(left=0.20, right=0.97, top=0.66, bottom=0.16)
rows = [("Share of mass\n(146.6 g)", {g: mass.get(g, 0) / mt for g in GROUPS}),
        ("Share of CO₂e\n(method C, 9.6 kg)", {g: imp.get(g, 0) / it for g in GROUPS})]
for y, (lab, sh) in enumerate(reversed(rows)):
    left = 0
    for g in GROUPS:
        v = sh[g]
        ax.barh(y, v, left=left, height=0.55, color=GCOL[g], edgecolor=SURF, linewidth=2)
        if v >= 0.06:
            ax.text(left + v / 2, y, f"{v:.0%}", ha="center", va="center", fontsize=9.5, color=TXT, fontweight="bold")
        left += v
ax.set_yticks(range(2), [r[0] for r in reversed(rows)])
ax.set_xlim(0, 1); ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
hgrid(ax)
fig.legend(handles, GROUPS, ncol=6, loc="upper left", bbox_to_anchor=(0.20, 0.80), frameon=False, fontsize=9,
           handlelength=1, columnspacing=1.2)
title(fig, "Why mass is a poor proxy: ICs are 3 % of the weight but 39 % of the footprint",
      "Laminate, connectors and the potted DC/DC brick are heavy but low-intensity; silicon is light but carbon-dense.")
save(fig, "fig2_mass_vs_impact.png")

# ---------------------------------------------------------------- fig 3
items = {M: R["central"][M]["items"] for M in METHODS}
keys = sorted(set().union(*items.values()), key=lambda k: -max(items[M].get(k, 0) for M in METHODS))[:11]
nice = {"Bare PCB (4L, 204 cm2) + assembly": "Bare PCB + SMT assembly", "Conn_02x25_Odd_Even": "2×25 pin headers (×2)",
        "VND7050AJTR": "VND7050AJ high-side (×12)", "BSC070N10LS5ATMA1": "BSC070N10LS5 MOSFET (×4)",
        "MSTBVA 2,5/2-G-5,08": "MSTBVA terminals (×4)", "PCV 5/2-G-7,62": "PCV 5 power terminal",
        "CC6920BSO-10A": "CC6920 hall sensor (×4)", "TLP2361": "TLP2361 opto (×4)", "6u8/5A": "6.8 µH power inductors (×2)",
        "STM32H723ZGT6": "STM32H723 MCU", "PRC60 DC/DC brick": "PRC60 DC/DC brick", "CA-IS2062W": "CA-IS2062W iso-CAN",
        "MCV 1,5/3-G-3,81": "MCV 3-pin terminals (×4)"}
fig, ax = plt.subplots(figsize=(10, 6.2))
fig.subplots_adjust(left=0.27, right=0.97, top=0.84, bottom=0.09)
bh = 0.24
for i, k in enumerate(reversed(keys)):
    for j, M in enumerate(METHODS):
        v = items[M].get(k, 0)
        ax.barh(i + (1 - j) * (bh + 0.02), v, height=bh, color=MCOL[M])
ax.set_yticks(range(len(keys)), [nice.get(k, k) for k in reversed(keys)])
ax.set_xlabel("kg CO₂e per board")
hgrid(ax)
fig.legend([plt.Rectangle((0, 0), 1, 1, color=MCOL[M]) for M in METHODS], [MSHORT[M] for M in METHODS],
           ncol=3, loc="upper left", bbox_to_anchor=(0.27, 0.90), frameon=False, fontsize=9, handlelength=1)
title(fig, "Where the methods disagree: the DC/DC brick, the MCU and the power stages",
      "Largest single contributors; parts with the same value are summed.")
save(fig, "fig3_top_contributors.png")

# ---------------------------------------------------------------- fig 4
chips = sorted(R["chips"], key=lambda c: c["pkg_mm2"])
fig, ax = plt.subplots(figsize=(10, 6.2))
fig.subplots_adjust(left=0.20, right=0.97, top=0.84, bottom=0.10)
for i, c in enumerate(chips):
    lo, ce, hi = c["die"][1], c["die"][0], c["die"][2]
    ax.plot([lo, hi], [i, i], color=MCOL["C"], linewidth=2, alpha=0.35, solid_capstyle="round")
    ax.plot([c["fixed"], ce], [i, i], color=GRID, linewidth=1, zorder=1)
    ax.scatter(c["fixed"], i, s=60, color=MCOL["B"], edgecolor=SURF, linewidth=2, zorder=3)
    ax.scatter(ce, i, s=60, color=MCOL["C"], edgecolor=SURF, linewidth=2, zorder=3)
    ax.scatter(c["pkg_mm2"], i, s=40, marker="|", color=TXT2, zorder=2)
ax.set_xscale("log")
ax.set_xticks([0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 400], ["0.2", "0.5", "1", "2", "5", "10", "20", "50", "100", "200", "400"])
ax.set_yticks(range(len(chips)), [f"{c['name']}" + (f" ×{c['n']}" if c["n"] > 1 else "") for c in chips])
ax.set_xlabel("area, mm² (log scale)")
hgrid(ax)
leg = [plt.Line2D([], [], marker="o", ls="", color=MCOL["B"], markersize=8),
       plt.Line2D([], [], marker="o", ls="", color=MCOL["C"], markersize=8),
       plt.Line2D([], [], color=MCOL["C"], alpha=0.35, linewidth=4),
       plt.Line2D([], [], marker="|", ls="", color=TXT2, markersize=10)]
fig.legend(leg, ["B: 0.218 × package area", "C: per-chip estimate", "C: low–high range", "package body area"],
           ncol=4, loc="upper left", bbox_to_anchor=(0.20, 0.90), frameon=False, fontsize=9)
title(fig, "Die area: a fixed die/package ratio is 4× too high for the MCU",
      "Chips sorted by package size. C uses a measured same-package proxy where one exists, else the OSSDA regression.")
save(fig, "fig4_die_area.png")

# ---------------------------------------------------------------- fig 5
fig, ax = plt.subplots(figsize=(10, 4.4))
fig.subplots_adjust(left=0.27, right=0.97, top=0.76, bottom=0.14)
bins = np.logspace(np.log10(0.8), np.log10(80), 120)
for y, M in enumerate(reversed(METHODS)):
    i = METHODS.index(M)
    h, e = np.histogram(MC[i], bins=bins, density=False)
    h = h / h.max() * 0.38
    x = np.sqrt(e[:-1] * e[1:])
    ax.fill_between(x, y, y + h, color=MCOL[M], alpha=0.18, linewidth=0)
    ax.plot(x, y + h, color=MCOL[M], linewidth=1.5)
    p5, p50, p95 = np.percentile(MC[i], [5, 50, 95])
    ax.plot([p5, p95], [y - 0.08, y - 0.08], color=MCOL[M], linewidth=2, solid_capstyle="round")
    ax.scatter([p50], [y - 0.08], s=50, color=MCOL[M], edgecolor=SURF, linewidth=2, zorder=3)
    ax.text(p95 * 1.08, y - 0.08, f"{p5:.1f} – {p95:.1f}  (×{p95 / p5:.1f})", va="center", fontsize=9, color=TXT2)
mA = R["central"]["A"]["mass_g"] / 1000
for ef, lab in [(9.24, "CLIC battery board"), (31.1, "CLIC module board"), (161.1, "UVEK generic PWB")]:
    ax.scatter(mA * ef, 2.30, marker="v", s=40, color=TXT2, zorder=3)
    ax.text(mA * ef, 2.40, lab, ha="center", fontsize=8, color=TXT2)
ax.set_xscale("log")
ax.set_xticks([1, 2, 5, 10, 20, 50], ["1", "2", "5", "10", "20", "50"])
ax.set_ylim(-0.35, 2.6)
ax.set_yticks(range(3), [MSHORT[M] for M in reversed(METHODS)])
ax.set_xlabel("kg CO₂e per board (log scale)")
hgrid(ax)
wA = np.subtract(*np.percentile(MC[0], [95, 5]))
wC = np.subtract(*np.percentile(MC[2], [95, 5]))
title(fig, f"The 5–95 % band narrows from {wA:.0f} kg wide (naive) to {wC:.0f} kg wide (detailed)",
      "Monte Carlo, 20 000 draws: line = 5–95 % interval, dot = median. ▼ = method A with each per-kg factor found.")
save(fig, "fig5_uncertainty.png")
print("saved to", OUT)
