# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - the list of all games.  A game's module is only loaded when the
# game is started, so the menu opens quickly however many games there are.
from . import _

ALL, FAVOURITES, RECENT = "all", "favourites", "recent"
BOARD, CARDS, PUZZLE, ACTION, SPORT = "board", "cards", "puzzle", "action", "sport"
CATEGORIES = (ALL, FAVOURITES, RECENT, BOARD, CARDS, PUZZLE, ACTION, SPORT)


def categoryName(category):
	return {ALL: _("All"), FAVOURITES: _("Favourites"), RECENT: _("Recent"), BOARD: _("Board"), CARDS: _("Cards & dice"),
		PUZZLE: _("Puzzle"), ACTION: _("Action"), SPORT: _("Sport")}[category]


# id (also the icon's name): category, module, screen class or function(session)
GAMES = {
	"2048": (PUZZLE, "g2048", "E2Game2048"),
	"arrows": (PUZZLE, "arrows", "openArrows"),
	"backgammon": (BOARD, "backgammon", "E2Backgammon"),
	"balloon": (ACTION, "balloon", "E2Balloon"),
	"barricade": (BOARD, "barricade", "E2Barricade"),
	"billiards": (SPORT, "billiards", "E2Billiards"),
	"blackjack": (CARDS, "blackjack", "E2BlackJack"),
	"blocks": (ACTION, "blocks", "openBlocks"),
	"bowling": (SPORT, "bowling", "E2Bowling"),
	"bricks": (ACTION, "bricks", "E2Bricks"),
	"bubble": (ACTION, "bubble", "E2Bubble"),
	"checkers": (BOARD, "checkers", "E2Checkers"),
	"chess": (BOARD, "chess", "E2Chess"),
	"codebreak": (PUZZLE, "codebreak", "openCodeBreaker"),
	"crocs": (PUZZLE, "crocs", "E2Crocs"),
	"crossout": (PUZZLE, "crossout", "E2CrossOut"),
	"darts": (SPORT, "darts", "E2Darts"),
	"dice": (CARDS, "dice", "E2Dice"),
	"domino": (BOARD, "domino", "E2Domino"),
	"dots": (PUZZLE, "dots", "openDots"),
	"four": (BOARD, "four", "E2Four"),
	"halma": (BOARD, "halma", "E2Halma"),
	"hexsort": (PUZZLE, "hexsort", "E2HexSort"),
	"hockey": (SPORT, "hockey", "E2Hockey"),
	"invaders": (ACTION, "invaders", "E2Invaders"),
	"jpoker": (CARDS, "jpoker", "E2JokerPoker"),
	"knight": (ACTION, "knight", "E2Knight"),
	"lastcard": (CARDS, "lastcard", "E2LastCard"),
	"ludo": (BOARD, "ludo", "E2Ludo"),
	"mahjong": (PUZZLE, "mahjong", "openMahjong"),
	"maumau": (CARDS, "maumau", "E2MauMau"),
	"maze": (ACTION, "maze", "E2Maze"),
	"memory": (PUZZLE, "memory", "E2Memory"),
	"mill": (BOARD, "mill", "E2Mill"),
	"mine": (ACTION, "mine", "E2Mine"),
	"minigolf": (SPORT, "minigolf", "E2Minigolf"),
	"mustamaija": (CARDS, "mustamaija", "E2MustaMaija"),
	"nonogram": (PUZZLE, "nonogram", "E2Nonogram"),
	"pinball": (ACTION, "pinball", "openPinball"),
	"quiz": (PUZZLE, "quiz", "E2Quiz"),
	"racing": (ACTION, "racing", "E2Racing"),
	"reversi": (BOARD, "reversi", "E2Reversi"),
	"ristiseiska": (CARDS, "ristiseiska", "E2Ristiseiska"),
	"rings": (PUZZLE, "rings", "E2Rings"),
	"roulette": (CARDS, "roulette", "E2Roulette"),
	"rope": (SPORT, "rope", "E2Rope"),
	"rummy": (CARDS, "rummy", "E2Rummy"),
	"runner": (ACTION, "runner", "E2Runner"),
	"same": (PUZZLE, "same", "E2Same"),
	"schafkopf": (CARDS, "schafkopf", "E2Schafkopf"),
	"seabattle": (BOARD, "seabattle", "E2SeaBattle"),
	"skat": (CARDS, "skat", "E2Skat"),
	"slide": (PUZZLE, "slide", "E2Slide"),
	"snake": (ACTION, "snake", "E2Snake"),
	"sokoban": (PUZZLE, "sokoban", "E2Sokoban"),
	"solitaire": (CARDS, "solitaire", "E2Solitaire"),
	"spider": (CARDS, "spider", "E2Spider"),
	"sudoku": (PUZZLE, "sudoku", "E2Sudoku"),
	"sweeper": (PUZZLE, "sweeper", "openSweeper"),
	"tanks": (ACTION, "tanks", "E2Tanks"),
	"tennis": (SPORT, "tennis", "E2Tennis"),
	"wanderers": (ACTION, "wanderers", "E2Wanderers"),
	"wordguess": (PUZZLE, "wordguess", "E2WordGuess"),
	"wordtiles": (BOARD, "wordtiles", "E2WordTiles"),
}


