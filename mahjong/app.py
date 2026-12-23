"""Pygame event loop: turns input into Game actions."""

import random
from dataclasses import replace

import pygame

from .game import Game, Status
from .layout import LAYOUTS, TURTLE, Layout, Position
from .menu import Menu, card_rects, panel_rect
from .tiles import Face
from .tilesets import CLASSIC, TILESETS
from .view import Geometry, View, button_rects

WINDOW = (1200, 860)
MIN_WINDOW = (960, 620)
FPS = 60
FADE_SECONDS = 0.25

KEYS = {
    pygame.K_n: "new",
    pygame.K_u: "undo",
    pygame.K_z: "undo",
    pygame.K_h: "hint",
    pygame.K_s: "shuffle",
    pygame.K_l: "layouts",
    pygame.K_t: "tileset",
    pygame.K_ESCAPE: "deselect",
}


class App:
    def __init__(self, rng: random.Random | None = None) -> None:
        self.rng = rng or random.Random()
        self.layout = TURTLE
        self.tileset = CLASSIC
        self.game = Game.new(self.rng, self.layout)
        self.seconds = 0.0
        self.view = View()
        self.menu = Menu()
        self.menu_open = False
        self.fading: list[tuple[Position, Face, float]] = []

    def start(self, layout: Layout) -> None:
        self.layout = layout
        self.game = Game.new(self.rng, layout)
        self.seconds = 0.0
        self.fading = []
        self.menu_open = False

    def act(self, action: str) -> None:
        self.fading = []
        if action == "new":
            self.start(self.layout)
        elif action == "undo":
            self.game = self.game.undo()
        elif action == "hint":
            self.game = self.game.show_hint()
        elif action == "shuffle":
            self.game = self.game.shuffle(self.rng)
        elif action == "deselect":
            self.game = self.game.deselect()
        elif action == "layouts":
            self.menu_open = True
        elif action == "tileset":
            following = TILESETS.index(self.tileset) + 1
            self.tileset = TILESETS[following % len(TILESETS)]
            self.game = replace(self.game, message=f"{self.tileset.name} tiles")

    def click(self, point: tuple[int, int], window: tuple[int, int]) -> None:
        for name, rect in button_rects().items():
            if rect.collidepoint(point):
                self.act(name)
                return
        before = self.game.board
        pos = Geometry.fit(window, self.layout).tile_at(before.tiles, point)
        if pos is None:
            self.game = self.game.deselect()
            return
        self.game = self.game.click(pos)
        self.fading = self.fading + [
            (p, face, 1.0)
            for p, face in before.tiles.items()
            if p not in self.game.board.tiles
        ]

    def choose(self, layout: Layout) -> None:
        """Switch layout; picking the current one just returns to the game."""
        if layout == self.layout:
            self.menu_open = False
        else:
            self.start(layout)

    def handle_menu(self, event: pygame.Event, window: tuple[int, int]) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for layout, rect in card_rects(window):
                if rect.collidepoint(event.pos):
                    self.choose(layout)
                    return
            if not panel_rect(window).collidepoint(event.pos):
                self.menu_open = False
        elif event.type == pygame.KEYDOWN:
            choice = event.key - pygame.K_1
            if 0 <= choice < len(LAYOUTS):
                self.choose(LAYOUTS[choice])
            elif event.key in (pygame.K_ESCAPE, pygame.K_l):
                self.menu_open = False

    def handle(self, event: pygame.Event, window: tuple[int, int]) -> None:
        if self.menu_open:
            self.handle_menu(event, window)
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.click(event.pos, window)
        elif event.type == pygame.KEYDOWN and event.key in KEYS:
            self.act(KEYS[event.key])

    def tick(self, dt: float) -> None:
        if self.game.status is not Status.WON and not self.menu_open:
            self.seconds += dt
        self.fading = [
            (p, face, opacity - dt / FADE_SECONDS)
            for p, face, opacity in self.fading
            if opacity > dt / FADE_SECONDS
        ]

    def draw(self, screen: pygame.Surface, mouse: tuple[int, int]) -> None:
        board_mouse = (-1, -1) if self.menu_open else mouse
        self.view.draw(
            screen,
            self.game,
            self.layout,
            self.tileset,
            self.seconds,
            board_mouse,
            self.fading,
        )
        if self.menu_open:
            self.menu.draw(screen, self.layout, self.tileset, mouse)


def main() -> None:
    pygame.init()
    window = pygame.Window("Mahjong Solitaire", WINDOW, resizable=True)
    window.minimum_size = MIN_WINDOW
    app = App()
    clock = pygame.time.Clock()
    running = True
    while running:
        screen = window.get_surface()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            else:
                app.handle(event, screen.get_size())
        app.tick(clock.tick(FPS) / 1000)
        app.draw(screen, pygame.mouse.get_pos())
        window.flip()
    window.destroy()
    pygame.quit()
