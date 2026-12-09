# Kringle Blocks 1.12

# Designed and directed by HoboChocolate and Caius Johnson,
# Built with lots of help from Claude (Anthropic).

# No reindeer were harmed in the making of this game. Several were rotated.

import math
import os
import random
import shutil
import subprocess
import sys
import time
import tkinter as tk
import warnings

# pygame is only used to read a game controller. If it isn't installed,
# the game simply runs with the keyboard.
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"          # no hello message
os.environ["SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS"] = "1"  # our window is tkinter's, not pygame's
os.environ["SDL_GAMECONTROLLER_USE_BUTTON_LABELS"] = "1"  # "A" means the button printed A
try:
    # Some pygame builds warn about drawing speed ("avx2") when loaded.
    # We never draw with pygame, so that warning doesn't apply here; hide it.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        import pygame
        from pygame._sdl2 import controller as sdl_controller
except ImportError:
    pygame = None

# ---- Make it Pretty ----

# ---- Board settings ----
COLUMNS = 10
ROWS = 20
ART_CELL = 45    # the piece art is drawn at 45 pixels a square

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
SLAM_COOLDOWN_MS = 500  # after a Chimney Slam, wait this long before the next one
                        # (stops a double-tap from slamming the next piece too)
NAUGHTY_BONUS = 1.25  # line points x 1.25 for pieces played all the way in Naughty mode

# ---- Krampus (Caius's idea) ----
# Now and then Krampus jumps in instead of the next piece. You can't steer him,
# and in Naughty mode he pushes a row of coal in from the bottom when he lands.
KRAMPUS_NOT_BEFORE_S = 30    # he never comes in the first 30 seconds of a game
KRAMPUS_MIN_GAP_S = 45       # ...and waits at least this long between visits
KRAMPUS_CHANCE = 0.15        # after that, each new piece has this chance of being him
KRAMPUS_FALL_SPEED = 0.6     # he falls in 60% of the normal time (a bit faster)
COAL_COLOR = "#2b2b30"       # coal squares, if the coal picture is missing
KRAMPUS_COLOR = "#7a382c"    # Krampus's squares, if his pictures are missing

# ---- Top 5 Super Elves ----
# Saved in a small text file next to this program, one "score name" per line,
# so you can open it in a text editor and read it.
HERE = os.path.dirname(os.path.abspath(__file__))
SCORES_FILE = os.path.join(HERE, "superelves.txt")
OLD_HIGH_SCORE_FILE = os.path.join(HERE, "highscore.txt")   # from version 1.04
TOP_COUNT = 5
NAME_LENGTH = 12

# ---- Colors ----
BG_COLOR = "#0b1d2e"
GRID_COLOR = "#14304a"
TEXT_COLOR = "#e0e0e0"
FLASH_COLOR = "#ffffff"
NICE_COLOR = "#2d9a4a"     # green
NAUGHTY_COLOR = "#d62828"  # red
GOLD = "#e9c46a"
FRAME_COLOR = "#1a1210"    # iron frame around the board

# ---- Window layout ----
MARGIN = 20                 # space around the edges (bricks show here)
FULL_SIDE_WIDTH = 212       # width of the side panel at full size
SIDE_GAP = 24               # gap between the board and the side panel
START_FULLSCREEN = False    # True = the game opens filling the whole screen

# ---- Fitting the game to the screen ----
# At full size one square is 45 pixels, which makes the window about 940
# pixels tall. That is taller than many laptop screens, and a window
# taller than the screen puts its own bottom edge out of reach. So the
# game measures the screen first and takes the biggest square size that
# fits, shrinking the artwork to match.
#
# The art can only be shrunk by a plain fraction, because tkinter scales
# pictures in whole numbers only (see shrink() further down). Each line
# below is a square size and the fraction of 45 that it is: 30 pixels is
# two thirds of 45, so its art is blown up 2 times and then every 3rd
# pixel is kept. Every size here divides 45 exactly, which matters
# because the art is cut up one square at a time.
SCREEN_MARGIN_W = 60        # left for the desktop's own edges
SCREEN_MARGIN_H = 110       # left for the panel and the title bar
CELL_CHOICES = ((45, 1, 1), (36, 4, 5), (30, 2, 3), (27, 3, 5),
                (24, 8, 15), (21, 7, 15), (18, 2, 5), (15, 1, 3))


def screen_size():
    """How big the screen is, in pixels.

    The real window does not exist yet, so this makes a window of its
    own, never shows it, asks it, and throws it away.
    """
    probe = tk.Tk()
    probe.withdraw()
    size = (probe.winfo_screenwidth(), probe.winfo_screenheight())
    probe.destroy()
    return size


def pick_square_size():
    """The biggest square size whose whole window fits on this screen.

    Gives back the size in pixels and the fraction of the 45-pixel art
    it is: (30, 2, 3) means 30-pixel squares, art shrunk to two thirds.
    """
    try:
        screen_w, screen_h = screen_size()
    except tk.TclError:
        return CELL_CHOICES[0]      # no screen to ask: assume a big one
    room_w = screen_w - SCREEN_MARGIN_W
    room_h = screen_h - SCREEN_MARGIN_H
    for cell, parts, of in CELL_CHOICES:
        side = FULL_SIDE_WIDTH * cell // ART_CELL
        wide = MARGIN + COLUMNS * cell + SIDE_GAP + side + MARGIN
        tall = MARGIN + ROWS * cell + MARGIN
        if wide <= room_w and tall <= room_h:
            return cell, parts, of
    return CELL_CHOICES[-1]         # smallest there is; better than nothing


CELL, CELL_PARTS, CELL_OF = pick_square_size()


