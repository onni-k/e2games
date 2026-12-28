# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Rope Swing screen: swing on the rope over the lake, round and round
# when you are fast enough, and let go to fly as far as you can.  In the air the
# view goes with the jumper.
import math
from time import monotonic

from enigma import eActionMap

from . import _
from . import rope_engine as engine
from .gamescreen import GameScreen
from .glide import LOST_KEY
from .seats import COMPUTER, REMOTE, Plan, Seats

SCALE = 40.0                  # pixels for a metre, as in tools/make_rope.py
MID_X, MID_Y = 450, 300       # the point the view looks at
HOME = (0.0, engine.PIVOT[1] - 70 / SCALE)    # the view while swinging: the beam at y 230
FRAME_X, FRAME_Y = 360, 20    # the middle of the beam in the picture of the frame
FRAME_W = 720
WATER_W, WATER_H, FAR_H = 900, 420, 70
HANG_SIZE = 240
HANG_STEP = 10
SIZE = 120
ROPE_DOTS = 24
BUOYS = 7
MARK_STEP = 5
MARKS = (-80, 80)
TICK_MS = 20
KEYS = {105: -1, 106: 1}      # LEFT, RIGHT
PHONE_KEYS = {"left": -1, "right": 1}
PHONE_LOST = 3.0              # a phone's key that was not let go
SPLASH_TIME = 0.6
FOLLOW = 8.0                  # how fast the view goes after the jumper
CLOUD_ROUND = 160.0           # the clouds come again after this many metres
CLOUDS = ((-62, 18, 0, False), (-30, 15, 1, True), (-2, 21, 2, False), (24, 16, 0, True), (52, 20, 1, False), (78, 14, 2, True))
CLOUD_W, CLOUD_H = 260, 130
COMPUTER_WAIT = 1.2           # seconds before a computer jumper pushes off, and after its jump


