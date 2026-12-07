# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - chess screen (Enigma2 front end for chess_engine).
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
from . import chess_engine as ce

SQ = 76
BOARD_X, BOARD_Y = 336, 56    # board on a 1280x720 screen
LEFT_X, LEFT_W = 30, 270
RIGHT_X, RIGHT_W = 975, 280
DOTS = 28                     # most moves one piece can have is 27
THINK_DELAY_MS = 300
SAVE_FILE = "/etc/enigma2/e2games_chess.json"
PROMOTIONS = "QRBN"


def loadGame():
	try:
		with open(SAVE_FILE) as f:
			return dict(json.load(f))
	except Exception:
		return {}


def saveGame(data):
	try:
		with open(SAVE_FILE, "w") as f:
			json.dump(data, f)
	except Exception:
		pass


class E2Chess(Screen, HelpableScreen):
	def __init__(self, session):
		self.colorKeys = {"red": _("RED: take back a move"), "green": _("GREEN: opponent (computer level / two players)"),
			"yellow": _("YELLOW: new game"), "blue": _("BLUE: play with white / black (new game)")}
		scale, res = screenScale()
		self.boardScale = scale
		self.imgDir = imageFolder("chess")
		v = self.px
		bg = "#141a2a"
		parts = ['<screen name="E2Chess" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), bg),
			'<ePixmap pixmap="%sboard.png" position="%d,%d" size="%d,%d" zPosition="1" />' % (self.imgDir, v(BOARD_X), v(BOARD_Y), v(8 * SQ), v(8 * SQ))]

		def pix(name, z):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" zPosition="%d" alphatest="blend" />' % (name, v(BOARD_X), v(BOARD_Y), v(SQ), v(SQ), z))

		for name in ("last0", "last1", "check", "selected"):
			pix(name, 2)
		for i in range(64):
			parts.append('<widget name="p%d" position="%d,%d" size="%d,%d" zPosition="3" alphatest="blend" />' % (
				i, v(BOARD_X + (i % 8) * SQ), v(BOARD_Y + (i // 8) * SQ), v(SQ), v(SQ)))
		for i in range(DOTS):
			pix("dot%d" % i, 4)
		pix("cursor", 5)

		def label(name, x, y, w, h, size, color, align="left", valign="center", extra=""):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="6" %s/>' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, bg, extra))

		for i in range(8):
			label("file%d" % i, BOARD_X + i * SQ, BOARD_Y + 8 * SQ, SQ, 26, 18, "#8088b0", "center")
			label("rank%d" % i, BOARD_X - 26, BOARD_Y + i * SQ, 22, SQ, 18, "#8088b0", "center")
		label("title", LEFT_X, 30, LEFT_W, 50, 38, "#ffffff")
		label("game", LEFT_X, 80, LEFT_W, 36, 26, "#96d7ff")
		label("opponent", LEFT_X, 130, LEFT_W, 56, 20, "#c8cce0", valign="top")
		label("status", LEFT_X, 192, LEFT_W, 64, 24, "#ffd23c", valign="top")
		label("movesCaption", LEFT_X, 262, LEFT_W, 30, 22, "#8088b0")
		label("moves", LEFT_X, 294, LEFT_W, 400, 20, "#ffffff", valign="top")
		label("helpCaption", RIGHT_X, 30, RIGHT_W, 36, 26, "#96d7ff")
		label("help", RIGHT_X, 80, RIGHT_W, 620 - keyHeight(self.colorKeys, RIGHT_W, 18), 18, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, RIGHT_X, 700, RIGHT_W, 18, v, bg))
		label("message", BOARD_X + 60, BOARD_Y + 3 * SQ, 8 * SQ - 120, 2 * SQ, 28, "#ffffff", "center", "center", 'borderWidth="2" borderColor="#000000" ')
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Chess"))

		for name in ("last0", "last1", "check", "selected", "cursor"):
			self[name] = Pixmap()
		for i in range(64):
			self["p%d" % i] = Pixmap()
		for i in range(DOTS):
			self["dot%d" % i] = Pixmap()
		for i in range(8):
			self["file%d" % i] = Label("")
			self["rank%d" % i] = Label("")
		self["title"] = Label("E2games")
		self["game"] = Label(_("Chess"))
		self["opponent"] = Label("")
		self["status"] = Label("")
		self["movesCaption"] = Label(_("Moves"))
		self["moves"] = Label("")
		self["helpCaption"] = Label(_("Controls"))
		self["help"] = Label("\n".join((
			_("Arrows: move the cursor"),
			_("OK: pick up a piece, OK again on a marked square: move it"),
			_("EXIT: save and back to menu"),
			_("HELP: remote control help"),
			"",
			_("When a pawn reaches the last row, choose the new piece with LEFT / RIGHT and OK. The game is saved and continues next time."))))
		keyLabels(self, self.colorKeys)
		self["message"] = Label("")

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Pick up / move a piece")),
			"cancel": (self.keyExit, _("Save and back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keyMove(-1, 0), _("Cursor left")),
			"right": (lambda: self.keyMove(1, 0), _("Cursor right")),
			"up": (lambda: self.keyMove(0, 1), _("Cursor up")),
			"down": (lambda: self.keyMove(0, -1), _("Cursor down")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyUndo, _("Take back a move")),
			"green": (self.keyOpponent, _("Opponent (computer level / two players)")),
			"yellow": (self.keyNewGame, _("New game")),
			"blue": (self.keySide, _("Play with white / black (new game)")),
		}, -1)

		data = loadGame()
		self.level = int(data.get("level", 1)) % len(ce.LEVELS)
		self.twoPlayers = bool(data.get("two", False))
		self.playBlack = bool(data.get("black", False))
		self.chess = ce.Position()
		self.sans = []
		for u in data.get("moves", []):
			m = self.chess.from_uci(u)
			if m is None:
				self.chess = ce.Position()
				self.sans = []
				break
			self.sans.append(self.chess.push(m))
		self.over = self.chess.result()
		if self.over:
			self.newGame()
		self.cursor = (4, 0 if not self.playBlack else 7)
		self.selected = None        # mailbox square of the picked-up piece
		self.targets = []           # legal moves of the picked-up piece
		self.promoting = None       # list of promotion moves while choosing
		self.promoIndex = 0
		self.pixmaps = {}
		self.drawn = {}
		self.thinkTimer = eTimer()
		self.thinkTimer.callback.append(self.computerPlays)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.boardScale))

	def pic(self, name):
		if name not in self.pixmaps:
			self.pixmaps[name] = loadImage(self.imgDir + name + ".png")
		return self.pixmaps[name]

	# ---- board orientation ---------------------------------------------
	def flipped(self):
		return self.playBlack and not self.twoPlayers

	def screenXY(self, col, row):
		"""Top-left corner of board square (col, row), row 0 = rank 1."""
		if self.flipped():
			col, row = 7 - col, 7 - row
		return BOARD_X + col * SQ, BOARD_Y + (7 - row) * SQ

	def computerColour(self):
		"""True for white, False for black, None in a two player game."""
		if self.twoPlayers:
			return None
		return self.playBlack             # the computer has white when the player has black

	def computerTurn(self):
		return not self.over and self.computerColour() is not None and self.chess.white == self.computerColour()

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in ("last0", "last1", "check", "selected", "cursor"):
			self[name].hide()
		for i in range(64):
			self["p%d" % i].hide()
		for i in range(DOTS):
			self["dot%d" % i].instance.setPixmap(self.pic("dot"))
			self["dot%d" % i].hide()
		self["cursor"].instance.setPixmap(self.pic("cursor"))
		self["selected"].instance.setPixmap(self.pic("selected"))
		self["check"].instance.setPixmap(self.pic("check"))
		self["last0"].instance.setPixmap(self.pic("last"))
		self["last1"].instance.setPixmap(self.pic("last"))
		self.draw()
		self.nextTurn()

	def gameStop(self):
		self.thinkTimer.stop()
		self.store()

	def store(self):
		moves = [self.chess.uci(u[0]) for u in self.chess.history]
		saveGame({"moves": moves if not self.over else [], "level": self.level, "two": self.twoPlayers, "black": self.playBlack})

	def keyExit(self):
		self.close()

	# ---- game flow ------------------------------------------------------
	def newGame(self):
		self.chess = ce.Position()
		self.sans = []
		self.over = None

	def resetSelection(self):
		self.selected = None
		self.targets = []
		self.promoting = None

	def nextTurn(self):
		self.over = self.chess.result()
		self.draw()
		if self.computerTurn():
			self.thinkTimer.start(THINK_DELAY_MS, True)

	def computerPlays(self):
		try:
			if not self.computerTurn():
				return
			move = ce.best_move(self.chess, self.level)
			if move:
				self.sans.append(self.chess.push(move))
			self.store()
			self.nextTurn()
		except Exception:
			import traceback
			traceback.print_exc()

	def play(self, move):
		self.sans.append(self.chess.push(move))
		self.resetSelection()
		self.store()
		self.nextTurn()

	# ---- keys -----------------------------------------------------------
	def keyMove(self, dc, dr):
		if self.promoting:
			if dc:
				self.promoIndex = (self.promoIndex + dc) % len(self.promoting)
				self.draw()
			return
		if self.flipped():
			dc, dr = -dc, -dr
		c, r = self.cursor
		self.cursor = ((c + dc) % 8, (r + dr) % 8)
		self.draw()

	def keyOk(self):
		if self.over:
			self.keyNewGame()
			return
		if self.computerTurn():
			return
		if self.promoting:
			self.play(self.promoting[self.promoIndex])
			return
		sq = ce.square(*self.cursor)
		piece = self.chess.board[sq]
		mine = piece not in ". " and ce.is_white(piece) == self.chess.white
		if self.selected is not None:
			moves = [m for m in self.targets if m[1] == sq]
			if moves:
				if len(moves) > 1:      # promotion: choose the piece
					self.promoting = sorted(moves, key=lambda m: PROMOTIONS.index(m[2]))
					self.promoIndex = 0
					self.draw()
				else:
					self.play(moves[0])
				return
			if sq == self.selected or not mine:
				self.resetSelection()
				self.draw()
				return
		if mine:
			self.selected = sq
			self.targets = [m for m in self.chess.legal_moves() if m[0] == sq]
		self.draw()

	def keyUndo(self):
		self.thinkTimer.stop()
		self.resetSelection()
		if not self.chess.history:
			return
		self.chess.pop()
		self.sans.pop()
		# against the computer: back to the player's own turn
		while self.chess.history and self.computerTurn():
			self.chess.pop()
			self.sans.pop()
		self.over = None
		self.store()
		self.nextTurn()

	def keyOpponent(self):
		self.thinkTimer.stop()
		if self.twoPlayers:
			self.twoPlayers = False
			self.level = 0
		elif self.level == len(ce.LEVELS) - 1:
			self.twoPlayers = True
		else:
			self.level += 1
		self.store()
		self.nextTurn()

	def keyNewGame(self):
		self.thinkTimer.stop()
		self.newGame()
		self.resetSelection()
		self.cursor = (4, 0 if not self.flipped() else 7)
		self.store()
		self.nextTurn()

	def keySide(self):
		self.playBlack = not self.playBlack
		if self.twoPlayers:
			self.twoPlayers = False
		self.keyNewGame()

	# ---- drawing --------------------------------------------------------
	def place(self, name, key, col=None, row=None):
		pos = None if col is None else self.screenXY(col, row)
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
			widget.instance.move(ePoint(self.px(pos[0]), self.px(pos[1])))
		if old is None or old[0] != key:
			widget.instance.setPixmap(self.pic(key))
		if old is None or old[0] is None:
			widget.show()

	def setText(self, name, text):
		if self.drawn.get(name) != text:
			self.drawn[name] = text
			self[name].setText(text)

	def draw(self):
		pos = self.chess
		# pieces: widget i shows screen square i
		for i in range(64):
			sc, sr = i % 8, i // 8
			col, row = (7 - sc, sr) if self.flipped() else (sc, 7 - sr)
			p = pos.board[ce.square(col, row)]
			key = None if p == "." else ("w" if p.isupper() else "b") + p.upper()
			if self.promoting and ce.square(col, row) == self.promoting[0][1]:
				key = ("w" if pos.white else "b") + PROMOTIONS[self.promoIndex]
			elif self.promoting and ce.square(col, row) == self.promoting[0][0]:
				key = None
			self.place("p%d" % i, key)
		for i in range(8):
			self.setText("file%d" % i, "abcdefgh"[7 - i if self.flipped() else i])
			self.setText("rank%d" % i, str(i + 1 if self.flipped() else 8 - i))
		# last move, check, selection, cursor, targets
		if pos.history:
			frm, to = pos.history[-1][0][:2]
			self.place("last0", "last", *ce.col_row(frm))
			self.place("last1", "last", *ce.col_row(to))
		else:
			self.place("last0", None)
			self.place("last1", None)
		if pos.in_check():
			self.place("check", "check", *ce.col_row(pos.king(pos.white)))
		else:
			self.place("check", None)
		if self.selected is not None:
			self.place("selected", "selected", *ce.col_row(self.selected))
		else:
			self.place("selected", None)
		targets = sorted(set(m[1] for m in self.targets)) if not self.promoting else []
		for i in range(DOTS):
			if i < len(targets):
				t = targets[i]
				self.place("dot%d" % i, "ring" if pos.board[t] != "." else "dot", *ce.col_row(t))
			else:
				self.place("dot%d" % i, None)
		self.place("cursor", None if self.over else "cursor", *self.cursor)
		# texts
		levels = (_("easy"), _("normal"), _("hard"))
		if self.twoPlayers:
			self.setText("opponent", _("Two players"))
		else:
			self.setText("opponent", _("Against the computer") + "\n" + _("Level: %s") % levels[self.level])
		colour = _("White") if pos.white else _("Black")
		if self.over:
			winner, reason = self.over
			reasons = {"mate": _("Checkmate"), "stalemate": _("Stalemate"), "material": _("Not enough pieces to mate"),
				"fifty": _("50 moves without a capture or pawn move"), "repetition": _("Same position three times")}
			if winner == "draw":
				result = _("Draw")
			elif self.twoPlayers:
				result = _("White wins") if winner == "w" else _("Black wins")
			else:
				result = _("You win!") if (winner == "b") == self.playBlack else _("The computer wins")
			self.setText("status", reasons[reason])
			self.setText("message", result + "\n" + _("Press OK for a new game"))
		elif self.promoting:
			names = {"Q": _("Queen"), "R": _("Rook"), "B": _("Bishop"), "N": _("Knight")}
			self.setText("status", _("New piece: %s") % names[PROMOTIONS[self.promoIndex]] + "\n" + _("LEFT / RIGHT, OK"))
			self.setText("message", "")
		else:
			if self.computerTurn():
				status = _("The computer is thinking...")
			elif self.twoPlayers:
				status = _("%s to move") % colour
			else:
				status = _("Your move")
			if pos.in_check():
				status += "\n" + _("Check!")
			self.setText("status", status)
			self.setText("message", "")
		# move list: the last moves, numbered
		lines = []
		for i in range(0, len(self.sans), 2):
			lines.append("%d. %s %s" % (i // 2 + 1, self.sans[i], self.sans[i + 1] if i + 1 < len(self.sans) else ""))
		self.setText("moves", "\n".join(lines[-16:]))
