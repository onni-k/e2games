# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - the common part of the board games for two sides (Checkers, Nine
# Men's Morris, Halma): opponent, colour, undo and the computer's turns.
# The engine has WHITE, BLACK, Game.side, past, undo(), play(move),
# bestMove(level) and winner().
from . import _
from .gamescreen import GameScreen
from .seats import COMPUTER, REMOTE, Plan, Seats

TWO_PLAYERS = 3               # the "level" of older settings for a game without the computer


def nearest(points, now, dx, dy):
	"""The point next to `now` in the direction of an arrow key: one straight
	ahead when there is one, else the nearest one a little aside."""
	best = None
	x0, y0 = points[now]
	for i, (x, y) in enumerate(points):
		along = (x - x0) * dx + (y - y0) * dy
		aside = abs((x - x0) * dy) + abs((y - y0) * dx)
		if along > 0 and aside <= along * 2:
			cost = (aside > 0, along + aside * 1.5)
			if best is None or cost < best[0]:
				best = (cost, i)
	return now if best is None else best[1]


class BoardScreen(Seats, GameScreen):
	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.chosen = None
		self.over = None
		self.buildBoard()

	def buildBoard(self):
		raise NotImplementedError

	def newGame(self):
		return self.ENGINE.Game()

	def level(self):
		level = self.settings.get("level", 1)
		return level if level in (0, 1, 2) else 1

	# ---- the players: seat 1 white, seat 2 black ---------------------------------
	def seatPlan(self):
		return Plan(2, 2, [REMOTE, COMPUTER])

	def seats(self):
		s = self.settings
		if "seats" not in s:                          # the settings of older versions
			two = s.get("level") == TWO_PLAYERS
			s["seats"] = [REMOTE, REMOTE] if two else [COMPUTER, REMOTE] if s.get("black") else [REMOTE, COMPUTER]
		return Seats.seats(self)

	def seatOf(self, side):
		return 0 if side == self.ENGINE.WHITE else 1

	def sideKind(self, side):
		return self.seatKind(self.seatOf(side))

	def humans(self):
		return [side for side in (self.ENGINE.WHITE, self.ENGINE.BLACK) if self.sideKind(side) != COMPUTER]

	def againstComputer(self):
		return len(self.humans()) == 1

	def mySide(self):
		humans = self.humans()
		return humans[0] if len(humans) == 1 else self.ENGINE.WHITE

	def turned(self):
		"""Black plays from below when the player has black."""
		return self.againstComputer() and self.mySide() == self.ENGINE.BLACK

	def computersTurn(self):
		return self.over is None and self.sideKind(self.game.side) == COMPUTER

	def turnSeat(self):
		if self.over is not None or self.computersTurn():
			return None
		return self.seatOf(self.game.side)

	def useSeats(self, kinds):
		self.restart()

	def finished(self):
		return self.game.winner() is not None

	def colourKeys(self):
		return {"red": (_("take back a move"), self.keyUndo), "green": (_("computer level (new game)"), self.nextLevel),
			"yellow": (_("new game"), self.openSeats), "blue": (_("white or black (new game)"), self.nextSide)}

	# ---- keys -----------------------------------------------------------------
	def nextLevel(self):
		self.settings["level"] = (self.level() + 1) % 3
		self.restart()

	def nextSide(self):
		self.settings["seats"] = list(reversed(self.seats()))
		if self.table:
			self.table.offer(self.phoneSeats())
		self.restart()

	def restart(self):
		self.stepTimer.stop()
		self.game = self.newGame()
		self.chosen = None
		self.changed()

	def keyUndo(self):
		if self.computersTurn():
			return
		self.stepTimer.stop()
		self.chosen = None
		if self.game.undo() and self.againstComputer():
			while self.game.side != self.mySide() and self.game.undo():
				pass
		self.changed()

	def started(self):
		self.startSeats()
		self.changed()

	def move(self, move):
		"""The player's move."""
		self.chosen = None
		self.game.play(move)
		self.changed()

	def changed(self):
		"""After every move: is the game over, is it the computer's turn?"""
		self.over = self.game.winner()
		if self.computersTurn():
			self.later(150)
		self.draw()

	def step(self):
		if self.computersTurn():
			move = self.game.bestMove(self.level())
			if move is not None:
				self.game.play(move)
			self.changed()

	# ---- drawing ----------------------------------------------------------------
	def sideName(self, side):
		return _("White") if side == self.ENGINE.WHITE else _("Black")

	def playerOf(self, side):
		"""The side, with the name of its phone."""
		name = self.phoneName(self.seatOf(side))
		return "%s (%s)" % (self.sideName(side), name) if name else self.sideName(side)

	def boardInfo(self):
		return []

	def hint(self):
		return ""

	def drawSide(self):
		level = self.level()
		alone = self.againstComputer()
		if not self.humans() or alone:
			sub = _("Against the computer") + ": " + (_("easy"), _("normal"), _("hard"))[level]
		else:
			sub = _("Two players")
		text = status = ""
		if self.over is not None:
			if self.over == 0:
				text = _("A draw!")
			elif not alone:
				text = _("%s wins!") % self.playerOf(self.over)
			else:
				text = _("You win!") if self.over == self.mySide() else _("The computer wins!")
			text += "\n" + _("Press OK for a new game")
		elif self.computersTurn():
			status = _("The computer is thinking...")
		else:
			status = (_("Your move") if alone else _("Turn: %s") % self.playerOf(self.game.side)) + "\n" + self.hint()
		self.side(sub, self.boardInfo(), status)
		self.message(text)
