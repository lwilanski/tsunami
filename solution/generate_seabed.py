# -*- coding: utf-8 -*-
"""Generates the seabed bitmap seabed.png that is read by the simulation tsunamipool.py.

The bitmap has 128 x 128 pixels in 8-bit greyscale: one pixel is one node of the
computational grid (row = index i, column = index j of the array u).
Pixel brightness encodes the seabed height above the flat bottom of the pool:

    black (0)   ->  z = 0        (full depth, 2 m of water)
    white (255) ->  z = Z_MAX    (shallowest point - still under water)

The seabed consists of three features (no islands - everything lies below the 2 m water level):
  1. a shelf, i.e. shallow water along the right-hand shore, with a wavy edge,
  2. a seamount in the upper left part of the pool,
  3. an elongated bank in the lower left part of the pool.

The bitmap can just as well be drawn in any graphics program.
"""
import numpy as np
from PIL import Image

SIZE = 128     # number of grid nodes in each direction (= bitmap size in pixels)
SIDE = 10.0    # side of the pool [m]
Z_MAX = 1.3    # seabed height corresponding to a white pixel [m]

h = SIDE / SIZE
x = np.arange(SIZE)[:, None] * h     # coordinate along the rows (index i) [m]
y = np.arange(SIZE)[None, :] * h     # coordinate along the columns (index j) [m]

# 1. shelf: the seabed rises smoothly (tanh) to 1.15 m, the shelf edge is wavy along the shore
edge = 7.7 + 0.45 * np.sin(2 * np.pi * 1.5 * x / SIDE)
shelf = 1.15 * 0.5 * (1 + np.tanh((y - edge) / 0.75))

# 2. seamount: Gaussian hill, 1.3 m high, radius about 1 m
seamount = 1.3 * np.exp(-((x - 2.5) ** 2 + (y - 2.7) ** 2) / 1.0 ** 2)

# 3. bank: elongated Gaussian hill (1.9 m x 0.6 m), 1.0 m high, rotated by 25 degrees
angle = np.deg2rad(25.0)
dx, dy = x - 7.7, y - 2.9
along = dx * np.sin(angle) + dy * np.cos(angle)
across = dx * np.cos(angle) - dy * np.sin(angle)
bank = 1.0 * np.exp(-(along / 1.9) ** 2 - (across / 0.6) ** 2)

z = shelf + seamount + bank          # seabed height [m]

# convert the heights to grey levels 0..255 and save the bitmap
grey = np.clip(np.rint(z / Z_MAX * 255), 0, 255).astype(np.uint8)
Image.fromarray(grey).save("seabed.png")   # 2D uint8 array -> greyscale image (mode "L")

print("saved seabed.png:", grey.shape, "pixels")
print("seabed height: from %.2f m to %.2f m (water level: 2 m)" % (z.min(), z.max()))
