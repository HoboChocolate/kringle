#!/usr/bin/env python3
"""Take the project screenshots for Kringle Blocks.

Run it from anywhere:

    python3 tools/screenshots.py

It resets the Top 5 Super Elves to the showcase list, plays a game on its
own, and photographs three moments:

    screenshots/gameplay.png     a game in progress
    screenshots/super_elves.png  the Top 5 table
    screenshots/high_score.png   typing a name after a good score

It also makes the two pictures the website uses, in
../hobochocolate_com/public/img/, if that folder is next to this one.

These are photographs of the real game: kringle_stepN.py is loaded and run,
with only its window.mainloop() swapped out so this script can drive it a
piece at a time instead of waiting for a player. It needs a screen, so run
it on the desktop, not over a plain ssh session.

HoboChocolate (R. Johnson), Caius Johnson & Claude (Anthropic) 12/2026
"""
import glob
import os
import random
import re
import shutil
import subprocess
import sys
import time
import tkinter as tk

WIDTH, HEIGHT = 726, 940      # the game's window, which is what gets photographed

# The list the screenshots should show. One "score name" per line, the same
# format the game itself writes.
SHOWCASE = """\
10000 Santa
8000 Rudolph
6000 Mrs. Claus
3000 Random Elf
1 Krampus
"""

# The pictures the website uses, and how they are made from the shots above.
# (source shot, name on the site, crop box or None for the whole thing)
WEBSITE = [
    ("gameplay.png", "kringle-gameplay.png", None),
    ("super_elves.png", "kringle-super-elves.png", None),
    ("gameplay.png", "kringle-blocks.png", (42, 440, 726, 940)),   # the project card
]

random.seed(20261207)         # the same game every time, so a reshoot matches

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = os.path.dirname(HERE) if os.path.basename(HERE) == "tools" else HERE
SHOTS = os.path.join(GAME_DIR, "screenshots")
SITE_IMG = os.path.join(os.path.dirname(GAME_DIR), "hobochocolate_com", "public", "img")


def newest_step_file():
    """The current game: the highest-numbered kringle_stepN.py."""
    found = []
    for path in glob.glob(os.path.join(GAME_DIR, "kringle_step*.py")):
        match = re.search(r"kringle_step(\d+)\.py$", path)
        if match:
            found.append((int(match.group(1)), path))
    if not found:
        sys.exit(f"No kringle_step*.py found in {GAME_DIR}")
    return max(found)[1]


# ---- the scores the screenshots will show ----
def reset_scores(announce=True):
    path = os.path.join(GAME_DIR, "superelves.txt")
    if announce and os.path.exists(path):
        print("The scores being replaced (superelves.txt is not in git, so this\n"
              "is the only copy — write down any you want to keep):")
        with open(path) as f:
            for line in f:
                print("   ", line.rstrip())
    with open(path, "w") as f:
        f.write(SHOWCASE)
    if announce:
        print("Top 5 reset to the showcase list.\n")


# ---- loading the real game ----
def load_game(path):
    """Run the game, but hold on to its mainloop so we can drive it ourselves."""
    source = open(path).read()
    if "window.mainloop()" not in source:
        sys.exit(f"{path} doesn't end with window.mainloop(); nothing to take over.")
    source = source.replace("window.mainloop()", "pass  # driven by screenshots.py")
    game = {"__file__": path, "__name__": "__main__"}
    exec(compile(source, os.path.basename(path), "exec"), game)
    # Quiet, please. The panel still reads SOUND ON / MUSIC ON, because that
    # is what it says in a normal game; only the files it looks for are gone.
    game["SOUND_DIR"] = os.path.join(GAME_DIR, "no-sounds-while-shooting")
    game["MUSIC_FILE"] = os.path.join(game["SOUND_DIR"], "music.wav")
    return game


# ---- photographing the window ----
def capture_tool():
    """Pick a way to photograph one window, from whatever is installed."""
    if shutil.which("import"):
        return "import"
    if shutil.which("magick"):
        return "magick"
    if shutil.which("gnome-screenshot"):
        return "gnome-screenshot"
    if shutil.which("scrot"):
        return "scrot"
    if shutil.which("ffmpeg"):
        return "ffmpeg"
    sys.exit("No screenshot tool found. The usual fix on Linux Mint is:\n"
             "    sudo apt install imagemagick")


