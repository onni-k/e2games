# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Balloon Flight screen (Enigma2 front end for balloon_engine).
import json
from time import time
try:
	from time import monotonic
except ImportError:
	monotonic = time

from enigma import eActionMap, ePoint, eSize, eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, loadImage, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import balloon_engine as be

PF_X, PF_Y = 30, 40           # the playfield on a 1280x720 screen
SIDE_X, SIDE_W = 960, 300
BG = "#0e1626"
TICK_MS = 30
LOST_KEY = 0.7                # no repeat or release for this long: the key is up
THINGS, COINS, CLOUDS = 14, 24, 4
PANEL_W, PANEL_H = 520, 240
PANEL_LEFT = 320              # right of the balloon, so it can be seen
BAR_W, BAR_H = 300, 12
SAVE_FILE = "/etc/enigma2/e2games_balloon.json"

# Linux input key codes
KEYS_BURN = (352, 28, 103)    # OK, ENTER, UP
KEY_VENT = 108                # DOWN
KEY_LEFT, KEY_RIGHT = 105, 106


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


class E2Balloon(Screen, HelpableScreen):
	def __init__(self, session):
		self.colorKeys = {"red": _("RED: pause"), "green": _("GREEN: speed"), "yellow": _("YELLOW: new game")}
		scale, res = screenScale()
		self.ballScale = scale
		self.imgDir = imageFolder("balloon")
		v = self.px
		parts = ['<screen name="E2Balloon" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), BG)]

		def pix(name, x, y, w, h, z):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" zPosition="%d" alphatest="blend" />' % (name, v(x), v(y), v(w), v(h), z))

		def label(name, x, y, w, h, size, color, align="left", valign="center", z=8, transparent=True):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="%d" zPosition="%d" />' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, BG, 1 if transparent else 0, z))

		pix("bg", PF_X, PF_Y, be.FIELD_W, be.FIELD_H, 1)
		self.spriteNames = ["bg"]
		for i in range(CLOUDS):
			pix("c%d" % i, PF_X, PF_Y, 170, 70, 2)
			self.spriteNames.append("c%d" % i)
		for i in range(THINGS):
			pix("t%d" % i, PF_X, PF_Y, 76, 72, 3)
			self.spriteNames.append("t%d" % i)
		for i in range(COINS):
			pix("k%d" % i, PF_X, PF_Y, be.COIN, be.COIN, 4)
			self.spriteNames.append("k%d" % i)
		pix("balloon", PF_X, PF_Y, be.BALLOON_W, be.BALLOON_H, 5)
		pix("upper", PF_X, PF_Y, be.FIELD_W + be.STRIP_PERIOD, be.STRIP_H, 6)
		pix("lower", PF_X, PF_Y, be.FIELD_W + be.STRIP_PERIOD, be.STRIP_H, 6)
		self.spriteNames += ["balloon", "upper", "lower"]
		# frames round the playfield hide whatever slides out of it
		for name, x, y, w, h in (("maskL", 0, 0, PF_X, 720), ("maskR", PF_X + be.FIELD_W, 0, 1280 - PF_X - be.FIELD_W, 720),
				("maskT", 0, 0, 1280, PF_Y), ("maskB", 0, PF_Y + be.FIELD_H, 1280, 720 - PF_Y - be.FIELD_H)):
			label(name, x, y, w, h, 10, BG, z=7, transparent=False)
		px0 = PF_X + PANEL_LEFT
		py0 = PF_Y + (be.FIELD_H - PANEL_H) // 2 - 40
		pix("panel", px0, py0, PANEL_W, PANEL_H, 9)
		self.spriteNames.append("panel")
		label("message", px0 + 20, py0 + 16, PANEL_W - 40, PANEL_H - 32, 28, "#ffffff", "center", z=10)

		x = SIDE_X
		label("title", x, 30, SIDE_W, 46, 34, "#ffffff")
		label("level", x, 78, SIDE_W, 34, 20, "#96d7ff")
		parts.append('<widget name="barBack" position="%d,%d" size="%d,%d" backgroundColor="#303850" zPosition="8" />' % (v(x), v(118), v(BAR_W), v(BAR_H)))
		parts.append('<widget name="barFill" position="%d,%d" size="%d,%d" backgroundColor="#ffd23c" zPosition="9" />' % (v(x), v(118), v(4), v(BAR_H)))
		label("scoreCaption", x, 142, 145, 28, 20, "#8088b0")
		label("score", x, 168, 145, 40, 32, "#ffd23c")
		label("highCaption", x + 150, 142, 150, 28, 20, "#8088b0")
		label("high", x + 150, 168, 150, 40, 32, "#ffffff")
		pix("iconLives", x, 224, 26, 24, 8)
		label("lives", x + 34, 216, 110, 40, 30, "#ff8070")
		pix("iconCoins", x + 150, 221, be.COIN, be.COIN, 8)
		label("coins", x + 188, 216, 112, 40, 30, "#ffd23c")
		self.spriteNames += ["iconLives", "iconCoins"]
		label("speed", x, 262, SIDE_W, 30, 20, "#c8cce0")
		label("helpCaption", x, 300, SIDE_W, 34, 24, "#96d7ff")
		label("help", x, 338, SIDE_W, 700 - 338 - keyHeight(self.colorKeys, SIDE_W, 17), 17, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, x, 700, SIDE_W, 17, v, BG))
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Balloon Flight"))

		for name in self.spriteNames:
			self[name] = Pixmap()
		for name in ("maskL", "maskR", "maskT", "maskB", "barBack", "barFill"):
			self[name] = Label("")
		self["message"] = Label("")
		self["title"] = Label(_("Balloon Flight"))
		self["level"] = Label("")
		self["scoreCaption"] = Label(_("Score"))
		self["score"] = Label("")
		self["highCaption"] = Label(_("High score"))
		self["high"] = Label("")
		self["lives"] = Label("")
		self["coins"] = Label("")
		self["speed"] = Label("")
		self["helpCaption"] = Label(_("Controls"))
		self["help"] = Label("\n".join((
			_("OK held down: burner, rise"),
			_("OK up: the balloon sinks"),
			_("DOWN: sink faster"),
			_("LEFT / RIGHT: start level"),
			_("EXIT: back to menu"),
			"",
			_("Collect the coins and keep"),
			_("clear of everything in the way."),
			_("100 coins: an extra balloon."))))
		keyLabels(self, self.colorKeys)

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyHelpOnly, _("Burner (hold down) / start")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"up": (self.keyHelpOnly, _("Burner (hold down)")),
			"down": (self.keyHelpOnly, _("Let hot air out (hold down)")),
			"left": (self.keyHelpOnly, _("Start level down")),
			"right": (self.keyHelpOnly, _("Start level up")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyPause, _("Pause")),
			"green": (self.keySpeed, _("Speed")),
			"yellow": (self.keyNewGame, _("New game")),
		}, -1)

		data = loadSettings()
		self.game = be.Game(highscore=int(data.get("high", 0)), reached=int(data.get("reached", 0)), speed=int(data.get("speed", be.DEFAULT_SPEED)))
		self.paused = False
		self.held = {}             # key -> time of its last event while held down
		self.keysBound = False
		self.pixmaps = {}
		self.drawn = {}
		self.slots = {"t": {}, "k": {}}
		self.lastTick = monotonic()
		self.gameTimer = eTimer()
		self.gameTimer.callback.append(self.tick)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.ballScale))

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
		for name in self.spriteNames:
			self[name].hide()
		self.place("iconLives", "heart", SIDE_X - PF_X, 224 - PF_Y)
		self.place("iconCoins", "coin0", SIDE_X + 150 - PF_X, 221 - PF_Y)
		self.draw()
		eActionMap.getInstance().bindAction("", -0x7FFFFFFF, self.rawKey)
		self.keysBound = True
		self.lastTick = monotonic()
		self.gameTimer.start(TICK_MS, False)

	def gameStop(self):
		self.gameTimer.stop()
		if self.keysBound:
			eActionMap.getInstance().unbindAction("", self.rawKey)
			self.keysBound = False
		self.store()

	def store(self):
		g = self.game
		saveSettings({"high": g.highscore, "reached": g.reached, "speed": g.speed})

	# ---- keys -----------------------------------------------------------
	def keyPause(self):
		if self.game.state in (self.game.PLAY, self.game.DYING, self.game.CLEARED):
			self.paused = not self.paused
			self.held.clear()
			self.lastTick = monotonic()
			self.draw()

	def keySpeed(self):
		self.game.speed = (self.game.speed + 1) % len(be.SPEEDS)
		self.store()
		self.draw()

	def keyNewGame(self):
		self.paused = False
		self.store()
		self.game.to_title()
		self.slots = {"t": {}, "k": {}}
		self.draw()

	def rawKey(self, key, flag):
		# flag: 0 = make, 1 = break, 2 = repeat, 3 = long
		try:
			if not self.execing:
				return 0
			game = self.game
			if key in KEYS_BURN or key == KEY_VENT:
				if flag == 1:
					self.held.pop(key, None)
				elif flag in (0, 2, 3):
					first = flag == 0 and key not in self.held
					self.held[key] = monotonic()
					if first and key in (352, 28):
						if game.state == game.TITLE:
							self.paused = False
							game.new_game()
							self.slots = {"t": {}, "k": {}}
						elif game.state in (game.OVER, game.WON):
							self.store()
							game.to_title()
						elif game.state == game.CLEARED:
							game.skip_clear()
							self.slots = {"t": {}, "k": {}}
						elif self.paused:
							self.keyPause()
				return 1
			if key in (KEY_LEFT, KEY_RIGHT) and game.state == game.TITLE:
				if flag == 0:
					game.choose_level(1 if key == KEY_RIGHT else -1)
					game.reset_flight(game.start_level)
					self.draw()
				return 1
			return 0
		except Exception as err:
			print("[E2games] key error: %s" % err)
			return 0

	# ---- main loop ------------------------------------------------------
	def tick(self):
		try:
			self.runFrame()
		except Exception:
			# never let a game error take the whole GUI down: stop and leave
			import traceback
			traceback.print_exc()
			self.gameStop()
			self.close()

	def runFrame(self):
		now = monotonic()
		dt = min(now - self.lastTick, 0.1)
		self.lastTick = now
		if not self.execing or self.paused:
			return
		for key in list(self.held):
			if now - self.held[key] > LOST_KEY:
				del self.held[key]            # lost "break"
		game = self.game
		game.set_controls(any(k in self.held for k in KEYS_BURN), KEY_VENT in self.held)
		before = (game.state, game.number, game.reached)
		game.update(dt)
		if (game.state, game.number, game.reached) != before:
			if game.number != before[1]:
				self.slots = {"t": {}, "k": {}}
			if game.state in (game.OVER, game.WON, game.CLEARED):
				self.store()
		self.draw()

	# ---- drawing --------------------------------------------------------
	def place(self, name, key, x=None, y=None):
		"""Show picture `key` on a widget at playfield x, y (None hides it)."""
		pos = None if x is None else (self.px(PF_X + x), self.px(PF_Y + y))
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
		if old is None or old[0] != key:
			size = be.SIZES.get(key)
			if size is not None and (old is None or old[0] is None or be.SIZES.get(old[0]) != size):
				widget.instance.resize(eSize(self.px(size[0]), self.px(size[1])))
			widget.instance.setPixmap(self.pic(key))
		if pos is not None and (old is None or old[1] != pos):
			widget.instance.move(ePoint(*pos))
		if old is None or old[0] is None:
			widget.show()

	def setText(self, name, text):
		if self.drawn.get(name) != text:
			self.drawn[name] = text
			self[name].setText(text)

	def assign(self, kind, items, prefix, count):
		"""Keep each visible thing on the same widget while it is on screen."""
		slots = self.slots[kind]
		keys = set(k for k, item in items)
		for k in list(slots):
			if k not in keys:
				del slots[k]
		used = set(slots.values())
		free = [i for i in range(count) if i not in used]
		out = {}
		for k, item in items:
			if k not in slots:
				if not free:
					continue
				slots[k] = free.pop(0)
			out[slots[k]] = item
		for i in range(count):
			if i in out:
				key, x, y = out[i]
				self.place("%s%d" % (prefix, i), key, x, y)
			else:
				self.place("%s%d" % (prefix, i), None)

	def themeName(self, number):
		return {"day": _("Countryside"), "dusk": _("Evening countryside"), "cave": _("Cave"), "hall": _("Factory hall")}[be.LEVELS[number]["theme"]]

	def draw(self):
		game = self.game
		theme = game.theme()
		self.place("bg", theme["bg"], 0, 0)
		offset = -(game.cam % be.STRIP_PERIOD)
		if theme["upper"]:
			self.place("upper", theme["upper"], offset, theme["top"] - 66)
		else:
			self.place("upper", None)
		self.place("lower", theme["lower"], offset, theme["floor"] - 10)
		clouds = list(game.visible_clouds())[:CLOUDS]
		for i in range(CLOUDS):
			if i < len(clouds):
				kind, x, y = clouds[i]
				self.place("c%d" % i, kind, x, y)
			else:
				self.place("c%d" % i, None)
		things = [(t.id, (t.picture(game.clock), sx, t.y)) for t, sx in game.visible_things()]
		self.assign("t", things, "t", THINGS)
		coin = game.coin_picture()
		coins = [((c[0], c[1]), (coin, sx, c[1])) for c, sx in game.visible_coins()]
		self.assign("k", coins, "k", COINS)
		if game.balloon_visible():
			self.place("balloon", game.balloon_picture(), be.BALLOON_X, game.y)
		else:
			self.place("balloon", None)

		# side panel
		self.setText("level", "%s %d: %s" % (_("Level"), game.number + 1, self.themeName(game.number)))
		self.setText("score", str(game.score))
		self.setText("high", str(game.highscore))
		self.setText("lives", str(max(0, game.lives)))
		self.setText("coins", str(game.coins_all))
		self.setText("speed", _("Speed: %s") % (_("slow"), _("normal"), _("fast"))[game.speed])
		fill = max(1, int(round(BAR_W * (game.progress() if game.state != game.TITLE else 0.0))))
		if self.drawn.get("barFill") != fill:
			self.drawn["barFill"] = fill
			self["barFill"].instance.resize(eSize(self.px(fill), self.px(BAR_H)))

		if game.state == game.TITLE:
			msg = _("Balloon Flight") + "\n\n"
			if game.reached > 0:
				msg += _("Start level: %d (LEFT / RIGHT)") % (game.start_level + 1) + "\n"
			msg += _("Press OK to start")
		elif self.paused:
			msg = _("Paused") + "\n" + _("Press RED or OK to continue")
		elif game.state == game.OVER:
			msg = _("GAME OVER")
			if game.new_highscore:
				msg += "\n" + _("New high score!")
			msg += "\n" + _("Press OK")
		elif game.state == game.WON:
			msg = _("You flew through every level!") + "\n" + _("Score: %d") % game.score + "\n" + _("Press OK")
		elif game.state == game.CLEARED:
			msg = _("Level %d cleared!") % (game.number + 1) + "\n" + _("Coins: %d / %d") % (game.got, game.level.coinsTotal())
		elif game.state == game.PLAY and game.banner > 0:
			msg = "%s %d\n%s" % (_("Level"), game.number + 1, self.themeName(game.number))
		else:
			msg = ""
		self.setText("message", msg)
		self.place("panel", "panel" if msg else None, PANEL_LEFT, (be.FIELD_H - PANEL_H) // 2 - 40)
		if msg:
			self["message"].show()
		else:
			self["message"].hide()
