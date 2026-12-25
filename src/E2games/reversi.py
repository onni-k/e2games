# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Reversi screen.
from . import _
from . import reversi_engine as engine
from .boardscreen import TWO_PLAYERS, BoardScreen

CELL, X, Y = 82, 132, 32


class E2Reversi(BoardScreen):
	NAME = "reversi"
	ENGINE = engine
	GAME_CLASS = engine.Game

	def buildBoard(self):
		self.cursor = 19
		self.pix("board", X - 20, Y - 20, 8 * CELL + 40, 8 * CELL + 40, 1)
		for i in range(64):
			self.pix("disc%d" % i, X + i % 8 * CELL, Y + i // 8 * CELL, CELL, CELL, 3)
		self.pix("last", 0, 0, CELL, CELL, 4)
		self.pix("cursor", 0, 0, CELL, CELL, 6)

	def helpLines(self):
		return [_("Arrows: move the cursor"), _("OK: put a disc on a marked square"), _("EXIT: save and back to menu"), "",
			_("Discs between your new one and another of yours turn over. Every move must turn at least one; who cannot move is passed over. Most discs win. Black begins.")]

	def keyMove(self, dx, dy):
		r, c = divmod(self.cursor, 8)
		self.cursor = (r + dy) % 8 * 8 + (c + dx) % 8
		self.draw()

	def keyOk(self):
		if self.over is not None:
			self.restart()
		elif not self.computersTurn() and self.cursor in self.game.moves():
			self.move(self.cursor)

	def changed(self):
		BoardScreen.changed(self)
		if self.computersTurn():
			self.later(600)                 # time to see what the last move did

	def boardInfo(self):
		g = self.game
		info = ["%s: %d" % (self.sideName(side), g.count(side)) for side in (engine.BLACK, engine.WHITE)]
		if g.passed and self.over is None:
			info.append(_("%s cannot move") % self.sideName(g.passed))
		if self.level() != TWO_PLAYERS:
			info.insert(0, _("You: %s") % self.sideName(self.mySide()))
		return info

	def draw(self):
		g = self.game
		black, white = g.discs[engine.BLACK], g.discs[engine.WHITE]
		can = [] if self.computersTurn() or self.over is not None else g.moves()
		self.place("board", "board")
		for i in range(64):
			key = "black" if black >> i & 1 else "white" if white >> i & 1 else "can" if i in can else None
			self.place("disc%d" % i, key, X + i % 8 * CELL, Y + i // 8 * CELL)
		if g.last is None:
			self.place("last", None)
		else:
			self.place("last", "last", X + g.last % 8 * CELL, Y + g.last // 8 * CELL)
		self.place("cursor", "cursor", X + self.cursor % 8 * CELL, Y + self.cursor // 8 * CELL)
		self.drawSide()