def scaled(pixels, least=1):
    """A measurement from the full-size design, shrunk to this screen.

    Everything drawn by hand - text sizes, the side panel, the plaques
    behind the messages - is written at full size and passed through
    here, so one number decides the whole layout.
    """
    return max(least, pixels * CELL // ART_CELL)


SIDE_WIDTH = scaled(FULL_SIDE_WIDTH, 150)
BOARD_X, BOARD_Y = MARGIN, MARGIN
SIDE_X = BOARD_X + COLUMNS * CELL + SIDE_GAP
WINDOW_W = SIDE_X + SIDE_WIDTH + MARGIN
WINDOW_H = BOARD_Y + ROWS * CELL + MARGIN

# ---- Holly in the top corners (behind the blocks) ----
HOLLY_SIZE = scaled(56)     # how long the longest leaf is, in pixels
HOLLY_LEAF = "#2f8f4c"      # Christmas green
HOLLY_EDGE = "#0f3f22"      # near-black green outline, like the piece art
HOLLY_BERRY = "#d62828"     # the berries

# ---- Falling snow (behind the blocks) ----
SNOW_FLAKES = 45            # how many flakes
SNOW_MS = 50                # time between snow steps (smaller = smoother)
SNOW_FAINTNESS = (0.10, 0.22)   # 0 = invisible, 1 = pure white

# ---- Sound ----
SOUND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")
sound_on = True
music_on = True
MUSIC_FILE = os.path.join(SOUND_DIR, "music.wav")
music_proc = None  # the running music player, so it can be stopped
# The first sound player found on this computer is used (Linux, Mac).
PLAYER = next((p for p in ("paplay", "pw-play", "aplay", "afplay")
               if shutil.which(p)), None)

# ---- The elf on his shelf ----
# tkinter can only resize by whole numbers, so his size is a fraction:
# (3, 5) means three fifths. Make the bottom number smaller for a bigger elf,
# but much past (3, 4) and his hat reaches up behind the side panel.
ELF_SCALE = (3, 5)

# ---- Game controller (made for the Nintendo Switch Pro Controller) ----
# Which button does what. The names on the left are the buttons; the names
# on the right are actions from PAD_ACTIONS further down.
PAD_CONTROLS = {
    "dpad_left":  "left",
    "dpad_right": "right",
    "dpad_down":  "down",
    "stick_left":  "left",     # the left stick works like the D-pad...
    "stick_right": "right",
    "stick_down":  "down",     # ...but pushing it up does nothing, so no surprise slams
    "zl":         "rotate_back",   # left trigger: turn counter-clockwise
    "zr":         "rotate",        # right trigger: turn clockwise, like the Up key
    "b":          "slam",          # the only Chimney Slam button, so no accidents
                                   # (D-pad up does nothing, for the same reason)
    "plus":       "start_pause",
    "minus":      "music",
}
PAD_REPEATS = ("left", "right", "down")   # these keep going while held
PAD_POLL_MS = 16            # look at the controller about 60 times a second
PAD_REPEAT_DELAY_MS = 170   # hold this long before a move starts repeating
PAD_REPEAT_MS = 50          # then repeat this often
TRIGGER_PRESSED = 0.5       # ZL / ZR count as pressed past halfway (0 to 1)
STICK_PUSHED = 0.5          # the left stick counts once pushed past halfway (0 to 1)
KRINGLE_RUMBLE = 1.0        # how hard the controller shakes for 4 lines at once (0 to 1)
KRINGLE_RUMBLE_MS = 600     # and for how long

# Background pictures
DECOR_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "images", "decor")
decor = {}         # decor["brick"], decor["elf"]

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

# Krampus is a bar 3 blocks long: horns on top, then his face, then his body.
KRAMPUS = "Krampus"
PIECES[KRAMPUS] = {"cells": [(0, 0), (1, 0), (2, 0)],
                   "color": KRAMPUS_COLOR, "art": "krampus_bar"}
# The everyday pieces: Krampus is never picked as the "next" piece.
NORMAL_PIECES = [name for name in PIECES if name != KRAMPUS]

# The artwork lives in images/blocks45. Each piece has 4 pictures, one per
# rotation (_r0 to _r3), plus a small one (_next) for the "NEXT" box.
ART_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "images", "blocks45")
tiles = {}         # tiles[name][rotation][(row, col)] = one square of the picture
next_art = {}      # next_art[name] = small picture for the NEXT box
coal_art = None    # the picture of one lump of coal (None = use COAL_COLOR)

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
piece_naughty = False  # True while this piece has been played in Naughty mode
entering_name = False  # True while a new Super Elf is typing their name
showing_scores = False # True when H has paused the game to show the table
new_entry = None       # which row of the table to highlight (the newest elf)
name_box = None        # the box the name is typed into
play_ms = 0            # how long this game has been played (pauses don't count)
last_krampus_ms = None # when Krampus last came (None = not yet this game)

# ---- Setting up the Mechanics

# ---- Top 5 Super Elves ----
def load_scores():
    """Read the table as a list of [score, name], best first."""
    table = []
    try:
        with open(SCORES_FILE) as f:
            for line in f:
                points, _, name = line.strip().partition(" ")
                if points.isdigit():
                    table.append([int(points), name or "Elf"])
    except OSError:
        # No table yet: bring over the best score from the old version
        try:
            with open(OLD_HIGH_SCORE_FILE) as f:
                old = int(f.read().strip())
            if old > 0:
                table.append([old, "Old Best"])
        except (OSError, ValueError):
            pass
    table.sort(key=lambda entry: -entry[0])
    return table[:TOP_COUNT]


def save_scores():
    try:
        with open(SCORES_FILE, "w") as f:
            for points, name in super_elves:
                f.write(f"{points} {name}\n")
    except OSError:
        pass         # couldn't save; the game still works


def best_score():
    return super_elves[0][0] if super_elves else 0


def qualifies(points):
    """Is this score good enough for the Top 5?"""
    if points <= 0:
        return False
    return len(super_elves) < TOP_COUNT or points > super_elves[-1][0]


def add_score(name, points):
    """Put a new elf in the table and return which row they landed on."""
    entry = [points, name]
    super_elves.append(entry)
    super_elves.sort(key=lambda e: -e[0])   # ties: the older score stays ahead
    del super_elves[TOP_COUNT:]
    save_scores()
    return super_elves.index(entry)


super_elves = load_scores()


# ---- Sound effects ----
def start_player(path):
    """Start playing a .wav file in the background. Returns the player, or None."""
    if not os.path.exists(path):
        return None
    try:
        if sys.platform == "win32":
            import winsound
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        elif PLAYER:
            return subprocess.Popen([PLAYER, path], stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL)
    except OSError:
        pass         # no sound tonight; the game carries on
    return None


def play_sound(name):
    """Play sounds/<name>.wav without making the game wait for it."""
    if sound_on:
        start_player(os.path.join(SOUND_DIR, name + ".wav"))


