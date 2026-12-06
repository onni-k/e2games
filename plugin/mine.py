# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Diamond Mine screen (Enigma2 front end for mine_engine).
from time import time
try:
	from time import monotonic
except ImportError:
	monotonic = time

from enigma import eActionMap, eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen
from Tools.Directories import resolveFilename, SCOPE_PLUGINS

from . import _
from .screenscale import screenScale
from .imageload import attachSkinImages, loadImage, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import mine_engine as me

T = 48                        # tile size on a 1280x720 screen
VIEW_COLS, VIEW_ROWS = 13, 13   # square view, odd so the player sits in the middle
VIEW_X, VIEW_Y = 40, 48
PANEL_X = 710                 # information and key help on the right
TICK_MS = 40
KEY_TIMEOUT = 0.6             # treat a key as released if no repeat arrives
WALK_DELAY = 0.35             # a press moves one cell; holding longer than this keeps walking
REPEAT_GAP = 0.3              # longest pause between the remote's repeat messages
PROGRESS_FILE = "/etc/enigma2/e2games_mine.progress"
SCORE_FILE = "/etc/enigma2/e2games_mine.score"

# Linux input key codes
KEY_DIRS = {103: me.UP, 108: me.DOWN, 105: me.LEFT, 106: me.RIGHT}
KEYS_OK = (352, 28)

TILE_KEYS = {me.DIRT: "dirt", me.WALL: "wall", me.STEEL: "steel", me.ROCK: "rock"}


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


