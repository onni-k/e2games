# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - air hockey screen (Enigma2 front end for hockey_engine).
import json
from time import time
try:
	from time import monotonic
except ImportError:
	monotonic = time

from enigma import eActionMap, ePoint, eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, loadImage, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import hockey_engine as he

RIM = 24                      # tools/make_hockey.py
TABLE_X, TABLE_Y = 20, 110
PLAY_X, PLAY_Y = TABLE_X + RIM, TABLE_Y + RIM
SIDE_X, SIDE_W = 990, 270
BG = "#10141e"
TICK_MS = 20
LOST_KEY = 0.7                # no repeat or release for this long: the key is up
SAVE_FILE = "/etc/enigma2/e2games_hockey.json"

# Linux input key codes
KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT = 103, 108, 105, 106
KEYS_OK = (352, 28)


def loadSettings():
	try:
		with open(SAVE_FILE) as f:
			return dict(json.load(f))
	except Exception:
		return {}


def saveSettings(data):
	try:
		with open(SAVE_FILE, "w") as f:
			json.dump(data, f)
	except Exception:
		pass


class E2Hockey(Screen, HelpableScreen):
	def __init__(self, session):
		self.colorKeys = {"red": _("RED: pause"), "green": _("GREEN: computer level (new game)"), "yellow": _("YELLOW: new game")}
		scale, res = screenScale()
		self.hockeyScale = scale
		self.imgDir = imageFolder("hockey")
		v = self.px
		parts = ['<screen name="E2Hockey" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), BG)]
		parts.append('<ePixmap pixmap="%stable.png" position="%d,%d" size="%d,%d" zPosition="1" alphatest="blend" />' % (
			self.imgDir, v(TABLE_X), v(TABLE_Y), v(he.W + 2 * RIM), v(he.H + 2 * RIM)))

		def pix(name, size, z):
			parts.append('<widget name="%s" position="0,0" size="%d,%d" zPosition="%d" alphatest="blend" />' % (name, v(size), v(size), z))

		def label(name, x, y, w, h, size, color, align="left", valign="center", z=8):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" />' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, BG, z))

		pix("puck", 2 * he.PUCK_R + 6, 3)
		pix("paddle0", 2 * he.PADDLE_R + 6, 4)
		pix("paddle1", 2 * he.PADDLE_R + 6, 4)
		label("name0", TABLE_X, 30, 360, 50, 30, "#ff8080")
		label("score", TABLE_X + 360, 20, he.W + 2 * RIM - 720, 70, 54, "#ffffff", "center")
		label("name1", TABLE_X + he.W + 2 * RIM - 360, 30, 360, 50, 30, "#80b0ff", "right")
		parts.append('<widget name="messageBack" position="%d,%d" size="%d,%d" backgroundColor="#202838" zPosition="9" />' % (
			v(PLAY_X + 250), v(PLAY_Y + 170), v(he.W - 500), v(160)))
		label("message", PLAY_X + 260, PLAY_Y + 180, he.W - 520, 140, 30, "#ffffff", "center", z=10)
		x = SIDE_X
		label("title", x, 110, SIDE_W, 46, 34, "#ffffff")
		label("info", x, 160, SIDE_W, 86, 20, "#e0e4f0", valign="top")
		label("helpCaption", x, 250, SIDE_W, 30, 22, "#96d7ff")
		label("help", x, 284, SIDE_W, 700 - 284 - keyHeight(self.colorKeys, SIDE_W, 16), 16, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, x, 700, SIDE_W, 16, v, BG))
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Air Hockey"))

		for name in ("puck", "paddle0", "paddle1"):
			self[name] = Pixmap()
		for name in ("name0", "score", "name1", "messageBack", "message", "title", "info", "helpCaption"):
			self[name] = Label("")
		self["name0"].setText(_("You"))
		self["name1"].setText(_("Computer"))
		self["title"].setText(_("Air Hockey"))
		self["helpCaption"].setText(_("Controls"))
		self["help"] = Label("\n".join((
			_("Arrows (hold down): move your"),
			_("red paddle, also on a slant"),
			_("OK: start / go on"),
			_("EXIT: back to menu"),
			"",
			_("Hit the puck into the computer's"),
			_("goal on the right. The first to"),
			_("seven goals wins."))))
		keyLabels(self, self.colorKeys)

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyHelpOnly, _("Start / go on")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (self.keyHelpOnly, _("Move left (hold down)")),
			"right": (self.keyHelpOnly, _("Move right (hold down)")),
			"up": (self.keyHelpOnly, _("Move up (hold down)")),
			"down": (self.keyHelpOnly, _("Move down (hold down)")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyPause, _("Pause")),
			"green": (self.keyLevel, _("Computer level (new game)")),
			"yellow": (self.keyNewGame, _("New game")),
		}, -1)

		data = loadSettings()
		self.game = he.Game(int(data.get("level", 1)) % len(he.LEVELS))
		wins = data.get("wins", [0, 0])
		if isinstance(wins, list) and len(wins) == 2:
			self.game.wins = [int(wins[0]), int(wins[1])]
		self.waiting = True          # the game starts with OK
		self.paused = False
		self.held = {}
		self.keysBound = False
		self.pixmaps = {}
		self.drawn = {}
		self.lastTick = monotonic()
		self.timer = eTimer()
		self.timer.callback.append(self.tick)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.hockeyScale))

	def pic(self, name):
		if name not in self.pixmaps:
			self.pixmaps[name] = loadImage(self.imgDir + name + ".png")
		return self.pixmaps[name]

	def keyHelpOnly(self):
		# keys read directly from the remote (see rawKey) are listed in the
		# HELP screen through this placeholder; the game itself handles them
		pass

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in ("puck", "paddle0", "paddle1"):
			self[name].hide()
		self.draw()
		eActionMap.getInstance().bindAction("", -0x7FFFFFFF, self.rawKey)
		self.keysBound = True
		self.lastTick = monotonic()
		self.timer.start(TICK_MS, False)

	def gameStop(self):
		self.timer.stop()
		if self.keysBound:
			eActionMap.getInstance().unbindAction("", self.rawKey)
			self.keysBound = False
		self.store()

	def store(self):
		saveSettings({"level": self.game.level, "wins": self.game.wins})

	# ---- keys -----------------------------------------------------------
	def rawKey(self, key, flag):
		# flag: 0 = make, 1 = break, 2 = repeat, 3 = long
		try:
			if not self.execing:
				return 0
			if key in (KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT):
				if flag == 1:
					self.held.pop(key, None)
				else:
					self.held[key] = monotonic()
				return 1
			if key in KEYS_OK and flag == 0:
				self.keyOk()
				return 1
			return 0
		except Exception as err:
			print("[E2games] key error: %s" % err)
			return 0

	def keyOk(self):
		game = self.game
		if game.state == game.OVER:
			self.keyNewGame()
		elif self.paused:
			self.keyPause()
		elif self.waiting:
			self.waiting = False
			self.lastTick = monotonic()
		self.draw()

	def keyPause(self):
		if self.waiting or self.game.state == self.game.OVER:
			return
		self.paused = not self.paused
		self.held.clear()
		self.lastTick = monotonic()
		self.draw()

	def keyLevel(self):
		self.game.level = (self.game.level + 1) % len(he.LEVELS)
		self.game.wins = [0, 0]
		self.keyNewGame()

	def keyNewGame(self):
		self.game.new_game()
		self.waiting = True
		self.paused = False
		self.store()
		self.draw()

	# ---- main loop ------------------------------------------------------
	def tick(self):
		try:
			now = monotonic()
			dt = min(now - self.lastTick, 0.06)
			self.lastTick = now
			if not self.execing or self.paused or self.waiting:
				return
			for key in list(self.held):
				if now - self.held[key] > LOST_KEY:
					del self.held[key]            # lost "break"
			dx = (KEY_RIGHT in self.held) - (KEY_LEFT in self.held)
			dy = (KEY_DOWN in self.held) - (KEY_UP in self.held)
			game = self.game
			before = game.state
			game.update(dt, (dx, dy))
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
	def place(self, name, key, x=None, y=None):
		pos = None if x is None else (self.px(x), self.px(y))
		# a hidden widget has no place: it must be moved again when it is shown
		state = (key, pos if key is not None else None)
		old = self.drawn.get(name)
		if old == state:
			return
		self.drawn[name] = state
		widget = self[name]
		if key is None:
			widget.hide()
			return
		if pos is not None and (old is None or old[1] != pos):
			widget.instance.move(ePoint(*pos))
		if old is None or old[0] != key:
			widget.instance.setPixmap(self.pic(key))
		if old is None or old[0] is None:
			widget.show()

	def setText(self, name, text):
		if self.drawn.get(name) != text:
			self.drawn[name] = text
			self[name].setText(text)

	def disc(self, name, key, d):
		half = d.r + 3
		self.place(name, key, PLAY_X + d.x - half, PLAY_Y + d.y - half)

	def draw(self):
		game = self.game
		self.disc("paddle0", "paddle0", game.player)
		self.disc("paddle1", "paddle1", game.computer)
		pk = game.puck
		inside = -pk.r <= pk.x <= he.W + pk.r
		if inside and game.state != game.OVER:
			self.disc("puck", "puck", pk)
		else:
			self.place("puck", None)
		self.setText("score", "%d - %d" % (game.score[0], game.score[1]))
		levels = (_("easy"), _("normal"), _("hard"))
		self.setText("info", _("Computer: %s") % levels[game.level] + "\n" + _("Games won:") + "\n" + _("you %d, computer %d") % (game.wins[0], game.wins[1]))
		if game.state == game.OVER:
			msg = (_("You win!") if game.winner == 0 else _("The computer wins")) + "\n" + _("Press OK for a new game")
		elif self.waiting:
			msg = _("First to %d goals") % he.WIN + "\n" + _("Press OK to start")
		elif self.paused:
			msg = _("Paused") + "\n" + _("Press RED or OK to continue")
		elif game.state == game.GOAL_PAUSE:
			msg = _("Goal!") + "\n" + (_("You scored") if game.last_goal == 0 else _("The computer scored"))
		else:
			msg = ""
		self.setText("message", msg)
		vis = bool(msg)
		if self.drawn.get("msgVisible") != vis:
			self.drawn["msgVisible"] = vis
			for name in ("message", "messageBack"):
				if vis:
					self[name].show()
				else:
					self[name].hide()