def ownName(game):
	"""The plugin's own name of a game, translated."""
	return {
		"2048": "2048",
		"arrows": _("Arrow Escape"),
		"backgammon": _("Backgammon"),
		"balloon": _("Balloon Flight"),
		"barricade": _("Barricade"),
		"billiards": _("Billiards"),
		"blackjack": _("Black Jack"),
		"blocks": _("Blocks"),
		"bowling": _("Bowling"),
		"bricks": _("Brick Breaker"),
		"bubble": _("Bubble Shooter"),
		"checkers": _("Checkers"),
		"chess": _("Chess"),
		"codebreak": _("Code Breaker"),
		"crocs": _("Crocodile Camp"),
		"crossout": _("Cross Out"),
		"darts": _("Darts"),
		"dice": _("Five Dice"),
		"domino": _("Domino"),
		"dots": _("Connect Dots"),
		"four": _("Four in a Row"),
		"halma": _("Halma"),
		"hexsort": _("Hex Stacks"),
		"hockey": _("Air Hockey"),
		"invaders": _("Star Defense"),
		"jpoker": _("Joker Poker"),
		"knight": _("Graveyard Knight"),
		"lastcard": _("Last Card"),
		"ludo": _("Ludo"),
		"mahjong": _("Mahjong"),
		"maumau": "Mau-Mau",
		"maze": _("Mouse Maze"),
		"memory": _("Pairs"),
		"mill": _("Nine Men's Morris"),
		"mine": _("Diamond Mine"),
		"minigolf": _("Minigolf"),
		"mustamaija": _("Black Maria"),
		"nonogram": _("Nonogram"),
		"pinball": _("Pinball"),
		"quiz": _("Quiz"),
		"racing": _("Road Race"),
		"reversi": "Reversi",
		"ristiseiska": _("Seven of Clubs"),
		"rings": _("Turning Rings"),
		"roulette": _("Roulette"),
		"rope": _("Rope Swing"),
		"rummy": _("Rummy"),
		"runner": _("LCD Runner"),
		"same": _("eSame"),
		"schafkopf": "Schafkopf",
		"seabattle": _("Sea Battle"),
		"skat": "Skat",
		"slide": _("Sliding Puzzle"),
		"snake": _("Snake"),
		"sokoban": _("Box Pusher"),
		"solitaire": _("Solitaire"),
		"spider": "Spider",
		"sudoku": _("Sudoku"),
		"sweeper": _("Minefield"),
		"tanks": _("Tank Wars"),
		"tennis": _("Table Tennis"),
		"wanderers": _("Little Wanderers"),
		"wordguess": _("Word Guess"),
		"wordtiles": _("Word Tiles"),
	}[game]


def language():
	try:
		from Components.Language import language as lang
		return (lang.getLanguage() or "")[:2]
	except Exception:
		return ""


def gameName(game):
	"""The name shown for a game: the well-known one when the names file is
	installed (page "Settings & info"), else the plugin's own."""
	from . import names
	return names.name(game, language(), GAMES) or ownName(game)


def groupName(game):
	"""The name of the group a game is in, for the line under its title."""
	return categoryName(GAMES[game][0])


def starter(game):
	"""The screen class or the function that opens the game (loads its module)."""
	from importlib import import_module
	module, name = GAMES[game][1:]
	return getattr(import_module("." + module, __package__), name)
