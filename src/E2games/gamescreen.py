# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - the common part of the newer game screens: the side panel with the
# title, status, help and colour keys, the message box, drawing only what has
# changed, timers, settings and the saved game.
#
# A game is a subclass with
#   NAME      id of the game: picture folder, settings and saved game
#   ENGINE    its engine module, GAME_CLASS the class in it that is saved
#   build()   makes self.game and adds the widgets with pix(), label(), box()
#   draw()    shows self.game
#   helpLines(), colourKeys(), and key functions: keyOk(), keyMove(dx, dy),
#   keyNumber(n), step() for the timer started with later(ms)
# All places are for a 1280x720 screen; the board uses x = 30 to 890.
from enigma import ePoint, eSize, eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from . import gamesave
from . import theme
from .drawing import Drawing
from .screenscale import screenScale
from .imageload import PLUGIN_DIR, attachSkinImages, imageFolder, loadImage, loadScaled, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from .storage import loadSettings, saveSettings

SIDE_X, SIDE_W = 920, 334
HELP_SIZE = 17
COLOURS = ("red", "green", "yellow", "blue")


class GameScreen(Drawing, Screen, HelpableScreen):
	NAME = ""
	ENGINE = None
	GAME_CLASS = None
	BG = theme.BG
	NUMBERS = False               # number keys are used
	INFO_H = 150                  # height of the info text under the title

	def __init__(self, session):
		self.uiScale, res = screenScale()
		self.parts, self.pixNames, self.labelNames = [], [], []
		self.drawn = {}
		self.settings = loadSettings(self.settingsFile())
		self.messageArea = (190, 270, 540, 150)
		self.build()
		keys = self.colourKeys()
		texts = {c: "%s: %s" % (self.keyName(c), keys[c][0]) for c in keys}
		v = self.px
		bg = self.BG
		self.label("title", SIDE_X, 24, SIDE_W, 46, 34, theme.TEXT)
		self.label("sub", SIDE_X, 70, SIDE_W, 30, 21, theme.CAPTION)
		self.label("info", SIDE_X, 108, SIDE_W, self.INFO_H, 20, theme.SOFT, valign="top")
		self.label("status", SIDE_X, 112 + self.INFO_H, SIDE_W, 58, 21, theme.GOLD, valign="top")
		top = 176 + self.INFO_H
		self.label("helpCaption", SIDE_X, top, SIDE_W, 30, 22, theme.CAPTION)
		bottom = 700 - keyHeight(texts, SIDE_W, HELP_SIZE)
		self.label("help", SIDE_X, top + 32, SIDE_W, max(40, bottom - top - 32), HELP_SIZE, theme.SOFT, valign="top")
		self.parts.append(keySkin(texts, SIDE_X, 700, SIDE_W, HELP_SIZE, v, bg))
		x, y, w, h = self.messageArea
		self.box("messageEdge", x - 3, y - 3, w + 6, h + 6, theme.LINE, 58)
		self.box("messageBack", x, y, w, h, theme.PANEL, 59)
		self.label("message", x + 12, y + 6, w - 24, h - 12, 27, theme.TEXT, "center", z=60)
		self.skin = '<screen name="%s" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">\n%s\n</screen>' % (
			type(self).__name__, v(1280), v(720), bg, "\n".join(self.parts))
		self.skin, late = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, late)
		HelpableScreen.__init__(self)
		title = self.gameTitle()
		self.setTitle("E2games - " + title)
		for name in self.pixNames:
			self[name] = Pixmap()
		for name in self.labelNames:
			self[name] = Label("")
		self["title"].setText(title)
		self["helpCaption"].setText(_("Controls"))
		self["help"].setText("\n".join(self.helpLines()))
		keyLabels(self, texts)
		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Select / go on")),
			"cancel": (self.keyExit, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keyMove(-1, 0), _("Left")),
			"right": (lambda: self.keyMove(1, 0), _("Right")),
			"up": (lambda: self.keyMove(0, -1), _("Up")),
			"down": (lambda: self.keyMove(0, 1), _("Down")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {c: (func, text[:1].upper() + text[1:]) for c, (text, func) in keys.items()}, -1)
		if self.NUMBERS:
			self["numberActions"] = HelpableActionMap(self, "NumberActions",
				{str(n): (lambda n=n: self.keyNumber(n), _("Choose by number")) for n in range(10)}, -1)
		self.stepTimer = eTimer()
		self.stepTimer.callback.append(self.timerStep)
		self.repeating = False
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	# ---- to be filled in by the games ----------------------------------
	def build(self):
		raise NotImplementedError

	def draw(self):
		raise NotImplementedError

	def gameTitle(self):
		from .registry import gameName
		return gameName(self.NAME)

	def helpLines(self):
		return []

	def colourKeys(self):
		"""{colour: (text, function)}"""
		return {}

	def keyOk(self):
		pass

	def keyMove(self, dx, dy):
		pass

	def keyNumber(self, n):
		pass

	def keyExit(self):
		self.close()

	def step(self):
		pass

	def finished(self):
		"""True when the game is over and need not be kept."""
		return False

	def started(self):
		"""Called once when the screen is up."""

	# ---- skin -------------------------------------------------------------
	def px(self, x):
		return int(round(x * self.uiScale))

	def rect(self, x, y, w, h):
		v = self.px
		return 'position="%d,%d" size="%d,%d"' % (v(x), v(y), v(w), v(h))

	def pix(self, name, x, y, w, h, z=3):
		self.parts.append('<widget name="%s" %s zPosition="%d" alphatest="blend" />' % (name, self.rect(x, y, w, h), z))
		self.pixNames.append(name)

	def label(self, name, x, y, w, h, size, colour, align="left", valign="center", z=8, bg=None):
		self.parts.append('<widget name="%s" %s font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" />' % (
			name, self.rect(x, y, w, h), self.px(size), align, valign, colour, bg or self.BG, z))
		self.labelNames.append(name)

	def box(self, name, x, y, w, h, colour, z=1):
		self.parts.append('<widget name="%s" %s font="Regular;10" backgroundColor="%s" zPosition="%d" />' % (name, self.rect(x, y, w, h), colour, z))
		self.labelNames.append(name)

	@staticmethod
	def keyName(colour):
		return {"red": _("RED"), "green": _("GREEN"), "yellow": _("YELLOW"), "blue": _("BLUE")}[colour]

	# ---- settings and the saved game ---------------------------------------
	def settingsFile(self):
		return "/etc/enigma2/e2games_%s.json" % self.NAME

	def savedGame(self):
		"""The game that was left last time, or None."""
		return gamesave.restore(self.NAME, self.ENGINE, self.GAME_CLASS)[0]

	def gameStart(self):
		for name in self.pixNames + ["message", "messageBack", "messageEdge"]:
			self[name].hide()
		self.started()
		self.draw()

	def keep(self):
		"""Write the settings now: a record does not wait until the game is closed."""
		saveSettings(self.settingsFile(), self.settings)

	def gameStop(self):
		self.stepTimer.stop()
		self.keep()
		if self.finished():
			gamesave.forget(self.NAME)
		else:
			gamesave.store(self.NAME, self.game, self.ENGINE)

	# ---- timer --------------------------------------------------------------
	def later(self, ms):
		self.repeating = False
		self.pace = None
		self.stepTimer.start(int(ms), True)

	def repeat(self, ms):
		self.repeating = True
		if ms <= 100:                 # moving pictures
			self.runTimer(self.stepTimer, ms)
		else:
			self.pace = None
			self.stepTimer.start(int(ms), False)

	def timerStep(self):
		"""The game stands still while another screen is open over it (the
		help, a message, standby)."""
		if self.execing:
			self.step()
		elif not self.repeating:
			self.stepTimer.start(300, True)

	# ---- drawing --------------------------------------------------------------
	def pic(self, name):
		# "cards/back" is a picture of another folder, "back" one of this game;
		# "back:60" or "back:60x90" is the picture in another size (on a 1280x720 screen)
		path, _colon, size = name.partition(":")
		if "/" not in path:
			path = self.NAME + "/" + path
		if size:
			w, h = self.sizeOf(name)
			return loadScaled("%s/images/wqhd/%s.png" % (PLUGIN_DIR, path), self.px(w), self.px(h))
		return loadImage(imageFolder() + path + ".png")

	def sizeOf(self, key):
		size = key.partition(":")[2].split("x")
		return (int(size[0]), int(size[-1])) if size[0] else None

	def moveBox(self, name, x, y, w=None, h=None):
		state = (x, y, w, h)
		if self.drawn.get("at_" + name) != state:
			self.drawn["at_" + name] = state
			self[name].instance.move(ePoint(self.px(x), self.px(y)))
			if w is not None:
				self[name].instance.resize(eSize(self.px(w), self.px(h)))

	def side(self, sub="", info=(), status=""):
		self.setText("sub", sub)
		self.setText("info", "\n".join(info))
		self.setText("status", status)

	def message(self, text=""):
		self.setText("message", text)
		for name in ("message", "messageBack", "messageEdge"):
			self.setShown(name, bool(text))
