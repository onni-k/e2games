# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Skat screen.
from . import _
from . import skat_engine as engine
from . import tricks_engine as te
from .trickscreen import TrickScreen

RANKS = (7, 8, 9, 11, 12, 13, 10, 1)       # as the pictures of the cards count
SUIT_KEYS = "cshd"


class E2Skat(TrickScreen):
	NAME = "skat"
	ENGINE = engine
	GAME_CLASS = engine.Game
	ROOM = 12
	SEATS = ((190, 30), (730, 30))
	TRICK = ((416, 262), (318, 196), (514, 196))

	def build(self):
		self.away = []                # the cards chosen for the skat
		self.closed = False           # null: with open cards
		TrickScreen.build(self)
		self.pix("skat0", 408, 40, 52, 73, 2)
		self.pix("skat1", 462, 40, 52, 73, 2)

	def options(self):
		return [("level", _("Computer level"), [(1, _("normal")), (0, _("easy"))]),
			("deals", _("Deals"), [(0, _("no end")), (6, "6"), (12, "12"), (36, "36")]),
			("fast", _("Speed"), [(False, _("normal")), (True, _("fast"))])]

	def newGame(self):
		return engine.Game(self.option("level"), self.option("deals"))

	def helpLines(self):
		return [_("LEFT / RIGHT: choose, OK: play"), _("EXIT: save and back to menu"), "",
			_("Jacks are the highest trumps: clubs, spades, hearts, diamonds. In a suit game that suit is trump too, in grand only the jacks. The suit that is led must be followed. The single player needs 61 points, in null not one trick. A lost game counts double.")]

	def gameKeys(self):
		return dict(TrickScreen.gameKeys(self), red=(_("pass / done"), self.keyRed))

	def picture(self, card):
		return "cards/c%02d%s" % (RANKS[card % 8], SUIT_KEYS[card // 8])

	def asked(self):
		return self.game.asked()

	def begin(self):
		self.away = []
		TrickScreen.begin(self)

	def marked(self):
		return self.away if self.game.state == engine.DISCARD else ()

	def openHand(self, p):
		g = self.game
		return sorted(g.hands[p]) if g.open and g.player == p and g.state == engine.PLAY else ()

	# ---- before the cards are played -----------------------------------------------------------
	def gameName(self, game, hand=False, open_=False):
		name = (_("Clubs"), _("Spades"), _("Hearts"), _("Diamonds"), "Grand", "Null")[game]
		return name + (" " + _("hand") if hand else "") + (" " + _("open") if open_ else "")

	def choices(self):
		g = self.game
		if g.state == engine.BID:
			if g.asking:
				return _("Do you bid %d?") % (g.nextValue() or 0), [("%d!" % (g.nextValue() or 0), lambda: g.say(True)), (_("Pass"), lambda: g.say(False))]
			return _("%s bids %d - do you hold it?") % (self.playerName(g.speaker), g.value), [(_("Yes"), lambda: g.say(True)), (_("Pass"), lambda: g.say(False))]
		if g.state == engine.SKAT:
			return _("You play. Take the skat?"), [(_("Take the skat"), self.take), (_("Play hand"), g.playHand)]
		if g.state == engine.DECLARE:
			page = [(self.gameName(k), lambda k=k: g.declare(k)) for k in (engine.CLUBS, engine.SPADES, engine.HEARTS, engine.DIAMONDS, engine.GRAND)]
			return _("Your game (bid: %d)?") % g.value, page + [("Null ...", self.askNull)] if not self.closed else [
				("Null", lambda: self.null(False)), (self.gameName(engine.NULL, False, True), lambda: self.null(True)), (_("Back"), self.askNull)]
		return None

	def askNull(self):
		self.closed = not self.closed

	def null(self, open_):
		self.closed = False
		self.game.declare(engine.NULL, open_)

	def take(self):
		self.game.takeSkat()
		self.away = []
		self.cursor = 0

	def wantsCursor(self):
		return self.game.state == engine.DISCARD and self.game.player == 0

	def gameOk(self):
		g = self.game
		if g.state == engine.DISCARD and g.player == 0:
			card = g.hands[0][self.cursor]
			if card in self.away:
				self.away.remove(card)
			elif len(self.away) < 2:
				self.away.append(card)
			return self.draw()
		return TrickScreen.gameOk(self)

	def keyRed(self):
		g = self.game
		if g.state == engine.BID and g.asked() == 0:
			g.say(False)
			self.goOn()
		elif g.state == engine.DISCARD and g.player == 0 and g.discard(self.away):
			self.away = []
			self.choice = 0
			self.closed = False
		self.draw()

	def computerAct(self):
		self.game.computerSays()

	# ---- texts -------------------------------------------------------------------------------------
	def seatText(self, p):
		g = self.game
		if g.state == engine.BID:
			said = g.last.get(p)
			return {None: "", "yes": _("Yes"), "pass": _("Pass")}.get(said, str(said))
		return (self.gameName(g.game, g.hand, g.open) if g.game is not None and g.state != engine.SKAT else _("plays")) if p == g.player else ""

	def eventText(self):
		g = self.game
		if g.player is None:
			return ""
		if g.game is None or g.state in (engine.SKAT, engine.DISCARD, engine.DECLARE):
			if g.player:
				return _("%s plays") % self.playerName(g.player)
			return _("OK: choose two cards for the skat, then RED") if g.state == engine.DISCARD else ""
		return "%s: %s" % (self.playerName(g.player), self.gameName(g.game, g.hand, g.open))

	def resultText(self):
		g = self.game
		if not g.result:
			return _("Everybody passed") + "\n" + _("Press OK for new cards")
		r = g.result
		text = self.eventText() + "\n"
		if g.game == engine.NULL:
			text += _("Won") if r["won"] else _("Lost")
		else:
			text += (_("Won with %d points") if r["won"] else _("Lost with %d points")) % g.points[1]
		extra = [_("bid too high")] if r["over"] else [_("schwarz")] if r["schwarz"] else [_("schneider")] if r["schneider"] else []
		text += (" (%s)" % ", ".join(extra) if extra else "") + "\n" + "%s: %+d" % (self.playerName(g.player), r["change"]) + "\n"
		if g.state == engine.OVER:
			return text + _("Press OK for a new game")
		return text + _("Press OK for new cards")

	def draw(self):
		TrickScreen.draw(self)
		g = self.game
		over = g.state in (engine.DONE, engine.OVER)
		for i in range(2):
			show = len(g.skat) == 2 and (over or g.state in (engine.BID, engine.SKAT))
			self.place("skat%d" % i, (self.picture(g.skat[i]) if over else "cards/back") + ":52x73" if show else None)

	def sidePanel(self):
		g = self.game
		sub = _("Deal %d") % (g.dealt + (g.state not in (engine.DONE, engine.OVER) or not g.result)) + (" / %d" % g.deals if g.deals else "")
		info = ["%s: %+d" % (self.playerName(p), g.scores[p]) for p in range(3)]
		if g.value and g.state not in (engine.DONE, engine.OVER):
			info.append(_("Bid: %d") % g.value)
		status = ""
		if g.state == engine.PLAY:
			status = _("Your turn") if self.myTurn() else _("%s is playing...") % self.playerName(g.turn) if not g.full() else ""
			if g.game != engine.NULL:
				hidden = sum(te.VALUES[c] for c in g.skat) if g.player == 0 and g.hand else 0
				status += "\n" + _("Points: %d") % (g.points[int(g.player == 0)] - hidden)
		elif g.state == engine.DISCARD and g.player == 0:
			status = _("RED: done") if len(self.away) == 2 else _("Choose two cards")
		self.side(sub, info, status)
