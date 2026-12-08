# E2games

Games for Enigma2 receivers (developed for OpenViX). Games: **Pinball** (three tables), **Solitaire** (Klondike), **Bubble Shooter**, **Sudoku**, **Blocks** (falling blocks), **2048**, **Diamond Mine** (a digging game in the style of the classic rocks-and-diamonds games, with its own rules code, graphics and caves) and **LCD Runner** (a platform game in the style of the old handheld LCD games, with its own characters, graphics and courses), **Snake**, **Four in a Row** (against the computer on three levels, or two players), **Mouse Maze** (a maze chase game: a mouse, four cats and cheese, with its own mazes and characters) **Star Defense** (a shoot-'em-up against marching space creatures, with its own creatures and graphics), **Chess**, **Backgammon** (both against the computer or two players) **Bowling** (ten-pin, seen from above, with pin physics) **Billiards** (eight-ball pool against the computer or two players), **Last Card** (a shedding card game against one to three computer players, with its own cards) **Sea Battle** (place your fleet and sink the computer's, with its own graphics) **Balloon Flight** (a hot air balloon side-scroller over the countryside, through caves and factory halls, with its own graphics) **Minigolf** (18 holes for one to four players, with sand, water, slopes, bumpers, a windmill and a moving gate), **Mahjong** (mahjong solitaire on four layouts, with its own tiles; every deal can be cleared) **Connect Dots** (join the dots of each colour with lines that fill the grid; endless puzzles from 5 x 5 to 10 x 10), **Sliding Puzzle** (3 x 3 to 5 x 5, with numbers or one of two original pictures) and **Air Hockey** (against the computer on three levels).

- Native Enigma2 plugin (no pygame/SDL needed): `plugin.py` (menu), one screen module per game (`pinball.py`, `solitaire.py`, `bubble.py`, `sudoku.py`, `blocks.py`, `g2048.py`, `mine.py`, `runner.py`, `snake.py`, `four.py`, `maze.py`, `invaders.py`, `chess.py`, `backgammon.py`, `bowling.py`, `billiards.py`, `lastcard.py`, `seabattle.py`, `balloon.py`, `minigolf.py`, `mahjong.py`, `dots.py`, `slide.py`, `hockey.py`) and a pure-Python engine for each (`pinball_engine.py`, `solitaire_engine.py`, `bubble_engine.py`, `sudoku_engine.py`, `blocks_engine.py`, `g2048_engine.py`, `mine_engine.py`, `runner_engine.py`, `snake_engine.py`, `four_engine.py`, `maze_engine.py`, `invaders_engine.py`, `chess_engine.py`, `backgammon_engine.py`, `bowling_engine.py`, `billiards_engine.py`, `lastcard_engine.py`, `seabattle_engine.py`, `balloon_engine.py`, `minigolf_engine.py`, `mahjong_engine.py`, `dots_engine.py`, `slide_engine.py`, `hockey_engine.py`).
- Languages: English (source) and Finnish (`plugin/po/fi.po`), chosen automatically from the system language.
- HD (1280x720), FHD (1920x1080) and WQHD (2560x1440) skins are supported; screens are centred on the desktop.
  Only the WQHD pictures are installed (`images/wqhd`): on smaller skins `plugin/imageload.py` makes
  each picture smaller with Enigma2's own picture loader when it is first needed. A picture that should
  look different at a smaller size can still be given its own file in `images/hd` or `images/fhd`;
  such a file is always used first.
- Start menu is a grid of game icons (arrows to choose, OK to play). Other game plugins that are installed separately (Chess, Uno, Pacman, Tetris and similar) are shown in the menu too, so they can be started from the same place; they are not part of this package.

## Install

    opkg install /tmp/enigma2-plugin-extensions-e2games_<version>_all.ipk
    # then restart the GUI

## Controls

In every game the HELP key opens the receiver's own remote control help for that screen.

Pinball: LEFT / RED = left flipper, RIGHT / BLUE = right flipper, UP = both flippers,
OK / DOWN = hold and release to launch, YELLOW = change table (between games), EXIT = back to the menu.

Balloon Flight: hold OK (or UP) down to light the burner and rise; let go and the balloon sinks
slowly, DOWN lets hot air out to sink faster. The landscape slides past by itself: collect the coins
and keep clear of trees, buildings, birds, rocks, bats, crates, cranes and drones. Nine levels in
the countryside, caves and factory halls; three balloons, and every 100 coins give an extra one.
LEFT / RIGHT choose the start level among those reached. RED = pause, GREEN = speed, YELLOW = new
game, EXIT = back to the menu.

