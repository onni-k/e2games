# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Tank Wars screen.
from . import _
from . import tanks_engine as engine
from . import theme
from .gamescreen import GameScreen
from .seats import COMPUTER, REMOTE, Plan, Seats

X0 = 30                       # the field is 860 wide and as high as the screen
TRAIL = 14
FRAME_MS = 40


class E2Tanks(Seats, GameScreen):
	NAME = "tanks"
	ENGINE = engine
	GAME_CLASS = engine.Game
	NUMBERS = True

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.trail = []
		self.pix("sky", X0, 0, engine.WIDTH, 720, 1)
		for c in range(engine.COLUMNS):
			self.pix("g%d" % c, X0 + c * engine.WIDE, 400, engine.WIDE, 420, 3)
		for i in (0, 1):
			self.pix("barrel%d" % i, 0, 0, 56, 56, 4)
			self.pix("tank%d" % i, 0, 0, 44, 26, 5)
			self.box("healthBack%d" % i, X0 + 20 + i * 520, 52, 300, 14, theme.LINE, 6)
			self.box("health%d" % i, X0 + 20 + i * 520, 52, 300, 14, ("#e05050", "#4a9dff")[i], 7)
			self.label("name%d" % i, X0 + 20 + i * 520, 14, 300, 34, 22, theme.TEXT, "left" if i == 0 else "right", z=8)
		self.label("wind", X0 + 330, 14, 200, 34, 22, theme.GOLD, "center", z=8)
		for i in range(TRAIL):
			self.pix("dot%d" % i, 0, 0, 6, 6, 5)
		self.pix("shell", 0, 0, 12, 12, 6)
		self.pix("bang", 0, 0, 140, 140, 7)
		self.messageArea = (190, 270, 540, 150)

	def newGame(self):
		return engine.Game(self.seats()[1] == COMPUTER, self.settings.get("level", 1))

	# ---- the players ----------------------------------------------------------------
	def seatPlan(self):
		return Plan(2, 2, [REMOTE, COMPUTER], first=(REMOTE,), extra=[("red", _("Normal or big shell"))])

	def seats(self):
		s = self.settings
		if "seats" not in s:                          # the settings of older versions
			s["seats"] = [REMOTE, REMOTE if s.get("two") else COMPUTER]
		return Seats.seats(self)

	def useSeats(self, kinds):
		self.restart()

	def turnSeat(self):
		return self.game.turn if self.myTurn() else None

	def finished(self):
		return self.game.winner() is not None

	def helpLines(self):
		return [_("LEFT / RIGHT: turn the barrel"), _("UP / DOWN: power"), _("1 / 3 and 2 / 8: in big steps"), _("OK: fire"),
			_("EXIT: save and back to menu"), "", _("Hit the other tank. Mind the wind! Three rounds won make the match.")]

	def colourKeys(self):
		return {"red": (_("normal or big shell"), self.keyShell), "green": (_("computer level (new game)"), self.nextLevel),
			"yellow": (_("new game"), self.openSeats)}

	# ---- keys ---------------------------------------------------------------------
	def nextLevel(self):
		self.settings["level"] = (self.settings.get("level", 1) + 1) % 3
		self.restart()

	def restart(self):
		self.stepTimer.stop()
		self.game = self.newGame()
		self.trail = []
		self.started()
		self.draw()

	def started(self):
		self.startSeats()
		g = self.game
		if g.state == engine.FLY:
			self.repeat(FRAME_MS)
		elif g.state == engine.BANG or (g.state == engine.AIM and g.isComputer()):
			self.later(700)

	def myTurn(self):
		return self.game.state == engine.AIM and not self.game.isComputer()

	def keyShell(self):
		if self.myTurn():
			self.game.changeShell()
			self.draw()

	def keyOk(self):
		g = self.game
		if g.state == engine.OVER:
			if g.winner() is not None:
				return self.restart()
			g.newRound()
			self.trail = []
			self.started()
		elif self.myTurn():
			self.trail = []
			g.fire()
			self.repeat(FRAME_MS)
		self.draw()

	def keyMove(self, dx, dy):
		if self.myTurn():
			self.game.turnBarrel(-dx)
			self.game.changePower(-dy)
			self.draw()

	def keyNumber(self, n):
		if self.myTurn():
			self.game.turnBarrel({1: 10, 3: -10}.get(n, 0))
			self.game.changePower({2: 10, 8: -10}.get(n, 0))
			self.draw()

	def step(self):
		g = self.game
		if g.state == engine.FLY:
			self.trail = ([(g.shell[0], g.shell[1])] + self.trail)[:TRAIL * 2]
			g.tick(FRAME_MS / 1000.0)
			if g.state != engine.FLY:
				self.later(700)
		elif g.state == engine.BANG:
			g.endTurn()
			self.later(700)
		elif g.state == engine.AIM and g.isComputer():
			self.trail = []
			g.aim()
			g.fire()
			self.repeat(FRAME_MS)
		self.draw()

	# ---- drawing -----------------------------------------------------------------------
	def playerName(self, i):
		if self.game.computer:
			return _("Computer") if i else _("You")
		return self.phoneName(i) or _("Player %d") % (i + 1)

	def draw(self):
		g = self.game
		self.place("sky", "sky")
		for c in range(engine.COLUMNS):
			self.place("g%d" % c, "ground", X0 + c * engine.WIDE, 720 - g.ground[c])
		for i in (0, 1):
			y = 720 - g.tankY(i)
			alive = g.health[i] > 0
			self.place("tank%d" % i, ("red", "blue")[i] if alive else "wreck", X0 + g.x[i] - 22, y - 25)
			self.place("barrel%d" % i, "barrel%d" % (int(round(g.angle[i] / 5.0)) * 5) if alive else None, X0 + g.x[i] - 28, y - engine.TANK_H + 4 - 28)
			self.setText("name%d" % i, "%s: %d" % (self.playerName(i), g.wins[i]))
			self.moveBox("health%d" % i, X0 + 20 + i * 520, 52, max(1, 3 * g.health[i]), 14)
		if g.wind:
			self.setText("wind", (_("Wind %d >>") if g.wind > 0 else _("<< Wind %d")) % abs(g.wind))
		else:
			self.setText("wind", _("No wind"))
		for i in range(TRAIL):
			x, y = self.trail[i * 2] if i * 2 < len(self.trail) else (-1, 0)
			shown = 0 < x < engine.WIDTH - 6 and 0 < y < 716
			self.place("dot%d" % i, "dot" if shown else None, X0 + int(x) - 3, 720 - int(y) - 3)
		if g.shell and 6 < g.shell[0] < engine.WIDTH - 6 and g.shell[1] < 712:
			self.place("shell", "shell", X0 + int(g.shell[0]) - 6, 720 - int(g.shell[1]) - 6)
		else:
			self.place("shell", None)
		if g.bang:
			size = 2 * g.bang[2]
			x = max(0, min(engine.WIDTH - size, int(g.bang[0]) - g.bang[2]))
			self.place("bang", "bang:%d" % size, X0 + x, 720 - int(g.bang[1]) - g.bang[2])
		else:
			self.place("bang", None)
		i = g.turn
		level = (_("easy"), _("normal"), _("hard"))[g.level]
		angle = g.angle[i] if g.angle[i] <= 90 else 180 - g.angle[i]
		status = ""
		if g.state == engine.AIM:
			status = _("Turn: %s") % self.playerName(i)
		text = ""
		if g.state == engine.OVER:
			if g.winner() is not None:
				text = _("%s: match won!") % self.playerName(g.winner()) + "\n" + _("Press OK for a new game")
			else:
				text = (_("Both tanks are gone") if g.roundWinner < 0 else _("%s: round won") % self.playerName(g.roundWinner)) + "\n" + _("OK: next round")
		self.side(_("Against the computer") + ": " + level if g.computer else _("Two players"), [_("Angle: %d") % angle, _("Power: %d") % g.power[i],
			_("Shell: %s") % (_("big (%d left)") % g.big[i] if g.kind[i] else _("normal"))], status)
		self.message(text)
