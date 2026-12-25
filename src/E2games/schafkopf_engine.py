# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Schafkopf with the long pack: 32 cards, four players, eight each.
# Rules as in the book of the Schafkopfschule (2024): the games with a called ace,
# Wenz and suit solo.  Without Farbwenz, Tout, Sie and doubling.
# Pure Python, no Enigma2 imports; cards see tricks_engine.py.
import random

try:
	from . import tricks_engine as te
except ImportError:                    # the tests
	import tricks_engine as te

ACORNS, LEAVES, HEARTS, BELLS = range(4)
CALL, WENZ, SOLO = 1, 2, 3    # from the lowest to the highest
RATES = {CALL: 20, WENZ: 50, SOLO: 50}
STEP = 10                     # for schneider, schwarz and every runner
BID, PLAY, DONE, OVER = "bid", "play", "done", "over"
LEVELS = (5, 30)              # deals a computer player tries


def trumps(kind, suit=None):
	if kind == WENZ:
		return [s * 8 + te.JACK for s in range(4)]
	high = [s * 8 + te.QUEEN for s in range(4)] + [s * 8 + te.JACK for s in range(4)]
	return high + [(HEARTS if kind == CALL else suit) * 8 + r for r in (te.ACE, te.TEN, te.KING, te.NINE, te.EIGHT, te.SEVEN)]


RULES = {}
for _kind, _suit in [(CALL, None), (WENZ, None)] + [(SOLO, s) for s in range(4)]:
	RULES[_kind, _suit] = te.ranking(trumps(_kind, _suit))


def rules(kind, suit):
	return RULES[kind, suit if kind == SOLO else None]


def callable_(hand):
	"""The suits whose ace may be called."""
	group = rules(CALL, None)[0]
	return [s for s in (ACORNS, LEAVES, BELLS) if s * 8 + te.ACE not in hand and any(group[c] == s for c in hand)]


def contracts(hand):
	return [(CALL, s) for s in callable_(hand)] + [(WENZ, None)] + [(SOLO, s) for s in (BELLS, HEARTS, LEAVES, ACORNS)]


