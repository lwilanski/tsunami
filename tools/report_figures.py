# -*- coding: utf-8 -*-
"""Report figures (figures/*.png) and the numbers describing the results (results/results_summary.json).

The time steps shown in the report are the files saved by the simulation itself
(solution/steps/step_*.png) - this script only makes the supplementary figures:
the seabed bitmap, the comparison with a flat bottom, the cross-section, the shoaling test
and the 3D frames. The labels in these figures are in Polish, because they are part of the report.
The computations use the vectorized copy of the scheme (fast_step.step_A), whose agreement
with tsunamipool.py is checked by verification.py.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SOLUTION = os.path.join(HERE, "..", "solution")
sys.path.insert(0, SOLUTION)
sys.path.insert(0, HERE)

import extra_animations as ea
import fast_step as fs
import tsunamipool as tp

OUT = os.path.join(HERE, "figures")
os.makedirs(OUT, exist_ok=True)

# --- common plot style ----------------------------------------------------------------------
INK, INK2, MUTED, GRID, AXIS = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
BLUE, ORANGE = "#2a78d6", "#eb6834"          # categories: series 1 and 2
SEABED = "#c05328"
plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 9, "axes.titlesize": 9.5, "axes.labelsize": 9,
    "text.color": INK, "axes.labelcolor": INK2, "axes.edgecolor": AXIS, "axes.linewidth": 0.8,
    "xtick.color": AXIS, "ytick.color": AXIS, "xtick.labelcolor": INK2, "ytick.labelcolor": INK2,
    "xtick.labelsize": 8, "ytick.labelsize": 8,
    "grid.color": GRID, "grid.linewidth": 0.6, "grid.linestyle": "-",
    "axes.spines.top": False, "axes.spines.right": False,
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
    "legend.frameon": False, "legend.fontsize": 8.5, "lines.linewidth": 1.7,
    "lines.solid_capstyle": "round", "lines.solid_joinstyle": "round",
})
DPI = 300
T, C = 0.001, 0.999
h = 10 / 128
summary = {}

z = tp.load_terrain(os.path.join(SOLUTION, "seabed.png"), 128, 1.3)
flat = np.zeros_like(z)
_, st, _ = fs.simulate(z, 1999, T, C, every=20)
_, sf, _ = fs.simulate(flat, 1999, T, C, every=20)


DECIMAL_COMMA = FuncFormatter(lambda v, pos: ("%g" % round(v, 6)).replace(".", ","))


def comma(text):
    """Polish number format: decimal comma."""
    return text.replace(".", ",")


def save(fig, name, **kw):
    fig.savefig(os.path.join(OUT, name), dpi=DPI, **kw)
    plt.close(fig)
    print("  ", name)


# ==========================================================================================
# 1. Seabed bitmap - exactly as in the file seabed.png (enlarged, without smoothing)
# ==========================================================================================
print("figures:")
grey = np.asarray(Image.open(os.path.join(SOLUTION, "seabed.png")))
fig, ax = plt.subplots(figsize=(3.75, 3.1))
im = ax.imshow(grey, cmap="gray", vmin=0, vmax=255, interpolation="nearest")
cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.035)
levels = np.array([0, 0.325, 0.65, 0.975, 1.3])
cb.set_ticks(levels / 1.3 * 255)
cb.set_ticklabels(["0", "0,33", "0,65", "0,98", "1,30"])
cb.set_label("wysokość dna z [m]  (jasność 0–255)")
cb.outline.set_edgecolor(AXIS)
ax.set_xlabel("j  (kolumna bitmapy)")
ax.set_ylabel("i  (wiersz bitmapy)")
ax.set_xticks([0, 32, 64, 96, 127])
ax.set_yticks([0, 32, 64, 96, 127])
for spine in ax.spines.values():
    spine.set_visible(True)
LIGHT = "#f0efec"
ax.plot([64], [64], marker="+", ms=9, mew=1.4, color=LIGHT)
ax.text(64, 75, "start fali", color=LIGHT, fontsize=8.5, ha="center", va="center")
ax.text(34.5, 9.5, "góra podwodna", color=LIGHT, fontsize=8.5, ha="center", va="center")
ax.text(33, 119, "ławica", color=LIGHT, fontsize=8.5, ha="center", va="center")
ax.text(112, 64, "szelf", color=INK, fontsize=8.5, ha="center", va="center")
fig.tight_layout(pad=0.4)
save(fig, "seabed_bitmap.png", bbox_inches="tight", pad_inches=0.03)

# 3D view of the seabed under calm water (the same function that draws the 3D animation frames)
fig = ea.frame_3d(np.full((128, 128), 2.0), z, 0)
fig.axes[0].set_zlabel("wysokość [m]")        # axis labels of the report figures in Polish
fig.suptitle("")
fig.set_size_inches(6.2, 4.3)
fig.axes[0].set_position([-0.03, -0.02, 1.06, 1.08])
save(fig, "seabed_3d.png")

summary["seabed"] = {"z_min": float(z.min()), "z_max": float(z.max()),
                     "shelf": float(z[64, 127]), "seamount": float(z[32, 35]), "bank": float(z[98:100, 36:38].max()),
                     "min_depth_at_rest": float(2 - z.max())}

# ==========================================================================================
# 2. Comparison: flat bottom (as in the base code) and the seabed from the file, the same moments
# ==========================================================================================
steps = [500, 700, 900, 1100]
fig, axes = plt.subplots(2, 4, figsize=(7.1, 3.62))
for k, n in enumerate(steps):
    for r, (state, label) in enumerate(((sf[n], "płaskie dno (z = 0)"), (st[n], "dno z pliku seabed.png"))):
        ax = axes[r, k]
        im = ax.imshow(state, cmap=tp.WAVE_CMAP, vmin=1.5, vmax=2.5, interpolation="bilinear")
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(True)
        if r == 0:
            ax.set_title("t = %s s" % ("%.1f" % (n * T)).replace(".", ","))
        else:
            ax.contour(z, levels=np.arange(0.2, z.max(), 0.2), colors=INK, linewidths=0.35, alpha=0.45)
        if k == 0:
            ax.set_ylabel(label)
fig.subplots_adjust(left=0.035, right=0.9, top=0.94, bottom=0.015, wspace=0.05, hspace=0.05)
cax = fig.add_axes([0.915, 0.12, 0.016, 0.72])
cb = fig.colorbar(im, cax=cax, extend="both", format=DECIMAL_COMMA)
cb.set_label("poziom wody u [m]")
cb.outline.set_edgecolor(AXIS)
save(fig, "comparison.png")

# ==========================================================================================
# 3. Cross-section along row i = 64 (through the middle of the pool, towards the shelf)
# ==========================================================================================
n = 800
xj = np.arange(128) * h
fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.1, 3.5), sharex=True, gridspec_kw={"height_ratios": [2.1, 1], "hspace": 0.12})
a1.axhline(2.0, color=AXIS, lw=0.8)
a1.plot(xj, sf[n][64], color=ORANGE, label="płaskie dno (z = 0)")
a1.plot(xj, st[n][64], color=BLUE, label="dno z pliku seabed.png")
a1.set_ylabel("poziom wody u [m]")
a1.set_ylim(1.84, 2.46)
a1.yaxis.set_major_formatter(DECIMAL_COMMA)
a1.grid(axis="y")
a1.legend(loc="upper left", ncol=2, handlelength=1.6, borderaxespad=0.2)
# direct labels at the crests (right half of the cross-section)
jf = 64 + int(np.argmax(sf[n][64, 64:]))
jt = 64 + int(np.argmax(st[n][64, 64:]))
a1.plot([xj[jf]], [sf[n][64, jf]], "o", ms=5.5, color=ORANGE, mec="white", mew=1.2)
a1.plot([xj[jt]], [st[n][64, jt]], "o", ms=5.5, color=BLUE, mec="white", mew=1.2)
a1.annotate(("%.2f m" % sf[n][64, jf]).replace(".", ","), (xj[jf], sf[n][64, jf]), (6, 3), textcoords="offset points",
            color=INK2, fontsize=8, ha="left", va="bottom")
a1.annotate(("%.2f m" % st[n][64, jt]).replace(".", ","), (xj[jt], st[n][64, jt]), (0, 7), textcoords="offset points",
            color=INK2, fontsize=8, ha="center", va="bottom")
a2.fill_between(xj, 0, 2.0, color="#cde2fb", lw=0)
a2.fill_between(xj, 0, z[64], color=SEABED, lw=0)
a2.fill_between(xj, 0, 0, color=SEABED)
a2.axhline(2.0, color=BLUE, lw=0.8)
a2.set_ylim(0, 2.25)
a2.set_yticks([0, 1, 2])
a2.set_ylabel("wysokość [m]")
a2.set_xlabel("położenie wzdłuż wiersza i = 64:  j·h [m]")
a2.set_xlim(0, xj[-1])
a2.text(8.9, 0.5, "dno (szelf)", color="white", fontsize=8, ha="center", va="center")
a2.text(3.0, 1.0, "woda w spoczynku: 2 m", color=INK2, fontsize=8, ha="center", va="center")
fig.subplots_adjust(left=0.085, right=0.985, top=0.975, bottom=0.125)
save(fig, "cross_section.png")
summary["cross_section"] = {"step": n, "crest_flat_j": int(jf), "crest_flat_u": float(sf[n][64, jf]),
                            "crest_seabed_j": int(jt), "crest_seabed_u": float(st[n][64, jt]),
                            "crest_flat_x": float(xj[jf]), "crest_seabed_x": float(xj[jt]),
                            "z_under_crest": float(z[64, jt])}

# numbers for the description of the results: where and when the wave is highest over each seabed feature
mask_seamount = (np.hypot(np.arange(128)[:, None] - 32, np.arange(128)[None, :] - 34.6) < 10)
mask_shelf = np.zeros((128, 128), bool); mask_shelf[20:108, 104:124] = True
mask_bank = z > 0.5; mask_bank[:60, :] = False; mask_bank[:, 70:] = False
for name, mask in (("seamount", mask_seamount), ("shelf", mask_shelf), ("bank", mask_bank)):
    mt = max(((st[k][mask].max(), k) for k in st if k >= 300))
    mf = max(((sf[k][mask].max(), k) for k in sf if k >= 300))
    summary["max_" + name] = {"seabed_u": float(mt[0]), "seabed_step": int(mt[1]), "flat_u": float(mf[0]),
                              "flat_step": int(mf[1]), "amplitude_ratio": float((mt[0] - 2) / (mf[0] - 2))}
# arrival time of the crest at the right wall along row 64 (node j = 120) and at the left wall (j = 7)
for side, jj in (("right", 120), ("left", 7)):
    for run, states in (("seabed", st), ("flat", sf)):
        ks = sorted(k for k in states if 300 <= k <= 1500)
        series = [states[k][64, jj] for k in ks]
        summary["arrival_%s_%s" % (side, run)] = {"step": int(ks[int(np.argmax(series))]), "u": float(max(series))}
# time series at selected points (every step): when the first crest arrives and how high it is
ib, jb = np.unravel_index(np.argmax(np.where(mask_bank, z, 0)), z.shape)
POINTS = {"seamount_top": (32, 35), "behind_seamount": (18, 22), "bank_ridge": (int(ib), int(jb)),
          "shelf": (64, 120), "shelf_edge": (64, 100), "left_side": (64, 7)}


def time_series(bottom):
    u1 = fs.initial_board(128, (64, 64)); u2 = u1.copy()
    out = np.zeros((1400, len(POINTS)))
    for n in range(1400):
        out[n] = [u1[p] for p in POINTS.values()]
        u1, u2 = fs.step_A(u1, u2, bottom, T, C)
    return out


pt, pf = time_series(z), time_series(flat)
summary["points"] = {}
for k, (name, (pi, pj)) in enumerate(POINTS.items()):
    nt, nf = 200 + int(np.argmax(pt[200:, k])), 200 + int(np.argmax(pf[200:, k]))
    summary["points"][name] = {"i": pi, "j": pj, "z": float(z[pi, pj]),
                               "seabed_t": nt * T, "seabed_u": float(pt[nt, k]), "flat_t": nf * T, "flat_u": float(pf[nf, k]),
                               "amplitude_ratio": float((pt[nt, k] - 2) / (pf[nf, k] - 2))}
summary["min_depth"] = float(min((st[k] - z).min() for k in st))
summary["u_range_after_0.3s"] = [float(min(st[k].min() for k in st if k >= 300)),
                                 float(max(st[k].max() for k in st if k >= 300))]

# ==========================================================================================
# 4. Shoaling test (Green's law): a plane wave moves from 2.0 m to 0.8 m
# ==========================================================================================
N = 256
hh = 10.0 / N
x = np.arange(N)[:, None] * hh * np.ones((1, 3 * N))
s_ = np.clip((x - 3.4) / 3.0, 0, 1)
zz = 1.2 * 0.5 * (1 - np.cos(np.pi * s_))
col = 3 * N // 2
c1 = np.sqrt(fs.G * 2.0)
profile = {}
for name, step in (("new", fs.step_A),):
    u1 = 2.0 + 0.005 * np.exp(-((x - 2.2) / 0.4) ** 2)
    u2 = 2.0 + 0.005 * np.exp(-((x - 2.2 + c1 * T) / 0.4) ** 2)     # state one step earlier: the wave moves only to the right
    profile[name, 0] = (u1[:, col] - 2.0) * 1000
    for k in range(1, 1601):
        u1, u2 = step(u1, u2, zz, T, 1.0)
    profile[name, 1600] = (u1[:, col] - 2.0) * 1000
xs = np.arange(N) * hh
A0 = profile["new", 0].max()
An = profile["new", 1600].max()
xn = xs[int(np.argmax(profile["new", 1600]))]
fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.1, 2.95), sharex=True, gridspec_kw={"height_ratios": [2.3, 1], "hspace": 0.12})
a1.axhline(0, color=AXIS, lw=0.8)
a1.plot(xs, profile["new", 0], color=MUTED, lw=1.3)
a1.plot(xs, profile["new", 1600], color=BLUE)
green = A0 * (2.0 / 0.8) ** 0.25
a1.plot([xn - 1.0, xn + 1.0], [green, green], color=INK2, lw=0.8)
a1.text(xn + 1.0, green + 0.2, comma("prawo Greena: %.2f mm" % green), color=INK2, fontsize=8, ha="right", va="bottom")
a1.text(2.2, A0 + 0.2, comma("fala wejściowa, t = 0\n%.2f mm" % A0), color=INK2, fontsize=8, ha="center", va="bottom")
a1.text(xn - 0.42, An - 0.5, comma("%.2f mm" % An), color=INK2, fontsize=8, ha="right", va="center")
a1.text(xn, -0.55, comma("po wejściu na płyciznę, t = 1.6 s"), color=INK2, fontsize=8, ha="center", va="top")
a1.set_ylabel("wychylenie u − 2 m  [mm]")
a1.set_ylim(-1.5, 8.6)
a1.set_yticks([0, 2, 4, 6, 8])
a1.grid(axis="y")
a2.fill_between(xs, 0, 2.0, color="#cde2fb", lw=0)
a2.fill_between(xs, 0, zz[:, col], color=SEABED, lw=0)
a2.axhline(2.0, color=BLUE, lw=0.8)
a2.set_ylim(0, 2.25)
a2.set_yticks([0, 1, 2])
a2.set_xlim(1.0, 9.6)
a2.set_ylabel("wysokość [m]")
a2.set_xlabel("kierunek biegu fali [m]")
a2.text(2.2, 1.0, "głębokość 2,0 m", color=INK2, fontsize=8, ha="center", va="center")
a2.text(8.1, 1.6, "głębokość 0,8 m", color=INK2, fontsize=8, ha="center", va="center")
fig.subplots_adjust(left=0.085, right=0.985, top=0.975, bottom=0.13)
save(fig, "green_law.png")
summary["green_law"] = {"A_in_mm": float(A0), "A_new_mm": float(An), "green_mm": float(green),
                        "ratio_new": float(An / A0)}

# ==========================================================================================
# 5. Frames from the 3D animation
# ==========================================================================================
for n in (300, 800, 1000, 1500):
    fig = ea.frame_3d(st[n], z, n)
    fig.axes[0].set_zlabel("wysokość [m]")
    fig.suptitle("t = %s s" % ("%.1f" % (n * T)).replace(".", ","), y=0.93, fontsize=13)
    fig.set_size_inches(6.2, 4.3)
    fig.axes[0].set_position([-0.03, -0.05, 1.06, 1.08])
    save(fig, "frame3d_%04d.png" % n)

os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
json.dump(summary, open(os.path.join(HERE, "results", "results_summary.json"), "w"), indent=1)
print("saved results/results_summary.json")
print(json.dumps(summary, indent=1))
