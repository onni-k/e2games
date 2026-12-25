#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
from collections import Counter

import roulette_engine as ro

assert sorted(ro.WHEEL) == list(range(37)) and len(ro.RED) == 18
kinds = Counter(len(s[2]) for s in ro.SPOTS)
assert kinds == {1: 37, 2: 60, 3: 14, 4: 23, 6: 11, 12: 6, 18: 6}, kinds
assert len({s[2] for s in ro.SPOTS}) == len(ro.SPOTS) and len({s[:2] for s in ro.SPOTS}) == len(ro.SPOTS)
for x, y, numbers, _line in ro.SPOTS:
	assert len(set(numbers)) == len(numbers) and all(0 <= n <= 36 for n in numbers)
	if len(numbers) == 2 and 0 not in numbers:
		assert numbers[1] - numbers[0] in (1, 3)


class Fixed:
	def __init__(self, n):
		self.n = n

	def randrange(self, _end):
		return self.n


# every bet loses one part in 37 in the long run
for i, spot in enumerate(ro.SPOTS):
	paid = 0
	for n in range(37):
		g = ro.Game(rng=Fixed(n))
		assert g.bet(i, 36) and g.spin() and not g.bet(i, 5) and g.finish()
		assert g.chips == 1000 - 36 + g.won and g.won in (0, 36 * 36 // len(spot[2]))
		paid += g.won
	assert paid == 36 * 36, spot

g = ro.Game(rng=Fixed(0))
assert not g.spin() and g.bet(3, 100) and g.bet(3, 50) and g.bets == {3: 150} and g.takeBack(3) and g.chips == 1000 and not g.takeBack(3)
assert g.bet(5, 400) and g.spin() and g.finish() and g.chips == 600 and g.again() and g.chips == 200 and g.spin() and g.finish()
assert not g.again() and g.bet(5, 500) and g.bets == {5: 200} and g.chips == 0                # no more than there is
g.spin()
g.finish()
assert g.chips == 0 and g.bet(5, 10) and g.chips == 990 and g.past[0] == 0                       # new chips
print("roulette: PASS (%d places)" % len(ro.SPOTS))
