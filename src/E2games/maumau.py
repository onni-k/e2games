# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Mau-Mau screen.
from . import _
from . import maumau_engine as engine
from . import theme
from .cardtools import SUITS, cardName
from .panelscreen import PanelScreen
from .seats import ComputerSeats

ROOM, BACKS = 20, 9
CW, CH = 90, 126
SMALL = (50, 70)
HAND_Y = 560
DECK_X, PILE_X, MID_Y = 350, 480, 250
SEATS = {2: (460,), 3: (240, 680), 4: (165, 460, 755)}


class E2MauMau(ComputerSeats, PanelScreen):
	NAME = "maumau"
	ENGINE = engine
	GAME_CLASS = engine.Game
	BG = theme.TABLE

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.cursor = 0
		self.pick = 0
		for p in range(3):
			for i in range(BACKS):
				self.pix("b%d_%d" % (p, i), 0, 0, SMALL[0], SMALL[1], 2 + i)
			self.label("name%d" % p, 30, 120, 280, 60, 21, theme.TEXT, "center", valign="top")
		self.pix("deck", DECK_X, MID_Y, CW, CH)
		self.pix("pile", PILE_X, MID_Y, CW, CH)
		self.pix("suit", PILE_X + CW + 20, MID_Y + 35, 56, 56)
		self.label("event", 30, 400, 860, 34, 22, theme.SOFT, "center")
		self.pix("pickframe", 0, 0, 68, 68, 11)
		for s in range(4):
			self.pix("pick%d" % s, 326 + s * 72, 452, 56, 56, 12)
		for i in range(ROOM):
			self.pix("h%d" % i, 0, HAND_Y, CW, CH, 14 + i)
		self.pix("cursor", 0, 0, CW + 8, CH + 8, 15 + ROOM)
		self.messageArea = (190, 210, 540, 190)
		self.buildPanel()

	def options(self):
		return [("players", _("Computer players"), [(n, str(n)) for n in (2, 1, 3)]),
			("level", _("Computer level"), [(1, _("normal")), (0, _("easy"))]),
			("cards", _("Cards at the start"), [(n, str(n)) for n in (5, 6, 7)]),
			("target", _("Points to win"), [(n, str(n)) for n in (200, 400, 100)]),
			("call", _("Say Mau yourself"), [(1, _("yes")), (0, _("no"))])]

	def newGame(self):
		return engine.Game(self.option("players") + 1, self.option("level"), self.option("cards"), self.option("target"), call=bool(self.option("call")))

	def finished(self):
		return self.game.state == engine.MATCH_OVER

	def helpLines(self):
		return [_("LEFT / RIGHT: choose a card or the deck"), _("OK: play / draw"), _("RED: say Mau"), _("EXIT: save and back to menu"), "",
			_("Match the suit or the rank. 7: the next one draws two (sevens add up). 8: the next one is passed over. A jack fits on everything but a jack and chooses the suit; the last card a jack counts double."),
			_("Say Mau before or right after the last card but one, else you draw two.")]

	def gameKeys(self):
		return {"red": (_("say Mau"), self.keySay), "green": (_("draw a card"), self.keyDraw)}

	def keySay(self):
		if self.game.say():
			self.draw()

	# ---- the course of the game ----------------------------------------------------
	def begin(self):
		self.cursor = 0
		self.goOn()

	def mine(self):
		return self.game.turn == 0 and self.game.state in (engine.PLAY, engine.SUIT)

	def goOn(self):
		g = self.game
		if g.state in (engine.PLAY, engine.SUIT) and g.turn:
			self.later(1800 if g.silent else 900)       # time to say it
		elif self.mine():
			options = g.options()
			if g.state == engine.SUIT:
				self.pick = g.bestSuit(g.hands[0])
			elif options and (self.cursor >= len(g.hands[0]) or g.hands[0][self.cursor] not in options):
				self.cursor = g.hands[0].index(options[0])
			elif not options:
				self.cursor = len(g.hands[0])

	def step(self):
		if self.game.turn and self.game.state in (engine.PLAY, engine.SUIT):
			self.game.computerStep()
			self.goOn()
			self.draw()

	def gameOk(self):
		g = self.game
		if g.state == engine.MATCH_OVER:
			return self.restart()
		if g.state == engine.ROUND_OVER:
			g.deal()
			self.cursor = 0
		elif not self.mine():
			return None
		elif g.state == engine.SUIT:
			g.choose(self.pick)
		elif self.cursor < len(g.hands[0]):
			if not g.play(g.hands[0][self.cursor]):
				return None
		else:
			return self.keyDraw()
		self.goOn()
		self.draw()

	def keyDraw(self):
		if self.mine() and (self.game.keep() if self.game.drawn is not None else self.game.draw()):
			if self.game.drawn is not None:
				self.cursor = self.game.hands[0].index(self.game.drawn)
			self.goOn()
			self.draw()

	def gameMove(self, dx, dy):
		if self.game.state == engine.SUIT:
			self.pick = (self.pick + (dx or dy)) % 4
		elif dy:
			self.cursor = len(self.game.hands[0]) if dy < 0 else 0
		else:
			self.cursor = (self.cursor + dx) % (len(self.game.hands[0]) + 1)
		self.draw()

	# ---- drawing ----------------------------------------------------------------------
	def playerName(self, p):
		return _("Computer %d") % p if p else _("You")

	def event(self):
		if not self.game.last:
			return ""
		player, what, thing = self.game.last
		if what == "draw":
			return _("%s: %d cards drawn") % (self.playerName(player), thing)
		if what == "silent":
			return _("%s: Mau not said - %d cards drawn") % (self.playerName(player), thing)
		if player == 0 and self.game.silent:
			return ""
		left = len(self.game.hands[player])
		return "%s: %s" % (self.playerName(player), _("Mau!") if left == 1 else _("Mau-Mau!")) if left < 2 else ""

	def draw(self):
		g = self.game
		seats = SEATS[g.players]
		for p in range(3):
			there = p < len(seats)
			cards = len(g.hands[p + 1]) if there else 0
			middle = seats[p] if there else 0
			self.row("b%d_" % p, BACKS, ["cards/back:%dx%d" % SMALL] * cards, middle - 110, middle + 110, 36, SMALL[0], 22)
			if there:
				self.moveBox("name%d" % p, middle - 140, 114)
				turn = "\u25b6 " if g.turn == p + 1 and g.state in (engine.PLAY, engine.SUIT) else ""
				self.setText("name%d" % p, turn + self.playerName(p + 1) + ": " + _("%d cards") % cards)
			else:
				self.setText("name%d" % p, "")
		size = ":%dx%d" % (CW, CH)
		self.place("deck", "cards/back" + size if g.pile or len(g.discard) > 1 else None)
		self.place("pile", "cards/" + cardName(g.top()) + size)
		self.place("suit", "table/suit_" + SUITS[g.suit])
		self.setText("event", self.event())
		choosing = self.mine() and g.state == engine.SUIT
		for s in range(4):
			self.place("pick%d" % s, "table/suit_" + SUITS[s] if choosing else None)
		self.place("pickframe", "table/round" if choosing else None, 320 + self.pick * 72, 446)
		playing = self.mine() and g.state == engine.PLAY
		hand = g.hands[0]
		up = [i for i, c in enumerate(hand) if c in g.options()] if playing else []
		places = self.row("h", ROOM, ["cards/" + cardName(c) + size for c in hand], 40, 880, HAND_Y, CW, CW + 6, up)
		if not playing:
			self.place("cursor", None)
		elif self.cursor < len(places):
			self.place("cursor", "table/cursor", places[self.cursor][0] - 4, places[self.cursor][1] - 4)
		else:
			self.place("cursor", "table/cursor", DECK_X - 4, MID_Y - 4)
		text = status = ""
		if g.state in (engine.ROUND_OVER, engine.MATCH_OVER):
			text = _("You win!") if g.winner == 0 else _("%s wins!") % self.playerName(g.winner)
			text += "\n" + _("+%d points") % g.points + "\n"
			text += _("Press OK for the next round") if g.state == engine.ROUND_OVER else _("Press OK for a new game")
		elif choosing:
			status = _("Choose the suit, then OK")
		elif playing:
			if g.drawn is not None:
				status = _("OK: play the card - GREEN: keep it")
			elif up:
				status = _("Your turn") + (" - " + _("Mau!") if g.said else "")
			else:
				status = _("Draw %d cards: OK") % g.owed if g.owed else _("No card fits - draw one: OK")
		else:
			status = _("%s is playing...") % self.playerName(g.turn)
		self.side(_("Points (to %d)") % g.target, ["%s: %d" % (self.playerName(p), g.scores[p]) for p in range(g.players)], status)
		self.message(text)
