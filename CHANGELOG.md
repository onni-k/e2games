# Changelog

## 1.0.000

Changes since 0.9.001.

Playing with phones:

- **Last Card with phones:** key 0 shows a QR code, the address (`http://<receiver>/e2games`) and a code of four
  digits. Players open the page in the browser of their phone, type the code and a name and take the seats of the
  computer players: their own cards, the colour and the swap of hands are on the phone, the table is on the TV
- The page is added to OpenWebif; without OpenWebif, or when it asks for a login, E2games serves it on port 8088
- The phone asks again and again and gets an answer when something changes, so moves show at once; a phone that
  leaves, or stops for a minute and a half, gives its seat back to the computer
- The cards of the TV player are face down while it is not their turn; in the panel, 1 gives the seat of the
  remote control to a phone too, so that nobody plays with the remote control and no cards show on the TV
- When a round is over, the phones can start the next one

The rules of every game:

- The INFO key shows the rules of the game on a page of their own (UP / DOWN scroll), in every game and in the
  start menu for the chosen game; in English and Finnish (`rules_en.txt` is made from GAMES.md, `rules_fi.txt`), the
  other languages show the help of the game or the English rules until `rules_<language>.txt` is translated

New games (60 now):

- **Darts** on two boards: the cottage board of ten rings and the darts board. Games: cottage board (5, 10 or 3
  rounds), 501 and 301 (double out or not, with a finish shown) and around the clock; against the computer (three
  levels) or 2 to 4 players at one remote. The hand is never quite still: wait a moment after aiming
- **Rope Swing**: swing on a rope over the lake, lean with the swing (LEFT / RIGHT) to swing higher and let go with
  OK to fly as far as you can; the wind, three jumps each (or 5, or 1) for 1 to 4 players, and the record

Other changes:

- Last Card: the marks of the player on turn and of the direction show with every skin font

For developers:

- `remote.py`: tables, seats, codes and the web page for phones (docs/MULTIPLAYER.md); `qr.py`: a small QR code maker
  (tested against the qrcode package); `tools/test_remote.py`, `tools/test_phones.py`, `tools/test_qr.py`,
  `tools/test_darts.py`, `tools/test_rope.py`, `tools/test_rules.py`
- `rules.py`: the page of the rules, added to every game by `imageload.attachSkinImages()`; `tools/make_rules.py`

## 0.9.001

Changes since 0.9.000, again mostly by Masta2002: thank you!

14 new games (58 now), all with their own rules code and graphics, saved games and texts in every language:

- Board: **Barricade**, **Reversi**, **Word Tiles** (word lists in English and German)
- Cards & dice: **Mau-Mau**, **Roulette**, **Rummy**, **Schafkopf**, **Skat**, **Spider**
- Puzzle: **Nonogram** (158 pictures and random puzzles), **Word Guess** (English and German)
- Action: **Brick Breaker** (10 levels), **Road Race** (8 races against seven cars)
- Sport: **Table Tennis** (two bats and a ball, three levels)

New in the other games:

- Last Card: house rules for 0 (everybody passes the hand on) and 7 (swap hands), BLUE switches them on
- Ludo: start with one man out or with all at home (0)
- Blocks: a wide field with a high score of its own (0)
- All moving games: the picture no longer runs behind the keys (up to a second in WQHD); a game draws only as many pictures as the receiver shows
- Air Hockey: your paddle sets off at once, goes further at a tap and gets much faster while the key is held; it can also move after a goal and stays where it is at the serve
- Star Defense and Bubble Shooter: short presses move or turn a little, a held key gets fast
- Blocks and LCD Runner: a held arrow key goes on moving, also with remotes that repeat late (it stopped after one step)
- Diamond Mine: a held arrow key walks on sooner
- Billiards and Minigolf: a short press still aims by one exact step, a held arrow key turns faster and faster; the same for the white ball in hand

Translations:

