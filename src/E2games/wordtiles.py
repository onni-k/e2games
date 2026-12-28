# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Word Tiles screen.
from . import _
from . import theme
from . import wordtiles_engine as engine
from .imageload import PLUGIN_DIR
from .panelscreen import PanelScreen
from .seats import ComputerSeats
from .registry import language
from .wordlist import LANGUAGES, Words

CELL, X, Y = 41, 152, 8
RACK_X, RACK_Y, TILE, RACK_STEP = 206, 640, 60, 74
SIZE = engine.SIZE


class E2WordTiles(ComputerSeats, PanelScreen):
	NAME = "wordtiles"
	ENGINE = engine
	GAME_CLASS = engine.Game
	NUMBERS = True
	THINK = 6.0
	INFO_H = 130

	def build(self):
		self.words = {}
		self.game = self.savedGame() or self.newGame()
		self.cursor = engine.MIDDLE
		self.down = False             # the way the next tiles are laid
		self.laid = {}                # square -> letter, not played yet
		self.used = []                # [(place in the rack, square)], in this order
		self.blank = None             # the square of a blank that needs a letter
		self.letter = 0
		self.swapping = None          # places in the rack to change
		self.note = ""
		self.pix("board", X, Y, SIZE * CELL, SIZE * CELL, 1)
		for s in range(SIZE * SIZE):
			y, x = divmod(s, SIZE)
			self.pix("s%d" % s, X + x * CELL, Y + y * CELL, CELL, CELL, 3)
			self.label("l%d" % s, X + x * CELL, Y + y * CELL - 1, CELL, CELL, 25, "#20242c", "center", z=4)
		self.pix("cursor", 0, 0, CELL, CELL, 6)
		for i in range(engine.RACK):
			self.pix("r%d" % i, RACK_X + i * RACK_STEP, RACK_Y, TILE, TILE, 3)
			self.label("rl%d" % i, RACK_X + i * RACK_STEP, RACK_Y - 2, TILE, TILE, 34, "#20242c", "center", z=4)
			self.label("rp%d" % i, RACK_X + i * RACK_STEP + 34, RACK_Y + 38, 22, 20, 13, "#20242c", "right", z=5)
			self.label("rn%d" % i, RACK_X + i * RACK_STEP, RACK_Y + TILE - 2, TILE, 20, 14, theme.CAPTION, "center")
		self.messageArea = (190, 230, 540, 170)
		self.buildPanel()

	# ---- settings ---------------------------------------------------------------------------
	def options(self):
		own = language() if language() in LANGUAGES else "en"
		names = {"en": _("English"), "de": _("German")}
		return [("language", _("Language"), [(lang, names[lang]) for lang in sorted(LANGUAGES, key=lambda x: x != own)]),
			("players", _("Computer players"), [(n, str(n)) for n in (1, 2, 3)]),
			("level", _("Computer level"), [(1, _("normal")), (2, _("hard")), (0, _("easy"))])]

	def newGame(self):
		return engine.Game(self.option("language"), self.option("players"), self.option("level"))

	def known(self):
		lang = self.game.language
		if lang not in self.words:
			self.words = {lang: Words(PLUGIN_DIR, lang)}
		return self.words[lang]

	def finished(self):
		return self.game.state == engine.OVER

	def helpLines(self):
		return [_("Arrows: the square, 1-7: lay a tile"), _("8: across / down, 9: mix the tiles"), _("0: take the last tile back"), _("OK: play the word"), _("EXIT: save and back to menu"), "",
			_("Every new word must be in the word list and touch the others. Blue: letters count two or three times, red: whole words. All seven tiles: 50 more.")]

	def gameKeys(self):
		return {"red": (_("take the tiles back"), self.keyBack), "green": (_("change tiles / pass"), self.keySwap), "blue": (_("tip"), self.keyTip)}

	# ---- the course of the game -----------------------------------------------------------------
	def begin(self):
		self.emptyHands()
		self.note = ""
		self.cursor = engine.MIDDLE
		self.goOn()

	def emptyHands(self):
		self.laid, self.used, self.blank, self.swapping = {}, [], None, None

	def mine(self):
		return self.game.state == engine.PLAY and self.game.turn == 0 and self.thought is None

	def goOn(self):
		if self.game.state == engine.PLAY and self.game.turn:
			self.think(self.game.think(self.known()), self.computerWord, 1.0)

	def computerWord(self, laid):
		self.game.computerPlays(laid, self.known())
		self.goOn()
		self.draw()

	def after(self):
		self.emptyHands()
		self.goOn()
		self.draw()

	# ---- keys --------------------------------------------------------------------------------------
	def gameMove(self, dx, dy):
		if self.blank is not None:
			self.letter = (self.letter + (dx or dy)) % self.letters()
		else:
			y, x = divmod(self.cursor, SIZE)
			self.cursor = (y + dy) % SIZE * SIZE + (x + dx) % SIZE
		self.draw()

	def letters(self):
		return 29 if self.game.language == "de" else 26

	def gameNumber(self, n):
		if not self.mine() or self.blank is not None:
			return
		self.note = ""
		if self.swapping is not None:
			if 1 <= n <= len(self.game.racks[0]):
				if n - 1 in self.swapping:
					self.swapping.remove(n - 1)
				else:
					self.swapping.append(n - 1)
		elif n == 8:
			self.down = not self.down
		elif n == 9:
			if not self.used:
				self.game.rng.shuffle(self.game.racks[0])
		elif n == 0:
			if self.used:
				_place, square = self.used.pop()
				del self.laid[square]
				self.cursor = square
		else:
			self.lay(n - 1)
		self.draw()

	def lay(self, place):
		g = self.game
		if place >= len(g.racks[0]) or place in [p for p, _square in self.used] or g.board[self.cursor] or self.cursor in self.laid:
			return
		tile = g.racks[0][place]
		self.used.append((place, self.cursor))
		if tile == "?":
			self.blank, self.letter = self.cursor, 4
			self.laid[self.cursor] = "e"
		else:
			self.laid[self.cursor] = tile
			self.goAhead()

	def goAhead(self):
		"""The cursor goes to the next free square of the row or column."""
		step, s = (SIZE, 1)[not self.down], self.cursor
		while True:
			if (s // SIZE if self.down else s % SIZE) == SIZE - 1:
				return
			s += step
			if not self.game.board[s] and s not in self.laid:
				self.cursor = s
				return

	def gameOk(self):
		g = self.game
		if g.state == engine.OVER:
			return self.restart()
		if not self.mine():
			return None
		if self.blank is not None:
			self.laid[self.blank] = engine.LETTERS[self.letter].lower()
			self.cursor, self.blank = self.blank, None
			self.goAhead()
		elif self.swapping is not None:
			tiles = [g.racks[0][i] for i in self.swapping]
			if tiles:
				g.swap(tiles)
			else:
				g.giveUpTurn()
			return self.after()
		elif self.laid:
			problem = g.play(self.laid, self.known())
			if not problem:
				self.note = ""
				return self.after()
			self.note = self.problemText(problem)
		else:
			self.note = _("Lay tiles with 1-7")
		self.draw()

	def problemText(self, problem):
		if isinstance(problem, list):
			return _("Not in the word list: %s") % ", ".join(problem)
		return {"line": _("The tiles must lie in one line"), "gap": _("There is a gap between the tiles"), "middle": _("The first word goes over the middle"),
			"touch": _("The word must touch the others")}[problem]

	def keyBack(self):
		if self.mine():
			self.emptyHands()
			self.note = ""
			self.draw()

	def keySwap(self):
		if not self.mine():
			return
		if self.swapping is not None:
			self.swapping = None
		else:
			self.emptyHands()
			self.swapping = []
			self.note = ""
		self.draw()

	def keyTip(self):
		if self.mine():
			self.emptyHands()
			self.note = _("Looking for a word...")
			self.think(self.game.think(self.known(), 1), self.showTip, 0)
			self.draw()

	def showTip(self, laid):
		self.note = "" if laid else _("No word found")
		rack = list(self.game.racks[0])
		for square in sorted(laid or ()):
			tile = "?" if laid[square].islower() else laid[square]
			place = rack.index(tile)
			rack[place] = None
			self.used.append((place, square))
			self.laid[square] = laid[square]
			self.cursor = square
		self.draw()

	# ---- drawing --------------------------------------------------------------------------------------
	def playerName(self, p):
		return _("Computer %d") % p if p else _("You")

	def lastText(self):
		g = self.game
		if not g.last:
			return ""
		player, what, words, points = g.last
		if what == "word":
			return "%s: %s +%d" % (self.playerName(player), ", ".join(words), points)
		return "%s: %s" % (self.playerName(player), _("%d tiles changed") % points if what == "swap" else _("Pass"))

	def draw(self):
		g = self.game
		self.place("board", "board")
		for s in range(SIZE * SIZE):
			c = g.board[s] or self.laid.get(s, "")
			key = None
			if c:
				key = "new" if s in self.laid else "last" if s in g.fresh else "tile"
				if s == self.blank:
					c = engine.LETTERS[self.letter]
			self.place("s%d" % s, key)
			self.setText("l%d" % s, "" if not c else c.upper() + ("\u00b7" if c.islower() else ""))
		y, x = divmod(self.cursor, SIZE)
		self.place("cursor", ("down" if self.down else "across") if g.state == engine.PLAY else None, X + x * CELL, Y + y * CELL)
		worth = engine.values(g.language)
		away = [p for p, _square in self.used]
		for i in range(engine.RACK):
			tile = g.racks[0][i] if i < len(g.racks[0]) and i not in away else None
			lifted = self.swapping is not None and i in self.swapping
			self.place("r%d" % i, ("rackgo" if lifted else "rack") if tile else None)
			self.setText("rl%d" % i, "" if tile in (None, "?") else tile)
			self.setText("rp%d" % i, str(worth[tile]) if tile and tile != "?" else "")
			self.setText("rn%d" % i, str(i + 1) if tile else "")
		status = text = ""
		if g.state == engine.OVER:
			best = g.winners()
			text = _("A draw!") if len(best) > 1 else _("You win!") if best == [0] else _("%s wins!") % self.playerName(best[0])
			text += "\n" + "   ".join("%s: %d" % (self.playerName(p), g.scores[p]) for p in range(g.players)) + "\n" + _("Press OK for a new game")
		elif self.note:
			status = self.note
		elif g.turn:
			status = _("%s is thinking...") % self.playerName(g.turn)
		elif self.blank is not None:
			status = _("Blank: choose a letter with the arrows, then OK")
		elif self.swapping is not None:
			status = _("1-7: tiles to change, OK (none: pass)") if len(g.bag) >= engine.RACK else _("Too few tiles to change - OK: pass")
			if len(g.bag) < engine.RACK:
				self.swapping = []
		elif self.laid:
			problem, words, points = g.check(self.laid, self.known())
			status = "%s: %s" % (", ".join(words), _("%d points") % points) + " - OK" if not problem else self.problemText(problem)
		else:
			status = self.lastText()
		level = (_("easy"), _("normal"), _("hard"))[g.level]
		info = ["%s: %d" % (self.playerName(p), g.scores[p]) for p in range(g.players)] + [_("Tiles left: %d") % len(g.bag)]
		self.side({"en": _("English"), "de": _("German")}[g.language] + " - " + _("Level: %s") % level, info, status)
		self.message(text)
