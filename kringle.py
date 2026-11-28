# Kringle Blocks
# Designed and directed by HoboChocolate, built with help from Claude (Anthropic).
# No reindeer were harmed in the making of this game. Several were rotated.
import random
import tkinter as tk

# ---- Board settings ----
COLUMNS = 15
ROWS = 30
CELL = 30        # pixel size of one square
FALL_MS = 500    # milliseconds between automatic drops (smaller = faster)

# ---- Colors ----
BG_COLOR = "#0b1d2e"
GRID_COLOR = "#14304a"
TEXT_COLOR = "#e0e0e0"

# Each shape is a list of (row, col) squares, plus a color.
# These are placeholder colors. The Christmas art comes in step 3.
PIECES = {
    "Santa":      {"cells": [(0, 0), (0, 1), (0, 2), (0, 3)], "color": "#d62828"},
    "Present":    {"cells": [(0, 0), (0, 1), (1, 0), (1, 1)], "color": "#e9c46a"},
    "Candy L":    {"cells": [(0, 0), (1, 0), (2, 0), (2, 1)], "color": "#ff6b81"},
    "Candy J":    {"cells": [(0, 1), (1, 1), (2, 1), (2, 0)], "color": "#ff6b81"},
    "Reindeer S": {"cells": [(0, 1), (0, 2), (1, 0), (1, 1)], "color": "#b5793f"},
    "Reindeer Z": {"cells": [(0, 0), (0, 1), (1, 1), (1, 2)], "color": "#b5793f"},
    "Tree":       {"cells": [(0, 1), (1, 0), (1, 1), (1, 2)], "color": "#2d9a4a"},
}

# ---- Game state ----
board = [[None] * COLUMNS for _ in range(ROWS)]  # None = empty, or a color
piece_cells = []
piece_color = ""
piece_row = 0
piece_col = 0
game_over = False
tick_id = None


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
    """Pick a random shape and place it at the top center."""
    global piece_cells, piece_color, piece_row, piece_col, game_over
    name = random.choice(list(PIECES))
    piece_cells = PIECES[name]["cells"]
    piece_color = PIECES[name]["color"]
    width = max(c for r, c in piece_cells) + 1
    piece_row = 0
    piece_col = (COLUMNS - width) // 2
    if not fits(piece_cells, piece_row, piece_col):
        game_over = True


def lock_piece():
    """Stick the falling shape onto the board, then bring in the next one."""
    for r, c in piece_cells:
        board[piece_row + r][piece_col + c] = piece_color
    spawn_piece()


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


# ---- Drawing ----
def draw_cell(row, col, color):
    x, y = col * CELL, row * CELL
    canvas.create_rectangle(x + 1, y + 1, x + CELL - 1, y + CELL - 1,
                            fill=color, outline="")


def draw():
    canvas.delete("all")
    for r in range(ROWS):
        for c in range(COLUMNS):
            if board[r][c] is not None:
                draw_cell(r, c, board[r][c])
            else:
                canvas.create_rectangle(c * CELL, r * CELL,
                                        (c + 1) * CELL, (r + 1) * CELL,
                                        outline=GRID_COLOR)
    if not game_over:
        for r, c in piece_cells:
            draw_cell(piece_row + r, piece_col + c, piece_color)
    else:
        canvas.create_text(COLUMNS * CELL // 2, ROWS * CELL // 2,
                           text="GAME OVER\nPress R to try again",
                           fill="white", font=("Arial", 18, "bold"),
                           justify="center")


# ---- The game clock ----
def tick():
    """Drop the shape one step, then schedule the next drop."""
    global tick_id
    if game_over:
        return
    if not move(1, 0):
        lock_piece()
    draw()
    if not game_over:
        tick_id = window.after(FALL_MS, tick)


def restart(event=None):
    global board, game_over, tick_id
    if tick_id is not None:
        window.after_cancel(tick_id)
    board = [[None] * COLUMNS for _ in range(ROWS)]
    game_over = False
    spawn_piece()
    tick()


# ---- Keyboard controls ----
def key_left(event):
    move(0, -1)
    draw()


def key_right(event):
    move(0, 1)
    draw()


def key_down(event):
    if not game_over and not move(1, 0):
        lock_piece()
    draw()


def key_up(event):
    """Rotate, nudging sideways if it's near a wall."""
    global piece_cells, piece_col
    if game_over:
        return
    turned = rotate(piece_cells)
    for shift in (0, -1, 1, -2, 2):
        if fits(turned, piece_row, piece_col + shift):
            piece_cells = turned
            piece_col += shift
            break
    draw()


def key_space(event):
    """Hard drop: straight to the bottom."""
    if game_over:
        return
    while move(1, 0):
        pass
    lock_piece()
    draw()


# ---- Build the window ----
window = tk.Tk()
window.title("Kringle Blocks")
window.configure(bg=BG_COLOR)
window.resizable(False, False)

canvas = tk.Canvas(window, width=COLUMNS * CELL, height=ROWS * CELL,
                   bg=BG_COLOR, highlightthickness=0)
canvas.pack(padx=20, pady=(20, 8))

tk.Label(window, text="←  →  move     ↑  rotate     ↓  drop a step\n"
                      "Space  drop all the way     R  restart",
         font=("Arial", 10), bg=BG_COLOR, fg=TEXT_COLOR).pack(pady=(0, 14))

window.bind("<Left>", key_left)
window.bind("<Right>", key_right)
window.bind("<Down>", key_down)
window.bind("<Up>", key_up)
window.bind("<space>", key_space)
window.bind("<r>", restart)
window.bind("<R>", restart)

restart()
window.mainloop()
