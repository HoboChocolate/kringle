# Kringle Blocks 1.03
 
# Designed and directed by HoboChocolate and Caius Johnson,
# Built with lots of help from Claude (Anthropic).

# No reindeer were harmed in the making of this game. Several were rotated.

import os
import random
import tkinter as tk

# ---- Make it Pretty ----

# ---- Board settings ----
COLUMNS = 10
ROWS = 20
CELL = 45        # pixel size of one square (10 x 45 = 450 wide, 20 x 45 = 900 tall)

# ---- Speed settings ----
START_FALL_MS = 500   # drop speed at level 1 (smaller = faster)
SPEEDUP_MS = 40       # how much faster each new level gets
MIN_FALL_MS = 80      # the game never gets faster than this
LINES_PER_LEVEL = 10  # clear this many lines to go up a level
FLASH_MS = 150        # how long full rows flash before they vanish

# ---- Scoring ----
# Points for clearing 1, 2, 3 or 4 lines at once (multiplied by your level)
LINE_POINTS = {1: 100, 2: 300, 3: 500, 4: 800}
SOFT_DROP_POINTS = 1  # per row when you press Down
HARD_DROP_POINTS = 2  # per row when you press Space

# High score is saved in a small text file next to this program
HIGH_SCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "highscore.txt")

# ---- Colors ----
BG_COLOR = "#0b1d2e"
GRID_COLOR = "#14304a"
TEXT_COLOR = "#e0e0e0"
FLASH_COLOR = "#ffffff"
NICE_COLOR = "#2d9a4a"     # green
NAUGHTY_COLOR = "#d62828"  # red

# Each shape is a list of (row, col) squares, a color, and its artwork.
# The color is used for the ghost outline, and as a backup if the art is missing.
PIECES = {
    "Santa":      {"cells": [(0, 0), (0, 1), (0, 2), (0, 3)], "color": "#d62828", "art": "santa_I"},
    "Present":    {"cells": [(0, 0), (0, 1), (1, 0), (1, 1)], "color": "#e9c46a", "art": "gift_O"},
    "Candy L":    {"cells": [(0, 0), (1, 0), (2, 0), (2, 1)], "color": "#ff6b81", "art": "candycane_L"},
    "Candy J":    {"cells": [(0, 1), (1, 1), (2, 1), (2, 0)], "color": "#ff6b81", "art": "candycane_J"},
    "Reindeer S": {"cells": [(0, 1), (0, 2), (1, 0), (1, 1)], "color": "#b5793f", "art": "reindeer_S"},
    "Reindeer Z": {"cells": [(0, 0), (0, 1), (1, 1), (1, 2)], "color": "#b5793f", "art": "reindeer_Z"},
    "Tree":       {"cells": [(0, 1), (1, 0), (1, 1), (1, 2)], "color": "#2d9a4a", "art": "tree_T"},
}

# The artwork lives in images/blocks45. Each piece has 4 pictures, one per
# rotation (_r0 to _r3), plus a small one (_next) for the "NEXT" box.
ART_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "images", "blocks45")
tiles = {}         # tiles[name][rotation][(row, col)] = one square of the picture
next_art = {}      # next_art[name] = small picture for the NEXT box

# ---- Game state ----
board = [[None] * COLUMNS for _ in range(ROWS)]  # None = empty, or a tile/color
piece_name = ""
piece_rot = 0        # 0-3: how many times the piece has been turned
piece_cells = []
piece_color = ""
piece_row = 0
piece_col = 0
next_name = None     # the shape coming after this one
game_over = False
paused = False
started = False      # False = showing the title screen
ghost_on = True      # Nice mode shows the ghost piece, Naughty mode hides it
flashing = []        # rows that are full and flashing before they clear
tick_id = None
flash_id = None
score = 0
lines = 0
level = 1

# ---- Setting up the Mechanics

# ---- High score ----
def load_high_score():
    try:
        with open(HIGH_SCORE_FILE) as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return 0     # no file yet, or it's unreadable: start from zero


def save_high_score():
    try:
        with open(HIGH_SCORE_FILE, "w") as f:
            f.write(str(high_score))
    except OSError:
        pass         # couldn't save; the game still works


