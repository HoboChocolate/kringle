# Kringle Blocks

A Christmas falling-blocks game in Python + tkinter, designed and directed by
HoboChocolate (R. Johnson) and his son Caius, built with help from Claude.

## Running it

    python3 kringle_step10.py

A game controller (made for the Nintendo Switch Pro Controller) works if
pygame is installed; without it the game is keyboard-only.

The newest `kringle_stepN.py` is the current version; earlier step files are kept
as history. New features go into a new step file unless asked otherwise.

## Layout

- `kringle_stepN.py` — the whole game in one file. Sections, top to bottom:
  settings, pieces, game state, scores, sound/music, rules, artwork, drawing,
  snow, game clock, keys, window building.
- `images/blocks45/` — piece art: `<art>_r0..r3.png` (one per rotation) and `<art>_next.png`,
  plus `coal.png` (one square, for Krampus's coal row).
- `images/decor/` — `brick.png` (tiles seamlessly) and `shelf_elf.png`.
- `sounds/` — `jingle.wav`, `hohoho.wav`, `giggle.wav` (Krampus), `music.wav` (any .wav of the same name can replace them).
  `*_original.wav` are local backups from before we changed a sound; not in git.
- `superelves.txt` / `highscore.txt` — local scores, not committed to git.

## How we work

- The owner reads the code to learn, so keep it plain and readable: one job per
  function, settings as named constants near the top, short comments that say *why*.
- Explain changes in plain language, pointing to which function does what.
- Test before saying something works. The game needs a display; logic can be
  tested by importing pieces of it or running under Xvfb.
- Missing art or sound files must never crash the game; fall back quietly.
- Keep the credits header at the top of the file.
- Git: small commits with clear messages; explain each git step the first few times.