- Greek: new translation by giorbak, also of the new games and the quiz questions
- Italian: all texts looked over by Lululla
- Greek, Italian, Portuguese and Spanish: texts that were too long for their place made shorter; Skat bids in Greek are "δήλωση"
- Skat and Schafkopf: a choice that needs two lines gets them (for example "Call: Bells" in some languages)
- Italian, Portuguese, Spanish and Finnish speak to the player in the informal way everywhere, as German and Swedish do
- Descriptions that were cut into single lines are whole sentences now (Mahjong, Air Hockey, Balloon Flight, Connect Dots, Minigolf, Sea Battle, Sliding Puzzle)
- The score list of the dominoes has room for four players
- Help texts, titles and names get a font size at which they fit, also with wide skin fonts (Open Sans): lines are counted as they are really broken
- Four in a Row, Snake, Turning Rings, Sea Battle and Sliding Puzzle: status texts that only show during the game are no longer cut off
- Quiz: the questions in Finnish
- Finnish texts of the new games looked over

For developers:

- `tools/test_screens.py` checks the files it leaves in a folder of its own, so the screens drawn at the same time do not disturb it
- `tools/check_all.py` draws every screen in every language, measured with Open Sans (the font of OpenViX), and the release workflows run it
- `tools/test_oe_build.py` builds the plugin the way the OE-Alliance recipe does and compares it with the `.ipk`;
  the workflow "OE build" runs it for every push and pull request, because the images are built from `main`
- The workflow "Pre-release" (by hand, on a branch other than `main`) makes a pre-release `v<version>-pre<n>` for
  testing; its tag never becomes part of `main`, and the release of the version removes it

## 0.9.000

Changes since 0.8.000. Most of this version was made by Masta2002 and offered as a pull request: thank you!

12 new games (44 now), all with their own rules code and graphics:

- Board: **Checkers**, **Nine Men's Morris**, **Halma**, **Ludo**
- Cards & dice: **Black Jack**, **Joker Poker**, **Five Dice**
- Puzzle: **Pairs**, **eSame**, **Box Pusher** (40 levels), **Quiz** (own questions in English and German)
- Action: **Tank Wars**

New start menu:

- Groups, favourites and the games played last
- A game is loaded when it is started
- Other installed game plugins are no longer listed: the games are all part of E2games now
- Settings & info (MENU or BLUE): E2games in the main menu and the extensions menu, the group shown at the start,
  the well-known names of the games, delete saved games and high scores, installed version

Well-known names:

- The games keep names of their own. Some are like games whose names are registered trademarks (Tetris, Pac-Man,
  UNO, ...): those names can be loaded on the page Settings & info from `names/registered.json` in this repository,
  and switched off there again

Improved:

- One look for all games: the same colours, titles, help texts and colour keys
- Snake: walls with obstacles
- Mouse Maze: easy, normal and hard, each with its own high score
- All texts translated into Finnish, Greek, Italian, Portuguese, Spanish and Swedish; German texts revised and complete
- New picture for the plugin list, 200 x 80
- HD and FHD: every picture fills its place exactly (some showed a stray line at one edge)

More stable:

- An error in a game closes only that game and leads back to the menu
- The pictures of a game are released when it is closed, and a game keeps no more than 32 MB of them
- Settings and high scores survive when the receiver is switched off while they are written
- A change of the receiver's clock no longer affects the thinking time of the computer players

For developers:

- Repository in the layout of the OE-Alliance plugins (`src/E2games`, `src/setup.py`)
- A new version in `src/E2games/__init__.py` makes the release with tag, `.ipk`, checksum and notes
  (`tools/build_ipk.py`, `tools/release_notes.py`); compile, ruff and pylint run for every push and pull request
- The recipe follows the OE-Alliance standard and takes its version from the release tag
- `tools/check_all.py` runs all tests and draws every screen without a receiver;
  `tools/test_session.py` opens, closes and breaks games the way Enigma2 handles its screens
- Common code of the screens in `drawing.py` and `storage.py`
- One packed SVG file per game instead of 1736 PNG files, drawn by Enigma2 in the size of the screen; the pictures take 0.7 MB instead of 14 MB
- Mahjong and Pinball keep their pictures when a new layout or another table is chosen

## 0.8.000

Changes since 0.7.000.

New games:

- **Graveyard Knight**: a platform game in which a knight in armour fights his way through a
  graveyard, a haunted forest and a castle: zombies rise from the ground, bats and ghosts fly,
  skull pillars spit fire, and a demon guards the key at the end of each level. A hit takes the
  armour, a second hit a life. Lance, dagger and axe; jumps, ladders and pits. New armour every
  1000 points, an extra life every 5000 points. Its own characters, rooms and graphics.
