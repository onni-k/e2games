# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Ludo screen.
from . import _
from . import ludo_engine as engine
from .gamescreen import GameScreen

CELL, X, Y = 62, 119, 19
MAN = 54
# human and computer players: chosen with the red key
PLAYERS = ((1, 3), (1, 2), (1, 1), (2, 0), (3, 0), (4, 0), (2, 2))
COLOURS = ("red", "blue", "green", "yellow")


def ring():
	"""The 40 fields of the track, from the start of the first colour on."""
	arm = [(0, 4), (1, 4), (2, 4), (3, 4), (4, 4), (4, 3), (4, 2), (4, 1), (4, 0), (5, 0)]
	found = []
	for k in range(4):
		found += arm
		arm = [(10 - y, x) for x, y in arm]
	return found


def turned(places, quarter):
	for k in range(quarter):
		places = [(10 - y, x) for x, y in places]
	return places


TRACK = ring()
GOAL = [turned([(1, 5), (2, 5), (3, 5), (4, 5)], q) for q in range(4)]
BASE = [turned([(0, 0), (1, 0), (0, 1), (1, 1)], q) for q in range(4)]


class E2Ludo(GameScreen):
	NAME = "ludo"
	ENGINE = engine
	GAME_CLASS = engine.Game
	NUMBERS = True

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.choice = 0
		self.pix("board", X - 9, Y - 9, 11 * CELL + 18, 11 * CELL + 18, 1)
		for p in range(4):
			for m in range(4):
				self.pix("man%d_%d" % (p, m), 0, 0, MAN, MAN, 4)
		for m in range(4):
			self.pix("to%d" % m, 0, 0, MAN, MAN, 3)
		self.pix("last", 0, 0, MAN, MAN, 2)
		self.pix("cursor", 0, 0, 66, 66, 5)
		self.pix("die", X + 5 * CELL - 1, Y + 5 * CELL - 1, 64, 64, 6)
		self.messageArea = (190, 250, 540, 190)

	def newGame(self):
		humans, computers = PLAYERS[self.settings.get("players", 0) % len(PLAYERS)]
		return engine.Game(humans, computers, self.settings.get("level", 1), out=self.settings.get("out", 1))

	def finished(self):
		return self.game.winner() is not None

	def helpLines(self):
		return [_("OK: roll the die / move the man"), _("LEFT / RIGHT: choose a man"), _("0: start with one man out or all at home (new game)"), _("EXIT: save and back to menu"), "",
			_("Bring your four men round the board into your goal. A six brings a man out and rolls again. A man that is hit starts over. The start field must be made free."), _("With all men at home you have three throws for a six.")]

	def colourKeys(self):
		return {"red": (_("players (new game)"), self.nextPlayers), "green": (_("computer level (new game)"), self.nextLevel),
			"yellow": (_("new game"), self.restart), "blue": (_("speed"), self.nextSpeed)}

	# ---- keys ----------------------------------------------------------------
	def nextPlayers(self):
		self.settings["players"] = (self.settings.get("players", 0) + 1) % len(PLAYERS)
		self.restart()

	def nextLevel(self):
		self.settings["level"] = 1 - self.settings.get("level", 1)
		self.restart()

	def nextSpeed(self):
		self.settings["fast"] = not self.settings.get("fast", False)
		self.draw()

	def restart(self):
		self.stepTimer.stop()
		self.game = self.newGame()
		self.choice = 0
		self.draw()

	def started(self):
		self.goOn()

	def goOn(self):
		"""What happens by itself: the computers, and a throw that moves nobody."""
		g = self.game
		if g.winner() is None and (g.isComputer() or (g.die and not g.options())):
			self.later(350 if self.settings.get("fast") else 850)

	def keyOk(self):
		g = self.game
		if g.winner() is not None:
			return self.restart()
		if g.isComputer() or self.stepTimer.isActive():
			return None
		if g.die is None:
			g.roll()
			self.choice = 0
		else:
			g.move(g.options()[self.choice % len(g.options())])
			self.choice = 0
		self.goOn()
		self.draw()

	def keyNumber(self, n):
		if n == 0:
			self.settings["out"] = 1 - self.settings.get("out", 1)
			return self.restart()
		if self.game.die and not self.game.isComputer() and 1 <= n <= len(self.game.options()):
			self.choice = n - 1
			self.draw()

	def keyMove(self, dx, dy):
		if self.game.die and self.game.options():
			self.choice = (self.choice + (dx or dy)) % len(self.game.options())
			self.draw()

	def step(self):
		g = self.game
		if g.winner() is not None:
			return
		if g.die is None:
			if g.isComputer():
				g.roll()
		elif not g.options():
			g.skip()
		elif g.isComputer():
			g.move(g.choose())
		self.goOn()
		self.draw()

	# ---- drawing ----------------------------------------------------------------
	def spot(self, player, man, step):
		seat = self.game.seats[player]
		if step == engine.BASE:
			x, y = BASE[seat][man]
		elif step >= engine.TRACK:
			x, y = GOAL[seat][step - engine.TRACK]
		else:
			x, y = TRACK[self.game.field(player, step)]
		return X + x * CELL + (CELL - MAN) // 2, Y + y * CELL + (CELL - MAN) // 2

	def playerName(self, p):
		g = self.game
		colour = (_("Red"), _("Blue"), _("Green"), _("Yellow"))[g.seats[p]]
		return colour + (" (%s)" % (_("You") if g.humans == 1 else _("Player %d") % (p + 1)) if p < g.humans else "")

	def draw(self):
		g = self.game
		self.place("board", "board")
		for p in range(4):
			for m in range(4):
				if p < g.players:
					self.place("man%d_%d" % (p, m), COLOURS[g.seats[p]], *self.spot(p, m, g.men[p][m]))
				else:
					self.place("man%d_%d" % (p, m), None)
		mine = g.winner() is None and not g.isComputer()
		options = g.options() if g.die and mine else []
		for m in range(4):
			if m < len(options):
				self.place("to%d" % m, "target", *self.spot(g.turn, options[m], g.target(options[m])))
			else:
				self.place("to%d" % m, None)
		if options:
			man = options[self.choice % len(options)]
			x, y = self.spot(g.turn, man, g.men[g.turn][man])
			self.place("cursor", "cursor", x - 6, y - 6)
		else:
			self.place("cursor", None)
		if g.last:
			self.place("last", "last", *self.spot(g.last[0], g.last[1], g.last[2]))
		else:
			self.place("last", None)
		self.place("die", "die%d" % g.die if g.die else "blank")
		info = []
		for p in range(g.players):
			info.append("%s: %d / 4" % (self.playerName(p), sum(1 for s in g.men[p] if s >= engine.TRACK)))
		info.append(_("Start: %s") % (_("one man out") if g.out else _("all at home")))
		info.append(_("Speed: %s") % (_("fast") if self.settings.get("fast") else _("normal")))
		status = text = ""
		win = g.winner()
		if win is not None:
			text = _("%s wins!") % self.playerName(win) + "\n" + _("Press OK for a new game")
		else:
			status = _("Turn: %s") % self.playerName(g.turn) + "\n"
			if mine and not g.die:
				status += _("OK: roll the die")
			elif options:
				status += _("Choose a man, then OK")
			elif g.die:
				status += _("%d - no move") % g.die if not g.options() else "%d" % g.die
		self.side(_("Level: %s") % (_("easy"), _("normal"))[g.level] if g.players > g.humans else "", info, status)
		self.message(text)
