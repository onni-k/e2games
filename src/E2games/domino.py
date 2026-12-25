# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Domino screen (Enigma2 front end for domino_engine).

from enigma import eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .drawing import Drawing
from .registry import groupName
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import domino_engine as de
from . import gamesave
from .storage import loadSettings, saveSettings

U = 30                        # table unit (tools/make_domino.py): a tile is 2 x 1 units
TX, TY = 640, 325             # the middle of the table
HW, HH = 36, 72               # a tile in your hand
BW, BH = 20, 40               # the backs of the computer players' tiles
HAND_MAX = 22
HAND_X0, HAND_X1, HAND_Y = 40, 930, 572
LIFT = 12                     # playable tiles stand a little higher
SHOWN_BACKS = 10
SEATS = {2: ("top",), 3: ("left", "right"), 4: ("left", "top", "right")}
SEAT_POS = {"left": (24, 230), "top": (560, 12), "right": (1108, 230)}
POOL = 29                     # tiles of each direction on the table (28 + the one you are about to play)
COMPUTER_MS = 800
BG = "#0f4d3c"
SAVE_FILE = "/etc/enigma2/e2games_domino.json"


class E2Domino(Drawing, Screen, HelpableScreen):
	def __init__(self, session):
		self.colorKeys = {"red": _("RED: computer level (new match)"), "green": _("GREEN: number of computer players (new match)"),
			"yellow": _("YELLOW: new match")}
		scale, res = screenScale()
		self.dominoScale = scale
		self.imgDir = imageFolder("domino")
		v = self.px
		parts = ['<screen name="E2Domino" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), BG)]

		def pix(name, w, h, z):
			parts.append('<widget name="%s" position="0,0" size="%d,%d" zPosition="%d" alphatest="blend" />' % (name, v(w), v(h), z))

		def label(name, x, y, w, h, size, color, align="left", valign="center", extra="", z=8):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" %s/>' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, BG, z, extra))

		for p in range(1, 4):
			for k in range(SHOWN_BACKS):
				pix("o%d_%d" % (p, k), BW, BH, 2 + k)
			label("oname%d" % p, 0, 0, 168, 26, 16, "#ffffff", "left")
		for i in range(POOL):
			pix("th%d" % i, 2 * U, U, 3)
			pix("tv%d" % i, U, 2 * U, 3)
		pix("ph", 2 * U, U, 4)
		pix("pv", U, 2 * U, 4)
		pix("fh", 2 * U + 8, U + 8, 5)
		pix("fv", U + 8, 2 * U + 8, 5)
		for i in range(HAND_MAX):
			pix("h%d" % i, HW, HH, 10 + i)
		pix("frame", HW + 8, HH + 8, 10 + HAND_MAX)
		label("title", 20, 8, 300, 50, 38, "#ffffff")
		label("game", 20, 56, 300, 34, 24, "#bfe8d8")
		label("scores", 980, 8, 290, 164, 18, "#ffffff", valign="top")
		label("status", 190, 520, 760, 40, 22, "#ffe060", "center", "center")
		keysTop = 700 - keyHeight(self.colorKeys, 300, 15)
		label("hint", 960, keysTop - 120, 300, 110, 15, "#bfe8d8", valign="top")
		parts.append(keySkin(self.colorKeys, 960, 700, 300, 15, v, BG))
		parts.append('<widget name="messageBack" position="%d,%d" size="%d,%d" backgroundColor="#08261d" zPosition="59" />' % (v(330), v(220), v(620), v(220)))
		label("message", 340, 230, 600, 200, 28, "#ffffff", "center", "center", 'borderWidth="2" borderColor="#000000" ', z=60)
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Domino"))

		self.pixNames = ["ph", "pv", "fh", "fv", "frame"] + ["th%d" % i for i in range(POOL)] + ["tv%d" % i for i in range(POOL)]
		self.pixNames += ["h%d" % i for i in range(HAND_MAX)]
		self.pixNames += ["o%d_%d" % (p, k) for p in range(1, 4) for k in range(SHOWN_BACKS)]
		for name in self.pixNames:
			self[name] = Pixmap()
		for p in range(1, 4):
			self["oname%d" % p] = Label("")
		self["title"] = Label(_("Domino"))
		self["game"] = Label(groupName("domino"))
		self["scores"] = Label("")
		self["status"] = Label("")
		self["hint"] = Label(_("LEFT / RIGHT: choose a tile, UP / DOWN: the other end, OK: play / draw. Match an end of the line. First to %d points wins.") % de.TARGET)
		keyLabels(self, self.colorKeys)
		self["message"] = Label("")
		self["messageBack"] = Label("")

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Play the tile / draw / next round")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keyMove(-1), _("Previous tile")),
			"right": (lambda: self.keyMove(1), _("Next tile")),
			"up": (self.keyEnd, _("The other end of the line")),
			"down": (self.keyEnd, _("The other end of the line")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyLevel, _("Computer level (new match)")),
			"green": (self.keyPlayers, _("Number of computer players (new match)")),
			"yellow": (self.keyNewMatch, _("New match")),
		}, -1)

		data = loadSettings(SAVE_FILE)
		saved, extra = gamesave.restore("domino", de, de.Game)
		if saved is not None and saved.state != saved.MATCH:
			self.game = saved            # the match you left last time
		else:
			self.game = de.Game(players=int(data.get("players", 2)), level=int(data.get("level", 1)) % len(de.LEVELS))
		self.cursor = 0
		self.side = "R"
		self.note = ""
		self.drawn = {}
		self.timer = eTimer()
		self.timer.callback.append(self.computerPlays)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.dominoScale))

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in self.pixNames:
			self[name].hide()
		self.advance()

	def gameStop(self):
		self.timer.stop()
		game = self.game
		saveSettings(SAVE_FILE, {"players": game.players, "level": game.level})
		if game.state != game.MATCH:
			gamesave.store("domino", game, de)
		else:
			gamesave.forget("domino")

	def humanTurn(self):
		return self.game.turn == 0 and self.game.state == self.game.PLAY

	def advance(self):
		"""After every move: let the computer play, or wait for the person."""
		game = self.game
		if game.state == game.PLAY and game.turn != 0:
			self.timer.start(COMPUTER_MS, True)
		if self.humanTurn():
			opts = game.playable(0)
			if opts and self.cursor not in opts:
				self.cursor = opts[0]
			self.cursor = max(0, min(self.cursor, len(game.hands[0]) - 1))
		self.draw()

	def computerPlays(self):
		try:
			game = self.game
			if game.state != game.PLAY or game.turn == 0:
				return
			who = self.playerName(game.turn)
			what = game.computer_turn()
			self.note = {"draw": _("%s drew a tile") % who, "pass": _("%s passed") % who}.get(what, "")
			self.advance()
		except Exception:
			import traceback
			traceback.print_exc()

	# ---- keys -----------------------------------------------------------
	def keyMove(self, step):
		if self.humanTurn() and self.game.hands[0]:
			self.cursor = (self.cursor + step) % len(self.game.hands[0])
			self.draw()

	def keyEnd(self):
		if self.humanTurn():
			self.side = "L" if self.side == "R" else "R"
			self.draw()

	def keyOk(self):
		game = self.game
		if game.state == game.ROUND:
			game.next_round()
			self.cursor = 0
			self.note = ""
			self.advance()
			return
		if game.state == game.MATCH:
			self.keyNewMatch()
			return
		if not self.humanTurn():
			return
		self.note = ""
		hand = game.hands[0]
		if game.must_draw():
			tile = game.draw()
			self.cursor = hand.index(tile)
		elif game.must_pass():
			game.pass_turn()
		elif self.cursor in game.playable(0):
			sides = game.sides(hand[self.cursor])
			game.play(self.cursor, self.side if self.side in sides else sides[0])
		else:
			return
		self.advance()

	def keyNewMatch(self):
		self.timer.stop()
		self.game.new_match()
		self.cursor = 0
		self.note = ""
		self.advance()

	def keyLevel(self):
		self.game.level = (self.game.level + 1) % len(de.LEVELS)
		self.keyNewMatch()

	def keyPlayers(self):
		self.game.new_match(2 + (self.game.players - 1) % 3)
		self.keyNewMatch()

	# ---- drawing --------------------------------------------------------
	def playerName(self, p):
		return _("You") if p == 0 else _("Computer %d") % p

	def tableXY(self, t):
		return int(round(TX + t[0] * U)), int(round(TY + t[1] * U))

	def draw(self):
		game = self.game
		hand = game.hands[0]
		human = self.humanTurn()
		opts = game.playable(0) if human else []
		# the line on the table
		used = {"h": 0, "v": 0}
		for t in de.layout(game.line, game.root):
			kind = t[4][0]
			x, y = self.tableXY(t)
			self.place("t%s%d" % (kind, used[kind]), t[4], x, y)
			used[kind] += 1
		for kind in "hv":
			for i in range(used[kind], POOL):
				self.place("t%s%d" % (kind, i), None)
		# the tile you are about to play, where it would go
		preview = None
		sides = []
		if human and self.cursor in opts:
			tile = hand[self.cursor]
			sides = game.sides(tile)
			side = self.side if self.side in sides else sides[0]
			line, root, k = de.with_tile(game.line, game.root, tile, side)
			preview = de.layout(line, root)[k]
		for kind in "hv":
			if preview is not None and preview[4][0] == kind:
				x, y = self.tableXY(preview)
				self.place("p" + kind, preview[4], x, y)
				self.place("f" + kind, "frame_" + kind, x - 4, y - 4)
			else:
				self.place("p" + kind, None)
				self.place("f" + kind, None)
		# your hand
		n = len(hand)
		step = min(HW + 6, (HAND_X1 - HAND_X0 - HW) / float(max(1, n - 1))) if n > 1 else 0
		width = HW + step * (n - 1)
		x0 = HAND_X0 + ((HAND_X1 - HAND_X0) - width) / 2.0
		for i in range(HAND_MAX):
			if i < n:
				y = HAND_Y - (LIFT if i in opts else 0)
				self.place("h%d" % i, "hand_%d_%d" % hand[i], int(x0 + i * step), y)
			else:
				self.place("h%d" % i, None)
		if human and n:
			y = HAND_Y - (LIFT if self.cursor in opts else 0)
			self.place("frame", "frame_hand", int(x0 + self.cursor * step) - 4, y - 4)
		else:
			self.place("frame", None)
		# the computer players
		seats = SEATS[game.players]
		for p in range(1, 4):
			if p < game.players:
				sx, sy = SEAT_POS[seats[p - 1]]
				tiles = len(game.hands[p])
				shown = min(tiles, SHOWN_BACKS)
				for k in range(SHOWN_BACKS):
					self.place("o%d_%d" % (p, k), "back" if k < shown else None, sx + k * 12, sy)
				self.moveLabel("oname%d" % p, sx, sy + BH + 4)
				mark = "▶ " if game.turn == p and game.state == game.PLAY else ""
				self.setText("oname%d" % p, "%s%s: %d" % (mark, self.playerName(p), tiles))
			else:
				for k in range(SHOWN_BACKS):
					self.place("o%d_%d" % (p, k), None)
				self.setText("oname%d" % p, "")
		# scores
		lines = [_("Points (to %d)") % de.TARGET]
		for p in range(game.players):
			lines.append("%s: %d" % (self.playerName(p), game.score[p]))
		lines.append(_("Boneyard: %d") % len(game.boneyard))
		lines.append(_("Level: %s") % (_("easy") if game.level == 0 else _("normal")))
		self.setText("scores", "\n".join(lines))
		# messages
		message = ""
		status = ""
		if game.state in (game.ROUND, game.MATCH):
			if game.blocked:
				message = _("The game is blocked") + "\n"
			if game.round_winner is None:
				message += _("A tie - no points")
			else:
				who = self.playerName(game.round_winner)
				message += _("You won the round!") if game.round_winner == 0 else _("%s won the round") % who
				message += "\n" + _("+%d points") % game.round_points
			if game.state == game.MATCH:
				who = self.playerName(game.winner)
				message += "\n" + (_("You win the match!") if game.winner == 0 else _("%s wins the match") % who)
				message += "\n" + _("Press OK for a new match")
			else:
				message += "\n" + _("Press OK for the next round")
		elif human:
			if opts:
				status = _("Your turn - choose a tile, OK: play")
				if len(sides) > 1:
					status = _("Your turn - UP / DOWN: the other end, OK: play")
			elif game.boneyard:
				status = _("No tile fits - OK: draw from the boneyard")
			else:
				status = _("No tile fits and the boneyard is empty - OK: pass")
			if self.note:
				status = self.note + "   " + status
		else:
			status = _("%s is playing...") % self.playerName(game.turn)
		self.setText("status", status)
		self.setText("message", message)
		if self.drawn.get("messageBack") != bool(message):
			self.drawn["messageBack"] = bool(message)
			if message:
				self["messageBack"].show()
			else:
				self["messageBack"].hide()
