import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import random

import pygame
import pytest

from mahjong.app import MIN_WINDOW, App, main
from mahjong.deal import deal
from mahjong.faces import _font
from mahjong.game import Status
from mahjong.layout import LAYOUTS, TURTLE, Position
from mahjong.menu import card_rects, panel_rect
from mahjong.tiles import full_set
from mahjong.tilesets import TILESETS, face_image
from mahjong.view import MARGIN, STATUS_BAR, TOP_BAR, Geometry, button_rects, format_time

SIZE = (1200, 860)


@pytest.fixture(scope="module", autouse=True)
def pygame_session():
    # Once per module: faces.py caches fonts, which die with pygame.quit().
    pygame.init()
    yield
    pygame.quit()


@pytest.fixture
def app():
    return App(random.Random(5))


def visible_point(geo, tiles, pos):
    """A pixel where `pos` is topmost, as a player would click."""
    rect = geo.rect(pos)
    return next(
        (x, y)
        for x in range(rect.left + 1, rect.right, 4)
        for y in range(rect.top + 1, rect.bottom, 4)
        if geo.tile_at(tiles, (x, y)) == pos
    )


@pytest.mark.parametrize("size", [MIN_WINDOW, SIZE, (1920, 1080), (900, 1400)])
@pytest.mark.parametrize("layout", LAYOUTS, ids=lambda la: la.name)
def test_board_fits_between_bars(size, layout):
    geo = Geometry.fit(size, layout)
    area = pygame.Rect(0, TOP_BAR, size[0], size[1] - TOP_BAR - STATUS_BAR)
    for pos in layout.positions:
        rect = geo.rect(pos)
        assert area.contains(rect.union(rect.move(geo.depth, geo.depth)))


def test_click_hits_top_of_stack():
    geo = Geometry.fit(SIZE, TURTLE)
    top = Position(13, 7, 4)
    assert geo.tile_at(TURTLE.positions, geo.rect(top).center) == top


def test_click_on_visible_side_edge_hits_that_tile():
    geo = Geometry.fit(SIZE, TURTLE)
    top = Position(13, 7, 4)
    rect = geo.rect(top)
    assert geo.tile_at(TURTLE.positions, (rect.right + 1, rect.centery)) == top


def test_play_whole_game_with_mouse(app):
    _, solution = deal(random.Random(5))  # same seed as the app
    geo = Geometry.fit(SIZE, TURTLE)
    screen = pygame.Surface(SIZE)
    for pair in solution:
        for pos in pair:
            app.click(visible_point(geo, app.game.board.tiles, pos), SIZE)
        app.draw(screen, (0, 0))
        app.tick(0.1)
    assert app.game.status is Status.WON
    stopped = app.seconds
    app.tick(1)
    app.draw(screen, (0, 0))
    assert app.seconds == stopped


def test_keys_and_buttons(app):
    app.handle(pygame.Event(pygame.KEYDOWN, key=pygame.K_h), SIZE)
    assert app.game.hint
    app.click(button_rects()["shuffle"].center, SIZE)
    assert app.game.shuffles_used == 1
    app.click(button_rects()["undo"].center, SIZE)
    assert not app.game.history
    app.tick(5)
    app.handle(pygame.Event(pygame.KEYDOWN, key=pygame.K_n), SIZE)
    assert app.seconds == 0


def test_clicking_felt_deselects(app):
    pos = next(iter(app.game.board.free))
    geo = Geometry.fit(SIZE, TURTLE)
    app.click(visible_point(geo, app.game.board.tiles, pos), SIZE)
    assert app.game.selected == pos
    app.click((3, SIZE[1] - 3), SIZE)
    assert app.game.selected is None


@pytest.mark.parametrize("tileset", TILESETS, ids=lambda t: t.name)
def test_every_face_has_distinct_art(tileset):
    images = {pygame.image.tobytes(face_image(tileset, f, (60, 80)), "RGBA") for f in set(full_set())}
    assert len(images) == len(set(full_set())) == 42


def test_format_time():
    assert format_time(125.9) == "2:05"


def test_main_runs_until_quit():
    pygame.init()
    pygame.event.post(pygame.Event(pygame.QUIT))
    main()
    _font.cache_clear()  # main() quit pygame, which invalidates cached fonts
    pygame.init()


def key(code):
    return pygame.Event(pygame.KEYDOWN, key=code)


@pytest.mark.parametrize("index", range(len(LAYOUTS)))
def test_choose_layout_by_click_and_by_key(app, index):
    layout, rect = card_rects(SIZE)[index]
    app.start(LAYOUTS[index - 1])  # begin on a different layout
    app.tick(5)
    app.click(button_rects()["layouts"].center, SIZE)
    app.draw(pygame.Surface(SIZE), rect.center)
    app.handle(
        pygame.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center), SIZE
    )
    assert app.layout == layout
    assert set(app.game.board.tiles) == set(layout.positions)
    assert app.seconds == 0 and not app.menu_open

    app.act("new")  # keeps the chosen layout
    assert set(app.game.board.tiles) == set(layout.positions)

    app.start(LAYOUTS[index - 1])
    app.handle(key(pygame.K_l), SIZE)
    app.handle(key(pygame.K_1 + index), SIZE)
    assert app.layout == layout and not app.menu_open


def test_choosing_current_layout_keeps_the_game(app):
    before = app.game
    card = card_rects(SIZE)[0][1]
    click = pygame.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=card.center)
    for choose in (click, key(pygame.K_1)):
        app.handle(key(pygame.K_l), SIZE)
        app.handle(choose, SIZE)
        assert app.game is before and not app.menu_open


def test_clicking_inside_panel_but_off_a_card_keeps_menu_open(app):
    app.handle(key(pygame.K_l), SIZE)
    spot = (panel_rect(SIZE).centerx, panel_rect(SIZE).top + 5)
    app.handle(pygame.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=spot), SIZE)
    assert app.menu_open


def test_menu_pauses_and_closing_it_keeps_the_game(app):
    before = app.game
    outside = pygame.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(2, 2))
    for close in (key(pygame.K_ESCAPE), key(pygame.K_l), outside):
        app.handle(key(pygame.K_l), SIZE)
        app.handle(key(pygame.K_s), SIZE)  # game keys are ignored
        app.tick(5)
        app.handle(close, SIZE)
        assert not app.menu_open
    assert app.game is before
    assert app.seconds == 0


def test_menu_fits_the_smallest_window():
    window = pygame.Rect(0, 0, *MIN_WINDOW)
    assert all(window.contains(rect) for _, rect in card_rects(MIN_WINDOW))


def test_switching_tileset_keeps_the_game(app):
    app.act("hint")
    app.tick(5)
    before = app.game
    seen = []
    for _ in TILESETS:
        app.handle(key(pygame.K_t), SIZE)
        app.draw(pygame.Surface(SIZE), (0, 0))
        seen.append(app.tileset)
    assert set(seen) == set(TILESETS)
    assert app.tileset is TILESETS[0]
    assert (app.game.board, app.game.hint) == (before.board, before.hint)
    assert app.seconds == 5
    app.click(button_rects()["tileset"].center, SIZE)
    app.act("new")
    assert app.tileset is TILESETS[1]


def test_top_bar_text_clears_the_buttons():
    text = pygame.font.Font(None, 25).size("Tiles 144    Moves 88    Time 100:00")
    assert button_rects()["tileset"].right < MIN_WINDOW[0] - MARGIN - text[0]
