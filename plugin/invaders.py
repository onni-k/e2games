# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Star Defense screen (Enigma2 front end for invaders_engine).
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
from . import invaders_engine as ie

PANEL_X, PANEL_W = 815, 430
TICK_MS = 30
BOOMS = 4
KEY_TIMEOUT = 0.6             # treat a key as released if no repeat arrives
SPEED_FILE = "/etc/enigma2/e2games_invaders.speed"
GAME_SPEEDS = (0.4, 0.55, 0.7, 0.85, 1.0)   # share of full speed; 1.0 is the fastest
SPEED_DEFAULT = 2
SCORE_FILE = "/etc/enigma2/e2games_invaders.score"

# Linux input key codes
KEY_LEFT, KEY_RIGHT = 105, 106
KEYS_FIRE = (352, 28, 103)    # OK, ENTER, UP


def readNumber(path, default=0):
	try:
		with open(path) as f:
			return int(f.read().strip())
	except Exception:
		return default


def writeNumber(path, value):
	try:
		with open(path, "w") as f:
			f.write("%d\n" % value)
	except Exception:
		pass


class E2Invaders(Screen, HelpableScreen):
	def __init__(self, session):
		self.colorKeys = {"green": _("GREEN: game speed"), "yellow": _("YELLOW: new game"), "blue": _("BLUE: pause")}
		scale, res = screenScale()
		self.fieldScale = scale
		self.imgDir = imageFolder("invaders")
		v = self.px
		parts = ['<screen name="E2Invaders" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="#000000">' % (v(1280), v(720)),
			'<ePixmap pixmap="%sfield.png" position="%d,%d" size="%d,%d" zPosition="1" />' % (self.imgDir, v(ie.FIELD_X), v(ie.FIELD_Y), v(ie.FIELD_W), v(ie.FIELD_H))]

		def sprite(name, w, h, z=3):
			parts.append('<widget name="%s" position="0,0" size="%d,%d" zPosition="%d" alphatest="blend" />' % (name, v(w), v(h), z))

		for c in range(ie.COLS):
			for r in range(ie.ROWS):
				sprite("a%d_%d" % (c, r), ie.ALIEN_W, ie.ALIEN_H)
		self.blockNames = []
		G = ie.Invaders()
		for k, (x, y, hp) in sorted(G.blocks.items()):
			name = "b%d" % k
			self.blockNames.append((k, name))
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" zPosition="2" alphatest="blend" />' % (name, v(x), v(y), v(ie.BLOCK_W), v(ie.BLOCK_H)))
		sprite("ship", ie.SHIP_W, ie.SHIP_H, 4)
		sprite("shot", ie.SHOT_W, ie.SHOT_H)
		for i in range(ie.BOMBS_MAX):
			sprite("bomb%d" % i, ie.BOMB_W, ie.BOMB_H)
		sprite("ufo", ie.UFO_W, ie.UFO_H)
		for i in range(BOOMS):
			sprite("boom%d" % i, ie.UFO_W, ie.SHIP_H, 5)

		def label(name, x, y, w, h, size, color, align="left", valign="center", extra="", z=6):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="#000000" transparent="1" zPosition="%d" %s/>' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, z, extra))

		label("popup", 0, 0, ie.UFO_W + 20, 30, 22, "#ffd23c", "center")
		label("title", PANEL_X, 30, PANEL_W, 50, 38, "#ffffff")
		label("game", PANEL_X, 80, PANEL_W, 36, 26, "#96d7ff")
		label("scoreCaption", PANEL_X, 136, 200, 30, 22, "#8088b0")
		label("score", PANEL_X, 164, 200, 52, 42, "#ffd23c")
		label("highCaption", PANEL_X + 210, 136, 220, 30, 22, "#8088b0")
		label("high", PANEL_X + 210, 164, 220, 52, 42, "#ffffff")
		label("waveCaption", PANEL_X, 230, 200, 30, 22, "#8088b0")
		label("wave", PANEL_X, 258, 200, 44, 34, "#ffffff")
		label("livesCaption", PANEL_X + 210, 230, 220, 30, 22, "#8088b0")
		label("lives", PANEL_X + 210, 258, 220, 44, 34, "#ffffff")
		label("speed", PANEL_X, 300, PANEL_W, 28, 20, "#c8cce0")
		label("helpCaption", PANEL_X, 330, PANEL_W, 34, 24, "#96d7ff")
		label("help", PANEL_X, 368, PANEL_W, 700 - 368 - keyHeight(self.colorKeys, PANEL_W, 18), 18, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, PANEL_X, 700, PANEL_W, 18, v))
		label("message", ie.FIELD_X + 120, ie.FIELD_Y + 330, ie.FIELD_W - 240, 150, 30, "#ffffff", "center", "center", 'borderWidth="2" borderColor="#000000" ')
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Star Defense"))

		for c in range(ie.COLS):
			for r in range(ie.ROWS):
				self["a%d_%d" % (c, r)] = Pixmap()
		for k, name in self.blockNames:
			self[name] = Pixmap()
		for name in ["ship", "shot", "ufo"] + ["bomb%d" % i for i in range(ie.BOMBS_MAX)] + ["boom%d" % i for i in range(BOOMS)]:
			self[name] = Pixmap()
		self["popup"] = Label("")
		self["title"] = Label("E2games")
		self["game"] = Label(_("Star Defense"))
		self["scoreCaption"] = Label(_("Score"))
		self["score"] = Label("0")
		self["highCaption"] = Label(_("High score"))
		self["high"] = Label("0")
		self["waveCaption"] = Label(_("Wave"))
		self["wave"] = Label("1")
		self["livesCaption"] = Label(_("Lives"))
		self["lives"] = Label("")
		self["speed"] = Label("")
		self["helpCaption"] = Label(_("Controls"))
		self["help"] = Label("\n".join((
			_("LEFT / RIGHT: move (hold)"),
			_("OK / UP: shoot (hold to keep shooting)"),
			_("EXIT: back to menu"),
			_("HELP: remote control help"),
			"",
			_("Stop the creatures before they land. Hide behind the shields; they wear away from both sides. Hit the saucer for bonus points. An extra life every 1500 points."))))
		keyLabels(self, self.colorKeys)
		self["message"] = Label("")

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyHelpOnly, _("Shoot (hold to keep shooting)")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (self.keyHelpOnly, _("Move left (hold)")),
			"right": (self.keyHelpOnly, _("Move right (hold)")),
			"up": (self.keyHelpOnly, _("Shoot")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"green": (self.keySpeed, _("Game speed")),
			"yellow": (self.keyNewGame, _("New game")),
			"blue": (self.keyPause, _("Pause")),
		}, -1)

		self.game = ie.Invaders(highscore=readNumber(SCORE_FILE))
		self.savedHigh = self.game.highscore
		self.speedIndex = readNumber(SPEED_FILE, SPEED_DEFAULT)
		if not 0 <= self.speedIndex < len(GAME_SPEEDS):
			self.speedIndex = SPEED_DEFAULT
		self.pixmaps = {}
		self.drawn = {}
		self.keysHeld = {}          # key code -> time of the last event
		self.keysBound = False
		self.lastTick = monotonic()
		self.gameTimer = eTimer()
		self.gameTimer.callback.append(self.tick)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def keyHelpOnly(self):
		# keys read directly from the remote (see rawKey) are listed in the
		# HELP screen through this placeholder; the game itself handles them
		pass

	def px(self, x):
		return int(round(x * self.fieldScale))

	def pic(self, name):
		if name not in self.pixmaps:
			self.pixmaps[name] = loadImage(self.imgDir + name + ".png")
		return self.pixmaps[name]

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in ["ship", "shot", "ufo"] + ["bomb%d" % i for i in range(ie.BOMBS_MAX)] + ["boom%d" % i for i in range(BOOMS)]:
			self[name].hide()
		for c in range(ie.COLS):
			for r in range(ie.ROWS):
				self["a%d_%d" % (c, r)].hide()
		for k, name in self.blockNames:
			self[name].hide()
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
		self.storeHighscore()

	def storeHighscore(self):
		if self.game.highscore > self.savedHigh:
			self.savedHigh = self.game.highscore
			writeNumber(SCORE_FILE, self.savedHigh)

	def keyNewGame(self):
		self.storeHighscore()
		self.game.new_game()
		self.draw()

	def keySpeed(self):
		self.speedIndex = (self.speedIndex + 1) % len(GAME_SPEEDS)
		writeNumber(SPEED_FILE, self.speedIndex)
		self.draw()

	def keyPause(self):
		self.game.toggle_pause()
		self.draw()

	# ---- keys -----------------------------------------------------------
	def rawKey(self, key, flag):
		# flag: 0 = make, 1 = break, 2 = repeat, 3 = long
		try:
			if not self.execing:
				return 0
			if key in (KEY_LEFT, KEY_RIGHT) or key in KEYS_FIRE:
				if flag == 1:
					self.keysHeld.pop(key, None)
				else:
					self.keysHeld[key] = monotonic()
					if flag == 0 and key in KEYS_FIRE:
						game = self.game
						if game.state == game.OVER:
							self.keyNewGame()
						elif game.state == game.PAUSE:
							self.keyPause()
						else:
							game.fire()
				self.applyKeys()
				return 1
			return 0
		except Exception as err:
			print("[E2games] key error: %s" % err)
			return 0

	def applyKeys(self):
		held = self.keysHeld
		move = (1 if KEY_RIGHT in held else 0) - (1 if KEY_LEFT in held else 0)
		self.game.set_move(move)

	# ---- main loop ------------------------------------------------------
	def tick(self):
		try:
			now = monotonic()
			dt = min(now - self.lastTick, 0.1)
			self.lastTick = now
			if not self.execing:
				return
			for key in list(self.keysHeld):
				if now - self.keysHeld[key] > KEY_TIMEOUT:
					del self.keysHeld[key]
			self.applyKeys()
			game = self.game
			if any(k in self.keysHeld for k in KEYS_FIRE) and game.state == game.PLAY:
				game.fire()                 # holding OK keeps shooting
			game.update(dt * GAME_SPEEDS[self.speedIndex])
			if game.state == game.OVER:
				self.storeHighscore()
			self.draw()
		except Exception:
			# never let a game error take the whole GUI down: stop and leave
			import traceback
			traceback.print_exc()
			self.gameStop()
			self.close()

	# ---- drawing --------------------------------------------------------
	def sprite(self, name, key, x=None, y=None):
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

	def draw(self):
		game = self.game
		playing = game.state in (game.READY, game.PLAY, game.DEAD, game.PAUSE)
		for c in range(ie.COLS):
			for r in range(ie.ROWS):
				if playing and game.aliens.get((c, r)):
					x, y = game.alien_rect(c, r)[:2]
					self.sprite("a%d_%d" % (c, r), "alien%d_%d" % (ie.KINDS[r], game.frame), x, y)
				else:
					self.sprite("a%d_%d" % (c, r), None)
		for k, name in self.blockNames:
			blk = game.blocks.get(k)
			hp = blk[2] if blk else 0
			self.sprite(name, "block%d" % hp if hp > 0 else None)
		if game.state in (game.READY, game.PLAY, game.PAUSE, game.WAVE):
			self.sprite("ship", "ship", game.ship_x, ie.SHIP_Y)
		else:
			self.sprite("ship", None)
		if game.shot:
			self.sprite("shot", "shot", *game.shot)
		else:
			self.sprite("shot", None)
		for i in range(ie.BOMBS_MAX):
			if i < len(game.bombs):
				self.sprite("bomb%d" % i, "bomb", *game.bombs[i])
			else:
				self.sprite("bomb%d" % i, None)
		ufo = game.ufo
		if ufo and ie.FIELD_X <= ufo[0] <= ie.FIELD_X + ie.FIELD_W - ie.UFO_W:
			self.sprite("ufo", "ufo", ufo[0], ie.UFO_Y)
		else:
			self.sprite("ufo", None)
		booms = game.booms[-BOOMS:]
		for i in range(BOOMS):
			if i < len(booms):
				x, y, kind, left = booms[i]
				self.sprite("boom%d" % i, "boom_" + kind, max(ie.FIELD_X, x), y)
			else:
				self.sprite("boom%d" % i, None)
		if game.popup:
			x, y, text, left = game.popup
			pos = (self.px(x - 10), self.px(y))
			if self.drawn.get("popupPos") != pos:
				self.drawn["popupPos"] = pos
				self["popup"].instance.move(ePoint(*pos))
			self.setText("popup", text)
		else:
			self.setText("popup", "")
		self.setText("speed", _("Speed: %d %%") % int(round(GAME_SPEEDS[self.speedIndex] * 100)) + "  " + _("(GREEN)"))
		self.setText("score", str(game.score))
		self.setText("high", str(game.highscore))
		self.setText("wave", str(game.wave))
		self.setText("lives", str(game.lives))
		if game.state == game.READY:
			msg = _("Press OK to start")
		elif game.state == game.WAVE:
			msg = _("Wave cleared!")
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
