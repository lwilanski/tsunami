# -*- coding: utf-8 -*-
"""Vectorized (numpy) versions of the time step - ONLY for analyses and report figures.

The solution of the task is solution/tsunamipool.py (loops over the nodes, as in the base code).
Here the same formulas are written on whole arrays, so the tests and figures run in seconds.
The agreement with tsunamipool.py (differences of order 1e-14) is checked by verification.py.

    step_A    - the same scheme as in tsunamipool.py (expanded form of the equation)
    step_B    - an independent discretization of the same equation (flux form)
    step_base - the base code scheme with the expression '/ 2*h' (without the bracket fix)
"""
import numpy as np

G = 9.81
SIDE = 10.0


def initial_board(size, center, amp=2.0, lvl=2.0):
    """Initial condition as in create_board: u = lvl + amp * exp(-r^2)."""
    x, y = center
    delta = SIDE / size
    i = np.arange(size)[:, None] * delta
    j = np.arange(size)[None, :] * delta
    return lvl + amp * np.exp(-((i - x * delta) ** 2 + (j - y * delta) ** 2))


def step_A(u1, u2, z, t, C, g=G, lvl=2.0):
    h = SIDE / u1.shape[0]
    c = u1[1:-1, 1:-1]
    du_dx = (u1[2:, 1:-1] - u1[:-2, 1:-1]) / (2 * h)
    du_dy = (u1[1:-1, 2:] - u1[1:-1, :-2]) / (2 * h)
    dz_dx = (z[2:, 1:-1] - z[:-2, 1:-1]) / (2 * h)
    dz_dy = (z[1:-1, 2:] - z[1:-1, :-2]) / (2 * h)
    H = c - z[1:-1, 1:-1]
    X = ((du_dx - dz_dx) * du_dx + H * (u1[2:, 1:-1] - 2 * c + u1[:-2, 1:-1]) / h ** 2
         + (du_dy - dz_dy) * du_dy + H * (u1[1:-1, 2:] - 2 * c + u1[1:-1, :-2]) / h ** 2)
    new = np.full_like(u1, lvl)
    new[1:-1, 1:-1] = c + C * (c - u2[1:-1, 1:-1]) + g * t ** 2 * X
    return new, u1


def step_B(u1, u2, z, t, C, g=G, lvl=2.0):
    """Flux form: div(H grad u) computed from the fluxes through the cell faces."""
    h = SIDE / u1.shape[0]
    H = u1 - z
    c = u1[1:-1, 1:-1]
    Hc = H[1:-1, 1:-1]
    X = (0.5 * (H[2:, 1:-1] + Hc) * (u1[2:, 1:-1] - c) - 0.5 * (H[:-2, 1:-1] + Hc) * (c - u1[:-2, 1:-1])
         + 0.5 * (H[1:-1, 2:] + Hc) * (u1[1:-1, 2:] - c) - 0.5 * (H[1:-1, :-2] + Hc) * (c - u1[1:-1, :-2])) / h ** 2
    new = np.full_like(u1, lvl)
    new[1:-1, 1:-1] = c + C * (c - u2[1:-1, 1:-1]) + g * t ** 2 * X
    return new, u1


def step_base(u1, u2, z, t, C, g=G, lvl=2.0):
    """Base code with z added, but with the original '/ 2*h' (division by 2 and multiplication by h)."""
    h = SIDE / u1.shape[0]
    c = u1[1:-1, 1:-1]
    du_dx = (u1[2:, 1:-1] - u1[:-2, 1:-1]) / 2 * h
    du_dy = (u1[1:-1, 2:] - u1[1:-1, :-2]) / 2 * h
    dz_dx = (z[2:, 1:-1] - z[:-2, 1:-1]) / 2 * h
    dz_dy = (z[1:-1, 2:] - z[1:-1, :-2]) / 2 * h
    H = c - z[1:-1, 1:-1]
    X = ((du_dx - dz_dx) * du_dx + H * (u1[2:, 1:-1] - 2 * c + u1[:-2, 1:-1]) / h ** 2
         + (du_dy - dz_dy) * du_dy + H * (u1[1:-1, 2:] - 2 * c + u1[1:-1, :-2]) / h ** 2)
    new = np.full_like(u1, lvl)
    new[1:-1, 1:-1] = c + C * (c - u2[1:-1, 1:-1]) + g * t ** 2 * X
    return new, u1


def simulate(z, iterations, t=0.001, C=0.999, step=step_A, every=None, u0=None, center=None):
    """Returns (final state, {step number: state}, minimum water depth during the run)."""
    size = z.shape[0]
    if u0 is None:
        u0 = initial_board(size, center or (size // 2, size // 2))
    u1, u2 = u0.copy(), u0.copy()
    states, min_depth = {}, np.inf
    for n in range(iterations):
        if every and n % every == 0:
            states[n] = u1.copy()
        min_depth = min(min_depth, float((u1 - z).min()))
        u1, u2 = step(u1, u2, z, t, C)
    states[iterations] = u1.copy()
    return u1, states, min_depth
