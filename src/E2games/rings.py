# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Turning Rings screen (Enigma2 front end for rings_engine).
import math
from time import monotonic

from enigma import eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .drawing import Drawing
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import rings_engine as re_
from . import gamesave
from .storage import loadSettings, saveSettings

BOARD = 640                   # tools/make_rings.py
BX, BY = 140, 40
CX, CY = BX + BOARD // 2, BY + BOARD // 2
INNER, OUTER = 76, 270
BEAD = 34
MAX_SEGMENTS = 12
LINK_ANGLE = -75              # where the link signs sit between the rings (between the beads)
TURN_TIME = 0.18
SIDE_X, SIDE_W = 850, 400
BG = "#141a2c"
SAVE_FILE = "/etc/enigma2/e2games_rings.json"


def radii(rings):
	return [INNER + k * (OUTER - INNER) / float(rings - 1) for k in range(rings)]


class E2Rings(Drawing, Screen, HelpableScreen):
	def __init__(self, session):
		self.colorKeys = {"red": _("RED: undo"), "yellow": _("YELLOW: start the puzzle again"), "blue": _("BLUE: a new puzzle")}
		scale, res = screenScale()
		self.ringScale = scale
		self.imgDir = imageFolder("rings")
		v = self.px
		parts = ['<screen name="E2Rings" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), BG)]

		def pix(name, x, y, w, h, z):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" zPosition="%d" alphatest="blend" />' % (name, v(x), v(y), v(w), v(h), z))

		def label(name, x, y, w, h, size, color, align="left", valign="center", z=8):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" />' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, BG, z))

		pix("board", BX, BY, BOARD, BOARD, 1)
		self.beadNames = []
		for r in range(re_.MAX_RINGS):
			for i in range(MAX_SEGMENTS):
				pix("b%d_%d" % (r, i), CX, CY, BEAD, BEAD, 3)
				self.beadNames.append("b%d_%d" % (r, i))
		self.linkNames = ["l%d" % i for i in range(re_.MAX_RINGS - 1)]
		for name in self.linkNames:
			pix(name, CX, CY, 40, 40, 4)
		parts.append('<widget name="messageBack" position="%d,%d" size="%d,%d" backgroundColor="#0c1020" zPosition="9" />' % (v(SIDE_X), v(470), v(SIDE_W - 20), v(110)))
		label("message", SIDE_X + 10, 475, SIDE_W - 40, 100, 20, "#ffffff", "center", z=10)
		x = SIDE_X
		label("title", x, 30, SIDE_W, 46, 34, "#ffffff")
		label("level", x, 80, SIDE_W, 30, 22, "#ffd28c")
		label("info", x, 116, SIDE_W, 92, 20, "#e0e4f0", valign="top")
		label("helpCaption", x, 214, SIDE_W, 30, 22, "#ffd28c")
		keysTop = 700 - keyHeight(self.colorKeys, SIDE_W, 17)
		label("help", x, 248, SIDE_W, 470 - 248 - 6, 17, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, x, 700, SIDE_W, 17, v, BG))
		parts.append("</screen>")
		self.skin = "\n".join(parts)
		self.keysTop = keysTop

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Turning Rings"))

		self.pixNames = ["board"] + self.beadNames + self.linkNames
		for name in self.pixNames:
			self[name] = Pixmap()
		for name in ("message", "messageBack", "title", "level", "info", "helpCaption"):
			self[name] = Label("")
		self["title"].setText(_("Turning Rings"))
		self["helpCaption"].setText(_("Controls"))
		self["help"] = Label("\n".join((
			_("UP / DOWN: choose a ring"),
			_("LEFT / RIGHT: turn it"),
			_("OK: next puzzle when solved"),
			_("MENU: choose the level"),
			_("EXIT: back to menu"),
			"",
			_("Turn the rings until every spoke from the middle outwards is one colour. A sign between two rings means they are linked: turning the ring the arrow comes from turns the other one too, green the same way, orange the other way."))))
		keyLabels(self, self.colorKeys)

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Next puzzle")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keyTurn(-1), _("Turn the ring anticlockwise")),
			"right": (lambda: self.keyTurn(1), _("Turn the ring clockwise")),
			"up": (lambda: self.keyRing(1), _("Next ring outwards")),
			"down": (lambda: self.keyRing(-1), _("Next ring inwards")),
		}, -1)
		self["menuActions"] = HelpableActionMap(self, "MenuActions", {
			"menu": (self.keyMenu, _("Choose the level")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyUndo, _("Undo")),
			"yellow": (self.keyRestart, _("Start the puzzle again")),
			"blue": (self.keyNew, _("A new puzzle")),
		}, -1)

		self.settings = loadSettings(SAVE_FILE)
		self.saved = None            # a puzzle left unfinished last time
		saved, extra = gamesave.restore("rings", re_, re_.Game)
		if saved is not None and saved.state == saved.PLAY:
			self.game = self.saved = saved
		else:
			self.game = re_.Game(int(self.settings.get("level", 1)))
		self.game.best = max(self.game.best, int(self.settings.get("best", 0)))
		# first the level is chosen: any level up to the one after the best solved
		self.choosing = True
		self.ringsShown = list(self.game.offsets)   # what is on screen (moves towards the offsets)
		self.anim = None
		self.drawn = {}
		self.timer = eTimer()
		self.timer.callback.append(self.tick)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.ringScale))

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in self.pixNames + ["message", "messageBack"]:
			self[name].hide()
		self.draw()

	def gameStop(self):
		self.timer.stop()
		game = self.saved if self.choosing and self.saved is not None else self.game
		self.settings["level"] = game.level + (1 if game.state == game.SOLVED else 0)
		self.settings["best"] = game.best
		saveSettings(SAVE_FILE, self.settings)
		if game.state == game.PLAY:
			gamesave.store("rings", game, re_)
		else:
			gamesave.forget("rings")

	# ---- choosing the level ----------------------------------------------
	def highest(self):
		return max(self.game.best + 1, self.saved.level if self.saved else 1, 1)

	def keyMenu(self):
		if self.choosing:
			return
		self.finishAnim()
		game = self.game
		self.saved = game if game.state == game.PLAY and game.moves > 0 else None
		self.choosing = True
		self.draw()

	def chooseLevel(self, step):
		best = self.game.best
		level = (self.game.level - 1 + step) % self.highest() + 1
		if self.saved is not None and level == self.saved.level:
			self.game = self.saved
		else:
			self.game = re_.Game(level)
		self.game.best = max(self.game.best, best)
		self.jump()

	def startChosen(self):
		self.choosing = False
		if self.game is not self.saved:
			self.saved = None
		self.draw()

	# ---- keys -----------------------------------------------------------
	def keyRing(self, step):
		if self.choosing:
			self.chooseLevel(1 if step > 0 else -1)
			return
		if self.game.state == self.game.PLAY:
			self.game.choose(step)
			self.draw()

	def keyTurn(self, step):
		game = self.game
		if self.choosing:
			self.chooseLevel(step)
			return
		if game.state != game.PLAY:
			return
		self.finishAnim()
		if game.turn(game.ring, step):
			self.startAnim()
			if game.state == game.SOLVED:
				self.settings["best"] = game.best
				saveSettings(SAVE_FILE, self.settings)

	def keyUndo(self):
		if self.choosing:
			return
		self.finishAnim()
		if self.game.undo():
			self.startAnim()

	def keyRestart(self):
		if self.choosing:
			return
		self.game.restart()
		self.jump()

	def keyNew(self):
		if self.choosing:
			return
		self.game.new_level(self.game.level)
		self.jump()

	def keyOk(self):
		game = self.game
		if self.choosing:
			self.startChosen()
			return
		if game.state == game.SOLVED:
			game.next_level()
			self.settings["level"] = game.level
			saveSettings(SAVE_FILE, self.settings)
			self.jump()

	def jump(self):
		"""Show the rings as they are, without turning them."""
		self.timer.stop()
		self.anim = None
		self.ringsShown = list(self.game.offsets)
		self.draw()

	# ---- turning ---------------------------------------------------------
	def startAnim(self):
		target = list(self.game.offsets)
		n = self.game.segments
		start = list(self.ringsShown)
		# the short way round
		delta = []
		for s, t in zip(start, target):
			d = (t - s) % n
			if d > n / 2.0:
				d -= n
			delta.append(d)
		self.anim = (start, delta, monotonic())
		self.timer.start(30, False)
		self.tick()

	def finishAnim(self):
		if self.anim is not None:
			self.timer.stop()
			self.anim = None
			self.ringsShown = list(self.game.offsets)

	def tick(self):
		if self.anim is None:
			self.timer.stop()
			return
		start, delta, t0 = self.anim
		f = min(1.0, (monotonic() - t0) / TURN_TIME)
		f = 1 - (1 - f) * (1 - f)                  # slow down at the end
		self.ringsShown = [s + d * f for s, d in zip(start, delta)]
		if f >= 1.0:
			self.finishAnim()
		self.draw()

	# ---- drawing --------------------------------------------------------
	def draw(self):
		game = self.game
		n = game.segments
		rs = radii(game.rings)
		self.place("board", "board%d" % game.rings, BX, BY)
		for r in range(re_.MAX_RINGS):
			for i in range(MAX_SEGMENTS):
				name = "b%d_%d" % (r, i)
				if r < game.rings and i < n:
					a = math.radians(-90 + (i + self.ringsShown[r]) * 360.0 / n)
					x = CX + math.cos(a) * rs[r] - BEAD / 2.0
					y = CY + math.sin(a) * rs[r] - BEAD / 2.0
					lit = "_on" if r == game.ring and game.state == game.PLAY and not self.choosing else ""
					self.place(name, "bead%d%s" % (game.pattern[i], lit), int(round(x)), int(round(y)))
				else:
					self.place(name, None)
		for k, name in enumerate(self.linkNames):
			if k < len(game.links):
				a, b, sign = game.links[k]
				mid = (rs[a] + rs[b]) / 2.0
				ang = math.radians(LINK_ANGLE)
				x = CX + math.cos(ang) * mid - 20
				y = CY + math.sin(ang) * mid - 20
				key = "link_%s_%s" % ("same" if sign > 0 else "other", "out" if b > a else "in")
				self.place(name, key, int(x), int(y))
			else:
				self.place(name, None)
		self.setText("level", _("Level %d") % game.level)
		lines = [_("%d rings, %d beads, %d colours") % (game.rings, game.segments, game.colours),
			_("Moves: %d") % game.moves + "   " + _("(scrambled with %d)") % game.par,
			_("Best level: %d") % game.best]
		self.setText("info", "\n".join(lines))
		if self.choosing:
			msg = _("Level %d") % game.level
			if self.highest() > 1:
				msg += "\n" + _("LEFT / RIGHT: choose the level (1-%d)") % self.highest()
			msg += "\n" + (_("Press OK to go on") if game is self.saved else _("Press OK to start"))
		elif game.state == game.SOLVED:
			msg = _("Solved in %d moves!") % game.moves + "\n" + _("Press OK for the next level")
		else:
			msg = ""
		self.setText("message", msg)
		self.setShown("message", bool(msg))
		self.setShown("messageBack", bool(msg))
