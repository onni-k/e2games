# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Memory screen.
from . import _
from . import memory_engine
from .gamescreen import GameScreen
from .seats import COMPUTER, REMOTE, Plan, Seats
from .registry import GAMES

AREA_X, AREA_Y, AREA_W, AREA_H = 30, 24, 860, 672
GAP = 10


class E2Memory(Seats, GameScreen):
	NAME = "memory"
	ENGINE = memory_engine
	GAME_CLASS = memory_engine.Game

	def build(self):
		self.pictures = sorted(g for g in GAMES)[:40]
		self.game = self.savedGame() or self.newGame()
		self.cursor = 0
		self.pix("cursor", 0, 0, 150, 150, 5)
		for i in range(48):
			self.pix("c%d" % i, 0, 0, 150, 150, 3)
		self.messageArea = (190, 285, 540, 150)

	def newGame(self):
		s = self.settings
		kinds = self.seats()
		mode = 0 if len(kinds) == 1 else 2 if kinds[1] == COMPUTER else 1
		return memory_engine.Game(s.get("size", 1), 2 if mode == 1 else 1, mode == 2, s.get("level", 1), len(self.pictures))

	# ---- the players ----------------------------------------------------------
	def seatPlan(self):
		return Plan(1, 2, [REMOTE, COMPUTER], first=(REMOTE,))

	def seats(self):
		s = self.settings
		if "seats" not in s:                          # the settings of older versions
			s["seats"] = [[REMOTE], [REMOTE, REMOTE], [REMOTE, COMPUTER]][s.get("mode", 0) % 3]
		return Seats.seats(self)

	def useSeats(self, kinds):
		self.restart()

	def turnSeat(self):
		g = self.game
		if g.over() or self.computersTurn() or len(g.open) == 2:
			return None
		return g.turn

	def playerNames(self):
		g = self.game
		if g.computer:
			return [_("You"), _("Computer")]
		return [self.phoneName(p) or _("Player %d") % (p + 1) for p in range(2)]

	def finished(self):
		return self.game.over()

	def helpLines(self):
		return [_("Arrows: move"), _("OK: turn a card up"), _("EXIT: save and back to menu"), "",
			_("Find the two cards with the same picture. Whoever finds a pair plays again.")]

	def colourKeys(self):
		return {"red": (_("board size (new game)"), self.nextSize), "green": (_("players (new game)"), self.openSeats),
			"yellow": (_("new game"), self.openSeats), "blue": (_("computer level (new game)"), self.nextLevel)}

	# ---- keys ------------------------------------------------------------
	def nextSize(self):
		self.settings["size"] = (self.settings.get("size", 1) + 1) % len(memory_engine.SIZES)
		self.restart()

	def nextLevel(self):
		self.settings["level"] = (self.settings.get("level", 1) + 1) % 3
		self.settings["seats"] = [REMOTE, COMPUTER]
		self.restart()

	def restart(self):
		self.stepTimer.stop()
		self.game = self.newGame()
		self.cursor = 0
		self.draw()

	def started(self):
		self.startSeats()
		if len(self.game.open) == 2 or self.computersTurn():
			self.later(900)

	def computersTurn(self):
		return self.game.computer and self.game.turn == 1 and not self.game.over()

	def keyMove(self, dx, dy):
		g = self.game
		c, r = self.cursor % g.cols, self.cursor // g.cols
		self.cursor = (r + dy) % g.rows * g.cols + (c + dx) % g.cols
		self.draw()

	def keyOk(self):
		g = self.game
		if g.over():
			return self.restart()
		if self.computersTurn():
			return None
		if len(g.open) == 2:                    # do not make the player wait
			return self.step()
		if g.turnUp(self.cursor):
			if len(g.open) == 2:
				self.later(450 if g.match() else 1300)
			self.draw()

	def step(self):
		g = self.game
		if len(g.open) == 2:
			g.settle()
			if g.over() and g.players == 1:
				best = self.settings.setdefault("best", {})
				key = str(g.size)
				if g.moves < best.get(key, g.moves + 1):
					best[key] = g.moves
					self.keep()
			if self.computersTurn():
				self.later(700)
		elif self.computersTurn():
			g.turnUp(g.computerCard())
			self.later(900 if len(g.open) == 1 else 1300)
		self.draw()

	# ---- drawing -----------------------------------------------------------
	def draw(self):
		g = self.game
		cell = min(150, (AREA_W + GAP) // g.cols - GAP, (AREA_H + GAP) // g.rows - GAP)
		x0 = AREA_X + (AREA_W - g.cols * (cell + GAP) + GAP) // 2
		y0 = AREA_Y + (AREA_H - g.rows * (cell + GAP) + GAP) // 2
		for i in range(48):
			if i >= len(g.cards):
				self.place("c%d" % i, None)
				continue
			if g.taken[i] is not None:
				kind = "gone"
			elif i in g.open:
				kind = "menu/" + self.pictures[g.cards[i]]
			else:
				kind = "back"
			self.place("c%d" % i, "%s:%d" % (kind, cell), x0 + i % g.cols * (cell + GAP), y0 + i // g.cols * (cell + GAP))
		self.place("cursor", "cursor:%d" % (cell + 8), x0 + self.cursor % g.cols * (cell + GAP) - 4, y0 + self.cursor // g.cols * (cell + GAP) - 4)
		info = [_("Moves: %d") % g.moves]
		level = (_("easy"), _("normal"), _("hard"))[g.level]
		if g.players == 1:
			sub = "%d x %d" % (g.cols, g.rows)
			best = self.settings.get("best", {}).get(str(g.size))
			info += [_("Pairs: %d of %d") % (g.score[0], len(g.cards) // 2), _("Best: %s") % (best or "-")]
			status = ""
		else:
			names = self.playerNames()
			sub = "%d x %d" % (g.cols, g.rows) + (", " + _("Level: %s") % level if g.computer else "")
			info += ["%s: %d" % (names[p], g.score[p]) for p in range(2)]
			status = _("Turn: %s") % names[g.turn]
		text = ""
		if g.over():
			status = ""
			win = g.winner()
			if g.players == 1:
				text = _("Solved in %d moves!") % g.moves
			elif win is None:
				text = _("A draw!")
			elif g.computer:
				text = _("You win!") if win == 0 else _("The computer wins!")
			else:
				text = _("%s wins!") % names[win]
			text += "\n" + _("Press OK for a new game")
		self.side(sub, info, status)
		self.message(text)
