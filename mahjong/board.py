"""Immutable board state and the rules for which tiles can be taken."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from functools import cached_property
from itertools import combinations

from .layout import Position
from .tiles import Face

Pair = tuple[Position, Position]


def free_positions(occupied: Iterable[Position]) -> set[Position]:
    """Positions with nothing on top and at least one long side open."""
    taken = set(occupied)
    return {
        p
        for p in taken
        if taken.isdisjoint(p.above())
        and (taken.isdisjoint(p.left()) or taken.isdisjoint(p.right()))
    }


@dataclass(frozen=True)
class Board:
    tiles: Mapping[Position, Face]

    @cached_property
    def free(self) -> set[Position]:
        return free_positions(self.tiles)

    @cached_property
    def moves(self) -> list[Pair]:
        return [
            (a, b)
            for a, b in combinations(sorted(self.free), 2)
            if self.tiles[a].matches(self.tiles[b])
        ]

    def remove(self, a: Position, b: Position) -> "Board":
        if a == b:
            raise ValueError("A tile cannot be matched with itself")
        if a not in self.free or b not in self.free:
            raise ValueError("Both tiles must be free")
        if not self.tiles[a].matches(self.tiles[b]):
            raise ValueError("Tiles do not match")
        return Board({p: f for p, f in self.tiles.items() if p not in (a, b)})