- **Little Wanderers**: the wanderers walk on and on, and you bring them home by giving some of
  them jobs: climber, floater, bomber, blocker, builder, basher, miner and digger. Move the pointer
  with the arrows, choose the job with 1-8 (or CH- / CH+) and give it with OK. Twelve levels with
  water, steel and long falls, and fast forward. Its own characters and graphics.
- **Turning Rings**: rings inside rings with circles of coloured beads; turn them until every
  spoke from the middle outwards is one colour. Later levels have more rings and beads, and
  linked rings that turn each other the same way or the other way. Undo, and endless levels.
- **Hex Stacks**: put stacks of coloured hexagon tiles on a board of hexagons. Neighbouring
  stacks with the same colour on top slide together, and ten tiles of one colour on top are
  cleared. Clear enough tiles to finish the level before the board is full; more colours and
  bigger boards as the levels go on.
- **Minefield**: open every safe square and mark the mines; easy (9 x 9), normal (16 x 16) and
  hard (24 x 14). The first square is always safe; OK on a number whose mines are marked opens the
  squares around it. Each level keeps its game in progress and its best time.
- **Code Breaker**: find the hidden row of colours; black and white pins tell how close each try
  was. Three levels, number keys for the colours, and hints.
- **Arrow Escape**: send the arrows off the board one by one; a blocked arrow costs one of three
  hearts. Endless levels from 5 x 5 to 12 x 12, with hints.
- **Domino**: the draw game with a double-six set against one to three computer players (easy or
  normal); first to 100 points wins the match.

Other changes:

- Every game keeps a game in progress when you leave it (fast games come back paused).
- Games with levels let you choose the start level among the levels reached: Graveyard Knight,
  Little Wanderers, Turning Rings and Hex Stacks start with the choice (MENU brings it back), and
  BLUE chooses the level in Arrow Escape.
- BLUE in the start menu shows E2games in the receiver's main menu too.
- New languages: German and Italian (Lululla Team), Greek (giorbak), Swedish, Spanish and
  Portuguese.
- Help texts get a little smaller when a language needs more room.
- Smoother play on slower receivers (for example Vu+ Duo2): translated texts are looked up once,
  not on every frame.
- `tools/make_pot.py` and `tools/check_po.py` for translators.

## 0.7.000

New games:

- **Last Card**: a shedding card game against one to three computer players, with its own cards
  (skip, reverse, +2, wild and wild +4); the first to 500 points wins the match.
- **Sea Battle**: place your fleet (ships may not touch) and sink the computer's; easy and normal
  computer.
- **Balloon Flight**: a hot air balloon side-scroller. Hold OK to rise, let go to sink; collect coins
  and keep clear of trees, buildings, birds, rocks, bats, crates, cranes and drones. Nine levels in
  the countryside, caves and factory halls.
- **Minigolf**: 18 holes for one to four players, with sand, water, slopes, bumpers, a windmill and
  a moving gate, and a scorecard.
- **Mahjong**: mahjong solitaire on four layouts (Turtle, Pyramid, Wall, Fortress) with its own
  tiles. Every deal can be cleared; tiles that can not be taken yet are shown a little darker.
- **Connect Dots**: join the dots of each colour with lines that fill the grid; endless puzzles from
  5 x 5 to 10 x 10, with hints.
- **Sliding Puzzle**: 3 x 3, 4 x 4 and 5 x 5, with numbers or one of two original pictures.
- **Air Hockey**: against the computer on three levels; hold the arrows to move the paddle.

Other changes:

- Only the WQHD pictures are installed; HD and FHD receivers get resized copies made when the
  plugin runs. The package is much smaller per game, and the pictures stay sharp.
- Fixed: a picture that was hidden and shown again could appear for a moment at its old place
  (Chess, Backgammon, Bowling, Billiards, Star Defense, Mouse Maze).
- Finnish translations for everything new.

## 0.6.000

- New start menu: a grid of game pictures, and all screens are centred.
- Sharp graphics on WQHD (2560 x 1440) screens.
- New games: **Snake**, **Four in a Row** (computer on three levels or two players), **Mouse Maze**
  and **Star Defense** (both with a speed setting), **Chess** and **Backgammon** (computer or two
  players), **Bowling** (ten-pin, with pin physics) and **Billiards** (eight-ball, computer or two
  players).
- Licence changed to GPL-3.0-or-later.
- A bitbake recipe for image builders; each release points it at the new version.
