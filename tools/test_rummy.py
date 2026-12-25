#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
from collections import Counter

import rummy_engine as ru

J = ru.JOKER


def points(*cards):
	meld = ru.makeMeld(list(cards))
	return ru.meldValue(meld) if meld else None


assert points((5, 0), (5, 1), (5, 2)) == 15 and points((5, 0), (5, 0), (5, 2)) is None and points((13, 0), (13, 1), J) == 30
assert points((1, 0), (2, 0), (3, 0)) == 6 and points((12, 0), (13, 0), (1, 0)) == 31 and points((13, 0), (1, 0), (2, 0)) is None
assert points((4, 1), J, (6, 1)) == 15 and points((4, 1), J, J) is None and points((4, 1), (5, 2), (6, 1)) is None
assert points((4, 1), J, J, (7, 1), (8, 1)) is None                  # two jokers side by side
run = ru.makeMeld([(4, 1), J, (6, 1)])
assert ru.swapped(run, (5, 1)) and not ru.swapped(run, (5, 2)) and ru.added(run, (7, 1)) and ru.added(run, (3, 1)) and not ru.added(run, (8, 1))
three = ru.makeMeld([(9, 0), (9, 1), J])
assert ru.swapped(three, (9, 2)) is None and ru.added(three, (9, 3)) and ru.added(three, (9, 0)) is None


def table(hand, stock=((2, 0), (2, 1), (2, 2)), open_=(3, 3), players=2):
	g = ru.Game(players, rng=random.Random(1))
	g.turn, g.hands[0], g.stock, g.discard = 0, list(hand), list(stock), [open_]
	return g


# the first time 40 points; what was laid down can be taken back
kings, fives = [(13, 0), (13, 1), (13, 2)], [(5, 0), (5, 1), (5, 2)]
g = table(kings + fives + [(8, 0), (7, 1)])
assert not g.lay(kings) and g.draw() and g.lay(kings) and g.problem() == "first" and not g.drop((8, 0)) and g.takeBack() and len(g.hands[0]) == 9
assert g.lay(kings) and g.lay(fives) and g.points == 45 and g.problem() is None and g.drop((8, 0)) and g.opened[0] and g.turn == 1

# the open card has to be used at once
g = table(kings + fives + [(8, 0), (7, 1)], open_=(13, 3))
assert g.draw(True) and g.problem() == "taken" and not g.drop((8, 0)) and g.takeBack() and g.discard == [(13, 3)] and g.state == ru.DRAW
assert g.draw(True) and g.lay(kings + [(13, 3)]) and g.problem() is None and g.drop((8, 0))

# a joker from the table has to be laid down again
g = table([(5, 1), (8, 2), (9, 2), (12, 3), (2, 3)])
g.opened = [True, True]
g.table = [ru.makeMeld([(4, 1), J, (6, 1)])]
assert g.draw() and g.add((5, 1), 0) and g.problem() == "joker" and g.lay([(8, 2), (9, 2), J]) and g.problem() is None and g.drop((2, 3))

# all at once: double, and no 40 points needed
g = table([(2, 0), (3, 0), (4, 0), (5, 1)], open_=(3, 3))
g.hands[1] = [(13, 0), J]
assert g.draw() and g.hands[0][-1] == (2, 2)
g.hands[0].remove((2, 2))
assert g.lay([(2, 0), (3, 0), (4, 0)]) and g.problem() is None and g.drop((5, 1))
assert g.double and g.winner == 0 and g.lost == [0, 60] and g.state == ru.DONE

# the stock runs out for the second time: nobody wins
g = table([(2, 0), (9, 1)], stock=[(4, 0)])
g.shuffled = True
assert g.draw() and g.drop((9, 1)) and g.winner is None and g.state == ru.DONE and g.lost[0] == 2 + 4

wins, table_, melds = [0, 0], 0, 0
for seed in range(24):
	g = ru.Game(2 + seed % 3, 1, 200, random.Random(seed))
	for step in range(30000):
		if g.state == ru.OVER:
			break
		if g.state == ru.DONE:
			g.deal()
			continue
		g.level = int(g.turn == 0)
		assert g.computerStep()
		if g.state in (ru.DRAW, ru.PLAY):
			pack = Counter(c for h in g.hands for c in h) + Counter(g.stock) + Counter(g.discard) + Counter(c[0] for m in g.table for c in m)
			assert sum(pack.values()) == 110 and pack[J] == 6 and max(n for c, n in pack.items() if c != J) == 2
			assert max(len(h) for h in g.hands) <= 24
			table_, melds = max(table_, sum(map(len, g.table))), max(melds, len(g.table))
	assert g.state == ru.OVER
	if g.players == 2:
		wins[g.leader()] += 1
assert table_ <= 100, table_
print("rummy: PASS (%d : %d against easy, at most %d cards in %d melds)" % (wins[0], wins[1], table_, melds))