Minigolf: LEFT / RIGHT aim, UP / DOWN aim finely; the dotted line shows the way (with the first
bounce). OK starts the power meter and OK again putts; RED = back to aiming. Each player plays the
hole to the end in turn; water costs a penalty stroke and the ball goes back, and a hole ends at
seven strokes. GREEN = number of players (1-4, new game), YELLOW = new game, BLUE = scorecard,
EXIT = back to the menu. The best one-player total is kept.

Mahjong: arrows move between the free tiles (tiles that can not be taken yet are a little darker),
OK picks a tile and OK on a matching free tile takes the pair away. A tile is free when nothing
lies on it and its left or right side is open; any two flowers match, and any two seasons. RED =
undo, GREEN = hint, YELLOW = new game, BLUE = next layout (Turtle, Pyramid, Wall, Fortress), EXIT =
back to the menu. When no pair can be taken, OK shuffles the tiles that are left (so that they can
still be cleared). The best time for every layout is kept.

Connect Dots: arrows move; OK on a dot starts a line, the arrows draw it and it ends at the other
dot of its colour (OK stops drawing before that). OK on a line goes on from that square; drawing
over another line cuts it. A puzzle is solved when every pair is joined and every square is filled.
RED = take a line away, GREEN = grid size (5 x 5 to 10 x 10), YELLOW = next puzzle, BLUE = hint
(draws one line), EXIT = back to the menu. Puzzles are made from one path through the whole grid,
so they can always be solved; your place at every size is kept.

Sliding Puzzle: the arrows slide a tile into the empty square (the tile moves the way of the arrow).
Put the tiles in order with the empty square at the bottom right. RED = numbers or picture, GREEN =
board size (3 x 3, 4 x 4, 5 x 5), YELLOW = new game, OK = new game when solved, EXIT = back to the
menu. The fewest moves for every size are kept.

Air Hockey: hold the arrows down to move your red paddle (also on a slant, with two arrows); hit the
puck into the computer's goal on the right. First to seven goals wins. OK starts and goes on, RED =
pause, GREEN = computer level (easy / normal / hard, new game), YELLOW = new game, EXIT = back to
the menu.
Tables: Classic (stand-up targets), Target Bank (drop targets and a saucer), Star Lanes (rollover lanes,
posts and a saucer). Each table keeps its own high score.

Solitaire: arrows move the cursor (UP inside a column selects more cards), OK picks up
and places cards, OK twice on a card sends it to the foundation, OK on the stock turns a card.
RED = undo, GREEN = card to the foundation, YELLOW = new game, BLUE = turn a card from the stock,
EXIT = cancel selection / back to the menu.

Bubble Shooter: LEFT / RIGHT = aim (hold to turn), OK / UP = shoot, DOWN / BLUE = swap with the
next bubble, GREEN = aim speed (slow / normal / fast / very fast, remembered), YELLOW = new game,
EXIT = back to the menu.

Sudoku: arrows move, 1-9 enter a number, 0 clears, OK steps the number in the cell, RED = undo,
GREEN = hint, YELLOW = new game, BLUE = difficulty of the next game (easy / medium / hard),
EXIT = save and back to the menu. An unfinished game continues next time; best times are kept
per difficulty (games solved without hints).

Blocks: LEFT / RIGHT = move one cell (hold to repeat), UP = turn clockwise, RED = turn the other way,
DOWN = drop faster (hold), OK = drop at once, GREEN = hold the piece for later, BLUE = pause,
YELLOW = new game, EXIT = back to the menu.

2048: arrows slide the tiles, RED = undo the last move, YELLOW = new game, OK = keep playing after
2048 / new game when no moves are left, EXIT = save and back to the menu.

Diamond Mine: arrows move (hold to keep walking), OK + arrow = dig or collect without moving,
RED = give up the cave (costs a life), YELLOW = choose a cave, BLUE = pause, EXIT = back to the menu.
Collect enough gems to open the exit. Falling rocks and gems are dangerous; fireflies and
butterflies explode when they touch you, and butterflies turn into gems. Ten caves; every cleared
cave unlocks the next one. The view is square and always keeps the player in the middle.

LCD Runner: LEFT / RIGHT = walk (hold to keep walking), OK = jump forward, UP = jump up and hit the
block above, YELLOW = new game, BLUE = pause, EXIT = back to the menu. Reach the flag at the end of
each of the eight worlds; the screen scrolls on by itself (or the clock runs in timed worlds).
Jump over gaps and flying shells, wait for flames to go out, ride the lifts, and hit blocks from
below for a star (10 s invincible) or an extra life. After world 8 the next round starts, harder,
with shells from round 2 and a hammer-throwing cloud from round 3. Standing still, you are
carried along by the left screen edge and fall only where there is nothing below. An extra life
comes with every fourth cleared world. The game is saved on EXIT and continues next time.

