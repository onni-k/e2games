# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Five Dice: the well-known dice game with 13 fields, for one to four
# players, any of them the computer.
import random
from itertools import combinations_with_replacement

ONES, TWOS, THREES, FOURS, FIVES, SIXES, THREE, FOUR, FULL, SMALL, LARGE, FIVE, CHANCE = range(13)
BONUS_FROM, BONUS = 63, 35
# what a field brings on average: a computer player gives that up when it uses the field
USUAL = (2.1, 5.3, 8.5, 12.2, 15.7, 19.2, 21.7, 13.1, 22.6, 29.5, 32.7, 16.9, 22.0)


def points(field, dice):
	counts = [dice.count(n) for n in range(1, 7)]
	total = sum(dice)
	if field <= SIXES:
		return counts[field] * (field + 1)
	if field == THREE:
		return total if max(counts) >= 3 else 0
	if field == FOUR:
		return total if max(counts) >= 4 else 0
	if field == FULL:
		return 25 if sorted(counts)[-2:] == [2, 3] or max(counts) == 5 else 0
	run = best = 0
	for c in counts:
		run = run + 1 if c else 0
		best = max(best, run)
	if field == SMALL:
		return 30 if best >= 4 else 0
	if field == LARGE:
		return 40 if best >= 5 else 0
	if field == FIVE:
		return 50 if max(counts) == 5 else 0
	return total


class Game:
	def __init__(self, humans=1, computers=1, level=1, rng=None):
		self.rng = rng or random.Random()
		self.humans, self.computers = humans, computers
		self.level = level
		self.players = humans + computers
		self.table = [[None] * 13 for p in range(self.players)]
		self.turn = 0
		self.dice = [1, 2, 3, 4, 5]
		self.held = [False] * 5
		self.rolls = 0                               # rolls used in this turn

	def isComputer(self, player=None):
		player = self.turn if player is None else player
		robots = getattr(self, "robots", None)        # the seats of the computers, when they are not the last ones
		return robots[player] if robots else player >= self.humans

	def roll(self):
		if self.rolls >= 3 or self.over() or (self.rolls and all(self.held)):
			return False
		self.dice = [d if self.held[i] and self.rolls else self.rng.randint(1, 6) for i, d in enumerate(self.dice)]
		self.rolls += 1
		return True

	def toggle(self, i):
		if 0 < self.rolls < 3:
			self.held[i] = not self.held[i]

	def write(self, field):
		"""Put the dice into a field and go on to the next player."""
		if not self.rolls or self.table[self.turn][field] is not None:
			return False
		self.table[self.turn][field] = points(field, self.dice)
		self.turn = (self.turn + 1) % self.players
		self.rolls = 0
		self.held = [False] * 5
		return True

	def upper(self, player):
		return sum(v or 0 for v in self.table[player][:6])

	def bonus(self, player):
		return BONUS if self.upper(player) >= BONUS_FROM else 0

	def total(self, player):
		return sum(v or 0 for v in self.table[player]) + self.bonus(player)

	def over(self):
		return all(v is not None for row in self.table for v in row)

	def ranking(self):
		return sorted(range(self.players), key=lambda p: -self.total(p))

	# ---- computer player ----------------------------------------------------------
	def worth(self, field, dice):
		"""How good it is to write these dice into a field."""
		got = points(field, list(dice))
		value = got - USUAL[field]
		if field <= SIXES:
			value += (got - 3 * (field + 1)) * 0.35      # on the way to the bonus
		return value

	def bestField(self, dice):
		free = [f for f in range(13) if self.table[self.turn][f] is None]
		if self.level == 0:                          # an easy opponent only looks at the points
			return max(free, key=lambda f: points(f, list(dice)))
		return max(free, key=lambda f: self.worth(f, dice))

	def choose(self):
		"""The computer's next step: a list of dice to hold, or a field to write."""
		if self.rolls >= 3:
			return self.bestField(self.dice)
		free = [f for f in range(13) if self.table[self.turn][f] is None]
		value = {d: max(self.worth(f, d) for f in free) for d in combinations_with_replacement(range(1, 7), 5)}
		for more in range(3 - self.rolls):
			keep = dict(value)                           # value of keeping some dice and rolling the others
			for size in range(4, -1, -1):
				for k in combinations_with_replacement(range(1, 7), size):
					keep[k] = sum(keep[tuple(sorted(k + (n,)))] for n in range(1, 7)) / 6.0
			best = {}
			for d in value:
				best[d] = max(((keep[s], len(s), s) for s in subsets(d)))
			value = {d: best[d][0] for d in best}
		target = best[tuple(sorted(self.dice))][2]
		if self.level == 0 and self.rng.random() < 0.6:       # an easy opponent only likes many equal dice
			often = max(self.dice, key=lambda n: (self.dice.count(n), n))
			target = tuple(d for d in self.dice if d == often)
		if len(target) == 5:
			return self.bestField(self.dice)
		left, held = list(target), []
		for d in self.dice:
			held.append(d in left)
			if held[-1]:
				left.remove(d)
		return held


_subsets = {}


def subsets(dice):
	"""Every different choice of dice to keep."""
	if dice not in _subsets:
		_subsets[dice] = {tuple(d for i, d in enumerate(dice) if bits >> i & 1) for bits in range(32)}
	return _subsets[dice]