# ---- Music ----
# The music file plays once; every few moments we check whether it has
# finished, and if so start it again. That's the whole loop.
# (Windows can only play one sound at a time, so music is Linux/Mac only.)
def music_check():
    global music_proc
    if music_on and sys.platform != "win32":
        if music_proc is None or music_proc.poll() is not None:
            music_proc = start_player(MUSIC_FILE)
    window.after(300, music_check)


def stop_music():
    global music_proc
    if music_proc is not None and music_proc.poll() is None:
        music_proc.terminate()
    music_proc = None


# ---- Rules ----
def fall_ms():
    """How long between automatic drops at the current level.
    Krampus is in a hurry, so he falls a bit faster than everyone else."""
    normal = max(MIN_FALL_MS, START_FALL_MS - (level - 1) * SPEEDUP_MS)
    if piece_name == KRAMPUS:
        return int(normal * KRAMPUS_FALL_SPEED)
    return normal


def playing():
    """True while the game is running (not paused, not over, not flashing)."""
    return started and not game_over and not paused and not flashing


def can_steer():
    """True when the player may move, turn or drop the falling piece.
    Nobody steers Krampus: he goes where he likes."""
    return playing() and piece_name != KRAMPUS


def rotate(cells):
    """Turn a shape 90 degrees clockwise."""
    turned = [(c, -r) for r, c in cells]
    min_r = min(r for r, c in turned)
    min_c = min(c for r, c in turned)
    return [(r - min_r, c - min_c) for r, c in turned]


def rotate_back(cells):
    """Turn a shape 90 degrees the other way (three clockwise turns = one back)."""
    return rotate(rotate(rotate(cells)))


def fits(cells, row, col):
    """Can this shape sit at this spot without hitting a wall or a block?"""
    for r, c in cells:
        rr, cc = row + r, col + c
        if cc < 0 or cc >= COLUMNS or rr >= ROWS:
            return False
        if rr >= 0 and board[rr][cc] is not None:
            return False
    return True


def piece_width(cells):
    """How many columns wide a shape is."""
    return max(c for r, c in cells) + 1


def krampus_allowed():
    """Has the game run long enough, and has it been long enough since his last visit?"""
    if play_ms < KRAMPUS_NOT_BEFORE_S * 1000:
        return False
    if last_krampus_ms is not None and play_ms - last_krampus_ms < KRAMPUS_MIN_GAP_S * 1000:
        return False
    return True