Snake: arrows turn, OK = start / new game, RED = speed (slow / normal / fast), GREEN = walls on / off
(with walls off the snake goes through the edge), YELLOW = new game, BLUE = pause, EXIT = back to the
menu. Every apple makes the snake longer and a little faster; after every fifth apple a star gives
bonus points if caught quickly. High scores are kept for each speed and wall setting.

Four in a Row: LEFT / RIGHT = choose a column, OK = drop the disc, RED = computer level (easy / normal /
hard), GREEN = against the computer / two players, YELLOW = new game, EXIT = back to the menu.
The players take turns to start; wins, losses and draws are kept for each computer level.

Mouse Maze: arrows run (the mouse turns at the next corner), GREEN = game speed (40-100 %, remembered),
YELLOW = new game, BLUE = pause,
OK = new game when the game is over, EXIT = back to the menu. Eat every cheese crumb; after a big
piece of cheese the cats are scared and can be caught (200, 400, 800, 1600 points). A cake slice
appears twice per level. Two mazes take turns; the cats get faster. An extra life every 10000 points.

Star Defense: LEFT / RIGHT = move (hold), OK / UP = shoot (hold to keep shooting), GREEN = game speed
(40-100 %, remembered), YELLOW = new game,
BLUE = pause, EXIT = back to the menu. One shot in the air at a time. The formation marches faster as
it gets smaller; shields wear away from both sides; the saucer is worth 50-300 points. An extra
life every 1500 points.

Chess: arrows move the cursor, OK picks up a piece and OK on a marked square moves it (a pawn reaching the
last row: LEFT / RIGHT chooses the new piece, OK), RED = take back a move, GREEN = opponent (computer
easy / normal / hard, or two players), YELLOW = new game, BLUE = play white / black (new game),
EXIT = save and back to the menu. Full rules: castling, en passant, promotion, check, mate, stalemate,
and draws by repetition, the 50-move rule and too few pieces. The game continues next time.

Backgammon: OK rolls the dice; LEFT / RIGHT (or UP / DOWN) choose a checker, OK picks it up, LEFT /
RIGHT choose where it goes, OK moves it. RED = take back a move (or put the checker down), GREEN =
opponent (computer easy / normal, or two players; starts a new game), YELLOW = new game, EXIT = save
and back to the menu. You play white. Full rules: hitting, the bar, bearing off, doubles, and using as
many dice as possible (the larger one if only one fits). Gammons count 2 points and backgammons 3.

Bowling: a throw has four steps, each ended with OK: where you stand (LEFT / RIGHT), direction
(LEFT / RIGHT), spin (LEFT / RIGHT; the ball curves after the oiled part of the lane) and power (OK
when the swinging meter is where you want it). RED = back a step, YELLOW = new game, EXIT = back to
the menu. Ten frames with the usual scoring (strikes, spares, three balls in the tenth frame); the view
follows the ball, the strip on the left shows the whole lane, and the best game is kept.

Billiards: LEFT / RIGHT aim, UP / DOWN aim finely, OK starts the power meter and OK again shoots; the
dotted line shows where the white ball meets the first ball and where that ball goes. RED = back to
aiming, GREEN = spin (none / follow / draw), YELLOW = new game, BLUE = opponent (computer easy / normal,
or two players), EXIT = back to the menu. Eight-ball rules: solids or stripes are decided by the first
ball potted after the break; a foul (white ball potted, no ball hit, wrong ball hit first) gives the
other player the ball in hand (arrows move the white ball, OK puts it down). Pot the black after your
own balls to win; potting it too early or with a foul loses. Players take turns to break.

Last Card: LEFT / RIGHT choose a card in your hand or the deck, OK plays the card or draws one. Play a
card of the same colour or symbol; skip, reverse and +2 cards act on the next player, a wild card
lets you choose the colour (LEFT / RIGHT, OK) and a wild +4 may only be played when you have no card of
the current colour. A drawn card that fits can be played at once. The first to empty the hand wins
the round and scores the cards left in the other hands; the first to 500 points wins the match.
RED = computer level, GREEN = number of computer players (1-3), YELLOW = new match, EXIT = menu.

Sea Battle: first place your fleet (5, 4, 3, 3 and 2 squares): arrows move the ship, RED turns it,
OK puts it down, GREEN places the whole fleet at random. Ships may not touch, not even at the
corners. Then aim at the computer's sea with the arrows and fire with OK; a hit gives another shot,
and the water round a sunk ship is marked. YELLOW = new game, BLUE = computer level (easy / normal),
EXIT = back to the menu.

