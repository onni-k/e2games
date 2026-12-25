# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Little Wanderers screen (Enigma2 front end for wanderers_engine).
from time import monotonic

from enigma import eActionMap, ePoint, eSize, eTimer, gRGB

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .registry import gameName
from .drawing import Drawing
from .glide import LOST_KEY
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import wanderers_engine as we
from . import gamesave
from .storage import loadSettings, saveSettings

PF_X, PF_Y = 30, 40           # the playfield on a 1280x720 screen
FIELD_W, FIELD_H = we.COLS * we.CELL, we.ROWS * we.CELL
SIDE_X, SIDE_W = 950, 310
BG = "#0a0e1c"
TICK_MS = 40
SPRITES = 40                  # wanderers drawn at once
BOMBS = 10
PATCHES = 260                 # holes and bricks drawn over the level picture
PANEL_W, PANEL_H = 520, 240
POINTER = 32
SPEED, SPEED_FAST = 150.0, 330.0   # pointer, pixels a second
NUDGE = 6                     # one press of an arrow moves the pointer this far
HOLD = 0.25                   # held this long, the pointer starts to glide
FAST = 3                      # fast forward
HOLE, BRICK = 0x000000, 0xc8a064
SAVE_FILE = "/etc/enigma2/e2games_wanderers.json"

KEY_OK = (352, 28)
KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT = 103, 108, 105, 106
KEY_NUMBERS = {2: 0, 3: 1, 4: 2, 5: 3, 6: 4, 7: 5, 8: 6, 9: 7}   # 1 ... 8
KEY_NEXT = (403, 407)         # channel -, next: down the list of jobs
KEY_PREV = (402, 412)         # channel +, previous: up the list


def levelName(number):
	return (_("Dig down"), _("Mind the gap"), _("A wall in the way"), _("Up and over"), _("Down the hill"), _("Stop right there"),
		_("Steel and bricks"), _("Bomb the ledge"), _("Through and down"), _("The long way home"), _("Steel steps"), _("All together"))[number]


def skillName(skill):
	return {"climber": _("Climber"), "floater": _("Floater"), "bomber": _("Bomber"), "blocker": _("Blocker"),
		"builder": _("Builder"), "basher": _("Basher"), "miner": _("Miner"), "digger": _("Digger")}[skill]


