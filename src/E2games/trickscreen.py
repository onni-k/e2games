# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - the common part of the trick-taking games (Schafkopf, Skat): the
# hands, the trick, and a row of choices for bidding.
# The engine has Game.turn, hands, trick, before, full(), collect(), options(),
# play(card), think() and the states PLAY, DONE and OVER.
from . import _
from . import theme
from .panelscreen import PanelScreen

CW, CH = 88, 123
HAND_Y = 576
MIDDLE = 460
CHOICES = 6


class TrickScreen(PanelScreen):
	BG = theme.TABLE
	ROOM = 8                      # the most cards in a hand
	SEATS = ()                    # for every computer player: (x of the middle, y) of its cards
	TRICK = ()                    # for every player: where the card lies

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.cursor = 0
		self.choice = 0
		self.looking = False          # at the last trick
		for p, (x, y) in enumerate(self.SEATS):
			for i in range(self.ROOM):
				self.pix("b%d_%d" % (p, i), 0, y, 44, 62, 2 + i)
			self.label("name%d" % p, x - 145, y + 64, 290, 54, 19, theme.TEXT, "center", valign="top")
		for p in range(len(self.TRICK)):
			self.pix("t%d" % p, 0, 0, CW, CH, 14 + p)
		self.label("event", 30, 408, 860, 32, 22, theme.SOFT, "center")
		for i in range(CHOICES):
			self.box("choiceBack%d" % i, 0, 450, 10, 44, theme.PANEL, 20)
			self.label("choice%d" % i, 0, 450, 10, 44, 18, theme.TEXT, "center", z=21, bg=theme.PANEL)  # two lines fit
		self.label("ask", 30, 408, 860, 36, 24, theme.GOLD, "center")
		for i in range(self.ROOM):
			self.pix("h%d" % i, 0, HAND_Y, CW, CH, 24 + i)
		self.pix("cursor", 0, 0, CW + 8, CH + 8, 25 + self.ROOM)
		self.messageArea = (130, 190, 660, 210)
		self.buildPanel()

	# ---- to be filled in by the games ---------------------------------------------------
	def choices(self):
		"""(question, [(text, function), ...]) while the person has to decide something."""
		return None

	def picture(self, card):
		raise NotImplementedError

	def computerAct(self):
		"""What a computer player does before the cards are played."""

	def asked(self):
		"""The player who has to do something."""
		return self.game.turn

	def seatText(self, p):
		return ""

	def resultText(self):
		return ""

	def eventText(self):
		return ""

	def marked(self):
		"""Cards of the hand that stand higher."""
		return ()

	def finished(self):
		return self.game.state == self.ENGINE.OVER

	def gameKeys(self):
		return {"green": (_("sort the cards"), self.keySort), "blue": (_("the last trick"), self.keyLook)}

	def keySort(self):
		self.game.order(self.game.hands[0])
		self.draw()

	# ---- the course of the game --------------------------------------------------------------
	def begin(self):
		self.cursor = self.choice = 0
		self.looking = False
		self.goOn()

	def myTurn(self):
		g = self.game
		return g.state == self.ENGINE.PLAY and not g.full() and g.turn == 0

	def goOn(self):
		g, e = self.game, self.ENGINE
		if g.state in (e.DONE, e.OVER):
			return
		if g.state == e.PLAY:
			if g.full():
				self.later(1500 if not self.settings.get("fast") else 700)
			elif g.turn:
				self.think(g.think(), self.computerCard, 0.35 if self.settings.get("fast") else 0.8)
			else:
				options = g.options()
				if self.cursor >= len(g.hands[0]) or g.hands[0][self.cursor] not in options:
					self.cursor = g.hands[0].index(options[0])
		elif self.asked():
			self.later(450 if self.settings.get("fast") else 900)

	def computerCard(self, card):
		self.game.play(card)
		self.goOn()
		self.draw()

	def step(self):
		g, e = self.game, self.ENGINE
		if g.state in (e.DONE, e.OVER):
			return
		if g.state == e.PLAY:
			g.collect()
		elif self.asked():
			self.computerAct()
		self.choice = 0
		self.goOn()
		self.draw()

	def gameOk(self):
		g, e = self.game, self.ENGINE
		self.looking = False
		if g.state == e.OVER:
			return self.restart()
		if g.state == e.DONE:
			g.deal()
			self.begin()
		elif g.state == e.PLAY:
			if g.full():
				self.stepTimer.stop()
				g.collect()
			elif g.turn or not g.play(g.hands[0][self.cursor]):
				return self.draw()
			self.goOn()
		elif not self.asked():
			asking = self.choices()
			if asking:
				func = asking[1][self.choice % len(asking[1])][1]
				self.choice = 0
				func()
				self.goOn()
		self.draw()

	def gameMove(self, dx, dy):
		self.looking = False
		g = self.game
		asking = self.choices() if g.state != self.ENGINE.PLAY and not self.asked() else None
		if asking:
			self.choice = (self.choice + (dx or dy)) % len(asking[1])
		elif self.myTurn() and not dy:
			options = [i for i, c in enumerate(g.hands[0]) if c in g.options()]
			ahead = [i for i in options if (i - self.cursor) * dx > 0]
			self.cursor = min(ahead, key=lambda i: abs(i - self.cursor)) if ahead else options[0 if dx > 0 else -1]
		elif dx and g.hands[0]:
			self.cursor = (self.cursor + dx) % len(g.hands[0])
		self.draw()

	def keyLook(self):
		self.looking = not self.looking and bool(self.game.before)
		self.draw()

	# ---- drawing ---------------------------------------------------------------------------------
	def playerName(self, p):
		return _("Computer %d") % p if p else _("You")

	def draw(self):
		g, e = self.game, self.ENGINE
		over = g.state in (e.DONE, e.OVER)
		size = ":%dx%d" % (CW, CH)
		for p, (x, _y) in enumerate(self.SEATS):
			there = self.openHand(p + 1)
			pictures = [self.picture(c) + ":44x62" for c in there] if there else ["cards/back:44x62"] * len(g.hands[p + 1])
			self.row("b%d_" % p, self.ROOM, pictures, x - 130, x + 130, _y, 44, 24 if there else 16)
			turn = "\u25b6 " if not over and self.asked() == p + 1 and not (g.state == e.PLAY and g.full()) else ""
			behind = over and _y > 100                  # the message covers half of it
			self.setText("name%d" % p, "" if behind else turn + self.playerName(p + 1) + "\n" + self.seatText(p + 1))
		trick = dict(g.before if self.looking else g.trick)
		lead = (g.before if self.looking else g.trick)[:1]
		for p in range(len(self.TRICK)):
			x, y = self.TRICK[p]
			self.place("t%d" % p, self.picture(trick[p]) + size if p in trick and not over else None, x, y)
		asking = None if over or g.state == e.PLAY or self.asked() else self.choices()
		self.setText("ask", asking[0] if asking else "")
		texts = [t for t, _func in asking[1]] if asking else []
		width = min(250, 860 // max(1, len(texts)) - 10)
		left = MIDDLE - (len(texts) * (width + 10) - 10) // 2
		for i in range(CHOICES):
			on = i < len(texts)
			self.setShown("choiceBack%d" % i, on)
			if on:
				self.moveBox("choiceBack%d" % i, left + i * (width + 10), 450, width, 44)
				self.moveBox("choice%d" % i, left + i * (width + 10), 450, width, 44)
			self.setText("choice%d" % i, ("> %s <" if i == self.choice else "%s") % texts[i] if on else "")
		event = self.eventText()
		if self.looking and lead:
			event = _("The last trick, led by: %s") % self.playerName(lead[0][0])
		self.setText("event", "" if asking or over else event)
		hand = g.hands[0]
		mine = self.myTurn()
		can = g.options() if mine else []
		up = [i for i, c in enumerate(hand) if c in can or c in self.marked()]
		places = self.row("h", self.ROOM, [self.picture(c) + size for c in hand], 36, 884, HAND_Y, CW, CW + 6, up)
		self.cursor = max(0, min(self.cursor, len(hand) - 1))
		if hand and not over and (mine or self.wantsCursor()):
			self.place("cursor", "table/cursor:%dx%d" % (CW + 8, CH + 8), places[self.cursor][0] - 4, places[self.cursor][1] - 4)
		else:
			self.place("cursor", None)
		self.message(self.resultText() if over else "")
		self.sidePanel()

	def wantsCursor(self):
		return False

	def openHand(self, p):
		"""The cards of a computer player that are shown."""
		return ()

	def sidePanel(self):
		raise NotImplementedError