high_score = load_high_score()


# ---- Rules ----
def fall_ms():
    """How long between automatic drops at the current level."""
    return max(MIN_FALL_MS, START_FALL_MS - (level - 1) * SPEEDUP_MS)


def playing():
    """True when the player is allowed to move pieces."""
    return started and not game_over and not paused and not flashing


def rotate(cells):
    """Turn a shape 90 degrees clockwise."""
    turned = [(c, -r) for r, c in cells]
    min_r = min(r for r, c in turned)
    min_c = min(c for r, c in turned)
    return [(r - min_r, c - min_c) for r, c in turned]


def fits(cells, row, col):
    """Can this shape sit at this spot without hitting a wall or a block?"""
    for r, c in cells:
        rr, cc = row + r, col + c
        if cc < 0 or cc >= COLUMNS or rr >= ROWS:
            return False
        if rr >= 0 and board[rr][cc] is not None:
            return False
    return True


def spawn_piece():
    """Bring in the 'next' shape, pick a new 'next', and place it top center."""
    global piece_cells, piece_color, piece_row, piece_col, next_name
    global piece_name, piece_rot, game_over, high_score
    name = next_name or random.choice(list(PIECES))
    next_name = random.choice(list(PIECES))
    piece_name = name
    piece_rot = 0
    piece_cells = PIECES[name]["cells"]
    piece_color = PIECES[name]["color"]
    width = max(c for r, c in piece_cells) + 1
    piece_row = 0
    piece_col = (COLUMNS - width) // 2
    if not fits(piece_cells, piece_row, piece_col):
        game_over = True
        if score > high_score:
            high_score = score
            save_high_score()


def lock_piece():
    """Stick the falling shape onto the board, then check for full rows."""
    global flashing, flash_id
    for r, c in piece_cells:
        board[piece_row + r][piece_col + c] = piece_look(r, c)
    full_rows = [r for r in range(ROWS) if None not in board[r]]
    if full_rows:
        flashing = full_rows          # flash them first...
        draw()
        flash_id = window.after(FLASH_MS, finish_clear)   # ...then clear
    else:
        spawn_piece()


def finish_clear():
    """Remove the flashing rows, drop everything above them, and score it."""
    global board, flashing, flash_id, score, lines, level
    count = len(flashing)
    kept = [row for i, row in enumerate(board) if i not in flashing]
    board = [[None] * COLUMNS for _ in range(count)] + kept
    score += LINE_POINTS.get(count, 800) * level
    lines += count
    level = lines // LINES_PER_LEVEL + 1
    flashing = []
    flash_id = None
    spawn_piece()
    draw()


def move(d_row, d_col):
    """Try to move the shape. Returns True if it moved."""
    global piece_row, piece_col
    if game_over:
        return False
    if fits(piece_cells, piece_row + d_row, piece_col + d_col):
        piece_row += d_row
        piece_col += d_col
        return True
    return False


def drop_distance():
    """How many rows the shape could fall before it lands."""
    d = 0
    while fits(piece_cells, piece_row + d + 1, piece_col):
        d += 1
    return d


# ---- Artwork ----
def cut_tile(picture, row, col):
    """Copy one CELL x CELL square out of a bigger picture."""
    tile = tk.PhotoImage(width=CELL, height=CELL)
    x, y = col * CELL, row * CELL
    tile.tk.call(tile, "copy", picture, "-from", x, y, x + CELL, y + CELL,
                 "-to", 0, 0)
    return tile


def load_art():
    """Load every piece's pictures and cut them into squares.
    If anything is missing, the game quietly falls back to plain colors."""
    try:
        for name, info in PIECES.items():
            tiles[name] = []
            cells = info["cells"]
            for rot in range(4):
                path = os.path.join(ART_DIR, f"{info['art']}_r{rot}.png")
                picture = tk.PhotoImage(file=path)
                tiles[name].append({(r, c): cut_tile(picture, r, c)
                                    for r, c in cells})
                cells = rotate(cells)     # the next picture is turned once more
            next_art[name] = tk.PhotoImage(
                file=os.path.join(ART_DIR, f"{info['art']}_next.png"))
    except (tk.TclError, OSError):
        tiles.clear()
        next_art.clear()


