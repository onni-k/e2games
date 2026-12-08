# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Connect Dots screen (Enigma2 front end for dots_engine).
import json

from enigma import ePoint, gRGB

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, loadImage, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import dots_engine as de

BOARD = 640                   # tools/make_dots.py
BOARD_X, BOARD_Y = 140, 40
SIDE_X, SIDE_W = 900, 360
BG = "#0a0e1a"
LINE = 0.34                   # line thickness, part of a square
SAVE_FILE = "/etc/enigma2/e2games_dots.json"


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


def openDots(session, size=None):
	"""Open the game; another grid size needs a new screen, so the screen
	closes with the size and is opened again."""
	def closed(*result):
		if result and result[0] is not None:
			openDots(session, result[0])
	session.openWithCallback(closed, E2Dots, size)


class E2Dots(Screen, HelpableScreen):
	def __init__(self, session, size=None):
		self.colorKeys = {"red": _("RED: take a line away"), "green": _("GREEN: grid size"),
			"yellow": _("YELLOW: next puzzle"), "blue": _("BLUE: hint")}
		data = loadSettings()
		self.progress = dict(data.get("progress", {}))   # size -> next puzzle number
		self.solvedCount = dict(data.get("solved", {}))
		if size is None:
			size = int(data.get("size", de.SIZES[0]))
		if size not in de.SIZES:
			size = de.SIZES[0]
		self.size = size
		scale, res = screenScale()
		self.dotScale = scale
		self.imgDir = imageFolder("dots")
		v = self.px
		n = size
		self.cell = BOARD // n
		c = self.cell
		self.left = BOARD_X + (BOARD - c * n) // 2
		self.top = BOARD_Y + (BOARD - c * n) // 2
		self.thick = max(4, int(round(c * LINE)))
		parts = ['<screen name="E2Dots" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), BG)]
		parts.append('<ePixmap pixmap="%sgrid%d.png" position="%d,%d" size="%d,%d" zPosition="1" />' % (self.imgDir, n, v(self.left), v(self.top), v(c * n), v(c * n)))

		def label(name, x, y, w, h, size, color, align="left", valign="center", z=8):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" />' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, BG, z))

		def box(name, x, y, w, h):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" backgroundColor="#000000" zPosition="3" />' % (name, v(x), v(y), v(w), v(h)))

		# a line is drawn with boxes: one in every square, and one between
		# a square and its right and lower neighbours
		t = self.thick
		self.boxNames = []
		for r in range(n):
			for col in range(n):
				cx, cy = self.left + col * c + c // 2, self.top + r * c + c // 2
				box("m%d_%d" % (col, r), cx - t // 2, cy - t // 2, t, t)
				self.boxNames.append("m%d_%d" % (col, r))
				if col < n - 1:
					box("h%d_%d" % (col, r), cx, cy - t // 2, c, t)
					self.boxNames.append("h%d_%d" % (col, r))
				if r < n - 1:
					box("v%d_%d" % (col, r), cx - t // 2, cy, t, c)
					self.boxNames.append("v%d_%d" % (col, r))
		self.dotNames = []
		for k in range(de.colours_for(n)):
			for e in range(2):
				name = "d%d_%d" % (k, e)
				parts.append('<widget name="%s" position="0,0" size="%d,%d" zPosition="4" alphatest="blend" />' % (name, v(c), v(c)))
				self.dotNames.append(name)
		parts.append('<widget name="cursor" position="0,0" size="%d,%d" zPosition="5" alphatest="blend" />' % (v(c), v(c)))
		label("message", BOARD_X + 120, BOARD_Y + 240, BOARD - 240, 160, 28, "#ffffff", "center", z=7)
		parts.append('<widget name="messageBack" position="%d,%d" size="%d,%d" backgroundColor="#202a44" zPosition="6" />' % (
			v(BOARD_X + 110), v(BOARD_Y + 230), v(BOARD - 220), v(180)))
		x = SIDE_X
		label("title", x, 30, SIDE_W, 46, 34, "#ffffff")
		label("puzzle", x, 80, SIDE_W, 32, 22, "#96d7ff")
		label("info", x, 120, SIDE_W, 120, 20, "#e0e4f0", valign="top")
		label("helpCaption", x, 250, SIDE_W, 30, 22, "#96d7ff")
		label("help", x, 284, SIDE_W, 700 - 284 - keyHeight(self.colorKeys, SIDE_W, 16), 16, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, x, 700, SIDE_W, 16, v, BG))
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Connect Dots"))

		for name in self.boxNames + ["message", "messageBack", "title", "puzzle", "info", "helpCaption"]:
			self[name] = Label("")
		for name in self.dotNames + ["cursor"]:
			self[name] = Pixmap()
		self["title"].setText(_("Connect Dots"))
		self["helpCaption"].setText(_("Controls"))
		self["help"] = Label("\n".join((
			_("Arrows: move"),
			_("OK on a dot: start a line,"),
			_("arrows draw it, OK stops drawing"),
			_("OK on a line: go on from there"),
			_("EXIT: back to menu"),
			"",
			_("Join the two dots of each colour."),
			_("Lines may not cross, and every"),
			_("square must be filled."))))
		keyLabels(self, self.colorKeys)

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Start / stop drawing")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keyMove(-1, 0), _("Left")),
			"right": (lambda: self.keyMove(1, 0), _("Right")),
			"up": (lambda: self.keyMove(0, -1), _("Up")),
			"down": (lambda: self.keyMove(0, 1), _("Down")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyClear, _("Take a line away")),
			"green": (self.keySize, _("Grid size")),
			"yellow": (self.keyNext, _("Next puzzle")),
			"blue": (self.keyHint, _("Hint")),
		}, -1)

		self.game = de.Game(size, int(self.progress.get(str(size), 0)))
		self.counted = False
		self.pixmaps = {}
		self.drawn = {}
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.store)

	def px(self, x):
		return int(round(x * self.dotScale))

	def pic(self, name):
		if name not in self.pixmaps:
			self.pixmaps[name] = loadImage(self.imgDir + name + ".png")
		return self.pixmaps[name]

	def gameStart(self):
		for name in self.boxNames + self.dotNames + ["cursor", "message", "messageBack"]:
			self[name].hide()
		self.draw()

	def store(self):
		saveSettings({"size": self.size, "progress": self.progress, "solved": self.solvedCount})

	# ---- keys -----------------------------------------------------------
	def keyOk(self):
		game = self.game
		if game.state == game.SOLVED:
			self.keyNext()
			return
		game.press()
		self.draw()

	def keyMove(self, dx, dy):
		if self.game.move(dx, dy):
			if self.game.state == self.game.SOLVED:
				self.solved()
			self.draw()

	def keyClear(self):
		if self.game.clear():
			self.draw()

	def keyHint(self):
		if self.game.state == self.game.PLAY and self.game.hint() is not None:
			if self.game.state == self.game.SOLVED:
				self.solved()
			self.draw()

	def keyNext(self):
		number = self.game.number + 1
		self.progress[str(self.size)] = number
		self.game.new_puzzle(self.size, number)
		self.counted = False
		self.store()
		self.draw()

	def keySize(self):
		i = de.SIZES.index(self.size)
		self.store()
		self.close(de.SIZES[(i + 1) % len(de.SIZES)])

	def solved(self):
		if not self.counted:
			self.counted = True
			key = str(self.size)
			self.solvedCount[key] = int(self.solvedCount.get(key, 0)) + 1
			self.progress[key] = self.game.number + 1
			self.store()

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

	def paint(self, name, colour):
		"""Show a line box in a colour (None hides it)."""
		old = self.drawn.get(name)
		if old == colour:
			return
		self.drawn[name] = colour
		widget = self[name]
		if colour is None:
			widget.hide()
			return
		widget.instance.setBackgroundColor(gRGB(int(de.COLOURS[colour][1:], 16)))
		if old is None:
			widget.show()

	def setText(self, name, text):
		if self.drawn.get(name) != text:
			self.drawn[name] = text
			self[name].setText(text)

	def draw(self):
		game = self.game
		n = game.n
		c = self.cell
		boxes = {}
		for k, path in enumerate(game.paths):
			for i, cell in enumerate(path):
				boxes["m%d_%d" % cell] = k
				if i:
					a, b = path[i - 1], cell
					x, y = min(a[0], b[0]), min(a[1], b[1])
					boxes[("h%d_%d" if a[1] == b[1] else "v%d_%d") % (x, y)] = k
		for name in self.boxNames:
			self.paint(name, boxes.get(name))
		for k, (a, b) in enumerate(game.dots):
			for e, cell in enumerate((a, b)):
				self.place("d%d_%d" % (k, e), "dot%d_%d" % (n, k), self.left + cell[0] * c, self.top + cell[1] * c)
		if game.state == game.SOLVED:
			self.place("cursor", None)
		else:
			cx, cy = game.cursor
			self.place("cursor", ("pen%d" if game.pen is not None else "cursor%d") % n, self.left + cx * c, self.top + cy * c)
		self.setText("puzzle", _("%d x %d, puzzle %d") % (n, n, game.number + 1))
		lines = [_("Lines joined: %d / %d") % (game.connected_count(), game.colours),
			_("Squares filled: %d %%") % game.fill_percent(),
			_("Solved at this size: %d") % int(self.solvedCount.get(str(self.size), 0))]
		if game.hints:
			lines.append(_("Hints used: %d") % game.hints)
		if game.state == game.PLAY and game.connected_count() == game.colours:
			lines.append(_("All joined - now fill every square"))
		self.setText("info", "\n".join(lines))
		if game.state == game.SOLVED:
			msg = _("Solved!") + "\n" + _("Press OK for the next puzzle")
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
