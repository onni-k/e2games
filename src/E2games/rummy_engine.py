# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Rummy as it is played in Germany: two packs and six jokers, 13 cards,
# at least 40 points for the first cards laid down, and the last card is discarded.
# Pure Python, no Enigma2 imports.  A card is (rank 1-13, suit 0-3), 1 is the
# ace, a joker (0, 0).  A meld is a list of [card, the card it stands for].
import random
from itertools import combinations

JOKER = (0, 0)
HAND, FIRST = 13, 40
DRAW, PLAY, DONE, OVER = "draw", "play", "done", "over"
TARGETS = (200, 300, 500)


def value(card):
	"""Points of a card in the hand."""
	return 20 if card == JOKER else 11 if card[0] == 1 else min(10, card[0])


def meldValue(meld):
	total = 0
	for i, (_card, (rank, _suit)) in enumerate(meld):
		low = rank == 1 and i == 0 and len(meld) > 1 and meld[1][1][0] == 2
		total += 1 if low else 11 if rank == 1 else min(10, rank)
	return total


def isRun(meld):
	return meld[0][1][1] == meld[1][1][1]


def makeMeld(cards):
	"""The cards as a meld, or None.  Fewer jokers than other cards, and in a run
	no two of them side by side; free jokers go to the high end."""
	real = [c for c in cards if c != JOKER]
	jokers = len(cards) - len(real)
	if len(cards) < 3 or jokers >= len(real):
		return None
	if len({r for r, _s in real}) == 1:
		suits = [s for _r, s in real]
		if len(set(suits)) != len(suits) or len(cards) > 4:
			return None
		free = [s for s in range(4) if s not in suits][:jokers]
		return [[c, c] for c in sorted(real, key=lambda c: c[1])] + [[JOKER, (real[0][0], s)] for s in free]
	if len({s for _r, s in real}) != 1:
		return None
	suit = real[0][1]
	for high in (True, False):                     # the ace after the king or before the two
		ranks = sorted(14 if high and r == 1 else r for r, _s in real)
		if len(set(ranks)) != len(ranks) or ranks[-1] - ranks[0] >= 14 - high:
			continue
		places = dict((r, (1 if r == 14 else r, suit)) for r in ranks)
		gaps = [r for r in range(ranks[0], ranks[-1]) if r not in places]
		spare = jokers - len(gaps)
		if spare < 0 or any(b - a == 1 for a, b in zip(gaps, gaps[1:])) or spare > 2:
			continue
		ends = [ranks[-1] + 1] if ranks[-1] < 14 else []
		ends += [ranks[0] - 1] if ranks[0] > 1 else []
		if spare > len(ends):
			continue
		return [[places.get(r, JOKER), (1 if r == 14 else r, suit)] for r in sorted(list(places) + gaps + ends[:spare])]
	return None


def added(meld, card):
	"""The meld with one more card, or None."""
	if not isRun(meld):
		rank, suits = meld[0][1][0], [c[1][1] for c in meld]
		if len(meld) > 3:
			return None
		if card == JOKER:
			free = [s for s in range(4) if s not in suits]
			return meld + [[JOKER, (rank, free[0])]] if 2 * (sum(1 for c in meld if c[0] == JOKER) + 1) < 5 else None
		return meld + [[card, card]] if card[0] == rank and card[1] not in suits else None
	suit, low, high = meld[0][1][1], meld[0][1][0], meld[-1][1][0]
	high = 14 if high == 1 else high
	if card == JOKER:
		if high < 14 and meld[-1][0] != JOKER:
			return meld + [[JOKER, (1 if high == 13 else high + 1, suit)]]
		if low > 1 and meld[0][0] != JOKER:
			return [[JOKER, (low - 1, suit)]] + meld
		return None
	if card[1] != suit:
		return None
	if high < 14 and card[0] == (1 if high == 13 else high + 1):
		return meld + [[card, card]]
	if low > 1 and card[0] == low - 1:
		return [[card, card]] + meld
	return None


def swapped(meld, card):
	"""The meld with the card in the place of the joker that stands for it, or None.
	In a set only when it has all four cards."""
	if card == JOKER or (not isRun(meld) and len(meld) < 4):
		return None
	for i, (there, stands) in enumerate(meld):
		if there == JOKER and (stands == card or (not isRun(meld) and card[0] == stands[0] and card[1] not in [c[0][1] for c in meld if c[0] != JOKER])):
			new = [list(c) for c in meld]
			new[i] = [card, card]
			return new
	return None


