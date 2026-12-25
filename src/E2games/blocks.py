# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - falling blocks screen (Enigma2 front end for blocks_engine).
from time import monotonic

from enigma import eActionMap, ePoint, eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .registry import gameName
from .drawing import Drawing
from .glide import HELD, LOST_KEY
from .registry import groupName
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, loadImage, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import blocks_engine as be
from . import gamesave, guard
from .storage import loadSettings, readNumber, saveSettings, writeNumber

CELL = 32
BORDER = 8                    # see tools/make_blocks.py
WELL_X, WELL_Y = 480, 40      # well position on a 1280x720 screen
WIDE_X = 300                  # the same for the wide field
HOLD_X, HOLD_Y = 300, 70
WIDE_HOLD = (70, 520)
NEXT_X, NEXT_Y = 830, 70
BOX_W, HOLD_H, NEXT_H = 150, 110, 330
NEXT_SLOT = 110
TICK_MS = 30
MOVE_REPEAT = 0.09            # LEFT / RIGHT held down: seconds for each cell
SCORE_FILE = "/etc/enigma2/e2games_blocks.score"
WIDE_SCORE_FILE = "/etc/enigma2/e2games_blocks_wide.score"
SAVE_FILE = "/etc/enigma2/e2games_blocks.json"

# Linux input key codes
KEY_LEFT, KEY_RIGHT, KEY_DOWN, KEY_UP = 105, 106, 108, 103
KEYS_DROP = (352, 28)         # OK, ENTER
KEY_RED, KEY_GREEN = 398, 399


def openBlocks(session):
	"""Open the game; the other field needs a new screen, so the screen closes
	with a result and is opened again."""
	def closed(*result):
		if result and result[0]:
			guard.startGame(session, openBlocks, "blocks")
	session.openWithCallback(closed, E2Blocks)


def previewCells(piece):
	"""Cells of a piece in spawn orientation, centred in a box (x, y offsets)."""
	cells = be.cells_of(piece, 0)
	rows = [r for r, c in cells]
	cols = [c for r, c in cells]
	w = (max(cols) - min(cols) + 1) * CELL
	h = (max(rows) - min(rows) + 1) * CELL
	ox = (BOX_W - w) / 2.0 - min(cols) * CELL
	oy = (NEXT_SLOT - h) / 2.0 - min(rows) * CELL
	return [(ox + c * CELL, oy + r * CELL) for r, c in cells]


