# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - backgammon screen (Enigma2 front end for backgammon_engine).
import json

from enigma import ePoint, eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen
from Tools.Directories import resolveFilename, SCOPE_PLUGINS

from . import _
from .screenscale import screenScale
from .imageload import attachSkinImages, loadImage, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import backgammon_engine as be

# layout on a 1280x720 screen; the board numbers match tools/make_backgammon.py
BOARD_X, BOARD_Y = 25, 60
BOARD_W, BOARD_H = 890, 600
FRAME = 20
POINT_W, POINT_H = 60, 240
BAR_X, BAR_W = 380, 60
TRAY_X, TRAY_W = 820, 50
CHECKER = 52
STEP = 47                     # checkers on a point overlap this much
SHOWN = 5                     # checkers drawn on one point; a number tells the rest
BAR_SHOWN = 4
DIE = 44
SLAB_W, SLAB_H = 46, 14
PANEL_X, PANEL_W = 935, 320
DELAY_MS = 650                # computer moves and automatic turn ends
SAVE_FILE = "/etc/enigma2/e2games_backgammon.json"
SIDE_NAME = {be.WHITE: "white", be.BLACK: "black"}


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


def colX(col):
	return FRAME + col * POINT_W if col < 6 else BAR_X + BAR_W + (col - 6) * POINT_W


def pointPlace(p):
	"""(column, on the top row) of board point p."""
	return (12 - p, False) if p <= 12 else (p - 13, True)