def clock(seconds):
	seconds = max(0, int(seconds))
	return "%d:%02d" % (seconds // 60, seconds % 60)


class E2Wanderers(Drawing, Screen, HelpableScreen):
	ORIGIN = (PF_X, PF_Y)         # place() uses places in the playfield

	def __init__(self, session):
		self.colorKeys = {"red": _("RED: pause"), "green": _("GREEN: fast forward"), "yellow": _("YELLOW: start the level again"),
			"blue": _("BLUE: blow them all up (press twice)")}
		scale, res = screenScale()
		self.wScale = scale
		self.imgDir = imageFolder("wanderers")
		v = self.px
		parts = ['<screen name="E2Wanderers" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), BG)]

		def pix(name, x, y, w, h, z):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" zPosition="%d" alphatest="blend" />' % (name, v(x), v(y), v(w), v(h), z))

		def label(name, x, y, w, h, size, color, align="left", valign="center", z=8, bg=BG, transparent=True):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" %szPosition="%d" />' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, bg, 'transparent="1" ' if transparent else "", z))

		parts.append('<widget name="bg" position="%d,%d" size="%d,%d" zPosition="1" />' % (v(PF_X), v(PF_Y), v(FIELD_W), v(FIELD_H)))
		self.patchNames = []
		for i in range(PATCHES):
			name = "p%d" % i
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" backgroundColor="#000000" zPosition="2" />' % (name, v(PF_X), v(PF_Y), v(4), v(4)))
			self.patchNames.append(name)
		self.spriteNames = []
		for i in range(SPRITES):
			pix("w%d" % i, PF_X, PF_Y, we.SPRITE_W, we.SPRITE_H, 4)
			self.spriteNames.append("w%d" % i)
		self.bombNames = []
		for i in range(BOMBS):
			label("b%d" % i, PF_X, PF_Y, 16, 18, 16, "#ffd23c", "center", z=6)
			self.bombNames.append("b%d" % i)
		pix("pointer", PF_X, PF_Y, POINTER, POINTER, 7)
		px0 = PF_X + (FIELD_W - PANEL_W) // 2
		py0 = PF_Y + 140
		pix("panel", px0, py0, PANEL_W, PANEL_H, 9)
		label("message", px0 + 20, py0 + 16, PANEL_W - 40, PANEL_H - 32, 26, "#ffffff", "center", z=10)

		x = SIDE_X
		label("title", x, 26, SIDE_W, 40, 26, "#ffffff")
		label("level", x, 66, SIDE_W, 30, 18, "#96d7ff")
		label("stats", x, 98, SIDE_W, 74, 18, "#e0e4f0", valign="top")
		label("skillMark", x - 4, 180, SIDE_W + 4, 44, 18, "#ffffff", transparent=False, bg="#2c3a66", z=2)
		self.skillRows = []
		for i, skill in enumerate(we.SKILLS):
			y = 180 + i * 46
			pix("icon%d" % i, x + 2, y + 2, 40, 40, 4)
			label("skill%d" % i, x + 50, y, 210, 44, 18, "#e0e4f0", z=4)
			label("count%d" % i, x + 250, y, 54, 44, 22, "#ffd23c", "right", z=4)
			self.skillRows.append(skill)
		label("help", x, 548, SIDE_W, 700 - 548 - keyHeight(self.colorKeys, SIDE_W, 15) - 4, 14, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, x, 700, SIDE_W, 15, v, BG))
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + gameName("wanderers"))

		self["bg"] = Pixmap()
		for name in self.spriteNames + ["pointer", "panel"] + ["icon%d" % i for i in range(len(we.SKILLS))]:
			self[name] = Pixmap()
		for name in self.patchNames + self.bombNames + ["message", "title", "level", "stats", "skillMark"]:
			self[name] = Label("")
		for i, skill in enumerate(we.SKILLS):
			self["skill%d" % i] = Label("%d  %s" % (i + 1, skillName(skill)))
			self["count%d" % i] = Label("")
		self["title"].setText(gameName("wanderers"))
		self["help"] = Label(_("Arrows: move the pointer, OK: give the job, 1-8 or CH+ / CH-: choose the job") + "\n" + _("MENU: choose the level"))
		keyLabels(self, self.colorKeys)

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyHelpOnly, _("Give the job to the wanderer under the pointer / start")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (self.keyHelpOnly, _("Move the pointer (hold down)")),
			"right": (self.keyHelpOnly, _("Move the pointer (hold down)")),
			"up": (self.keyHelpOnly, _("Move the pointer (hold down)")),
			"down": (self.keyHelpOnly, _("Move the pointer (hold down)")),
		}, -1)
		self["menuActions"] = HelpableActionMap(self, "MenuActions", {
			"menu": (self.keyMenu, _("Choose the level")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyPause, _("Pause")),
			"green": (self.keyFast, _("Fast forward")),
			"yellow": (self.keyRestart, _("Start the level again")),
			"blue": (self.keyNuke, _("Blow them all up (press twice)")),
		}, -1)

		data = loadSettings(SAVE_FILE)
		self.reached = int(data.get("reached", 0))
		self.best = data.get("best", {})
		self.game = we.Game(reached=self.reached, best=self.best)
		self.saved = None            # a level left unfinished last time
		saved, extra = gamesave.restore("wanderers", we, we.Game)
		if saved is not None and saved.state == saved.PLAY:
			saved.reached = max(saved.reached, self.game.reached)
			saved.best = self.game.best
			self.saved = saved
			self.game = saved
			if extra:
				self.px_, self.py_ = extra.get("pointer", (FIELD_W / 2.0, FIELD_H / 2.0))
		if not hasattr(self, "px_"):
			self.px_, self.py_ = FIELD_W / 2.0, FIELD_H / 2.0
		self.paused = False
		# first the level is chosen (the one left unfinished, if any, or the highest reached)
		self.choosing = True
		self.choice = self.game.number
		self.fast = False
		self.nukeAsked = -100.0
		self.held = {}
		self.heldSince = {}
		self.keysBound = False
		self.drawn = {}
		self.slots = {}
		self.patchShown = 0
		self.banner = 0.0
		self.lastTick = monotonic()
		self.gameTimer = eTimer()
		self.gameTimer.callback.append(self.tick)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.wScale))

	def keyHelpOnly(self):
		# keys read directly from the remote (see rawKey) are listed in the
		# HELP screen through this placeholder; the game itself handles them
		pass

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in self.spriteNames + self.bombNames + self.patchNames + ["panel"]:
			self[name].hide()
		for i, skill in enumerate(we.SKILLS):
			self["icon%d" % i].instance.setPixmap(self.pic("skill_" + skill))
		self.newLevelShown()
		self.draw()
		eActionMap.getInstance().bindAction("", -0x7FFFFFFF, self.rawKey)
		self.keysBound = True
		self.lastTick = monotonic()
		self.runTimer(self.gameTimer, TICK_MS)

	def gameStop(self):
		self.gameTimer.stop()
		if self.keysBound:
			eActionMap.getInstance().unbindAction("", self.rawKey)
			self.keysBound = False
		self.store()
		game = self.saved if self.choosing else self.game
		if game is not None and game.state == game.PLAY:
			gamesave.store("wanderers", game, we, {"pointer": [self.px_, self.py_]})
		else:
			gamesave.forget("wanderers")

	def store(self):
		self.reached = max(self.reached, self.game.reached)
		saveSettings(SAVE_FILE, {"reached": self.reached, "best": self.game.best})

	# ---- choosing the level ----------------------------------------------
	def keyMenu(self):
		"""Back to choosing the level; an unfinished level can be continued."""
		if self.choosing:
			return
		game = self.game
		self.store()
		self.saved = game if game.state == game.PLAY and game.ticks > 0 else None
		self.choosing = True
		self.choice = game.number
		self.paused = False
		self.draw()

	def chooseLevel(self, step):
		self.choice = (self.choice + step) % (self.reached + 1)
		if self.saved is not None and self.choice == self.saved.number:
			self.game = self.saved
		else:
			self.game = we.Game(reached=self.reached, best=self.game.best)
			self.game.number = self.game.start_level = self.choice
			self.game.load(self.choice)
		self.newLevelShown()
		self.draw()

	def startChosen(self):
		self.choosing = False
		if self.saved is not None and self.game is self.saved:
			self.lastTick = monotonic()      # go on where it was left
		else:
			self.game.start()
			self.saved = None
		self.newLevelShown()
		self.draw()

	def newLevelShown(self):
		"""A new level (or the same one again): forget what was drawn on it."""
		for name in self.patchNames[:self.patchShown]:
			self[name].hide()
		self.patchShown = 0
		self.game.changed = set(range(len(self.game.patches)))
		self.slots = {}
		self.banner = 2.5 if self.game.state == self.game.PLAY else 0.0

	# ---- keys -----------------------------------------------------------
	def keyPause(self):
		if self.game.state == self.game.PLAY and not self.choosing:
			self.paused = not self.paused
			self.held.clear()
			self.lastTick = monotonic()
			self.draw()

	def keyFast(self):
		self.fast = not self.fast
		self.draw()

	def keyRestart(self):
		game = self.game
		if game.state == game.TITLE or self.choosing:
			return
		game.restart()
		self.paused = False
		self.newLevelShown()
		self.draw()

	def keyNuke(self):
		now = monotonic()
		if self.game.state != self.game.PLAY or self.choosing:
			return
		if now - self.nukeAsked < 1.5:
			self.game.nuke()
			self.nukeAsked = -100.0
		else:
			self.nukeAsked = now
		self.draw()

	def rawKey(self, key, flag):
		# flag: 0 = make, 1 = break, 2 = repeat, 3 = long
		try:
			if not self.execing:
				return 0
			ours = key in KEY_OK or key in (KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT) or key in KEY_NUMBERS or key in KEY_NEXT or key in KEY_PREV
			if not ours:
				return 0
			game = self.game
			now = monotonic()
			if flag == 1:
				self.held.pop(key, None)
				self.heldSince.pop(key, None)
				return 1
			first = flag == 0 or key not in self.held
			self.held[key] = now
			if first:
				self.heldSince[key] = now
			if not first:
				return 1
			if self.choosing:
				if key in KEY_OK:
					self.startChosen()
				elif key in (KEY_LEFT, KEY_RIGHT, KEY_UP, KEY_DOWN):
					self.chooseLevel(1 if key in (KEY_RIGHT, KEY_UP) else -1)
				return 1
			if game.state == game.DONE:
				if key in KEY_OK:
					if not (game.result and game.next_level()):
						game.restart()
					self.store()
					self.newLevelShown()
					self.draw()
				return 1
			arrows = {KEY_LEFT: (-1, 0), KEY_RIGHT: (1, 0), KEY_UP: (0, -1), KEY_DOWN: (0, 1)}
			if key in arrows:
				dx, dy = arrows[key]
				self.px_ = max(0.0, min(FIELD_W - 1.0, self.px_ + dx * NUDGE))
				self.py_ = max(0.0, min(FIELD_H - 1.0, self.py_ + dy * NUDGE))
			elif key in KEY_NUMBERS:
				game.skill = we.SKILLS[KEY_NUMBERS[key]]
			elif key in KEY_NEXT:
				game.choose_skill(1)
			elif key in KEY_PREV:
				game.choose_skill(-1)
			elif key in KEY_OK:
				if self.paused:
					self.keyPause()
				else:
					game.assign(self.px_, self.py_)
			self.draw()
			return 1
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
		dt = min(now - self.lastTick, 0.2)
		self.lastTick = now
		if not self.execing:
			return
		for key in list(self.held):
			if now - self.held[key] > LOST_KEY:
				del self.held[key]            # lost "break"
				self.heldSince.pop(key, None)
		# the pointer moves while an arrow is held down (faster after a while)
		gliding = [k for k in (KEY_LEFT, KEY_RIGHT, KEY_UP, KEY_DOWN) if k in self.held and now - self.heldSince.get(k, now) >= HOLD]
		dx = (1 if KEY_RIGHT in gliding else 0) - (1 if KEY_LEFT in gliding else 0)
		dy = (1 if KEY_DOWN in gliding else 0) - (1 if KEY_UP in gliding else 0)
		if (dx or dy) and self.game.state == self.game.PLAY and not self.choosing:
			since = min(self.heldSince.get(k, now) for k in gliding)
			speed = SPEED_FAST if now - since > 1.2 else SPEED
			self.px_ = max(0.0, min(FIELD_W - 1.0, self.px_ + dx * speed * dt))
			self.py_ = max(0.0, min(FIELD_H - 1.0, self.py_ + dy * speed * dt))
		game = self.game
		self.banner = max(0.0, self.banner - dt)
		if not self.paused and not self.choosing and game.state == game.PLAY:
			before = game.state
			game.update(dt, FAST if self.fast else 1)
			if game.state != before:
				self.store()
		self.draw()

	# ---- drawing --------------------------------------------------------
	def drawPatches(self):
		game = self.game
		c = we.CELL
		for n in sorted(game.take_changes()):
			if n >= PATCHES:
				continue                       # more than can be drawn: the cells still work
			kind, x0, y0, x1, y1 = game.patches[n]
			widget = self[self.patchNames[n]]
			widget.instance.setBackgroundColor(gRGB(BRICK if kind == "brick" else HOLE))
			widget.instance.resize(eSize(self.px((x1 - x0) * c), self.px((y1 - y0) * c)))
			widget.instance.move(ePoint(self.px(PF_X + x0 * c), self.px(PF_Y + y0 * c)))
			if n >= self.patchShown:
				widget.show()
		self.patchShown = max(self.patchShown, min(PATCHES, len(game.patches)))

	def draw(self):
		game = self.game
		bg = "level%d" % game.number
		if self.drawn.get("bg") != bg:
			self.drawn["bg"] = bg
			self["bg"].instance.setPixmap(self.pic(bg))
		self.drawPatches()
		# the wanderers keep their widget while they are on the playfield
		items = game.visible() if game.state == game.PLAY or game.state == game.DONE else []
		keys = {k for k, p, x, y in items}
		for k in list(self.slots):
			if k not in keys:
				del self.slots[k]
		used = set(self.slots.values())
		free = [i for i in range(SPRITES) if i not in used]
		shown = {}
		for k, picture, x, y in items:
			if k not in self.slots:
				if not free:
					continue
				self.slots[k] = free.pop(0)
			shown[self.slots[k]] = (picture, int(x), int(y))
		for i in range(SPRITES):
			if i in shown:
				self.place("w%d" % i, *shown[i])
			else:
				self.place("w%d" % i, None)
		bombs = game.bombs() if game.state == game.PLAY else []
		for i in range(BOMBS):
			name = self.bombNames[i]
			if i < len(bombs):
				k, sec, x, y = bombs[i]
				pos = (self.px(PF_X + x), self.px(PF_Y + y))
				if self.drawn.get(name) != pos:
					self.drawn[name] = pos
					self[name].instance.move(ePoint(*pos))
					self[name].show()
				if self[name].getText() != str(sec):
					self[name].setText(str(sec))
			elif self.drawn.get(name) is not None:
				self.drawn[name] = None
				self[name].hide()
		# the pointer: green over a wanderer who can take the job
		if game.state == game.PLAY and not self.choosing:
			w = game.at(self.px_, self.py_, game.skill)
			on = w is not None and game.can_take(w, game.skill) and game.skills[game.skill] > 0
			self.place("pointer", "pointer_on" if on else "pointer", int(self.px_) - POINTER // 2, int(self.py_) - POINTER // 2)
		else:
			self.place("pointer", None)

		# side panel
		lv = game.lv
		self.setText("level", "%s %d: %s" % (_("Level"), game.number + 1, levelName(game.number)))
		lines = [_("Out: %d   Home: %d / %d") % (game.out(), game.saved, lv["need"]),
			_("To come: %d") % (lv["count"] - game.released),
			_("Time: %s") % clock(game.time_left / float(we.TPS)) + ("   " + _("Fast") if self.fast else "")]
		self.setText("stats", "\n".join(lines))
		for i, skill in enumerate(we.SKILLS):
			self.setText("count%d" % i, str(game.skills[skill]) if game.skills[skill] else "-")
		mark = 180 + we.SKILLS.index(game.skill) * 46
		if self.drawn.get("mark") != mark:
			self.drawn["mark"] = mark
			self["skillMark"].instance.move(ePoint(self.px(SIDE_X - 4), self.px(mark)))

		if self.choosing:
			msg = gameName("wanderers") + "\n" + "%s %d: %s" % (_("Level"), game.number + 1, levelName(game.number)) + "\n"
			msg += _("Bring %d of %d home") % (lv["need"], lv["count"]) + "\n"
			if self.reached > 0:
				msg += _("LEFT / RIGHT: choose the level (1-%d)") % (self.reached + 1) + "\n"
			msg += _("Press OK to go on") if game is self.saved else _("Press OK to start")
		elif game.state == game.DONE:
			msg = (_("Well done!") if game.result else _("Not enough this time.")) + "\n"
			msg += _("%d of %d home (%d needed)") % (game.saved, lv["count"], lv["need"]) + "\n"
			if game.result and game.number + 1 >= len(we.LEVELS):
				msg += _("You finished every level!") + "\n" + _("Press OK to play it again")
			elif game.result:
				msg += _("Press OK for the next level")
			else:
				msg += _("Press OK to try again")
		elif self.paused:
			msg = _("Paused") + "\n" + _("Press RED or OK to continue")
		elif monotonic() - self.nukeAsked < 1.5:
			msg = _("Press BLUE again to blow them all up")
		elif self.banner > 0:
			msg = "%s %d: %s" % (_("Level"), game.number + 1, levelName(game.number)) + "\n" + _("Bring %d of %d home") % (lv["need"], lv["count"])
		else:
			msg = ""
		self.setText("message", msg)
		self.place("panel", "panel" if msg else None, (FIELD_W - PANEL_W) // 2, 140)
		if self.drawn.get("msgShown") != bool(msg):
			self.drawn["msgShown"] = bool(msg)
			if msg:
				self["message"].show()
			else:
				self["message"].hide()
