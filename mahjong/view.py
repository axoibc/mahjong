"""Window geometry, hit-testing and drawing."""

from dataclasses import dataclass

import pygame

from .faces import INK, IVORY
from .game import Game, Status
from .layout import Layout, Position
from .tiles import Face
from .tilesets import Tileset, face_image

FELT = (22, 78, 66)
PANEL = (15, 56, 48)
BUTTON = (34, 104, 88)
BUTTON_HOVER = (48, 134, 113)
TEXT = (238, 236, 222)
SELECTED = (255, 206, 92)

TOP_BAR = 60
STATUS_BAR = 44
MARGIN = 24
BUTTON_GAP = 8
# action, label, width
BUTTONS = (
    ("new", "New (N)", 84),
    ("undo", "Undo (U)", 92),
    ("hint", "Hint (H)", 84),
    ("shuffle", "Shuffle (S)", 108),
    ("layouts", "Layouts (L)", 112),
    ("tileset", "Tiles (T)", 88),
)

MAX_TILE_W = 96


@dataclass(frozen=True)
class Geometry:
    """Maps board positions to pixels for a given window size."""

    tile_w: int
    tile_h: int
    depth: int
    origin: tuple[int, int]

    @classmethod
    def fit(cls, window: tuple[int, int], layout: Layout) -> "Geometry":
        height = window[1] - TOP_BAR - STATUS_BAR - 2 * MARGIN
        area = pygame.Rect(
            MARGIN, TOP_BAR + MARGIN, max(1, window[0] - 2 * MARGIN), max(1, height)
        )
        return cls.fit_area(area, layout)

    @classmethod
    def fit_area(cls, area: pygame.Rect, layout: Layout) -> "Geometry":
        # Each level leans up and left by `depth`, about an eighth of a tile.
        lean = 0.13 * (layout.top_level + 1)
        tile_w = min(
            area.width / (layout.cols + lean),
            area.height / (layout.rows + lean * 0.75) * 0.75,
            MAX_TILE_W,
        )
        tile_w = max(4, int(tile_w))
        tile_h = int(tile_w / 0.75)
        depth = max(1, round(tile_w * 0.12))
        shift = (layout.top_level - 1) * depth / 2
        left = area.centerx - layout.cols * tile_w / 2 + shift
        top = area.centery - layout.rows * tile_h / 2 + shift
        return cls(tile_w, tile_h, depth, (int(left), int(top)))

    def rect(self, pos: Position) -> pygame.Rect:
        return pygame.Rect(
            self.origin[0] + pos.x * self.tile_w // 2 - pos.z * self.depth,
            self.origin[1] + pos.y * self.tile_h // 2 - pos.z * self.depth,
            self.tile_w,
            self.tile_h,
        )

    def tile_at(self, positions, point: tuple[int, int]) -> Position | None:
        for pos in sorted(positions, key=draw_key, reverse=True):
            face = self.rect(pos)
            side = face.move(self.depth, self.depth)
            if face.collidepoint(point) or side.collidepoint(point):
                return pos
        return None


def draw_key(pos: Position) -> tuple[int, int, int]:
    """Back to front: lower layers first, then towards the bottom right."""
    return (pos.z, pos.x + pos.y, pos.x)


def button_rects() -> dict[str, pygame.Rect]:
    rects = {}
    left = MARGIN
    for name, _, width in BUTTONS:
        rects[name] = pygame.Rect(left, 12, width, 36)
        left += width + BUTTON_GAP
    return rects


def format_time(seconds: float) -> str:
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes}:{secs:02d}"


