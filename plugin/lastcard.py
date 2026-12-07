# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Last Card screen (Enigma2 front end for lastcard_engine).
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
from .keyhelp import keyLabels, keySkin
from . import lastcard_engine as le

CW, CH = 90, 135
SW, SH = 46, 69
HAND_MAX = 30
SHOWN_BACKS = 10              # card backs drawn for each computer player
HAND_X0, HAND_X1, HAND_Y = 40, 1240, 560
LIFT = 18                     # playable cards stand a little higher
DECK_X, DECK_Y = 505, 250
PILE_X = 640
SEATS = {2: ("top",), 3: ("left", "right"), 4: ("left", "top", "right")}
SEAT_POS = {"left": (40, 250), "top": (500, 70), "right": (990, 250)}
PICK_X, PICK_Y = 505, 395      # colour choice for a wild card
COMPUTER_MS = 900
BG = "#0b5a2a"
SAVE_FILE = "/etc/enigma2/e2games_lastcard.json"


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


class E2LastCard(Screen, HelpableScreen):
	def __init__(self, session):
		self.colorKeys = {"red": _("RED: computer level (new match)"), "green": _("GREEN: number of computer players (new match)"),
			"yellow": _("YELLOW: new match")}
		scale, res = screenScale()
		self.cardScale = scale
		self.imgDir = imageFolder("lastcard")
		v = self.px
		parts = ['<screen name="E2LastCard" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), BG)]

		def pix(name, w, h, z):
			parts.append('<widget name="%s" position="0,0" size="%d,%d" zPosition="%d" alphatest="blend" />' % (name, v(w), v(h), z))

		def label(name, x, y, w, h, size, color, align="left", valign="center", extra="", z=8):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" %s/>' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, BG, z, extra))

		for p in range(1, 4):
			for k in range(SHOWN_BACKS):
				pix("o%d_%d" % (p, k), SW, SH, 2 + k)
			label("oname%d" % p, 0, 0, 240, 28, 20, "#ffffff", "left")
		pix("deck", CW, CH, 2)
		pix("pile", CW, CH, 2)
		pix("colour", 36, 36, 3)
		for i in range(4):
			pix("pick%d" % i, 36, 36, 6)
		for i in range(HAND_MAX):
			pix("h%d" % i, CW, CH, 10 + i)
		pix("frame", CW + 8, CH + 8, 9 + HAND_MAX + 1)
		pix("pickframe", 48, 48, 7)
		label("title", 20, 8, 300, 50, 38, "#ffffff")
		label("game", 20, 56, 300, 34, 24, "#bfe8c8")
		label("scores", 960, 10, 300, 130, 19, "#ffffff", valign="top")
		label("direction", 760, 300, 110, 40, 22, "#bfe8c8")
		label("pileInfo", DECK_X - 170, DECK_Y + CH // 2 - 13, 160, 26, 17, "#bfe8c8", "right")
		label("status", 240, 440, 800, 60, 24, "#ffe060", "center", "center")
		label("hint", 960, 150, 300, 90, 15, "#bfe8c8", valign="top")
		parts.append(keySkin(self.colorKeys, 960, 535, 300, 15, v, BG))
		label("message", 340, 230, 600, 200, 28, "#ffffff", "center", "center", 'borderWidth="2" borderColor="#000000" ', z=60)
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Last Card"))

		self.pixNames = ["deck", "pile", "colour", "frame", "pickframe"] + ["pick%d" % i for i in range(4)] + ["h%d" % i for i in range(HAND_MAX)]
		self.pixNames += ["o%d_%d" % (p, k) for p in range(1, 4) for k in range(SHOWN_BACKS)]
		for name in self.pixNames:
			self[name] = Pixmap()
		for p in range(1, 4):
			self["oname%d" % p] = Label("")
		self["title"] = Label("E2games")
		self["game"] = Label(_("Last Card"))
		self["scores"] = Label("")
		self["direction"] = Label("")
		self["pileInfo"] = Label("")
		self["status"] = Label("")
		self["hint"] = Label(_("LEFT / RIGHT: choose a card or the deck, OK: play / draw. Match the colour or the symbol. First to %d points wins.") % le.TARGET)
		keyLabels(self, self.colorKeys)
		self["message"] = Label("")

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Play the card / draw / next round")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keyMove(-1), _("Previous card")),
			"right": (lambda: self.keyMove(1), _("Next card")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyLevel, _("Computer level (new match)")),
			"green": (self.keyPlayers, _("Number of computer players (new match)")),
			"yellow": (self.keyNewMatch, _("New match")),
		}, -1)

		data = loadSettings()
		self.game = le.Game(players=int(data.get("players", 4)), level=int(data.get("level", 1)) % len(le.LEVELS))
		self.cursor = 0
		self.pickIndex = 0
		self.pixmaps = {}
		self.drawn = {}
		self.timer = eTimer()
		self.timer.callback.append(self.computerPlays)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.cardScale))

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
		saveSettings({"players": self.game.players, "level": self.game.level})

	def humanTurn(self):
		game = self.game
		return game.turn == 0 and game.state in (game.PLAY, game.COLOUR)

	def advance(self):
		"""After every move: let the computer play, or wait for the person."""
		game = self.game
		if game.state == game.PLAY and game.turn != 0:
			self.timer.start(COMPUTER_MS, True)
		if self.humanTurn() and game.state == game.PLAY:
			opts = game.options()
			if game.drawn is not None:
				self.cursor = game.drawn
			elif self.cursor > len(game.hands[0]) or (opts and self.cursor not in opts and self.cursor != len(game.hands[0])):
				self.cursor = opts[0] if opts else len(game.hands[0])
		self.draw()

	def computerPlays(self):
		try:
			game = self.game
			if game.state != game.PLAY or game.turn == 0:
				return
			game.computer_turn()
			if game.state == game.COLOUR:
				game.choose_colour(game.best_colour(game.hands[game.turn]))
			self.advance()
		except Exception:
			import traceback
			traceback.print_exc()

	# ---- keys -----------------------------------------------------------
	def keyMove(self, step):
		game = self.game
		if game.state == game.COLOUR and game.turn == 0:
			self.pickIndex = (self.pickIndex + step) % 4
		elif self.humanTurn():
			self.cursor = (self.cursor + step) % (len(game.hands[0]) + 1)
		self.draw()

	def keyOk(self):
		game = self.game
		if game.state == game.ROUND_OVER:
			game.new_round()
			self.cursor = 0
			self.advance()
			return
		if game.state == game.MATCH_OVER:
			self.keyNewMatch()
			return
		if not self.humanTurn():
			return
		if game.state == game.COLOUR:
			game.choose_colour(le.COLOURS[self.pickIndex])
			self.advance()
			return
		hand = game.hands[0]
		if self.cursor == len(hand):
			# the deck: draw a card, or keep the card just drawn
			if game.drawn is not None:
				game.pass_turn()
			else:
				game.draw()
			self.advance()
			return
		if self.cursor in game.options():
			game.play(self.cursor)
			if game.state == game.COLOUR:
				self.pickIndex = le.COLOURS.index(game.best_colour(hand))
			self.cursor = min(self.cursor, len(hand))
			self.advance()

	def keyNewMatch(self):
		self.timer.stop()
		self.game.new_match()
		self.cursor = 0
		self.advance()

	def keyLevel(self):
		self.game.level = (self.game.level + 1) % len(le.LEVELS)
		self.keyNewMatch()

	def keyPlayers(self):
		self.game.players = 2 + (self.game.players - 1) % 3
		self.keyNewMatch()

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

	def moveLabel(self, name, x, y):
		pos = (self.px(x), self.px(y))
		if self.drawn.get(name + "@") != pos:
			self.drawn[name + "@"] = pos
			self[name].instance.move(ePoint(*pos))

	def playerName(self, p):
		return _("You") if p == 0 else _("Computer %d") % p

	def draw(self):
		game = self.game
		hand = game.hands[0]
		human = self.humanTurn() and game.state == game.PLAY
		opts = game.options(0) if human else []
		# your hand
		n = len(hand)
		step = min(CW + 6, (HAND_X1 - HAND_X0 - CW) / float(max(1, n - 1))) if n > 1 else 0
		width = CW + step * (n - 1)
		x0 = HAND_X0 + ((HAND_X1 - HAND_X0) - width) / 2.0
		for i in range(HAND_MAX):
			if i < n:
				y = HAND_Y - (LIFT if i in opts else 0)
				self.place("h%d" % i, "%s_%s" % hand[i], int(x0 + i * step), y)
			else:
				self.place("h%d" % i, None)
		# the deck and the discard pile
		self.place("deck", "back", DECK_X, DECK_Y)
		self.place("pile", "%s_%s" % game.top(), PILE_X, DECK_Y)
		self.place("colour", "dot_" + game.colour, PILE_X + CW + 14, DECK_Y + 10)
		self.setText("direction", "↻" if game.direction > 0 else "↺")
		self.setText("pileInfo", _("Deck: %d cards") % len(game.pile))
		# selection frame
		if human:
			if self.cursor >= n:
				self.place("frame", "frame", DECK_X - 4, DECK_Y - 4)
			else:
				y = HAND_Y - (LIFT if self.cursor in opts else 0)
				self.place("frame", "frame", int(x0 + self.cursor * step) - 4, y - 4)
		else:
			self.place("frame", None)
		# choosing a colour for a wild card
		choosing = game.state == game.COLOUR and game.turn == 0
		for i, c in enumerate(le.COLOURS):
			self.place("pick%d" % i, "dot_" + c if choosing else None, PICK_X + i * 70, PICK_Y)
		if choosing:
			self.place("pickframe", "ring", PICK_X + self.pickIndex * 70 - 6, PICK_Y - 6)
		else:
			self.place("pickframe", None)
		# the computer players
		seats = SEATS[game.players]
		for p in range(1, 4):
			if p < game.players:
				sx, sy = SEAT_POS[seats[p - 1]]
				cards = len(game.hands[p])
				shown = min(cards, SHOWN_BACKS)
				for k in range(SHOWN_BACKS):
					self.place("o%d_%d" % (p, k), "back_small" if k < shown else None, sx + k * 16, sy)
				self.moveLabel("oname%d" % p, sx, sy + SH + 4)
				mark = "▶ " if game.turn == p and game.state == game.PLAY else ""
				self.setText("oname%d" % p, "%s%s: %d" % (mark, self.playerName(p), cards))
			else:
				for k in range(SHOWN_BACKS):
					self.place("o%d_%d" % (p, k), None)
				self.setText("oname%d" % p, "")
		# scores
		lines = [_("Points (to %d)") % le.TARGET]
		for p in range(game.players):
			lines.append("%s: %d" % (self.playerName(p), game.scores[p]))
		lines.append(_("Level: %s") % (_("easy") if game.level == 0 else _("normal")))
		self.setText("scores", "\n".join(lines))
		# messages
		colourNames = {"r": _("red"), "y": _("yellow"), "g": _("green"), "b": _("blue")}
		message = ""
		if game.state in (game.ROUND_OVER, game.MATCH_OVER):
			who = self.playerName(game.winner)
			if game.winner == 0:
				message = _("You won the round!")
			else:
				message = _("%s won the round") % who
			message += "\n" + _("+%d points") % game.round_points
			if game.state == game.MATCH_OVER:
				message += "\n" + (_("You win the match!") if game.winner == 0 else _("%s wins the match") % who)
				message += "\n" + _("Press OK for a new match")
			else:
				message += "\n" + _("Press OK for the next round")
			status = ""
		elif choosing:
			status = _("Choose a colour: LEFT / RIGHT, OK")
		elif human:
			if game.drawn is not None:
				status = _("Play the card you drew, or choose the deck to keep it")
			elif opts:
				status = _("Your turn - colour: %s") % colourNames[game.colour]
			else:
				status = _("No card fits - choose the deck to draw")
			if len(hand) == 1:
				status += "  " + _("Last card!")
		else:
			status = _("%s is playing...") % self.playerName(game.turn)
			if len(game.hands[game.turn]) == 1:
				status += "  " + _("Last card!")
		self.setText("status", status)
		self.setText("message", message)
