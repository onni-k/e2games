# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Schafkopf screen.
from . import _
from . import schafkopf_engine as engine
from .trickscreen import TrickScreen


class E2Schafkopf(TrickScreen):
	NAME = "schafkopf"
	ENGINE = engine
	GAME_CLASS = engine.Game
	SEATS = ((175, 150), (460, 14), (745, 150))
	TRICK = ((416, 278), (316, 206), (416, 134), (516, 206))

	def options(self):
		return [("level", _("Computer level"), [(1, _("normal")), (0, _("easy"))]),
			("deals", _("Deals"), [(0, _("no end")), (8, "8"), (16, "16"), (32, "32")]),
			("fast", _("Speed"), [(False, _("normal")), (True, _("fast"))])]

	def newGame(self):
		return engine.Game(self.option("level"), self.option("deals"))

	def helpLines(self):
		return [_("LEFT / RIGHT: choose, OK: play"), _("EXIT: save and back to menu"), "",
			_("Trumps: all obers, all unters, then hearts. The suit that is led must be followed, trumps too. The player calls an ace he does not have: its owner is the partner and stays hidden. 61 points win. Wenz: only the unters are trumps.")]

	def picture(self, card):
		return "schafkopf/%s%d" % ("alhs"[card // 8], card % 8)

	# ---- bidding ----------------------------------------------------------------------------
	def suitName(self, suit):
		return (_("Acorns"), _("Leaves"), _("Hearts"), _("Bells"))[suit]

	def contractName(self, contract, short=False):
		kind, suit = contract
		if kind == engine.CALL:
			return _("Call: %s") % self.suitName(suit)
		return "Wenz" if kind == engine.WENZ else "Solo" if short else _("Solo: %s") % self.suitName(suit)

	def choices(self):
		g = self.game
		if g.state != engine.BID:
			return None
		found = [(_("Pass"), lambda: g.bid(None))]
		if self.settings.get("page"):                       # the suit of a solo
			return _("Which suit?"), [(self.suitName(s), lambda s=s: self.sayBid((engine.SOLO, s))) for s in (engine.BELLS, engine.HEARTS, engine.LEAVES, engine.ACORNS)] + [(_("Back"), lambda: self.page(False))]
		for c in g.bids():
			if c[0] != engine.SOLO:
				found.append((self.contractName(c), lambda c=c: self.sayBid(c)))
		found.append(("Solo ...", lambda: self.page(True)))
		return _("What do you play?"), found

	def page(self, on):
		self.settings["page"] = on

	def sayBid(self, contract):
		self.page(False)
		self.game.bid(contract)
		self.cursor = 0

	def begin(self):
		self.page(False)
		TrickScreen.begin(self)

	def computerAct(self):
		self.game.computerBid()

	# ---- texts ---------------------------------------------------------------------------------
	def seatText(self, p):
		g = self.game
		if g.state == engine.BID:
			if p not in g.said:
				return ""
			return self.contractName(g.said[p], True) if g.said[p] else _("Pass")
		if p == g.player:
			return self.contractName(g.contract)
		return _("Partner") if g.partnerKnown and p == g.partner else ""

	def eventText(self):
		g = self.game
		if not g.contract:
			return ""
		text = "%s: %s" % (self.playerName(g.player), self.contractName(g.contract))
		if g.contract[0] == engine.CALL and g.partner == 0 and g.state == engine.PLAY:
			text += " - " + _("you are the partner")
		return text

	def resultText(self):
		g = self.game
		if not g.result:
			return _("Everybody passed") + "\n" + _("Press OK for new cards")
		r = g.result
		text = self.eventText() + "\n" + (_("Won with %d points") if r["won"] else _("Lost with %d points")) % g.points[1]
		extra = ([_("schwarz")] if r["schwarz"] else [_("schneider")] if r["schneider"] else []) + ([_("%d runners") % r["runners"]] if r["runners"] else [])
		text += (" (%s)" % ", ".join(extra) if extra else "") + "\n" + _("You: %+d") % r["change"][0] + "\n"
		if g.state == engine.OVER:
			return text + _("Press OK for a new game")
		return text + _("Press OK for new cards")

	def sidePanel(self):
		g = self.game
		sub = _("Deal %d") % (g.dealt + (g.state not in (engine.DONE, engine.OVER) or not g.result)) + (" / %d" % g.deals if g.deals else "")
		info = ["%s: %+d" % (self.playerName(p), g.scores[p]) for p in range(4)]
		status = ""
		if g.state == engine.PLAY:
			status = _("Your turn") if self.myTurn() else _("%s is playing...") % self.playerName(g.turn) if not g.full() else ""
			mine = g.sides()[0] if g.partnerKnown or 0 in (g.player, g.partner) or g.contract[0] != engine.CALL else None
			if mine is not None:
				status += "\n" + _("Points: %d") % g.points[mine]
		self.side(sub, info, status)
