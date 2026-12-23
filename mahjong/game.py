"""Game state. Every action returns a new Game."""

import random
from dataclasses import dataclass, replace
from enum import Enum, auto

from .board import Board, Pair
from .deal import deal, reshuffle
from .layout import TURTLE, Layout, Position


class Status(Enum):
    PLAYING = auto()
    STUCK = auto()
    WON = auto()


@dataclass(frozen=True)
class Game:
    board: Board
    selected: Position | None = None
    hint: Pair | None = None
    history: tuple[Board, ...] = ()
    hints_used: int = 0
    shuffles_used: int = 0
    message: str = ""

    @classmethod
    def new(cls, rng: random.Random, layout: Layout = TURTLE) -> "Game":
        board, _ = deal(rng, layout)
        return cls(board, message=f"{layout.name}: match pairs of free tiles")

    @property
    def status(self) -> Status:
        if not self.board.tiles:
            return Status.WON
        return Status.PLAYING if self.board.moves else Status.STUCK

    def _advance(self, board: Board, **changes) -> "Game":
        return replace(
            self,
            board=board,
            selected=None,
            hint=None,
            history=(*self.history, self.board),
            **changes,
        )

    def click(self, pos: Position) -> "Game":
        if pos not in self.board.free:
            return replace(self, message="That tile is blocked")
        if self.selected is None:
            return replace(self, selected=pos, message="")
        if pos == self.selected:
            return self.deselect()
        if self.board.tiles[pos].matches(self.board.tiles[self.selected]):
            return self._advance(self.board.remove(self.selected, pos), message="")
        return replace(self, selected=pos, message="Those tiles don't match")

    def deselect(self) -> "Game":
        return replace(self, selected=None, message="")

    def undo(self) -> "Game":
        if not self.history:
            return replace(self, message="Nothing to undo")
        return replace(
            self,
            board=self.history[-1],
            history=self.history[:-1],
            selected=None,
            hint=None,
            message="",
        )

    def show_hint(self) -> "Game":
        if not self.board.moves:
            return replace(self, message="No moves left")
        if self.hint:  # already on screen, so don't count it twice
            return replace(self, selected=None, message="")
        return replace(
            self,
            hint=self.board.moves[0],
            selected=None,
            hints_used=self.hints_used + 1,
            message="",
        )

    def shuffle(self, rng: random.Random) -> "Game":
        if not self.board.tiles:
            return self
        result = reshuffle(self.board, rng)
        if result is None:
            return replace(
                self, message="These tiles can't be shuffled into a win. Try undo"
            )
        return self._advance(
            result[0], shuffles_used=self.shuffles_used + 1, message="Shuffled"
        )
