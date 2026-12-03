#!/usr/bin/env python3
"""Prepare the unlabelled Attica relief plate from Mapzen's public DEM tiles."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from math import asinh, cos, floor, pi, radians, tan
from pathlib import Path
from time import sleep
from urllib.error import HTTPError
from urllib.request import urlopen

import numpy as np
from PIL import Image

OUTPUT = Path(__file__).resolve().parent / "assets/generated/1_31_1/attica_relief.png"
SIZE = (1900, 1060)
ZOOM = 12
SEA_ZOOM = 10
TILE_SIZE = 256
WORLD_SIZE = TILE_SIZE * 2**ZOOM
WEST, EAST, NORTH = 23.625, 24.100, 37.993
TERRAIN = "https://elevation-tiles-prod.s3.us-east-1.amazonaws.com/terrarium"


def mercator(lon: float, lat: float) -> tuple[float, float]:
    """Return global Web Mercator pixel coordinates at the source zoom."""
    return (lon + 180) * WORLD_SIZE / 360, (1 - asinh(tan(radians(lat))) / pi) * WORLD_SIZE / 2


LEFT, TOP = mercator(WEST, NORTH)
RIGHT, _ = mercator(EAST, NORTH)
BOTTOM = TOP + (RIGHT - LEFT) * SIZE[1] / SIZE[0]
GROUND_METRES_PER_PIXEL = (EAST - WEST) * pi / 180 * 6378137 * cos(radians(37.885)) / SIZE[0]


def plate_point(lon: float, lat: float) -> tuple[int, int]:
    """Project a gazetteer point into the uncropped relief raster."""
    x, y = mercator(lon, lat)
    return round((x - LEFT) * SIZE[0] / (RIGHT - LEFT)), round((y - TOP) * SIZE[1] / (BOTTOM - TOP))


def fetch_tile(zoom: int, point: tuple[int, int]) -> tuple[tuple[int, int], np.ndarray]:
    """Load one public Terrarium tile, without AWS authentication."""
    x, y = point
    url = f"{TERRAIN}/{zoom}/{x}/{y}.png"
    for attempt in range(3):
        try:
            with urlopen(url, timeout=30) as response:
                content = response.read()
            break
        except HTTPError as exc:
            if attempt == 2 or exc.code not in {502, 503, 504}:
                raise
            sleep(2**attempt)
    with Image.open(BytesIO(content)) as tile:
        rgb = np.asarray(tile.convert("RGB"), dtype=np.float32)
    return point, rgb[:, :, 0] * 256 + rgb[:, :, 1] + rgb[:, :, 2] / 256 - 32768


def elevation_window(zoom: int) -> np.ndarray:
    """Decode and align a set of Web Mercator tiles to the page's exact bounds."""
    scale = 2**(ZOOM - zoom)
    left, top, right, bottom = (bound / scale for bound in (LEFT, TOP, RIGHT, BOTTOM))
    first_x, first_y = floor(left / TILE_SIZE), floor(top / TILE_SIZE)
    last_x, last_y = floor(right / TILE_SIZE), floor(bottom / TILE_SIZE)
    heights = np.empty(
        ((last_y - first_y + 1) * TILE_SIZE, (last_x - first_x + 1) * TILE_SIZE),
        dtype=np.float32,
    )
    points = [(x, y) for y in range(first_y, last_y + 1) for x in range(first_x, last_x + 1)]
    with ThreadPoolExecutor(max_workers=3) as executor:
        for (x, y), tile in executor.map(lambda point: fetch_tile(zoom, point), points):
            row, column = (y - first_y) * TILE_SIZE, (x - first_x) * TILE_SIZE
            heights[row : row + TILE_SIZE, column : column + TILE_SIZE] = tile

    window = (left - first_x * TILE_SIZE, top - first_y * TILE_SIZE,
              right - first_x * TILE_SIZE, bottom - first_y * TILE_SIZE)
    print(f"Aligned {len(points)} public DEM tiles at zoom {zoom}")
    with Image.fromarray(heights) as dem:
        return np.asarray(dem.transform(SIZE, Image.Transform.EXTENT, window, Image.Resampling.BICUBIC))


def make_relief() -> None:
    """Shade land at detailed zoom and use coarser bathymetry offshore."""
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    height = elevation_window(ZOOM)
    sea_floor = elevation_window(SEA_ZOOM)

    dy, dx = np.gradient(height, GROUND_METRES_PER_PIXEL)
    shade = (0.72 + 0.49 * dx + 0.49 * dy) / np.sqrt(1 + dx**2 + dy**2) - 0.72
    ramp = (0, 95, 260, 620, 1050)
    colours = ((193, 197, 167), (179, 187, 152), (153, 172, 144), (191, 192, 163), (234, 220, 191))
    land = np.stack([np.interp(height, ramp, c) for c in zip(*colours)], axis=-1)
    land += np.clip(shade, -0.36, 0.33)[..., None] * 108

    depths = (0, 15, 55, 160, 300)
    water_colours = ((111, 158, 155), (88, 139, 143), (67, 119, 131), (49, 98, 116), (32, 77, 100))
    sea = np.stack([np.interp(-sea_floor, depths, c) for c in zip(*water_colours)], axis=-1)
    shore = np.clip(height * 0.55 + 0.30, 0, 1)[..., None]
    rgb = np.clip(land * shore + sea * (1 - shore), 0, 255).astype(np.uint8)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgb).save(OUTPUT, dpi=(300, 300))
    print(f"Wrote {OUTPUT.name}")


if __name__ == "__main__":
    make_relief()
