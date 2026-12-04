# -*- coding: utf-8 -*-
"""Extra animations for the simulation tsunamipool.py (helper script).

  1. animation_comparison.gif - the same wave over a flat bottom (z = 0, as in the base
     code) and over the seabed read from seabed.png, side by side,
  2. animation_3d.gif         - 3D view: the water surface over the seabed.

The script has no physics of its own: it uses the simulation functions (wave_step,
load_terrain, create_board ...) imported from tsunamipool.py.

Usage (in the folder with tsunamipool.py and seabed.png):
    python extra_animations.py
"""
import io

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LightSource, LinearSegmentedColormap
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from PIL import Image

from tsunamipool import (WAVE_CMAP, create_board, figure_to_image, gif_palette,
                         load_terrain, wave_step)

SIZE, CENTER, ITERATIONS, T, C = 128, (64, 64), 2000, 0.001, 0.999
WATER_LVL, Z_MAX, GIF_EVERY = 2, 1.3, 20

# seabed colours in the 3D view: light sand (deep) -> dark brown (shallow)
SEABED_CMAP = LinearSegmentedColormap.from_list("seabed", ["#f6c3b0", "#e46e41", "#973f1b", "#5c230d"])


def run(z):
    """Simulation with the seabed z; returns a list of (step number, state u) every GIF_EVERY steps."""
    u_t_1 = create_board(SIZE, CENTER, WATER_LVL)
    u_t_2 = create_board(SIZE, CENTER, WATER_LVL)
    states = []
    for _ in range(ITERATIONS - 1):
        if _ % GIF_EVERY == 0:
            states.append((_, u_t_1))
        if _ % 200 == 0:
            print("   step", _, "/", ITERATIONS)
        u_t_1, u_t_2 = wave_step(CENTER, u_t_1, u_t_2, z, T, C)
    return states


def frame_comparison(u_flat, u_terrain, z, step):
    """Two panels: flat bottom and the seabed from the file, common colour scale."""
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.9), constrained_layout=True)
    panels = ((axes[0], u_flat, "flat bottom (z = 0)"),
              (axes[1], u_terrain, "seabed read from seabed.png"))
    for ax, u, title in panels:
        im = ax.imshow(u, cmap=WAVE_CMAP, vmin=WATER_LVL - 0.5, vmax=WATER_LVL + 0.5,
                       interpolation="bilinear")
        ax.set_title(title)
        ax.set_xlabel("j")
        ax.set_ylabel("i")
    axes[1].contour(z, levels=np.arange(0.2, z.max(), 0.2),
                    colors="#0b0b0b", linewidths=0.6, alpha=0.45)
    fig.colorbar(im, ax=axes, label="water level u [m]", extend="both", shrink=0.85)
    fig.suptitle("step %d,  t = %.2f s" % (step, step * T))
    return fig


def curtain(ax, xs, ys, bottom, top, color, zorder):
    """Vertical wall between the curves bottom and top - cross-section on the front edge of the pool."""
    verts = list(zip(xs, ys, top)) + list(zip(xs[::-1], ys[::-1], bottom[::-1]))
    ax.add_collection3d(Poly3DCollection([verts], facecolors=[color], edgecolors="none",
                                         zorder=zorder))


def frame_3d(u, z, step):
    """3D view: semi-transparent water over the shaded seabed, with a cross-section on the front walls."""
    h = 10 / SIZE
    jj, ii = np.meshgrid(np.arange(SIZE) * h, np.arange(SIZE) * h)

    fig = plt.figure(figsize=(8.0, 5.6))
    ax = fig.add_subplot(projection="3d", computed_zorder=False)
    ax.set_position([0.0, 0.0, 1.0, 0.95])

    # seabed: colour by height + shading with light from the side
    seabed = LightSource(azdeg=315, altdeg=45).shade(
        z, cmap=SEABED_CMAP, vmin=0, vmax=Z_MAX, dx=h, dy=h, blend_mode="soft")
    ax.plot_surface(jj, ii, z, facecolors=seabed, rstride=1, cstride=1,
                    linewidth=0, antialiased=False, shade=False, zorder=1)

    # water surface: colour by the level u (the same scale as in the 2D animation)
    water = WAVE_CMAP((u - (WATER_LVL - 0.5)) / 1.0)
    water[..., 3] = 0.72
    ax.plot_surface(jj, ii, u, facecolors=water, rstride=2, cstride=2,
                    linewidth=0.15, edgecolor=(0.04, 0.04, 0.04, 0.10), shade=False, zorder=3)

    # cross-sections on the two walls facing the viewer: ground (brown) and water (blue)
    zero = np.zeros(SIZE)
    for xs, ys, zb, ub in ((jj[-1, :], ii[-1, :], z[-1, :], u[-1, :]),
                           (jj[:, -1], ii[:, -1], z[:, -1], u[:, -1])):
        curtain(ax, xs, ys, zero, zb, "#973f1b", zorder=2)
        curtain(ax, xs, ys, zb, ub, (0.22, 0.53, 0.90, 0.38), zorder=4)

    ax.set_xlim(0, 10)
    ax.set_ylim(10, 0)                     # i grows "towards the viewer", as in the top view
    ax.set_zlim(0, 3.0)
    ax.set_box_aspect((1, 1, 0.5))
    ax.view_init(elev=30, azim=-62)
    ax.set_xlabel("j·h [m]")
    ax.set_ylabel("i·h [m]")
    ax.set_zlabel("height [m]")
    ax.set_zticks([0, 1, 2, 3])
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.set_facecolor("#f9f9f7")
        axis.pane.set_edgecolor("#c3c2b7")
        axis._axinfo["grid"]["color"] = "#e1e0d9"
        axis._axinfo["grid"]["linewidth"] = 0.6
    fig.suptitle("step %d,  t = %.2f s     (semi-transparent water over the seabed from seabed.png)"
                 % (step, step * T), y=0.965, fontsize=11)
    return fig


def figure_to_rgb(fig, dpi=80):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


if __name__ == "__main__":
    z = load_terrain("seabed.png", SIZE, Z_MAX, WATER_LVL)

    print("simulation with the seabed from seabed.png")
    terrain = run(z)
    print("simulation with a flat bottom (z = 0)")
    flat = run(np.zeros((SIZE, SIZE)))

    print("animation_comparison.gif")
    palette = gif_palette()
    frames = []
    for (step, u_flat), (_, u_terrain) in zip(flat, terrain):
        fig = frame_comparison(u_flat, u_terrain, z, step)
        frames.append(figure_to_image(fig, palette))
        plt.close(fig)
    frames[0].save("animation_comparison.gif", save_all=True, append_images=frames[1:],
                   duration=70, loop=0)

    print("animation_3d.gif")
    frames = []
    for step, u in terrain:
        fig = frame_3d(u, z, step)
        frames.append(figure_to_rgb(fig).quantize(256))
        plt.close(fig)
    frames[0].save("animation_3d.gif", save_all=True, append_images=frames[1:],
                   duration=70, loop=0)
    print("done")