def spawn_piece():
    """Bring in the 'next' shape, or now and then let Krampus jump in instead.
    Krampus doesn't use up the 'next' piece: it is still waiting after him."""
    global next_name, last_krampus_ms
    if krampus_allowed() and random.random() < KRAMPUS_CHANCE:
        last_krampus_ms = play_ms
        turns = random.randrange(4)        # any way up...
        place_piece(KRAMPUS, turns, column=None)
        play_sound("giggle")
        return
    name = next_name or random.choice(NORMAL_PIECES)
    next_name = random.choice(NORMAL_PIECES)
    place_piece(name, 0, column=(COLUMNS - piece_width(PIECES[name]["cells"])) // 2)


def place_piece(name, turns, column):
    """Put a new shape at the top of the board, turned 'turns' times clockwise.
    column=None picks a random column where it fits across the board."""
    global piece_cells, piece_color, piece_row, piece_col
    global piece_name, piece_rot, piece_naughty
    cells = PIECES[name]["cells"]
    for _ in range(turns):
        cells = rotate(cells)
    if column is None:
        column = random.randint(0, COLUMNS - piece_width(cells))   # ...anywhere across
    piece_name = name
    piece_rot = turns
    piece_cells = cells
    piece_color = PIECES[name]["color"]
    piece_row = 0
    piece_col = column
    piece_naughty = not ghost_on
    if not fits(piece_cells, piece_row, piece_col):
        end_game()


def end_game():
    """The chimney is full. Ask for a name if it's a Top 5 score."""
    global game_over, new_entry
    game_over = True
    new_entry = None
    if qualifies(score):
        ask_for_name()


def ask_for_name():
    """Put a typing box on the board for the new Super Elf's name."""
    global entering_name, name_box
    entering_name = True
    short_enough = (window.register(lambda text: len(text) <= NAME_LENGTH), "%P")
    name_box = tk.Entry(canvas, font=("Arial", scaled(20, 9), "bold"),
                        width=NAME_LENGTH,
                        justify="center", bg=GRID_COLOR, fg=GOLD,
                        insertbackground=GOLD, relief="flat",
                        highlightthickness=2, highlightbackground=GOLD,
                        highlightcolor=GOLD,          # a gold ring, so you see it
                        validate="key", validatecommand=short_enough)
    canvas.create_window(COLUMNS * CELL // 2, int(ROWS * CELL * 0.52),
                         window=name_box, tags="namebox")
    name_box.bind("<Return>", save_name)
    name_box.focus_set()


def save_name(event=None):
    """Enter pressed in the name box: add them to the table and show it."""
    global entering_name, name_box, new_entry
    name = name_box.get().strip() or "Elf"
    new_entry = add_score(name, score)
    canvas.delete("namebox")
    name_box.destroy()
    name_box = None
    entering_name = False
    window.focus_set()
    play_sound("jingle")
    draw()
    return "break"   # stop this Enter from also starting a new game


def lock_piece():
    """Stick the falling shape onto the board, then check for full rows."""
    global flashing, flash_id
    for r, c in piece_cells:
        board[piece_row + r][piece_col + c] = piece_look(r, c)
    if krampus_leaves_coal() and not push_coal_row():
        end_game()        # the coal pushed the stack out of the chimney
        return
    full_rows = [r for r in range(ROWS) if None not in board[r]]
    if full_rows:
        if len(full_rows) >= 4:
            play_sound("hohoho")      # a Kringle! (4 lines at once)
            pad_rumble()              # ...and the controller shakes with it
        else:
            play_sound("jingle")
        flashing = full_rows          # flash them first...
        draw()
        flash_id = window.after(FLASH_MS, finish_clear)   # ...then clear
    else:
        spawn_piece()


def krampus_leaves_coal():
    """Krampus only leaves coal for naughty players (Naughty mode, no ghost).
    Coal already on the board stays there if the player switches back to Nice."""
    return piece_name == KRAMPUS and not ghost_on


def push_coal_row():
    """Krampus's mischief: everything moves up one row and a row of coal comes
    in at the bottom. One gap is left in it, so it can be cleared like any line.
    Returns False if a block was already in the top row (no room to push up)."""
    global board
    if any(look is not None for look in board[0]):
        return False
    gap = random.randrange(COLUMNS)
    coal_row = [coal_look() for _ in range(COLUMNS)]
    coal_row[gap] = None
    board = board[1:] + [coal_row]
    return True


def finish_clear():
    """Remove the flashing rows, drop everything above them, and score it."""
    global board, flashing, flash_id, score, lines, level
    count = len(flashing)
    kept = [row for i, row in enumerate(board) if i not in flashing]
    board = [[None] * COLUMNS for _ in range(count)] + kept
    points = LINE_POINTS.get(count, 800) * level
    if piece_naughty:
        points = int(points * NAUGHTY_BONUS)    # a little reward for living dangerously
    score += points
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
    """Load every piece's pictures, and the coal. Any piece whose pictures
    are missing quietly falls back to its plain color."""
    global coal_art
    for name in PIECES:
        load_piece_art(name)
    try:
        coal_art = fit_art(tk.PhotoImage(
            file=os.path.join(ART_DIR, "coal.png")))
    except tk.TclError:
        coal_art = None


def load_piece_art(name):
    """Load one piece's 4 pictures (one per rotation) and cut them into squares."""
    info = PIECES[name]
    try:
        tiles[name] = []
        cells = info["cells"]
        for rot in range(4):
            path = os.path.join(ART_DIR, f"{info['art']}_r{rot}.png")
            picture = fit_art(tk.PhotoImage(file=path))
            tiles[name].append({(r, c): cut_tile(picture, r, c)
                                for r, c in cells})
            cells = rotate(cells)     # the next picture is turned once more
        next_art[name] = fit_art(tk.PhotoImage(
            file=os.path.join(ART_DIR, f"{info['art']}_next.png")))
    except (tk.TclError, OSError):
        tiles.pop(name, None)
        next_art.pop(name, None)


def fit_art(picture):
    """Shrink a 45-pixel-a-square picture to this screen's square size.

    At full size there is nothing to do and the picture comes back as it
    was, so no quality is lost on a big screen.
    """
    if CELL == ART_CELL:
        return picture
    return shrink(picture, CELL_PARTS, CELL_OF)


def shrink(picture, parts, of):
    """A smaller copy of a picture: 'parts' out of 'of' (3 out of 5 = three
    fifths). tkinter only knows whole numbers, so we do it in two moves:
    blow the picture up 'parts' times, then keep every 'of'th pixel."""
    return picture.zoom(parts).subsample(of)


def load_decor():
    """Load the brick and elf pictures. Missing files just mean no decoration."""
    for key, filename in (("brick", "brick.png"), ("elf", "shelf_elf.png")):
        try:
            decor[key] = tk.PhotoImage(file=os.path.join(DECOR_DIR, filename))
        except tk.TclError:
            pass
    if "elf" in decor:
        # Shrunk twice over: once because he was too big to begin with,
        # again to match the squares on a smaller screen.
        decor["elf"] = shrink(decor["elf"], *ELF_SCALE)
        decor["elf"] = fit_art(decor["elf"])


def piece_look(r, c):
    """What one square of the falling piece looks like: a picture, or its color."""
    if piece_name in tiles:
        return tiles[piece_name][piece_rot][(r, c)]
    return piece_color


def coal_look():
    """What one square of coal looks like: the picture, or a dark color."""
    return coal_art if coal_art is not None else COAL_COLOR


# ---- Drawing ----
# Everything on the board is tagged "board" so draw() can wipe it clean
# each time without touching the snow, which is tagged "snow".
def draw_cell(row, col, look):
    """Draw one square. 'look' is either a picture or a color."""
    x, y = col * CELL, row * CELL
    if isinstance(look, str):
        canvas.create_rectangle(x + 1, y + 1, x + CELL - 1, y + CELL - 1,
                                fill=look, outline="", tags="board")
    else:
        canvas.create_image(x, y, image=look, anchor="nw", tags="board")


def draw_ghost(row, col, color):
    """An outline showing where the shape will land."""
    x, y = col * CELL, row * CELL
    canvas.create_rectangle(x + 3, y + 3, x + CELL - 3, y + CELL - 3,
                            outline=color, width=2, tags="board")


def draw_next():
    """Show the upcoming shape in the side panel."""
    next_canvas.delete("all")
    if next_name is None:
        return
    if next_name in next_art:
        next_canvas.create_image(int(next_canvas["width"]) // 2,
                                 int(next_canvas["height"]) // 2,
                                 image=next_art[next_name])
        return
    cells = PIECES[next_name]["cells"]
    color = PIECES[next_name]["color"]
    size = scaled(24, 8)
    width = (max(c for r, c in cells) + 1) * size
    height = (max(r for r, c in cells) + 1) * size
    x0 = (int(next_canvas["width"]) - width) // 2
    y0 = (int(next_canvas["height"]) - height) // 2
    for r, c in cells:
        x, y = x0 + c * size, y0 + r * size
        next_canvas.create_rectangle(x + 1, y + 1, x + size - 1, y + size - 1,
                                     fill=color, outline="")


def draw_message(text, height=0.5, color="white", size=18):
    """Text across the board. height: 0 = top, 0.5 = middle, 1 = bottom."""
    canvas.create_text(COLUMNS * CELL // 2, int(ROWS * CELL * height), text=text,
                       fill=color, font=("Arial", scaled(size, 7), "bold"),
                       justify="center", tags="board")


def draw_plaque(top, bottom, width=420):
    """A dark, gold-edged board to sit behind a message, so the words don't
    have to fight the grid and the snow. Heights work like draw_message's."""
    width = scaled(width, 120)
    x0 = (COLUMNS * CELL - width) // 2
    y0, y1 = int(ROWS * CELL * top), int(ROWS * CELL * bottom)
    canvas.create_rectangle(x0 + 6, y0 + 6, x0 + width + 6, y1 + 6,
                            fill="#000000", outline="", tags="board")   # shadow
    canvas.create_rectangle(x0, y0, x0 + width, y1, fill=BG_COLOR,
                            outline=GOLD, width=3, tags="board")


def draw_score_table(height):
    """The Top 5 Super Elves, in a gold-edged box. height works like draw_message."""
    w, h = scaled(380, 140), scaled(76 + TOP_COUNT * 36, 90)
    line_gap = scaled(36, 12)
    x0 = (COLUMNS * CELL - w) // 2
    y0 = int(ROWS * CELL * height)
    canvas.create_rectangle(x0, y0, x0 + w, y0 + h, fill=BG_COLOR,
                            outline=GOLD, width=2, tags="board")
    canvas.create_text(x0 + w // 2, y0 + scaled(30, 12),
                       text="★  TOP 5 SUPER ELVES  ★", fill=GOLD,
                       font=("Arial", scaled(16, 7), "bold"), tags="board")
    for i in range(TOP_COUNT):
        y = y0 + scaled(76, 30) + i * line_gap
        if i < len(super_elves):
            points, name = super_elves[i]
            points = f"{points:,}"
        else:
            points, name = "", "- - -"
        color = NICE_COLOR if i == new_entry else TEXT_COLOR
        font = ("Arial", scaled(15, 7), "bold")
        canvas.create_text(x0 + scaled(26, 8), y, text=f"{i + 1}.",
                           anchor="w", fill=GOLD, font=font, tags="board")
        canvas.create_text(x0 + scaled(60, 20), y, text=name, anchor="w",
                           fill=color, font=font, tags="board")
        canvas.create_text(x0 + w - scaled(26, 8), y, text=points, anchor="e",
                           fill=color, font=font, tags="board")


def draw():
    canvas.delete("board")
    for r in range(ROWS):
        for c in range(COLUMNS):
            if r in flashing:
                draw_cell(r, c, FLASH_COLOR)
            elif board[r][c] is not None:
                draw_cell(r, c, board[r][c])
            else:
                canvas.create_rectangle(c * CELL, r * CELL,
                                        (c + 1) * CELL, (r + 1) * CELL,
                                        outline=GRID_COLOR, tags="board")
    if started and not game_over and not flashing:
        if ghost_on:
            ghost_row = piece_row + drop_distance()
            for r, c in piece_cells:
                draw_ghost(ghost_row + r, piece_col + c, piece_color)
        for r, c in piece_cells:
            draw_cell(piece_row + r, piece_col + c, piece_look(r, c))

    if not started:
        draw_message("KRINGLE BLOCKS\n\nPress Enter or click to start\n(or + on a controller)\n\n"
                     "N  switches Naughty / Nice\n"
                     "(Naughty scores 25% more!)", 0.2)
        draw_score_table(0.42)
    elif entering_name:
        # Hard to miss on purpose: this is the one screen you must not walk
        # away from, because the name box is waiting for you.
        draw_plaque(0.25, 0.56)
        draw_message("GAME OVER", 0.285, TEXT_COLOR, 15)
        draw_message("★  NEW SUPER ELF!  ★", 0.335, GOLD, 24)
        draw_message(f"Score: {score:,}", 0.395, GOLD, 19)
        draw_message("Type your name, then press Enter", 0.45, TEXT_COLOR, 14)
    elif game_over:
        # 380 wide, the same as the score table underneath it, so the two
        # boards line up down the middle of the chimney.
        draw_plaque(0.138, 0.262, 380)
        draw_message(f"GAME OVER\nScore: {score:,}\nPress R (or +) to try again",
                     0.2, GOLD)
        draw_score_table(0.36)
    elif showing_scores:
        draw_score_table(0.3)
        draw_plaque(0.629, 0.691, 340)
        draw_message("Press H to keep playing", 0.66)
    elif paused:
        draw_message("PAUSED\nPress P (or +) to keep playing")

    room.itemconfig(score_text, text=f"{score:,}")
    room.itemconfig(lines_text, text=str(lines))
    room.itemconfig(level_text, text=str(level))
    room.itemconfig(high_text, text=f"{best_score():,}")
    if ghost_on:
        room.itemconfig(mode_text, text="NICE", fill=NICE_COLOR)
        room.itemconfig(mode_heading, text="MODE")
    else:
        room.itemconfig(mode_text, text="NAUGHTY", fill=NAUGHTY_COLOR)
        room.itemconfig(mode_heading, text="MODE  (+25% lines)")
    room.itemconfig(sound_text, text="ON" if sound_on else "OFF",
                    fill=GOLD if sound_on else "#8a8a8a")
    room.itemconfig(music_text, text="ON" if music_on else "OFF",
                    fill=GOLD if music_on else "#8a8a8a")
    draw_next()


# ---- Holly ----
# One leaf, drawn as a spiky outline pointing right, one unit long. make_holly
# stretches, spins and mirrors this same shape to make all six leaves.
HOLLY_OUTLINE = [(0.00, 0.00), (0.12, -0.09), (0.23, -0.23), (0.35, -0.10),
                 (0.49, -0.25), (0.63, -0.11), (0.78, -0.22), (0.92, -0.08),
                 (1.00, 0.00), (0.92, 0.08), (0.78, 0.22), (0.63, 0.11),
                 (0.49, 0.25), (0.35, 0.10), (0.23, 0.23), (0.12, 0.09)]


def holly_leaf(x, y, angle, length, facing):
    """One leaf growing out of (x, y). 'angle' is the way it points, in
    degrees (0 = straight across, 90 = straight down). 'facing' is 1 for the
    left corner and -1 to mirror the leaf for the right one."""
    turn = math.radians(angle)
    points = []
    for unit_x, unit_y in HOLLY_OUTLINE:
        long_x, long_y = unit_x * length, unit_y * length          # stretch it
        spun_x = long_x * math.cos(turn) - long_y * math.sin(turn)  # spin it
        spun_y = long_x * math.sin(turn) + long_y * math.cos(turn)
        points.append((x + facing * spun_x, y + spun_y))
    canvas.create_polygon(points, fill=HOLLY_LEAF, outline=HOLLY_EDGE,
                          width=2, tags="holly")


def make_holly():
    """A sprig of holly in each top corner of the board. It is drawn once and
    never again: the blocks are drawn on top of it, so a piece landing up
    there simply covers it, and nothing is ever hidden behind it."""
    for facing, x in ((1, 6), (-1, COLUMNS * CELL - 6)):
        for angle, share in ((14, 1.0), (62, 0.88)):
            holly_leaf(x, 8, angle, HOLLY_SIZE * share, facing)
        for across, down, size in ((9, 9, 5), (19, 15, 5), (8, 21, 4)):
            canvas.create_oval(x + facing * across - size, 8 + down - size,
                               x + facing * across + size, 8 + down + size,
                               fill=HOLLY_BERRY, outline=HOLLY_EDGE, tags="holly")


# ---- Falling snow ----
snowflakes = []    # each flake: [canvas item, speed, drift]


def mix(color, amount):
    """A color part way between the background and white (amount 0 to 1)."""
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    r, g, b = (int(v + (255 - v) * amount) for v in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


def make_snow():
    """Scatter the flakes across the board. They sit behind everything else."""
    width, height = COLUMNS * CELL, ROWS * CELL
    for _ in range(SNOW_FLAKES):
        size = random.uniform(1.5, 3.5)
        x, y = random.uniform(0, width), random.uniform(0, height)
        color = mix(BG_COLOR, random.uniform(*SNOW_FAINTNESS))
        item = canvas.create_oval(x, y, x + size, y + size, fill=color,
                                  outline="", tags="snow")
        speed = size * 0.45            # bigger flakes are closer, so faster
        snowflakes.append([item, speed, random.uniform(-0.3, 0.3)])
    canvas.tag_lower("snow")


def snow_step():
    """Move every flake down a little; one that leaves the bottom starts again at the top."""
    height, width = ROWS * CELL, COLUMNS * CELL
    for flake in snowflakes:
        item, speed, drift = flake
        canvas.move(item, drift, speed)
        x, y, _, _ = canvas.coords(item)
        if y > height or x < -4 or x > width:
            canvas.move(item, random.uniform(0, width) - x, -y - 4)
        if random.random() < 0.02:     # now and then, the wind changes
            flake[2] = random.uniform(-0.3, 0.3)
    window.after(SNOW_MS, snow_step)


# ---- The game clock ----
def tick():
    """Drop the shape one step, then schedule the next drop."""
    global tick_id, play_ms
    tick_id = None
    if game_over:
        return
    if playing():
        play_ms += fall_ms()      # one drop's worth of time has gone by (for Krampus)
        if not move(1, 0):
            lock_piece()
        draw()
    if not game_over:
        tick_id = window.after(fall_ms(), tick)


def restart(event=None):
    """Start a fresh game (used by the title screen and the R key)."""
    global board, game_over, paused, flashing, next_name, started
    global tick_id, flash_id, score, lines, level, showing_scores, new_entry
    global play_ms, last_krampus_ms
    if entering_name:
        return       # they're typing a name; 'r' is just a letter right now
    started = True
    showing_scores = False
    new_entry = None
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
    play_ms, last_krampus_ms = 0, None    # Krampus's clock starts again too
    spawn_piece()
    draw()
    tick_id = window.after(fall_ms(), tick)


# ---- Keyboard controls ----
def key_left(event):
    if can_steer():
        move(0, -1)
        draw()


def key_right(event):
    if can_steer():
        move(0, 1)
        draw()


def key_down(event):
    """Soft drop: one step down, with a small bonus."""
    global score
    if not can_steer():
        return
    if move(1, 0):
        score += SOFT_DROP_POINTS
    else:
        lock_piece()
    draw()


def turn_piece(clockwise):
    """Rotate the falling shape, nudging sideways if it's near a wall."""
    global piece_cells, piece_col, piece_rot
    if not can_steer():
        return
    turned = rotate(piece_cells) if clockwise else rotate_back(piece_cells)
    step = 1 if clockwise else -1
    for shift in (0, -1, 1, -2, 2):
        if fits(turned, piece_row, piece_col + shift):
            piece_cells = turned
            piece_rot = (piece_rot + step) % 4   # use the matching picture
            piece_col += shift
            break
    draw()


def key_up(event):
    """Up arrow: rotate clockwise."""
    turn_piece(clockwise=True)


last_slam = 0.0    # when the last Chimney Slam happened (seconds)


def key_space(event):
    """Hard drop: straight to the bottom, with a bigger bonus."""
    global piece_row, score, last_slam
    if not can_steer():
        return
    now = time.monotonic()
    if (now - last_slam) * 1000 < SLAM_COOLDOWN_MS:
        return       # too soon after the last slam: probably a double-tap
    last_slam = now
    d = drop_distance()
    piece_row += d
    score += d * HARD_DROP_POINTS
    lock_piece()
    draw()


def key_pause(event):
    global paused, showing_scores
    if game_over or not started:
        return
    paused = not paused
    showing_scores = False
    draw()


def key_start(event):
    """Enter or a click starts the game, but only from the title screen."""
    if not started and not entering_name:
        restart()


def key_mode(event):
    """Switch between Nice (ghost piece on) and Naughty (ghost piece off)."""
    global ghost_on, piece_naughty
    if entering_name:
        return
    ghost_on = not ghost_on
    if ghost_on:
        piece_naughty = False    # peeked at the ghost: no bonus for this piece
    draw()


def key_sound(event):
    """S turns the sound effects on and off."""
    global sound_on
    if entering_name:
        return
    sound_on = not sound_on
    draw()


def key_music(event):
    """M turns the music on and off."""
    global music_on
    if entering_name:
        return
    music_on = not music_on
    if not music_on:
        stop_music()
    draw()


def key_scores(event):
    """H shows the Top 5 Super Elves (and pauses the game while it's up)."""
    global showing_scores, paused
    if entering_name or not started or game_over:
        return       # the table is already showing on these screens
    showing_scores = not showing_scores
    paused = showing_scores
    draw()


# ---- Game controller ----
# Every PAD_POLL_MS, pad_check() asks the controller which buttons are held.
# A button that has just gone down does its action once; a move button that
# stays down repeats, the way a held keyboard key does.
pad = None         # the connected controller, or None
pad_held = {}      # button name -> time (ms) when a held button next repeats


def pad_start_pause():
    """The + button: start from the title screen, restart after Game Over,
    otherwise pause and unpause."""
    if not started:
        key_start(None)
    elif game_over:
        restart()
    else:
        key_pause(None)


# Each action name in PAD_CONTROLS, and what it does.
PAD_ACTIONS = {
    "left":        lambda: key_left(None),
    "right":       lambda: key_right(None),
    "down":        lambda: key_down(None),
    "slam":        lambda: key_space(None),
    "rotate":      lambda: turn_piece(clockwise=True),
    "rotate_back": lambda: turn_piece(clockwise=False),
    "start_pause": pad_start_pause,
    "music":       lambda: key_music(None),
}


def pad_start():
    """Get pygame ready to read controllers. Returns False if it can't."""
    global pygame
    if pygame is None:
        return False
    try:
        pygame.display.init()     # pygame only hears controllers with this on
        sdl_controller.init()
    except pygame.error:
        pygame = None             # no controllers tonight; keyboard still works
        return False
    return True


def pad_connect():
    """Pick up a controller that has been plugged in, or forget one that left."""
    global pad
    if pad is not None and not pad.attached():
        pad = None
        pad_held.clear()
    if pad is None:
        for i in range(sdl_controller.get_count()):
            if sdl_controller.is_controller(i):
                pad = sdl_controller.Controller(i)
                break


def pad_buttons():
    """The names of the buttons held down right now."""
    # The stick reports how far it's pushed: -1 is all the way left (or up),
    # +1 all the way right (or down), 0 is resting in the middle.
    stick_x = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTX) / 32767
    stick_y = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTY) / 32767
    held = {
        "stick_left":  stick_x < -STICK_PUSHED,
        "stick_right": stick_x > STICK_PUSHED,
        "stick_down":  stick_y > STICK_PUSHED,
        "dpad_left":  pad.get_button(pygame.CONTROLLER_BUTTON_DPAD_LEFT),
        "dpad_right": pad.get_button(pygame.CONTROLLER_BUTTON_DPAD_RIGHT),
        "dpad_up":    pad.get_button(pygame.CONTROLLER_BUTTON_DPAD_UP),
        "dpad_down":  pad.get_button(pygame.CONTROLLER_BUTTON_DPAD_DOWN),
        "a":          pad.get_button(pygame.CONTROLLER_BUTTON_A),
        "b":          pad.get_button(pygame.CONTROLLER_BUTTON_B),
        "plus":       pad.get_button(pygame.CONTROLLER_BUTTON_START),
        "minus":      pad.get_button(pygame.CONTROLLER_BUTTON_BACK),
        # ZL and ZR are "triggers": they report how far they're pressed
        "zl": pad.get_axis(pygame.CONTROLLER_AXIS_TRIGGERLEFT) / 32767 > TRIGGER_PRESSED,
        "zr": pad.get_axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT) / 32767 > TRIGGER_PRESSED,
    }
    return {name for name, down in held.items() if down}


