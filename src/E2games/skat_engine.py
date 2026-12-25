# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Skat for three players, rules and scores as in the International Skat
# Order: every lost game counts double.  Without announced schneider and schwarz.
# Pure Python, no Enigma2 imports; cards see tricks_engine.py.
import random

try:
	from . import tricks_engine as te
except ImportError:                    # the tests
	import tricks_engine as te

CLUBS, SPADES, HEARTS, DIAMONDS, GRAND, NULL = range(6)
BASE = (12, 11, 10, 9, 24)
NULLS = {(False, False): 23, (True, False): 35, (False, True): 46, (True, True): 59}          # (hand, open)
BID, SKAT, DISCARD, DECLARE, PLAY, DONE, OVER = "bid", "skat", "discard", "declare", "play", "done", "over"
LEVELS = (6, 45)              # deals a computer player tries
JACKS = [s * 8 + te.JACK for s in range(4)]


def trumps(game):
	if game == NULL:
		return []
	return JACKS + ([] if game == GRAND else [game * 8 + r for r in (te.ACE, te.TEN, te.KING, te.QUEEN, te.NINE, te.EIGHT, te.SEVEN)])


RULES = [te.ranking(trumps(g)) for g in range(5)]
RULES.append(te.ranking([], (te.ACE, te.KING, te.QUEEN, te.JACK, te.TEN, te.NINE, te.EIGHT, te.SEVEN)))


def allBids():
	found = set(NULLS.values())
	for base in BASE[:4]:
		found |= {base * n for n in range(2, 19)}
	return sorted(found | {24 * n for n in range(2, 12)})


BIDS = allBids()              # 18, 20, 22, 23, 24, 27, ... 264


def matadors(cards, game):
	"""With or without how many of the highest trumps."""
	having = trumps(game)[0] in cards
	n = 0
	for card in trumps(game):
		if (card in cards) != having:
			break
		n += 1
	return n


