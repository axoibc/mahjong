"""Classic tile art, drawn with pygame primitives on a large canvas."""

import math
from dataclasses import dataclass
from functools import lru_cache

import pygame

from .tiles import Face, Suit

CANVAS = (300, 400)

IVORY = (250, 245, 230)
INK = (35, 40, 48)

Color = tuple[int, int, int]


@dataclass(frozen=True)
class Palette:
    paper: Color  # gaps in the artwork, matching the tile behind it
    ink: Color
    red: Color
    green: Color
    blue: Color
    gold: Color
    pink: Color


LIGHT = Palette(
    paper=IVORY,
    ink=INK,
    red=(190, 40, 38),
    green=(24, 122, 72),
    blue=(32, 78, 150),
    gold=(214, 150, 30),
    pink=(214, 92, 130),
)
DARK = Palette(
    paper=(42, 46, 64),
    ink=(238, 240, 248),
    red=(255, 112, 104),
    green=(104, 214, 134),
    blue=(104, 180, 255),
    gold=(255, 204, 92),
    pink=(255, 142, 190),
)

_CJK_FONTS = (
    "hiraginosansgb,pingfangsc,stheitimedium,heititc,songtisc,arialunicodems,"
    "microsoftyahei,simhei,notosanscjksc,notosanscjkjp,wenquanyizenhei"
)

_L, _C, _R = 75, 150, 225
_DOT_SPOTS = {
    1: [(_C, 200)],
    2: [(_C, 110), (_C, 290)],
    3: [(_L, 95), (_C, 200), (_R, 305)],
    4: [(_L, 110), (_R, 110), (_L, 290), (_R, 290)],
    5: [(_L, 95), (_R, 95), (_C, 200), (_L, 305), (_R, 305)],
    6: [(x, y) for y in (90, 200, 310) for x in (95, 205)],
    7: [(_L, 70), (_C, 105), (_R, 140)]
    + [(x, y) for y in (230, 325) for x in (95, 205)],
    8: [(x, y) for y in (65, 155, 245, 335) for x in (95, 205)],
    9: [(x, y) for y in (85, 200, 315) for x in (_L, _C, _R)],
}
_BAMBOO_ROWS = {
    2: (1, 1), 3: (1, 2), 4: (2, 2), 5: (2, 1, 2),
    6: (3, 3), 7: (1, 3, 3), 8: (4, 4), 9: (3, 3, 3),
}
_NUMERALS = "一二三四五六七八九"
_WINDS = (("東", "E"), ("南", "S"), ("西", "W"), ("北", "N"))
_FLOWERS = (("梅", "Pl", "pink"), ("蘭", "Or", "blue"), ("菊", "Ch", "gold"), ("竹", "Ba", "green"))
_SEASONS = (("春", "Sp", "green"), ("夏", "Su", "red"), ("秋", "Au", "gold"), ("冬", "Wi", "blue"))


@lru_cache(maxsize=1)
def _cjk_path() -> str | None:
    return pygame.font.match_font(_CJK_FONTS)


@lru_cache(maxsize=32)
def _font(size: int, cjk: bool) -> pygame.font.Font:
    return pygame.font.Font(_cjk_path() if cjk else None, size)


def latin_font(size: int) -> pygame.font.Font:
    return _font(size, False)


def _text(surf, chinese: str, latin: str, center, size: int, color) -> None:
    """Draw the Chinese glyph, or the Latin label if no CJK font is installed."""
    cjk = _cjk_path() is not None
    image = _font(size, cjk).render(chinese if cjk else latin, True, color)
    # Centre on visible ink: CJK fonts carry uneven vertical padding.
    ink = image.get_bounding_rect()
    surf.blit(image, (center[0] - ink.centerx, center[1] - ink.centery))


def _corner(surf, pal: Palette, label: str) -> None:
    surf.blit(latin_font(66).render(label, True, pal.ink), (14, 10))


def _dot(surf, pal: Palette, center, radius: int, color) -> None:
    pygame.draw.circle(surf, color, center, radius)
    pygame.draw.circle(surf, pal.paper, center, int(radius * 0.72))
    pygame.draw.circle(surf, color, center, int(radius * 0.48))


def _draw_dots(surf, pal: Palette, rank: int) -> None:
    if rank == 1:
        _dot(surf, pal, (_C, 200), 105, pal.blue)
        for i in range(8):
            angle = i * math.pi / 4
            spot = (_C + 62 * math.cos(angle), 200 + 62 * math.sin(angle))
            pygame.draw.circle(surf, pal.green, spot, 10)
        pygame.draw.circle(surf, pal.red, (_C, 200), 26)
        return
    radius = {2: 62, 3: 50, 4: 54, 5: 46, 6: 46, 7: 40, 8: 38, 9: 36}[rank]
    for i, spot in enumerate(_DOT_SPOTS[rank]):
        _dot(surf, pal, spot, radius, (pal.blue, pal.green, pal.red)[i % 3])