class E2Rope(Seats, GameScreen):
	NAME = "rope"
	ENGINE = engine
	GAME_CLASS = engine.Game
	INFO_H = 214

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.held = {}
		self.phoneHeld = {}
		self.keysBound = False
		self.lastTick = 0.0
		self.splash = 0.0
		self.wait = 0.0
		self.camera = HOME
		self.pix("sky", 0, 0, 900, 720, 1)
		for i, c in enumerate(CLOUDS):
			if not c[3]:
				self.pix("cloud%d" % i, 0, 0, CLOUD_W, CLOUD_H, 2)
		for i in range(2):
			self.pix("far%d" % i, 0, 0, WATER_W, FAR_H, 2)
			self.pix("water%d" % i, 0, 0, WATER_W, WATER_H, 2)
		self.pix("frame", 0, 0, FRAME_W, 372, 3)
		for i in range(BUOYS):
			self.pix("buoy%d" % i, 0, 0, 70, 60, 3)
		for i in range(ROPE_DOTS):
			self.pix("r%d" % i, 0, 0, 8, 8, 4)
		self.pix("hang", 0, 0, HANG_SIZE, HANG_SIZE, 5)
		self.pix("jumper", 0, 0, SIZE, SIZE, 5)
		self.pix("splash", 0, 0, 140, 90, 5)
		for i, c in enumerate(CLOUDS):
			if c[3]:
				self.pix("cloud%d" % i, 0, 0, CLOUD_W, CLOUD_H, 6)
		self.box("sideBack", 900, 0, 380, 720, self.BG, 7)       # the scene goes under the side panel
		self.messageArea = (250, 250, 460, 150)

	# ---- the players ----------------------------------------------------------------------------------
	def seatPlan(self):
		return Plan(1, engine.MOST, [REMOTE, COMPUTER, COMPUTER], hold=True)

	def newGame(self):
		s = self.settings
		kinds = self.seats()
		names = [self.seatName(i) for i in range(len(kinds))]
		return engine.Game(len(kinds), s.get("jumps", 0), names, [i for i, k in enumerate(kinds) if k == COMPUTER], s.get("level", 1))

	def useSeats(self, kinds):
		self.restart()

	def turnSeat(self):
		g = self.game
		return None if g.state == engine.OVER or g.player().computer else g.turn

	def seatName(self, seat):
		if len(self.seats()) == 1 and self.seatKind(0) == REMOTE:
			return _("You")
		return Seats.seatName(self, seat)

	def finished(self):
		return self.game.state == engine.OVER

	def helpLines(self):
		return [_("OK: start swinging / let go"), _("LEFT / RIGHT (hold down): lean"), _("EXIT: save and back to menu"), "",
			_("Lean the way you swing to swing higher - fast enough and you go round and round. Let go to fly: forwards the metres count, backwards they count down. The most metres in all win.")]

	def colourKeys(self):
		return {"green": (_("players (new game)"), self.openSeats), "yellow": (_("new game"), self.openSeats),
			"red": (_("computer level (new game)"), self.nextLevel), "blue": (_("jumps each (new game)"), self.nextJumps)}

	# ---- start and end ------------------------------------------------------------------------------
	def started(self):
		self.startSeats()
		eActionMap.getInstance().bindAction("", -0x7FFFFFFF, self.rawKey)
		self.keysBound = True
		self.lastTick = monotonic()
		self.repeat(TICK_MS)

	def gameStop(self):
		if self.keysBound:
			eActionMap.getInstance().unbindAction("", self.rawKey)
			self.keysBound = False
		GameScreen.gameStop(self)

	def rawKey(self, key, flag):
		"""flag: 0 = down, 1 = up, 2 = repeat"""
		if not self.execing or key not in KEYS:
			return 0
		if flag == 1:
			self.held.pop(key, None)
		else:
			self.held[key] = monotonic()
		return 1

	# ---- the phones: hold LEFT / RIGHT, press OK -------------------------------------------------------
	def phoneAct(self, seat, action):
		if action.get("do") != "key" or self.turnSeat() != seat:
			return False
		key, down = action.get("key"), action.get("down", True)
		if key in PHONE_KEYS:
			if down:
				self.phoneHeld[key] = monotonic()
			else:
				self.phoneHeld.pop(key, None)
			return True
		if key == "ok" and down and self.execing:
			self.keyOk()
			return True
		return False

	# ---- keys -----------------------------------------------------------------------------------------
	def keyOk(self):
		g = self.game
		if g.player().computer and g.state != engine.OVER:
			return
		if g.state == engine.READY:
			g.push()
		elif g.state == engine.SWING:
			g.letGo()
		elif g.state == engine.LANDED:
			self.goOn()
		elif g.state == engine.OVER:
			self.restart()
			return
		self.draw()

	def goOn(self):
		g = self.game
		g.next()
		self.splash = 0.0
		self.wait = 0.0
		self.phoneHeld = {}
		if g.state == engine.OVER:
			self.gameOver()

	def change(self, key, values):
		now = self.settings.get(key, values[0])
		self.settings[key] = values[(values.index(now) + 1) % len(values)] if now in values else values[0]
		self.restart()

	def nextJumps(self):
		self.change("jumps", list(range(len(engine.JUMPS))))

	def nextLevel(self):
		self.change("level", [1, 2, 0])

	def restart(self):
		self.game = self.newGame()
		self.splash = 0.0
		self.wait = 0.0
		self.draw()

	def gameOver(self):
		best = max(p.best() for p in self.game.players)
		self.settings["best"] = max(self.settings.get("best", 0.0), best)
		self.keep()

	# ---- the course of time ----------------------------------------------------------------------------
	def step(self):
		now = monotonic()
		dt, self.lastTick = max(0.0, min(now - self.lastTick, 0.1)), now
		for held, lost in ((self.held, LOST_KEY), (self.phoneHeld, PHONE_LOST)):
			for key in list(held):
				if now - held[key] > lost:
					del held[key]
		g = self.game
		lean = sum(KEYS[k] for k in self.held) + sum(PHONE_KEYS[k] for k in self.phoneHeld)
		if not g.player().computer:
			g.lean(max(-1, min(1, lean)))
		elif g.state in (engine.READY, engine.LANDED):
			self.wait += dt
			if self.wait >= COMPUTER_WAIT * (2 if g.state == engine.LANDED else 1):
				self.wait = 0.0
				if g.state == engine.READY:
					g.push()
				else:
					self.goOn()
		g.update(dt)
		if g.state == engine.LANDED:
			self.splash += dt
		self.follow(dt)
		self.draw()

	def follow(self, dt):
		"""The view goes after the jumper in the air and back to the frame for the next jump."""
		g = self.game
		if g.state in (engine.FLY, engine.LANDED):
			target = (g.x, g.y)
		else:
			target = HOME
		k = min(1.0, dt * FOLLOW)
		cx, cy = self.camera
		self.camera = (cx + (target[0] - cx) * k, cy + (target[1] - cy) * k)

	# ---- drawing ---------------------------------------------------------------------------------------------
	def at(self, x, y):
		"""Where a point of the world is on the screen."""
		cx, cy = self.camera
		return int(round(MID_X + (x - cx) * SCALE)), int(round(MID_Y - (y - cy) * SCALE))

	def draw(self):
		g = self.game
		cx, cy = self.camera
		self.place("sky", "sky", 0, 0)
		horizon = self.at(0, 0)[1]
		water = horizon < 720
		for i in range(2):
			x = -int(round(cx * SCALE)) % WATER_W - WATER_W * i
			self.place("water%d" % i, "water" if water else None, x, horizon)
			x = -int(round(cx * SCALE * 0.3)) % WATER_W - WATER_W * i
			self.place("far%d" % i, "far" if water and horizon > -FAR_H else None, x, horizon - FAR_H)
		for i, (wx, wy, kind, _front) in enumerate(CLOUDS):
			x = (wx - cx + CLOUD_ROUND / 2) % CLOUD_ROUND - CLOUD_ROUND / 2 + cx
			sx, sy = self.at(x, wy)
			seen = -CLOUD_W < sx - CLOUD_W // 2 < 900 and -CLOUD_H < sy < 720 + CLOUD_H // 2
			self.place("cloud%d" % i, "cloud%d" % kind if seen else None, sx - CLOUD_W // 2, sy - CLOUD_H // 2)
		bx, by = self.at(*engine.PIVOT)
		seen = -FRAME_W < bx < 900 + FRAME_W and by < 720 + 60
		self.place("frame", "frame" if seen else None, bx - FRAME_X, by - FRAME_Y)
		first = int(math.floor((cx - 11.5) / MARK_STEP)) * MARK_STEP
		for i in range(BUOYS):
			metre = first + i * MARK_STEP
			mx, my = self.at(metre, 0)
			seen = water and MARKS[0] <= metre <= MARKS[1] and -70 < mx < 900
			self.place("buoy%d" % i, "m%d" % metre if seen else None, mx - 35, my - 44)
		self.drawJumper(bx, by)
		if g.state in (engine.LANDED, engine.OVER) and g.flight > 0 and self.splash < SPLASH_TIME * 3:
			frame = min(2, int(self.splash / SPLASH_TIME * 3))
			sx, sy = self.at(g.x, 0)
			self.place("splash", "splash%d" % frame, sx - 70, sy - 84)
		else:
			self.place("splash", None)
		self.message(self.messageText())
		self.drawSide()

	def drawJumper(self, bx, by):
		g = self.game
		onRope = g.state in (engine.READY, engine.SWING)
		hx, hy = self.at(g.x, g.y)
		for i in range(ROPE_DOTS):
			f = (i + 0.5) / ROPE_DOTS
			if onRope:
				self.place("r%d" % i, "rope", bx + (hx - bx) * f - 4, by + (hy - by) * f - 4)
			else:                              # the rope swings back on its own: shown hanging still
				self.place("r%d" % i, "rope", bx - 4, by + engine.LENGTH * SCALE * f - 4)
		if onRope:
			a = int(round(math.degrees(g.swingAngle()) / HANG_STEP)) * HANG_STEP
			a = 180 if a <= -180 else a
			self.place("hang", "hang%+d" % a, hx - HANG_SIZE // 2, hy - HANG_SIZE // 2)
			self.place("jumper", None)
		elif g.state == engine.FLY:
			turn = int((g.flight * 6) % 8)
			self.place("hang", None)
			self.place("jumper", "fly%d" % turn, hx - SIZE // 2, hy - SIZE // 2 + 30)
		else:
			self.place("hang", None)
			self.place("jumper", None)

	def drawSide(self):
		g = self.game
		info = []
		for i, p in enumerate(g.players):
			mark = "\u00bb " if i == g.turn and g.state != engine.OVER else "    "
			info.append("%s%s: %s" % (mark, self.name(i), self.metres(p.total()) if p.jumps else "-"))
		info.append(_("Jump %d of %d") % (min(g.jumpNumber(), g.jumpsEach), g.jumpsEach))
		if g.wind:
			info.append(_("Wind: %s") % (("%.1f \u00bb" if g.wind > 0 else "\u00ab %.1f") % abs(g.wind)))
		else:
			info.append(_("No wind"))
		info.append(_("Record: %s") % self.metres(self.settings.get("best", 0.0)))
		status = ""
		if g.state == engine.SWING:
			status = _("Let go in %d s") % math.ceil(g.gripLeft())
			if g.rounds:
				status += "\n" + _("Round and round: %d") % g.rounds
		elif g.state == engine.FLY:
			status = _("%.1f m, height %.1f m") % (g.x, g.y)
		elif g.state == engine.READY:
			status = _("%s: OK starts") % self.name(g.turn)
		self.side(_("Lake jump"), info, status)

	def name(self, i):
		return self.game.players[i].name or _("Player %d") % (i + 1)

	@staticmethod
	def metres(value):
		return _("%.2f m") % value

	def messageText(self):
		g = self.game
		if g.state == engine.LANDED:
			text = self.metres(g.distance) + "!"
			if g.distance < 0:
				text = _("Backwards: %s") % text
			if g.top > 14:
				text += "\n" + _("Through the clouds: %.0f m high!") % g.top
			return "%s\n%s" % (text, "" if g.player().computer else _("OK: go on"))
		if g.state == engine.OVER:
			order = g.standings()
			if len(g.players) == 1:
				text = _("In all: %s") % self.metres(g.players[0].total())
			else:
				winners = g.winners()
				text = _("A draw!") if len(winners) > 1 else _("%s wins!") % self.name(winners[0])
				text += "\n" + "  ".join("%s %s" % (self.name(i), self.metres(g.players[i].total())) for i in order[:4])
			return text + "\n" + _("Press OK for a new game")
		return ""