class Game:
	"""Player 0 is the person; it goes on clockwise 1, 2, 3."""

	def __init__(self, level=1, deals=0, rng=None):
		self.level, self.deals = level, deals
		self.rng = rng or random.Random()
		self.scores = [0] * 4
		self.dealt = 0
		self.dealer = self.rng.randrange(4)
		self.deal()

	def deal(self, hands=None):
		self.dealer = (self.dealer + 1) % 4
		pack = list(range(32))
		self.rng.shuffle(pack)
		self.hands = hands or [pack[p * 8:p * 8 + 8] for p in range(4)]
		self.state = BID
		self.turn = (self.dealer + 1) % 4
		self.said = {}                # player -> contract or None
		self.contract = self.player = None
		self.order(self.hands[0])
		self.trick, self.before = [], []
		self.points, self.tricks = [0, 0], [0, 0]
		self.seen = set()
		self.without = [set() for p in range(4)]          # groups a player has shown not to have
		self.partner = None
		self.partnerKnown = False
		self.bound = None             # the called ace, as long as its duties count
		self.result = None

	def order(self, hand):
		kind, suit = self.contract or (CALL, None)
		group, power = rules(kind, suit)
		hand.sort(key=lambda c: (-(group[c] == te.TRUMP), group[c], -power[c]))

	# ---- who plays what ------------------------------------------------------------
	def bids(self):
		"""What the player on turn may say, besides passing."""
		least = self.contract[0] if self.contract else 0
		return [c for c in contracts(self.hands[self.turn]) if c[0] > least]

	def bid(self, contract):
		if self.state != BID or (contract is not None and contract not in self.bids()):
			return False
		self.said[self.turn] = contract
		if contract:
			self.contract, self.player = contract, self.turn
		self.turn = (self.turn + 1) % 4
		if len(self.said) == 4:
			if self.contract:
				self.begin()
			else:
				self.state = DONE             # everybody passed: new cards
				self.result = None
		return True

	def begin(self):
		kind, suit = self.contract
		self.partner = None
		if kind == CALL:
			self.bound = suit * 8 + te.ACE
			self.partner = next(p for p in range(4) if self.bound in self.hands[p])
		self.start = [set(h) for h in self.hands]
		self.turn = (self.dealer + 1) % 4
		self.state = PLAY
		self.order(self.hands[0])

	def sides(self, partner=None):
		partner = self.partner if partner is None else partner
		return [int(p in (self.player, partner)) for p in range(4)]

	# ---- the tricks --------------------------------------------------------------------
	def full(self):
		return len(self.trick) == 4

	def options(self):
		if self.state != PLAY or self.full():
			return []
		return te.allowed(self.hands[self.turn], self.trick, rules(*self.contract)[0], self.bound)

	def play(self, card):
		if card not in self.options():
			return False
		group = rules(*self.contract)[0]
		hand = self.hands[self.turn]
		if self.bound is not None:
			if card == self.bound:
				self.bound = None
				self.partnerKnown = True
			elif not self.trick and self.bound in hand and group[card] == group[self.bound]:
				self.bound = None                       # ran away: everybody knows it now
				self.partnerKnown = True
		if self.trick and group[card] != group[self.trick[0][1]]:
			self.without[self.turn].add(group[self.trick[0][1]])
		hand.remove(card)
		self.trick.append((self.turn, card))
		self.seen.add(card)
		self.turn = (self.turn + 1) % 4
		return True

	def collect(self):
		"""Take the full trick away."""
		if not self.full():
			return False
		winner = self.trick[te.winning(self.trick, *rules(*self.contract))][0]
		side = self.sides()[winner]
		self.points[side] += sum(te.VALUES[c] for _p, c in self.trick)
		self.tricks[side] += 1
		self.before, self.trick = self.trick, []
		self.turn = winner
		if not self.hands[0]:
			self.settle()
		return True

	def runners(self):
		"""How many of the highest trumps one side had together."""
		kind, suit = self.contract
		side = self.sides()
		having = [set().union(*(self.start[p] for p in range(4) if side[p] == s)) for s in (0, 1)]
		n = 0
		who = having[1] if trumps(kind, suit)[0] in having[1] else having[0]
		for card in trumps(kind, suit)[:14 if kind == CALL else 8]:
			if card not in who:
				break
			n += 1
		return n if n >= (2 if kind == WENZ else 3) else 0

	def settle(self):
		kind = self.contract[0]
		won = self.points[1] >= 61
		schneider = self.points[0] <= 29 if won else self.points[1] <= 30
		schwarz = not self.tricks[0] if won else not self.tricks[1]
		price = RATES[kind] + STEP * (schneider + schwarz + self.runners())
		side = self.sides()
		change = [0] * 4
		for p in range(4):
			share = 3 if sum(side) == 1 and side[p] else 1
			change[p] = price * share * (1 if bool(side[p]) == won else -1)
			self.scores[p] += change[p]
		self.result = {"won": won, "schneider": schneider, "schwarz": schwarz, "runners": self.runners(), "price": price, "change": change}
		self.dealt += 1
		self.partnerKnown = True
		self.state = OVER if self.deals and self.dealt >= self.deals else DONE

	# ---- computer players ----------------------------------------------------------------
	def plan(self, hand):
		"""What a computer player wants to play with its hand, or None."""
		queens = [c // 8 for c in hand if c % 8 == te.QUEEN]
		jacks = [c // 8 for c in hand if c % 8 == te.JACK]
		best, value = None, 0
		for suit in range(4):                               # a solo: many trumps, few cards to lose
			own = [c for c in hand if rules(SOLO, suit)[0][c] == te.TRUMP]
			losers = [c for c in hand if c not in own and c % 8 != te.ACE]
			worth = len(own) + 0.4 * len(queens) + 0.3 * (ACORNS in queens) + 0.15 * len(jacks) - 0.9 * len(losers)
			if len(own) >= 6 and queens and len(queens) + len(jacks) >= 3 and worth >= 6.4 and worth > value:
				best, value = (SOLO, suit), worth
		if best:
			return best
		sure = 0.0                                          # Wenz: tricks one can count on
		for suit in range(4):
			ranks = {c % 8 for c in hand if c // 8 == suit and c % 8 != te.JACK}
			if te.ACE in ranks:
				sure += 1 + (te.TEN in ranks) + (te.TEN in ranks and te.KING in ranks) + 0.4 * max(0, len(ranks) - 3)
		sure += len(jacks) * 0.9 + 0.3 * (ACORNS in jacks)
		if len(jacks) >= 2 and sure >= 5.2 and (ACORNS in jacks or len(jacks) > 2):
			return WENZ, None
		own = [c for c in hand if rules(CALL, None)[0][c] == te.TRUMP]
		suits = callable_(hand)
		if suits and len(own) + 0.5 * len(queens) + 0.2 * len(jacks) + 0.6 * sum(1 for c in hand if c % 8 == te.ACE and c // 8 != HEARTS) >= 5.3 and len(own) >= 4 and queens:
			return CALL, min(suits, key=lambda s: (sum(1 for c in hand if c // 8 == s and c not in own), s * 8 + te.TEN in hand))
		return None

	def computerBid(self):
		wanted = self.plan(self.hands[self.turn])
		return self.bid(wanted if wanted in self.bids() else None)

	def think(self):
		"""Better and better cards for the computer on turn."""
		me, options = self.turn, self.options()
		if len(options) < 2:
			yield options[0]
			return
		group, power = rules(*self.contract)
		if not self.level and self.rng.random() < 0.25:
			yield self.rng.choice(options)
			return
		hand = self.hands[me]
		unseen = [c for c in range(32) if c not in self.seen and c not in hand]
		needed = {p: len(self.hands[p]) for p in range(4) if p != me and self.hands[p]}
		called = self.contract[1] * 8 + te.ACE if self.contract[0] == CALL else None
		hidden = called in unseen
		world = {}

		def fits(p, card):
			if group[card] in self.without[p]:
				return False
			return not (hidden and card == called and (p == self.player or (self.partnerKnown and p != self.partner)))

		def tryCard(card, k):
			if world.get("k") != k:
				world["k"], world["hands"] = k, te.deal(unseen, needed, fits, self.rng)
			hands = [list(world["hands"].get(p, ())) if p != me else [c for c in hand if c != card] for p in range(4)]
			partner = None
			if called is not None:
				if called in hand:
					partner = me
				elif hidden:
					partner = next(p for p in range(4) if called in hands[p])
				else:
					partner = self.partner
			side = self.sides(partner if partner is not None else self.player)
			bound = self.bound
			if bound is not None and (card == bound or (not self.trick and bound in hand and group[card] == group[bound])):
				bound = None
			points, tricks = te.playOut(hands, self.trick + [(me, card)], (me + 1) % 4 if len(self.trick) < 3 else me, side, group, power, self.points, self.rng, bound)
			mine = points[side[me]]
			good = mine >= 61 if side[me] else mine >= 60
			return good + mine / 200.0 + 0.1 * (mine > 90) - 0.1 * (mine <= 30)
		yield from te.ideas(options, LEVELS[self.level], tryCard)
