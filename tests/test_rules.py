import random
from collections import Counter

import pytest

from mahjong.board import Board
from mahjong.deal import deal, removal_order, reshuffle
from mahjong.game import Game, Status
from mahjong.layout import LAYOUTS, TURTLE, Position
from mahjong.tiles import Face, Suit, full_set

DOT1, DOT2 = Face(Suit.DOTS, 1), Face(Suit.DOTS, 2)


def row(*faces, z=0):
    return {Position(i * 2, 0, z): f for i, f in enumerate(faces)}


# --- tiles and layout ---

def test_full_set_composition():
    counts = Counter(full_set())
    assert sum(counts.values()) == 144
    assert counts[DOT1] == 4
    assert counts[Face(Suit.FLOWER, 1)] == 1


def test_matching_rules():
    assert DOT1.matches(DOT1)
    assert not DOT1.matches(DOT2)
    assert not DOT1.matches(Face(Suit.BAMBOO, 1))
    assert Face(Suit.FLOWER, 1).matches(Face(Suit.FLOWER, 3))
    assert not Face(Suit.FLOWER, 1).matches(Face(Suit.SEASON, 1))


def test_turtle_uses_the_full_set():
    assert len(TURTLE.positions) == 144


@pytest.mark.parametrize("layout", LAYOUTS, ids=lambda la: la.name)
def test_layout_tiles_are_supported_and_do_not_overlap(layout):
    tiles = layout.positions
    assert len(tiles) == len(set(tiles)) <= 144
    assert len(tiles) % 2 == 0
    assert min(p.x for p in tiles) == min(p.y for p in tiles) == 0
    for a in tiles:
        assert not any(
            a != b and a.z == b.z and abs(a.x - b.x) < 2 and abs(a.y - b.y) < 2
            for b in tiles
        )
        assert a.z == 0 or any(p in tiles for p in a.below())


# --- board ---

def test_middle_of_row_is_blocked_and_ends_are_free():
    board = Board(row(DOT1, DOT2, DOT1))
    assert board.free == {Position(0, 0, 0), Position(4, 0, 0)}


def test_covered_tile_is_blocked_even_when_offset_by_half():
    board = Board({Position(0, 0, 0): DOT1, Position(1, 1, 1): DOT1})
    assert board.free == {Position(1, 1, 1)}


def test_half_row_neighbour_blocks_side():
    board = Board({
        Position(0, 1, 0): DOT1, Position(2, 0, 0): DOT2, Position(4, 1, 0): DOT1,
    })
    assert Position(2, 0, 0) not in board.free


def test_remove_returns_new_board():
    board = Board(row(DOT1, DOT2, DOT1))
    after = board.remove(Position(0, 0, 0), Position(4, 0, 0))
    assert len(board.tiles) == 3
    assert list(after.tiles) == [Position(2, 0, 0)]


@pytest.mark.parametrize("a,b", [(0, 2), (0, 0), (0, 6)])
def test_illegal_removals_raise(a, b):
    board = Board(row(DOT1, DOT1, DOT1, DOT2))
    with pytest.raises(ValueError):
        board.remove(Position(a, 0, 0), Position(b, 0, 0))


# --- dealing ---

@pytest.mark.parametrize("layout", LAYOUTS, ids=lambda la: la.name)
@pytest.mark.parametrize("seed", range(25))
def test_every_deal_is_solvable(seed, layout):
    board, solution = deal(random.Random(seed), layout)
    assert set(board.tiles) == set(layout.positions)
    # Never more copies of a face than a real set has.
    assert Counter(board.tiles.values()) <= Counter(full_set())
    for a, b in solution:
        board = board.remove(a, b)
    assert not board.tiles


def test_reshuffle_keeps_positions_and_faces_and_is_solvable():
    board, solution = deal(random.Random(3))
    for a, b in solution[:40]:
        board = board.remove(a, b)
    result = reshuffle(board, random.Random(4))
    assert result is not None
    shuffled, order = result
    assert set(shuffled.tiles) == set(board.tiles)
    assert Counter(shuffled.tiles.values()) == Counter(board.tiles.values())
    for a, b in order:
        shuffled = shuffled.remove(a, b)
    assert not shuffled.tiles


def test_impossible_geometry_gives_no_order():
    stack = [Position(0, 0, 0), Position(0, 0, 1)]
    assert removal_order(stack, random.Random(0)) is None


# --- game ---

def test_click_select_then_match_wins():
    game = Game(Board(row(DOT1, DOT1)))
    game = game.click(Position(0, 0, 0))
    assert game.selected == Position(0, 0, 0)
    game = game.click(Position(2, 0, 0))
    assert game.status is Status.WON
    assert game.selected is None


def test_click_same_tile_deselects():
    p = Position(0, 0, 0)
    assert Game(Board(row(DOT1, DOT1))).click(p).click(p).selected is None


def test_mismatch_moves_selection():
    game = Game(Board(row(DOT1, DOT2)))
    game = game.click(Position(0, 0, 0)).click(Position(2, 0, 0))
    assert game.selected == Position(2, 0, 0)
    assert len(game.board.tiles) == 2


def test_blocked_click_changes_nothing_but_message():
    game = Game(Board(row(DOT1, DOT2, DOT1))).click(Position(2, 0, 0))
    assert game.selected is None
    assert "blocked" in game.message


def test_undo_restores_board_and_is_safe_when_empty():
    start = Game(Board(row(DOT1, DOT1)))
    won = start.click(Position(0, 0, 0)).click(Position(2, 0, 0))
    assert won.undo().board == start.board
    assert start.undo().board == start.board


def test_hint_is_a_legal_pair_and_counted():
    game = Game.new(random.Random(1)).show_hint()
    assert game.hints_used == 1
    game.board.remove(*game.hint)
    assert game.show_hint().hints_used == 1


def test_stuck_game_and_undoable_shuffle():
    # Ends don't match, so there is no move; a shuffle always fixes a row of 4.
    game = Game(Board(row(DOT1, DOT1, DOT2, DOT2)))
    assert game.status is Status.STUCK
    assert game.show_hint().hint is None
    shuffled = game.shuffle(random.Random(0))
    assert shuffled.status is Status.PLAYING
    assert shuffled.shuffles_used == 1
    assert shuffled.undo().board == game.board


def test_impossible_shuffle_leaves_board_alone():
    board = Board({Position(0, 0, 0): DOT1, Position(0, 0, 1): DOT1})
    game = Game(board).shuffle(random.Random(0))
    assert game.board == board
    assert game.shuffles_used == 0
