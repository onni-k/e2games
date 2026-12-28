# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - four in a row screen (Enigma2 front end for four_engine).
import json

from enigma import ePoint, eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .registry import gameName
from .drawing import Drawing
from .registry import groupName
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, loadImage, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import four_engine as fe
from . import gamesave
from .seats import COMPUTER, REMOTE, Plan, Seats
from .storage import loadSettings, saveSettings

CELL = 80
PAD = 16                      # see tools/make_four.py
BOARD_X, BOARD_Y = 344, 168   # board image on a 1280x720 screen
CURSOR_Y = BOARD_Y - CELL - 4
LEFT_X, LEFT_W = 40, 280
RIGHT_X, RIGHT_W = 965, 285
TICK_MS = 25
FALL_ACCEL = 5000.0           # pixels per second squared (1280x720 pixels)
THINK_DELAY_MS = 350          # the computer waits a moment before it plays
SAVE_FILE = "/etc/enigma2/e2games_four.json"
DISC_NAME = {fe.RED: "red", fe.YELLOW: "yellow"}


def cellPos(c, r):
	"""Top-left corner of the disc picture for column c, row r (row 0 = bottom)."""
	return BOARD_X + PAD + c * CELL, BOARD_Y + PAD + (fe.ROWS - 1 - r) * CELL