def piece_look(r, c):
    """What one square of the falling piece looks like: a picture, or its color."""
    if tiles:
        return tiles[piece_name][piece_rot][(r, c)]
    return piece_color


# ---- Drawing ----
def draw_cell(row, col, look):
    """Draw one square. 'look' is either a picture or a color."""
    x, y = col * CELL, row * CELL
    if isinstance(look, str):
        canvas.create_rectangle(x + 1, y + 1, x + CELL - 1, y + CELL - 1,
                                fill=look, outline="")
    else:
        canvas.create_image(x, y, image=look, anchor="nw")


def draw_ghost(row, col, color):
    """An outline showing where the shape will land."""
    x, y = col * CELL, row * CELL
    canvas.create_rectangle(x + 3, y + 3, x + CELL - 3, y + CELL - 3,
                            outline=color, width=2)


def draw_next():
    """Show the upcoming shape in the side panel."""
    next_canvas.delete("all")
    if next_name is None:
        return
    if next_art:
        next_canvas.create_image(int(next_canvas["width"]) // 2,
                                 int(next_canvas["height"]) // 2,
                                 image=next_art[next_name])
        return
    cells = PIECES[next_name]["cells"]
    color = PIECES[next_name]["color"]
    size = 24
    width = (max(c for r, c in cells) + 1) * size
    height = (max(r for r, c in cells) + 1) * size
    x0 = (int(next_canvas["width"]) - width) // 2
    y0 = (int(next_canvas["height"]) - height) // 2
    for r, c in cells:
        x, y = x0 + c * size, y0 + r * size
        next_canvas.create_rectangle(x + 1, y + 1, x + size - 1, y + size - 1,
                                     fill=color, outline="")


def draw_message(text):
    canvas.create_text(COLUMNS * CELL // 2, ROWS * CELL // 2, text=text,
                       fill="white", font=("Arial", 18, "bold"),
                       justify="center")


def draw():
    canvas.delete("all")
    for r in range(ROWS):
        for c in range(COLUMNS):
            if r in flashing:
                draw_cell(r, c, FLASH_COLOR)
            elif board[r][c] is not None:
                draw_cell(r, c, board[r][c])
            else:
                canvas.create_rectangle(c * CELL, r * CELL,
                                        (c + 1) * CELL, (r + 1) * CELL,
                                        outline=GRID_COLOR)
    if started and not game_over and not flashing:
        if ghost_on:
            ghost_row = piece_row + drop_distance()
            for r, c in piece_cells:
                draw_ghost(ghost_row + r, piece_col + c, piece_color)
        for r, c in piece_cells:
            draw_cell(piece_row + r, piece_col + c, piece_look(r, c))

    if not started:
        draw_message("KRINGLE BLOCKS\n\nPress Enter or click to start\n\n"
                     "N  switches Naughty / Nice")
    elif game_over:
        draw_message(f"GAME OVER\nScore: {score:,}\nPress R to try again")
    elif paused:
        draw_message("PAUSED\nPress P to keep playing")

    score_label.config(text=f"{score:,}")
    lines_label.config(text=str(lines))
    level_label.config(text=str(level))
    high_label.config(text=f"{high_score:,}")
    if ghost_on:
        mode_label.config(text="NICE", fg=NICE_COLOR)
    else:
        mode_label.config(text="NAUGHTY", fg=NAUGHTY_COLOR)
    draw_next()


# ---- The game clock ----
def tick():
    """Drop the shape one step, then schedule the next drop."""
    global tick_id
    tick_id = None
    if game_over:
        return
    if playing():
        if not move(1, 0):
            lock_piece()
        draw()
    if not game_over:
        tick_id = window.after(fall_ms(), tick)


def restart(event=None):
    """Start a fresh game (used by the title screen and the R key)."""
    global board, game_over, paused, flashing, next_name, started
    global tick_id, flash_id, score, lines, level
    started = True
    if tick_id is not None:
        window.after_cancel(tick_id)
        tick_id = None
    if flash_id is not None:
        window.after_cancel(flash_id)
        flash_id = None
    board = [[None] * COLUMNS for _ in range(ROWS)]
    game_over = False
    paused = False
    flashing = []
    next_name = None
    score, lines, level = 0, 0, 1
    spawn_piece()
    draw()
    tick_id = window.after(fall_ms(), tick)