class E2Mine(Screen, HelpableScreen):
	def __init__(self, session):
		self.colorKeys = {"red": _("RED: give up the cave (costs a life)"), "yellow": _("YELLOW: choose a cave"), "blue": _("BLUE: pause")}
		scale, res = screenScale()
		self.tileScale = scale
		self.imgDir = resolveFilename(SCOPE_PLUGINS, "Extensions/E2games/images/%s/mine/" % res)
		v = self.px
		parts = ['<screen name="E2Mine" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="#000000">' % (v(1280), v(720))]
		for r in range(VIEW_ROWS):
			for c in range(VIEW_COLS):
				parts.append('<widget name="v%d_%d" position="%d,%d" size="%d,%d" zPosition="2" />' % (
					r, c, v(VIEW_X + c * T), v(VIEW_Y + r * T), v(T), v(T)))

		def label(name, x, y, w, h, size, color, align="left", extra=""):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="center" foregroundColor="%s" backgroundColor="#000000" transparent="1" zPosition="4" %s/>' % (
				name, v(x), v(y), v(w), v(h), v(size), align, color, extra))

		x = PANEL_X
		label("title", x, 40, 530, 50, 38, "#ffffff")
		label("cave", x, 92, 530, 36, 26, "#96d7ff")
		parts.append('<ePixmap pixmap="%sgem0.png" position="%d,%d" size="%d,%d" zPosition="3" />' % (
			self.imgDir, v(x), v(146), v(T), v(T)))
		label("gems", x + 58, 148, 200, 44, 32, "#ffd23c")
		label("time", x + 280, 148, 250, 44, 32, "#ffffff")
		label("score", x, 204, 270, 44, 32, "#ffffff")
		label("lives", x + 280, 204, 250, 44, 32, "#ff8070")
		label("helpCaption", x, 280, 530, 36, 26, "#96d7ff")
		parts.append('<widget name="help" position="%d,%d" size="%d,%d" font="Regular;%d" halign="left" valign="top" foregroundColor="#c8cce0" backgroundColor="#000000" transparent="1" zPosition="4" />' % (
			v(x), v(326), v(530), v(370 - keyHeight(self.colorKeys, 530, 19)), v(19)))
		parts.append(keySkin(self.colorKeys, x, 696, 530, 19, v))
		parts.append('<widget name="message" position="%d,%d" size="%d,%d" font="Regular;%d" halign="center" valign="center" foregroundColor="#ffffff" backgroundColor="#000000" transparent="0" zPosition="6" />' % (
			v(VIEW_X + 32), v(VIEW_Y + 162), v(VIEW_COLS * T - 64), v(300), v(28)))
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Diamond Mine"))

		for r in range(VIEW_ROWS):
			for c in range(VIEW_COLS):
				self["v%d_%d" % (r, c)] = Pixmap()
		self["title"] = Label(_("Diamond Mine"))
		self["cave"] = Label("")
		self["gems"] = Label("")
		self["time"] = Label("")
		self["score"] = Label("")
		self["lives"] = Label("")
		self["helpCaption"] = Label(_("Controls"))
		self["help"] = Label("\n".join((
			_("Arrows: move (hold to keep walking)"),
			_("OK + arrow: dig or collect without moving"),
			_("EXIT: back to menu"),
			_("HELP: remote control help"),
			"",
			_("Collect enough gems to open the exit, then get out before the time runs out. Falling rocks and gems are dangerous. Fireflies and butterflies explode when they touch you; butterflies turn into gems."))))
		keyLabels(self, self.colorKeys)
		self["message"] = Label("")

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyHelpOnly, _("Start the cave / hold with an arrow to dig without moving")),
			"cancel": (self.keyExit, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (self.keyHelpOnly, _("Move left (choose cave)")),
			"right": (self.keyHelpOnly, _("Move right (choose cave)")),
			"up": (self.keyHelpOnly, _("Move up")),
			"down": (self.keyHelpOnly, _("Move down")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyRestart, _("Give up the cave (costs a life)")),
			"yellow": (self.keyChooseCave, _("Choose a cave / new game")),
			"blue": (self.keyPause, _("Pause")),
		}, -1)

		self.mine = me.Mine()
		self.mine.unlocked = max(1, min(len(me.CAVES), readNumber(PROGRESS_FILE, 1)))
		self.bestScore = readNumber(SCORE_FILE)
		self.choice = self.mine.unlocked - 1
		self.paused = False
		self.pixmaps = {}
		self.drawn = {}
		self.viewR = 0
		self.viewC = 0
		self.dirKeys = []          # held direction keys, newest last
		self.pressTimes = {}       # direction key -> time it was pressed
		self.keyTimes = {}         # key code -> time of the last event
		self.keysBound = False
		self.lastTick = monotonic()
		self.gameTimer = eTimer()
		self.gameTimer.callback.append(self.tick)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.tileScale))

	def keyHelpOnly(self):
		# keys read directly from the remote (see rawKey) are listed in the
		# HELP screen through this placeholder; the game itself handles them
		pass

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in ("dirt", "wall", "steel", "rock", "gem0", "gem1", "exit0", "exit1", "exit2",
				"playerR0", "playerR1", "playerL0", "playerL1", "firefly0", "firefly1",
				"butterfly0", "butterfly1", "boom0", "boom1", "boom2"):
			self.pixmaps[name] = loadImage(self.imgDir + name + ".png")
		for r in range(VIEW_ROWS):
			for c in range(VIEW_COLS):
				self["v%d_%d" % (r, c)].hide()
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
		self.storeProgress()

	def storeProgress(self):
		if self.mine.unlocked > readNumber(PROGRESS_FILE, 1):
			writeNumber(PROGRESS_FILE, self.mine.unlocked)
		if self.mine.score > self.bestScore:
			self.bestScore = self.mine.score
			writeNumber(SCORE_FILE, self.bestScore)

	# ---- keys -----------------------------------------------------------
	def keyExit(self):
		self.close()

	def keyRestart(self):
		self.mine.restart_cave()

	def keyPause(self):
		if self.mine.state == self.mine.PLAY:
			self.paused = not self.paused
			self.draw()

	def keyChooseCave(self):
		self.storeProgress()
		self.paused = False
		self.choice = min(self.mine.cave, self.mine.unlocked - 1) if self.mine.state != self.mine.SELECT else self.choice
		self.mine.state = self.mine.SELECT
		self.draw()

	def rawKey(self, key, flag):
		# flag: 0 = make, 1 = break, 2 = repeat, 3 = long
		try:
			if not self.execing:
				return 0
			mine = self.mine
			now = monotonic()
			if key in KEY_DIRS:
				if mine.state == mine.SELECT:
					if flag in (0, 2) and key in (105, 106):
						step = -1 if key == 105 else 1
						self.choice = (self.choice + step) % mine.unlocked
						self.draw()
					return 1
				# A press moves exactly one cell. Walking on only starts when the
				# key is still held (the remote keeps repeating) after WALK_DELAY.
				if flag == 1:
					if key in self.dirKeys:
						self.dirKeys.remove(key)
					self.keyTimes.pop(key, None)
					self.pressTimes.pop(key, None)
				else:
					self.keyTimes[key] = now
					if key not in self.dirKeys:
						self.dirKeys.append(key)
						self.pressTimes[key] = now
						mine.queued = KEY_DIRS[key]
				self.applyDirection()
				return 1
			if key in KEYS_OK:
				if flag == 0:
					if mine.state == mine.SELECT:
						self.storeProgress()
						mine.new_game(self.choice)
						self.paused = False
					elif mine.state in (mine.OVER, mine.DONE):
						self.keyChooseCave()
				if flag == 1:
					self.keyTimes.pop("ok", None)
					mine.snap = False
				elif mine.state == mine.PLAY:
					self.keyTimes["ok"] = now
					mine.snap = True
				return 1
			return 0
		except Exception as err:
			print("[E2games] key error: %s" % err)
			return 0

	def applyDirection(self):
		held = None
		if self.dirKeys:
			key = self.dirKeys[-1]
			now = monotonic()
			pressed = self.pressTimes.get(key, now)
			last = self.keyTimes.get(key, pressed)
			# walk only while the remote keeps sending repeats for a held key
			if now - pressed >= WALK_DELAY and last > pressed and now - last <= REPEAT_GAP:
				held = KEY_DIRS[key]
		self.mine.move_dir = held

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
		dt = min(now - self.lastTick, 0.2)
		self.lastTick = now
		if not self.execing or self.paused:
			return
		for key in list(self.keyTimes):
			if now - self.keyTimes[key] > KEY_TIMEOUT:
				del self.keyTimes[key]
				if key == "ok":
					self.mine.snap = False
				elif key in self.dirKeys:
					self.dirKeys.remove(key)
					self.pressTimes.pop(key, None)
		self.applyDirection()
		mine = self.mine
		before = mine.state
		mine.update(dt)
		if mine.state != before and mine.state in (mine.OVER, mine.DONE, mine.WON):
			self.storeProgress()
		self.draw()

	# ---- drawing --------------------------------------------------------
	def tileKey(self, r, c):
		mine = self.mine
		if not (0 <= r < me.HEIGHT and 0 <= c < me.WIDTH):
			return None           # outside the cave: black
		cell = mine.rows[r][c]
		blink = (mine.steps // 2) % 2
		if cell == me.EMPTY:
			return None
		if cell in TILE_KEYS:
			return TILE_KEYS[cell]
		if cell == me.GEM:
			# each gem sparkles at its own moment
			return "gem1" if (mine.steps + r * 7 + c * 3) % 12 == 0 else "gem0"
		if cell == me.EXIT:
			return "exit%d" % (1 + blink) if mine.exit_open else "exit0"
		if cell == me.PLAYER:
			side = "L" if mine.player_dir == me.LEFT else "R"
			walking = mine.move_dir is not None and mine.state == mine.PLAY
			return "player%s%d" % (side, blink if walking else 0)
		if cell == me.FIREFLY:
			return "firefly%d" % (mine.steps % 2)
		if cell == me.BUTTERFLY:
			return "butterfly%d" % (mine.steps % 2)
		if cell == me.BOOM:
			return "boom%d" % mine.boom_step(r, c)
		return None

	def followPlayer(self):
		# the player stays in the middle of the view and the cave moves around him
		pr, pc = self.mine.player
		self.viewR = pr - VIEW_ROWS // 2
		self.viewC = pc - VIEW_COLS // 2

	def setText(self, name, text):
		if self.drawn.get(name) != text:
			self.drawn[name] = text
			self[name].setText(text)

	def draw(self):
		mine = self.mine
		selecting = mine.state == mine.SELECT
		if not selecting and mine.rows:
			self.followPlayer()
		for r in range(VIEW_ROWS):
			for c in range(VIEW_COLS):
				key = None if selecting or not mine.rows else self.tileKey(self.viewR + r, self.viewC + c)
				name = "v%d_%d" % (r, c)
				old = self.drawn.get(name)
				if old == key:
					continue
				self.drawn[name] = key
				widget = self[name]
				if key is None:
					widget.hide()
				else:
					widget.instance.setPixmap(self.pixmaps[key])
					if old is None:
						widget.show()
		count = len(me.CAVES)
		if selecting:
			self.setText("gems", "")
			self.setText("time", "")
			self.setText("score", "%s %d" % (_("Best"), self.bestScore) if self.bestScore else "")
			self.setText("cave", "%s %d / %d" % (_("Cave"), self.choice + 1, count))
			self.setText("lives", "")
		else:
			self.setText("cave", "%s %d/%d" % (_("Cave"), mine.cave + 1, count))
			self.setText("gems", "%d/%d" % (mine.collected, mine.quota))
			self.setText("time", "%d s" % int(mine.time_left + 0.99))
			self.setText("score", "%s %d" % (_("Score"), mine.score))
			self.setText("lives", u"♥ %d" % max(0, mine.lives))
		if selecting:
			msg = "%s\n\n%s %d / %d\n\n%s\n%s" % (_("Diamond Mine"), _("Cave"), self.choice + 1, count,
				_("LEFT / RIGHT: choose a cave"), _("OK: start"))
		elif self.paused:
			msg = _("Paused") + "\n" + _("Press BLUE to continue")
		elif mine.state == mine.WON:
			msg = _("Cave cleared!")
		elif mine.state == mine.DYING:
			msg = _("Out of time!") if mine.time_left <= 0.0 else ""
		elif mine.state == mine.OVER:
			msg = _("GAME OVER") + "\n" + _("Score") + " %d\n" % mine.score + _("Press OK to choose a cave")
		elif mine.state == mine.DONE:
			msg = _("All caves cleared!") + "\n" + _("Score") + " %d\n" % mine.score + _("Press OK to choose a cave")
		else:
			msg = ""
		if self.drawn.get("message") != msg:
			self.drawn["message"] = msg
			self["message"].setText(msg)
			if msg:
				self["message"].show()
			else:
				self["message"].hide()
