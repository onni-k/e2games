# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - mahjong solitaire screen (Enigma2 front end for mahjong_engine).
import json

from enigma import ePoint, eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, loadImage, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import mahjong_engine as mj

TW, TH, DEPTH = 50, 64, 6     # tile face and thickness (tools/make_mahjong.py)
LIFT = 6                      # each layer lies this much up and to the left
AREA_X, AREA_Y, AREA_W, AREA_H = 20, 40, 910, 660
SIDE_X, SIDE_W = 960, 300
BG = "#163828"
HINT_TIME = 3
SAVE_FILE = "/etc/enigma2/e2games_mahjong.json"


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


def openMahjong(session, layout=None):
	"""Open the game; a new layout needs a new screen (the drawing order of
	the tiles is fixed in the skin), so the screen closes with the layout
	and is opened again."""
	def closed(*result):
		if result and result[0] is not None:
			openMahjong(session, result[0])
	session.openWithCallback(closed, E2Mahjong, layout)


def timeText(seconds):
	seconds = int(seconds)
	return "%d:%02d" % (seconds // 60, seconds % 60)


class E2Mahjong(Screen, HelpableScreen):
	def __init__(self, session, layout=None):
		self.colorKeys = {"red": _("RED: undo"), "green": _("GREEN: hint"),
			"yellow": _("YELLOW: new game"), "blue": _("BLUE: next layout (new game)")}
		data = loadSettings()
		self.best = dict(data.get("best", {}))
		if layout is None:
			layout = int(data.get("layout", 0))
		layout %= len(mj.LAYOUTS)
		scale, res = screenScale()
		self.tileScale = scale
		self.imgDir = imageFolder("mahjong")
		v = self.px
		positions = mj.LAYOUTS[layout][1]
		# the board in the middle of its area
		top = max(l for l, x, y in positions)
		x0 = min(x * TW / 2.0 - l * LIFT for l, x, y in positions)
		y0 = min(y * TH / 2.0 - l * LIFT for l, x, y in positions)
		x1 = max(x * TW / 2.0 + TW + DEPTH for l, x, y in positions)
		y1 = max(y * TH / 2.0 + TH + DEPTH for l, x, y in positions)
		self.offX = AREA_X + (AREA_W - (x1 - x0)) / 2.0 - x0
		self.offY = AREA_Y + (AREA_H - (y1 - y0)) / 2.0 - y0
		parts = ['<screen name="E2Mahjong" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), BG)]

		def label(name, x, y, w, h, size, color, align="left", valign="center", z=8, transparent=True):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="%d" zPosition="%d" />' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, "#0c2016" if not transparent else BG, 1 if transparent else 0, z))

		# tiles in drawing order: lower layers first, then top to bottom, left to right
		self.order = sorted(range(len(positions)), key=lambda i: positions[i])
		for i in self.order:
			x, y = self.tileXY(positions[i])
			parts.append('<widget name="t%d" position="%d,%d" size="%d,%d" zPosition="%d" alphatest="blend" />' % (
				i, v(x), v(y), v(TW + DEPTH), v(TH + DEPTH), 2 + positions[i][0]))
		for name in ("hint0", "hint1", "selected", "cursor"):
			parts.append('<widget name="%s" position="0,0" size="%d,%d" zPosition="%d" alphatest="blend" />' % (name, v(TW), v(TH), top + 4))
		label("message", AREA_X + 180, AREA_Y + 250, AREA_W - 360, 150, 26, "#ffffff", "center", z=top + 6, transparent=False)
		x = SIDE_X
		label("title", x, 30, SIDE_W, 46, 34, "#ffffff")
		label("layout", x, 80, SIDE_W, 32, 22, "#96f0b4")
		label("info", x, 120, SIDE_W, 120, 20, "#e8e4d0", valign="top")
		label("helpCaption", x, 250, SIDE_W, 30, 22, "#96f0b4")
		label("help", x, 284, SIDE_W, 700 - 284 - keyHeight(self.colorKeys, SIDE_W, 16), 16, "#c8d8cc", valign="top")
		parts.append(keySkin(self.colorKeys, x, 700, SIDE_W, 16, v, BG))
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Mahjong"))

		self.tileNames = ["t%d" % i for i in range(len(positions))]
		self.overlays = ["hint0", "hint1", "selected", "cursor"]
		for name in self.tileNames + self.overlays:
			self[name] = Pixmap()
		self["message"] = Label("")
		self["title"] = Label(_("Mahjong"))
		self["layout"] = Label("")
		self["info"] = Label("")
		self["helpCaption"] = Label(_("Controls"))
		self["help"] = Label("\n".join((
			_("Arrows: move between free tiles"),
			_("OK: pick a tile, then its pair"),
			_("EXIT: back to menu"),
			"",
			_("Take away pairs of free tiles."),
			_("A tile is free when nothing lies"),
			_("on it and its left or right side"),
			_("is open. Any two flowers match,"),
			_("and any two seasons."))))
		keyLabels(self, self.colorKeys)

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Pick a tile / continue")),
			"cancel": (self.keyExit, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keyMove(-1, 0), _("Left")),
			"right": (lambda: self.keyMove(1, 0), _("Right")),
			"up": (lambda: self.keyMove(0, -1), _("Up")),
			"down": (lambda: self.keyMove(0, 1), _("Down")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyUndo, _("Undo")),
			"green": (self.keyHint, _("Hint")),
			"yellow": (self.keyNewGame, _("New game")),
			"blue": (self.keyLayout, _("Next layout (new game)")),
		}, -1)

		self.game = mj.Game(layout)
		self.cursor = self.game.first_free()
		self.hint = None
		self.hintTime = 0
		self.newBest = False
		self.pixmaps = {}
		self.drawn = {}
		self.timer = eTimer()
		self.timer.callback.append(self.second)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.tileScale))

	def tileXY(self, pos):
		l, x, y = pos
		return self.offX + x * TW / 2.0 - l * LIFT, self.offY + y * TH / 2.0 - l * LIFT

	def pic(self, name):
		if name not in self.pixmaps:
			self.pixmaps[name] = loadImage(self.imgDir + name + ".png")
		return self.pixmaps[name]

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in self.tileNames + self.overlays:
			self[name].hide()
		self.draw()
		self.timer.start(1000, False)

	def gameStop(self):
		self.timer.stop()
		self.store()

	def store(self):
		saveSettings({"layout": self.game.layout, "best": self.best})

	def second(self):
		game = self.game
		if game.state == game.PLAY and game.tiles_left() < len(game.present):
			game.time += 1
		if self.hint is not None:
			self.hintTime -= 1
			if self.hintTime <= 0:
				self.hint = None
		self.draw()

	# ---- keys -----------------------------------------------------------
	def keyExit(self):
		self.close()

	def keyMove(self, dx, dy):
		game = self.game
		if self.cursor is None or not game.is_free(self.cursor):
			self.cursor = game.first_free()
		elif self.cursor is not None:
			nxt = game.nearest(self.cursor, dx, dy)
			if nxt is not None:
				self.cursor = nxt
		self.draw()

	def keyOk(self):
		game = self.game
		if game.state in (game.WON, game.LOST):
			self.keyNewGame()
			return
		if game.state == game.STUCK:
			game.shuffle()
			self.cursor = game.first_free()
			self.draw()
			return
		if self.cursor is None:
			return
		what = game.select(self.cursor)
		if what == "removed":
			self.hint = None
			if game.state == game.WON:
				self.finished()
			self.fixCursor()
		self.draw()

	def fixCursor(self):
		game = self.game
		if self.cursor is not None and game.is_free(self.cursor):
			return
		free = game.board.free_list(game.present)
		if not free:
			self.cursor = None
			return
		if self.cursor is None:
			self.cursor = game.first_free()
			return
		l, x, y = game.board.positions[self.cursor]
		self.cursor = min(free, key=lambda j: (game.board.positions[j][1] - x) ** 2 + (game.board.positions[j][2] - y) ** 2)

	def keyUndo(self):
		if self.game.undo():
			self.hint = None
			self.fixCursor()
			self.draw()

	def keyHint(self):
		if self.game.state == self.game.PLAY:
			self.hint = self.game.hint()
			self.hintTime = HINT_TIME
			self.draw()

	def keyNewGame(self):
		self.game.new_game()
		self.cursor = self.game.first_free()
		self.hint = None
		self.newBest = False
		self.store()
		self.draw()

	def keyLayout(self):
		self.store()
		self.close((self.game.layout + 1) % len(mj.LAYOUTS))

	def finished(self):
		key = str(self.game.layout)
		t = int(self.game.time)
		if key not in self.best or t < self.best[key]:
			self.best[key] = t
			self.newBest = True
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

	def setText(self, name, text):
		if self.drawn.get(name) != text:
			self.drawn[name] = text
			self[name].setText(text)

	def layoutName(self, n):
		return (_("Turtle"), _("Pyramid"), _("Wall"), _("Fortress"))[n]

	def draw(self):
		game = self.game
		pos = game.board.positions
		for i in range(len(pos)):
			if game.present[i]:
				x, y = self.tileXY(pos[i])
				# tiles that can not be taken yet are a little darker
				self.place("t%d" % i, game.faces[i] if game.is_free(i) else game.faces[i] + "_d", x, y)
			else:
				self.place("t%d" % i, None)

		def mark(name, i, key):
			if i is None or not game.present[i]:
				self.place(name, None)
			else:
				x, y = self.tileXY(pos[i])
				self.place(name, key, x, y)
		hint = self.hint or (None, None)
		mark("hint0", hint[0], "hint")
		mark("hint1", hint[1], "hint")
		mark("selected", game.selected, "selected")
		mark("cursor", self.cursor if game.state != game.WON else None, "cursor")
		# side panel
		self.setText("layout", self.layoutName(game.layout))
		lines = [_("Tiles left: %d") % game.tiles_left(), _("Pairs to take now: %d") % len(game.moves()),
			_("Time: %s") % timeText(game.time)]
		best = self.best.get(str(game.layout))
		if best is not None:
			lines.append(_("Best time: %s") % timeText(best))
		self.setText("info", "\n".join(lines))
		if game.state == game.WON:
			msg = _("All tiles cleared!") + "\n" + _("Time: %s") % timeText(game.time)
			if self.newBest:
				msg += "  -  " + _("New best!")
			msg += "\n" + _("Press OK for a new game")
		elif game.state == game.STUCK:
			msg = _("No pairs left to take.") + "\n" + _("Press OK to shuffle the tiles")
		elif game.state == game.LOST:
			msg = _("The tiles that are left can not be cleared.") + "\n" + _("RED: undo, OK: new game")
		else:
			msg = ""
		self.setText("message", msg)
		if self.drawn.get("msgVisible") != bool(msg):
			self.drawn["msgVisible"] = bool(msg)
			if msg:
				self["message"].show()
			else:
				self["message"].hide()