def capture(game, tool, path):
    window = game["window"]
    window.lift()
    window.focus_force()
    for _ in range(6):
        window.update()
        time.sleep(0.05)
    window_id = hex(window.winfo_id())

    if tool in ("import", "magick"):
        cmd = ["import"] if tool == "import" else ["magick", "import"]
        subprocess.run(cmd + ["-window", window_id, path], check=True)
    elif tool == "gnome-screenshot":
        subprocess.run(["gnome-screenshot", "--window", "--remove-border",
                        "--include-pointer=false", "-f", path], check=True)
    elif tool == "scrot":
        subprocess.run(["scrot", "-u", "-o", path], check=True)
    else:
        x, y = window.winfo_rootx(), window.winfo_rooty()
        display = os.environ.get("DISPLAY", ":0")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "x11grab",
                        "-video_size", f"{WIDTH}x{HEIGHT}",
                        "-i", f"{display}+{x},{y}", "-frames:v", "1", path],
                       check=True)

    size = ""
    try:                       # just to report it; Pillow is not required
        from PIL import Image
        size = " (%d x %d)" % Image.open(path).size
    except Exception:
        pass
    print(f"  {os.path.basename(path)}{size}  score {game['score']:,} "
          f"lines {game['lines']} level {game['level']}")


# ---- a player good enough to look like someone who knows the game ----
CARELESS = 0.03    # how often to drop a piece somewhere without thinking


def stack_height(game):
    for r in range(game["ROWS"]):
        if any(look is not None for look in game["board"][r]):
            return game["ROWS"] - r
    return 0


def judge(game, cells, row, col):
    """Score a landing spot. The weights are the well-known ones for this
    kind of game: a hole costs far more than a little extra height, which
    is what keeps the pile out of the chimney."""
    columns, rows = game["COLUMNS"], game["ROWS"]
    board = [list(line) for line in game["board"]]
    for r, c in cells:
        board[row + r][col + c] = "x"
    cleared = sum(1 for line in board if None not in line)
    board = [line for line in board if None in line]
    board = [[None] * columns for _ in range(rows - len(board))] + board

    heights, holes = [], 0
    for c in range(columns):
        top = rows
        for r in range(rows):
            if board[r][c] is not None:
                top = r
                break
        heights.append(rows - top)
        holes += sum(1 for r in range(top + 1, rows) if board[r][c] is None)
    bumpiness = sum(abs(heights[i] - heights[i + 1]) for i in range(columns - 1))
    return (0.760666 * cleared) - (0.510066 * sum(heights)) \
         - (0.35663 * holes) - (0.184483 * bumpiness)


def choose_spot(game, careless):
    """Where to put the falling piece. Now and then, somewhere careless —
    a board played perfectly is a dull thing to look at."""
    cells = game["PIECES"][game["piece_name"]]["cells"]
    options = []
    for turns in range(4):
        shape = cells
        for _ in range(turns):
            shape = game["rotate"](shape)
        width = game["piece_width"](shape)
        for col in range(game["COLUMNS"] - width + 1):
            if not game["fits"](shape, 0, col):
                continue
            row = 0
            while game["fits"](shape, row + 1, col):
                row += 1
            options.append((turns, col, shape, judge(game, shape, row, col)))
    if not options:
        return None
    if random.random() < careless:
        return random.choice(options)[:3]
    return max(options, key=lambda option: option[3])[:3]


def play_one_piece(game, careless):
    """Put the falling piece where it was decided, and slam it home."""
    spot = choose_spot(game, careless)
    if spot is None:
        return False
    turns, col, shape = spot
    # Set it directly: steering with the keys risks a wall-kick turning the
    # piece somewhere else on the way over.
    game["piece_cells"] = shape
    game["piece_rot"] = turns
    game["piece_col"] = col
    game["piece_row"] = 0
    game["last_slam"] = 0          # the anti-double-tap guard isn't for us
    game["key_space"](None)
    if game["flashing"]:           # don't wait out the flash, just finish it
        if game["flash_id"] is not None:
            game["window"].after_cancel(game["flash_id"])
            game["flash_id"] = None
        game["finish_clear"]()
    game["window"].update()
    return not game["game_over"]


