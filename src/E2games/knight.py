# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Graveyard Knight screen (Enigma2 front end for knight_engine).
from time import monotonic

from enigma import eActionMap, eTimer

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
from . import knight_engine as ke
from . import gamesave
from .storage import loadSettings, saveSettings

PF_X, PF_Y = 30, 40           # the playfield on a 1280x720 screen
SIDE_X, SIDE_W = 960, 300
BG = "#0c0a18"
TICK_MS = 30
WALK_MEMORY = 0.5             # UP this soon after walking jumps the same way
SPRITES = 22
PANEL_W, PANEL_H = 520, 240
SAVE_FILE = "/etc/enigma2/e2games_knight.json"

# Linux input key codes
KEY_OK = (352, 28)
KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT = 103, 108, 105, 106
KEY_JUMPS = {2: -1, 3: 0, 4: 1}   # 1, 2, 3


class E2Knight(Drawing, Screen, HelpableScreen):
	ORIGIN = (PF_X, PF_Y)         # place() uses places in the playfield

	def sizeOf(self, key):
		return ke.SIZES.get(key)

	def __init__(self, session):
		self.colorKeys = {"red": _("RED: pause"), "yellow": _("YELLOW: new game")}
		scale, res = screenScale()
		self.knightScale = scale
		self.imgDir = imageFolder("knight")
		v = self.px
		parts = ['<screen name="E2Knight" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), BG)]

		def pix(name, x, y, w, h, z):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" zPosition="%d" alphatest="blend" />' % (name, v(x), v(y), v(w), v(h), z))

		def label(name, x, y, w, h, size, color, align="left", valign="center", z=8):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" />' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, BG, z))

		parts.append('<widget name="bg" position="%d,%d" size="%d,%d" zPosition="1" />' % (v(PF_X), v(PF_Y), v(ke.FIELD_W), v(ke.FIELD_H)))
		self.spriteNames = []
		for i in range(SPRITES):
			pix("s%d" % i, PF_X, PF_Y, 56, 56, 3)
			self.spriteNames.append("s%d" % i)
		pix("knight", PF_X, PF_Y, 64, 80, 4)
		self.spriteNames.append("knight")
		# frames round the playfield hide whatever slides out of it
		for name, x, y, w, h in (("maskL", 0, 0, PF_X, 720), ("maskR", PF_X + ke.FIELD_W, 0, 1280 - PF_X - ke.FIELD_W, 720),
				("maskT", 0, 0, 1280, PF_Y), ("maskB", 0, PF_Y + ke.FIELD_H, 1280, 720 - PF_Y - ke.FIELD_H)):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" backgroundColor="%s" zPosition="6" />' % (name, v(x), v(y), v(w), v(h), BG))
		px0 = PF_X + (ke.FIELD_W - PANEL_W) // 2
		py0 = PF_Y + 120
		pix("panel", px0, py0, PANEL_W, PANEL_H, 9)
		self.spriteNames.append("panel")
		label("message", px0 + 20, py0 + 16, PANEL_W - 40, PANEL_H - 32, 28, "#ffffff", "center", z=10)

		x = SIDE_X
		label("title", x, 30, SIDE_W, 46, 26, "#ffffff")
		label("level", x, 78, SIDE_W, 30, 20, "#c8a0ff")
		label("scoreCaption", x, 116, 145, 28, 20, "#8088b0")
		label("score", x, 142, 145, 40, 32, "#ffd23c")
		label("highCaption", x + 150, 116, 150, 28, 20, "#8088b0")
		label("high", x + 150, 142, 150, 40, 32, "#ffffff")
		pix("iconLives", x, 198, 26, 24, 8)
		label("lives", x + 34, 190, 100, 40, 30, "#ff8070")
		pix("iconWeapon", x + 150, 192, 36, 36, 8)
		label("armour", x + 192, 190, 108, 40, 18, "#c8cce0")
		self.spriteNames += ["iconLives", "iconWeapon"]
		label("helpCaption", x, 244, SIDE_W, 34, 24, "#c8a0ff")
		label("help", x, 280, SIDE_W, 700 - 280 - keyHeight(self.colorKeys, SIDE_W, 17) - 6, 17, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, x, 700, SIDE_W, 17, v, BG))
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + gameName("knight"))

		self["bg"] = Pixmap()
		for name in self.spriteNames:
			self[name] = Pixmap()
		for name in ("maskL", "maskR", "maskT", "maskB"):
			self[name] = Label("")
		self["message"] = Label("")
		self["title"] = Label(gameName("knight"))
		self["level"] = Label("")
		self["scoreCaption"] = Label(_("Score"))
		self["score"] = Label("")
		self["highCaption"] = Label(_("High score"))
		self["high"] = Label("")
		self["lives"] = Label("")
		self["armour"] = Label("")
		self["helpCaption"] = Label(_("Controls"))
		self["help"] = Label("\n".join((
			_("LEFT / RIGHT: walk"),
			_("UP: jump (on a ladder: climb)"),
			_("1 / 2 / 3: jump left / up / right"),
			_("DOWN: crouch / climb down"),
			_("OK: throw (hold down to keep throwing)"),
			_("EXIT: back to menu"),
			"",
			_("A hit takes your armour, a second hit a life. Find new weapons and armour; the demon at the end of each level has the key."))))
		keyLabels(self, self.colorKeys)

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyHelpOnly, _("Throw / start")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (self.keyHelpOnly, _("Walk left (hold down)")),
			"right": (self.keyHelpOnly, _("Walk right (hold down)")),
			"up": (self.keyHelpOnly, _("Jump / climb up")),
			"down": (self.keyHelpOnly, _("Crouch / climb down")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyPause, _("Pause")),
			"yellow": (self.keyNewGame, _("New game")),
		}, -1)

		data = loadSettings(SAVE_FILE)
		self.game = ke.Game(highscore=int(data.get("high", 0)), reached=int(data.get("reached", 0)))
		self.paused = False
		saved, extra = gamesave.restore("knight", ke, ke.Game)
		if saved is not None and saved.state in (saved.PLAY, saved.CLEARED):
			saved.highscore = max(saved.highscore, self.game.highscore)
			saved.reached = max(getattr(saved, "reached", 0), self.game.reached)
			self.game = saved            # the game you left last time, waiting paused
			self.paused = True
		self.held = {}             # key -> time of its last event while held down
		self.walkOrder = []        # LEFT / RIGHT, the last one pressed last
		self.lastWalk = (0, 0.0)   # the way you walked last, and when
		self.keysBound = False
		self.drawn = {}
		self.slots = {}
		self.lastTick = monotonic()
		self.gameTimer = eTimer()
		self.gameTimer.callback.append(self.tick)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.knightScale))

	def keyHelpOnly(self):
		# keys read directly from the remote (see rawKey) are listed in the
		# HELP screen through this placeholder; the game itself handles them
		pass

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in self.spriteNames:
			self[name].hide()
		self.place("iconLives", "life", SIDE_X - PF_X, 198 - PF_Y)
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
		game = self.game
		if game.state == game.DYING:
			game.timer = 0.0
			game.update(0.01)                # the next life starts (or the game ends)
		if game.state in (game.PLAY, game.CLEARED):
			game.set_controls(0, False, False)
			gamesave.store("knight", game, ke)
		else:
			gamesave.forget("knight")

	def store(self):
		saveSettings(SAVE_FILE, {"high": self.game.highscore, "reached": self.game.reached})

	# ---- keys -----------------------------------------------------------
	def keyPause(self):
		if self.game.state in (self.game.PLAY, self.game.DYING, self.game.CLEARED):
			self.paused = not self.paused
			self.held.clear()
			self.lastTick = monotonic()
			self.draw()

	def keyNewGame(self):
		self.paused = False
		self.store()
		self.game.to_title()
		self.slots = {}
		self.draw()

	def rawKey(self, key, flag):
		# flag: 0 = make, 1 = break, 2 = repeat, 3 = long
		try:
			if not self.execing:
				return 0
			game = self.game
			ours = key in KEY_OK or key in (KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT) or key in KEY_JUMPS
			if not ours:
				return 0
			now = monotonic()
			if key in (KEY_LEFT, KEY_RIGHT):
				self.lastWalk = (1 if key == KEY_RIGHT else -1, now)
			if flag == 1:
				self.held.pop(key, None)
				return 1
			first = flag == 0 or key not in self.held
			self.held[key] = now
			if key in (KEY_LEFT, KEY_RIGHT) and first:
				if key in self.walkOrder:
					self.walkOrder.remove(key)
				self.walkOrder.append(key)
			if game.state == game.TITLE:
				if first and key in KEY_OK:
					self.paused = False
					game.new_game()
					self.slots = {}
				elif first and key in (KEY_LEFT, KEY_RIGHT):
					game.choose_level(1 if key == KEY_RIGHT else -1)
					self.slots = {}
					self.draw()
				return 1
			if game.state in (game.OVER, game.WON):
				if first and key in KEY_OK:
					self.store()
					game.to_title()
					self.slots = {}
				return 1
			if self.paused:
				if first and key in KEY_OK:
					self.keyPause()
				return 1
			if key in KEY_OK:
				game.throw()
			elif key == KEY_UP and first:
				direction = self.jumpDirection(now)
				game.set_controls(direction, True, False)
				if not game.climb():
					game.jump(direction)
			elif key in KEY_JUMPS and first:
				game.jump(KEY_JUMPS[key])
			return 1
		except Exception as err:
			print("[E2games] key error: %s" % err)
			return 0

	def walking(self):
		for key in reversed(self.walkOrder):
			if key in self.held:
				return 1 if key == KEY_RIGHT else -1
		return 0

	def jumpDirection(self, now):
		"""UP jumps the way you walk.  A remote sends one key at a time, so
		pressing UP ends LEFT / RIGHT: a walk just before UP still counts."""
		direction = self.walking()
		if direction:
			return direction
		way, when = self.lastWalk
		if way and now - when <= WALK_MEMORY:
			return way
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
		game.set_controls(self.walking(), KEY_UP in self.held, KEY_DOWN in self.held)
		before = (game.state, game.level, game.room_no, game.reached)
		game.update(dt)
		if (game.state, game.level, game.room_no, game.reached) != before:
			self.slots = {}
			if game.state in (game.OVER, game.WON) or game.reached != before[3]:
				self.store()
		self.draw()

	# ---- drawing --------------------------------------------------------
	def levelName(self, level):
		return (_("The graveyard"), _("The haunted forest"), _("The castle"))[level]

	def draw(self):
		game = self.game
		bg = game.background()
		if self.drawn.get("bg") != bg:
			self.drawn["bg"] = bg
			self["bg"].instance.setPixmap(self.pic(bg))
			self["bg"].show()
		# everything moving keeps its widget while it is on screen
		items = game.visible() if game.state != game.TITLE else []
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
				self.place("s%d" % i, *shown[i])
			else:
				self.place("s%d" % i, None)
		if game.knight_visible():
			x, y = game.knight_pos()
			self.place("knight", game.knight_picture(), int(x), int(y))
		else:
			self.place("knight", None)

		# side panel
		self.setText("level", "%s %d: %s" % (_("Level"), game.level + 1, self.levelName(game.level)))
		self.setText("score", str(game.score))
		self.setText("high", str(game.highscore))
		self.setText("lives", str(max(0, game.lives)))
		self.place("iconWeapon", "item_" + game.weapon, SIDE_X + 150 - PF_X, 192 - PF_Y)
		self.setText("armour", _("Armour") if game.armor else _("No armour"))

		if game.state == game.TITLE:
			msg = gameName("knight") + "\n\n"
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
			msg = _("You brought back all three keys!") + "\n" + _("Score: %d") % game.score + "\n" + _("Press OK")
		elif game.state == game.CLEARED:
			msg = _("Level %d cleared!") % (game.level + 1)
		elif game.state == game.PLAY and game.banner > 0:
			msg = "%s %d\n%s" % (_("Level"), game.level + 1, self.levelName(game.level))
		elif game.state == game.PLAY and game.boss is not None and game.clock < 1.5:
			msg = _("The demon guards the key!")
		else:
			msg = ""
		self.setText("message", msg)
		self.place("panel", "panel" if msg else None, (ke.FIELD_W - PANEL_W) // 2, 120)
		if self.drawn.get("msgShown") != bool(msg):
			self.drawn["msgShown"] = bool(msg)
			if msg:
				self["message"].show()
			else:
				self["message"].hide()
