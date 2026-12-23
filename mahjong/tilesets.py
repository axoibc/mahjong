"""Available tilesets: colours for the artwork and for the tile itself."""

from dataclasses import dataclass
from functools import lru_cache

import pygame

from .faces import DARK, LIGHT, Color, Palette, paint
from .tiles import Face


@dataclass(frozen=True)
class Tileset:
    name: str
    palette: Palette
    free: Color
    hover: Color
    blocked: Color
    selected: Color
    hinted: Color
    side: Color
    side_low: Color
    outline: Color


CLASSIC = Tileset(
    name="Classic",
    palette=LIGHT,
    free=LIGHT.paper,
    hover=(255, 253, 244),
    blocked=(214, 208, 190),
    selected=(255, 206, 92),
    hinted=(134, 212, 236),
    side=(168, 150, 110),
    side_low=(40, 104, 74),
    outline=(88, 78, 58),
)
MIDNIGHT = Tileset(
    name="Midnight",
    palette=DARK,
    free=DARK.paper,
    hover=(60, 66, 90),
    blocked=(19, 21, 29),
    selected=(150, 98, 14),
    hinted=(20, 98, 142),
    side=(80, 87, 114),
    side_low=(12, 13, 20),
    outline=(6, 7, 11),
)
TILESETS = (CLASSIC, MIDNIGHT)


@lru_cache(maxsize=512)
def face_image(tileset: Tileset, face: Face, size: tuple[int, int]) -> pygame.Surface:
    return pygame.transform.smoothscale(paint(face, tileset.palette), size)
