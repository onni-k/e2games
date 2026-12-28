# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Ristiseiska ("seven of clubs"), the Finnish card game: all 52 cards
# are dealt, the seven of clubs begins and the cards are laid in rows of their
# suits, from the seven down to the ace and up to the king.  A six goes on the
# seven first, the eight only after the six, the five only after the eight; then
# each row grows by one card at a time.  Who can not play takes a card from the
# player before, who chooses which.  A king or an ace lets the player play once
# more (or not).  The first with no cards wins the round; the others count the
# cards they still hold.
# Pure Python, no Enigma2 imports.  A card is (rank 1-13, suit 0-3), the ace is 1.
import random

CLUBS = 3                     # the suits as in cardtools.SUITS: spades, hearts, diamonds, clubs
SEVEN = (7, CLUBS)
TARGETS = (100, 50, 200, 0)   # points that end the match; 0: one round
LEVELS = (0, 1)               # easy, normal
PLAY, EXTRA, GIVE, ROUND_OVER, MATCH_OVER = "play", "extra", "give", "round", "match"


def order(card):
	return (card[1], card[0])


def value(card):
	return card[0]


class Game:
	def __init__(self, players=4, level=1, target=100, rng=None):
		self.players = max(2, min(6, players))
		self.level = level
		self.target = target
		self.rng = rng or random.Random()
		self.scores = [0] * self.players
		self.dealer = self.rng.randrange(self.players)
		self.winner = None
		self.deal()

	def deal(self):
		cards = [(r, s) for r in range(1, 14) for s in range(4)]
		self.rng.shuffle(cards)
		self.hands = [[] for _p in range(self.players)]
		self.dealer = (self.dealer + 1) % self.players
		for i, card in enumerate(cards):
			self.hands[(self.dealer + 1 + i) % self.players].append(card)
		for hand in self.hands:
			hand.sort(key=order)
		self.rows = {s: None for s in range(4)}    # suit: (lowest, highest) on the table
		self.turn = next(p for p in range(self.players) if SEVEN in self.hands[p])
		self.state = PLAY
		self.last = None              # (player, "play" / "take" / "pass", card)
		self.points = 0
		self.taker = None             # in GIVE: who gets the card

	# ---- the rules ------------------------------------------------------------------------------
	def table(self, suit):
		"""The cards of a suit on the table, from low to high."""
		row = self.rows[suit]
		return [] if row is None else [(r, suit) for r in range(row[0], row[1] + 1)]

	def fits(self, card):
		rank, suit = card
		if self.rows[CLUBS] is None:
			return card == SEVEN
		row = self.rows[suit]
		if row is None:
			return rank == 7
		low, high = row
		if rank == low - 1:
			return rank != 5 or high >= 8          # the five only after the eight
		if rank == high + 1:
			return rank != 8 or low <= 6           # the eight only after the six
		return False

	def options(self, player=None):
		player = self.turn if player is None else player
		return [c for c in self.hands[player] if self.fits(c)]

	def previous(self, player):
		"""Who gives a card to a player that can not play: the one before, who still has cards."""
		for k in range(1, self.players):
			p = (player - k) % self.players
			if self.hands[p]:
				return p
		return None

	def nextPlayer(self, player):
		return (player + 1) % self.players

	# ---- moves --------------------------------------------------------------------------------------
	def play(self, card):
		if self.state not in (PLAY, EXTRA) or card not in self.options():
			return False
		rank, suit = card
		self.hands[self.turn].remove(card)
		row = self.rows[suit]
		self.rows[suit] = (rank, rank) if row is None else (min(row[0], rank), max(row[1], rank))
		self.last = (self.turn, "play", card)
		if not self.hands[self.turn]:
			return self.roundOver(self.turn) or True
		if rank in (1, 13) and self.options():
			self.state = EXTRA                       # one more card, if the player likes
		else:
			self.endTurn()
		return True

	def stop(self):
		"""After a king or an ace: no more card."""
		if self.state != EXTRA:
			return False
		self.last = (self.turn, "pass", None)
		self.endTurn()
		return True

	def take(self):
		"""No card fits: the player before gives one."""
		if self.state != PLAY or self.options():
			return False
		giver = self.previous(self.turn)
		if giver is None:
			self.endTurn()
			return True
		self.taker = self.turn
		self.turn = giver
		self.state = GIVE
		return True

	def give(self, card):
		if self.state != GIVE or card not in self.hands[self.turn]:
			return False
		giver, taker = self.turn, self.taker
		self.hands[giver].remove(card)
		self.hands[taker].append(card)
		self.hands[taker].sort(key=order)
		self.last = (taker, "take", card)
		self.taker = None
		if not self.hands[giver]:                  # the last card given away: out
			return self.roundOver(giver)
		self.state = PLAY
		self.endTurn(taker)
		return True

	def endTurn(self, player=None):
		player = self.turn if player is None else player
		p = self.nextPlayer(player)
		while not self.hands[p]:
			p = self.nextPlayer(p)
		self.turn = p
		self.state = PLAY

	def roundOver(self, winner):
		self.points = 0
		for p in range(self.players):
			got = sum(value(c) for c in self.hands[p])
			self.scores[p] += got
			self.points += got
		self.roundWinner = winner
		if self.target == 0 or max(self.scores) >= self.target:
			best = min(self.scores)
			self.winner = self.scores.index(best)
			self.state = MATCH_OVER
		else:
			self.state = ROUND_OVER
		return True

	def nextRound(self):
		if self.state == ROUND_OVER:
			self.deal()

	# ---- the computer ----------------------------------------------------------------------------------
	def behind(self, card, hand):
		"""How many of the hand's cards this card opens the way to (in its row)."""
		rank, suit = card
		mine = {c[0] for c in hand if c[1] == suit}
		row = self.rows[suit]
		count = 0
		if rank == 7:
			return len(mine)
		low, high = row
		step = 1 if rank > high else -1
		r = rank + step
		while 1 <= r <= 13 and r in mine:
			count += 1
			r += step
		if rank == 6:
			count += len([r for r in mine if r >= 8])      # the eight may follow
		if rank == 8:
			count += len([r for r in mine if r <= 5])
		return count

	def opens(self, card, hand):
		"""How many cards of the others this card makes playable at once (seen from the hand)."""
		rank, suit = card
		mine = {c[0] for c in hand if c[1] == suit}
		if rank == 7:
			return sum(1 for r in (6,) if r not in mine)
		nxt = rank + 1 if rank > 7 else rank - 1
		return 1 if 1 <= nxt <= 13 and nxt not in mine else 0

	def choose(self):
		"""The computer's card to play, or None (after a king or an ace: to stop)."""
		options = self.options()
		if not options:
			return None
		hand = self.hands[self.turn]
		if self.level == 0:
			return self.rng.choice(options)
		best = max(options, key=lambda c: (self.behind(c, hand) * 2 - self.opens(c, hand) * 3, -abs(c[0] - 7)))
		if self.state == EXTRA and self.behind(best, hand) == 0 and self.opens(best, hand):
			return None
		return best

	def chooseGift(self):
		"""The card the computer gives away: one that helps the other least."""
		hand = self.hands[self.turn]
		if self.level == 0:
			return self.rng.choice(hand)

		def far(card):
			rank, suit = card
			row = self.rows[suit]
			if row is None:
				return abs(rank - 7) + 6
			if row[0] <= rank <= row[1]:
				return 0
			return min(abs(rank - row[0]), abs(rank - row[1]))
		return max(hand, key=lambda c: (far(c), -self.behind(c, hand) if self.fits(c) else 0))

	def computerStep(self):
		"""One step of a computer player."""
		if self.state == GIVE:
			return self.give(self.chooseGift())
		card = self.choose()
		if card is None:
			return self.stop() if self.state == EXTRA else self.take()
		return self.play(card)