def crop_image(src, out, box):
    """Cut a smaller picture out of a bigger one. Returns False if there is
    nothing on this computer that can do it."""
    left, top, right, bottom = box
    geometry = f"{right - left}x{bottom - top}+{left}+{top}"
    for cmd in (["convert"], ["magick"]):
        if shutil.which(cmd[0]):
            subprocess.run(cmd + [src, "-crop", geometry, "+repage", out], check=True)
            return True
    try:
        from PIL import Image
    except ImportError:
        return False
    Image.open(src).convert("RGB").crop(box).save(out)
    return True


def main():
    step_file = newest_step_file()
    print(f"Game:  {os.path.basename(step_file)}")
    print(f"Shots: {SHOTS}\n")
    os.makedirs(SHOTS, exist_ok=True)
    os.chdir(GAME_DIR)

    reset_scores()
    tool = capture_tool()
    print(f"Photographing with: {tool}\n")

    game = load_game(step_file)
    window = game["window"]
    window.geometry(f"{WIDTH}x{HEIGHT}+80+60")
    window.update()

    # The clock would drop pieces under us, so it is switched off; every move
    # here is a deliberate one. With no clock, play_ms stays at nought, which
    # is also why Krampus keeps away — these are the ordinary game.
    game["restart"](None)
    if game["tick_id"] is not None:
        window.after_cancel(game["tick_id"])
        game["tick_id"] = None

    done = set()
    pieces = 0
    while pieces < 2000 and not game["game_over"]:
        pieces += 1
        if not play_one_piece(game, CARELESS):
            break
        height = stack_height(game)

        if "gameplay" not in done and game["lines"] >= 14 and 6 <= height <= 9:
            game["draw"]()
            capture(game, tool, os.path.join(SHOTS, "gameplay.png"))
            done.add("gameplay")

        if ("super_elves" not in done and "gameplay" in done
                and game["lines"] >= 20 and 5 <= height <= 9):
            game["key_scores"](None)        # H: bring up the Top 5
            game["draw"]()
            capture(game, tool, os.path.join(SHOTS, "super_elves.png"))
            game["key_scores"](None)        # put it away and carry on
            game["draw"]()
            done.add("super_elves")

        if game["score"] > 9000 and game["lines"] >= 30:
            break

    # The last shot: fill the chimney so the game ends the way it would in a
    # real game, then let the name box come up and type a name into it.
    while not game["game_over"] and pieces < 2300:
        pieces += 1
        if not play_one_piece(game, 1.0):   # stop thinking
            break

    if game["entering_name"]:
        game["name_box"].insert(0, "Caius")
        game["name_box"].focus_set()
        game["draw"]()
        capture(game, tool, os.path.join(SHOTS, "high_score.png"))
        done.add("high_score")
    else:
        print("  !! the game ended without making the Top 5; no high_score.png")

    # Never leave this script's own game in the table.
    reset_scores(announce=False)

    # ---- the website's copies ----
    if os.path.isdir(SITE_IMG):
        print(f"\nWebsite pictures in {SITE_IMG}:")
        for source, name, box in WEBSITE:
            src = os.path.join(SHOTS, source)
            if not os.path.exists(src):
                continue
            out = os.path.join(SITE_IMG, name)
            if box is None:
                shutil.copyfile(src, out)
                print(f"  {name}")
            elif crop_image(src, out, box):
                print(f"  {name}  (cropped from {source})")
            else:
                print(f"  {name}  SKIPPED — no way to crop here. Either\n"
                      f"      sudo apt install imagemagick   (or python3-pil)\n"
                      f"      and run this again.")
    else:
        print(f"\nNo website folder at {SITE_IMG}; skipped the site pictures.")

    print("\nDone. Have a look at them, then commit:")
    print(f"  cd {GAME_DIR} && git add screenshots && git commit -m "
          f"'Retake screenshots with the new shelf elf'")
    if os.path.isdir(SITE_IMG):
        site = os.path.dirname(os.path.dirname(SITE_IMG))
        print(f"  cd {site} && git add public/img && git commit -m "
              f"'Update Kringle Blocks pictures'")
    window.destroy()


main()
