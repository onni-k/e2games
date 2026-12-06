# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - LCD Runner screen (Enigma2 front end for runner_engine).
import json
import os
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
from Tools.Directories import resolveFilename, SCOPE_PLUGINS

from . import _
from .screenscale import screenScale
from .imageload import attachSkinImages, loadImage, prepareSkin
from . import runner_engine as re_
from .keyhelp import keyHeight, keyLabels, keySkin

# layout: the same numbers as tools/make_runner.py
PANEL_X, PANEL_Y, PANEL_W, PANEL_H = 30, 40, 900, 640
COL_W = 110
COL_X0 = PANEL_X + 10
LEVEL_TOP = (600, 450, 300, 150)
PLAT_W, PLAT_H = 100, 22
PLAYER_W, PLAYER_H = 80, 104
ENEMY_W, ENEMY_H = 70, 56
SIDE_X = 960
TICK_MS = 40
WALK_DELAY = 0.3              # holding LEFT / RIGHT keeps walking after this
BUFFER_TIME = 0.25            # a key pressed during a move is done right after it
SCORE_FILE = "/etc/enigma2/e2games_runner.score"
SAVE_FILE = "/etc/enigma2/e2games_runner.json"

# Linux input key codes
KEY_LEFT, KEY_RIGHT, KEY_UP = 105, 106, 103
KEYS_JUMP = (352, 28)         # OK, ENTER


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


def colX(c):
	return COL_X0 + c * COL_W


def levelTop(level):
	"""Platform top for a level; fractions are in between (jumps and falls)."""
	return LEVEL_TOP[0] - (LEVEL_TOP[0] - LEVEL_TOP[1]) * level


