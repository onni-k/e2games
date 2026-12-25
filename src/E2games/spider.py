# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Spider screen.
from . import _
from . import spider_engine as engine
from . import theme
from .cardtools import cardName
from .gamescreen import GameScreen

CW, CH = 80, 112
X, STEP_X, Y = 30, 86, 20
ROOM = 24                     # cards of a column that are drawn
BOTTOM = 590
DOWN, UP = 12, 29             # how far the next card is moved down


class E2Spider(GameScreen):
	NAME = "spider"
	ENGINE = engine
	GAME_CLASS = engine.Game
	BG = theme.TABLE

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.column, self.up = 0, 0            # the cursor, and how many cards above the last one it is
		self.held = None                       # (column, place) of the cards picked up
		self.note = ""
		for c in range(engine.COLUMNS):
			self.pix("slot%d" % c, X + c * STEP_X, Y, CW, CH, 2)
			for i in range(ROOM):
				self.pix("c%d_%d" % (c, i), X + c * STEP_X, Y, CW, CH, 3 + i)
		self.pix("held", 0, 0, CW + 8, CH + 8, 5 + ROOM)
		self.pix("cursor", 0, 0, CW + 8, CH + 8, 6 + ROOM)
		for i in range(5):
			self.pix("stock%d" % i, X + i * 16, 614, 64, 90, 3 + i)
		for i in range(8):
			self.pix("done%d" % i, 330 + i * 62, 614, 64, 90, 3 + i)
		self.messageArea = (190, 270, 540, 120)

	def newGame(self):
		suits = self.settings.get("suits", 1)
		return engine.Game(suits if suits in engine.SUITS else 1)

	def finished(self):
		return self.game.won()

	def helpLines(self):
		return [_("Arrows: move the cursor"), _("OK: pick cards up, then put them down"), _("OK twice: to the best place"), _("0: deal new cards"), _("EXIT: save and back to menu"), "",
			_("Cards go on one that is one higher. Only cards of one suit in a row move together. A whole suit from king to ace is taken away. No new cards while a column is empty.")]

	NUMBERS = True

	def colourKeys(self):
		return {"red": (_("take back a move"), self.keyUndo), "green": (_("tip"), self.keyHint), "yellow": (_("new game"), self.restart),
			"blue": (_("one, two or four suits (new game)"), self.nextSuits)}

	# ---- keys ------------------------------------------------------------------------------
	def restart(self):
		self.game = self.newGame()
		self.column, self.up, self.held, self.note = 0, 0, None, ""
		self.draw()

	def nextSuits(self):
		self.settings["suits"] = {1: 2, 2: 4}.get(self.settings.get("suits", 1), 1)
		self.restart()

	def keyMove(self, dx, dy):
		self.note = ""
		if dx:
			self.column, self.up = (self.column + dx) % engine.COLUMNS, 0
		elif self.held is None:
			cards = self.game.columns[self.column]
			most = len(cards) - 1 - self.game.first(self.column) if cards else 0
			self.up = max(0, min(most, self.up - dy))
		self.draw()

	def after(self, moved):
		self.held = None
		if moved:
			self.up = 0
			if self.game.won():
				key = "best%d" % self.game.suits
				self.settings[key] = max(self.settings.get(key, 0), self.game.score)
				self.keep()
		self.draw()

	def keyOk(self):
		g = self.game
		self.note = ""
		if g.won():
			return self.restart()
		cards = g.columns[self.column]
		if self.held is None:
			if cards:
				self.held = (self.column, len(cards) - 1 - self.up)
			return self.draw()
		source, at = self.held
		if source == self.column:                        # OK twice: the best place
			target = g.best(source, at)
			if target is None:
				self.note = _("These cards fit nowhere")
				return self.after(False)
			g.move(source, at, target)
			self.column = target
			return self.after(True)
		if not g.move(source, at, self.column):
			self.note = _("These cards do not fit here")
			return self.draw()
		return self.after(True)

	def keyNumber(self, n):
		if n == 0 and not self.game.won():
			self.note = ""
			if self.game.deal():
				self.after(True)
			else:
				self.note = _("First fill the empty columns") if self.game.stock else _("No cards left to deal")
				self.draw()

	def keyExit(self):
		if self.held is not None:
			self.after(False)
		else:
			self.close()

	def keyUndo(self):
		self.note = ""
		if self.game.undo():
			self.after(False)
			self.up = 0
			self.draw()

	def keyHint(self):
		found = self.game.hint()
		self.held = None
		if found:
			source, at, target = found
			self.column, self.up = source, len(self.game.columns[source]) - 1 - at
			self.note = _("Tip: to column %d") % (target + 1)
		else:
			self.note = _("Tip: deal new cards (0)") if self.game.stock else _("No good move left")
		self.draw()

	# ---- drawing --------------------------------------------------------------------------------
	def draw(self):
		g = self.game
		size = ":%dx%d" % (CW, CH)
		spots = []
		for c in range(engine.COLUMNS):
			cards = g.columns[c]
			hidden = max(0, len(cards) - ROOM)
			shown = cards[hidden:]
			steps = [UP if up else DOWN for _card, up in shown[:-1]]
			room = BOTTOM - Y - CH
			share = min(1.0, room / float(sum(steps) or 1))
			y, places = float(Y), []
			for i in range(ROOM):
				if i < len(shown):
					card, up = shown[i]
					places.append(int(y))
					self.place("c%d_%d" % (c, i), ("cards/" + cardName(card) if up else "cards/back") + size, X + c * STEP_X, int(y))
					y += steps[i] * share if i < len(steps) else 0
				else:
					self.place("c%d_%d" % (c, i), None)
			self.place("slot%d" % c, None if cards else "cards/slot" + size, X + c * STEP_X, Y)
			spots.append((hidden, places))

		def spot(column, at):
			hidden, places = spots[column]
			return X + column * STEP_X - 4, (places[max(0, at - hidden)] if places else Y) - 4
		self.place("cursor", None if g.won() else "table/cursor:%dx%d" % (CW + 8, CH + 8), *spot(self.column, len(g.columns[self.column]) - 1 - self.up))
		if self.held is None:
			self.place("held", None)
		else:
			self.place("held", "table/held:%dx%d" % (CW + 8, CH + 8), *spot(*self.held))
		for i in range(5):
			self.place("stock%d" % i, "cards/back:64x90" if i < len(g.stock) // 10 else None)
		for i in range(8):
			self.place("done%d" % i, "cards/" + cardName((13, g.done[i])) + ":64x90" if i < len(g.done) else None)
		best = self.settings.get("best%d" % g.suits)
		info = [_("Score: %d") % g.score, _("Moves: %d") % g.moves] + ([_("Best: %d") % best] if best else [])
		status = self.note or (_("Choose where the cards go, then OK") if self.held else "")
		self.side({1: _("One suit"), 2: _("Two suits"), 4: _("Four suits")}[g.suits], info, status)
		self.message(_("You win!") + "\n" + _("Press OK for a new game") if g.won() else "")