class E2Four(Seats, Drawing, Screen, HelpableScreen):
	NAME = "four"

	def __init__(self, session):
		self.colorKeys = {"red": _("RED: computer level (starts a new game)"), "green": _("GREEN: players (new game)"), "yellow": _("YELLOW: new game")}
		scale, res = screenScale()
		self.boardScale = scale
		self.imgDir = imageFolder("four")
		v = self.px
		img = self.imgDir
		bw, bh = fe.COLS * CELL + 2 * PAD, fe.ROWS * CELL + 2 * PAD
		parts = ['<screen name="E2Four" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="#0a0f24">' % (v(1280), v(720)),
			'<ePixmap pixmap="%sboard.png" position="%d,%d" size="%d,%d" zPosition="3" alphatest="blend" />' % (img, v(BOARD_X), v(BOARD_Y), v(bw), v(bh))]
		for c in range(fe.COLS):
			for r in range(fe.ROWS):
				x, y = cellPos(c, r)
				parts.append('<widget name="d%d_%d" position="%d,%d" size="%d,%d" zPosition="2" alphatest="blend" />' % (c, r, v(x), v(y), v(CELL), v(CELL)))
		for i in range(4):
			parts.append('<widget name="ring%d" position="0,0" size="%d,%d" zPosition="4" alphatest="blend" />' % (i, v(CELL), v(CELL)))
		parts.append('<widget name="falling" position="0,0" size="%d,%d" zPosition="2" alphatest="blend" />' % (v(CELL), v(CELL)))
		parts.append('<widget name="cursor" position="%d,%d" size="%d,%d" zPosition="4" alphatest="blend" />' % (v(BOARD_X + PAD), v(CURSOR_Y), v(CELL), v(CELL)))

		def label(name, x, y, w, h, size, color, align="left", valign="center", extra=""):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="#0a0f24" transparent="1" zPosition="5" %s/>' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, extra))

		label("title", LEFT_X, 30, LEFT_W, 50, 38, "#ffffff")
		label("game", LEFT_X, 80, LEFT_W, 36, 26, "#96d7ff")
		label("opponent", LEFT_X, 150, LEFT_W, 86, 20, "#c8cce0", valign="top")
		label("statsCaption", LEFT_X, 240, LEFT_W, 30, 22, "#8088b0")
		label("stats", LEFT_X, 272, LEFT_W, 120, 24, "#ffffff", valign="top")
		label("status", LEFT_X, 430, LEFT_W, 130, 26, "#ffd23c", valign="top")
		label("helpCaption", RIGHT_X, 30, RIGHT_W, 36, 26, "#96d7ff")
		label("help", RIGHT_X, 80, RIGHT_W, 620 - keyHeight(self.colorKeys, RIGHT_W, 18), 18, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, RIGHT_X, 700, RIGHT_W, 18, v, "#0a0f24"))
		label("message", BOARD_X + 40, BOARD_Y + 150, bw - 80, 180, 30, "#ffffff", "center", "center", 'borderWidth="2" borderColor="#000000" ')
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + gameName("four"))

		for c in range(fe.COLS):
			for r in range(fe.ROWS):
				self["d%d_%d" % (c, r)] = Pixmap()
		for i in range(4):
			self["ring%d" % i] = Pixmap()
		self["falling"] = Pixmap()
		self["cursor"] = Pixmap()
		self["title"] = Label(gameName("four"))
		self["game"] = Label(groupName("four"))
		self["opponent"] = Label("")
		self["statsCaption"] = Label("")
		self["stats"] = Label("")
		self["status"] = Label("")
		self["helpCaption"] = Label(_("Controls"))
		self["help"] = Label("\n".join((
			_("LEFT / RIGHT: choose a column"),
			_("OK: drop the disc"),
			_("EXIT: back to menu"),
			_("HELP: remote control help"),
			"",
			_("Get four of your discs in a row - across, up and down or diagonally - before your opponent does. The players take turns to start."))))
		keyLabels(self, self.colorKeys)
		self["message"] = Label("")

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Drop the disc")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keyMove(-1), _("Column to the left")),
			"right": (lambda: self.keyMove(1), _("Column to the right")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyLevel, _("Computer level (starts a new game)")),
			"green": (self.openSeats, _("Players (new game)")),
			"yellow": (self.openSeats, _("New game")),
		}, -1)

		data = loadSettings(SAVE_FILE)
		self.settings = data
		if "seats" not in data:                       # the settings of older versions
			data["seats"] = [REMOTE, REMOTE if data.get("two") else COMPUTER]
		level = int(data.get("level", 1)) % len(fe.LEVELS)
		self.allStats = data.get("stats", {})
		saved, extra = gamesave.restore("four", fe, fe.Game)
		if saved is not None and saved.state == saved.PLAY:
			self.game = saved            # the game you left last time
		else:
			self.game = fe.Game(level=level, two_players=self.seats()[1] != COMPUTER)
		self.useStats()
		self.saved = None
		self.pixmaps = {}
		self.drawn = {}
		self.fall = None            # [column, row, disc, y, speed] while a disc falls
		self.animTimer = eTimer()
		self.animTimer.callback.append(self.tick)
		self.thinkTimer = eTimer()
		self.thinkTimer.callback.append(self.computerPlays)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.boardScale))

	def useStats(self):
		key = str(self.game.level)
		stats = self.allStats.get(key)
		if not isinstance(stats, dict):
			stats = {}
		for k in ("win", "loss", "draw"):
			stats[k] = int(stats.get(k, 0))
		self.allStats[key] = stats
		self.game.stats = stats

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in ("red", "yellow", "ring"):
			self.pixmaps[name] = loadImage(self.imgDir + name + ".png")
		for c in range(fe.COLS):
			for r in range(fe.ROWS):
				self["d%d_%d" % (c, r)].hide()
		for i in range(4):
			self["ring%d" % i].instance.setPixmap(self.pixmaps["ring"])
			self["ring%d" % i].hide()
		self["falling"].hide()
		self.startSeats()
		self.store()
		self.draw()
		self.nextTurn()

	def gameStop(self):
		self.animTimer.stop()
		self.thinkTimer.stop()
		# a disc still falling is not on the board yet: it is played again
		self.store()
		game = self.game
		if game.state == game.PLAY and game.board.moves:
			gamesave.store("four", game, fe)
		else:
			gamesave.forget("four")

	def store(self):
		game = self.game
		data = {"level": game.level, "two": game.two_players, "stats": self.allStats, "seats": self.settings.get("seats")}
		if data != self.saved:
			self.saved = json.loads(json.dumps(data))
			saveSettings(SAVE_FILE, data)

	def busy(self):
		return self.fall is not None or self.game.computer_turn()

	# ---- keys -----------------------------------------------------------
	def keyMove(self, step):
		if self.game.state == self.game.PLAY and not self.busy():
			self.game.move_cursor(step)
			self.draw()

	def keyOk(self):
		game = self.game
		if game.state == game.OVER:
			self.keyNewGame()
		elif not self.busy() and game.board.can_drop(game.cursor):
			self.dropDisc(game.cursor)

	def restart(self):
		self.thinkTimer.stop()
		self.animTimer.stop()
		self.fall = None
		self["falling"].hide()
		self.store()
		self.draw()
		self.nextTurn()

	def keyNewGame(self):
		self.thinkTimer.stop()
		self.game.new_game()
		self.restart()

	def keyLevel(self):
		game = self.game
		game.level = (game.level + 1) % len(fe.LEVELS)
		self.useStats()
		game.new_game(first=fe.RED)
		self.restart()

	# ---- the players: seat 1 red, seat 2 yellow --------------------------
	def seatPlan(self):
		return Plan(2, 2, [REMOTE, COMPUTER], first=(REMOTE,))

	def gameTitle(self):
		return gameName("four")

	def useSeats(self, kinds):
		game = self.game
		game.two_players = kinds[1] != COMPUTER
		game.new_game(first=fe.RED)
		self.restart()

	def turnSeat(self):
		game = self.game
		if game.state != game.PLAY or self.busy():
			return None
		return 0 if game.turn == fe.RED else 1

	def colourName(self, disc):
		name = self.phoneName(0 if disc == fe.RED else 1)
		colour = _("Red") if disc == fe.RED else _("Yellow")
		return "%s (%s)" % (colour, name) if name else colour

	# ---- turns ----------------------------------------------------------
	def nextTurn(self):
		if self.game.computer_turn():
			self.draw()
			self.thinkTimer.start(THINK_DELAY_MS, True)

	def computerPlays(self):
		try:
			game = self.game
			if not game.computer_turn() or self.fall is not None:
				return
			column = game.computer_move()
			if column is not None:
				game.cursor = column
				self.dropDisc(column)
		except Exception:
			import traceback
			traceback.print_exc()

	def dropDisc(self, column):
		game = self.game
		disc = game.turn
		row = len(game.board.cols[column])
		x, y = cellPos(column, fe.ROWS)
		self.fall = [column, row, disc, float(y), 0.0]
		widget = self["falling"]
		widget.instance.setPixmap(self.pixmaps[DISC_NAME[disc]])
		widget.instance.move(ePoint(self.px(x), self.px(y)))
		widget.show()
		self.draw()
		self.animTimer.start(TICK_MS, False)

	def tick(self):
		try:
			fall = self.fall
			if fall is None:
				self.animTimer.stop()
				return
			column, row, disc, y, speed = fall
			dt = TICK_MS / 1000.0
			speed += FALL_ACCEL * dt
			y += speed * dt
			target = cellPos(column, row)[1]
			if y >= target:
				self.animTimer.stop()
				self.fall = None
				self["falling"].hide()
				self.game.play(column)
				self.store()
				self.draw()
				self.nextTurn()
				return
			fall[3], fall[4] = y, speed
			self["falling"].instance.move(ePoint(self.px(cellPos(column, row)[0]), self.px(int(y))))
		except Exception:
			import traceback
			traceback.print_exc()
			self.animTimer.stop()
			self.fall = None

	# ---- drawing --------------------------------------------------------
	def draw(self):
		game = self.game
		board = game.board
		for c in range(fe.COLS):
			for r in range(fe.ROWS):
				disc = board.at(c, r)
				key = ("d", c, r)
				if self.drawn.get(key) == disc:
					continue
				self.drawn[key] = disc
				widget = self["d%d_%d" % (c, r)]
				if disc:
					widget.instance.setPixmap(self.pixmaps[DISC_NAME[disc]])
					widget.show()
				else:
					widget.hide()
		line = game.line or []
		for i in range(4):
			if i < len(line):
				x, y = cellPos(*line[i])
				self["ring%d" % i].instance.move(ePoint(self.px(x), self.px(y)))
				self["ring%d" % i].show()
			else:
				self["ring%d" % i].hide()
		# the disc waiting above the board, in the colour of whoever plays next
		cursor = self["cursor"]
		if game.state == game.PLAY and self.fall is None:
			cursor.instance.setPixmap(self.pixmaps[DISC_NAME[game.turn]])
			cursor.instance.move(ePoint(self.px(BOARD_X + PAD + game.cursor * CELL), self.px(CURSOR_Y)))
			cursor.show()
		else:
			cursor.hide()

		levels = (_("easy"), _("normal"), _("hard"))
		if game.two_players:
			self.setText("opponent", _("Two players") + "\n" + _("Both players use the same remote"))
			self.setText("statsCaption", "")
			self.setText("stats", "")
		else:
			self.setText("opponent", _("Against the computer") + "\n" + _("Level: %s") % levels[game.level])
			self.setText("statsCaption", _("Results on this level"))
			s = game.stats
			self.setText("stats", "%s %d\n%s %d\n%s %d" % (_("Won:"), s["win"], _("Lost:"), s["loss"], _("Draw:"), s["draw"]))
		red, yellow = (self.colourName(fe.RED), self.colourName(fe.YELLOW)) if game.two_players else (_("You (red)"), _("Computer (yellow)"))
		if game.state == game.OVER:
			self.setText("status", "")
			if game.winner == fe.EMPTY:
				msg = _("Draw!")
			elif game.two_players:
				msg = _("%s wins!") % self.colourName(game.winner)
			else:
				msg = _("You win!") if game.winner == fe.RED else _("The computer wins")
			self.setText("message", msg + "\n" + _("Press OK for a new game"))
		else:
			self.setText("message", "")
			if game.computer_turn():
				self.setText("status", _("The computer is thinking..."))
			else:
				self.setText("status", _("Turn: %s") % (red if game.turn == fe.RED else yellow))