def candidates(hand):
	"""Melds that can be made of the hand: [(places in the hand, points)]."""
	places = {}
	for i, c in enumerate(hand):
		places.setdefault(c, []).append(i)
	jokers = places.get(JOKER, [])
	found = []
	for rank in range(1, 14):
		suits = [places[rank, s] for s in range(4) if (rank, s) in places]
		for n in (4, 3):
			for some in combinations(suits, n):
				for k in range(2 if n == 3 and all(len(p) > 1 for p in some) else 1):       # the same set twice
					found.append(tuple(p[k] for p in some))
		if jokers:
			for a, b in combinations(suits, 2):
				found.append((a[0], b[0], jokers[0]))
	for suit in range(4):
		line = [places.get((1 if r == 14 else r, suit)) for r in range(1, 15)]
		for start in range(14):
			cards, used = [], 0
			for r in range(start, 14):
				if line[r]:
					cards.append(line[r][0])
				elif used < len(jokers) and used < 2 and (not cards or cards[-1] not in jokers):
					cards.append(jokers[used])
					used += 1
				else:
					break
				if len(cards) >= 3 and 2 * used < len(cards) and len(set(cards)) == len(cards) and len(cards) <= 13:
					found.append(tuple(cards))
	out = []
	for cards in set(found):
		meld = makeMeld([hand[i] for i in cards])
		if meld:
			out.append((cards, meldValue(meld)))
	return out


def bestLay(hand, keep=1, limit=3000):
	"""The melds that take the most points out of the hand; `keep` cards stay."""
	todo = sorted(((frozenset(cards), points + sum(value(hand[i]) for i in cards if hand[i] != JOKER) * 0.001 - 6 * sum(1 for i in cards if hand[i] == JOKER), cards) for cards, points in candidates(hand)),
		key=lambda c: -c[1])[:40]
	best, count = [0, []], [0]

	def go(at, used, points, chosen):
		count[0] += 1
		if points > best[0]:
			best[:] = points, chosen
		if count[0] > limit:
			return
		for k in range(at, len(todo)):
			cards, worth, order = todo[k]
			if worth > 0 and not cards & used and len(hand) - len(used) - len(cards) >= keep:
				go(k + 1, used | cards, points + worth, chosen + [order])
	go(0, frozenset(), 0, [])
	return [[hand[i] for i in cards] for cards in best[1]]


