# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - snake screen (Enigma2 front end for snake_engine).
import json
from time import monotonic

from enigma import eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .drawing import Drawing
from .registry import groupName
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, loadImage, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import snake_engine as se
from . import gamesave
from .storage import loadSettings, saveSettings

CELL = 36
BORDER = 10                   # see tools/make_snake.py
BOARD_X, BOARD_Y = 40, 62     # top-left of the board image on a 1280x720 screen
PANEL_X, PANEL_W = 955, 290
TICK_MS = 30
SAVE_FILE = "/etc/enigma2/e2games_snake.json"


class E2Snake(Drawing, Screen, HelpableScreen):
	def __init__(self, session):
		self.colorKeys = {"red": _("RED: speed (starts a new game)"), "green": _("GREEN: walls / obstacles (starts a new game)"), "yellow": _("YELLOW: new game"), "blue": _("BLUE: pause")}
		scale, res = screenScale()
		self.boardScale = scale
		self.imgDir = imageFolder("snake")
		v = self.px
		bw, bh = se.COLS * CELL + 2 * BORDER, se.ROWS * CELL + 2 * BORDER
		parts = ['<screen name="E2Snake" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="#000000">' % (v(1280), v(720)),
			'<widget name="board" position="%d,%d" size="%d,%d" zPosition="1" />' % (v(BOARD_X), v(BOARD_Y), v(bw), v(bh))]
		for r in range(se.ROWS):
			for c in range(se.COLS):
				parts.append('<widget name="c%d_%d" position="%d,%d" size="%d,%d" zPosition="2" alphatest="blend" />' % (
					c, r, v(BOARD_X + BORDER + c * CELL), v(BOARD_Y + BORDER + r * CELL), v(CELL), v(CELL)))

		def label(name, x, y, w, h, size, color, align="left", valign="center", extra=""):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="#000000" transparent="1" zPosition="5" %s/>' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, extra))

		label("title", PANEL_X, 30, PANEL_W, 50, 38, "#ffffff")
		label("game", PANEL_X, 80, PANEL_W, 36, 26, "#96d7ff")
		label("scoreCaption", PANEL_X, 136, 140, 30, 22, "#8088b0")
		label("score", PANEL_X, 164, 140, 52, 42, "#ffd23c")
		label("highCaption", PANEL_X + 150, 136, 140, 30, 22, "#8088b0")
		label("high", PANEL_X + 150, 164, 140, 52, 42, "#ffffff")
		label("mode", PANEL_X, 226, PANEL_W, 60, 18, "#c8cce0", valign="top")
		label("bonus", PANEL_X, 288, PANEL_W, 30, 22, "#ffd23c")
		label("helpCaption", PANEL_X, 330, PANEL_W, 34, 24, "#96d7ff")
		label("help", PANEL_X, 368, PANEL_W, 700 - 368 - keyHeight(self.colorKeys, PANEL_W, 18), 18, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, PANEL_X, 700, PANEL_W, 18, v))
		label("message", BOARD_X + 120, BOARD_Y + 60, bw - 240, 170, 30, "#ffffff", "center", "center", 'borderWidth="2" borderColor="#000000" ')
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Snake"))

		self["board"] = Pixmap()
		for r in range(se.ROWS):
			for c in range(se.COLS):
				self["c%d_%d" % (c, r)] = Pixmap()
		self["title"] = Label(_("Snake"))
		self["game"] = Label(groupName("snake"))
		self["scoreCaption"] = Label(_("Score"))
		self["score"] = Label("0")
		self["highCaption"] = Label(_("High score"))
		self["high"] = Label("0")
		self["mode"] = Label("")
		self["bonus"] = Label("")
		self["helpCaption"] = Label(_("Controls"))
		self["help"] = Label("\n".join((
			_("Arrows: turn"),
			_("OK: start / new game"),
			_("EXIT: back to menu"),
			_("HELP: remote control help"),
			"",
			_("Eat the apples to grow. Don't hit the walls or your own tail. Catch the star quickly for bonus points."))))
		keyLabels(self, self.colorKeys)
		self["message"] = Label("")

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Start / new game")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keyTurn("left"), _("Turn left")),
			"right": (lambda: self.keyTurn("right"), _("Turn right")),
			"up": (lambda: self.keyTurn("up"), _("Turn up")),
			"down": (lambda: self.keyTurn("down"), _("Turn down")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keySpeed, _("Speed (starts a new game)")),
			"green": (self.keyWalls, _("Walls / obstacles (starts a new game)")),
			"yellow": (self.keyNewGame, _("New game")),
			"blue": (self.keyPause, _("Pause")),
		}, -1)

		data = loadSettings(SAVE_FILE)
		self.game = se.Snake(walls=bool(data.get("walls", True)), speed=int(data.get("speed", 1)) % len(se.SPEEDS),
			highscores=data.get("high", {}), obstacles=bool(data.get("obstacles", False)))
		saved, extra = gamesave.restore("snake", se, se.Snake)
		if saved is not None and saved.state == saved.PAUSE:
			# the game you left last time, waiting paused
			for k, v in self.game.highscores.items():
				saved.highscores[k] = max(v, saved.highscores.get(k, 0))
			self.game = saved
		self.saved = None
		self.pixmaps = {}
		self.drawn = {}
		self.lastTick = monotonic()
		self.gameTimer = eTimer()
		self.gameTimer.callback.append(self.tick)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.boardScale))

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		names = ["apple", "bonus", "crash", "stone", "board_walls", "board_open"]
		names += ["head_" + d for d in se.DIRS] + ["tail_" + d for d in se.DIRS]
		names += ["body_" + s for s in ("ud", "lr", "ul", "ur", "dl", "dr")]
		for name in names:
			self.pixmaps[name] = loadImage(self.imgDir + name + ".png")
		for r in range(se.ROWS):
			for c in range(se.COLS):
				self["c%d_%d" % (c, r)].hide()
		self.store()
		self.draw()
		self.lastTick = monotonic()
		self.runTimer(self.gameTimer, TICK_MS)

	def gameStop(self):
		self.gameTimer.stop()
		self.store()
		game = self.game
		if game.state in (game.PLAY, game.PAUSE):
			if game.state == game.PLAY:
				game.toggle_pause()
			gamesave.store("snake", game, se)
		else:
			gamesave.forget("snake")

	def store(self):
		game = self.game
		data = {"walls": game.walls, "obstacles": game.obstacles, "speed": game.speed, "high": game.highscores}
		if data != self.saved:
			self.saved = json.loads(json.dumps(data))
			saveSettings(SAVE_FILE, data)

	# ---- keys -----------------------------------------------------------
	def keyTurn(self, direction):
		self.game.turn(direction)

	def keyOk(self):
		game = self.game
		if game.state == game.PAUSE:
			game.toggle_pause()
		else:
			if game.state == game.OVER:
				self.store()
			game.start()
		self.draw()

	def keyNewGame(self):
		self.store()
		self.game.new_game()
		self.draw()

	def keySpeed(self):
		self.store()
		self.game.set_mode(speed=self.game.speed + 1)
		self.store()
		self.draw()

	def keyWalls(self):
		self.store()
		game = self.game                 # walls, no walls, walls and obstacles
		if game.obstacles:
			game.set_mode(walls=True, obstacles=False)
		elif game.walls:
			game.set_mode(walls=False)
		else:
			game.set_mode(walls=True, obstacles=True)
		self.store()
		self.draw()

	def keyPause(self):
		self.game.toggle_pause()
		self.draw()

	# ---- main loop ------------------------------------------------------
	def tick(self):
		try:
			now = monotonic()
			dt = min(now - self.lastTick, 0.1)
			self.lastTick = now
			if not self.execing:
				return
			game = self.game
			before = game.state
			game.update(dt)
			if game.state == game.OVER and before != game.OVER:
				self.store()
			self.draw()
		except Exception:
			# never let a game error take the whole GUI down: stop and leave
			import traceback
			traceback.print_exc()
			self.gameStop()
			self.close()

	# ---- drawing --------------------------------------------------------
	def showCell(self, cell, key):
		if self.drawn.get(cell) == key:
			return
		old = self.drawn.get(cell)
		self.drawn[cell] = key
		widget = self["c%d_%d" % cell]
		if key is None:
			widget.hide()
			return
		widget.instance.setPixmap(self.pixmaps[key])
		if old is None:
			widget.show()

	def draw(self):
		game = self.game
		board = "board_walls" if game.walls else "board_open"
		if self.drawn.get("board") != board:
			self.drawn["board"] = board
			self["board"].instance.setPixmap(self.pixmaps[board])
		want = dict.fromkeys(game.stones, "stone")
		want.update(game.pieces())
		if game.apple:
			want[game.apple] = "apple"
		if game.bonus and (game.bonus_left > 2.0 or int(game.bonus_left * 6) % 2 == 0):
			want[game.bonus] = "bonus"         # blinks when about to vanish
		if game.state == game.OVER and game.crash_at:
			want[game.crash_at] = "crash"
		for cell in [k for k in self.drawn if isinstance(k, tuple)]:
			if cell not in want:
				self.showCell(cell, None)
		for cell, key in want.items():
			self.showCell(cell, key)
		self.setText("score", str(game.score))
		self.setText("high", str(game.highscore))
		speeds = (_("slow"), _("normal"), _("fast"))
		self.setText("mode", _("Speed: %s") % speeds[game.speed] + "\n" + (_("Walls and obstacles") if game.obstacles else _("Walls: on") if game.walls else _("Walls: off (go through the edge)")))
		self.setText("bonus", _("Bonus: %d") % game.bonus_value() if game.bonus else "")
		if game.state == game.READY:
			msg = _("Press an arrow or OK to start")
		elif game.state == game.OVER:
			msg = _("GAME OVER")
			if game.new_highscore:
				msg += "\n" + _("New high score!")
			msg += "\n" + _("Press OK for a new game")
		elif game.state == game.PAUSE:
			msg = _("Paused") + "\n" + _("Press BLUE to continue")
		else:
			msg = ""
		self.setText("message", msg)