class E2Runner(Screen, HelpableScreen):
	def __init__(self, session):
		self.colorKeys = {"yellow": _("YELLOW: new game"), "blue": _("BLUE: pause")}
		scale, res = screenScale()
		self.lcdScale = scale
		self.imgDir = resolveFilename(SCOPE_PLUGINS, "Extensions/E2games/images/%s/runner/" % res)
		v = self.px
		img = self.imgDir
		parts = ['<screen name="E2Runner" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="#000000">' % (v(1280), v(720))]
		parts.append('<ePixmap pixmap="%spanel.png" position="%d,%d" size="%d,%d" zPosition="1" alphatest="blend" />' % (
			img, v(PANEL_X), v(PANEL_Y), v(PANEL_W), v(PANEL_H)))

		def sprite(name, x, y, w, h, z=3):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" zPosition="%d" alphatest="blend" />' % (
				name, v(x), v(y), v(w), v(h), z))

		self.spriteNames = []
		for c in range(re_.VIEW):
			for l in range(re_.LEVELS):
				top = LEVEL_TOP[l]
				for name, x, y, w, h in (
						("p%d_%d" % (c, l), colX(c) + (COL_W - PLAT_W) // 2, top - 36, PLAT_W, PLAT_H + 36),
						("f%d_%d" % (c, l), colX(c) + (COL_W - ENEMY_W) // 2, top - 82, ENEMY_W, 82),
						("s%d_%d" % (c, l), colX(c) + (COL_W - ENEMY_W - 10) // 2, top - 72, ENEMY_W + 10, ENEMY_H),
						("h%d_%d" % (c, l), colX(c) + (COL_W - ENEMY_W) // 2, top - 84, ENEMY_W, ENEMY_H)):
					sprite(name, x, y, w, h)
					self.spriteNames.append(name)
			sprite("cloud%d" % c, colX(c) + (COL_W - 90) // 2, LEVEL_TOP[3] - 100, 90, 70)
			self.spriteNames.append("cloud%d" % c)
		sprite("flag", 0, 0, 90, 116, 4)
		sprite("item", 0, 0, 50, 50, 5)
		sprite("player", 0, 0, PLAYER_W, PLAYER_H, 6)
		self.spriteNames += ["flag", "item", "player"]

		def label(name, x, y, w, h, size, color, align="left", valign="center"):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="#000000" transparent="1" zPosition="4" />' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color))

		x = SIDE_X
		label("title", x, 36, 300, 46, 34, "#ffffff")
		label("world", x, 84, 300, 34, 24, "#96d7ff")
		label("scoreCaption", x, 130, 145, 28, 20, "#8088b0")
		label("score", x, 156, 145, 40, 32, "#ffd23c")
		label("highCaption", x + 150, 130, 150, 28, 20, "#8088b0")
		label("high", x + 150, 156, 150, 40, 32, "#ffffff")
		label("lives", x, 206, 145, 40, 32, "#ff8070")
		label("status", x + 150, 206, 150, 40, 26, "#ffffff")
		label("helpCaption", x, 262, 300, 34, 24, "#96d7ff")
		label("help", x, 300, 300, 400 - keyHeight(self.colorKeys, 300, 18), 18, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, x, 700, 300, 18, v))
		parts.append('<widget name="message" position="%d,%d" size="%d,%d" font="Regular;%d" halign="center" valign="center" foregroundColor="#ffffff" backgroundColor="#000000" transparent="0" zPosition="8" />' % (
			v(PANEL_X + 160), v(PANEL_Y + 190), v(PANEL_W - 320), v(220), v(30)))
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("LCD Runner"))

		for name in self.spriteNames:
			self[name] = Pixmap()
		self["title"] = Label(_("LCD Runner"))
		self["world"] = Label("")
		self["scoreCaption"] = Label(_("Score"))
		self["score"] = Label("")
		self["highCaption"] = Label(_("High score"))
		self["high"] = Label("")
		self["lives"] = Label("")
		self["status"] = Label("")
		self["helpCaption"] = Label(_("Controls"))
		self["help"] = Label("\n".join((
			_("LEFT / RIGHT: walk"),
			_("OK: jump forward"),
			_("UP: jump up and hit the block above"),
			_("EXIT: back to menu"),
			_("HELP: remote control help"),
			"",
			_("Run to the flag at the end of each world. Jump over gaps and flying shells, wait for the flames to go out and ride the lifts. Hit blocks from below for a star or an extra life."),
			"",
			_("The game is saved when you leave and continues next time."))))
		keyLabels(self, self.colorKeys)
		self["message"] = Label("")

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyHelpOnly, _("Jump forward / start")),
			"cancel": (self.keyExit, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (self.keyHelpOnly, _("Walk left")),
			"right": (self.keyHelpOnly, _("Walk right")),
			"up": (self.keyHelpOnly, _("Jump up and hit the block above")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"yellow": (self.keyNewGame, _("New game")),
			"blue": (self.keyPause, _("Pause")),
		}, -1)

		self.game = re_.Runner(highscore=readNumber(SCORE_FILE))
		self.savedHigh = self.game.highscore
		self.paused = False
		self.resuming = False      # a saved game waits for OK
		self.pixmaps = {}
		self.drawn = {}
		self.walkKeys = {}         # key -> [time pressed, time of last event]
		self.pending = None        # (action, time) pressed while a move was running
		self.keysBound = False
		self.lastTick = monotonic()
		self.gameTimer = eTimer()
		self.gameTimer.callback.append(self.tick)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.lcdScale))

	def keyHelpOnly(self):
		# keys read directly from the remote (see rawKey) are listed in the
		# HELP screen through this placeholder; the game itself handles them
		pass

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		names = ["plat_plain", "plat_block", "plat_used", "plat_lift", "flame0", "flame1", "shell",
			"hammer0", "hammer1", "cloud", "flag", "star", "heart"]
		for side in "RL":
			for pose in ("stand", "run", "jump", "fall"):
				names.append("player_%s%s" % (pose, side))
		for name in names:
			self.pixmaps[name] = loadImage(self.imgDir + name + ".png")
		for name in self.spriteNames:
			self[name].hide()
		self.loadGame()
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
		self.saveGame()

	def loadGame(self):
		try:
			with open(SAVE_FILE) as f:
				self.game.from_dict(json.load(f))
			self.paused = True
			self.resuming = True
		except Exception:
			pass

	def saveGame(self):
		try:
			data = self.game.to_dict()
			if data is None:
				if os.path.exists(SAVE_FILE):
					os.remove(SAVE_FILE)
			else:
				with open(SAVE_FILE, "w") as f:
					json.dump(data, f)
		except Exception as err:
			print("[E2games] runner save error: %s" % err)

	def storeHighscore(self):
		if self.game.highscore > self.savedHigh:
			self.savedHigh = self.game.highscore
			writeNumber(SCORE_FILE, self.savedHigh)

	# ---- keys -----------------------------------------------------------
	def keyExit(self):
		self.close()

	def keyNewGame(self):
		self.storeHighscore()
		self.paused = False
		self.resuming = False
		self.game.new_game()
		self.draw()

	def keyPause(self):
		if self.game.state == self.game.PLAY:
			self.paused = not self.paused
			self.resuming = False
			self.lastTick = monotonic()
			self.draw()

	def doAction(self, action):
		game = self.game
		if action == "left":
			return game.walk(-1)
		if action == "right":
			return game.walk(1)
		if action == "jump":
			return game.jump()
		return game.punch()

	def request(self, action):
		if self.paused:
			return
		if not self.doAction(action) and self.game.state == self.game.PLAY:
			self.pending = (action, monotonic())

	def rawKey(self, key, flag):
		# flag: 0 = make, 1 = break, 2 = repeat, 3 = long
		try:
			if not self.execing:
				return 0
			game = self.game
			now = monotonic()
			if key in (KEY_LEFT, KEY_RIGHT):
				action = "left" if key == KEY_LEFT else "right"
				if flag == 1:
					self.walkKeys.pop(key, None)
				elif flag == 0 and key not in self.walkKeys:
					self.walkKeys[key] = [now, now]
					self.request(action)
				elif key in self.walkKeys:
					# held down: keep walking while the remote repeats the key
					pressed = self.walkKeys[key][0]
					self.walkKeys[key][1] = now
					if now - pressed >= WALK_DELAY and not game.busy() and not self.paused:
						self.doAction(action)
				return 1
			if key in KEYS_JUMP or key == KEY_UP:
				if flag == 0:
					if self.resuming:
						if key in KEYS_JUMP:
							self.keyPause()        # continue the saved game
					elif game.state in (game.TITLE, game.OVER):
						if key in KEYS_JUMP:
							self.keyNewGame()
					else:
						self.request("jump" if key in KEYS_JUMP else "punch")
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
		for key in list(self.walkKeys):
			if now - self.walkKeys[key][1] > 0.6:
				del self.walkKeys[key]            # lost "break"
		game = self.game
		if self.pending is not None:
			action, when = self.pending
			if now - when > BUFFER_TIME or game.state != game.PLAY:
				self.pending = None
			elif not game.busy() and self.doAction(action):
				self.pending = None
		before = game.state
		game.update(dt)
		if game.state != before and game.state in (game.OVER, game.CLEARED):
			self.storeHighscore()
		self.draw()

	# ---- drawing --------------------------------------------------------
	def showSprite(self, name, key, x=None, y=None):
		"""Show pixmap `key` on a widget (None hides it); x, y move it."""
		state = (key, x, y)
		old = self.drawn.get(name)
		if old == state:
			return
		self.drawn[name] = state
		widget = self[name]
		if key is None:
			widget.hide()
			return
		if x is not None and (old is None or old[1:] != (x, y)):
			widget.instance.move(ePoint(self.px(x), self.px(y)))
		if old is None or old[0] != key:
			widget.instance.setPixmap(self.pixmaps[key])
		if old is None or old[0] is None:
			widget.show()

	def setText(self, name, text):
		if self.drawn.get(name) != text:
			self.drawn[name] = text
			self[name].setText(text)

	def draw(self):
		game = self.game
		playing = game.state in (game.PLAY, game.DYING, game.CLEARED)
		left = game.view_col()
		blink = int(game.clock * 5) % 2
		for c in range(re_.VIEW):
			wc = left + c
			inside = playing and wc < len(game.cols)
			col = game.cols[wc] if inside else None
			for l in range(re_.LEVELS):
				plat = None
				if inside and game.plat(wc, l):
					if col.lift is not None and l not in col.plats:
						plat = "plat_lift"
					elif l in col.items:
						plat = "plat_used" if l in col.used else "plat_block"
					else:
						plat = "plat_plain"
				self.showSprite("p%d_%d" % (c, l), plat)
				flame = None
				if inside and col.flame == l and game.flame_on(wc):
					flame = "flame%d" % blink
				self.showSprite("f%d_%d" % (c, l), flame)
				self.showSprite("s%d_%d" % (c, l), "shell" if playing and any(b[0] == wc and b[1] == l for b in game.bullets) else None)
				self.showSprite("h%d_%d" % (c, l), "hammer%d" % blink if playing and any(h[0] == wc and h[1] == l for h in game.hammers) else None)
			cloud = playing and game.cloud is not None and int(round(game.cloud)) == wc
			self.showSprite("cloud%d" % c, "cloud" if cloud else None)
		# goal flag
		goal = len(game.cols) - 1
		if playing and left <= goal < left + re_.VIEW:
			lvl = max([l for l in range(re_.LEVELS) if game.plat(goal, l)] or [0])
			self.showSprite("flag", "flag", colX(goal - left) + 10, LEVEL_TOP[lvl] - 116)
		else:
			self.showSprite("flag", None)
		# the player
		pc, pl = game.draw_position()
		visible = playing and pl > -0.6 and left <= pc < left + re_.VIEW
		if game.state == game.DYING or (game.star > 0.0 and game.star < 2.0):
			visible = visible and blink == 0
		if game.star >= 2.0:
			visible = visible and int(game.clock * 10) % 3 != 0
		if visible:
			side = "R" if game.facing > 0 else "L"
			kind = game.action[0] if game.action else None
			pose = {"walk": "run", "jump": "jump", "punch": "jump", "fall": "fall"}.get(kind, "stand")
			x = colX(0) + (pc - left) * COL_W + (COL_W - PLAYER_W) / 2.0
			y = levelTop(pl) - PLAYER_H
			self.showSprite("player", "player_%s%s" % (pose, side), int(round(x)), int(round(y)))
		else:
			self.showSprite("player", None)
		# a found item rises from the block for a moment
		if playing and game.note in ("star", "life") and game.note_time > 1.2:
			x = colX(game.col - left) + (COL_W - 50) // 2
			y = LEVEL_TOP[min(re_.LEVELS - 1, game.lvl + 1)] - 60
			self.showSprite("item", "star" if game.note == "star" else "heart", x, y)
		else:
			self.showSprite("item", None)

		spec = re_.WORLD_SPECS[game.world]
		if game.state == game.TITLE:
			self.setText("world", "")
		else:
			self.setText("world", "%s %d  %s %d" % (_("World"), game.world + 1, _("Round"), game.loop + 1))
		self.setText("score", str(game.score))
		self.setText("high", str(game.highscore))
		self.setText("lives", u"♥ %d" % max(0, game.lives) if game.state != game.TITLE else "")
		if game.state == game.TITLE:
			status = ""
		elif spec["mode"] == "timer":
			status = "%d s" % int(game.time_left + 0.99)
		else:
			status = "%d m" % max(0, len(game.cols) - 1 - game.col)
		if game.star > 0.0:
			status += u"  ★"
		self.setText("status", status)

		if game.state == game.TITLE:
			msg = _("LCD Runner") + "\n\n" + _("Press OK to start")
		elif self.resuming:
			msg = "%s %d  %s %d" % (_("World"), game.world + 1, _("Round"), game.loop + 1) + "\n\n" + _("Press OK to continue")
		elif self.paused:
			msg = _("Paused") + "\n" + _("Press BLUE to continue")
		elif game.state == game.OVER:
			msg = _("GAME OVER")
			if game.new_highscore:
				msg += "\n" + _("New high score!")
			msg += "\n" + _("Press OK for a new game")
		elif game.state == game.CLEARED:
			msg = _("World cleared!")
		elif game.state == game.PLAY and game.clock < 1.5:
			msg = "%s %d" % (_("World"), game.world + 1) + ("" if spec["mode"] == "scroll" else "\n" + _("Beat the clock!"))
		else:
			msg = ""
		if self.drawn.get("message") != msg:
			self.drawn["message"] = msg
			self["message"].setText(msg)
			if msg:
				self["message"].show()
			else:
				self["message"].hide()
