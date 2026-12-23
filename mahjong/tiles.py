"""Tile faces and the standard 144-tile set."""

from dataclasses import dataclass
from enum import Enum


class Suit(Enum):
    DOTS = "dots"
    BAMBOO = "bamboo"
    CHARACTERS = "characters"
    WIND = "wind"
    DRAGON = "dragon"
    FLOWER = "flower"
    SEASON = "season"


# suit -> (number of ranks, copies of each)
_COMPOSITION = {
    Suit.DOTS: (9, 4),
    Suit.BAMBOO: (9, 4),
    Suit.CHARACTERS: (9, 4),
    Suit.WIND: (4, 4),
    Suit.DRAGON: (3, 4),
    Suit.FLOWER: (4, 1),
    Suit.SEASON: (4, 1),
}


@dataclass(frozen=True)
class Face:
    suit: Suit
    rank: int

    @property
    def match_key(self) -> tuple[Suit, int]:
        """Faces match when keys are equal; any flower (or season) matches another."""
        if self.suit in (Suit.FLOWER, Suit.SEASON):
            return (self.suit, 0)
        return (self.suit, self.rank)

    def matches(self, other: "Face") -> bool:
        return self.match_key == other.match_key


def full_set() -> list[Face]:
    return [
        Face(suit, rank)
        for suit, (ranks, copies) in _COMPOSITION.items()
        for rank in range(1, ranks + 1)
        for _ in range(copies)
    ]