def _stick(surf, pal: Palette, cx: float, cy: float, height: float, color) -> None:
    rect = pygame.Rect(0, 0, 30, height)
    rect.center = (cx, cy)
    pygame.draw.rect(surf, color, rect, border_radius=14)
    for y in (rect.top + 9, rect.centery, rect.bottom - 9):
        knot = pygame.Rect(0, 0, 40, 13)
        knot.center = (cx, y)
        pygame.draw.rect(surf, color, knot, border_radius=6)
    pygame.draw.line(surf, pal.paper, (cx, rect.top + 26), (cx, rect.centery - 14), 5)
    pygame.draw.line(surf, pal.paper, (cx, rect.centery + 14), (cx, rect.bottom - 26), 5)


def _draw_bird(surf, pal: Palette) -> None:
    for i, color in enumerate((pal.blue, pal.green, pal.red)):  # tail feathers
        pygame.draw.line(surf, color, (140, 235), (55 + i * 32, 345 + i * 8), 18)
        pygame.draw.circle(surf, color, (55 + i * 32, 345 + i * 8), 17)
    pygame.draw.ellipse(surf, pal.green, (85, 150, 150, 120))
    pygame.draw.ellipse(surf, pal.blue, (98, 178, 95, 62))
    pygame.draw.polygon(surf, pal.green, [(180, 175), (232, 200), (226, 110), (180, 110)])
    pygame.draw.circle(surf, pal.green, (203, 108), 38)
    pygame.draw.polygon(surf, pal.gold, [(236, 94), (280, 112), (236, 124)])
    pygame.draw.circle(surf, pal.paper, (212, 100), 11)
    pygame.draw.circle(surf, pal.ink, (214, 100), 6)
    for x in (165, 195):
        pygame.draw.line(surf, pal.red, (x, 262), (x + 8, 330), 9)


def _draw_bamboo(surf, pal: Palette, rank: int) -> None:
    if rank == 1:
        _draw_bird(surf, pal)
        return
    rows = _BAMBOO_ROWS[rank]
    pitch = 330 / len(rows)
    for r, count in enumerate(rows):
        cy = 35 + pitch * (r + 0.5)
        gap = 58 if count == 4 else 72
        for c in range(count):
            cx = _C + (c - (count - 1) / 2) * gap
            accent = count % 2 == 1 and c == count // 2 and rank in (5, 7, 9)
            _stick(surf, pal, cx, cy, pitch - 16, pal.red if accent else pal.green)


def _draw_dragon(surf, pal: Palette, rank: int) -> None:
    if rank == 1:
        _text(surf, "中", "R", (_C, 200), 230, pal.red)
    elif rank == 2:
        _text(surf, "發", "G", (_C, 200), 230, pal.green)
    else:
        pygame.draw.rect(surf, pal.blue, (50, 60, 200, 280), 20, border_radius=12)
        pygame.draw.rect(surf, pal.blue, (84, 94, 132, 212), 7, border_radius=6)


def _draw_flower(surf, pal: Palette, rank: int) -> None:
    chinese, latin, name = _FLOWERS[rank - 1]
    color = getattr(pal, name)
    for i in range(6):
        angle = i * math.pi / 3 - math.pi / 2
        petal = (_C + 50 * math.cos(angle), 150 + 50 * math.sin(angle))
        pygame.draw.circle(surf, color, petal, 33)
    pygame.draw.circle(surf, pal.paper, (_C, 150), 30)
    pygame.draw.circle(surf, pal.gold if color != pal.gold else pal.red, (_C, 150), 22)
    _text(surf, chinese, latin, (_C, 315), 105, pal.ink)


def _draw_season(surf, pal: Palette, rank: int) -> None:
    chinese, latin, name = _SEASONS[rank - 1]
    color = getattr(pal, name)
    pygame.draw.circle(surf, color, (_C, 215), 118)
    _text(surf, chinese, latin, (_C, 215), 150, pal.paper)


def paint(face: Face, pal: Palette) -> pygame.Surface:
    surf = pygame.Surface(CANVAS, pygame.SRCALPHA)
    rank = face.rank
    match face.suit:
        case Suit.DOTS:
            _draw_dots(surf, pal, rank)
        case Suit.BAMBOO:
            _draw_bamboo(surf, pal, rank)
        case Suit.CHARACTERS:
            _text(surf, _NUMERALS[rank - 1], str(rank), (_C + 15, 115), 135, pal.ink)
            _text(surf, "萬", "wan", (_C, 285), 155, pal.red)
            _corner(surf, pal, str(rank))
        case Suit.WIND:
            _text(surf, *_WINDS[rank - 1], (_C, 220), 210, pal.ink)
            _corner(surf, pal, _WINDS[rank - 1][1])
        case Suit.DRAGON:
            _draw_dragon(surf, pal, rank)
        case Suit.FLOWER:
            _draw_flower(surf, pal, rank)
            _corner(surf, pal, str(rank))
        case Suit.SEASON:
            _draw_season(surf, pal, rank)
            _corner(surf, pal, str(rank))
    return surf