# ---- Keyboard controls ----
def key_left(event):
    if playing():
        move(0, -1)
        draw()


def key_right(event):
    if playing():
        move(0, 1)
        draw()


def key_down(event):
    """Soft drop: one step down, with a small bonus."""
    global score
    if not playing():
        return
    if move(1, 0):
        score += SOFT_DROP_POINTS
    else:
        lock_piece()
    draw()


def key_up(event):
    """Rotate, nudging sideways if it's near a wall."""
    global piece_cells, piece_col, piece_rot
    if not playing():
        return
    turned = rotate(piece_cells)
    for shift in (0, -1, 1, -2, 2):
        if fits(turned, piece_row, piece_col + shift):
            piece_cells = turned
            piece_rot = (piece_rot + 1) % 4   # use the matching picture
            piece_col += shift
            break
    draw()


def key_space(event):
    """Hard drop: straight to the bottom, with a bigger bonus."""
    global piece_row, score
    if not playing():
        return
    d = drop_distance()
    piece_row += d
    score += d * HARD_DROP_POINTS
    lock_piece()
    draw()


def key_pause(event):
    global paused
    if game_over or not started:
        return
    paused = not paused
    draw()


def key_start(event):
    """Enter or a click starts the game, but only from the title screen."""
    if not started:
        restart()


def key_mode(event):
    """Switch between Nice (ghost piece on) and Naughty (ghost piece off)."""
    global ghost_on
    ghost_on = not ghost_on
    draw()


# ---- Meat and Potatoes ----

# ---- Build the window ----
window = tk.Tk()
window.title("Kringle Blocks")
window.configure(bg=BG_COLOR)
window.resizable(False, False)

main = tk.Frame(window, bg=BG_COLOR)
main.pack(padx=20, pady=(20, 8))

canvas = tk.Canvas(main, width=COLUMNS * CELL, height=ROWS * CELL,
                   bg=BG_COLOR, highlightthickness=0)
canvas.pack(side="left")

# Side panel: next piece, score, lines, level, best
side = tk.Frame(main, bg=BG_COLOR)
side.pack(side="left", anchor="n", padx=(20, 0))


def panel_heading(text):
    tk.Label(side, text=text, font=("Arial", 11, "bold"),
             bg=BG_COLOR, fg=TEXT_COLOR).pack(anchor="w", pady=(14, 2))


def panel_value():
    label = tk.Label(side, text="", font=("Arial", 18, "bold"),
                     bg=BG_COLOR, fg="#e9c46a")
    label.pack(anchor="w")
    return label


panel_heading("NEXT")
next_canvas = tk.Canvas(side, width=130, height=90, bg=GRID_COLOR,
                        highlightthickness=0)
next_canvas.pack(anchor="w")

panel_heading("SCORE")
score_label = panel_value()
panel_heading("LINES")
lines_label = panel_value()
panel_heading("LEVEL")
level_label = panel_value()
panel_heading("BEST")
high_label = panel_value()
panel_heading("MODE")
mode_label = panel_value()

tk.Label(window, text="←  →  Move     ↑  Rotate     ↓  Drop a Step\n"
                      "Space  Chimney Slam     P  Pause     R  Restart\n"
                      "Enter  Start     N  Naughty / Nice",
         font=("Arial", 10), bg=BG_COLOR, fg=TEXT_COLOR).pack(pady=(0, 14))

window.bind("<Left>", key_left)
window.bind("<Right>", key_right)
window.bind("<Down>", key_down)
window.bind("<Up>", key_up)
window.bind("<space>", key_space)
window.bind("<p>", key_pause)
window.bind("<P>", key_pause)
window.bind("<r>", restart)
window.bind("<R>", restart)
window.bind("<Return>", key_start)
canvas.bind("<Button-1>", key_start)
window.bind("<n>", key_mode)
window.bind("<N>", key_mode)

load_art()   # load the Christmas pictures (must come after the window exists)
draw()       # show the title screen; the game starts when the player is ready
window.mainloop()

# HoboChocolate (R. Johnson)/Claude 11/2026