## Build

    python3 tools/make_assets.py   # regenerate pinball graphics (needs Pillow)
    python3 tools/make_cards.py    # regenerate playing cards (needs Pillow)
    python3 tools/make_bubbles.py  # regenerate bubble shooter graphics (needs Pillow)
    python3 tools/make_sudoku.py   # regenerate sudoku graphics (needs Pillow)
    python3 tools/make_blocks.py   # regenerate falling blocks graphics (needs Pillow)
    python3 tools/make_2048.py     # regenerate 2048 graphics (needs Pillow)
    python3 tools/make_mine.py     # regenerate Diamond Mine graphics (needs Pillow)
    python3 tools/make_runner.py   # regenerate LCD Runner graphics (needs Pillow)
    python3 tools/make_snake.py    # regenerate snake graphics (needs Pillow)
    python3 tools/make_four.py     # regenerate four in a row graphics (needs Pillow)
    python3 tools/make_maze.py     # regenerate Mouse Maze graphics (needs Pillow)
    python3 tools/make_invaders.py # regenerate Star Defense graphics (needs Pillow)
    python3 tools/make_chess.py    # regenerate chess graphics (needs Pillow)
    python3 tools/make_backgammon.py  # regenerate backgammon graphics (needs Pillow)
    python3 tools/make_bowling.py  # regenerate bowling graphics (needs Pillow)
    python3 tools/make_billiards.py  # regenerate billiards graphics (needs Pillow)
    python3 tools/make_lastcard.py  # regenerate Last Card graphics (needs Pillow)
    python3 tools/make_seabattle.py  # regenerate Sea Battle graphics (needs Pillow)
    python3 tools/make_balloon.py  # regenerate Balloon Flight graphics (needs Pillow)
    python3 tools/make_minigolf.py  # regenerate minigolf course pictures (needs Pillow)
    python3 tools/make_mahjong.py  # regenerate mahjong tiles (needs Pillow and Noto Sans CJK)
    python3 tools/make_dots.py  # regenerate Connect Dots graphics (needs Pillow)
    python3 tools/make_slide.py  # regenerate sliding puzzle tiles (needs Pillow)
    python3 tools/make_hockey.py  # regenerate air hockey graphics (needs Pillow)
    python3 tools/make_icons.py    # regenerate start menu icons (needs Pillow)
    python3 tools/test_engine.py   # pinball physics self-test
    python3 tools/test_solitaire.py  # solitaire rules self-test
    python3 tools/test_bubble.py   # bubble shooter rules self-test
    python3 tools/test_sudoku.py   # sudoku generator and rules self-test
    python3 tools/test_blocks.py   # falling blocks rules self-test
    python3 tools/test_2048.py     # 2048 rules self-test
    python3 tools/test_mine.py     # Diamond Mine rules and caves self-test
    python3 tools/test_runner.py   # LCD Runner rules; a bot finishes every world of rounds 1-2
    python3 tools/test_snake.py    # snake rules self-test
    python3 tools/test_four.py     # four in a row rules and computer player self-test
    python3 tools/test_maze.py     # Mouse Maze rules; a bot clears both mazes
    python3 tools/test_invaders.py # Star Defense rules; a bot clears waves
    python3 tools/test_chess.py    # chess move generator (perft), rules and computer player
    python3 tools/test_backgammon.py  # backgammon rules and computer player
    python3 tools/test_bowling.py  # bowling scoring and lane / pin physics
    python3 tools/test_billiards.py  # eight-ball physics, rules and computer player
    python3 tools/test_lastcard.py  # Last Card rules and computer matches
    python3 tools/test_seabattle.py  # Sea Battle placing, shooting and computer player
    python3 tools/test_balloon.py  # Balloon Flight levels can be flown through (automatic pilot)
    python3 tools/test_minigolf.py  # minigolf physics, rules, and every hole can be played
    python3 tools/test_mahjong.py  # mahjong layouts, rules, and every deal can be cleared
    python3 tools/test_dots.py  # Connect Dots puzzles and drawing lines
    python3 tools/test_slide_hockey.py  # sliding puzzle rules and air hockey physics and computer
    sh tools/build.sh              # compiles .mo and builds dist/*.ipk

## Bitbake recipe

`bitbake/enigma2-plugin-extensions-e2games.bb` is a recipe for image builders (OE-Alliance,
OpenPLi and other OpenEmbedded based images) who want to ship E2games in their feeds. It is
pinned to a release (`SRCREV` = the commit of the release tag, `PV` = its version). The release
workflow updates both after each release (`tools/update_recipe.sh`) and commits the change to
`main`. The package is `allarch` (pure Python and PNG images), compiles
the translations with `gettext-native`, and depends on `enigma2`, `python3-json` and
`python3-math`.

## Releases

The installable `.ipk` is attached to each GitHub release; it is not stored in the repository.
Pushing a version tag (for example `v0.1.002`), or running the release workflow on `main`, builds the
package and publishes the release automatically; the release notes come from `CHANGELOG.md`.
See [CHANGELOG.md](CHANGELOG.md) for what changed in each version.

## License

E2games is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version (SPDX: `GPL-3.0-or-later`).
See [LICENSE](LICENSE) for the full text.
