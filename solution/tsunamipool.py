# -*- coding: utf-8 -*-
"""TsunamiPool.ipynb - version with the seabed

Tsunami wave simulation in a 10 m x 10 m pool. Compared with the base code
(tsunamipool.py / TsunamiPool.ipynb) the influence of the seabed z(x, y) is added:

    d2u/dt2 - div( g * (u - z) * grad(u) ) = 0

where u is the water surface level, z - the seabed height (bathymetry), g = 9.81 m/s2.
The equation comes from section 6 (equation 1) of the article:
https://www.sciencedirect.com/science/article/pii/S1877750322002150

The seabed topography is read from a file (greyscale bitmap seabed.png).
The program saves the time steps as PNG files and the animation as a GIF.
"""

import matplotlib.pyplot as plt
import numpy as np
import itertools, copy, sys
import pandas
np.set_printoptions(threshold=sys.maxsize)

import io, os
from PIL import Image
from matplotlib.colors import LinearSegmentedColormap


# ---------------------------------------------------------------------------
# Seabed read from a file
# ---------------------------------------------------------------------------

def load_terrain(path, size, z_max, water_lvl=2):
    """Reads the seabed topography z(x, y) from an image file (bitmap).

    Pixel brightness is the seabed height above the flat bottom of the pool:
    black -> z = 0 (deepest), white -> z = z_max (shallowest).
    A bitmap row corresponds to index i and a column to index j of the array u,
    so the bitmap has the same orientation as the plots made with plt.imshow(u).
    """
    img = Image.open(path).convert("L")              # greyscale 0..255
    if img.size != (size, size):                     # resolution differs from the grid
        img = img.resize((size, size))               #   -> rescale to the grid
    z = np.asarray(img, dtype=float) / 255 * z_max   # brightness -> seabed height [m]

    if z.max() >= water_lvl:
        raise ValueError("the seabed rises above the water level - islands are not supported")
    return z


# ---------------------------------------------------------------------------
# Wave equation with the seabed
# ---------------------------------------------------------------------------

def calculate_wave(i, j, u_t_1, u_t_2, z, t, C, g=9.81):
    h = 10/u_t_1.shape[0]

    # first derivatives of the water surface u and of the seabed z (central differences)
    du_dx = (u_t_1[i+1, j] - u_t_1[i-1, j]) / (2*h)
    du_dy = (u_t_1[i, j+1] - u_t_1[i, j-1]) / (2*h)
    dz_dx = (z[i+1, j] - z[i-1, j]) / (2*h)
    dz_dy = (z[i, j+1] - z[i, j-1]) / (2*h)

    # water depth at node (i, j): H = u - z   (in the base code just u, as z = 0)
    H = u_t_1[i, j] - z[i, j]

    X_1 = (du_dx - dz_dx) * du_dx
    X_2 = H * (
        (u_t_1[i+1, j]-2*u_t_1[i, j]+ u_t_1[i-1, j]) / h**2
    )
    X_3 = (du_dy - dz_dy) * du_dy
    X_4 = H * (
        (u_t_1[i, j+1]-2*u_t_1[i, j]+ u_t_1[i, j-1]) / h**2
    )

    X = X_1 + X_2 + X_3 + X_4

    val = u_t_1[i, j] + C * (u_t_1[i, j] - u_t_2[i, j]) + g * (t**2) * X
    return val


def wave_step(center, u_t_1, u_t_2, z, t, C, g=9.81):
   x, y = center
   size = u_t_1.shape[0]
   u_new = np.full(shape = (size,size), fill_value = 2, dtype = float)

   for i in range(1, size-1):
      for j in range(1, size-1):
         u_new[i, j] = calculate_wave(i, j, u_t_1, u_t_2, z, t, C, g)

        #  r = np.sqrt((i-x)**2 + (j-y)**2)
        #  u_new[i, j] += (t*t*(2 + 2 * np.exp(-(r**2))))
        #  u_new[i, j] += (t*t*2)

   return u_new, u_t_1


def create_board(size, center, water_lvl):
    x, y = center
    delta = 10 / size
    x *= delta
    y *= delta
    board = np.zeros((size, size))
    for i in range(size):
        for j in range(size):
            r = np.sqrt((i*delta-x)**2 + (j*delta-y)**2)
            board[i, j] = 2 + 2 * np.exp(-(r**2))

    return board


