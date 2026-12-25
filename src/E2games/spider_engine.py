# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Spider rules: two packs, ten columns.  A card goes on one that is one
# higher; only cards of one suit in a row move together, and a whole suit from
# king to ace is taken away.
# Pure Python, no Enigma2 imports.  A card is (rank 1-13, suit 0-3).
import random

COLUMNS = 10
SUITS = {1: (0,), 2: (0, 1), 4: (0, 1, 2, 3)}
UNDO_LIMIT = 400


class Game:
	def __init__(self, suits=1, rng=None):
		self.rng = rng or random.Random()
		self.suits = suits
		pack = [(r, s) for s in SUITS[suits] * (8 // suits) for r in range(1, 14)]
		self.rng.shuffle(pack)
		self.columns = [[[pack.pop(), False] for k in range(6 if c < 4 else 5)] for c in range(COLUMNS)]
		for column in self.columns:
			column[-1][1] = True
		self.stock = pack
		self.done = []                # the suits taken away
		self.moves = 0
		self.score = 500
		self.past = []

	def won(self):
		return len(self.done) == 8

	def remember(self):
		self.past.append(([[list(c) for c in column] for column in self.columns], list(self.stock), list(self.done), self.score))
		del self.past[:-UNDO_LIMIT]

	def undo(self):
		if not self.past:
			return False
		self.columns, self.stock, self.done, score = self.past.pop()
		self.moves += 1
		self.score = min(score, self.score) - 1
		return True

	def first(self, column):
		"""The place of the highest card that can be taken from a column."""
		cards = self.columns[column]
		i = len(cards) - 1
		while i > 0 and cards[i - 1][1] and cards[i - 1][0] == (cards[i][0][0] + 1, cards[i][0][1]):
			i -= 1
		return i

	def canTake(self, column, at):
		return bool(self.columns[column]) and self.first(column) <= at < len(self.columns[column])

	def canPut(self, card, column):
		cards = self.columns[column]
		return not cards or cards[-1][0][0] == card[0] + 1

	def move(self, source, at, target):
		if source == target or not self.canTake(source, at) or not self.canPut(self.columns[source][at][0], target):
			return False
		self.remember()
		self.columns[target] += self.columns[source][at:]
		del self.columns[source][at:]
		self.count()
		self.tidy(source)
		self.tidy(target)
		return True

	def count(self):
		self.moves += 1
		self.score -= 1

	def tidy(self, column):
		"""Take a whole suit away and turn the last card up."""
		cards = self.columns[column]
		at = self.first(column) if cards else 0
		if cards and len(cards) - at >= 13 and cards[at][0][0] == 13:
			self.done.append(cards[at][0][1])
			self.score += 100
			del cards[at:]
		if cards:
			cards[-1][1] = True

	def canDeal(self):
		"""Not while a column is empty, unless there are too few cards to fill them."""
		return bool(self.stock) and (all(self.columns) or sum(len(c) for c in self.columns) < COLUMNS)

	def deal(self):
		if not self.canDeal():
			return False
		self.remember()
		for column in self.columns:
			column.append([self.stock.pop(), True])
		self.moves += 1
		for c in range(COLUMNS):
			self.tidy(c)
		return True

	def best(self, source, at):
		"""The best column for these cards, or None."""
		card = self.columns[source][at][0]
		fits = [t for t in range(COLUMNS) if t != source and self.canPut(card, t)]
		if not fits:
			return None
		return max(fits, key=lambda t: (bool(self.columns[t]) and self.columns[t][-1][0][1] == card[1], bool(self.columns[t]), len(self.columns[t]) - self.first(t) if self.columns[t] else 0))

	def hint(self):
		"""(source, place, target) of a useful move; None when only new cards help."""
		found = []
		for s in range(COLUMNS):
			cards = self.columns[s]
			if not cards:
				continue
			top = self.first(s)
			for at in range(top, len(cards)):
				for t in range(COLUMNS):
					if t == s or not self.canPut(cards[at][0], t):
						continue
					same = bool(self.columns[t]) and self.columns[t][-1][0][1] == cards[at][0][1]
					value = 0
					if at == top:
						if same:
							value = 50 + len(cards) - at + len(self.columns[t]) - self.first(t)
						elif self.columns[t] and at and not cards[at - 1][1]:
							value = 30 - at                         # turns a card up
						elif self.columns[t] and not at:
							value = 40                              # empties a column
						elif not self.columns[t] and at:
							value = 10 + (0 if cards[at - 1][1] else 5) + cards[at][0][0] / 13.0
						elif self.columns[t] and cards[at - 1][0][0] != cards[at][0][0] + 1:
							value = 20
					elif same and len(self.columns[t]) - self.first(t) > at - top:
						value = 25                                  # a longer row of one suit
					if value:
						found.append((value, s, at, t))
		return max(found)[1:] if found else None
