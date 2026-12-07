#!/usr/bin/env python3
"""Prepare the unlettered South Euboean Gulf plate from public elevation tiles."""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from math import cos, floor, pi, radians
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from graphic_book.render_passage_1_31_1_relief import TILE_SIZE, ZOOM, fetch_tile, mercator
from graphic_book.render_passage_1_31_5 import ASSETS, EAST, MAP, NORTH, WEST

SIZE = (MAP[2] - MAP[0], MAP[3] - MAP[1])
LEFT, TOP = mercator(WEST, NORTH)
RIGHT, _ = mercator(EAST, NORTH)
BOTTOM = TOP + (RIGHT - LEFT) * SIZE[1] / SIZE[0]
GROUND_METRES_PER_PIXEL = (EAST - WEST) * pi / 180 * 6378137 * cos(radians(38.12)) / SIZE[0]
OUTPUT = ASSETS / "euboean_gulf_relief.png"


def elevation_window(zoom: int) -> np.ndarray:
    """Retrieve and resample the same Mercator window used by the local labels."""
    factor = 2 ** (ZOOM - zoom)
    left, top, right, bottom = (value / factor for value in (LEFT, TOP, RIGHT, BOTTOM))
    x_start, y_start = floor(left / TILE_SIZE), floor(top / TILE_SIZE)
    x_end, y_end = floor(right / TILE_SIZE), floor(bottom / TILE_SIZE)
    mosaic = np.empty(
        ((y_end - y_start + 1) * TILE_SIZE, (x_end - x_start + 1) * TILE_SIZE),
        dtype=np.float32,
    )
    tiles = [(x, y) for y in range(y_start, y_end + 1) for x in range(x_start, x_end + 1)]
    with ThreadPoolExecutor(max_workers=5) as executor:
        for (x, y), elevation in executor.map(lambda tile: fetch_tile(zoom, tile), tiles):
            col, row = (x - x_start) * TILE_SIZE, (y - y_start) * TILE_SIZE
            mosaic[row:row + TILE_SIZE, col:col + TILE_SIZE] = elevation
    bounds = (left - x_start * TILE_SIZE, top - y_start * TILE_SIZE,
              right - x_start * TILE_SIZE, bottom - y_start * TILE_SIZE)
    print(f"Aligned {len(tiles)} public elevation tiles at zoom {zoom}.")
    with Image.fromarray(mosaic) as terrain:
        return np.asarray(terrain.transform(SIZE, Image.Transform.EXTENT, bounds, Image.Resampling.BICUBIC))


def make_relief() -> None:
    """Save a shaded, continuous-tone land and bathymetric raster."""
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    elevation = elevation_window(11)
    bathymetry = elevation_window(9)
    dy, dx = np.gradient(elevation, GROUND_METRES_PER_PIXEL)
    shade = (0.71 + 0.48 * dx + 0.51 * dy) / np.sqrt(1 + dx**2 + dy**2) - 0.71
    heights = (0, 140, 430, 850, 1500)
    land_ramp = ((202, 202, 174), (182, 190, 159), (144, 166, 147), (174, 179, 155), (228, 219, 187))
    land = np.stack([np.interp(elevation, heights, channel) for channel in zip(*land_ramp)], axis=-1)
    land += np.clip(shade, -0.39, 0.31)[..., None] * 117
    depths = (0, 14, 48, 120, 280)
    sea_ramp = ((140, 181, 178), (109, 164, 166), (86, 139, 153), (69, 116, 141), (55, 96, 126))
    sea = np.stack([np.interp(-bathymetry, depths, channel) for channel in zip(*sea_ramp)], axis=-1)
    shore = np.clip(elevation * 0.54 + 0.32, 0, 1)[..., None]
    raster = np.clip(land * shore + sea * (1 - shore), 0, 255).astype(np.uint8)
    Image.fromarray(raster).save(OUTPUT, dpi=(300, 300))


if __name__ == "__main__":
    make_relief()
