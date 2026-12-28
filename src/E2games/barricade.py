# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Barricade screen.
from . import _
from . import barricade_engine as engine
from .boardscreen import nearest
from .panelscreen import PanelScreen
from .seats import COMPUTER, REMOTE, Plan, Seats

CELL, X, Y = 48, 52, 16       # tools/make_more.py; the middle of field (0, 0) is X + 24, Y + 20
ROW = 41
MAN = 40
COLOURS = ("red", "green", "yellow", "blue")
PLACES = [(X + 24 + x * CELL, Y + 20 + y * ROW) for x, y in engine.FIELDS]


def home(seat, man):
	x = X + 24 + (2 + 4 * seat) * CELL
	return [(x - 48, 628), (x, 628), (x + 48, 628), (x - 24, 672), (x + 24, 672)][man]


class E2Barricade(Seats, PanelScreen):
	NAME = "barricade"
	ENGINE = engine
	GAME_CLASS = engine.Game

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.choice = 0
		self.spot = 0
		self.pix("board", X, Y, 17 * CELL, 688, 1)
		for i in range(len(engine.START) + 1):
			self.pix("wall%d" % i, 0, 0, MAN, MAN, 3)
		for i in range(2):
			self.pix("last%d" % i, 0, 0, MAN, MAN, 2)
		for p in range(4):
			for m in range(engine.MEN):
				self.pix("man%d_%d" % (p, m), 0, 0, MAN, MAN, 4)
		self.pix("from", 0, 0, 50, 50, 5)
		self.pix("to", 0, 0, 50, 50, 6)
		self.pix("die", 770, 252, 64, 64, 6)
		self.messageArea = (190, 270, 540, 120)
		self.buildPanel()

	def options(self):
		return [("level", _("Computer level"), [(1, _("normal")), (0, _("easy"))]), ("fast", _("Speed"), [(False, _("normal")), (True, _("fast"))])]

	def newGame(self):
		kinds = self.seats()
		humans = len([k for k in kinds if k != COMPUTER])
		g = engine.Game(humans, len(kinds) - humans, self.option("level"))
		g.robots = [k == COMPUTER for k in kinds]
		return g

	# ---- the players --------------------------------------------------------------------
	def seatPlan(self):
		return Plan(2, 4, [REMOTE, COMPUTER, COMPUTER])

	def seats(self):
		s = self.settings
		if "seats" not in s:                          # the settings of older versions
			humans = s.get("humans", 1) if s.get("humans") in (1, 2, 3, 4) else 1
			computers = max(0 if humans > 1 else 1, min(4 - humans, s.get("computers", 2) if s.get("computers") in (0, 1, 2, 3) else 2))
			s["seats"] = [REMOTE] * humans + [COMPUTER] * computers
		return Seats.seats(self)

	def turnSeat(self):
		g = self.game
		if g.state == engine.OVER or g.isComputer() or self.thought or self.stepTimer.isActive():
			return None
		return g.turn

	def finished(self):
		return self.game.state == engine.OVER

	def helpLines(self):
		return [_("OK: roll the die / move"), _("Arrows: choose the move or the place"), _("EXIT: save and back to menu"), "",
			_("Bring one man to the top with an exact throw. Any throw brings a man out, and all of it must be used, forwards or backwards. Barricades cannot be jumped; land on one and put it somewhere else. A man that is hit starts over.")]

	# ---- the course of the game -------------------------------------------------------
	def begin(self):
		self.choice = 0
		if self.game.state == engine.PLACE:          # saved with a barricade in the hand
			self.spot = self.game.free()[0]
		self.goOn()

	def pause(self):
		return 380 if self.option("fast") else 850

	def goOn(self):
		g = self.game
		if g.state != engine.OVER and (g.isComputer() or (g.state == engine.MOVE and not g.options())):
			self.later(self.pause())

	def step(self):
		g = self.game
		if g.state == engine.OVER:
			return
		if g.isComputer():
			if g.state == engine.ROLL:
				g.roll()
			elif g.state == engine.PLACE:
				g.put(g.choosePlace())
			elif g.options():
				g.move(*g.choose())
			else:
				g.skip()
		elif g.state == engine.MOVE and not g.options():
			g.skip()
		self.choice = 0
		self.goOn()
		self.draw()

	def gameOk(self):
		g = self.game
		if g.state == engine.OVER:
			return self.restart()
		if g.isComputer() or self.stepTimer.isActive():
			return None
		if g.state == engine.ROLL:
			g.roll()
			self.choice = 0
		elif g.state == engine.PLACE:
			g.put(self.spot)
		else:
			at = g.options()[self.choice][1]
			g.move(*g.options()[self.choice])
			self.choice = 0
			if g.state == engine.PLACE:
				self.spot = min(g.free(), key=lambda f: abs(PLACES[f][0] - PLACES[at][0]) + abs(PLACES[f][1] - PLACES[at][1]))
		self.goOn()
		self.draw()

	def gameMove(self, dx, dy):
		g = self.game
		if g.isComputer():
			return
		if g.state == engine.PLACE:
			free = g.free()
			self.spot = free[nearest([PLACES[f] for f in free], free.index(self.spot), dx, dy)]
		elif g.state == engine.MOVE and g.options():
			self.choice = (self.choice + (dx or dy)) % len(g.options())
		self.draw()

	# ---- drawing ------------------------------------------------------------------------
	def at(self, p, m, field=None):
		field = self.game.men[p][m] if field is None else field
		return home(self.game.seats[p], m) if field == engine.HOME else PLACES[field]

	def playerName(self, p):
		g = self.game
		colour = (_("Red"), _("Green"), _("Yellow"), _("Blue"))[g.seats[p]]
		if g.isComputer(p):
			return colour
		return colour + " (%s)" % (self.phoneName(p) or (_("You") if g.humans == 1 else _("Player %d") % (p + 1)))

	def draw(self):
		g = self.game
		self.place("board", "board")
		walls = sorted(g.barricades)
		mine = g.state != engine.OVER and not g.isComputer()
		if mine and g.state == engine.PLACE:
			walls.append(self.spot)
		for i in range(len(engine.START) + 1):
			if i < len(walls):
				self.place("wall%d" % i, "wall", PLACES[walls[i]][0] - MAN // 2, PLACES[walls[i]][1] - MAN // 2)
			else:
				self.place("wall%d" % i, None)
		for p in range(4):
			for m in range(engine.MEN):
				if p < g.players:
					x, y = self.at(p, m)
					self.place("man%d_%d" % (p, m), COLOURS[g.seats[p]], x - MAN // 2, y - MAN // 2)
				else:
					self.place("man%d_%d" % (p, m), None)
		for i in range(2):
			if g.last and g.last[i] != engine.HOME:
				self.place("last%d" % i, "last", PLACES[g.last[i]][0] - MAN // 2, PLACES[g.last[i]][1] - MAN // 2)
			else:
				self.place("last%d" % i, None)
		options = g.options() if mine and g.state == engine.MOVE else []
		if options:
			self.choice %= len(options)
			man, field = options[self.choice]
			x, y = self.at(g.turn, man)
			self.place("from", "from", x - 25, y - 25)
			self.place("to", "to", PLACES[field][0] - 25, PLACES[field][1] - 25)
		elif mine and g.state == engine.PLACE:
			self.place("from", None)
			self.place("to", "to", PLACES[self.spot][0] - 25, PLACES[self.spot][1] - 25)
		else:
			self.place("from", None)
			self.place("to", None)
		self.place("die", "ludo/die%d:64" % g.die if g.die else "ludo/blank:64")
		status = text = ""
		if g.state == engine.OVER:
			text = _("%s wins!") % self.playerName(g.winner()) + "\n" + _("Press OK for a new game")
		else:
			status = _("Turn: %s") % self.playerName(g.turn) + "\n"
			if g.state == engine.MOVE and not g.options():
				status += _("%d - no move") % g.die
			elif mine:
				status += {engine.ROLL: _("OK: roll the die"), engine.MOVE: _("Choose the move, then OK"), engine.PLACE: _("Place the barricade, then OK")}[g.state]
		sub = _("Level: %s") % (_("easy"), _("normal"))[g.level] if g.humans < g.players else ""
		self.side(sub, ["%s: %s" % (self.playerName(p), _("%d at home") % g.men[p].count(engine.HOME)) for p in range(g.players)], status)
		self.message(text)