class Game:
	"""Player 0 is the person."""

	def __init__(self, level=1, deals=0, rng=None):
		self.level, self.deals = level, deals
		self.rng = rng or random.Random()
		self.scores = [0] * 3
		self.dealt = 0
		self.dealer = self.rng.randrange(3)
		self.deal()

	def deal(self, pack=None):
		self.dealer = (self.dealer + 1) % 3
		if pack is None:
			pack = list(range(32))
			self.rng.shuffle(pack)
		self.hands = [pack[p * 10:p * 10 + 10] for p in range(3)]
		self.skat = pack[30:]
		self.game, self.hand, self.open = None, False, False
		self.order(self.hands[0])
		# bidding: the speaker names values, the listener holds or passes
		self.listener, self.speaker = (self.dealer + 1) % 3, (self.dealer + 2) % 3
		self.third = self.dealer
		self.turn = self.listener
		self.asking = True             # the speaker is asked, else the listener
		self.value = 0
		self.last = {}                 # player -> what was said last: a value, "yes" or "pass"
		self.most = {}                 # player -> how far a computer player goes
		self.player = None
		self.state = BID
		self.trick, self.before = [], []
		self.points, self.tricks = [0, 0], [0, 0]
		self.seen = set()
		self.without = [set() for p in range(3)]
		self.result = None

	def order(self, hand, game=None):
		game = self.game if game is None else game
		group, power = RULES[GRAND if game is None else game]
		hand.sort(key=lambda c: (-(group[c] == te.TRUMP), group[c], -power[c]))

	# ---- bidding -----------------------------------------------------------------------
	def asked(self):
		"""The player who has to say something now."""
		if self.state == BID:
			return self.speaker if self.asking else self.listener
		return self.player if self.state in (SKAT, DISCARD, DECLARE) else self.turn

	def nextValue(self):
		return next((v for v in BIDS if v > self.value), None)

	def say(self, yes):
		"""Bid the next value or hold it (yes), or pass."""
		if self.state != BID:
			return False
		who = self.asked()
		if yes:
			if self.asking:
				if self.nextValue() is None:
					return False
				self.value = self.nextValue()
			self.last[who] = self.value if self.asking else "yes"
			if self.speaker == self.listener:         # forehand, after both others passed
				self.won(who)
			else:
				self.asking = not self.asking
			return True
		self.last[who] = "pass"
		if self.speaker == self.listener:
			self.state = DONE                          # everybody passed: new cards
			return True
		stays = self.listener if self.asking else self.speaker
		if self.third is not None:
			self.listener, self.speaker, self.third, self.asking = stays, self.third, None, True
		elif self.value:
			self.won(stays)
		else:
			self.speaker = self.listener = stays         # nobody has bid yet: forehand may for 18
			self.asking = True
		return True

	def won(self, player):
		self.player = player
		self.state = SKAT

	def takeSkat(self):
		if self.state != SKAT:
			return False
		self.hands[self.player] += self.skat
		self.skat = []
		self.order(self.hands[self.player])
		self.state = DISCARD
		return True

	def playHand(self):
		"""Leave the skat where it is."""
		if self.state != SKAT:
			return False
		self.hand = True
		self.state = DECLARE
		return True

	def discard(self, cards):
		hand = self.hands[self.player]
		if self.state != DISCARD or len(set(cards)) != 2 or not all(c in hand for c in cards):
			return False
		for c in cards:
			hand.remove(c)
		self.skat = list(cards)
		self.state = DECLARE
		return True

	def declare(self, game, open_=False):
		if self.state != DECLARE:
			return False
		self.game, self.open = game, open_ and game == NULL
		self.start = set(self.hands[self.player]) | set(self.skat)       # the skat counts in any case
		if game != NULL:
			self.points[1] += sum(te.VALUES[c] for c in self.skat)
		self.order(self.hands[0])
		self.turn = (self.dealer + 1) % 3
		self.state = PLAY
		return True

	# ---- the tricks ----------------------------------------------------------------------
	def sides(self):
		return [int(p == self.player) for p in range(3)]

	def full(self):
		return len(self.trick) == 3

	def options(self):
		if self.state != PLAY or self.full():
			return []
		return te.allowed(self.hands[self.turn], self.trick, RULES[self.game][0])

	def play(self, card):
		if card not in self.options():
			return False
		group = RULES[self.game][0]
		if self.trick and group[card] != group[self.trick[0][1]]:
			self.without[self.turn].add(group[self.trick[0][1]])
		self.hands[self.turn].remove(card)
		self.trick.append((self.turn, card))
		self.seen.add(card)
		self.turn = (self.turn + 1) % 3
		return True

	def collect(self):
		if not self.full():
			return False
		winner = self.trick[te.winning(self.trick, *RULES[self.game])][0]
		side = self.sides()[winner]
		self.points[side] += sum(te.VALUES[c] for _p, c in self.trick)
		self.tricks[side] += 1
		self.before, self.trick = self.trick, []
		self.turn = winner
		if not self.hands[0] or (self.game == NULL and side):
			self.settle()
		return True

	def worth(self, schneider=0):
		"""The value of the declared game with so many extra steps."""
		if self.game == NULL:
			return NULLS[self.hand, self.open]
		return BASE[self.game] * (matadors(self.start, self.game) + 1 + self.hand + schneider)

	def settle(self):
		steps = 0
		if self.game == NULL:
			won = not self.tricks[1]
		else:
			won = self.points[1] >= 61
			if won:
				steps = (self.points[0] <= 30) + (not self.tricks[0])
			else:
				steps = (self.points[1] <= 30) + (not self.tricks[1])
		value = self.worth(steps)
		over = value < self.value                       # bid too high
		if over:
			won = False
			if self.game != NULL:
				base = BASE[self.game]
				value = (self.value + base - 1) // base * base
			else:
				value = self.value
		change = value if won else -2 * value
		self.scores[self.player] += change
		self.result = {"won": won, "value": value, "change": change, "schneider": steps > 0, "schwarz": steps > 1, "over": over}
		self.dealt += 1
		self.state = OVER if self.deals and self.dealt >= self.deals else DONE

	# ---- computer players: bidding ----------------------------------------------------------
	@staticmethod
	def strength(cards, game, first=False):
		"""How good ten cards are for a game: 0 is about an even chance."""
		if game == NULL:
			risk = 0.0
			for s in range(4):
				ranks = sorted(RULES[NULL][1][c] for c in cards if c // 8 == s)          # 1 is the seven, 8 the ace
				for i, r in enumerate(ranks):
					risk += max(0, r - 1 - 2 * i) * (0.55 if i == 0 and len(ranks) > 1 else 0.75 if i == 0 else 0.3)
			return 2.2 - risk
		group = RULES[game][0]
		own = [c for c in cards if group[c] == te.TRUMP]
		tricks = 0.0
		for s in range(4):
			if game != GRAND and s == game:
				continue
			ranks = {c % 8 for c in cards if c // 8 == s and c % 8 != te.JACK}
			if te.ACE in ranks:
				tricks += 1 + (0.9 if te.TEN in ranks else 0)
				if game == GRAND:
					tricks += 0.45 * max(0, len(ranks) - 2) * (1 if te.TEN in ranks else 0.4)
			elif te.TEN in ranks and len(ranks) > 1:
				tricks += 0.5
			elif not ranks:
				tricks += 0.6 if game != GRAND else 0.1
			else:
				tricks -= 0.15 * len(ranks)
		jacks = sum((1.0, 0.85, 0.65, 0.5)[c // 8] for c in cards if c % 8 == te.JACK)
		if game == GRAND:
			return jacks * 1.15 + tricks + 0.5 * first - 6.4
		high = sum(0.25 for c in own if c % 8 in (te.ACE, te.TEN) and c // 8 == game)
		return len(own) - 5.3 + 0.5 * jacks + high + 0.75 * tricks - 0.9

	def limit(self, player):
		"""How far a computer player bids."""
		if player not in self.most:
			hand, most = self.hands[player], 0
			first = player == (self.dealer + 1) % 3
			for game in range(6):
				if self.strength(hand, game, first) >= 0:
					most = max(most, 23 if game == NULL else BASE[game] * (matadors(hand, game) + 1))
			self.most[player] = most
		return self.most[player]

	def computerSays(self):
		"""One answer of a computer player before the cards are played."""
		who = self.asked()
		if self.state == BID:
			return self.say((self.nextValue() or 999) <= self.limit(who) if self.asking else self.value <= self.limit(who))
		hand = self.hands[who]
		if self.state == SKAT:
			best = max(range(5), key=lambda g: self.strength(hand, g))
			self.game = best
			safe = self.strength(hand, best) >= 3.2 and BASE[best] * (matadors(hand, best) + 2) >= self.value
			self.game = None
			return self.playHand() if safe else self.takeSkat()
		if self.state == DISCARD:
			away, _game = self.bestDiscard(hand)
			return self.discard(away)
		return self.declare(self.bestGame(hand, self.skat if not self.hand else ()))

	def enough(self, cards, game):
		return (NULLS[self.hand, False] if game == NULL else BASE[game] * (matadors(cards, game) + 1 + self.hand)) >= self.value

	def bestGame(self, hand, away):
		first = self.player == (self.dealer + 1) % 3
		cards = set(hand) | set(away)
		return max(range(6), key=lambda g: (self.enough(cards, g), self.rate(hand, away, g, first)))

	def rate(self, hand, away, game, first):
		value = self.strength(hand, game, first)
		return value if game == NULL else value + 0.035 * sum(te.VALUES[c] for c in away)

	def bestDiscard(self, hand):
		first = self.player == (self.dealer + 1) % 3
		best = None
		for game in range(6):
			fits = self.enough(set(hand), game)
			group = RULES[game][0]
			loose = [c for c in hand if group[c] != te.TRUMP]
			loose = loose if len(loose) > 1 else hand
			for i, a in enumerate(loose):
				for b in loose[:i]:
					value = self.rate([c for c in hand if c not in (a, b)], (a, b), game, first)
					if best is None or (fits, value) > best[0]:
						best = (fits, value), (a, b), game
		return best[1], best[2]

	# ---- computer players: cards --------------------------------------------------------------
	def think(self):
		"""Better and better cards for the computer on turn."""
		me, options = self.turn, self.options()
		if len(options) < 2:
			yield options[0]
			return
		if not self.level and self.rng.random() < 0.25:
			yield self.rng.choice(options)
			return
		group, power = RULES[self.game]
		hand, side, null = self.hands[me], self.sides(), self.game == NULL
		known = set(hand) | self.seen
		if me == self.player and not self.hand:
			known |= set(self.skat)
		if self.open:
			known |= set(self.hands[self.player])
		unseen = [c for c in range(32) if c not in known]
		needed = {p: len(self.hands[p]) for p in range(3) if p != me and self.hands[p] and not (self.open and p == self.player)}
		away = len(unseen) - sum(needed.values())
		if away:
			needed[3] = away                               # the skat
		world = {}

		def fits(p, card):
			return p == 3 or group[card] not in self.without[p]

		def tryCard(card, k):
			if world.get("k") != k:
				world["k"], world["hands"] = k, te.deal(unseen, needed, fits, self.rng)
			deal = world["hands"]
			hands = [list(deal.get(p, ())) if p != me else [c for c in hand if c != card] for p in range(3)]
			if self.open and me != self.player:
				hands[self.player] = list(self.hands[self.player])
			points = [self.points[0], self.points[1]]
			if not null and (me != self.player or self.hand):         # the points in the skat are not known
				points[1] += sum(te.VALUES[c] for c in deal.get(3, ())) - sum(te.VALUES[c] for c in self.skat)
			full = len(self.trick) == 2
			points, tricks = te.playOut(hands, self.trick + [(me, card)], me if full else (me + 1) % 3, side, group, power, points, self.rng, None, null)
			if null:
				return float(bool(tricks[1]) != bool(side[me]))
			mine = points[side[me]]
			return (mine >= 61 if side[me] else mine >= 60) + mine / 200.0 + 0.1 * (mine >= 90) - 0.1 * (mine <= 30)
		yield from te.ideas(options, LEVELS[self.level], tryCard)
