# Mahjong Solitaire

Clear the board by matching pairs. Every deal can be won.

Layouts: Turtle, Pyramid, Fortress, Butterfly, Diamond and Twin Peaks (a short game).

    uv run python -m mahjong

A tile is free when nothing sits on it and its left or right side is open.
Blocked tiles are dimmed. Any flower matches any flower, and any season any season.

| Key | Action |
| --- | --- |
| Click | Select / match |
| N | New game |
| U or Z | Undo |
| H | Hint |
| S | Shuffle the remaining tiles |
| T | Switch tileset (Classic or Midnight) |
| L | Choose a layout (then click or press 1-6) |
| Esc | Deselect / close the picker |

## Code

To add a layout, build its positions in `layout.py` and append it to `LAYOUTS`.

`tiles`, `layout`, `board`, `deal` and `game` are the rules and don't use pygame.
`faces` draws tile art, `tilesets` lists the sets and their colours, `view` draws the window, `menu` is the layout picker, and `app` runs the event loop.

Tests: `uv run pytest --cov=mahjong`
