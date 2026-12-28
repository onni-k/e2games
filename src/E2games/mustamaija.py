# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Musta Maija screen: the stock with the trump card on the left, the
# attack in the middle (with the cards that beat it), the hand below; phones
# may play on the seats.
from . import _
from . import mustamaija_engine as engine
from . import theme
from .cardtools import SUITS
from .handseats import HandSeats
from .panelscreen import PanelScreen

ROOM = 24
CW, CH = 90, 126
HAND_Y = 566
LED_X, LED_Y, LED_STEP = 260, 200, 110
STOCK_X, STOCK_Y = 50, 200


def picName(card):
	"""The ace is 14 here, 1 in the pictures."""
	return "c%02d%s" % (1 if card[0] == 14 else card[0], SUITS[card[1]])


class E2MustaMaija(HandSeats, PanelScreen):
	NAME = "mustamaija"
	ENGINE = engine
	GAME_CLASS = engine.Game
	BG = theme.TABLE
	LOW, HIGH, USUAL = 3, 5, 4

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.cursor = 0
		self.chosen = []                 # the cards chosen for the attack
		self.label("players", 30, 14, 860, 66, 20, theme.TEXT, "center", valign="top")
		self.pix("trump", STOCK_X + 30, STOCK_Y + 20, CW, CH, 2)
		self.pix("stock", STOCK_X, STOCK_Y, CW, CH, 3)
		self.label("stockCount", STOCK_X - 40, STOCK_Y + CH + 24, CW + 120, 60, 19, theme.SOFT, "center", valign="top")
		for i in range(engine.HAND):
			self.pix("led%d" % i, LED_X + i * LED_STEP, LED_Y, CW, CH, 4)
			self.pix("beat%d" % i, LED_X + i * LED_STEP + 16, LED_Y + 36, CW, CH, 5)
		self.label("event", 30, 432, 860, 34, 22, theme.SOFT, "center")
		self.label("hint", 30, 470, 860, 34, 20, theme.GOLD, "center")
		for i in range(ROOM):
			self.pix("h%d" % i, 0, HAND_Y, CW, CH, 20 + i)
		self.pix("cursor", 0, 0, CW + 8, CH + 8, 21 + ROOM)
		self.messageArea = (190, 200, 540, 190)
		self.buildPanel()

	def options(self):
		return [("level", _("Computer level"), [(1, _("normal")), (0, _("easy"))])]

	def newGame(self):
		return engine.Game(len(self.seats()), self.option("level"))

	def finished(self):
		return False                     # the losses are kept

	def helpLines(self):
		return [_("LEFT / RIGHT: choose a card"), _("OK: choose for the attack / beat"), _("GREEN: attack / take the rest"), _("EXIT: save and back to menu"), "",
			_("Attack the next player with one or more cards of one suit. Beat with a higher card of the suit or with a trump; take what you can not beat. Fill up to five cards from the stock. The queen of spades - Musta Maija - beats nothing and can not be beaten: the last one with cards loses.")]

	def gameKeys(self):
		return {"green": (_("attack / take the rest"), self.keyGo)}

	# ---- the course of the game ----------------------------------------------------
	def begin(self):
		self.cursor = 0
		self.chosen = []
		self.goOn()

	def mine(self):
		g = self.game
		return g.state != engine.ROUND_OVER and self.tv(g.turn())

	def turnSeat(self):
		return None

	def goOn(self):
		g = self.game
		if g.state != engine.ROUND_OVER and self.computer(g.turn()):
			self.later(900)
		self.cursor = min(self.cursor, max(0, len(g.hands[0]) - 1))

	def step(self):
		g = self.game
		if g.state != engine.ROUND_OVER and self.computer(g.turn()):
			g.computerStep()
			self.goOn()
			self.draw()

	def gameOk(self):
		g = self.game
		if g.state == engine.ROUND_OVER:
			g.nextRound()
			self.cursor = 0
			self.chosen = []
		elif not self.mine() or not g.hands[0]:
			return None
		else:
			card = g.hands[0][self.cursor]
			if g.state == engine.ATTACK:
				self.choose(card)
			elif not g.beat(card):
				return None
		self.goOn()
		self.draw()

	def choose(self, card):
		"""A card for the attack, or back again; only one suit."""
		if card in self.chosen:
			self.chosen.remove(card)
		elif self.chosen and self.chosen[0][1] != card[1]:
			self.chosen = [card]
		elif len(self.chosen) < self.game.most():
			self.chosen.append(card)

	def keyGo(self):
		g = self.game
		if not self.mine():
			return
		if g.state == engine.ATTACK:
			cards = self.chosen or ([g.hands[0][self.cursor]] if g.hands[0] else [])
			if not g.lead(cards):
				return
			self.chosen = []
		else:
			g.done()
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
		hand = g.hands[seat]
		turn = g.state != engine.ROUND_OVER and g.turn() == seat
		buttons = []
		if turn and g.state == engine.ATTACK:
			chosen = self.__dict__.setdefault("phoneChosen", {}).get(seat, [])
			chosen = [c for c in chosen if c in hand]
			on = list(hand)
			status = _("Attack %s: choose the cards") % self.playerName(g.defender) + ("\n" + _("At most %d cards") % g.most())
			if chosen:
				buttons.append({"label": _("Attack with %d") % len(chosen), "action": {"do": "lead"}})
		elif turn:
			chosen = []
			on = [c for c in hand if g.targets(c)]
			status = _("Beat the cards - or take them")
			buttons.append({"label": _("Take the rest"), "action": {"do": "take"}})
		else:
			chosen, on = [], []
			if g.state == engine.ROUND_OVER:
				status = self["message"].getText()
				buttons.append({"label": _("Next round"), "action": {"do": "next"}})
			elif g.out(seat):
				status = _("You are out - well done!")
			else:
				status = _("%s is playing...") % self.playerName(g.turn())
		cards = [{"pic": "cards/" + picName(c), "on": c in on or c in chosen, "action": {"do": "card", "card": list(c)}} for c in hand]
		for item, c in zip(cards, hand):
			if c in chosen:
				item["on"] = True
		table = ["cards/" + picName(c) for c in g.led] + ["cards/" + picName(c) for c in g.beats.values()]
		text = self.playersText() + "\n" + _("Trump: %s") % self.suitName(g.trump) + "    " + _("Stock: %d") % len(g.stock)
		if chosen:
			text += "\n" + _("Chosen: %d") % len(chosen)
		return {"title": self.gameTitle(), "text": text, "table": table, "status": status, "turn": turn, "cards": cards, "buttons": buttons}

	def phoneAct(self, seat, action):
		g = self.game
		do = action.get("do")
		if do == "next" and self.phone(seat) and g.state == engine.ROUND_OVER:
			self.gameOk()
			return True
		if g.state == engine.ROUND_OVER or g.turn() != seat or not self.phone(seat) or not self.execing:
			return False
		chosen = self.__dict__.setdefault("phoneChosen", {}).setdefault(seat, [])
		done = False
		if do == "card":
			try:
				card = tuple(int(v) for v in action.get("card", ()))
			except (TypeError, ValueError):
				return False
			if card not in g.hands[seat]:
				return False
			if g.state == engine.ATTACK:
				if card in chosen:
					chosen.remove(card)
				elif chosen and chosen[0][1] != card[1]:
					chosen[:] = [card]
				elif len(chosen) < g.most():
					chosen.append(card)
				return True
			done = g.beat(card)
		elif do == "lead" and g.state == engine.ATTACK:
			done = g.lead([c for c in chosen if c in g.hands[seat]])
			if done:
				chosen[:] = []
		elif do == "take" and g.state == engine.DEFEND:
			done = g.done()
		if done:
			self.goOn()
			self.draw()
		return done

	# ---- drawing ----------------------------------------------------------------------
	@staticmethod
	def suitName(suit):
		return (_("spades"), _("hearts"), _("diamonds"), _("clubs"))[suit]

	def playersText(self):
		g = self.game
		parts = []
		for p in range(g.players):
			if g.out(p):
				state = _("out")
			else:
				state = _("%d cards") % len(g.hands[p])
			mark = "\u00bb " if g.state != engine.ROUND_OVER and p == g.turn() else ""
			parts.append("%s%s: %s" % (mark, self.playerName(p), state))
		return "    ".join(parts)

	def event(self):
		last = self.game.last
		if not last:
			return ""
		attacker, defender, led, beaten, taken = last
		if taken:
			return _("%s took %d cards") % (self.playerName(defender), len(taken))
		return _("%s beat everything") % self.playerName(defender)

	def draw(self):
		g = self.game
		size = ":%dx%d" % (CW, CH)
		self.setText("players", self.playersText())
		self.place("trump", "cards/" + picName(g.trumpCard) + size if g.stock else "table/suit_" + SUITS[g.trump])
		self.place("stock", "cards/back" + size if len(g.stock) > 1 else None)
		self.setText("stockCount", _("Trump: %s") % self.suitName(g.trump) + "\n" + _("Stock: %d") % len(g.stock))
		for i in range(engine.HAND):
			self.place("led%d" % i, "cards/" + picName(g.led[i]) + size if i < len(g.led) else None)
			beat = g.beats.get(i)
			self.place("beat%d" % i, "cards/" + picName(beat) + size if beat else None)
		self.setText("event", self.event())
		mine = self.mine()
		hand = g.hands[0]
		hidden = self.handHidden(mine) and g.state != engine.ROUND_OVER
		if mine and g.state == engine.ATTACK:
			up = [i for i, c in enumerate(hand) if c in self.chosen]
		elif mine:
			up = [i for i, c in enumerate(hand) if g.targets(c)]
		else:
			up = []
		pics = ["cards/back" + size if hidden else "cards/" + picName(c) + size for c in hand]
		places = self.row("h", ROOM, pics, 40, 880, HAND_Y, CW, CW + 6, up)
		if mine and places and self.cursor < len(places):
			self.place("cursor", "table/cursor", places[self.cursor][0] - 4, places[self.cursor][1] - 4)
		else:
			self.place("cursor", None)
		text = hint = ""
		if g.state == engine.ROUND_OVER:
			text = _("%s is Musta Maija!") % self.playerName(g.loser) + "\n" + _("Press OK for the next round")
		elif mine and g.state == engine.ATTACK:
			hint = _("Attack %s: OK chooses cards of one suit, GREEN attacks") % self.playerName(g.defender)
		elif mine:
			hint = _("Beat with OK - GREEN: take the rest")
		elif g.out(0) and not self.phone(0):
			hint = _("You are out - well done!")
		else:
			hint = _("%s is playing...") % self.playerName(g.turn())
		self.setText("hint", hint)
		self.side(_("Lost rounds"), ["%s: %d" % (self.playerName(p), g.losses[p]) for p in range(g.players)], "")
		self.message(text)
