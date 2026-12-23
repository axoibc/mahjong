"""Solvable dealing.

Faces are assigned by playing the empty layout: repeatedly take two free
positions and give them a matching pair. That sequence is itself a solution,
so every deal can be won.
"""

import random
from collections import defaultdict
from collections.abc import Iterable, Sequence

from .board import Board, Pair, free_positions
from .layout import TURTLE, Layout, Position
from .tiles import Face, full_set

_MAX_ATTEMPTS = 200


def _try_order(positions: Iterable[Position], rng: random.Random) -> list[Pair] | None:
    remaining = set(positions)
    order: list[Pair] = []
    while remaining:
        free = sorted(free_positions(remaining))
        if len(free) < 2:
            return None  # e.g. only a single stack is left
        a, b = rng.sample(free, 2)
        order.append((a, b))
        remaining = remaining - {a, b}
    return order


def removal_order(
    positions: Sequence[Position], rng: random.Random
) -> list[Pair] | None:
    """A random order that clears the positions in pairs, or None if none found."""
    for _ in range(_MAX_ATTEMPTS):
        order = _try_order(positions, rng)
        if order is not None:
            return order
    return None


def _shuffled_pairs(
    faces: Iterable[Face], rng: random.Random
) -> list[tuple[Face, Face]]:
    groups: dict = defaultdict(list)
    for face in faces:
        groups[face.match_key].append(face)
    pairs = []
    for group in groups.values():
        mixed = rng.sample(group, len(group))
        pairs.extend(zip(mixed[::2], mixed[1::2], strict=True))
    return rng.sample(pairs, len(pairs))


def _assign(
    positions: Sequence[Position], faces: Iterable[Face], rng: random.Random
) -> tuple[Board, list[Pair]] | None:
    order = removal_order(positions, rng)
    if order is None:
        return None
    pairs = _shuffled_pairs(faces, rng)
    tiles = {
        pos: face
        for spots, matched in zip(order, pairs, strict=True)
        for pos, face in zip(spots, matched, strict=True)
    }
    return Board(tiles), order


def deal(
    rng: random.Random, layout: Layout = TURTLE
) -> tuple[Board, list[Pair]]:
    """A full board together with one known solution.

    Layouts smaller than the full set get a random selection of its pairs.
    """
    pairs = _shuffled_pairs(full_set(), rng)[: len(layout.positions) // 2]
    faces = [face for pair in pairs for face in pair]
    result = _assign(layout.positions, faces, rng)
    if result is None:
        raise RuntimeError("Could not generate a solvable deal")
    return result


def reshuffle(board: Board, rng: random.Random) -> tuple[Board, list[Pair]] | None:
    """Rearrange the remaining faces so the board is solvable, if it can be."""
    return _assign(list(board.tiles), board.tiles.values(), rng)
