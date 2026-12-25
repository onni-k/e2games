#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
from collections import Counter

import spider_engine as sp


def cards(g):
	return sum(len(c) for c in g.columns) + len(g.stock) + 13 * len(g.done)


g = sp.Game(4, random.Random(1))
pack = Counter([c[0] for column in g.columns for c in column] + g.stock)
assert len(pack) == 52 and set(pack.values()) == {2} and [len(c) for c in g.columns] == [6] * 4 + [5] * 6 and len(g.stock) == 50

# moving: one higher, any suit; together only in one suit
g.columns = [[[(9, 0), True], [(8, 0), True], [(7, 1), True]], [[(10, 2), True]], [[(8, 3), True]], []] + [[[(1, 0), True]] for i in range(6)]
assert g.first(0) == 2 and not g.move(0, 1, 1) and not g.move(0, 2, 1) and g.move(0, 2, 2) and g.move(0, 0, 1) and not g.columns[0]
assert not g.deal() and g.stock                                   # an empty column
assert g.undo() and g.undo() and len(g.columns[0]) == 3 and g.score == 500 - 4

# a whole suit goes, and the card below is turned up
g.columns[4] = [[(5, 1), False]] + [[(r, 2), True] for r in range(13, 1, -1)]
g.columns[5] = [[(1, 2), True]]
score = g.score
assert g.move(5, 0, 4) and g.done == [2] and g.columns[4] == [[(5, 1), True]] and g.score == score + 99

won = 0
for seed in range(60):
	g = sp.Game(1, random.Random(seed))
	seen = 0
	for step in range(600):
		found = g.hint()
		if found and seen < 60:
			before = sum(1 for column in g.columns for c in column if not c[1]), len(g.done), len(g.stock)
			assert g.move(*found)
			seen = 0 if (sum(1 for column in g.columns for c in column if not c[1]), len(g.done), len(g.stock)) != before else seen + 1
		elif g.deal():
			seen = 0
		else:
			break
		assert cards(g) == 104
	won += g.won()
	while g.undo():
		assert cards(g) == 104
assert won >= 10, won
print("spider: PASS (only following the tips wins %d of 60)" % won)
