# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Roulette with one zero, for play money.
# Pure Python, no Enigma2 imports.
#
# A bet is a tuple of the numbers it wins with; it pays 36 / their number, less
# the stake.  SPOTS are the places on the table where a chip can lie: (x, y) in
# columns and rows, the middle of the first number (3) is (0, 0).
import random

WHEEL = (0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27, 13, 36, 11, 30, 8, 23, 10, 5, 24, 16, 33, 1, 20, 14, 31, 9, 22, 18, 29, 7, 28, 12, 35, 3, 26)
RED = frozenset((1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36))
CHIPS = (5, 10, 50, 100, 500)
START = 1000
OUTSIDE = {"low": range(1, 19), "even": range(2, 37, 2), "red": sorted(RED), "black": sorted(set(range(1, 37)) - RED), "odd": range(1, 37, 2), "high": range(19, 37)}
BET, SPIN, DONE = "bet", "spin", "done"


def number(column, row):
	return 3 * column + 3 - row


def spots():
	"""[(x, y, numbers, on a line)]"""
	found = [(-1, 1, (0,), False)]
	for c in range(12):
		for r in range(3):
			found.append((c, r, (number(c, r),), False))
			if r < 2:
				found.append((c, r + 0.5, (number(c, r + 1), number(c, r)), True))
			if c < 11:
				found.append((c + 0.5, r, (number(c, r), number(c + 1, r)), True))
				if r < 2:
					found.append((c + 0.5, r + 0.5, tuple(sorted((number(c, r), number(c, r + 1), number(c + 1, r), number(c + 1, r + 1)))), True))
		found.append((c, 2.5, tuple(range(3 * c + 1, 3 * c + 4)), True))
		if c < 11:
			found.append((c + 0.5, 2.5, tuple(range(3 * c + 1, 3 * c + 7)), True))
	for r in range(3):
		found.append((-0.5, r, (0, number(0, r)), True))
		found.append((12, r, tuple(range(3 - r, 37, 3)), False))
	found += [(-0.5, 0.5, (0, 2, 3), True), (-0.5, 1.5, (0, 1, 2), True), (-0.5, 2.5, (0, 1, 2, 3), True)]
	for k in range(3):
		found.append((1.5 + 4 * k, 3.25, tuple(range(12 * k + 1, 12 * k + 13)), False))
	for k, name in enumerate(("low", "even", "red", "black", "odd", "high")):
		found.append((0.5 + 2 * k, 4.25, tuple(OUTSIDE[name]), False))
	return found


SPOTS = spots()


class Game:
	def __init__(self, chips=START, rng=None):
		self.rng = rng or random.Random()
		self.chips = chips
		self.bets = {}                # place in SPOTS -> stake
		self.before = {}              # the bets of the last round
		self.state = BET
		self.result = None
		self.won = 0                  # paid out in the last round, with the stakes
		self.staked = 0
		self.past = []                # the last numbers, newest first
		self.rounds = 0

	def newRound(self):
		if self.state == DONE:
			self.state = BET
			self.bets = {}
			if self.chips < CHIPS[0]:
				self.chips = START

	def bet(self, spot, stake):
		"""Put chips on the table; as many as there are when it is too much."""
		self.newRound()
		stake = min(stake, self.chips)
		if self.state != BET or stake <= 0:
			return False
		self.chips -= stake
		self.bets[spot] = self.bets.get(spot, 0) + stake
		return True

	def takeBack(self, spot=None):
		"""Take the chips of one place, or all."""
		if self.state != BET:
			return False
		back = [spot] if spot in self.bets else [] if spot is not None else list(self.bets)
		for s in back:
			self.chips += self.bets.pop(s)
		return bool(back)

	def again(self):
		"""The same bets as in the last round, if there are chips for them."""
		self.newRound()
		if self.state != BET or self.bets or not self.before or sum(self.before.values()) > self.chips:
			return False
		self.bets = dict(self.before)
		self.chips -= sum(self.bets.values())
		return True

	def spin(self):
		if self.state != BET or not self.bets:
			return False
		self.result = self.rng.randrange(37)
		self.state = SPIN
		return True

	def finish(self):
		"""The ball lies still."""
		if self.state != SPIN:
			return False
		self.staked = sum(self.bets.values())
		self.won = sum(stake * 36 // len(SPOTS[s][2]) for s, stake in self.bets.items() if self.result in SPOTS[s][2])
		self.chips += self.won
		self.before = dict(self.bets)
		self.past = [self.result] + self.past[:11]
		self.rounds += 1
		self.state = DONE
		return True