def pad_press(held, now):
    """Do the action for each button that was just pressed or is repeating."""
    for button in held:
        action = PAD_CONTROLS.get(button)
        if action is None or entering_name:
            continue                  # names are typed on the keyboard
        if button not in pad_held:                  # just pressed
            PAD_ACTIONS[action]()
            pad_held[button] = now + PAD_REPEAT_DELAY_MS
        elif action in PAD_REPEATS and now >= pad_held[button]:
            PAD_ACTIONS[action]()                   # still held: repeat
            pad_held[button] = now + PAD_REPEAT_MS
    for button in list(pad_held):                   # forget let-go buttons
        if button not in held:
            del pad_held[button]


def pad_rumble():
    """Shake the controller for a Kringle. No controller, no shake, no fuss."""
    if pad is None:
        return
    try:
        # Two motors: a deep, heavy one and a light, buzzy one. Use both.
        pad.rumble(KRINGLE_RUMBLE, KRINGLE_RUMBLE, KRINGLE_RUMBLE_MS)
    except pygame.error:
        pass          # this controller can't rumble; the ho-ho-ho still plays


def pad_check():
    """Look at the controller, act on it, and come back shortly."""
    try:
        pygame.event.get()            # lets pygame update the buttons (we don't need the list)
        pad_connect()
        if pad is not None:
            pad_press(pad_buttons(), time.monotonic() * 1000)
    except pygame.error:
        pass                          # controller hiccup; try again next time
    window.after(PAD_POLL_MS, pad_check)


