# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Ristiseiska screen: the rows of the four suits in the middle, the
# hand below; phones may play on the seats.
from . import _
from . import ristiseiska_engine as engine
from . import theme
from .cardtools import SUITS, cardName
from .handseats import HandSeats
from .panelscreen import PanelScreen

ROOM = 30
CW, CH = 90, 126
SMALL = (50, 70)
HAND_Y = 566
ROW_X, ROW_STEP, ROW_Y, ROW_H = 190, 44, 100, 80
SUIT_ORDER = (3, 1, 0, 2)     # clubs on top, then hearts, spades, diamonds


class E2Ristiseiska(HandSeats, PanelScreen):
	NAME = "ristiseiska"
	ENGINE = engine
	GAME_CLASS = engine.Game
	BG = theme.TABLE
	LOW, HIGH, USUAL = 3, 5, 4

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.cursor = 0
		self.label("players", 30, 14, 860, 66, 20, theme.TEXT, "center", valign="top")
		for row, suit in enumerate(SUIT_ORDER):
			self.pix("suit%d" % suit, ROW_X - 74, ROW_Y + row * ROW_H + 6, 56, 56, 2)
			for rank in range(1, 14):
				self.pix("t%d_%d" % (suit, rank), 0, 0, SMALL[0], SMALL[1], 3 + rank)
		self.label("event", 30, 432, 860, 34, 22, theme.SOFT, "center")
		self.label("hint", 30, 470, 860, 34, 20, theme.GOLD, "center")
		for i in range(ROOM):
			self.pix("h%d" % i, 0, HAND_Y, CW, CH, 20 + i)
		self.pix("cursor", 0, 0, CW + 8, CH + 8, 21 + ROOM)
		self.messageArea = (190, 200, 540, 190)
		self.buildPanel()

	def options(self):
		return [("level", _("Computer level"), [(1, _("normal")), (0, _("easy"))]),
			("target", _("Points that end the match"), [(n, str(n) if n else _("one round")) for n in engine.TARGETS])]

	def newGame(self):
		return engine.Game(len(self.seats()), self.option("level"), self.option("target"))

	def finished(self):
		return self.game.state == engine.MATCH_OVER

	def helpLines(self):
		return [_("LEFT / RIGHT: choose a card"), _("OK: play the card / take one"), _("GREEN: no more card (after a king or an ace)"), _("EXIT: save and back to menu"), "",
			_("The seven of clubs begins. A six goes on a seven, the eight after the six, the five after the eight; then the rows grow card by card down to the ace and up to the king. Who can not play takes a card from the player before. After a king or an ace you may play once more. The cards left count as points: the fewest points win.")]

	def gameKeys(self):
		return {"green": (_("no more card"), self.keyStop)}

	# ---- the course of the game ----------------------------------------------------
	def begin(self):
		self.cursor = 0
		self.goOn()

	def mine(self):
		g = self.game
		return self.tv(g.turn) and g.state in (engine.PLAY, engine.EXTRA, engine.GIVE)

	def turnSeat(self):
		return None

	def goOn(self):
		g = self.game
		if g.state in (engine.PLAY, engine.EXTRA, engine.GIVE) and self.computer(g.turn):
			self.later(700)
		elif self.mine():
			options = g.options() if g.state != engine.GIVE else g.hands[0]
			hand = g.hands[0]
			if options and (self.cursor >= len(hand) or hand[self.cursor] not in options):
				self.cursor = hand.index(options[0])
			self.cursor = min(self.cursor, max(0, len(hand) - 1))

	def step(self):
		g = self.game
		if g.state in (engine.PLAY, engine.EXTRA, engine.GIVE) and self.computer(g.turn):
			g.computerStep()
			self.goOn()
			self.draw()

	def gameOk(self):
		g = self.game
		if g.state == engine.MATCH_OVER:
			return self.restart()
		if g.state == engine.ROUND_OVER:
			g.nextRound()
			self.cursor = 0
		elif not self.mine():
			return None
		elif g.state == engine.GIVE:
			g.give(g.hands[0][self.cursor])
		elif not g.options():
			g.take()
		elif self.cursor < len(g.hands[0]):
			if not g.play(g.hands[0][self.cursor]):
				return None
		self.goOn()
		self.draw()

	def keyStop(self):
		if self.mine() and self.game.stop():
			self.goOn()
			self.draw()

	def gameMove(self, dx, dy):
		if self.mine() and self.game.hands[0]:
			self.cursor = (self.cursor + (dx or dy)) % len(self.game.hands[0])
			self.draw()

	# ---- phones -----------------------------------------------------------------------
	def phoneView(self, seat):
		g = self.game
		if seat >= g.players:
			return {"title": self.gameTitle(), "text": _("This seat is not in the game now."), "status": ""}
		turn = g.turn == seat and g.state in (engine.PLAY, engine.EXTRA, engine.GIVE)
		hand = g.hands[seat]
		if turn and g.state == engine.GIVE:
			on = list(hand)
		else:
			on = g.options(seat) if turn else []
		cards = [{"pic": "cards/" + cardName(c), "on": c in on, "action": {"do": "card", "card": list(c)}} for c in hand]
		buttons = []
		if turn and g.state == engine.GIVE:
			status = _("Give %s a card") % self.playerName(g.taker)
		elif turn and g.state == engine.EXTRA:
			status = _("One more card, if you like")
			buttons.append({"label": _("No more card"), "action": {"do": "stop"}})
		elif turn and not on:
			status = _("No card fits")
			buttons.append({"label": _("Take a card from %s") % self.playerName(g.previous(seat)), "action": {"do": "take"}})
		elif turn:
			status = _("Your turn")
		elif g.state in (engine.ROUND_OVER, engine.MATCH_OVER):
			status = self["message"].getText()
			buttons.append({"label": _("New game") if g.state == engine.MATCH_OVER else _("Next round"), "action": {"do": "next"}})
		else:
			status = _("%s is playing...") % self.playerName(g.turn)
		table = []
		for suit in SUIT_ORDER:
			row = g.rows[suit]
			if row:
				table += ["cards/" + cardName((row[0], suit))] + (["cards/" + cardName((row[1], suit))] if row[1] != row[0] else [])
		return {"title": self.gameTitle(), "text": self.playersText(), "table": table, "status": status, "turn": turn, "cards": cards, "buttons": buttons}

	def phoneAct(self, seat, action):
		g = self.game
		do = action.get("do")
		if do == "next" and self.phone(seat) and g.state in (engine.ROUND_OVER, engine.MATCH_OVER):
			self.gameOk()
			return True
		if g.turn != seat or not self.phone(seat) or not self.execing:
			return False
		done = False
		if do == "card":
			try:
				card = tuple(int(v) for v in action.get("card", ()))
			except (TypeError, ValueError):
				return False
			done = g.give(card) if g.state == engine.GIVE else g.play(card)
		elif do == "stop":
			done = g.stop()
		elif do == "take":
			done = g.take()
		if done:
			self.goOn()
			self.draw()
		return done

	# ---- drawing ----------------------------------------------------------------------
	def playersText(self):
		g = self.game
		parts = []
		for p in range(g.players):
			mark = "\u00bb " if p == g.turn and g.state in (engine.PLAY, engine.EXTRA, engine.GIVE) else ""
			parts.append("%s%s: %s" % (mark, self.playerName(p), _("%d cards") % len(g.hands[p])))
		return "    ".join(parts)

	def event(self):
		last = self.game.last
		if not last:
			return ""
		player, what, card = last
		if what == "take":
			return _("%s took a card") % self.playerName(player)
		if what == "pass":
			return _("%s plays no more card") % self.playerName(player)
		return ""

	def draw(self):
		g = self.game
		self.setText("players", self.playersText())
		for row, suit in enumerate(SUIT_ORDER):
			self.place("suit%d" % suit, "table/suit_" + SUITS[suit])
			low, high = g.rows[suit] or (8, 7)
			for rank in range(1, 14):
				shown = low <= rank <= high
				x = ROW_X + (rank - 1) * ROW_STEP
				self.place("t%d_%d" % (suit, rank), "cards/%s:%dx%d" % ((cardName((rank, suit)),) + SMALL) if shown else None, x, ROW_Y + row * ROW_H)
		self.setText("event", self.event())
		mine = self.mine()
		hand = g.hands[0]
		hidden = self.handHidden(mine) and g.state not in (engine.ROUND_OVER, engine.MATCH_OVER)
		size = ":%dx%d" % (CW, CH)
		if mine and g.state == engine.GIVE:
			up = []
		else:
			up = [i for i, c in enumerate(hand) if c in g.options(0)] if mine else []
		pics = ["cards/back" + size if hidden else "cards/" + cardName(c) + size for c in hand]
		places = self.row("h", ROOM, pics, 40, 880, HAND_Y, CW, CW + 6, up)
		if mine and places and self.cursor < len(places):
			self.place("cursor", "table/cursor", places[self.cursor][0] - 4, places[self.cursor][1] - 4)
		else:
			self.place("cursor", None)
		text = hint = ""
		if g.state in (engine.ROUND_OVER, engine.MATCH_OVER):
			text = _("%s wins the round!") % self.playerName(g.roundWinner) + "\n" + _("%d points for the others") % g.points + "\n"
			if g.state == engine.MATCH_OVER and g.target:
				text = _("%s wins the match!") % self.playerName(g.winner) + "\n"
			text += _("Press OK for the next round") if g.state == engine.ROUND_OVER else _("Press OK for a new game")
		elif mine and g.state == engine.GIVE:
			hint = _("Give %s a card: OK") % self.playerName(g.taker)
		elif mine and g.state == engine.EXTRA:
			hint = _("One more card - or GREEN: no more")
		elif mine and not up:
			hint = _("No card fits - OK: take a card from %s") % self.playerName(g.previous(0))
		elif mine:
			hint = _("Your turn")
		elif g.state == engine.GIVE:
			hint = _("%s gives %s a card...") % (self.playerName(g.turn), self.playerName(g.taker))
		else:
			hint = _("%s is playing...") % self.playerName(g.turn)
		self.setText("hint", hint)
		target = _("Points (to %d)") % g.target if g.target else _("Points")
		self.side(target, ["%s: %d" % (self.playerName(p), g.scores[p]) for p in range(g.players)], "")
		self.message(text)
