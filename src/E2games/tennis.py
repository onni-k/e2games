# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Table Tennis screen.
from time import monotonic

from enigma import eActionMap

from . import _
from . import tennis_engine as engine
from . import theme
from .gamescreen import GameScreen
from .glide import LOST_KEY

X, Y = 30, 20
TICK_MS = 20
KEY_UP, KEY_DOWN = 103, 108


class E2Tennis(GameScreen):
	NAME = "tennis"
	ENGINE = engine
	GAME_CLASS = engine.Game

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.paused = False
		self.held = {}
		self.keysBound = False
		self.lastTick = 0.0
		self.box("edge", X - 4, Y - 4, engine.W + 8, engine.H + 8, theme.LINE, 0)
		self.box("field", X, Y, engine.W, engine.H, "#0a1226", 1)
		self.pix("net", X + engine.W // 2 - 3, Y, 6, engine.H, 2)
		self.label("score0", X + engine.W // 2 - 230, Y + 14, 180, 96, 72, "#5b8ae0", "right", z=2, bg="#0a1226")
		self.label("score1", X + engine.W // 2 + 50, Y + 14, 180, 96, 72, "#e0705b", "left", z=2, bg="#0a1226")
		for i in (engine.ME, engine.COMPUTER):
			self.pix("bat%d" % i, 0, 0, engine.BAT_W, engine.BAT_H, 4)
		self.pix("ball", 0, 0, 2 * engine.BALL_R, 2 * engine.BALL_R, 5)
		self.messageArea = (190, 400, 540, 130)

	def newGame(self):
		return engine.Game(self.settings.get("level", 1) % len(engine.LEVELS), engine.POINTS[self.settings.get("points", 0) % len(engine.POINTS)])

	def finished(self):
		return self.game.state == engine.OVER

	def helpLines(self):
		return [_("UP / DOWN (hold down): move the bat"), _("OK: start / go on"), _("EXIT: save and back to menu"), "",
			_("You have the blue bat on the left. Do not let the ball past it. The edge of the bat sends the ball aside, and every hit makes it faster.")]

	def colourKeys(self):
		return {"red": (_("pause"), self.keyPause), "green": (_("computer level (new game)"), self.nextLevel),
			"yellow": (_("new game"), self.restart), "blue": (_("points to win (new game)"), self.nextPoints)}

	# ---- start and end ----------------------------------------------------------------
	def started(self):
		eActionMap.getInstance().bindAction("", -0x7FFFFFFF, self.rawKey)
		self.keysBound = True
		self.lastTick = monotonic()
		self.paused = self.running()           # a saved game waits for OK
		self.repeat(TICK_MS)

	def gameStop(self):
		if self.keysBound:
			eActionMap.getInstance().unbindAction("", self.rawKey)
			self.keysBound = False
		GameScreen.gameStop(self)

	def running(self):
		return self.game.state in (engine.PLAY, engine.POINT)

	# ---- keys ---------------------------------------------------------------------------
	def rawKey(self, key, flag):
		"""flag: 0 = down, 1 = up, 2 = repeat, 3 = long"""
		if not self.execing or key not in (KEY_UP, KEY_DOWN):
			return 0
		if flag == 1:
			self.held.pop(key, None)
		else:
			self.held[key] = monotonic()
		return 1

	def keyOk(self):
		if self.game.state == engine.OVER:
			return self.restart()
		if self.paused:
			self.paused = False
		else:
			self.game.start()
		self.draw()

	def keyPause(self):
		if self.running():
			self.paused = not self.paused
			self.draw()

	def nextLevel(self):
		self.settings["level"] = (self.settings.get("level", 1) + 1) % len(engine.LEVELS)
		self.restart()

	def nextPoints(self):
		self.settings["points"] = (self.settings.get("points", 0) + 1) % len(engine.POINTS)
		self.restart()

	def restart(self):
		self.game = self.newGame()
		self.paused = False
		self.draw()

	# ---- the course of time -----------------------------------------------------------------
	def step(self):
		now = monotonic()
		dt, self.lastTick = max(0.0, min(now - self.lastTick, 0.1)), now
		for key in list(self.held):
			if now - self.held[key] > LOST_KEY:
				del self.held[key]
		if self.paused or not self.running():
			return
		g = self.game
		g.update(dt, (KEY_DOWN in self.held) - (KEY_UP in self.held))
		if g.state == engine.OVER:
			self.matchOver()
		self.draw()

	def matchOver(self):
		g = self.game
		wins = self.wins()
		wins[g.last] += 1
		self.settings.setdefault("wins", {})[str(g.level)] = wins
		self.settings["rally"] = max(g.longest, self.settings.get("rally", 0))
		self.keep()

	def wins(self):
		return list(self.settings.get("wins", {}).get(str(self.game.level), (0, 0)))

	# ---- drawing --------------------------------------------------------------------------------
	def draw(self):
		g = self.game
		self.place("net", "net")
		for i, x in enumerate((engine.BAT_X, engine.W - engine.BAT_X - engine.BAT_W)):
			self.place("bat%d" % i, "bat%d" % i, X + x, Y + g.bats[i] - engine.BAT_H / 2.0)
			self.setText("score%d" % i, "%d" % g.score[i])
		if g.state in (engine.READY, engine.PLAY) and engine.BALL_R <= g.x <= engine.W - engine.BALL_R:
			self.place("ball", "ball", X + g.x - engine.BALL_R, Y + g.y - engine.BALL_R)
		else:
			self.place("ball", None)
		text = status = ""
		if g.state == engine.OVER:
			text = (_("You win!") if g.last == engine.ME else _("The computer wins!")) + "\n" + _("Press OK for a new game")
		elif self.paused:
			text = _("Paused") + "\n" + _("Press OK to go on")
		elif g.state == engine.READY:
			text = _("First to %d points") % g.target + "\n" + _("Press OK to start")
		elif g.state == engine.POINT:
			status = _("Your point!") if g.last == engine.ME else _("Point for the computer")
		self.message(text)
		level = (_("easy"), _("normal"), _("hard"))[g.level]
		self.side(_("Level: %s") % level, [_("First to %d points") % g.target, _("Games won: you %d, computer %d") % tuple(self.wins()),
			_("Hits in a row: %d") % g.rally, _("Best: %d") % max(g.longest, self.settings.get("rally", 0))], status)
