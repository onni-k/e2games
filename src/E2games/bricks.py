# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Brick Breaker screen.
from time import monotonic

from enigma import eActionMap

from . import _
from . import bricks_engine as engine
from . import theme
from .gamescreen import GameScreen
from .glide import LOST_KEY

X, Y = 30, 20
TICK_MS = 20
KEY_LEFT, KEY_RIGHT = 105, 106
SPEEDS = (1.0, 0.75, 1.25)
BALLS, GIFTS = 6, 3


class E2Bricks(GameScreen):
	NAME = "bricks"
	ENGINE = engine
	GAME_CLASS = engine.Game

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.paused = False
		self.held = {}
		self.keysBound = False
		self.lastTick = 0.0
		self.box("edge", X - 4, Y - 4, engine.W + 8, engine.H + 4, theme.LINE, 0)
		self.box("field", X, Y, engine.W, engine.H, "#0a1226", 1)
		for r in range(engine.ROWS):
			for c in range(engine.COLS):
				self.pix("b%d_%d" % (c, r), X + engine.WALL_X + c * engine.BRICK_W, Y + engine.WALL_Y + r * engine.BRICK_H, engine.BRICK_W, engine.BRICK_H, 3)
		self.pix("bat", 0, 0, engine.BATS[1], engine.BAT_H, 4)
		for i in range(GIFTS):
			self.pix("gift%d" % i, 0, 0, engine.GIFT_W, engine.GIFT_H, 5)
		for i in range(BALLS):
			self.pix("ball%d" % i, 0, 0, 2 * engine.BALL_R, 2 * engine.BALL_R, 6)
		self.messageArea = (190, 380, 540, 130)

	def newGame(self):
		return engine.Game()

	def finished(self):
		return self.game.state == engine.OVER

	def helpLines(self):
		return [_("LEFT / RIGHT (hold down): move the bat"), _("OK: start the ball / go on"), _("EXIT: save and back to menu"), "",
			_("Break all bricks. Grey ones need two hits, dark ones stay. Catch what falls down: E a wider bat, S a slower ball, 3 more balls, + a life. The edge of the bat sends the ball aside.")]

	def colourKeys(self):
		return {"red": (_("pause"), self.keyPause), "green": (_("game speed"), self.nextSpeed), "yellow": (_("new game"), self.restart)}

	# ---- start and end ----------------------------------------------------------------
	def started(self):
		eActionMap.getInstance().bindAction("", -0x7FFFFFFF, self.rawKey)
		self.keysBound = True
		self.lastTick = monotonic()
		self.paused = self.game.state == engine.PLAY           # a saved game waits for OK
		self.repeat(TICK_MS)

	def gameStop(self):
		if self.keysBound:
			eActionMap.getInstance().unbindAction("", self.rawKey)
			self.keysBound = False
		GameScreen.gameStop(self)

	# ---- keys ---------------------------------------------------------------------------
	def rawKey(self, key, flag):
		"""flag: 0 = down, 1 = up, 2 = repeat, 3 = long"""
		if not self.execing or key not in (KEY_LEFT, KEY_RIGHT):
			return 0
		if flag == 1:
			self.held.pop(key, None)
		else:
			self.held[key] = monotonic()
		return 1

	def keyOk(self):
		g = self.game
		if g.state == engine.OVER:
			return self.restart()
		if self.paused:
			self.paused = False
		elif not g.launch():
			g.goOn()
		self.draw()

	def keyPause(self):
		if self.game.state == engine.PLAY:
			self.paused = not self.paused
			self.draw()

	def nextSpeed(self):
		self.settings["speed"] = (self.settings.get("speed", 0) + 1) % len(SPEEDS)
		self.draw()

	def restart(self):
		self.game = self.newGame()
		self.paused = False
		self.draw()

	# ---- the course of time -----------------------------------------------------------------
	def step(self):
		now = monotonic()
		dt, self.lastTick = min(now - self.lastTick, 0.1), now
		for key in list(self.held):
			if now - self.held[key] > LOST_KEY:
				del self.held[key]
		if self.paused:
			return
		g = self.game
		before = g.state
		g.update(dt * SPEEDS[self.settings.get("speed", 0) % len(SPEEDS)], (KEY_RIGHT in self.held) - (KEY_LEFT in self.held))
		if g.state == engine.OVER and before != engine.OVER and g.score > self.settings.get("best", 0):
			self.settings["best"] = g.score
			self.keep()
		self.draw()

	# ---- drawing --------------------------------------------------------------------------------
	def draw(self):
		g = self.game
		for r in range(engine.ROWS):
			for c in range(engine.COLS):
				brick = g.bricks.get((c, r))
				key = None
				if brick:
					key = "hurt" if brick[0] == "S" and brick[1] == 1 else "brick" + brick[0]
				self.place("b%d_%d" % (c, r), key)
		width = engine.BATS[g.width]
		self.place("bat", "bat%d" % g.width, X + g.bat - width / 2.0, Y + engine.BAT_Y, (width, engine.BAT_H))
		for i in range(BALLS):
			if i < len(g.balls) and g.state != engine.OVER and g.balls[i].y < engine.H - engine.BALL_R:
				self.place("ball%d" % i, "ball", X + g.balls[i].x - engine.BALL_R, Y + g.balls[i].y - engine.BALL_R)
			else:
				self.place("ball%d" % i, None)
		for i in range(GIFTS):
			if i < len(g.gifts) and g.gifts[i][2] < engine.H - engine.GIFT_H / 2.0:
				kind, x, y = g.gifts[i]
				self.place("gift%d" % i, kind, X + x - engine.GIFT_W / 2.0, Y + y - engine.GIFT_H / 2.0)
			else:
				self.place("gift%d" % i, None)
		text = ""
		if g.state == engine.OVER:
			text = _("Game over") + "\n" + _("Press OK for a new game")
		elif self.paused:
			text = _("Paused") + "\n" + _("Press OK to go on")
		elif g.state == engine.READY:
			text = _("Level %d") % (g.level + 1) + "\n" + _("Press OK to start")
		elif g.state == engine.LOST:
			text = _("Ball lost!") + "\n" + _("Press OK to go on")
		elif g.state == engine.NEXT:
			text = _("Level cleared!") + "\n" + _("Press OK for the next level")
		self.message(text)
		speed = (_("normal"), _("slow"), _("fast"))[self.settings.get("speed", 0) % len(SPEEDS)]
		self.side(_("Level %d") % (g.level + 1), [_("Score: %d") % g.score, _("Best: %d") % max(g.score, self.settings.get("best", 0)),
			_("Lives: %d") % g.lives, _("Speed: %s") % speed])
