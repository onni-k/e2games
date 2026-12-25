# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Road Race screen.
from time import monotonic

from enigma import eActionMap, gRGB

from . import _
from . import racing_engine as engine
from . import theme
from .gamescreen import GameScreen
from .glide import LOST_KEY

TICK_MS = 30
KEY_LEFT, KEY_RIGHT, KEY_DOWN = 105, 106, 108
STRIPS = engine.FIELD_H // engine.STRIP + 2
THINGS, SCENERY = 4, 7
CAR = (68, 88)                # the pictures of the cars have some room for turning
LANDS = {"meadow": "#2f7d3a", "forest": "#1f5a30", "desert": "#c79a55", "snow": "#c9d6e4"}
BAR_X, BAR_Y, BAR_H = 895, 20, 680


def seconds(time):
	tenths = int(round(time * 10))
	return "%d:%02d.%d" % (tenths // 600, tenths // 10 % 60, tenths % 10)


class E2Racing(GameScreen):
	NAME = "racing"
	ENGINE = engine
	GAME_CLASS = engine.Game

	def build(self):
		self.game = self.savedGame() or self.newGame(self.reached())
		self.paused = False
		self.record = False
		self.held = {}
		self.keysBound = False
		self.lastTick = 0.0
		self.land = None
		self.box("field", 0, 0, engine.FIELD_W, engine.FIELD_H, LANDS["meadow"], 0)
		for i in range(STRIPS):
			self.pix("r%d" % i, 0, 0, engine.WIDTHS[0] + 64, engine.STRIP, 1)
		self.pix("finish", 0, 0, engine.WIDTHS[0], engine.STRIP, 2)
		for i in range(THINGS):
			self.pix("thing%d" % i, 0, 0, 52, 52, 3)
		for i in range(SCENERY):
			self.pix("s%d" % i, 0, 0, 60, 60, 3)
		for i in range(engine.RIVALS):
			self.pix("car%d" % i, 0, 0, CAR[0], CAR[1], 5)
		self.pix("flame", 0, 0, 40, 34, 4)
		self.pix("me", 0, 0, CAR[0], CAR[1], 6)
		self.box("bar", BAR_X, BAR_Y, 6, BAR_H, theme.LINE, 2)
		self.box("barMark", BAR_X - 3, BAR_Y, 12, 8, theme.GOLD, 3)
		self.messageArea = (155, 210, 580, 190)

	def reached(self):
		return max(0, min(len(engine.RACES) - 1, int(self.settings.get("reached", 0))))

	def newGame(self, race=0):
		return engine.Game(race, self.settings.get("level", 1) % engine.LEVELS)

	def finished(self):
		return self.game.state == engine.WON

	def helpLines(self):
		return [_("LEFT / RIGHT (hold down): steer"), _("DOWN (hold down): brake"), _("OK: start / turbo"), _("EXIT: save and back to menu"), "",
			_("The car drives by itself. Overtake the other cars: the first three go on to the next race. Cans bring a turbo; oil and grass cost speed.")]

	def colourKeys(self):
		return {"red": (_("pause"), self.keyPause), "green": (_("computer level (new race)"), self.nextLevel),
			"yellow": (_("new game"), self.restart), "blue": (_("choose a race"), self.nextRace)}

	# ---- start and end ----------------------------------------------------------------
	def started(self):
		eActionMap.getInstance().bindAction("", -0x7FFFFFFF, self.rawKey)
		self.keysBound = True
		self.lastTick = monotonic()
		self.paused = self.game.state == engine.RACE           # a saved race waits for OK
		self.repeat(TICK_MS)

	def gameStop(self):
		if self.keysBound:
			eActionMap.getInstance().unbindAction("", self.rawKey)
			self.keysBound = False
		GameScreen.gameStop(self)

	# ---- keys ---------------------------------------------------------------------------
	def rawKey(self, key, flag):
		"""flag: 0 = down, 1 = up, 2 = repeat, 3 = long"""
		if not self.execing or key not in (KEY_LEFT, KEY_RIGHT, KEY_DOWN):
			return 0
		if flag == 1:
			self.held.pop(key, None)
		else:
			self.held[key] = monotonic()
		return 1

	def keyOk(self):
		g = self.game
		if g.state == engine.WON:
			return self.restart()
		if self.paused:
			self.paused = False
		elif g.state == engine.READY:
			g.start()
		elif g.state == engine.RACE:
			g.useTurbo()
		else:
			g.goOn()
		self.draw()

	def keyPause(self):
		if self.game.state == engine.RACE:
			self.paused = not self.paused
			self.draw()

	def nextLevel(self):
		self.settings["level"] = (self.settings.get("level", 1) + 1) % engine.LEVELS
		self.restart(self.game.race)

	def nextRace(self):
		"""One of the races that were reached already."""
		self.restart((self.game.race + 1) % (self.reached() + 1))

	def restart(self, race=0):
		self.game = self.newGame(race)
		self.paused = False
		self.draw()

	# ---- the course of time -----------------------------------------------------------------
	def step(self):
		now = monotonic()
		dt, self.lastTick = max(0.0, min(now - self.lastTick, 0.08)), now
		for key in list(self.held):
			if now - self.held[key] > LOST_KEY:
				del self.held[key]
		g = self.game
		if self.paused or g.state != engine.RACE:
			return
		g.update(dt, (KEY_RIGHT in self.held) - (KEY_LEFT in self.held), KEY_DOWN in self.held)
		if g.state != engine.RACE:
			self.raceOver()
		self.draw()

	def raceOver(self):
		g = self.game
		best = self.settings.setdefault("best", {})
		self.record = g.time < best.get(str(g.race), 9999)
		if self.record:
			best[str(g.race)] = round(g.time, 1)
		if g.passed():
			self.settings["reached"] = max(self.reached(), min(g.race + 1, len(engine.RACES) - 1))
		self.keep()

	# ---- drawing --------------------------------------------------------------------------------
	def draw(self):
		g = self.game
		if self.land != g.land:
			self.land = g.land
			self["field"].instance.setBackgroundColor(gRGB(int(LANDS[g.land][1:], 16)))
		here = int(round(g.pos))
		base = engine.PLAYER_Y + here                 # what is at `pos` stands at base - pos

		first = (here - (engine.FIELD_H - engine.PLAYER_Y)) // engine.STRIP
		half = engine.WIDTHS[g.narrow] // 2 + 32
		for k in range(first, first + STRIPS):
			at = max(0, min(len(g.bend) - 1, k))
			self.place("r%d" % (k % STRIPS), "road%d_%d" % (g.narrow, g.bend[at] + engine.MAX_BEND if k == at else engine.MAX_BEND),
				g.mid[at] - half, base - (k + 1) * engine.STRIP, (2 * half, engine.STRIP))
		seen = first * engine.STRIP - 60, (first + STRIPS) * engine.STRIP + 60
		if seen[0] < g.finish < seen[1]:
			self.place("finish", "finish%d" % g.narrow, int(g.middle(g.finish)) - half + 32, base - g.finish - engine.STRIP, (2 * half - 64, engine.STRIP))
		else:
			self.place("finish", None)

		near = [t for t in g.things if seen[0] < t[1] < seen[1]]
		for i in range(THINGS):
			if i < len(near):
				kind, pos, x = near[i]
				self.place("thing%d" % i, kind, int(x) - 26, base - pos - 26)
			else:
				self.place("thing%d" % i, None)
		shown = {i % SCENERY: s for i, s in enumerate(g.scenery) if seen[0] < s[1] < seen[1]}
		for i in range(SCENERY):
			if i in shown:
				kind, pos, x = shown[i]
				self.place("s%d" % i, "%s%d" % (g.land, kind), x - 30, base - pos - 30)
			else:
				self.place("s%d" % i, None)

		for car in g.cars:
			name = "car%d" % car.number
			if seen[0] < car.pos < seen[1]:
				self.place(name, name, int(g.middle(car.pos) + car.side) - CAR[0] // 2, base - int(car.pos) - CAR[1] // 2)
			else:
				self.place(name, None)
		turn = "left" if g.drift < -110 else "right" if g.drift > 110 else "me"
		if g.skid > 0:
			turn = "left" if int(g.skid * 8) % 2 else "right"
		self.place("me", turn, int(g.x) - CAR[0] // 2, engine.PLAYER_Y - CAR[1] // 2)
		self.place("flame", "flame%d" % (int(g.turbo * 10) % 2) if g.turbo > 0 else None, int(g.x) - 20, engine.PLAYER_Y + engine.CAR_L // 2 - 4)
		self.moveBox("barMark", BAR_X - 3, BAR_Y + (BAR_H - 8) * (100 - g.progress()) // 100)
		self.drawTexts()

	def drawTexts(self):
		g = self.game
		best = self.settings.get("best", {}).get(str(g.race))
		level = (_("easy"), _("normal"), _("hard"))[g.level]
		place = _("Place %d of %d") % (g.place, engine.RIVALS + 1)
		info = [place, _("%d km/h") % (int(g.speed * engine.KMH / 5) * 5), _("Turbos: %d") % g.turbos, _("Time: %s") % ("%d:%02d" % (g.time // 60, g.time % 60)),
			_("Best time: %s") % (seconds(best) if best else "-")]
		status = text = ""
		if g.state == engine.WON:
			text = _("You won the last race!") + "\n" + place + "\n" + _("Press OK for a new game")
		elif self.paused:
			text = _("Paused") + "\n" + _("Press OK to go on")
		elif g.state == engine.READY:
			text = _("Race %d of %d") % (g.race + 1, len(engine.RACES)) + "\n" + _("Press OK to start")
		elif g.state == engine.RESULT:
			text = place + " - " + seconds(g.time) + ("\n" + _("New best time!") if self.record else "") + "\n"
			text += _("Press OK for the next race") if g.passed() else _("Only the first three go on - OK: try again")
		elif g.crash > 0:
			status = _("Crash!")
		elif g.skid > 0:
			status = _("Oil on the road!")
		elif g.turbo > 0:
			status = _("Turbo!")
		elif g.beside():
			status = _("Back to the road!")
		self.message(text)
		self.side(_("Race %d of %d") % (g.race + 1, len(engine.RACES)) + " - " + level, info, status)
