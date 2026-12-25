# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Mau-Mau rules: 32 cards (7 to ace), match the top card by suit or
# rank.  A seven makes the next player draw two cards (sevens add up), an eight
# passes over the next player, and a jack goes on everything but a jack and
# chooses the suit.
# Pure Python, no Enigma2 imports.  A card is (rank 1-13, suit 0-3), 1 is the ace.
import random

RANKS = (7, 8, 9, 10, 11, 12, 13, 1)
VALUES = {1: 11, 10: 10, 13: 10, 12: 10, 11: 20, 7: 7, 8: 8, 9: 9}
TARGETS = (100, 200, 400)
JACK = 11
PENALTY = 2                   # cards for a forgotten "Mau"
PLAY, SUIT, ROUND_OVER, MATCH_OVER = "play", "suit", "round", "match"


class Game:
	"""Player 0 is the person."""

	def __init__(self, players=3, level=1, cards=5, target=200, rng=None, call=False):
		"""call: the person must say "Mau" with the last card but one"""
		self.call = call
		self.players, self.level, self.cards, self.target = players, level, cards, target
		self.rng = rng or random.Random()
		self.scores = [0] * players
		self.dealer = self.rng.randrange(players)
		self.deal()

	def deal(self):
		self.pile = [(r, s) for r in RANKS for s in range(4)]
		self.rng.shuffle(self.pile)
		self.hands = [sorted((self.pile.pop() for i in range(self.cards)), key=order) for p in range(self.players)]
		first = next(i for i, c in enumerate(self.pile) if c[0] not in (7, 8, JACK))      # begin with a plain card
		self.discard = [self.pile.pop(first)]
		self.suit = self.discard[0][1]
		self.owed = 0                 # cards the player on turn has to draw because of sevens
		self.drawn = None             # the card just drawn: it may still be played
		self.dealer = (self.dealer + 1) % self.players
		self.turn = (self.dealer + 1) % self.players
		self.said = False             # "Mau" was said in this turn
		self.silent = False           # it was forgotten, and nobody has noticed yet
		self.state = PLAY
		self.winner = None
		self.points = 0
		self.last = None              # (player, what, number or card)

	def top(self):
		return self.discard[-1]

	def fits(self, card):
		if self.owed:
			return card[0] == 7
		if card[0] == JACK:
			return self.top()[0] != JACK
		return card[1] == self.suit or card[0] == self.top()[0]

	def options(self):
		"""The cards of the player on turn that may be played now."""
		if self.state != PLAY:
			return []
		return [c for c in self.hands[self.turn] if self.fits(c) and self.drawn in (None, c)]

	def play(self, card):
		if self.caught():
			return True
		if card not in self.options():
			return False
		player = self.turn
		self.hands[player].remove(card)
		self.discard.append(card)
		self.suit = card[1]
		self.drawn = None
		self.last = (player, "play", card)
		if self.call and player == 0:
			self.silent = len(self.hands[0]) == 1 and not self.said
			self.said = False
		if not self.hands[player]:
			self.finish(player)
		elif card[0] == JACK:
			self.state = SUIT
		else:
			if card[0] == 7:
				self.owed += 2
			self.advance(2 if card[0] == 8 else 1)
		return True

	def say(self):
		"""The person says "Mau": before the last card but one is played, or right after it."""
		if not self.call or self.state not in (PLAY, SUIT):
			return False
		if self.silent:
			self.silent = False
			return True
		if self.turn == 0 and self.state == PLAY and len(self.hands[0]) == 2 and not self.said:
			self.said = True
			return True
		return False

	def caught(self):
		"""The next move after a forgotten "Mau": it costs cards."""
		if not self.silent:
			return False
		self.silent = False
		got = [c for c in (self.take() for i in range(PENALTY)) if c]
		self.hands[0] = sorted(self.hands[0] + got, key=order)
		self.last = (0, "silent", len(got))
		return True

	def choose(self, suit):
		if self.state != SUIT:
			return False
		self.suit = suit
		self.state = PLAY
		self.advance()
		return True

	def take(self):
		if not self.pile:
			self.pile, self.discard = self.discard[:-1], self.discard[-1:]
			self.rng.shuffle(self.pile)
		return self.pile.pop() if self.pile else None

	def draw(self):
		"""Draw a card (it can be played when it fits), or all that sevens ask for."""
		if self.state != PLAY or self.drawn is not None:
			return False
		if self.caught():
			return True
		if self.turn == 0:
			self.said = False
		hand = self.hands[self.turn]
		got = [c for c in (self.take() for i in range(self.owed or 1)) if c]
		hand += got
		hand.sort(key=order)
		self.last = (self.turn, "draw", len(got))
		if not self.owed and got and self.fits(got[0]):
			self.drawn = got[0]
		else:
			self.owed = 0
			self.advance()
		return True

	def keep(self):
		"""Do not play the card just drawn."""
		if self.drawn is None:
			return False
		self.drawn = None
		self.said = False
		self.advance()
		return True

	def advance(self, steps=1):
		self.turn = (self.turn + steps) % self.players

	def finish(self, player):
		self.winner = player
		self.points = sum(VALUES[c[0]] for hand in self.hands for c in hand) * (2 if self.top()[0] == JACK else 1)
		self.scores[player] += self.points
		self.state = MATCH_OVER if self.scores[player] >= self.target else ROUND_OVER

	# ---- computer -------------------------------------------------------------
	def bestSuit(self, hand):
		return max(range(4), key=lambda s: (sum(1 for c in hand if c[1] == s and c[0] != JACK), -s))

	def bestCard(self):
		"""The card the computer plays, or None."""
		options = self.options()
		if not options:
			return None
		if self.level == 0:
			return self.rng.choice(options)
		hand = self.hands[self.turn]
		close = len(self.hands[(self.turn + 1) % self.players]) <= 2

		def worth(card):
			value = VALUES[card[0]] / 4.0 + 1.5 * sum(1 for c in hand if c != card and c[1] == card[1] and c[0] != JACK)
			value += sum(1 for c in hand if c != card and c[0] == card[0])
			if card[0] == JACK:
				value -= 12                      # for when nothing else fits
			if card[0] in (7, 8):
				value += 8 if close else -1
			return value
		return max(options, key=worth)

	def computerStep(self):
		"""One thing the computer on turn does."""
		if self.caught():
			return True
		if self.state == SUIT:
			return self.choose(self.bestSuit(self.hands[self.turn]))
		card = self.bestCard()
		if card is not None:
			return self.play(card)
		return self.keep() if self.drawn is not None else self.draw()


def order(card):
	return card[1], RANKS.index(card[0])