class E2Backgammon(Screen, HelpableScreen):
	def __init__(self, session):
		self.colorKeys = {"red": _("RED: take back a move"), "green": _("GREEN: opponent (computer level / two players), new game"),
			"yellow": _("YELLOW: new game")}
		scale, res = screenScale()
		self.boardScale = scale
		self.imgDir = resolveFilename(SCOPE_PLUGINS, "Extensions/E2games/images/%s/backgammon/" % res)
		v = self.px
		bg = "#101418"
		parts = ['<screen name="E2Backgammon" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), bg),
			'<ePixmap pixmap="%sboard.png" position="%d,%d" size="%d,%d" zPosition="1" />' % (self.imgDir, v(BOARD_X), v(BOARD_Y), v(BOARD_W), v(BOARD_H))]

		def pix(name, w, h, z):
			parts.append('<widget name="%s" position="0,0" size="%d,%d" zPosition="%d" alphatest="blend" />' % (name, v(w), v(h), z))

		def label(name, x, y, w, h, size, color, align="left", valign="center", extra="", z=6):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" %s/>' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, bg, z, extra))

		pix("cursor", POINT_W, POINT_H, 2)
		for i in range(4):
			pix("dest%d" % i, POINT_W, POINT_H, 2)
		for p in range(1, 25):
			for k in range(SHOWN):
				pix("c%d_%d" % (p, k), CHECKER, CHECKER, 3 + k)
			col, top = pointPlace(p)
			x = BOARD_X + colX(col) + (POINT_W - CHECKER) // 2
			y = BOARD_Y + FRAME + (SHOWN - 1) * STEP if top else BOARD_Y + BOARD_H - FRAME - CHECKER - (SHOWN - 1) * STEP
			label("n%d" % p, x, y, CHECKER, CHECKER, 22, "#e02020", "center", z=9)
		for side in ("white", "black"):
			for k in range(BAR_SHOWN):
				pix("bar_%s%d" % (side, k), CHECKER, CHECKER, 3 + k)
			for k in range(be.CHECKERS):
				pix("off_%s%d" % (side, k), SLAB_W, SLAB_H, 3)
		bx = BOARD_X + BAR_X + (BAR_W - CHECKER) // 2
		label("nbar_white", bx, BOARD_Y + BOARD_H // 2 - 8 - CHECKER, CHECKER, CHECKER, 22, "#e02020", "center", z=9)
		label("nbar_black", bx, BOARD_Y + BOARD_H // 2 + 8, CHECKER, CHECKER, 22, "#ffffff", "center", z=9)
		for i in range(4):
			pix("die%d" % i, DIE, DIE, 4)

		label("title", PANEL_X, 30, PANEL_W, 50, 38, "#ffffff")
		label("game", PANEL_X, 80, PANEL_W, 36, 26, "#96d7ff")
		label("opponent", PANEL_X, 124, PANEL_W, 56, 20, "#c8cce0", valign="top")
		label("score", PANEL_X, 184, PANEL_W, 56, 22, "#ffffff", valign="top")
		label("pips", PANEL_X, 244, PANEL_W, 30, 20, "#8088b0")
		label("status", PANEL_X, 280, PANEL_W, 64, 24, "#ffd23c", valign="top")
		label("helpCaption", PANEL_X, 350, PANEL_W, 34, 24, "#96d7ff")
		label("help", PANEL_X, 388, PANEL_W, 700 - 388 - keyHeight(self.colorKeys, PANEL_W, 17), 17, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, PANEL_X, 700, PANEL_W, 17, v, bg))
		label("message", BOARD_X + 120, BOARD_Y + BOARD_H // 2 - 70, 560, 140, 28, "#ffffff", "center", "center", 'borderWidth="2" borderColor="#000000" ', z=10)
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Backgammon"))

		self.pixNames = ["cursor"] + ["dest%d" % i for i in range(4)] + ["die%d" % i for i in range(4)]
		for p in range(1, 25):
			self.pixNames += ["c%d_%d" % (p, k) for k in range(SHOWN)]
			self["n%d" % p] = Label("")
		for side in ("white", "black"):
			self.pixNames += ["bar_%s%d" % (side, k) for k in range(BAR_SHOWN)]
			self.pixNames += ["off_%s%d" % (side, k) for k in range(be.CHECKERS)]
			self["nbar_" + side] = Label("")
		for name in self.pixNames:
			self[name] = Pixmap()
		self["title"] = Label("E2games")
		self["game"] = Label(_("Backgammon"))
		self["opponent"] = Label("")
		self["score"] = Label("")
		self["pips"] = Label("")
		self["status"] = Label("")
		self["helpCaption"] = Label(_("Controls"))
		self["help"] = Label("\n".join((
			_("OK: roll the dice"),
			_("LEFT / RIGHT: choose a checker, OK: pick it up"),
			_("LEFT / RIGHT: choose where it goes, OK: move"),
			_("EXIT: save and back to menu"),
			"",
			_("You play white and move towards the bottom right corner; take all your checkers home and off the board first. A single checker can be hit and must start again from the bar."))))
		keyLabels(self, self.colorKeys)
		self["message"] = Label("")

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Roll / pick up / move")),
			"cancel": (self.close, _("Save and back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keyChoose(-1), _("Previous checker or place")),
			"right": (lambda: self.keyChoose(1), _("Next checker or place")),
			"up": (lambda: self.keyChoose(-1), _("Previous checker or place")),
			"down": (lambda: self.keyChoose(1), _("Next checker or place")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyUndo, _("Take back a move")),
			"green": (self.keyOpponent, _("Opponent (computer level / two players), new game")),
			"yellow": (self.keyNewGame, _("New game")),
		}, -1)

		data = loadGame()
		self.game = be.Game(level=int(data.get("level", 1)) % len(be.LEVELS), two_players=bool(data.get("two", False)))
		score = data.get("score", {})
		self.game.score = {be.WHITE: int(score.get("w", 0)), be.BLACK: int(score.get("b", 0))}
		self.restore(data.get("game"))
		self.picked = None          # relative point of the picked-up checker
		self.choice = 0             # index in the current list of choices
		self.plan = []              # the computer's moves still to show
		self.pixmaps = {}
		self.drawn = {}
		self.timer = eTimer()
		self.timer.callback.append(self.timerFired)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.boardScale))

	def pic(self, name):
		if name not in self.pixmaps:
			self.pixmaps[name] = loadImage(self.imgDir + name + ".png")
		return self.pixmaps[name]

	# ---- saving -------------------------------------------------------
	def restore(self, saved):
		game = self.game
		try:
			if not saved or saved.get("state") not in (game.ROLL, game.MOVE):
				return
			pos = be.Position()
			pos.points = [int(n) for n in saved["points"]]
			pos.bar = {be.WHITE: int(saved["bar"][0]), be.BLACK: int(saved["bar"][1])}
			pos.off = {be.WHITE: int(saved["off"][0]), be.BLACK: int(saved["off"][1])}
			assert len(pos.points) == 26
			game.pos = pos
			game.turn = be.WHITE if saved["turn"] == 1 else be.BLACK
			if saved["state"] == game.MOVE:
				game.start_turn(tuple(saved["dice"]))
			else:
				game.state = game.ROLL
		except Exception:
			game.new_game()

	def store(self):
		game = self.game
		data = {"level": game.level, "two": game.two_players, "score": {"w": game.score[be.WHITE], "b": game.score[be.BLACK]}}
		if game.state in (game.ROLL, game.MOVE):
			pos = game.start_pos if game.state == game.MOVE else game.pos
			data["game"] = {"points": pos.points, "bar": [pos.bar[be.WHITE], pos.bar[be.BLACK]],
				"off": [pos.off[be.WHITE], pos.off[be.BLACK]], "turn": game.turn, "state": game.state, "dice": list(game.dice)}
		saveGame(data)

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in self.pixNames:
			self[name].hide()
		self.advance()

	def gameStop(self):
		self.timer.stop()
		self.store()

	# ---- turn flow ------------------------------------------------------
	def humanTurn(self):
		game = self.game
		return game.state == game.MOVE and not game.computer_turn() and not self.timer.isActive()

	def advance(self):
		"""Look at the game state and start whatever happens next."""
		game = self.game
		self.picked = None
		self.choice = 0
		if game.state == game.ROLL and game.computer_turn():
			self.timer.start(DELAY_MS, True)
		elif game.state == game.MOVE:
			if game.turn_done():
				# all dice used (or nothing could be moved): pass the turn
				self.timer.start(DELAY_MS * (3 if not game.used else 1), True)
			elif game.computer_turn():
				if not self.plan:
					self.plan = list(game.computer_sequence())
				self.timer.start(DELAY_MS, True)
		self.draw()

	def timerFired(self):
		try:
			game = self.game
			if game.state == game.ROLL and game.computer_turn():
				game.roll()
				self.plan = []
			elif game.state == game.MOVE and game.turn_done():
				game.end_turn()
				self.plan = []
				self.store()
			elif game.state == game.MOVE and game.computer_turn():
				if self.plan:
					game.step(self.plan.pop(0))
			if game.state == game.OVER:
				self.store()
			self.advance()
		except Exception:
			import traceback
			traceback.print_exc()

	def choices(self):
		"""What LEFT / RIGHT choose from: checkers to pick up, or places to move to."""
		steps = self.game.next_moves()
		if self.picked is None:
			return sorted(set(m[0] for m in steps), reverse=True)
		return sorted(set(m[1] for m in steps if m[0] == self.picked), reverse=True)

	# ---- keys -----------------------------------------------------------
	def keyOk(self):
		game = self.game
		if game.state == game.OVER:
			self.keyNewGame()
			return
		if game.state == game.OPENING:
			game.opening()
			self.plan = []
			self.advance()
			return
		if game.state == game.ROLL and not game.computer_turn():
			game.roll()
			self.advance()
			return
		if not self.humanTurn():
			return
		options = self.choices()
		if not options:
			return
		target = options[self.choice % len(options)]
		if self.picked is None:
			self.picked = target
			self.choice = 0
			self.draw()
			return
		steps = [m for m in game.next_moves() if m[0] == self.picked and m[1] == target]
		game.step(min(steps, key=lambda m: m[2]))
		if game.state == game.OVER:
			self.store()
		self.advance()

	def keyChoose(self, step):
		if self.humanTurn():
			self.choice += step
			self.draw()

	def keyUndo(self):
		if self.picked is not None:
			self.picked = None
			self.choice = 0
			self.draw()
			return
		game = self.game
		if game.state == game.MOVE and not game.computer_turn() and game.used:
			self.timer.stop()
			game.undo_step()
			self.advance()

	def keyNewGame(self):
		self.timer.stop()
		self.plan = []
		self.game.new_game()
		self.store()
		self.advance()

	def keyOpponent(self):
		game = self.game
		if game.two_players:
			game.two_players = False
			game.level = 0
		elif game.level == len(be.LEVELS) - 1:
			game.two_players = True
		else:
			game.level += 1
		game.score = {be.WHITE: 0, be.BLACK: 0}
		self.keyNewGame()

	# ---- drawing --------------------------------------------------------
	def place(self, name, key, x=None, y=None):
		pos = None if x is None else (self.px(x), self.px(y))
		state = (key, pos)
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

	def columnSpot(self, rel, side, dest):
		"""Where the highlight for relative point rel of side goes: (x, y, image)."""
		kind = "dest_" if dest else "sel_"
		if rel == be.BAR:
			x = BOARD_X + BAR_X
			if side == be.WHITE:
				return x, BOARD_Y + BOARD_H // 2 - POINT_H, kind + "bottom"
			return x, BOARD_Y + BOARD_H // 2, kind + "top"
		if rel == be.OFF:
			x = BOARD_X + TRAY_X - (POINT_W - TRAY_W) // 2
			if side == be.WHITE:
				return x, BOARD_Y + BOARD_H - FRAME - POINT_H, kind + "bottom"
			return x, BOARD_Y + FRAME, kind + "top"
		col, top = pointPlace(be.rel_point(rel, side))
		y = BOARD_Y + FRAME if top else BOARD_Y + BOARD_H - FRAME - POINT_H
		return BOARD_X + colX(col), y, kind + ("top" if top else "bottom")

	def draw(self):
		game = self.game
		pos = game.pos
		# checkers on the points
		for p in range(1, 25):
			n = pos.points[p]
			key = "white" if n > 0 else "black"
			n = abs(n)
			col, top = pointPlace(p)
			x = BOARD_X + colX(col) + (POINT_W - CHECKER) // 2
			for k in range(SHOWN):
				if k < n:
					y = BOARD_Y + FRAME + k * STEP if top else BOARD_Y + BOARD_H - FRAME - CHECKER - k * STEP
					self.place("c%d_%d" % (p, k), key, x, y)
				else:
					self.place("c%d_%d" % (p, k), None)
			self.setText("n%d" % p, str(n) if n > SHOWN else "")
		bx = BOARD_X + BAR_X + (BAR_W - CHECKER) // 2
		for side, name in SIDE_NAME.items():
			n = pos.bar[side]
			for k in range(BAR_SHOWN):
				if k < n:
					y = BOARD_Y + BOARD_H // 2 - 8 - CHECKER - k * 30 if side == be.WHITE else BOARD_Y + BOARD_H // 2 + 8 + k * 30
					self.place("bar_%s%d" % (name, k), name, bx, y)
				else:
					self.place("bar_%s%d" % (name, k), None)
			self.setText("nbar_" + name, str(n) if n > BAR_SHOWN else "")
			for k in range(be.CHECKERS):
				if k < pos.off[side]:
					y = BOARD_Y + BOARD_H - FRAME - SLAB_H - k * (SLAB_H + 1) if side == be.WHITE else BOARD_Y + FRAME + k * (SLAB_H + 1)
					self.place("off_%s%d" % (name, k), "slab_" + name, BOARD_X + TRAY_X + (TRAY_W - SLAB_W) // 2, y)
				else:
					self.place("off_%s%d" % (name, k), None)
		# dice: the opening throw, or the current roll (used dice greyed)
		dice = []
		if game.state == game.MOVE:
			left = game.dice_left()
			shown = list(game.dice) * (2 if game.dice[0] == game.dice[1] else 1)
			for d in shown:
				if d in left:
					left.remove(d)
					dice.append("die%d" % d)
				else:
					dice.append("used%d" % d)
		half = BOARD_X + (BAR_X + BAR_W + TRAY_X - FRAME) // 2 if game.turn == be.WHITE else BOARD_X + (FRAME + BAR_X) // 2
		x0 = half - (len(dice) * (DIE + 8) - 8) // 2
		for i in range(4):
			if i < len(dice):
				self.place("die%d" % i, dice[i], x0 + i * (DIE + 8), BOARD_Y + BOARD_H // 2 - DIE // 2)
			else:
				self.place("die%d" % i, None)
		# selection
		human = self.humanTurn()
		options = self.choices() if human else []
		if options:
			self.choice %= len(options)
			if self.picked is None:
				x, y, img = self.columnSpot(options[self.choice], game.turn, False)
				self.place("cursor", img, x, y)
				for i in range(4):
					self.place("dest%d" % i, None)
			else:
				x, y, img = self.columnSpot(self.picked, game.turn, False)
				self.place("cursor", img, x, y)
				for i in range(4):
					if i < len(options):
						x, y, img = self.columnSpot(options[i], game.turn, True)
						# the chosen place is shown with the cursor colour on top
						if i == self.choice:
							img = img.replace("dest_", "sel_")
						self.place("dest%d" % i, img, x, y)
					else:
						self.place("dest%d" % i, None)
		else:
			self.place("cursor", None)
			for i in range(4):
				self.place("dest%d" % i, None)
		# texts
		levels = (_("easy"), _("normal"))
		if game.two_players:
			self.setText("opponent", _("Two players"))
			self.setText("score", _("Points: white %d, black %d") % (game.score[be.WHITE], game.score[be.BLACK]))
		else:
			self.setText("opponent", _("Against the computer") + "\n" + _("Level: %s") % levels[game.level])
			self.setText("score", _("Points: you %d, computer %d") % (game.score[be.WHITE], game.score[be.BLACK]))
		self.setText("pips", _("Pips: white %d, black %d") % (pos.pips(be.WHITE), pos.pips(be.BLACK)))
		if game.two_players:
			who = _("White") if game.turn == be.WHITE else _("Black")
		else:
			who = _("You") if game.turn == be.WHITE else _("Computer")
		message = ""
		if game.state == game.OPENING:
			status = ""
			message = _("Press OK to roll for who starts")
		elif game.state == game.ROLL:
			status = _("%s: roll the dice (OK)") % who if not game.computer_turn() else _("Computer rolls...")
		elif game.state == game.MOVE:
			if game.turn_done() and not game.used:
				status = _("%s: no possible moves") % who
			elif game.computer_turn():
				status = _("Computer moves...")
			elif self.picked is None:
				status = _("%s: choose a checker") % who
			else:
				status = _("%s: choose where to move") % who
		else:
			status = ""
			kinds = {1: "", 2: " " + _("(gammon, 2 points)"), 3: " " + _("(backgammon, 3 points)")}
			if game.two_players:
				won = _("White wins!") if game.winner == be.WHITE else _("Black wins!")
			else:
				won = _("You win!") if game.winner == be.WHITE else _("The computer wins")
			message = won + kinds[game.points_won] + "\n" + _("Press OK for a new game")
		self.setText("status", status)
		self.setText("message", message)
