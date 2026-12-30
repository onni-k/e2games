# <p align="center">E2games Plugin for Enigma2 (E²)</p>

<p align="center">
  <a href="https://github.com/onni-k/e2games"><img alt="Repository size" src="https://img.shields.io/github/repo-size/onni-k/e2games.svg"></a>
  <a href="https://visitorbadge.io/status?path=https://github.com/onni-k/e2games"><img alt="Views" src="https://api.visitorbadge.io/api/visitors?path=https://github.com/onni-k/e2games&label=Views&countColor=blue&style=flat"></a>
  <a href="https://visitorbadge.io/status?path=https://github.com/onni-k/e2games"><img alt="Visitors today" src="https://api.visitorbadge.io/api/daily?path=https://github.com/onni-k/e2games&label=Visitors%20Today&countColor=blue&style=flat"></a>
</p>

---

### 📦 Overview

64 games for Enigma2 receivers in one plugin, with one look, played with the remote control - and with phones: a new game asks who plays on each seat, and a phone can take any seat. The INFO key shows the rules of every game.

| Group | Games |
| --- | --- |
| **Board** | Backgammon, Barricade, Checkers, Chess, Domino, Four in a Row, Halma, Ludo, Nine Men's Morris, Reversi, Sea Battle, Word Tiles |
| **Cards & dice** | Black Jack, Black Maria, Five Dice, Joker Poker, Last Card, Mau-Mau, Roulette, Rummy, Schafkopf, Seven of Clubs, Skat, Solitaire, Spider |
| **Puzzle** | 2048, Arrow Escape, Box Pusher, Code Breaker, Connect Dots, Crocodile Camp, Cross Out, eSame, Hex Stacks, Mahjong, Minefield, Nonogram, Pairs, Quiz, Sliding Puzzle, Sudoku, Turning Rings, Word Guess |
| **Action** | Balloon Flight, Blocks, Brick Breaker, Bubble Shooter, Diamond Mine, Graveyard Knight, LCD Runner, Little Wanderers, Mouse Maze, Pinball, Road Race, Snake, Star Defense, Tank Wars |
| **Sport** | Air Hockey, Billiards, Bowling, Darts, Minigolf, Rope Swing, Table Tennis |

Some games are like well-known games whose names are registered trademarks; E2games gives them names of its own.
Those who want the well-known names (Tetris, Pac-Man, UNO, ...) can load them on the page **Settings & info**
(see [names/registered.json](names/registered.json)) and switch them off there again. The names are trademarks of their
owners; E2games is not connected with them.

**Key features**
- **Start menu:** groups, favourites and the games played last
- **Settings & info:** MENU or BLUE in the start menu
- **Pure Python 3:** no extra libraries; the internet is used only to load the well-known names when asked; an error in a game leads back to the menu
- **HD, FHD and WQHD:** the pictures are SVG drawings, one packed file per game; Enigma2 draws them in the size of the screen
- **Saved games:** leave with EXIT and go on later (`/etc/enigma2/e2games_<game>.save`)
- **Help:** the HELP key shows the keys of every game, see also [GAMES.md](GAMES.md)
- **Languages:** English, Finnish, German, Greek, Italian, Portuguese, Spanish and Swedish - the rules of the games, the quiz questions and the word games too

Package: `enigma2-plugin-extensions-e2games`

### 📥 Install

