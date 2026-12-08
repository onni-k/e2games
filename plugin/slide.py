# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - sliding puzzle screen (Enigma2 front end for slide_engine).
import json
from time import time
try:
	from time import monotonic
except ImportError:
	monotonic = time

from enigma import ePoint, eSize, eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, loadImage, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import slide_engine as se

GAP = 6
TILE = {3: 190, 4: 142, 5: 112}          # tools/make_slide.py
BOARD_X, BOARD_Y, BOARD = 60, 60, 600
SIDE_X, SIDE_W = 720, 540
BG = "#141824"
MODES = ("numbers", "lake", "balloons")
SLIDE_TIME = 0.12
SAVE_FILE = "/etc/enigma2/e2games_slide.json"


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


def timeText(seconds):
	seconds = int(seconds)
	return "%d:%02d" % (seconds // 60, seconds % 60)


class E2Slide(Screen, HelpableScreen):
	def __init__(self, session):
		self.colorKeys = {"red": _("RED: numbers or picture"), "green": _("GREEN: board size"), "yellow": _("YELLOW: new game")}
		scale, res = screenScale()
		self.slideScale = scale
		self.imgDir = imageFolder("slide")
		v = self.px
		parts = ['<screen name="E2Slide" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), BG)]
		parts.append('<widget name="boardBack" position="%d,%d" size="%d,%d" backgroundColor="#0a0c14" zPosition="1" />' % (
			v(BOARD_X - 8), v(BOARD_Y - 8), v(BOARD + 16), v(BOARD + 16)))

		def label(name, x, y, w, h, size, color, align="left", valign="center", z=8):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" />' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, BG, z))

		big = max(se.SIZES)
		self.tileNames = ["t%d" % t for t in range(1, big * big)]
		for name in self.tileNames:
			parts.append('<widget name="%s" position="0,0" size="%d,%d" zPosition="3" alphatest="blend" />' % (name, v(TILE[big]), v(TILE[big])))
		parts.append('<widget name="preview" position="%d,%d" size="%d,%d" zPosition="3" alphatest="blend" />' % (v(SIDE_X + 320), v(80), v(200), v(200)))
		label("title", SIDE_X, 30, 300, 46, 34, "#ffffff")
		label("board", SIDE_X, 80, 300, 32, 22, "#96d7ff")
		label("info", SIDE_X, 120, 300, 160, 20, "#e0e4f0", valign="top")
		label("message", SIDE_X, 290, SIDE_W, 70, 26, "#ffd23c", valign="top")
		label("helpCaption", SIDE_X, 370, SIDE_W, 30, 22, "#96d7ff")
		label("help", SIDE_X, 404, SIDE_W, 700 - 404 - keyHeight(self.colorKeys, SIDE_W, 17), 17, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, SIDE_X, 700, SIDE_W, 17, v, BG))
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Sliding Puzzle"))

		for name in self.tileNames + ["preview"]:
			self[name] = Pixmap()
		for name in ("boardBack", "title", "board", "info", "message", "helpCaption"):
			self[name] = Label("")
		self["title"].setText(_("Sliding Puzzle"))
		self["helpCaption"].setText(_("Controls"))
		self["help"] = Label("\n".join((
			_("Arrows: slide a tile into the empty square"),
			_("(the tile moves the way of the arrow)"),
			_("OK: new game when solved"),
			_("EXIT: back to menu"),
			"",
			_("Put the tiles in order: 1 at the top left,"),
			_("the empty square at the bottom right."))))
		keyLabels(self, self.colorKeys)

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("New game when solved")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keySlide("left"), _("Slide a tile left")),
			"right": (lambda: self.keySlide("right"), _("Slide a tile right")),
			"up": (lambda: self.keySlide("up"), _("Slide a tile up")),
			"down": (lambda: self.keySlide("down"), _("Slide a tile down")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyMode, _("Numbers or picture")),
			"green": (self.keySize, _("Board size")),
			"yellow": (self.keyNewGame, _("New game")),
		}, -1)

		data = loadSettings()
		self.best = dict(data.get("best", {}))
		size = int(data.get("size", 4))
		self.mode = int(data.get("mode", 0)) % len(MODES)
		self.game = se.Game(size if size in se.SIZES else 4)
		self.newBest = False
		self.anim = None            # (tile, from x, y, to x, y, start time)
		self.pixmaps = {}
		self.drawn = {}
		self.clock = eTimer()
		self.clock.callback.append(self.second)
		self.animTimer = eTimer()
		self.animTimer.callback.append(self.animate)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.slideScale))

	def pic(self, name):
		if name not in self.pixmaps:
			self.pixmaps[name] = loadImage(self.imgDir + name + ".png")
		return self.pixmaps[name]

	def gameStart(self):
		self["boardBack"].show()
		for name in self.tileNames + ["preview"]:
			self[name].hide()
		self.draw()
		self.clock.start(1000, False)

	def gameStop(self):
		self.clock.stop()
		self.animTimer.stop()
		self.store()

	def store(self):
		saveSettings({"size": self.game.n, "mode": self.mode, "best": self.best})

	def second(self):
		game = self.game
		if game.state == game.PLAY and game.started:
			game.time += 1
			self.drawInfo()

	# ---- keys -----------------------------------------------------------
	def keySlide(self, name):
		game = self.game
		if self.anim is not None:
			self.anim = None
			self.animTimer.stop()
			self.draw()
		tile = game.slide_name(name)
		if tile is None:
			return
		_t, (fx, fy), (tx, ty) = game.last
		self.anim = (tile, self.cellXY(fx, fy), self.cellXY(tx, ty), monotonic())
		if game.state == game.SOLVED:
			self.finished()
		self.animTimer.start(20, False)
		self.animate()

	def keyOk(self):
		if self.game.state == self.game.SOLVED:
			self.keyNewGame()

	def keyMode(self):
		self.mode = (self.mode + 1) % len(MODES)
		self.store()
		self.draw()

	def keySize(self):
		i = se.SIZES.index(self.game.n)
		self.game.new_game(se.SIZES[(i + 1) % len(se.SIZES)])
		self.restart()

	def keyNewGame(self):
		self.game.new_game()
		self.restart()

	def restart(self):
		self.anim = None
		self.animTimer.stop()
		self.newBest = False
		self.store()
		self.draw()

	def finished(self):
		game = self.game
		key = str(game.n)
		old = self.best.get(key)
		if old is None or game.moves < old[0] or (game.moves == old[0] and game.time < old[1]):
			self.best[key] = [game.moves, int(game.time)]
			self.newBest = True
		self.store()

	def animate(self):
		if self.anim is None:
			self.animTimer.stop()
			return
		tile, (fx, fy), (tx, ty), start = self.anim
		k = min(1.0, (monotonic() - start) / SLIDE_TIME)
		self.placeTile(tile, fx + (tx - fx) * k, fy + (ty - fy) * k)
		if k >= 1.0:
			self.anim = None
			self.animTimer.stop()
			self.draw()

	# ---- drawing --------------------------------------------------------
	def cellXY(self, x, y):
		n = self.game.n
		T = TILE[n]
		inner = n * T + (n - 1) * GAP
		off = (BOARD - inner) / 2.0
		return BOARD_X + off + x * (T + GAP), BOARD_Y + off + y * (T + GAP)

	def tileKey(self, t):
		n = self.game.n
		return ("n%d_%d" if self.mode == 0 else MODES[self.mode] + "%d_%d") % (n, t)

	def place(self, name, key, x=None, y=None, size=None):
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
		if old is None or old[0] != key:
			if size is not None and self.drawn.get("size_" + name) != size:
				self.drawn["size_" + name] = size
				widget.instance.resize(eSize(self.px(size), self.px(size)))
			widget.instance.setPixmap(self.pic(key))
		if pos is not None and (old is None or old[1] != pos):
			widget.instance.move(ePoint(*pos))
		if old is None or old[0] is None:
			widget.show()

	def placeTile(self, t, x, y):
		self.place("t%d" % t, self.tileKey(t), x, y, TILE[self.game.n])

	def setText(self, name, text):
		if self.drawn.get(name) != text:
			self.drawn[name] = text
			self[name].setText(text)

	def draw(self):
		game = self.game
		n = game.n
		moving = self.anim[0] if self.anim is not None else None
		for t in range(1, max(se.SIZES) ** 2):
			if t >= n * n:
				self.place("t%d" % t, None)
			elif t != moving:
				self.placeTile(t, *self.cellXY(*game.position(t)))
		self.place("preview", None if self.mode == 0 else MODES[self.mode] + "_small", SIDE_X + 320, 80)
		self.drawInfo()

	def drawInfo(self):
		game = self.game
		names = (_("numbers"), _("lake picture"), _("balloon picture"))
		self.setText("board", "%d x %d, %s" % (game.n, game.n, names[self.mode]))
		lines = [_("Moves: %d") % game.moves, _("Time: %s") % timeText(game.time),
			_("Tiles in place: %d / %d") % (game.correct(), game.n * game.n - 1)]
		best = self.best.get(str(game.n))
		if best:
			lines.append(_("Best: %d moves, %s") % (best[0], timeText(best[1])))
		self.setText("info", "\n".join(lines))
		if game.state == game.SOLVED:
			msg = _("Solved!") + ("  " + _("New best!") if self.newBest else "") + "\n" + _("Press OK for a new game")
		else:
			msg = ""
		self.setText("message", msg)
