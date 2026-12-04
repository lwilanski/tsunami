# -*- coding: utf-8 -*-
"""Correctness tests of the modified code solution/tsunamipool.py.

Usage (from any folder):  python verification.py
The results are printed and saved to results/verification.json (the numbers quoted in the report).
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SOLUTION = os.path.join(HERE, "..", "solution")
BASE = os.path.join(HERE, "..", "tsunamipool.py")
sys.path.insert(0, SOLUTION)
sys.path.insert(0, HERE)

import tsunamipool as tp          # the submitted code (loops)
import fast_step as fs            # the same formulas on numpy arrays

G, DT, C = 9.81, 0.001, 0.999
SEABED = os.path.join(SOLUTION, "seabed.png")
R = {}


def terrain(size, z_max=1.3):
    """The same formulas as in generate_seabed.py, but for any grid resolution."""
    h = 10.0 / size
    x = np.arange(size)[:, None] * h
    y = np.arange(size)[None, :] * h
    shelf = 1.15 * 0.5 * (1 + np.tanh((y - (7.7 + 0.45 * np.sin(2 * np.pi * 1.5 * x / 10))) / 0.75))
    seamount = 1.3 * np.exp(-((x - 2.5) ** 2 + (y - 2.7) ** 2))
    angle = np.deg2rad(25.0)
    dx, dy = x - 7.7, y - 2.9
    bank = np.exp(-((dx * np.sin(angle) + dy * np.cos(angle)) / 1.9) ** 2 - ((dx * np.cos(angle) - dy * np.sin(angle)) / 0.6) ** 2)
    return shelf + seamount + bank


def base_functions(fixed):
    """Functions of the base code (without running the simulation); optionally with the bracket fix."""
    src = open(BASE, encoding="utf-8").read()
    src = src[src.index("def calculate_wave"):src.index("def wave_simulation")]
    if fixed:
        assert src.count("/ 2*h)") == 2
        src = src.replace("/ 2*h)", "/ (2*h))")
    ns = {"np": np}
    exec(src, ns)
    return ns


def crest(profile, start):
    """Position (in nodes, with parabolic interpolation) and height of the profile maximum from index 'start'.

    Returns None if the largest value lies on the edge of the searched range (not a crest yet).
    """
    k = start + int(np.argmax(profile[start:]))
    if k <= start or k >= len(profile) - 1:
        return None
    a, b, c = profile[k - 1], profile[k], profile[k + 1]
    if not (b > a and b >= c):
        return None
    d = 0.5 * (a - c) / (a - 2 * b + c)
    return k + d, b - 0.25 * (a - c) * d


print("=" * 78)
z = tp.load_terrain(SEABED, 128, 1.3)
zero = np.zeros((128, 128))
center = (64, 64)

# ---------------------------------------------------------------------------------------------
print("T1. Agreement with the base code and with the vectorized version")
base = base_functions(fixed=False)
base_fixed = base_functions(fixed=True)
N = 60
a1 = tp.create_board(128, center, 2); a2 = a1.copy()      # new code, z = 0
b1 = a1.copy(); b2 = a1.copy()                            # base code with the bracket fix
c1 = a1.copy(); c2 = a1.copy()                            # base code unchanged
d1 = a1.copy(); d2 = a1.copy()                            # new code, real seabed
e1 = a1.copy(); e2 = a1.copy()                            # vectorized: step_A, real seabed
f1 = a1.copy(); f2 = a1.copy()                            # vectorized: step_base, z = 0
t0 = time.time()
for _ in range(N):
    a1, a2 = tp.wave_step(center, a1, a2, zero, DT, C)
    b1, b2 = base_fixed["wave_step"](center, b1, b2, DT, C)
    c1, c2 = base["wave_step"](center, c1, c2, DT, C)
    d1, d2 = tp.wave_step(center, d1, d2, z, DT, C)
    e1, e2 = fs.step_A(e1, e2, z, DT, C)
    f1, f2 = fs.step_base(f1, f2, zero, DT, C)
R["T1_new_z0_vs_base_fixed"] = float(np.abs(a1 - b1).max())
R["T1_new_z0_vs_base_unfixed"] = float(np.abs(a1 - c1).max())
R["T1_loops_vs_vectorized_seabed"] = float(np.abs(d1 - e1).max())
R["T1_base_loops_vs_vectorized"] = float(np.abs(c1 - f1).max())
R["T1_steps"] = N
print("  after %d steps:" % N)
print("  |new code (z=0) - base code with the fix '/ (2*h)'|max = %.3e" % R["T1_new_z0_vs_base_fixed"])
print("  |new code (z=0) - base code without the fix|max        = %.3e" % R["T1_new_z0_vs_base_unfixed"])
print("  |tsunamipool.wave_step - fast_step.step_A|max (seabed) = %.3e" % R["T1_loops_vs_vectorized_seabed"])
print("  |base code - fast_step.step_base|max                  = %.3e" % R["T1_base_loops_vs_vectorized"])
print("  (time: %.1f s)" % (time.time() - t0))

# ---------------------------------------------------------------------------------------------
print("T2. Lake at rest: flat water surface over an uneven seabed")
u1 = np.full((128, 128), 2.0); u2 = u1.copy()
for _ in range(20):
    u1, u2 = tp.wave_step(center, u1, u2, z, DT, C)
R["T2_max_deviation"] = float(np.abs(u1 - 2.0).max())
print("  after 20 steps max|u - 2| = %.3e  (the seabed alone does not generate a wave)" % R["T2_max_deviation"])

# ---------------------------------------------------------------------------------------------
print("T3. Speed of a plane wave over a flat bottom raised by z0 (submitted code, loops)")
h = 10.0 / 128
xs = np.arange(128) * h
R["T3"] = []
t0 = time.time()
for z0 in (0.0, 0.6, 1.2):
    zz = np.full((128, 128), z0)
    u1 = 2.0 + 0.01 * np.exp(-((xs[:, None] - 5.0) / 0.5) ** 2) * np.ones((1, 128))
    u2 = u1.copy()
    pos = {}
    for n in range(1, 601):
        u1, u2 = tp.wave_step(center, u1, u2, zz, DT, 1.0)
        if n in (400, 600):
            pos[n] = crest(u1[:, 64], 68)[0] * h
    v = (pos[600] - pos[400]) / (200 * DT)
    # the same on a 256 grid (vectorized version) - the discretization error should drop about 4 times
    x2 = np.arange(256) * (10.0 / 256)
    w1 = 2.0 + 0.01 * np.exp(-((x2[:, None] - 5.0) / 0.5) ** 2) * np.ones((1, 256))
    w2 = w1.copy()
    z2 = np.full((256, 256), z0)
    p2 = {}
    for n in range(1, 601):
        w1, w2 = fs.step_A(w1, w2, z2, DT, 1.0)
        if n in (400, 600):
            p2[n] = crest(w1[:, 128], 136)[0] * (10.0 / 256)
    v256 = (p2[600] - p2[400]) / (200 * DT)
    v_theory = np.sqrt(G * (2.0 - z0))
    R["T3"].append({"z0": z0, "H": 2.0 - z0, "v_measured": float(v), "v_theory": float(v_theory),
                    "error_pct": float(100 * (v / v_theory - 1)), "v_256": float(v256),
                    "error_pct_256": float(100 * (v256 / v_theory - 1))})
    print("  z0 = %.1f m (H = %.1f m): v = %.3f m/s,  sqrt(g*H) = %.3f m/s,  difference %+.2f %%   (256 grid: %.3f m/s, %+.2f %%)"
          % (z0, 2 - z0, v, v_theory, 100 * (v / v_theory - 1), v256, 100 * (v256 / v_theory - 1)))
print("  (time: %.1f s)" % (time.time() - t0))

# ---------------------------------------------------------------------------------------------
print("T4. Shoaling (Green's law): a plane wave moves from a depth of 2.0 m to 0.8 m")


def shoaling_test(n, step, z_shelf=1.2):
    hh = 10.0 / n
    x = np.arange(n)[:, None] * hh * np.ones((1, 3 * n))            # n x 3n grid: side walls far away
    s = np.clip((x - 3.4) / 3.0, 0, 1)
    zz = z_shelf * 0.5 * (1 - np.cos(np.pi * s))                    # smooth ramp 3.4 m .. 6.4 m
    c1 = np.sqrt(G * 2.0)
    u1 = 2.0 + 0.005 * np.exp(-((x - 2.2) / 0.4) ** 2)
    u2 = 2.0 + 0.005 * np.exp(-((x - 2.2 + c1 * DT) / 0.4) ** 2)    # state one step earlier: the wave moves only to the right
    col = 3 * n // 2
    A1 = u1[:, col].max() - 2.0                                     # input amplitude (depth 2.0 m)
    for k in range(1, 1601):
        u1, u2 = step(u1, u2, zz, DT, 1.0)
    A2 = u1[int(6.6 / hh):, col].max() - 2.0                        # amplitude on the shelf (depth 0.8 m)
    return A1, A2


green = (2.0 / 0.8) ** 0.25
R["T4_green"] = float(green)
R["T4"] = []
for n in (128, 256, 512):
    t0 = time.time()
    A1, A2 = shoaling_test(n, fs.step_A)
    B1, B2 = shoaling_test(n, fs.step_base)
    R["T4"].append({"n": n, "ratio_new": float(A2 / A1), "ratio_base": float(B2 / B1), "A1": float(A1)})
    print("  grid %3d: amplitude on the shelf / before the ramp = %.3f (new code),  %.3f (expression '/ 2*h' without the fix);"
          "  Green's law: %.3f   [%.0f s]" % (n, A2 / A1, B2 / B1, green, time.time() - t0))

# ---------------------------------------------------------------------------------------------
print("T5. Independent discretization (flux form) and convergence on 64/128/256/512 grids, t = 0.8 s")
assert np.array_equal(np.clip(np.rint(terrain(128) / 1.3 * 255), 0, 255).astype(np.uint8),
                      np.rint(z / 1.3 * 255).astype(np.uint8))
R["T5"] = []
for n in (64, 128, 256, 512):
    zz = terrain(n)
    ua, _, _ = fs.simulate(zz, 800, DT, C, fs.step_A)
    ub, _, _ = fs.simulate(zz, 800, DT, C, fs.step_B)
    R["T5"].append({"n": n, "A_minus_B": float(np.abs(ua - ub).max()), "u": ua})
for r in R["T5"][:-1]:
    fine = R["T5"][-1]["u"][:: 512 // r["n"], :: 512 // r["n"]]
    r["A_minus_512"] = float(np.abs(r["u"] - fine).max())
    r["A_minus_512_mean"] = float(np.abs(r["u"] - fine).mean())
for r in R["T5"]:
    r.pop("u")
    print("  grid %3d: |A - B|max = %.2e" % (r["n"], r["A_minus_B"])
          + ("   |A - A(512)|: max = %.2e, mean = %.2e" % (r["A_minus_512"], r["A_minus_512_mean"]) if "A_minus_512" in r else ""))

# ---------------------------------------------------------------------------------------------
print("T6. Mass balance before the wave reaches the walls (volume of the initial hump: %.2f m3)" % (2 * np.pi))
R["T6"] = {}
m0 = fs.initial_board(128, center).sum() * h * h
for bottom_name, zz in (("flat", zero), ("seabed", z)):
    for code_name, step in (("new", fs.step_A), ("base", fs.step_base)):
        _, st, _ = fs.simulate(zz, 500, DT, C, step, every=100)
        dm = {n: float(st[n].sum() * h * h - m0) for n in (300, 500)}
        R["T6"][bottom_name + "_" + code_name] = dm
        print("  %-7s %-5s: change of water volume: %+.4f m3 (t = 0.3 s),  %+.4f m3 (t = 0.5 s)"
              % (bottom_name, code_name, dm[300], dm[500]))

# ---------------------------------------------------------------------------------------------
print("T7. Full 2000-step simulation with the seabed: water depth")
u, states, min_depth = fs.simulate(z, 1999, DT, C, fs.step_A, every=100)
R["T7_min_depth"] = min_depth
R["T7_min_u"] = float(min(s.min() for s in states.values()))
R["T7_max_u_after_0.3s"] = float(max(s.max() for n, s in states.items() if n >= 300))
print("  smallest water depth u - z in the whole simulation: %.3f m (> 0, the seabed never emerges)" % min_depth)
print("  final state: u from %.3f to %.3f m" % (u.min(), u.max()))

os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
json.dump(R, open(os.path.join(HERE, "results", "verification.json"), "w"), indent=1)
print("=" * 78)
print("saved results/verification.json")