One package for all receivers (ARM, AArch64 and MIPS). Download the `.ipk` of the [latest release](https://github.com/onni-k/e2games/releases/latest) to `/tmp` on the receiver:

    opkg install /tmp/enigma2-plugin-extensions-e2games_<version>_all.ipk
    # then restart the GUI

---

### 🛠️ Development

    python3 tools/check_all.py [DIR]   # all tests, names, translations and every screen in three sizes (needs Pillow and resvg_py)
    python3 tools/check_po.py          # what is missing in the translations
    python3 tools/build_ipk.py         # the installable package, in dist/ (needs msgfmt)
    python3 tools/optimize_png.py      # pack new pictures smaller, no pixel changes
    cd src/E2games/locale && ./updatepot.sh   # collect the texts

Every game has a screen (`<game>.py`), rules without any Enigma2 import (`<game>_engine.py`) and a test
(`tools/test_<game>.py`). New games use the common screen in `gamescreen.py`. The pictures are made by
`tools/make_*.py`, all of a game in one packed SVG file (`tools/vector.py` takes the drawing commands of Pillow, needs
Pillow and fontTools); only the landscapes of Little Wanderers are PNG files. To add a language, copy `E2games.pot` to
`<language>.po` and fill in the texts.

A new version in `src/E2games/__init__.py` makes a release when it reaches `main`: tests, tag, `.ipk` and the notes
with this version's part of `CHANGELOG.md` and the commits since the last release. The recipe for image builders (`bitbake/`) takes the version of the package from that tag.

The OE-Alliance images are built from `main`, so only tested changes go there. A new version is first tested as a
pre-release: the workflow "Pre-release", run by hand on its branch, makes `v<version>-pre<n>` with the `.ipk`; its tag
never becomes part of `main`. `tools/test_oe_build.py` (workflow "OE build", for every push and pull request) builds the
plugin the way the recipe does. The recipe in `bitbake/` is the same as the one in oe-alliance-core: a change of it
goes there at the same time.

---

<div align="center">
<table>
  <tr>
    <td><b>🏗️ Build</b></td>
    <td>
      <a href="https://github.com/onni-k/e2games/actions/workflows/compile.yml"><img alt="Compile" src="https://github.com/onni-k/e2games/actions/workflows/compile.yml/badge.svg"></a>
      <br>
      <a href="https://github.com/onni-k/e2games/actions/workflows/pylint.yml"><img alt="Lint" src="https://github.com/onni-k/e2games/actions/workflows/pylint.yml/badge.svg"></a>
      <a href="https://github.com/onni-k/e2games/actions/workflows/ruff.yml"><img alt="Ruff" src="https://github.com/onni-k/e2games/actions/workflows/ruff.yml/badge.svg"></a>
      <a href="https://github.com/onni-k/e2games/actions/workflows/release.yml"><img alt="Release" src="https://github.com/onni-k/e2games/actions/workflows/release.yml/badge.svg"></a>
    </td>
  </tr>
  <tr>
    <td><b>📦 Releases</b></td>
    <td>
      <a href="https://github.com/onni-k/e2games/tags"><img alt="Latest version" src="https://img.shields.io/github/v/tag/onni-k/e2games?label=Latest%20version&color=darkviolet"></a>
      <a href="https://github.com/onni-k/e2games/releases"><img alt="Downloads" src="https://img.shields.io/github/downloads/onni-k/e2games/total?label=Downloads&color=blue"></a>
      <a href="https://github.com/onni-k/e2games/releases/latest"><img alt="Downloads of the latest version" src="https://img.shields.io/github/downloads/onni-k/e2games/latest/total?label=Latest%20version&color=blue"></a>
      <a href="https://github.com/onni-k/e2games/releases/latest"><img alt="Release date" src="https://img.shields.io/github/release-date/onni-k/e2games?label=From&color=darkviolet"></a>
    </td>
  </tr>
  <tr>
    <td><b>📈 Activity</b></td>
    <td>
      <a href="https://github.com/onni-k/e2games/commits"><img alt="Last commit" src="https://img.shields.io/github/last-commit/onni-k/e2games"></a>
      <a href="https://github.com/onni-k/e2games/commits"><img alt="Commits per year" src="https://img.shields.io/github/commit-activity/y/onni-k/e2games.svg?label=commits%2Fyear"></a>
      <a href="https://github.com/onni-k/e2games/commits"><img alt="Commits per month" src="https://img.shields.io/github/commit-activity/m/onni-k/e2games.svg?label=commits%2Fmonth"></a>
      <a href="https://github.com/onni-k/e2games/graphs/contributors"><img alt="Contributors" src="https://img.shields.io/github/contributors/onni-k/e2games?style=flat"></a>
    </td>
  </tr>
  <tr>
    <td><b>🤝 Community</b></td>
    <td>
      <a href="https://github.com/onni-k/e2games/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/onni-k/e2games?style=flat"></a>
      <a href="https://github.com/onni-k/e2games/forks"><img alt="Forks" src="https://img.shields.io/github/forks/onni-k/e2games?style=flat"></a>
      <a href="https://github.com/onni-k/e2games/issues"><img alt="Issues" src="https://img.shields.io/github/issues/onni-k/e2games?color=blue&style=flat"></a>
      <a href="https://github.com/onni-k/e2games/pulls"><img alt="Pull requests welcome" src="https://img.shields.io/badge/PRs-welcome-brightgreen.svg?style=flat"></a>
    </td>
  </tr>
  <tr>
    <td><b>🧾 Project</b></td>
    <td>
      <a href="LICENSE.txt"><img alt="License GPLv3" src="https://img.shields.io/badge/License-GPLv3-blue.svg"></a>
      <img alt="Platform Enigma2" src="https://img.shields.io/badge/Platform-Enigma2-orange.svg">
      <a href="https://python.org"><img alt="Python 3" src="https://img.shields.io/badge/Python-3.x-darkviolet.svg?style=flat"></a>
    </td>
  </tr>
</table>
</div>

---

### 📜 License Information [![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)

This is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation

Data from other projects:

- `words_en.dat` is made from ENABLE (public domain), `words_de.dat` from igerman98 by Björn Jacke and the
  Hunspell file de_DE_frami derived from it (GPL-2.0 or GPL-3.0); `words_fi.dat` from the word list of Kotus, the
  Institute for the Languages of Finland (LGPL, EUPL-1.1 or CC BY 3.0); `words_sv.dat` from the Swedish dictionary
  of Göran Andersson (LGPL-3.0), `words_es.dat` from the dictionary of RLA-ES (GPL-3.0+, LGPL-3.0+ or MPL-1.1),
  `words_it.dat` from the dictionary of LibreItalia (GPL-3.0), `words_pt.dat` from the dictionary of Projecto
  Natura (GPL-2.0+, LGPL-2.1 or MPL-1.1) and `words_el.dat` from elspell (MPL-1.1, GPL-2.0 or LGPL-2.1), the last
  five as in [LibreOffice's dictionaries](https://github.com/LibreOffice/dictionaries); `tools/make_words.py` makes
  all of them.
- `nonogram_pictures.txt` has the pictures of [nonogram.koplugin](https://github.com/omer-faruq/nonogram.koplugin) (GPL-3.0-only).

This plugin is released under GPLv3. See [LICENSE](https://www.gnu.org/licenses/gpl-3.0.html#license-text) for full details.

<img width="120" height="58" alt="GPLv3_Logo svg" src="https://github.com/user-attachments/assets/67d32b0a-2a44-4fa9-a972-202daf28808e" />

---

### 🙏 Credits

**🧑‍💻 Author**
- Original idea and created by **onni-k** ([e2games](https://github.com/onni-k/e2games)): the plugin and 32 of the games

**🌍 Translations**
- German and Italian by Lululla, Greek by giorbak

**Special thanks**
- All contributors and testers
- Open source community
- Enigma2 developers

---

### 🤝 Contributing & Contact

E2games is created by users for users and we welcome every contribution. There are no highly paid developers. There are only users who have seen a problem and done their best to fix it. This means E2games will always need the contributions of users like you. How can you get involved?

For questions or feedback, feel free and please open an issue or contribute with a Pull Request!

Pull requests are very welcome for:
- **Coding:** Developers can help by fixing a bug, adding new features, Integration improvements, Feature enhancements
- **Localization:** Translate into your native language.
- **Helping users:** Our support process relies on enthusiastic contributors like you to help others.

Your contribution is very welcome! Follow these steps:

1. 🍴 Fork this repository
2. 🔄 Create a branch for your feature
3. 💻 Make your changes
4. ✅ Commit using conventional messages
5. 📤 Push to your branch
6. 🔍 Open a Pull Request

Enjoy and help us improve it today. :)

### 🚨 Disclaimer

The chips in the card games are play money: they cannot be bought, sold or paid out.

---

⭐️ If you find this plugin useful, please give it a star on GitHub!
Thanks! ❤️ 💞 💖 ❤️‍🔥 💗
