# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Musta Maija ("Black Maria"), the Finnish card game: five cards each,
# a trump suit (never spades), and the queen of spades - Maija - that nobody can
# beat and that beats nothing.  The attacker lays one or more cards of one suit
# for the next player, who beats what he can (a higher card of the suit, or a
# trump) and takes the rest.  Both fill their hands up to five from the stock.
# Who beat everything attacks next; who took cards loses the turn.  When the
# stock is empty, a player without cards is out.  The last one with cards - with
# Maija in the hand - loses.
# Pure Python, no Enigma2 imports.  A card is (rank 2-14, suit 0-3), the ace is 14.
import random

SPADES = 0                    # the suits as in cardtools.SUITS: spades, hearts, diamonds, clubs
MAIJA = (12, SPADES)
HAND = 5
LEVELS = (0, 1)
ATTACK, DEFEND, ROUND_OVER = "attack", "defend", "round"


def order(card, trump=None):
	return (card[1] == trump, card[1], card[0])


class Game:
	def __init__(self, players=4, level=1, rng=None):
		self.players = max(2, min(6, players))
		self.level = level
		self.rng = rng or random.Random()
		self.losses = [0] * self.players
		self.dealer = self.rng.randrange(self.players)
		self.deal()

	def deal(self):
		self.stock = [(r, s) for r in range(2, 15) for s in range(4)]
		self.rng.shuffle(self.stock)
		self.dealer = (self.dealer + 1) % self.players
		self.hands = [[] for _p in range(self.players)]
		for _i in range(HAND):
			for k in range(self.players):
				self.hands[(self.dealer + 1 + k) % self.players].append(self.stock.pop())
		while self.stock[0][1] == SPADES:          # the last card of the stock shows the trump; never spades
			card = self.stock.pop(0)
			self.stock.insert(len(self.stock) // 2, card)
		self.trumpCard = self.stock[0]             # drawn last
		self.trump = self.trumpCard[1]
		for hand in self.hands:
			self.sortHand(hand)
		self.attacker = (self.dealer + 1) % self.players
		self.defender = self.nextIn(self.attacker)
		self.state = ATTACK
		self.led = []                 # the cards of the attack
		self.beats = {}               # index in led: the card that beat it
		self.last = None              # what happened: (attacker, defender, led, beaten, taken)
		self.loser = None

	def sortHand(self, hand):
		hand.sort(key=lambda c: order(c, self.trump))

	def inPlay(self, p):
		return bool(self.hands[p]) or bool(self.stock)

	def nextIn(self, p):
		"""The next player who still plays."""
		for k in range(1, self.players + 1):
			q = (p + k) % self.players
			if q != p and self.inPlay(q):
				return q
		return None

	def fill(self, p):
		while len(self.hands[p]) < HAND and self.stock:
			self.hands[p].append(self.stock.pop())
		self.sortHand(self.hands[p])

	# ---- the rules -------------------------------------------------------------------------------
	def canBeat(self, card, led):
		if card == MAIJA or led == MAIJA:
			return False
		if card[1] == led[1]:
			return card[0] > led[0]
		return card[1] == self.trump and led[1] != self.trump

	def most(self):
		"""How many cards may be led: no more than the defender holds."""
		return max(1, len(self.hands[self.defender]))

	def canLead(self, cards):
		hand = self.hands[self.attacker]
		return (self.state == ATTACK and cards and len(set(cards)) == len(cards) and all(c in hand for c in cards)
			and len({c[1] for c in cards}) == 1 and len(cards) <= self.most())

	def lead(self, cards):
		cards = list(cards)
		if not self.canLead(cards):
			return False
		for c in cards:
			self.hands[self.attacker].remove(c)
		self.led = sorted(cards, key=lambda c: -c[0])
		self.beats = {}
		self.fill(self.attacker)
		self.state = DEFEND
		return True

	def open(self):
		"""The led cards that are not beaten yet."""
		return [i for i in range(len(self.led)) if i not in self.beats]

	def targets(self, card):
		"""The led cards this card of the defender could beat."""
		return [i for i in self.open() if self.canBeat(card, self.led[i])]

	def beat(self, card, index=None):
		"""The defender beats a led card (the best one for it, when index is None)."""
		if self.state != DEFEND or card not in self.hands[self.defender]:
			return False
		targets = self.targets(card)
		if index is None and targets:
			same = [i for i in targets if self.led[i][1] == card[1]]
			index = max(same or targets, key=lambda i: self.led[i][0])
		if index not in targets:
			return False
		self.hands[self.defender].remove(card)
		self.beats[index] = card
		if not self.open():
			self.done()
		return True

	def done(self):
		"""The defender is ready: what is not beaten is taken."""
		if self.state != DEFEND:
			return False
		taken = [self.led[i] for i in self.open()]
		beaten = [self.led[i] for i in self.beats]
		self.hands[self.defender] += taken
		self.fill(self.defender)
		self.last = (self.attacker, self.defender, list(self.led), beaten, taken)
		self.led, self.beats = [], {}
		defender = self.defender
		players = [p for p in range(self.players) if self.inPlay(p)]
		if len(players) <= 1:
			return self.roundOver(players[0] if players else defender)
		if taken:
			attacker = self.nextIn(defender)
		else:
			attacker = defender if self.inPlay(defender) else self.nextIn(defender)
		self.attacker = attacker
		if not self.hands[attacker]:
			self.fill(attacker)
		self.defender = self.nextIn(attacker)
		self.state = ATTACK
		return True

	def roundOver(self, loser):
		self.loser = loser
		self.losses[loser] += 1
		self.state = ROUND_OVER
		return True

	def nextRound(self):
		if self.state == ROUND_OVER:
			self.deal()

	def out(self, p):
		return not self.inPlay(p)

	# ---- the computer ---------------------------------------------------------------------------------
	def chooseLead(self):
		hand = self.hands[self.attacker]
		most = self.most()
		if self.level == 0:
			card = self.rng.choice(hand)
			return [card]
		if MAIJA in hand:                                       # Maija goes away first, with low spades
			spades = sorted((c for c in hand if c[1] == SPADES and c != MAIJA), key=lambda c: c[0])
			return [MAIJA] + spades[:max(0, min(most - 1, 1 if self.stock else 2))]
		plain = [c for c in hand if c[1] != self.trump]
		pool = plain or hand
		suits = {}
		for c in pool:
			suits.setdefault(c[1], []).append(c)
		best = None
		for cards in suits.values():
			cards.sort(key=lambda c: c[0])
			low = [c for c in cards if c[0] <= (10 if self.stock else 14)] or cards[:1]
			pick = low[:most]
			score = (len(pick), -sum(c[0] for c in pick) / len(pick))
			if best is None or score > best[0]:
				best = (score, pick)
		return best[1]

	def chooseBeat(self):
		"""(card, index) to beat with, or None: take the rest."""
		hand = self.hands[self.defender]
		if self.level == 0:
			for card in hand:
				targets = self.targets(card)
				if targets and self.rng.random() < 0.7:
					return card, targets[0]
			return None
		best = None
		for i in self.open():
			led = self.led[i]
			same = [c for c in hand if c[1] == led[1] and self.canBeat(c, led)]
			trumps = [c for c in hand if c[1] == self.trump and self.canBeat(c, led)]
			if same:
				card = min(same, key=lambda c: c[0])
				cost = card[0] - led[0]
			elif trumps and (led[0] >= 10 or not self.stock or len(self.led) > 1):
				card = min(trumps, key=lambda c: c[0])
				cost = 20 + card[0]
			else:
				continue
			if best is None or cost < best[0]:
				best = (cost, card, i)
		return None if best is None else (best[1], best[2])

	def computerStep(self):
		if self.state == ATTACK:
			return self.lead(self.chooseLead())
		if self.state == DEFEND:
			move = self.chooseBeat()
			if move is None:
				return self.done()
			return self.beat(*move)
		return False

	def turn(self):
		"""Whose move it is."""
		return self.attacker if self.state == ATTACK else self.defender
