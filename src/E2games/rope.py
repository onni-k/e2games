# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Rope Swing screen: swing on the rope over the lake and let go to fly
# as far as you can.
import math
from time import monotonic

from enigma import eActionMap

from . import _
from . import rope_engine as engine
from .gamescreen import GameScreen
from .glide import LOST_KEY

SCALE = 44.0                  # as in tools/make_rope.py
X0, Y0 = 230, 560
HANG_STEP = 10
SIZE = 120
ROPE_DOTS = 24
TICK_MS = 20
KEYS = {105: -1, 106: 1}      # LEFT, RIGHT
SPLASH_TIME = 0.6


def sx(x):
	return X0 + x * SCALE


def sy(y):
	return Y0 - y * SCALE


class E2Rope(GameScreen):
	NAME = "rope"
	ENGINE = engine
	GAME_CLASS = engine.Game
	INFO_H = 196

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.held = {}
		self.keysBound = False
		self.lastTick = 0.0
		self.splash = 0.0
		self.pix("scene", 0, 0, 900, 720, 1)
		for i in range(ROPE_DOTS):
			self.pix("r%d" % i, 0, 0, 8, 8, 3)
		self.pix("jumper", 0, 0, SIZE, SIZE, 5)
		self.pix("splash", 0, 0, 140, 90, 6)
		self.messageArea = (250, 250, 460, 150)

	def newGame(self):
		s = self.settings
		players = s.get("players", 1)
		return engine.Game(players, s.get("jumps", 0), [self.playerName(i, players) for i in range(4)])

	@staticmethod
	def playerName(i, players):
		return _("You") if players <= 1 else _("Player %d") % (i + 1)

	def finished(self):
		return self.game.state == engine.OVER

	def helpLines(self):
		return [_("OK: push off the bank / let go"), _("LEFT / RIGHT (hold down): lean"), _("EXIT: save and back to menu"), "",
			_("Lean the way the rope swings to swing higher: towards the lake when it swings out, towards the shore when it swings back. Let go on the way out to fly far; the hands slip after 20 seconds.")]

	def colourKeys(self):
		return {"green": (_("players (new game)"), self.nextPlayers), "yellow": (_("new game"), self.restart),
			"blue": (_("jumps each (new game)"), self.nextJumps)}

	# ---- start and end ------------------------------------------------------------------------------
	def started(self):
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

	# ---- keys -----------------------------------------------------------------------------------------
	def keyOk(self):
		g = self.game
		if g.state == engine.READY:
			g.push()
		elif g.state == engine.SWING:
			g.letGo()
		elif g.state == engine.LANDED:
			g.next()
			self.splash = 0.0
			if g.state == engine.OVER:
				self.gameOver()
		elif g.state == engine.OVER:
			self.restart()
			return
		self.draw()

	def change(self, key, values):
		now = self.settings.get(key, values[0])
		self.settings[key] = values[(values.index(now) + 1) % len(values)] if now in values else values[0]
		self.restart()

	def nextPlayers(self):
		self.change("players", [1, 2, 3, 4])

	def nextJumps(self):
		self.change("jumps", list(range(len(engine.JUMPS))))

	def restart(self):
		self.game = self.newGame()
		self.splash = 0.0
		self.draw()

	def gameOver(self):
		best = max(p.best() for p in self.game.players)
		self.settings["best"] = max(self.settings.get("best", 0.0), best)
		self.keep()

	# ---- the course of time ----------------------------------------------------------------------------
	def step(self):
		now = monotonic()
		dt, self.lastTick = max(0.0, min(now - self.lastTick, 0.1)), now
		for key in list(self.held):
			if now - self.held[key] > LOST_KEY:
				del self.held[key]
		g = self.game
		g.lean(max(-1, min(1, sum(KEYS[k] for k in self.held))))
		g.update(dt)
		if g.state == engine.LANDED:
			self.splash += dt
		self.draw()

	# ---- drawing ---------------------------------------------------------------------------------------------
	def draw(self):
		g = self.game
		self.place("scene", "scene", 0, 0)
		px, py = sx(engine.PIVOT[0]), sy(engine.PIVOT[1])
		onRope = g.state in (engine.READY, engine.SWING)
		hx, hy = sx(g.x), sy(g.y)
		for i in range(ROPE_DOTS):
			if onRope:
				f = (i + 0.5) / ROPE_DOTS
				self.place("r%d" % i, "rope", px + (hx - px) * f - 4, py + (hy - py) * f - 4)
			else:                              # the rope swings back on its own: shown hanging still
				f = (i + 0.5) / ROPE_DOTS
				self.place("r%d" % i, "rope", px - 4, py + engine.LENGTH * SCALE * f * 0.9 - 4)
		if onRope:
			a = int(round(math.degrees(g.angle) / HANG_STEP)) * HANG_STEP
			a = max(-80, min(80, a))
			self.place("jumper", "hang%+d" % a, hx - SIZE // 2, hy - 10)
		elif g.state == engine.FLY:
			turn = int((g.flight * 6) % 8)
			self.place("jumper", "fly%d" % turn, hx - SIZE // 2, hy - SIZE // 2 + 30)
		elif g.landing == engine.SHORE:
			self.place("jumper", "fly2", hx - SIZE // 2, sy(engine.BANK) - SIZE // 2 - 6)
		else:
			self.place("jumper", None)
		if g.state in (engine.LANDED, engine.OVER) and g.landing == engine.WATER and self.splash < SPLASH_TIME * 3:
			frame = min(2, int(self.splash / SPLASH_TIME * 3))
			self.place("splash", "splash%d" % frame, sx(g.x) - 70, Y0 - 84)
		else:
			self.place("splash", None)
		self.message(self.messageText())
		info = []
		for i, p in enumerate(g.players):
			mark = "\u00bb " if i == g.turn and g.state != engine.OVER else "    "
			info.append("%s%s: %s" % (mark, self.name(i), self.metres(p.best()) if p.jumps else "-"))
		info.append(_("Jump %d of %d") % (min(g.jumpNumber(), g.jumpsEach), g.jumpsEach))
		if g.wind:
			info.append(_("Wind: %s") % (("%.1f \u00bb" if g.wind > 0 else "\u00ab %.1f") % abs(g.wind)))
		else:
			info.append(_("No wind"))
		info.append(_("Record: %s") % self.metres(self.settings.get("best", 0.0)))
		status = ""
		if g.state == engine.SWING:
			status = _("Let go in %d s") % math.ceil(g.gripLeft())
		elif g.state == engine.READY:
			status = _("%s: OK pushes off") % self.name(g.turn)
		self.side(_("Lake jump"), info, status)

	def name(self, i):
		return self.game.players[i].name or self.playerName(i, len(self.game.players))

	@staticmethod
	def metres(value):
		return _("%.2f m") % value

	def messageText(self):
		g = self.game
		if g.state == engine.LANDED:
			text = self.metres(g.distance) + "!" if g.landing == engine.WATER else _("Onto the shore - no jump!")
			return "%s\n%s" % (text, _("OK: go on"))
		if g.state == engine.OVER:
			order = g.standings()
			if len(g.players) == 1:
				text = _("Best jump: %s") % self.metres(g.players[0].best())
			else:
				winners = g.winners()
				text = _("A draw!") if len(winners) > 1 else _("%s wins!") % self.name(winners[0])
				text += "\n" + "  ".join("%s %s" % (self.name(i), self.metres(g.players[i].best())) for i in order[:4])
			return text + "\n" + _("Press OK for a new game")
		return ""