class Game:
	"""Player 0 is the person."""

	def __init__(self, players=3, level=1, target=300, rng=None):
		self.players, self.level, self.target = players, level, target
		self.rng = rng or random.Random()
		self.scores = [0] * players              # points against each player
		self.dealer = self.rng.randrange(players)
		self.bySuit = True
		self.deal()

	def deal(self):
		pack = [(r, s) for r in range(1, 14) for s in range(4)] * 2 + [JOKER] * 6
		self.rng.shuffle(pack)
		self.dealer = (self.dealer + 1) % self.players
		self.hands = [[pack.pop() for i in range(HAND)] for p in range(self.players)]
		self.discard = [pack.pop()]
		self.stock = pack
		self.shuffled = False
		self.table = []
		self.opened = [False] * self.players
		self.turn = (self.dealer + 1) % self.players
		self.state = DRAW
		self.newTurn()
		self.winner = None
		self.lost = [0] * self.players
		self.double = False
		self.last = None              # (player, "stock" / "discard")
		self.sort()

	def newTurn(self):
		self.taken = None             # the card taken from the discard pile
		self.laid = []                # what was laid down in this turn
		self.points = 0               # of new melds in this turn
		self.jokers = 0               # jokers taken from the table in this turn
		self.back = None              # how it was before anything was laid down

	def sort(self):
		if self.bySuit:
			self.hands[0].sort(key=lambda c: (c == JOKER, c[1], c[0]))
		else:
			self.hands[0].sort(key=lambda c: (c == JOKER, c[0], c[1]))

	# ---- a turn ---------------------------------------------------------------------------
	def draw(self, fromDiscard=False):
		if self.state != DRAW or (fromDiscard and not self.discard):
			return False
		if fromDiscard:
			card = self.taken = self.discard.pop()
		else:
			card = self.stock.pop()
		self.hands[self.turn].append(card)
		self.last = (self.turn, "discard" if fromDiscard else "stock")
		self.state = PLAY
		return True

	def remember(self):
		if self.back is None:
			self.back = (list(self.hands[self.turn]), [[list(c) for c in m] for m in self.table])

	def takeBack(self):
		"""Take back what was laid down in this turn, then the card from the discard pile."""
		if self.state != PLAY:
			return False
		if self.back is not None:
			self.hands[self.turn], self.table = self.back
			self.laid, self.points, self.jokers, self.back = [], 0, 0, None
			return True
		if self.taken is not None:
			self.hands[self.turn].remove(self.taken)
			self.discard.append(self.taken)
			self.taken = None
			self.state = DRAW
			return True
		return False

	def without(self, cards):
		hand = list(self.hands[self.turn])
		for c in cards:
			hand.remove(c)
		return hand

	def lay(self, cards):
		"""A new meld; one card must be left to discard."""
		meld = makeMeld(cards)
		if self.state != PLAY or not meld or len(cards) >= len(self.hands[self.turn]):
			return False
		self.remember()
		self.hands[self.turn] = self.without(cards)
		self.table.append(meld)
		self.laid += cards
		self.points += meldValue(meld)
		return True

	def mayAdd(self):
		return self.opened[self.turn] or self.points >= FIRST or self.goesOut()

	def goesOut(self):
		"""Everything at once, before anybody has laid down cards: no 40 points needed."""
		return bool(self.laid) and not any(self.opened) and len(self.hands[self.turn]) == 1

	def add(self, card, at):
		"""One card to a meld on the table, or in the place of a joker."""
		if self.state != PLAY or len(self.hands[self.turn]) < 2 or not self.mayAdd():
			return False
		new = swapped(self.table[at], card)
		joker = new is not None
		new = new or added(self.table[at], card)
		if not new:
			return False
		self.remember()
		self.hands[self.turn] = self.without([card]) + ([JOKER] if joker else [])
		self.jokers += joker
		self.table[at] = new
		self.laid.append(card)
		return True

	def problem(self):
		"""Why the turn cannot end yet: "first", "taken", "joker" or None."""
		if self.laid and not self.opened[self.turn] and self.points < FIRST and not self.goesOut():
			return "first"
		if self.taken is not None and self.taken not in self.laid:
			return "taken"
		if self.jokers and self.hands[self.turn].count(JOKER) > self.back[0].count(JOKER):
			return "joker"
		return None

	def drop(self, card):
		"""Discard a card: the end of the turn."""
		hand = self.hands[self.turn]
		if self.state != PLAY or card not in hand or self.problem() or (card == JOKER and len(hand) > 1):
			return False
		at_once = self.goesOut()
		hand.remove(card)
		self.discard.append(card)
		if self.laid:
			self.opened[self.turn] = True
		if not hand:
			self.double = at_once
			self.finish(self.turn)
			return True
		self.turn = (self.turn + 1) % self.players
		self.state = DRAW
		self.newTurn()
		if not self.stock:
			if self.shuffled:                              # the second time the deal is over
				self.finish(None)
			else:
				self.stock, self.discard = self.discard[:-1], self.discard[-1:]
				self.rng.shuffle(self.stock)
				self.shuffled = True
		return True

	def finish(self, winner):
		self.winner = winner
		self.lost = [sum(value(c) for c in hand) * (2 if self.double else 1) for hand in self.hands]
		for p in range(self.players):
			self.scores[p] += self.lost[p]
		self.state = OVER if max(self.scores) >= self.target else DONE

	def leader(self):
		return min(range(self.players), key=lambda p: self.scores[p])

	# ---- computer ---------------------------------------------------------------------------
	def wants(self, card):
		"""Can the computer on turn use the open card at once?"""
		if self.level == 0 or card == JOKER:
			return card == JOKER and self.opened[self.turn]
		hand = self.hands[self.turn] + [card]
		melds = bestLay(hand)
		count = sum(m.count(card) for m in melds)
		if count > self.hands[self.turn].count(card) or (count and self.opened[self.turn]):
			return self.opened[self.turn] or sum(meldValue(makeMeld(m)) for m in melds) >= FIRST
		return self.opened[self.turn] and any(added(m, card) or swapped(m, card) for m in self.table)

	def useless(self, card):
		"""How little a card helps the hand: the highest goes."""
		if card == JOKER:
			return -100
		hand = self.hands[self.turn]
		near = 0
		for c in set(hand):
			if c == JOKER or c == card:
				continue
			if c[0] == card[0]:
				near += 5
			elif c[1] == card[1]:
				away = min(abs(c[0] - card[0]), abs((c[0] if c[0] > 1 else 14) - (card[0] if card[0] > 1 else 14)))
				near += {1: 6, 2: 3}.get(away, 0)
		if hand.count(card) > 1:
			near -= 8
		if self.level:
			near += 4 * any(added(m, card) for m in self.table)          # the others would like it
		return value(card) * (0.6 if self.opened[self.turn] else 0.25) - near

	def computerStep(self):
		"""One thing the computer on turn does."""
		if self.state == DRAW:
			return self.draw(bool(self.discard) and self.wants(self.discard[-1]))
		hand = self.hands[self.turn]
		if len(hand) > 1:
			melds = bestLay(hand)
			points = sum(meldValue(makeMeld(m)) for m in melds)
			if melds and (self.opened[self.turn] or self.points + points >= FIRST or self.points >= FIRST):
				if self.taken is not None and self.taken not in self.laid:        # that card first
					melds.sort(key=lambda m: self.taken not in m)
				return self.lay(melds[0])
			if self.mayAdd():
				for card in sorted(set(hand), key=lambda c: (c != self.taken, c == JOKER, -value(c))):
					if card == JOKER and not self.jokers and len(hand) > 3:
						continue                              # a joker is worth keeping for a while
					for at, meld in enumerate(self.table):
						if swapped(meld, card) and not any(added(m, JOKER) for k, m in enumerate(self.table) if k != at):
							continue
						if self.add(card, at):
							return True
		if self.problem():
			self.takeBack()                                # what it wanted did not work out
			if self.state == DRAW:
				self.draw()
			return True
		return self.drop(max(sorted(hand), key=self.useless))
