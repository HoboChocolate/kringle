# 🎄 Kringle Blocks 🎄

*'Twas the night before Christmas, and all through the house,
the presents kept falling — so grab your mouse!*
*(Actually, grab the arrow keys. Or a controller. The mouse just starts the game.)*

**Kringle Blocks** is a cozy Christmas falling-blocks game. Santa, reindeer,
candy canes, presents, and Christmas trees tumble down the chimney, and it's your
job to stack them into neat rows before they pile up to the top. Snow drifts down
behind the board, holly hangs in the top corners, an elf keeps watch from his
shelf, and if you clear four rows at once... well, you'll hear about it.
**Ho ho ho!**

🔗 **Project page:** [hobochocolate.com/kringle-blocks](https://hobochocolate.com/kringle-blocks)

![A game of Kringle Blocks in progress](screenshots/gameplay.png)

## 🎁 Meet the Pieces

| Piece | Shape |
|---|---|
| 🎅 **Santa** | the long one: four in a row |
| 🎁 **Present** | the square |
| 🍬 **Candy Canes** | the two hooked shapes, one bending each way |
| 🦌 **Reindeer** | the two zig-zags, one leaning each way |
| 🎄 **Tree** | the T shape, with a star on top |
| 😈 **Krampus** | a short bar, three long: horns, face, and furry tummy (see below) |

## ❄️ How to Play

Move and turn the falling pieces so they fill complete rows across the board.
A full row flashes and disappears, and you score points. Clear more rows at once
for more points, and every 10 rows the game gets faster.

Clear **four rows at once** and you've made a **Kringle**: Santa shouts
"Ho ho ho!" and, if you're using a controller, it rumbles in your hands.

### Look Out for Krampus!

*Caius's idea.* Every so often, **Krampus** giggles and jumps in instead of the
next piece, at any angle and in any column. He falls a bit faster, and you can't
move, turn, or drop him.

If you're playing in **Naughty mode** when he lands, he pushes a **row of coal**
in from the bottom, lifting the whole stack. The coal row has one gap, so you can
clear it like any other row. In Nice mode he just lands and leaves no coal, but
coal that's already there stays put when you switch back to Nice.

He never comes in the first 30 seconds of a game, and he takes a break between visits.

### Nice or Naughty?

- **Nice mode** shows a ghost outline of where your piece will land. Friendly!
- **Naughty mode** hides the ghost, so you're on your own. Rows cleared with a
  piece you played all the way in Naughty mode score **25% more**.

Press **N** at any time to switch. (Peeking at the ghost halfway through a piece
means that piece doesn't get the Naughty bonus. Santa sees everything.)

### Scoring

| Rows cleared at once | Points (times your level) |
|---|---|
| 1 | 100 |
| 2 | 300 |
| 3 | 500 |
| 4 — a **Kringle**! | 800 |

You also get a little extra for dropping pieces yourself: 1 point per row with
↓, and 2 points per row with a Chimney Slam.

## 🏆 Top 5 Super Elves

Beat the lowest score on the board and you become a **Super Elf**: type your name, and
it's saved on the Top 5 list. Press **H** during a game to check the standings.

![Typing your name in after a new high score](screenshots/high_score.png)

![The Top 5 Super Elves](screenshots/super_elves.png)

## 🎮 Controls

| Keyboard | Controller (Nintendo Switch Pro Controller) | What it does |
|---|---|---|
| ← → | D-pad or left stick | Move |
| ↑ | ZR | Rotate clockwise |
| | ZL | Rotate counter-clockwise |
| ↓ | D-pad or left stick down | Drop a step |
| Space | B | **Chimney Slam** (drop all the way) |
| P | + | Pause |
| R | + (after Game Over) | Restart |
| Enter, or click | + | Start |
| N | | Naughty / Nice |
| S | | Sound effects on / off |
| M | − | Music on / off |
| H | | Top 5 Super Elves |
| F11 | | Fullscreen on / off |
| Esc | | Quit |

## 🛷 Getting It Running

You'll need **Python 3** with **tkinter** (most systems already have it).

```
python3 kringle_step10.py
```

The game measures your screen when it starts and picks the biggest board that
fits, so it works on a small laptop as well as a big monitor. On a 1366x768
screen the squares come out at 30 pixels instead of 45; on anything roomy you
get the full size. **F11** fills the screen either way.

If you get an error about `tkinter` on Debian, Ubuntu, or Linux Mint:

```
sudo apt install python3-tk
```

**Want to play with a controller?** Install pygame, and the game will find your
controller automatically. On Debian, Ubuntu, or Linux Mint:

```
sudo apt install python3-pygame
```

(On other systems, `pip install pygame` usually does the trick.)

Without pygame, the game simply runs with the keyboard.

Sound effects and music play on **Linux** and **Mac**. Developed and played on
Linux Mint.

## 🧝 Make It Your Own

- **Your own sounds:** put any `.wav` file named `jingle.wav`, `hohoho.wav`,
  `giggle.wav` (Krampus), or `music.wav` in the `sounds` folder. The "Ho ho ho!" in this game was recorded
  by Randolph J Johnson himself.
- **Your own settings:** speed, scoring, colors, snow, and controller buttons all
  sit in clearly labeled blocks near the top of the game file.
- **Missing a picture or sound?** No problem. The game falls back to plain
  colored blocks and carries on quietly.

## 📜 How It Was Made

Kringle Blocks was built one step at a time, and every step is kept in the repo:
`kringle_step2.py` through `kringle_step10.py` show the game growing, from the first
falling blocks to Christmas art, sound, Super Elves, controller support,
fullscreen, and Krampus, through step 9's holly, roomier side panel, and gold
plaques behind the messages, to step 10, which sizes the game to your screen.
The newest step file is always the current game.

## 🎅 Credits

Designed and directed by **Randolph J Johnson** and his son **Caius**, built with
lots of help from [Claude](https://claude.ai) (Anthropic).

*No reindeer were harmed in the making of this game. Several were rotated.*

## 📃 License

MIT: share it, change it, and pass it along. See the `LICENSE` file for details.

🎄 **Merry Christmas, and happy stacking!** 🎄