# ---------------------------------------------------------------------------
# Drawing frames: time steps (PNG) and animation (GIF)
# ---------------------------------------------------------------------------

# blue = wave trough, grey = rest level, red = wave crest
WAVE_CMAP = LinearSegmentedColormap.from_list("wave", [
    "#0d366b", "#1c5cab", "#3987e5", "#86b6ef", "#cde2fb", "#f0efec",
    "#fbd5d2", "#f0968f", "#e64545", "#a72428", "#671315"])


def draw_frame(u, z, step, t, water_lvl=2, amp=0.5):
    """Draws the water level u (colours) and the seabed contours z (grey lines every 0.2 m)."""
    fig = plt.figure(figsize=(6.4, 5.2), facecolor="white")
    plt.imshow(u, cmap=WAVE_CMAP, vmin=water_lvl-amp, vmax=water_lvl+amp,
               interpolation="bilinear")
    plt.colorbar(label="water level u [m]", extend="both")
    if z.max() > 0.2:
        plt.contour(z, levels=np.arange(0.2, z.max(), 0.2),
                    colors="#0b0b0b", linewidths=0.6, alpha=0.45)
    plt.title("step %d,  t = %.2f s" % (step, step*t))
    plt.xlabel("j        (grey lines: seabed contours every 0.2 m)")
    plt.ylabel("i")
    return fig


def gif_palette():
    """Fixed 256-colour palette for the GIF animation (shared by all frames)."""
    wave = WAVE_CMAP(np.linspace(0, 1, 201))[:, :3]             # colormap colours
    gray = np.linspace(0, 1, 39)[:, None] * np.ones((1, 3))     # greys: axes, labels
    line = 0.55 * WAVE_CMAP(np.linspace(0, 1, 16))[:, :3] + 0.02    # colormap under the contours
    colors = np.rint(np.vstack([wave, gray, line]) * 255).astype(np.uint8)
    palette = Image.new("P", (1, 1))
    palette.putpalette(colors.ravel().tolist())
    return palette


def figure_to_image(fig, palette, dpi=80):
    """Converts a matplotlib figure into a PIL image (one frame of the GIF animation)."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi)
    buf.seek(0)
    return Image.open(buf).convert("RGB").quantize(palette=palette, dither=0)


def show_frame(fig):
    """In a notebook replaces the displayed frame (as the base code did)."""
    try:
        from IPython import display, get_ipython
    except ImportError:
        return
    if get_ipython() is not None:
        display.clear_output(wait=True)
        display.display(fig)


# ---------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------

def wave_simulation(size, center, iterations, t, C, water_lvl=2,
                    terrain_file="seabed.png", z_max=1.3, out_dir="steps",
                    png_every=100, gif_every=20, gif_file="animation.gif"):
    u_t_1 = create_board(size, center, water_lvl)
    u_t_2 = create_board(size, center, water_lvl)

    # seabed topography read from a file
    z = load_terrain(terrain_file, size, z_max, water_lvl)

    os.makedirs(out_dir, exist_ok=True)
    palette = gif_palette()
    gif_frames = []

    for _ in range(iterations-1):
        if _ % gif_every == 0:
            # state after _ steps, i.e. at time _*t
            fig = draw_frame(u_t_1, z, _, t, water_lvl)
            if _ % png_every == 0:
                fig.savefig(os.path.join(out_dir, "step_%04d.png" % _), dpi=100)
                show_frame(fig)
                print("step", _, "/", iterations)
            gif_frames.append(figure_to_image(fig, palette))
            plt.close(fig)

        u_t_1, u_t_2 = wave_step(center, u_t_1, u_t_2, z, t, C)

    gif_frames[0].save(gif_file, save_all=True, append_images=gif_frames[1:],
                       duration=70, loop=0)
    print("saved:", out_dir + "/step_*.png and", gif_file)

    return u_t_1


if __name__ == "__main__":
    b = wave_simulation(128, (64, 64), 2000, 0.001, 0.999,
                        terrain_file="seabed.png", z_max=1.3)
    # plt.imshow(b)
    # plt.colorbar()
    # print(b[64, 64])
    print(b[0,60])
    # print(pandas.DataFrame(b))

    print(b.shape)
    plt.plot(b[:, 10])
