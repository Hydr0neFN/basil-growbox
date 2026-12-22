import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
D = json.loads((HERE / "figures.json").read_text(encoding="utf-8"))

# Palette shared by all repos. OURS = our result; STOCK = baseline.
OURS, OURS_LIGHT, OURS_PALE = "#f47230", "#f9a77e", "#fcd3be"
STOCK, STOCK_DARK = "#8c8c8c", "#555555"
BLUE, SKY, GREEN, PURPLE = "#0072b2", "#56b4e9", "#009e73", "#cc79a7"
INK, MUTED = "#222222", "#666666"

plt.rcParams.update({
    "font.size": 11, "axes.titlesize": 12, "axes.labelsize": 11,
    "axes.edgecolor": "#cccccc", "axes.labelcolor": MUTED, "text.color": INK,
    "xtick.color": MUTED, "ytick.color": INK, "figure.dpi": 150, "savefig.dpi": 150,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "font.family": "DejaVu Sans",
})


def clean(ax, grid="x"):
    ax.grid(axis=grid, color="#e6e6e6", lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def finish(fig, name, source, y=-0.06):
    fig.text(0.01, y, source, fontsize=8.5, color=MUTED, ha="left", va="top")
    fig.savefig(HERE / name, bbox_inches="tight", pad_inches=0.2, facecolor="white")
    plt.close(fig)

from matplotlib.patches import Rectangle, Polygon


def hydraulics():
    d = D["hydraulics"]
    w, depth = d["tank_diameter_cm"], d["tank_depth_cm"]
    fig, ax = plt.subplots(figsize=(7.6, 6.6))
    ax.set_aspect("equal")
    ax.axis("off")
    # tank walls and water
    ax.plot([0, 0, w, w], [depth, 0, 0, depth], color=STOCK_DARK, lw=2.5)
    ax.add_patch(Rectangle((0.15, 0.15), w - 0.3, d["full_water_cm"] - 0.15, color=SKY, alpha=0.3, lw=0))
    ax.add_patch(Rectangle((0.15, d["full_water_cm"] - d["dose_cm"]), w - 0.3, d["dose_cm"], color=OURS_PALE, lw=0))
    # pump
    ax.add_patch(Rectangle((2.0, 0.3), 4.0, 2.6, color=STOCK_DARK))
    ax.text(4.0, 1.6, "pump", color="white", ha="center", va="center", fontsize=10)
    # sensor on the lid
    h = d["sensor_height_cm"]
    ax.add_patch(Rectangle((w - 5.0, h), 3.6, 1.0, color=BLUE))
    ax.text(w - 0.9, h + 0.5, "HC-SR04 on the lid", va="center", fontsize=10)
    ax.annotate("", (w - 3.2, d["full_water_cm"]), (w - 3.2, h), arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.3))
    ax.text(w - 3.6, (h + d["full_water_cm"]) / 2 + 0.3, "distance\nto water", color=BLUE, ha="right", va="center", fontsize=9)
    # tray above, pot inside
    ty = h + 6.0
    ax.plot([1.0, 1.0, 12.5, 12.5], [ty + 6.5, ty, ty, ty + 6.5], color=STOCK_DARK, lw=2.5)
    ax.add_patch(Polygon([(3.6, ty + 0.8), (9.9, ty + 0.8), (11.0, ty + 8.0), (2.5, ty + 8.0)], closed=True, color="#c0663f", alpha=0.85))
    ax.add_patch(Rectangle((1.2, ty + 0.15), 11.1, 2.6, color=SKY, alpha=0.45, lw=0))
    ax.text(6.75, ty + 4.8, "pot", color="white", ha="center", fontsize=11)
    for x in (5.0, 6.7, 8.4):
        ax.plot([x, x + 0.3], [ty + 8.0, ty + 11.0], color=GREEN, lw=2.5)
        ax.scatter([x + 0.45], [ty + 11.2], s=140, color=GREEN)
    ax.text(14.2, ty + 4.2, f"tray, ~{d['tray_ml']} ml\n(~{d['tray_usable_ml']} ml usable)", va="center", fontsize=10)
    # the single tube
    ax.plot([4.0, 4.0, 2.0, 2.0], [2.9, ty - 3.0, ty - 2.0, ty + 0.4], color=OURS, lw=4, solid_capstyle="round")
    ax.text(-2.6, depth + 3.6, "one tube\npump on: floods\npump off: siphons\nback, ~%d s" % d["drain_back_s"], ha="right", va="center", fontsize=10, color=OURS)
    # levels
    for y, label, color in [
        (d["full_water_cm"], f"full: {d['full_water_cm']} cm of water", INK),
        (d["full_water_cm"] - d["dose_cm"], f"one flood: {d['dose_cm']} cm set, ~{d['delivered_cm']} cm drawn", OURS),
        (d["pump_floor_cm"], f"pump floor: {d['pump_floor_cm']} cm (never below)", INK),
    ]:
        ax.plot([0.15, w + 0.6], [y, y], color=color, lw=1, ls="--")
        ax.text(w + 0.9, y, label, va="center", fontsize=10, color=color)
    ax.annotate("", (-0.9, 0), (-0.9, h), arrowprops=dict(arrowstyle="<->", color=MUTED, lw=1))
    ax.text(-1.3, h / 2, f"{h} cm sensor to bottom", rotation=90, ha="right", va="center", color=MUTED, fontsize=10)
    ax.set_xlim(-9, 28)
    ax.set_ylim(-0.8, ty + 12.5)
    ax.set_title("Pump off means drained: tank below, tray above, one tube", loc="left", pad=8)
    finish(fig, "hydraulics.png", "Source: basil.yaml, measured on the rig 2026-09-18/20. Tank to scale, tray and tube schematic.", y=0.08)


hydraulics()
