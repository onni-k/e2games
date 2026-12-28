# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Last Card screen (Enigma2 front end for lastcard_engine).

from enigma import eTimer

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
from .imageload import attachSkinImages, imageFolder, prepareSkin
from .keyhelp import keyLabels, keySkin
from . import lastcard_engine as le
from . import gamesave
from . import qr
from . import remote
from .imageload import svgPixmap
from .seats import COMPUTER, PHONE, REMOTE, Plan, Seats
from .storage import loadSettings, saveSettings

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
QR_SIZE = 380
BG = "#0b5a2a"
SAVE_FILE = "/etc/enigma2/e2games_lastcard.json"


class E2LastCard(Seats, Drawing, Screen, HelpableScreen):
	NAME = "lastcard"

	def __init__(self, session):
		self.colorKeys = {"red": _("RED: computer level (new match)"), "green": _("GREEN: players (new match)"),
			"yellow": _("YELLOW: new match"), "blue": _("BLUE: house rules 0 and 7 (new match)")}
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
		label("phoneKey", 20, 94, 300, 26, 18, "#ffe060")
		label("scores", 960, 4, 300, 146, 16, "#ffffff", valign="top")
		label("direction", 760, 300, 110, 40, 22, "#bfe8c8")
		label("pileInfo", DECK_X - 170, DECK_Y + CH // 2 - 13, 160, 26, 17, "#bfe8c8", "right")
		label("status", 240, 440, 800, 60, 24, "#ffe060", "center", "center")
		label("hint", 960, 150, 300, 90, 15, "#bfe8c8", valign="top")
		parts.append(keySkin(self.colorKeys, 960, 535, 300, 15, v, BG))
		label("message", 340, 230, 600, 200, 28, "#ffffff", "center", "center", 'borderWidth="2" borderColor="#000000" ', z=60)
		# playing with phones: the panel of key 0
		parts.append('<widget name="phoneBack" position="%d,%d" size="%d,%d" backgroundColor="#0c1830" zPosition="70" />' % (v(170), v(110), v(940), v(440)))
		parts.append('<widget name="qr" position="%d,%d" size="%d,%d" zPosition="71" alphatest="blend" />' % (v(200), v(140), v(QR_SIZE), v(QR_SIZE)))
		label("phoneText", 600, 140, 480, 380, 22, "#ffffff", "left", "top", z=71)
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + gameName("lastcard"))

		self.pixNames = ["deck", "pile", "colour", "frame", "pickframe"] + ["pick%d" % i for i in range(4)] + ["h%d" % i for i in range(HAND_MAX)]
		self.pixNames += ["o%d_%d" % (p, k) for p in range(1, 4) for k in range(SHOWN_BACKS)]
		for name in self.pixNames:
			self[name] = Pixmap()
		for p in range(1, 4):
			self["oname%d" % p] = Label("")
		self["title"] = Label(gameName("lastcard"))
		self["game"] = Label(groupName("lastcard"))
		self["phoneKey"] = Label("")
		self["scores"] = Label("")
		self["direction"] = Label("")
		self["pileInfo"] = Label("")
		self["status"] = Label("")
		self["hint"] = Label("")
		keyLabels(self, self.colorKeys)
		self["message"] = Label("")
		self["phoneBack"] = Label("")
		self["qr"] = Pixmap()
		self["phoneText"] = Label("")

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
			"green": (self.openSeats, _("Players (new match)")),
			"yellow": (self.openSeats, _("New match")),
			"blue": (self.keyHouse, _("House rules 0 and 7 (new match)")),
		}, -1)
		self["numberActions"] = HelpableActionMap(self, "NumberActions", {
			"0": (self.keyPhones, _("Play with phones")),
			"1": (self.keyTvSeat, _("The remote control seat for a phone too")),
		}, -1)

		data = loadSettings(SAVE_FILE)
		self.settings = data
		if "seats" not in data:                       # the settings of older versions
			data["seats"] = [REMOTE] + [COMPUTER] * (max(2, min(4, int(data.get("players", 4)))) - 1)
		self.seenView = {}
		saved, extra = gamesave.restore("lastcard", le, le.Game)
		if saved is not None and saved.state != saved.MATCH_OVER:
			self.game = saved            # the match you left last time
		else:
			self.game = le.Game(players=int(data.get("players", 4)), level=int(data.get("level", 1)) % len(le.LEVELS), house=bool(data.get("house")))
		self.cursor = 0
		self.pickIndex = 0
		self.other = 1               # the player to swap hands with
		self.drawn = {}
		self.table = None
		self.phonesShown = False
		self.tvSeat = False                     # the seat of the remote control may go to a phone
		self.timer = eTimer()
		self.timer.callback.append(self.computerPlays)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.cardScale))

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in self.pixNames + ["qr"]:
			self[name].hide()
		self["phoneBack"].hide()
		self.table = remote.start("lastcard", self.phoneSeats(), self.remoteView, self.remoteAct, self.phoneJoined)
		self.advance()

	def gameStop(self):
		self.timer.stop()
		if self.table:
			remote.stop(self.table)
			self.table = None
		saveSettings(SAVE_FILE, {"players": self.game.players, "level": self.game.level, "house": self.game.house, "seats": self.settings.get("seats")})
		game = self.game
		if game.state != game.MATCH_OVER:
			gamesave.store("lastcard", game, le)
		else:
			gamesave.forget("lastcard")

	def humanTurn(self):
		game = self.game
		return game.turn == 0 and game.state in (game.PLAY, game.COLOUR, game.SWAP) and not self.phone(0)

	# ---- playing with phones -------------------------------------------------
	def phoneSeats(self):
		"""Seats a phone may take: those of the computer, and first the TV seat when it is free for phones."""
		return ([0] if self.tvSeat else []) + list(range(1, self.game.players))

	def phone(self, p):
		"""A phone plays on seat p (instead of the computer)."""
		return bool(self.table) and self.table.seated(p)

	def phonesPlaying(self):
		return any(self.phone(p) for p in range(self.game.players))

	def keyTvSeat(self):
		"""In the panel of key 0: the seat of the remote control for a phone too."""
		if not self.phonesShown or not self.table:
			return
		self.tvSeat = not self.tvSeat
		if not self.tvSeat:
			for token, seat in list(self.table.players.items()):
				if seat == 0:
					self.table.leave(token)
		self.table.free = self.phoneSeats()
		self.draw()

	def phoneJoined(self, seat, name):
		self.advance()

	def keyPhones(self):
		self.phonesShown = not self.phonesShown
		if self.phonesShown and self.table:
			try:
				self["qr"].instance.setPixmap(svgPixmap(qr.svg(remote.url(self.table)), self.px(QR_SIZE), self.px(QR_SIZE)))
			except Exception as err:  # pylint: disable=broad-exception-caught  # the panel shows the address anyway
				print("[E2games] no QR code: %s" % err)
		self.draw()

	def phoneText(self):
		table = self.table
		if not table:
			return _("Playing with phones does not work here.")
		lines = [_("Play with phones"), "", _("Open on the phone:"), remote.shortUrl(), _("Code: %s") % table.code, ""]
		names = [_("%d: %s") % (p, table.names[p]) for p in sorted(table.names) if p < self.game.players]
		lines += names or [_("No phone has joined yet.")]
		free = len([p for p in self.phoneSeats() if not table.seated(p)])
		lines += ["", _("Free seats: %d (GREEN: more players)") % free,
			_("1: the remote control seat for a phone too: %s") % (_("yes") if self.tvSeat else _("no")), _("0: close")]
		return "\n".join(lines)

	def remoteView(self, seat):
		game = self.game
		names = ["%s: %d" % (self.playerName(p), len(game.hands[p])) for p in range(game.players)]
		if seat >= game.players:
			return {"title": gameName("lastcard"), "text": _("This seat is not in the game now."), "status": ""}
		turn = game.turn == seat and game.state in (game.PLAY, game.COLOUR, game.SWAP)
		hand = game.hands[seat]
		opts = game.options(seat) if turn and game.state == game.PLAY else []
		cards = [{"pic": "lastcard/%s_%s" % c, "on": i in opts, "action": {"do": "play", "card": i}} for i, c in enumerate(hand)]
		buttons = []
		colourNames = {"r": _("red"), "y": _("yellow"), "g": _("green"), "b": _("blue")}
		css = {"r": "#d33c3c", "y": "#d6a516", "g": "#2f9a49", "b": "#2f6fd6"}
		if turn and game.state == game.PLAY:
			if game.drawn is not None:
				status = _("Play the card you drew, or keep it")
				buttons.append({"label": _("Keep the card"), "action": {"do": "keep"}})
			else:
				status = _("Your turn - colour: %s") % colourNames[game.colour] if opts else _("No card fits - draw a card")
				buttons.append({"label": _("Draw a card"), "action": {"do": "draw"}})
		elif turn and game.state == game.COLOUR:
			status = _("Choose a colour")
			buttons += [{"label": colourNames[c], "colour": css[c], "action": {"do": "colour", "colour": c}} for c in le.COLOURS]
		elif turn and game.state == game.SWAP:
			status = _("Swap hands with:")
			buttons += [{"label": self.playerName(p), "action": {"do": "swap", "other": p}} for p in range(game.players) if p != seat]
		elif game.state in (game.ROUND_OVER, game.MATCH_OVER):
			status = self["message"].getText()
			buttons.append({"label": _("New match") if game.state == game.MATCH_OVER else _("Next round"), "action": {"do": "next"}})
		else:
			status = _("%s is playing...") % self.playerName(game.turn)
		if len(hand) == 1 and game.state == game.PLAY:
			status += "\n" + _("Last card!")
		score = "  ".join("%s %d" % (self.playerName(p), game.scores[p]) for p in range(game.players))
		return {"title": gameName("lastcard"), "text": "\n".join(names) + "\n" + _("Points (to %d)") % le.TARGET + ": " + score,
			"table": ["lastcard/%s_%s" % game.top()], "status": status, "turn": turn, "cards": cards, "buttons": buttons}

	def remoteAct(self, seat, action):
		game = self.game
		if action.get("do") == "next" and self.phone(seat) and game.state in (game.ROUND_OVER, game.MATCH_OVER):
			self.keyOk()                        # the next round, as OK on the remote control
			return True
		if game.turn != seat or not self.phone(seat):
			return False
		do = action.get("do")
		done = False
		try:
			if game.state == game.PLAY and do == "play":
				done = game.play(int(action.get("card", -1)))
			elif game.state == game.PLAY and do == "draw" and game.drawn is None:
				game.draw()
				done = True
			elif game.state == game.PLAY and do == "keep" and game.drawn is not None:
				game.pass_turn()
				done = True
			elif game.state == game.COLOUR and do == "colour" and action.get("colour") in le.COLOURS:
				game.choose_colour(action["colour"])
				done = True
			elif game.state == game.SWAP and do == "swap":
				done = game.swap(int(action.get("other", -1)))
		except (TypeError, ValueError):
			return False
		if done:
			self.advance()
		return done

	def advance(self):
		"""After every move: let the computer play, or wait for the person or a phone."""
		game = self.game
		if game.state == game.PLAY and game.turn != 0 and not self.phone(game.turn):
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
			if game.state != game.PLAY or game.turn == 0 or self.phone(game.turn):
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
		if game.state == game.COLOUR and self.humanTurn():
			self.pickIndex = (self.pickIndex + step) % 4
		elif game.state == game.SWAP:
			if self.humanTurn():
				self.other = 1 + (self.other - 1 + step) % (game.players - 1)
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
		if game.state == game.SWAP:
			game.swap(self.other)
			self.cursor = 0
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
			elif game.state == game.SWAP:
				self.other = game.best_swap()
			self.cursor = min(self.cursor, len(game.hands[0]))
			self.advance()

	def keyNewMatch(self):
		self.timer.stop()
		self.game.new_match()
		self.cursor = 0
		if self.table:
			self.table.free = self.phoneSeats()
		self.advance()

	def keyLevel(self):
		self.game.level = (self.game.level + 1) % len(le.LEVELS)
		self.keyNewMatch()

	def keyHouse(self):
		self.game.house = not self.game.house
		self.keyNewMatch()

	def keyPlayers(self):
		self.game.players = 2 + (self.game.players - 1) % 3
		self.keyNewMatch()

	# ---- the seats of a new match ---------------------------------------
	def seatPlan(self):
		return Plan(2, 4, [REMOTE, COMPUTER, COMPUTER, COMPUTER], kinds=(COMPUTER,), first=(REMOTE,))

	def gameTitle(self):
		return gameName("lastcard")

	def useSeats(self, kinds):
		self.tvSeat = kinds[0] == PHONE
		self.game.players = len(kinds)
		self.keyNewMatch()

	def phoneView(self, seat):
		return self.remoteView(seat)

	def phoneAct(self, seat, action):
		return self.remoteAct(seat, action)

	# ---- drawing --------------------------------------------------------
	def playerName(self, p):
		if self.phone(p):
			return self.table.names[p]
		return _("You") if p == 0 else _("Computer %d") % p

	def noteText(self):
		"""Whose hands have changed places (house rules)."""
		note = self.game.note
		if not note:
			return ""
		if note[0] == "pass":
			return _("0: all hands were passed on")
		return _("7: %s and %s have swapped hands") % (self.playerName(note[1]), self.playerName(note[2]))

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
		hidden = (self.phone(0) or (self.phonesPlaying() and not self.humanTurn())) and game.state not in (game.ROUND_OVER, game.MATCH_OVER)
		for i in range(HAND_MAX):
			if i < n:
				y = HAND_Y - (LIFT if i in opts else 0)
				self.place("h%d" % i, "back" if hidden else "%s_%s" % hand[i], int(x0 + i * step), y)
			else:
				self.place("h%d" % i, None)
		# the deck and the discard pile
		self.place("deck", "back", DECK_X, DECK_Y)
		self.place("pile", "%s_%s" % game.top(), PILE_X, DECK_Y)
		self.place("colour", "dot_" + game.colour, PILE_X + CW + 14, DECK_Y + 10)
		self.setText("direction", "\u00bb\u00bb" if game.direction > 0 else "\u00ab\u00ab")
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
		choosing = game.state == game.COLOUR and self.humanTurn()
		swapping = game.state == game.SWAP and self.humanTurn()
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
				mark = "\u00bb " if (swapping and p == self.other) or (game.turn == p and game.state == game.PLAY) else ""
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
		lines.append(_("House rules: %s") % (_("on") if game.house else _("off")))
		self.setText("scores", "\n".join(lines))
		if game.house:
			hint = _("0: everybody passes the hand on. 7: swap hands with a player of your choice. Match the colour or the symbol. First to %d points wins.")
		else:
			hint = _("LEFT / RIGHT: choose a card or the deck, OK: play / draw. Match the colour or the symbol. First to %d points wins.")
		self.setText("hint", hint % le.TARGET)
		# messages
		colourNames = {"r": _("red"), "y": _("yellow"), "g": _("green"), "b": _("blue")}
		message = ""
		if game.state in (game.ROUND_OVER, game.MATCH_OVER):
			who = self.playerName(game.winner)
			if game.winner == 0 and not self.phone(0):
				message = _("You won the round!")
			else:
				message = _("%s won the round") % who
			message += "\n" + _("+%d points") % game.round_points
			if game.state == game.MATCH_OVER:
				message += "\n" + (_("You win the match!") if game.winner == 0 and not self.phone(0) else _("%s wins the match") % who)
				message += "\n" + _("Press OK for a new match")
			else:
				message += "\n" + _("Press OK for the next round")
			status = ""
		elif choosing:
			status = _("Choose a colour: LEFT / RIGHT, OK")
		elif swapping:
			status = _("Swap hands with: %s (LEFT / RIGHT, OK)") % self.playerName(self.other)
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
		if status and self.noteText():
			status += "\n" + self.noteText()
		self.setText("status", status)
		self.setText("message", message)
		phones = len([p for p in range(game.players) if self.phone(p)])
		self.setText("phoneKey", (_("0: phones (%d playing)") % phones) if phones else _("0: play with phones"))
		self.setShown("phoneBack", self.phonesShown)
		self.setShown("qr", self.phonesShown and bool(self.table))
		self.setText("phoneText", self.phoneText() if self.phonesShown else "")
		if self.table:
			self.table.changed()
