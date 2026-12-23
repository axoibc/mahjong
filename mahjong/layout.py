"""Board positions, measured in half-tiles so tiles can sit offset by half."""

from dataclasses import dataclass
from typing import NamedTuple


class Position(NamedTuple):
    """Top-left corner of a tile. Each tile covers 2x2 half-tile units."""

    x: int
    y: int
    z: int

    def _neighbours(self, dxs, dz) -> list["Position"]:
        return [
            Position(self.x + dx, self.y + dy, self.z + dz)
            for dx in dxs
            for dy in (-1, 0, 1)
        ]

    def above(self) -> list["Position"]:
        return self._neighbours((-1, 0, 1), 1)

    def below(self) -> list["Position"]:
        return self._neighbours((-1, 0, 1), -1)

    def left(self) -> list["Position"]:
        return self._neighbours((-2,), 0)

    def right(self) -> list["Position"]:
        return self._neighbours((2,), 0)


def _block(cols: range, rows: range, z: int) -> list[Position]:
    return [Position(c * 2, r * 2, z) for r in rows for c in cols]


def _turtle() -> tuple[Position, ...]:
    # First and last column of each bottom-layer row.
    spans = [(1, 12), (3, 10), (2, 11), (1, 12), (1, 12), (2, 11), (3, 10), (1, 12)]
    base = [
        pos
        for r, (first, last) in enumerate(spans)
        for pos in _block(range(first, last + 1), range(r, r + 1), 0)
    ]
    wings = [Position(0, 7, 0), Position(26, 7, 0), Position(28, 7, 0)]
    return tuple(
        base
        + wings
        + _block(range(4, 10), range(1, 7), 1)
        + _block(range(5, 9), range(2, 6), 2)
        + _block(range(6, 8), range(3, 5), 3)
        + [Position(13, 7, 4)]
    )


def _rows(spans: dict[int, tuple[int, int]], z: int) -> list[Position]:
    """Rows given as {row: (first column, last column)}."""
    return [
        pos
        for r, (first, last) in spans.items()
        for pos in _block(range(first, last + 1), range(r, r + 1), z)
    ]


def _pyramid() -> tuple[Position, ...]:
    return tuple(
        _block(range(10), range(7), 0)
        + _block(range(1, 9), range(1, 6), 1)
        + _block(range(2, 8), range(2, 5), 2)
        + _block(range(3, 7), range(3, 4), 3)
    )


def _fortress() -> tuple[Position, ...]:
    corners = {
        (c, r) for c in (0, 1, 10, 11) for r in (0, 1, 6, 7)
    }
    ring = {
        (c, r) for c in range(12) for r in range(8) if c in (0, 11) or r in (0, 7)
    }
    keep = {(c, r) for c in range(4, 8) for r in range(2, 6)}
    keep_top = {(c, r) for c in (5, 6) for r in (3, 4)}
    storeys = [ring | corners | keep] * 2 + [corners | keep_top]
    return tuple(
        Position(c * 2, r * 2, z)
        for z, cells in enumerate(storeys)
        for c, r in sorted(cells)
    )


def _butterfly() -> tuple[Position, ...]:
    left_wing = (
        _rows({0: (0, 3), 1: (0, 4), 2: (0, 5), 3: (1, 5),
               4: (1, 5), 5: (0, 5), 6: (0, 4), 7: (1, 3)}, 0)
        + _rows({1: (1, 3), 2: (1, 4), 3: (2, 4),
                 4: (2, 4), 5: (1, 4), 6: (1, 3)}, 1)
        + _rows({2: (2, 3), 5: (2, 3)}, 2)
    )
    right_wing = [Position(24 - p.x, p.y, p.z) for p in left_wing]
    body = _block(range(6, 7), range(1, 7), 0) + _block(range(6, 7), range(2, 6), 1)
    return tuple(left_wing + right_wing + body)


def _diamond() -> tuple[Position, ...]:
    # Width of each row, centred, for every layer.
    layers = [
        {0: 4, 1: 6, 2: 8, 3: 10, 4: 10, 5: 8, 6: 6, 7: 4},
        {1: 4, 2: 6, 3: 8, 4: 8, 5: 6, 6: 4},
        {2: 4, 3: 6, 4: 6, 5: 4},
        {3: 4, 4: 4},
        {3: 2, 4: 2},
    ]
    return tuple(
        Position(10 - width + 2 * i, r * 2, z)
        for z, rows in enumerate(layers)
        for r, width in rows.items()
        for i in range(width)
    )


def _twin_peaks() -> tuple[Position, ...]:
    peaks = [
        pos
        for left in (0, 7)
        for inset in range(3)
        for pos in _block(
            range(left + inset, left + 5 - inset), range(inset, 5 - inset), inset
        )
    ]
    bridge = _block(range(5, 7), range(2, 3), 0)
    return tuple(peaks + bridge)


@dataclass(frozen=True)
class Layout:
    """A named board shape, with its top-left corner at (0, 0)."""

    name: str
    positions: tuple[Position, ...]

    @property
    def cols(self) -> float:
        return max(p.x for p in self.positions) / 2 + 1

    @property
    def rows(self) -> float:
        return max(p.y for p in self.positions) / 2 + 1

    @property
    def top_level(self) -> int:
        return max(p.z for p in self.positions)


TURTLE = Layout("Turtle", _turtle())
LAYOUTS = (
    TURTLE,
    Layout("Pyramid", _pyramid()),
    Layout("Fortress", _fortress()),
    Layout("Butterfly", _butterfly()),
    Layout("Diamond", _diamond()),
    Layout("Twin Peaks", _twin_peaks()),
)