class E2Blocks(Drawing, Screen, HelpableScreen):
	def __init__(self, session):
		self.wide = wide = bool(loadSettings(SAVE_FILE).get("wide"))
		self.cols = cols = be.WIDE if wide else be.COLS
		self.saveName = "blocks_wide" if wide else "blocks"       # each field has its own game and high score
		self.scoreFile = WIDE_SCORE_FILE if wide else SCORE_FILE
		wellX = WIDE_X if wide else WELL_X
		self.holdAt = holdX, holdY = WIDE_HOLD if wide else (HOLD_X, HOLD_Y)
		self.colorKeys = {"red": _("RED: turn the other way"), "green": _("GREEN: hold the piece for later"), "yellow": _("YELLOW: new game"), "blue": _("BLUE: pause")}
		scale, res = screenScale()
		self.wellScale = scale
		self.imgDir = imageFolder("blocks")
		v = self.px
		img = self.imgDir
		parts = ['<screen name="E2Blocks" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="#000000">' % (v(1280), v(720))]
		for png, x, y, w, h in (("wide.png" if wide else "well.png", wellX, WELL_Y, cols * CELL, be.VISIBLE * CELL),
				("hold.png", holdX, holdY, BOX_W, HOLD_H), ("next.png", NEXT_X, NEXT_Y, BOX_W, NEXT_H)):
			parts.append('<ePixmap pixmap="%s%s" position="%d,%d" size="%d,%d" zPosition="1" />' % (
				img, png, v(x - BORDER), v(y - BORDER), v(w + 2 * BORDER), v(h + 2 * BORDER)))

		def cell(name, x, y):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" zPosition="2" alphatest="blend" />' % (
				name, v(x), v(y), v(CELL), v(CELL)))

		def label(name, x, y, w, h, size, color, align="left", valign="center", extra=""):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="#000000" transparent="1" zPosition="5" %s/>' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, extra))

		self.cellNames = []
		for r in range(be.VISIBLE):
			for c in range(cols):
				cell("w%d_%d" % (r, c), wellX + c * CELL, WELL_Y + r * CELL)
				self.cellNames.append("w%d_%d" % (r, c))
		for i in range(4):
			cell("h%d" % i, holdX, holdY)
			self.cellNames.append("h%d" % i)
		for j in range(3):
			for i in range(4):
				cell("q%d_%d" % (j, i), NEXT_X, NEXT_Y)
				self.cellNames.append("q%d_%d" % (j, i))

		label("title", 40, 30, 250, 50, 38, "#ffffff")
		label("game", 40, 80, 250, 36, 26, "#96d7ff")
		label("scoreCaption", 40, 160, 250, 30, 22, "#8088b0")
		label("score", 40, 190, 250, 56, 44, "#ffd23c")
		label("highCaption", 40, 270, 250, 30, 22, "#8088b0")
		label("high", 40, 300, 250, 44, 34, "#ffffff")
		label("levelCaption", 40, 370, 120, 30, 22, "#8088b0")
		label("level", 40, 400, 120, 44, 34, "#ffffff")
		label("linesCaption", 160, 370, 130, 30, 22, "#8088b0")
		label("lines", 160, 400, 130, 44, 34, "#ffffff")
		label("holdCaption", holdX, holdY - 40, BOX_W, 28, 21, "#8088b0", "center")
		label("nextCaption", NEXT_X, NEXT_Y - 40, BOX_W, 28, 21, "#8088b0", "center")
		label("helpCaption", 1010, 30, 250, 36, 26, "#96d7ff")
		label("help", 1010, 80, 250, 620 - keyHeight(self.colorKeys, 250, 18), 18, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, 1010, 700, 250, 18, v))
		label("message", wellX + 10, WELL_Y + 240, cols * CELL - 20, 160, 28, "#ffffff", "center", "center", 'borderWidth="2" borderColor="#000000" ')
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + gameName("blocks"))

		for name in self.cellNames:
			self[name] = Pixmap()
		self["title"] = Label(gameName("blocks"))
		self["game"] = Label(groupName("blocks"))
		self["scoreCaption"] = Label(_("Score"))
		self["score"] = Label("0")
		self["highCaption"] = Label(_("High score"))
		self["high"] = Label("0")
		self["levelCaption"] = Label(_("Level"))
		self["level"] = Label("1")
		self["linesCaption"] = Label(_("Lines"))
		self["lines"] = Label("0")
		self["holdCaption"] = Label(_("Hold"))
		self["nextCaption"] = Label(_("Next"))
		self["helpCaption"] = Label(_("Controls"))
		self["help"] = Label("\n".join((
			_("LEFT / RIGHT: move"),
			_("UP: turn clockwise"),
			_("DOWN: drop faster (hold)"),
			_("OK: drop at once"),
			_("0: wide or normal field"),
			_("EXIT: back to menu"),
			_("HELP: remote control help"),
			"",
			_("Fill whole rows to clear them. The more rows at once, the more points. Every ten rows the blocks fall faster."))))
		keyLabels(self, self.colorKeys)
		self["message"] = Label("")

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyHelpOnly, _("Drop at once")),
			"cancel": (self.keyExit, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (self.keyHelpOnly, _("Move left")),
			"right": (self.keyHelpOnly, _("Move right")),
			"up": (self.keyHelpOnly, _("Turn clockwise")),
			"down": (self.keyHelpOnly, _("Drop faster (hold)")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyHelpOnly, _("Turn the other way")),
			"green": (self.keyHelpOnly, _("Hold the piece for later")),
			"yellow": (self.keyNewGame, _("New game")),
			"blue": (self.keyPause, _("Pause")),
		}, -1)

		self["numberActions"] = HelpableActionMap(self, "NumberActions", {
			"0": (self.keyField, _("Wide or normal field")),
		}, -1)

		self.game = be.Blocks(highscore=readNumber(self.scoreFile), cols=cols)
		self.savedHigh = self.game.highscore
		self.resumed = False
		saved, extra = gamesave.restore(self.saveName, be, be.Blocks)
		if saved is not None and saved.state == saved.PAUSE and saved.cols == cols:
			saved.highscore = max(saved.highscore, self.savedHigh)
			self.resumed = True
			self.game = saved            # the game you left last time
		self.pixmaps = {}
		self.drawn = {}
		self.keysHeld = {}         # key code -> [time of last event, time pressed, time of last move]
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
		return int(round(x * self.wellScale))

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for piece in be.PIECES:
			self.pixmaps[piece] = loadImage(self.imgDir + "cell_%s.png" % piece)
		self.pixmaps["ghost"] = loadImage(self.imgDir + "ghost.png")
		self.pixmaps["flash"] = loadImage(self.imgDir + "flash.png")
		for name in self.cellNames:
			self[name].hide()
		if not self.resumed:
			self.game.new_game()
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
		self.storeHighscore()
		game = self.game
		if game.state in (game.PLAY, game.PAUSE):
			if game.state == game.PLAY:
				game.toggle_pause()
			gamesave.store(self.saveName, game, be)
		else:
			gamesave.forget(self.saveName)

	def storeHighscore(self):
		if self.game.highscore > self.savedHigh:
			self.savedHigh = self.game.highscore
			writeNumber(self.scoreFile, self.savedHigh)

	def keyExit(self):
		self.close()

	def keyField(self):
		saveSettings(SAVE_FILE, {"wide": not self.wide})
		self.close(True)

	def keyNewGame(self):
		self.storeHighscore()
		self.game.new_game()

	def keyPause(self):
		self.game.toggle_pause()

	# ---- keys -----------------------------------------------------------
	def rawKey(self, key, flag):
		# flag: 0 = make, 1 = break, 2 = repeat, 3 = long
		try:
			if not self.execing:
				return 0
			game = self.game
			now = monotonic()
			if key in (KEY_LEFT, KEY_RIGHT, KEY_DOWN):
				# A press moves exactly one cell; a key held down goes on in runFrame().
				if flag == 1:
					self.keysHeld.pop(key, None)
				elif key in self.keysHeld:
					self.keysHeld[key][0] = now
				elif flag == 0:
					self.keysHeld[key] = [now, now, now]
					if key != KEY_DOWN:
						game.move(-1 if key == KEY_LEFT else 1)
				game.set_soft_drop(KEY_DOWN in self.keysHeld)
				return 1
			if key in (KEY_UP, KEY_RED, KEY_GREEN) or key in KEYS_DROP:
				if flag == 0:
					if key == KEY_UP:
						game.rotate(1)
					elif key == KEY_RED:
						game.rotate(-1)
					elif key == KEY_GREEN:
						game.hold()
					elif game.state == game.OVER:
						self.keyNewGame()
					else:
						game.hard_drop()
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
		if not self.execing:
			return
		game = self.game
		for key in list(self.keysHeld):
			held = self.keysHeld[key]
			if now - held[0] > LOST_KEY:
				del self.keysHeld[key]
			elif key != KEY_DOWN and now - held[1] >= HELD and now - held[2] >= MOVE_REPEAT:
				held[2] = now
				game.move(-1 if key == KEY_LEFT else 1)
		game.set_soft_drop(KEY_DOWN in self.keysHeld)
		before = game.state
		game.update(dt)
		if game.state == game.OVER and before != game.OVER:
			self.storeHighscore()
		self.draw()

	# ---- drawing --------------------------------------------------------
	def showCell(self, name, key, x=None, y=None):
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

	def draw(self):
		game = self.game
		paused = game.state == game.PAUSE
		rows = game.display()
		for r in range(be.VISIBLE):
			for c in range(self.cols):
				self.showCell("w%d_%d" % (r, c), None if paused else rows[r][c])
		cells = previewCells(game.held) if game.held and not paused else []
		for i in range(4):
			if i < len(cells):
				self.showCell("h%d" % i, game.held, self.holdAt[0] + cells[i][0], self.holdAt[1] + cells[i][1])
			else:
				self.showCell("h%d" % i, None)
		for j in range(3):
			piece = game.queue[j] if j < len(game.queue) and game.state != game.OVER and not paused else None
			cells = previewCells(piece) if piece else []
			for i in range(4):
				if i < len(cells):
					self.showCell("q%d_%d" % (j, i), piece, NEXT_X + cells[i][0], NEXT_Y + j * NEXT_SLOT + cells[i][1])
				else:
					self.showCell("q%d_%d" % (j, i), None)
		self.setText("score", str(game.score))
		self.setText("high", str(game.highscore))
		self.setText("level", str(game.level))
		self.setText("lines", str(game.lines))
		if game.state == game.OVER:
			msg = _("GAME OVER")
			if game.new_highscore:
				msg += "\n" + _("New high score!")
			msg += "\n" + _("Press OK for a new game")
		elif paused:
			msg = _("Paused") + "\n" + _("Press BLUE to continue")
		else:
			msg = ""
		self.setText("message", msg)
