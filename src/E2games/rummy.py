# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Rummy screen.
from . import _
from . import rummy_engine as engine
from . import theme
from .cardtools import SUITS, cardName
from .panelscreen import PanelScreen
from .seats import ComputerSeats

ROOM = 24
CW, CH = 78, 109
HAND_Y = 590
MINI_W, MINI_H, MINI_STEP = 34, 54, 27
TABLE_X, TABLE_Y, TABLE_W, ROW_H = 36, 130, 850, 62
MINIS = 100
BACKS = 8
SEATS = {2: (460,), 3: (300, 620), 4: (170, 460, 750)}


def big(card):
	return ("table/joker" if card == engine.JOKER else "cards/" + cardName(card)) + ":%dx%d" % (CW, CH)


class E2Rummy(ComputerSeats, PanelScreen):
	NAME = "rummy"
	ENGINE = engine
	GAME_CLASS = engine.Game
	BG = theme.TABLE
	NUMBERS = True

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.cursor = 0
		self.chosen = []              # places in the hand
		self.pile = 0                 # 0: the stock, 1: the discard pile
		self.note = ""
		for p in range(3):
			for i in range(BACKS):
				self.pix("b%d_%d" % (p, i), 0, 0, 34, 48, 2 + i)
			self.label("name%d" % p, 0, 66, 280, 52, 18, theme.TEXT, "center", valign="top")
		for i in range(MINIS):
			self.pix("m%d" % i, 0, 0, MINI_W, MINI_H, 3)
		self.pix("stock", 700, 452, CW, CH)
		self.pix("open", 800, 452, CW, CH)
		self.pix("pileCursor", 0, 0, CW + 8, CH + 8, 5)
		self.label("event", 36, 500, 650, 60, 21, theme.SOFT, valign="top")
		for i in range(ROOM):
			self.pix("h%d" % i, 0, HAND_Y, CW, CH, 14 + i)
		self.pix("cursor", 0, 0, CW + 8, CH + 8, 15 + ROOM)
		self.messageArea = (190, 180, 540, 210)
		self.buildPanel()

	def options(self):
		return [("players", _("Computer players"), [(n, str(n)) for n in (2, 1, 3)]), ("level", _("Computer level"), [(1, _("normal")), (0, _("easy"))]),
			("target", _("The game ends at"), [(n, _("%d points") % n) for n in (200, 300, 500)]), ("fast", _("Speed"), [(False, _("normal")), (True, _("fast"))])]

	def newGame(self):
		return engine.Game(self.option("players") + 1, self.option("level"), self.option("target"))

	def finished(self):
		return self.game.state == engine.OVER

	def helpLines(self):
		return [_("OK: draw / choose cards"), _("GREEN: lay down or add the chosen cards"), _("RED: discard, the end of your turn"), _("0: sort by suit or rank"), _("EXIT: save and back to menu"), "",
			_("Three or more: the same rank, or a row in one suit. The first time at least 40 points. The open card must be used at once. The last card is discarded. Cards left count against you.")]

	def gameKeys(self):
		return {"red": (_("discard"), self.keyDrop), "green": (_("lay down / add"), self.keyLay), "blue": (_("take back"), self.keyBack)}

	# ---- the course of the game -----------------------------------------------------------
	def begin(self):
		self.fresh()
		self.goOn()

	def fresh(self):
		self.cursor, self.chosen, self.pile, self.note = 0, [], 0, ""

	def mine(self):
		return self.game.turn == 0 and self.game.state in (engine.DRAW, engine.PLAY)

	def goOn(self):
		if self.game.turn and self.game.state in (engine.DRAW, engine.PLAY):
			self.later(300 if self.option("fast") else 850)

	def step(self):
		g = self.game
		if g.turn and g.state in (engine.DRAW, engine.PLAY):
			g.computerStep()
			self.goOn()
			self.draw()

	# ---- keys --------------------------------------------------------------------------------
	def gameOk(self):
		g = self.game
		if g.state == engine.OVER:
			return self.restart()
		if g.state == engine.DONE:
			g.deal()
			return self.restartDeal()
		if not self.mine():
			return None
		self.note = ""
		if g.state == engine.DRAW:
			before = list(g.hands[0])
			g.draw(self.pile == 1)
			new = g.hands[0][-1]
			g.sort()
			self.cursor = next((i for i, c in enumerate(g.hands[0]) if c == new and (i >= len(before) or before[i] != new)), 0)
			self.chosen = []
		elif self.cursor in self.chosen:
			self.chosen.remove(self.cursor)
		else:
			self.chosen.append(self.cursor)
		self.draw()

	def restartDeal(self):
		self.begin()
		self.draw()

	def gameMove(self, dx, dy):
		if self.mine() and self.game.state == engine.DRAW:
			self.pile = 1 - self.pile
		elif self.game.hands[0]:
			self.cursor = (self.cursor + (dx or dy)) % len(self.game.hands[0])
		self.draw()

	def gameNumber(self, n):
		if n == 0:
			self.game.bySuit = not self.game.bySuit
			self.game.sort()
			self.chosen = []
			self.draw()

	def cards(self):
		return [self.game.hands[0][i] for i in sorted(self.chosen or [self.cursor])]

	def keyLay(self):
		"""A new meld of the chosen cards; when they are none, each one to a meld on the table."""
		g = self.game
		if not self.mine() or g.state != engine.PLAY:
			return
		self.note = ""
		cards = self.cards()
		if len(cards) >= len(g.hands[0]):
			self.note = _("One card must be left to discard")
		elif not g.lay(cards):
			if not g.mayAdd():
				self.note = _("These cards do not go together") if len(cards) > 2 else _("First lay down 40 points of your own")
			else:
				for card in list(cards):
					# a joker on the table is worth more than a place at the end
					places = sorted(range(len(g.table)), key=lambda at: engine.swapped(g.table[at], card) is None)
					if not any(g.add(card, at) for at in places):
						self.note = _("This does not fit on the table")
		g.sort()
		self.chosen = []
		self.cursor = min(self.cursor, len(g.hands[0]) - 1)
		self.draw()

	def keyBack(self):
		if self.mine() and self.game.takeBack():
			self.game.sort()
			self.chosen, self.note = [], ""
			self.cursor = min(self.cursor, len(self.game.hands[0]) - 1)
			self.draw()

	def keyDrop(self):
		g = self.game
		if not self.mine() or g.state != engine.PLAY:
			return
		cards = self.cards()
		problem = g.problem()
		if len(cards) > 1:
			self.note = _("Discard only one card")
		elif problem:
			self.note = {"first": _("The first time you need 40 points (now %d) - BLUE: take back") % g.points, "taken": _("The open card must be laid down - BLUE: take back"),
				"joker": _("The joker must be laid down again - BLUE: take back")}[problem]
		elif not g.drop(cards[0]):
			self.note = _("A joker can only be the last card")
		else:
			self.fresh()
			g.sort()
			self.goOn()
		self.draw()

	# ---- drawing ----------------------------------------------------------------------------------
	def playerName(self, p):
		return _("Computer %d") % p if p else _("You")

	def drawTable(self):
		g = self.game
		wide = [MINI_W + MINI_STEP * (len(m) - 1) for m in g.table]
		for gap in (22, 12, 6):                      # closer together when there is much
			x, y, spots = TABLE_X, TABLE_Y, []
			for w in wide:
				if x > TABLE_X and x + w > TABLE_X + TABLE_W:
					x, y = TABLE_X, y + ROW_H
				spots.append((x, y))
				x += w + gap
			if y <= TABLE_Y + 5 * ROW_H:
				break
		i = 0
		for meld, (x, y) in zip(g.table, spots):
			for k, (card, stands) in enumerate(meld):
				if i < MINIS:
					name = "j" if card == engine.JOKER else "m"
					self.place("m%d" % i, "table/%s%d%s" % (name, stands[0], SUITS[stands[1]]), x + k * MINI_STEP, y)
				i += 1
		for i in range(i, MINIS):
			self.place("m%d" % i, None)

	def draw(self):
		g = self.game
		seats = SEATS[g.players]
		for p in range(3):
			there = p < len(seats)
			cards = len(g.hands[p + 1]) if there else 0
			middle = seats[p] if there else 0
			self.row("b%d_" % p, BACKS, ["cards/back:34x48"] * cards, middle - 90, middle + 90, 14, 34, 14)
			if there:
				self.moveBox("name%d" % p, middle - 140, 64)
				turn = "\u25b6 " if g.turn == p + 1 and g.state in (engine.DRAW, engine.PLAY) else ""
				self.setText("name%d" % p, turn + self.playerName(p + 1) + ": " + _("%d cards") % cards)
			else:
				self.setText("name%d" % p, "")
		self.drawTable()
		self.place("stock", "cards/back:%dx%d" % (CW, CH) if g.stock else None)
		self.place("open", big(g.discard[-1]) if g.discard else "cards/slot:%dx%d" % (CW, CH))
		drawing = self.mine() and g.state == engine.DRAW
		self.place("pileCursor", "table/cursor:%dx%d" % (CW + 8, CH + 8) if drawing else None, (700, 800)[self.pile] - 4, 448)
		hand = g.hands[0]
		places = self.row("h", ROOM, [big(c) for c in hand], 36, 884, HAND_Y, CW, 58, self.chosen, 24)
		self.cursor = max(0, min(self.cursor, len(hand) - 1))
		if self.mine() and g.state == engine.PLAY and self.cursor < len(places):
			self.place("cursor", "table/cursor:%dx%d" % (CW + 8, CH + 8), places[self.cursor][0] - 4, places[self.cursor][1] - 4)
		else:
			self.place("cursor", None)
		event = ""
		if g.last and g.last[0]:
			event = (_("%s took the open card") if g.last[1] == "discard" else _("%s drew a card")) % self.playerName(g.last[0])
		self.setText("event", self.note or event)
		text = status = ""
		if g.state in (engine.DONE, engine.OVER):
			who = g.leader() if g.state == engine.OVER else g.winner
			text = _("Nobody wins") if who is None else _("You win!") if who == 0 else _("%s wins!") % self.playerName(who)
			if g.double:
				text += " " + _("All at once: double!")
			text += "\n" + "   ".join("%s: +%d" % (self.playerName(p), g.lost[p]) for p in range(g.players)) + "\n"
			text += _("Press OK for a new game") if g.state == engine.OVER else _("Press OK for the next round")
		elif drawing:
			status = _("Draw a card: LEFT / RIGHT, OK")
		elif self.mine():
			status = _("Laid down: %d points") % g.points if g.points and not g.opened[0] else _("Your turn - RED: discard")
		else:
			status = _("%s is playing...") % self.playerName(g.turn)
		self.side(_("Points against you (to %d)") % g.target, ["%s: %d" % (self.playerName(p), g.scores[p]) for p in range(g.players)], status)
		self.message(text)