class View:
    def __init__(self) -> None:
        self._font = pygame.font.Font(None, 25)
        self._big = pygame.font.Font(None, 76)

    def draw(
        self,
        screen,
        game: Game,
        layout: Layout,
        tileset: Tileset,
        seconds: float,
        mouse,
        fading,
    ) -> None:
        """`fading` is a list of (position, face, opacity 0-1) being removed."""
        geo = Geometry.fit(screen.get_size(), layout)
        screen.fill(FELT)
        hovered = geo.tile_at(game.board.tiles, mouse)
        for pos in sorted(game.board.tiles, key=draw_key):
            color = self._tile_color(tileset, game, pos, hovered)
            face = game.board.tiles[pos]
            self._draw_tile(screen, geo, tileset, geo.rect(pos), face, color)
        for pos, face, opacity in fading:
            self._draw_fading(screen, geo, tileset, pos, face, opacity)
        self._draw_top_bar(screen, game, seconds, mouse)
        self._draw_status(screen, game)
        if game.status is not Status.PLAYING and not fading:
            self._draw_banner(screen, game, seconds)

    @staticmethod
    def _tile_color(
        tileset: Tileset, game: Game, pos: Position, hovered: Position | None
    ):
        if pos == game.selected:
            return tileset.selected
        if game.hint and pos in game.hint:
            return tileset.hinted
        if pos not in game.board.free:
            return tileset.blocked
        return tileset.hover if pos == hovered else tileset.free

    @staticmethod
    def _draw_tile(
        surf, geo: Geometry, tileset: Tileset, rect: pygame.Rect, face: Face, color
    ) -> None:
        radius = max(2, geo.tile_w // 10)
        d = geo.depth
        for step in range(d, 0, -1):
            side = tileset.side_low if step > d / 2 else tileset.side
            pygame.draw.rect(surf, side, rect.move(step, step), border_radius=radius)
        pygame.draw.rect(surf, color, rect, border_radius=radius)
        pygame.draw.rect(surf, tileset.outline, rect, 1, border_radius=radius)
        art = rect.inflate(-geo.tile_w // 7, -geo.tile_h // 7)
        surf.blit(face_image(tileset, face, art.size), art)

    def _draw_fading(self, screen, geo, tileset, pos, face, opacity: float) -> None:
        rect = geo.rect(pos)
        size = (rect.width + geo.depth, rect.height + geo.depth)
        layer = pygame.Surface(size, pygame.SRCALPHA)
        local = rect.move(-rect.x, -rect.y)
        self._draw_tile(layer, geo, tileset, local, face, tileset.selected)
        layer.set_alpha(int(255 * opacity))
        screen.blit(layer, rect)

    def _draw_top_bar(self, screen, game: Game, seconds: float, mouse) -> None:
        pygame.draw.rect(screen, PANEL, (0, 0, screen.get_width(), TOP_BAR))
        labels = {name: label for name, label, _ in BUTTONS}
        for name, rect in button_rects().items():
            color = BUTTON_HOVER if rect.collidepoint(mouse) else BUTTON
            pygame.draw.rect(screen, color, rect, border_radius=8)
            image = self._font.render(labels[name], True, TEXT)
            screen.blit(image, image.get_rect(center=rect.center))
        info = (
            f"Tiles {len(game.board.tiles)}    Moves {len(game.board.moves)}"
            f"    Time {format_time(seconds)}"
        )
        image = self._font.render(info, True, TEXT)
        right = screen.get_width() - MARGIN
        screen.blit(image, image.get_rect(midright=(right, TOP_BAR // 2)))

    def _draw_status(self, screen, game: Game) -> None:
        width, height = screen.get_size()
        image = self._font.render(game.message, True, TEXT)
        screen.blit(image, image.get_rect(center=(width // 2, height - STATUS_BAR // 2)))

    def _draw_banner(self, screen, game: Game, seconds: float) -> None:
        if game.status is Status.WON:
            title = "You win!"
            detail = (
                f"Time {format_time(seconds)}   Hints {game.hints_used}   "
                f"Shuffles {game.shuffles_used}   Press N for a new game"
            )
        else:
            title = "No moves left"
            detail = "Undo (U), shuffle (S) or start a new game (N)"
        box = pygame.Rect(0, 0, 640, 170)
        box.center = screen.get_rect().center
        pygame.draw.rect(screen, IVORY, box, border_radius=16)
        pygame.draw.rect(screen, SELECTED, box, 5, border_radius=16)
        for font, text, dy in ((self._big, title, -26), (self._font, detail, 42)):
            image = font.render(text, True, INK)
            screen.blit(image, image.get_rect(center=(box.centerx, box.centery + dy)))