def on_close(event=None):
    """Closing the window (or Esc): stop the music too, or it would keep playing."""
    stop_music()
    window.destroy()


def key_fullscreen(event=None):
    """F11: switch between filling the screen and a normal window."""
    global fullscreen
    fullscreen = not fullscreen
    window.resizable(fullscreen, fullscreen)   # a fixed-size window can't fill the screen
    window.update_idletasks()   # let the desktop see that change first (Cinnamon needs it)
    window.attributes("-fullscreen", fullscreen)
    if not fullscreen:
        window.geometry(f"{WINDOW_W}x{WINDOW_H}")   # back to the normal size


def center_room(event=None):
    """Keep the game in the middle of the window, with bricks all around it.
    Runs whenever the window changes size (like going fullscreen)."""
    w, h = backdrop.winfo_width(), backdrop.winfo_height()
    x0 = max((w - WINDOW_W) // 2, 0)
    y0 = max((h - WINDOW_H) // 2, 0)
    room.place(x=x0, y=y0)
    backdrop.delete("all")
    if "brick" in decor:
        bw, bh = decor["brick"].width(), decor["brick"].height()
        # Start the tiles just off-screen, lined up with the bricks in the room
        for x in range(x0 % bw - bw, w, bw):
            for y in range(y0 % bh - bh, h, bh):
                backdrop.create_image(x, y, image=decor["brick"], anchor="nw")


# ---- Meat and Potatoes ----

# ---- Build the window ----
# The whole window is one big canvas called "room": bricks first, then the
# board and side panel sit on top of them, and the elf sits on his shelf.
window = tk.Tk()
window.title("Kringle Blocks")
window.configure(bg=BG_COLOR)
window.geometry(f"{WINDOW_W}x{WINDOW_H}")
window.resizable(False, False)
fullscreen = False

# In fullscreen the game sits in the middle; this "backdrop" fills the
# rest of the screen with more bricks. In a normal window it's hidden.
backdrop = tk.Canvas(window, bg="#2a1612", highlightthickness=0)
backdrop.place(x=0, y=0, relwidth=1, relheight=1)

room = tk.Canvas(window, width=WINDOW_W, height=WINDOW_H, bg="#2a1612",
                 highlightthickness=0)
room.place(x=0, y=0)
load_decor()   # pictures can only be loaded once a window exists

# Chimney bricks, tiled across the whole window
if "brick" in decor:
    bw, bh = decor["brick"].width(), decor["brick"].height()
    for x in range(0, WINDOW_W, bw):
        for y in range(0, WINDOW_H, bh):
            room.create_image(x, y, image=decor["brick"], anchor="nw")

# Iron frame around the board, like a fireplace opening
board_w, board_h = COLUMNS * CELL, ROWS * CELL
room.create_rectangle(BOARD_X - 7, BOARD_Y - 7, BOARD_X + board_w + 7,
                      BOARD_Y + board_h + 7, fill=FRAME_COLOR, outline="#000000")
room.create_rectangle(BOARD_X - 2, BOARD_Y - 2, BOARD_X + board_w + 1,
                      BOARD_Y + board_h + 1, outline=GOLD)

canvas = tk.Canvas(room, width=board_w, height=board_h,
                   bg=BG_COLOR, highlightthickness=0)
room.create_window(BOARD_X, BOARD_Y, window=canvas, anchor="nw")

# Side panel: a dark plaque hung on the bricks
PANEL_BOTTOM = BOARD_Y + scaled(730, 300)   # fits the controls list
room.create_rectangle(SIDE_X + 4, BOARD_Y + 4, SIDE_X + SIDE_WIDTH + 4,
                      PANEL_BOTTOM + 4, fill="#000000", outline="")   # shadow
room.create_rectangle(SIDE_X, BOARD_Y, SIDE_X + SIDE_WIDTH, PANEL_BOTTOM,
                      fill=BG_COLOR, outline=GOLD, width=2)
TEXT_X = SIDE_X + scaled(16, 6)


def panel_heading(text, y, x=TEXT_X):
    return room.create_text(x, y, text=text, anchor="nw",
                            font=("Arial", scaled(13, 7), "bold"),
                            fill=TEXT_COLOR)


def panel_value(y, x=TEXT_X):
    """A spot for a number; draw() fills in the text."""
    return room.create_text(x, y, text="", anchor="nw",
                            font=("Arial", scaled(23, 10), "bold"), fill=GOLD)


panel_heading("NEXT", BOARD_Y + scaled(8, 4))
next_canvas = tk.Canvas(room, width=SIDE_WIDTH - scaled(32, 12),
                        height=scaled(80, 34), bg=GRID_COLOR,
                        highlightthickness=0)
room.create_window(TEXT_X, BOARD_Y + scaled(32, 14), window=next_canvas,
                   anchor="nw")

y = BOARD_Y + scaled(122, 52)
STEP = scaled(60, 26)   # one heading plus its number, with a little air
GAP = scaled(20, 9)     # from a heading down to its number
WIDE = scaled(96, 40)   # MUSIC sits to the right of SOUND
panel_heading("SCORE", y);  score_text = panel_value(y + GAP);  y += STEP
panel_heading("LINES", y);  lines_text = panel_value(y + GAP);  y += STEP
panel_heading("LEVEL", y);  level_text = panel_value(y + GAP);  y += STEP
panel_heading("BEST", y);   high_text = panel_value(y + GAP);   y += STEP
mode_heading = panel_heading("MODE", y)
mode_text = panel_value(y + GAP);  y += STEP
panel_heading("SOUND", y);  sound_text = panel_value(y + GAP)
panel_heading("MUSIC", y, TEXT_X + WIDE)
music_text = panel_value(y + GAP, TEXT_X + WIDE);  y += STEP

room.create_line(TEXT_X, y - 4, SIDE_X + SIDE_WIDTH - scaled(14, 6), y - 4,
                 fill=GRID_COLOR)
CONTROLS = [("←  →", "Move"), ("↑", "Rotate"), ("↓", "Drop a Step"),
            ("Space", "Chimney Slam"), ("P", "Pause"), ("R", "Restart"),
            ("N", "Naughty / Nice"), ("S", "Sound"), ("M", "Music"),
            ("H", "Super Elves"), ("Enter", "Start"),
            ("F11", "Fullscreen"), ("Esc", "Quit")]
CONTROL_STEP = scaled(18, 11)   # per line, keeping the list above the elf
CONTROL_FONT = scaled(11, 7)
for i, (key, action) in enumerate(CONTROLS):
    row_y = y + scaled(8, 4) + i * CONTROL_STEP
    room.create_text(TEXT_X, row_y, text=key, anchor="nw",
                     font=("Arial", CONTROL_FONT, "bold"), fill=GOLD)
    room.create_text(TEXT_X + scaled(58, 24), row_y, text=action, anchor="nw",
                     font=("Arial", CONTROL_FONT), fill=TEXT_COLOR)

# The elf, sitting on his shelf in the bottom right corner
if "elf" in decor:
    room.create_image(SIDE_X + SIDE_WIDTH // 2, WINDOW_H - 2,
                      image=decor["elf"], anchor="s")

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
window.bind("<s>", key_sound)
window.bind("<S>", key_sound)
window.bind("<m>", key_music)
window.bind("<M>", key_music)
window.bind("<h>", key_scores)
window.bind("<H>", key_scores)
window.bind("<F11>", key_fullscreen)
window.bind("<Escape>", on_close)    # quit right away, even mid-game
backdrop.bind("<Configure>", center_room)
window.protocol("WM_DELETE_WINDOW", on_close)
if START_FULLSCREEN:
    key_fullscreen()

load_art()   # load the Christmas pictures (must come after the window exists)
make_holly() # hang the holly in the top corners, behind everything
make_snow()  # scatter the snowflakes behind the board
draw()       # show the title screen; the game starts when the player is ready
snow_step()  # start the snow falling
music_check()  # start the music (and keep it looping)
if pad_start():
    pad_check()  # start listening for a game controller
window.mainloop()

# HoboChocolate (R. Johnson), Caius Johnson & Claude (Anthropic) 11/2026
