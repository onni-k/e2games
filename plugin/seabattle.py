# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Sea Battle screen (Enigma2 front end for seabattle_engine).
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
from . import seabattle_engine as se

CELL = 38
GRID_X = (60, 490)            # your sea, the computer's sea (1280x720 screen)
GRID_Y = 160
SHIP_CELLS = sum(se.FLEET)
PANEL_X, PANEL_W = 905, 355
COMPUTER_MS = 750
BG = "#0c1a2c"
SAVE_FILE = "/etc/enigma2/e2games_seabattle.json"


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


class E2SeaBattle(Screen, HelpableScreen):
	def __init__(self, session):
		self.colorKeys = {"red": _("RED: turn the ship"), "green": _("GREEN: place the whole fleet at random"),
			"yellow": _("YELLOW: new game"), "blue": _("BLUE: computer level (new game)")}
		scale, res = screenScale()
		self.seaScale = scale
		self.imgDir = imageFolder("seabattle")
		v = self.px
		n = se.SIZE * CELL
		parts = ['<screen name="E2SeaBattle" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), BG)]
		for b in range(2):
			parts.append('<ePixmap pixmap="%ssea.png" position="%d,%d" size="%d,%d" zPosition="1" />' % (self.imgDir, v(GRID_X[b]), v(GRID_Y), v(n), v(n)))

		def pix(name, z, x=0, y=0):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" zPosition="%d" alphatest="blend" />' % (name, v(x), v(y), v(CELL), v(CELL), z))

		def label(name, x, y, w, h, size, color, align="left", valign="center", extra="", z=8):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" %s/>' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, BG, z, extra))

		for b in range(2):
			for i in range(SHIP_CELLS):
				pix("s%d_%d" % (b, i), 2)
			for r in range(se.SIZE):
				for c in range(se.SIZE):
					pix("m%d_%d_%d" % (b, c, r), 3, GRID_X[b] + c * CELL, GRID_Y + r * CELL)
			for i in range(se.SIZE):
				label("col%d_%d" % (b, i), GRID_X[b] + i * CELL, GRID_Y - 24, CELL, 22, 16, "#8fb4d8", "center")
				label("row%d_%d" % (b, i), GRID_X[b] - 28, GRID_Y + i * CELL, 24, CELL, 16, "#8fb4d8", "right")
			label("sea%d" % b, GRID_X[b], GRID_Y - 62, n, 32, 24, "#ffffff", "center")
			label("left%d" % b, GRID_X[b], GRID_Y + n + 8, n, 56, 19, "#c8d8e8", "center", "top")
		for i in range(max(se.FLEET)):
			pix("pf%d" % i, 5)
		pix("cursor", 5)
		label("title", 20, 8, 400, 50, 38, "#ffffff")
		label("game", 20, 56, 400, 34, 24, "#96d7ff")
		label("status", PANEL_X, 30, PANEL_W, 90, 24, "#ffd23c", valign="top")
		label("info", PANEL_X, 128, PANEL_W, 80, 19, "#c8cce0", valign="top")
		label("helpCaption", PANEL_X, 216, PANEL_W, 32, 22, "#96d7ff")
		label("help", PANEL_X, 252, PANEL_W, 700 - 252 - keyHeight(self.colorKeys, PANEL_W, 16), 16, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, PANEL_X, 700, PANEL_W, 16, v, BG))
		label("message", PANEL_X, 30, PANEL_W, 90, 26, "#ffffff", valign="top")
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Sea Battle"))

		self.pixNames = ["s%d_%d" % (b, i) for b in range(2) for i in range(SHIP_CELLS)]
		self.pixNames += ["m%d_%d_%d" % (b, c, r) for b in range(2) for r in range(se.SIZE) for c in range(se.SIZE)]
		self.pixNames += ["pf%d" % i for i in range(max(se.FLEET))] + ["cursor"]
		for name in self.pixNames:
			self[name] = Pixmap()
		for b in range(2):
			for i in range(se.SIZE):
				self["col%d_%d" % (b, i)] = Label("ABCDEFGHIJ"[i])
				self["row%d_%d" % (b, i)] = Label(str(i + 1))
			self["sea%d" % b] = Label(_("Your sea") if b == 0 else _("The computer's sea"))
			self["left%d" % b] = Label("")
		self["title"] = Label("E2games")
		self["game"] = Label(_("Sea Battle"))
		self["status"] = Label("")
		self["info"] = Label("")
		self["helpCaption"] = Label(_("Controls"))
		self["help"] = Label("\n".join((
			_("Arrows: move the ship / the aim"),
			_("OK: put the ship down / fire"),
			_("EXIT: back to menu"),
			"",
			_("Ships may not touch each other,"),
			_("not even at the corners."),
			_("A hit gives another shot."),
			_("The water round a sunk ship"),
			_("is marked for you."))))
		keyLabels(self, self.colorKeys)
		self["message"] = Label("")

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Put the ship down / fire")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keyMove(-1, 0), _("Left")),
			"right": (lambda: self.keyMove(1, 0), _("Right")),
			"up": (lambda: self.keyMove(0, -1), _("Up")),
			"down": (lambda: self.keyMove(0, 1), _("Down")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyRotate, _("Turn the ship")),
			"green": (self.keyRandom, _("Place the whole fleet at random")),
			"yellow": (self.keyNewGame, _("New game")),
			"blue": (self.keyLevel, _("Computer level (new game)")),
		}, -1)

		data = loadSettings()
		self.game = se.Game(level=int(data.get("level", 1)) % len(se.LEVELS))
		wins = data.get("wins", [0, 0])
		if isinstance(wins, list) and len(wins) == 2:
			self.game.wins = [int(wins[0]), int(wins[1])]
		self.anchor = (0, 0)        # where the ship being placed starts
		self.horizontal = True
		self.aim = (4, 4)
		self.pixmaps = {}
		self.drawn = {}
		self.timer = eTimer()
		self.timer.callback.append(self.computerShoots)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.seaScale))

	def pic(self, name):
		if name not in self.pixmaps:
			self.pixmaps[name] = loadImage(self.imgDir + name + ".png")
		return self.pixmaps[name]

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in self.pixNames:
			self[name].hide()
		self.advance()

	def gameStop(self):
		self.timer.stop()
		self.store()

	def store(self):
		saveSettings({"level": self.game.level, "wins": self.game.wins})

	def advance(self):
		game = self.game
		if game.state == game.PLAY and game.turn == 1:
			self.timer.start(COMPUTER_MS, True)
		self.draw()

	def computerShoots(self):
		try:
			game = self.game
			if game.state != game.PLAY or game.turn != 1:
				return
			game.shoot(game.computer_target())
			if game.state == game.OVER:
				self.store()
			self.advance()
		except Exception:
			import traceback
			traceback.print_exc()

	# ---- keys -----------------------------------------------------------
	def shipLength(self):
		return se.FLEET[self.game.placing]

	def fitAnchor(self):
		"""Keep the ship being placed inside the sea."""
		c, r = self.anchor
		length = self.shipLength()
		maxc = se.SIZE - (length if self.horizontal else 1)
		maxr = se.SIZE - (1 if self.horizontal else length)
		self.anchor = (max(0, min(maxc, c)), max(0, min(maxr, r)))

	def keyMove(self, dc, dr):
		game = self.game
		if game.state == game.PLACE:
			self.anchor = (self.anchor[0] + dc, self.anchor[1] + dr)
			self.fitAnchor()
		elif game.state == game.PLAY and game.turn == 0:
			self.aim = ((self.aim[0] + dc) % se.SIZE, (self.aim[1] + dr) % se.SIZE)
		self.draw()

	def keyRotate(self):
		if self.game.state == self.game.PLACE:
			self.horizontal = not self.horizontal
			self.fitAnchor()
			self.draw()

	def keyOk(self):
		game = self.game
		if game.state == game.OVER:
			self.keyNewGame()
		elif game.state == game.PLACE:
			if game.place_next(self.anchor[0], self.anchor[1], self.horizontal) and game.state == game.PLACE:
				self.fitAnchor()
			self.advance()
		elif game.state == game.PLAY and game.turn == 0:
			if game.shoot(self.aim) is not None:
				if game.state == game.OVER:
					self.store()
				self.advance()

	def keyRandom(self):
		if self.game.state == self.game.PLACE:
			self.game.place_all_random()
			self.advance()

	def keyNewGame(self):
		self.timer.stop()
		self.game.new_game()
		self.anchor = (0, 0)
		self.horizontal = True
		self.store()
		self.advance()

	def keyLevel(self):
		self.game.level = (self.game.level + 1) % len(se.LEVELS)
		self.game.wins = [0, 0]
		self.keyNewGame()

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

	def cellXY(self, b, cell):
		return GRID_X[b] + cell[0] * CELL, GRID_Y + cell[1] * CELL

	def drawShips(self, b, show_all):
		board = self.game.boards[b]
		k = 0
		for ship in board.ships:
			if not (show_all or ship.sunk()):
				continue
			n = len(ship.cells)
			for i, cell in enumerate(ship.cells):
				kind = "start" if i == 0 else ("end" if i == n - 1 else "mid")
				key = "%s%s_%s" % ("wreck_" if ship.sunk() else "", "h" if ship.horizontal else "v", kind)
				self.place("s%d_%d" % (b, k), key, *self.cellXY(b, cell))
				k += 1
		for i in range(k, SHIP_CELLS):
			self.place("s%d_%d" % (b, i), None)

	def draw(self):
		game = self.game
		over = game.state == game.OVER
		self.drawShips(0, True)
		self.drawShips(1, over)               # the computer's ships show when sunk or at the end
		for b in range(2):
			shots = game.boards[b].shots
			for r in range(se.SIZE):
				for c in range(se.SIZE):
					mark = shots.get((c, r))
					key = {se.MISS: "miss", se.HIT: "hit", se.AROUND: "around"}.get(mark)
					if key == "hit" and game.boards[b].ship_at((c, r)).sunk():
						key = None                     # the wreck picture shows it
					self.place("m%d_%d_%d" % (b, c, r), key)
		# placing: frames over the cells the ship would take
		placing = game.state == game.PLACE
		if placing:
			length = self.shipLength()
			ok = game.boards[0].can_place(length, self.anchor[0], self.anchor[1], self.horizontal)
			cells = se.ship_cells(length, self.anchor[0], self.anchor[1], self.horizontal)
		else:
			cells = []
		for i in range(max(se.FLEET)):
			if i < len(cells):
				self.place("pf%d" % i, "good" if ok else "bad", *self.cellXY(0, cells[i]))
			else:
				self.place("pf%d" % i, None)
		if game.state == game.PLAY and game.turn == 0:
			self.place("cursor", "cursor", *self.cellXY(1, self.aim))
		else:
			self.place("cursor", None)
		# texts
		for b in range(2):
			left = game.boards[b].afloat() if game.state != game.PLACE or b == 1 else []
			if game.state == game.PLACE and b == 0:
				text = _("Ships to place: %s") % " ".join(str(n) for n in se.FLEET[game.placing:])
			else:
				text = _("Ships afloat: %d") % len(left) + ("  (%s)" % " ".join(str(n) for n in sorted(left, reverse=True)) if left else "")
			self.setText("left%d" % b, text)
		levels = (_("easy"), _("normal"))
		self.setText("info", _("Level: %s") % levels[game.level] + "\n" + _("Games won: you %d, computer %d") % (game.wins[0], game.wins[1]))
		names = {se.MISS: _("miss"), se.HIT: _("hit!"), "sunk": _("hit and sunk!")}
		message = ""
		if placing:
			status = _("Place your ship of %d") % self.shipLength()
			if not ok:
				status += "\n" + _("It cannot go here")
		elif game.state == game.PLAY:
			lines = []
			if game.last[1]:
				cell, result = game.last[1]
				lines.append(_("Computer: %s - %s") % ("ABCDEFGHIJ"[cell[0]] + str(cell[1] + 1), names[result]))
			if game.last[0]:
				cell, result = game.last[0]
				lines.append(_("You: %s - %s") % ("ABCDEFGHIJ"[cell[0]] + str(cell[1] + 1), names[result]))
			lines.append(_("Your turn: aim and press OK") if game.turn == 0 else _("The computer is aiming..."))
			status = "\n".join(lines)
		else:
			status = ""
			message = (_("You win!") if game.winner == 0 else _("The computer wins")) + "\n" + _("Press OK for a new game")
		self.setText("status", status)
		self.setText("message", message)
