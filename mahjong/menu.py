"""The layout picker shown over the board."""

import pygame

from .faces import IVORY
from .layout import LAYOUTS, Layout
from .tilesets import Tileset
from .view import SELECTED, Geometry, draw_key

CARD = (250, 190)
GAP = 16
PER_ROW = 3
TITLE_HEIGHT = 56
PANEL = (15, 56, 48)
CARD_COLOR = (34, 104, 88)
CARD_HOVER = (48, 134, 113)


def card_rects(window: tuple[int, int]) -> list[tuple[Layout, pygame.Rect]]:
    rows = -(-len(LAYOUTS) // PER_ROW)
    width = PER_ROW * CARD[0] + (PER_ROW - 1) * GAP
    height = rows * CARD[1] + (rows - 1) * GAP
    left = (window[0] - width) // 2
    top = (window[1] - height + TITLE_HEIGHT) // 2
    return [
        (
            layout,
            pygame.Rect(
                left + (i % PER_ROW) * (CARD[0] + GAP),
                top + (i // PER_ROW) * (CARD[1] + GAP),
                *CARD,
            ),
        )
        for i, layout in enumerate(LAYOUTS)
    ]


def panel_rect(window: tuple[int, int]) -> pygame.Rect:
    rects = [rect for _, rect in card_rects(window)]
    panel = rects[0].unionall(rects).inflate(40, 40)
    panel.top -= TITLE_HEIGHT
    panel.height += TITLE_HEIGHT
    return panel


class Menu:
    def __init__(self) -> None:
        self._font = pygame.font.Font(None, 25)
        self._title = pygame.font.Font(None, 42)

    def draw(self, screen, current: Layout, tileset: Tileset, mouse) -> None:
        shade = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 130))
        screen.blit(shade, (0, 0))

        cards = card_rects(screen.get_size())
        panel = panel_rect(screen.get_size())
        pygame.draw.rect(screen, PANEL, panel, border_radius=16)
        title = self._title.render("Choose a layout", True, IVORY)
        screen.blit(title, title.get_rect(center=(panel.centerx, panel.top + 38)))

        for number, (layout, rect) in enumerate(cards, start=1):
            color = CARD_HOVER if rect.collidepoint(mouse) else CARD_COLOR
            pygame.draw.rect(screen, color, rect, border_radius=10)
            if layout == current:
                pygame.draw.rect(screen, SELECTED, rect, 3, border_radius=10)
            self._draw_preview(screen, layout, tileset, rect)
            text = f"{number}. {layout.name} ({len(layout.positions)} tiles)"
            label = self._font.render(text, True, IVORY)
            screen.blit(label, label.get_rect(center=(rect.centerx, rect.bottom - 20)))

    @staticmethod
    def _draw_preview(
        screen, layout: Layout, tileset: Tileset, card: pygame.Rect
    ) -> None:
        area = pygame.Rect(card.x + 12, card.y + 12, card.width - 24, card.height - 50)
        geo = Geometry.fit_area(area, layout)
        for pos in sorted(layout.positions, key=draw_key):
            rect = geo.rect(pos)
            pygame.draw.rect(screen, tileset.side, rect.move(geo.depth, geo.depth))
            pygame.draw.rect(screen, tileset.free, rect)
            pygame.draw.rect(screen, tileset.outline, rect, 1)
