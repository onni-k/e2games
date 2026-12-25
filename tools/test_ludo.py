#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import ludo_engine as le

B = le.BASE
g = le.Game(2, 0, rng=random.Random(1))
assert g.seats == (0, 2) and g.field(1, 0) == 20
g.men[0] = [B] * 4
assert g.ready(0) and g.options(5) == [] and g.options(6) == [0, 1, 2, 3]
g.men[0] = [0, B, B, B]
assert g.options(6) == [0] and g.options(3) == [0]                 # the start must be made free
g.men[0] = [5, B, B, B]
assert g.options(6) == [1, 2, 3] and g.options(2) == [0] and not g.ready(0)
g.men[0] = [38, 41, B, B]
assert g.options(3) == [] and g.options(1) == [0, 1] and g.options(2) == [0, 1] and g.options(5) == []   # no jumping in the goal
g.men[0] = [43, B, B, B]
assert g.ready(0)
g.men[0] = [42, B, B, B]
assert not g.ready(0)
# the start: one man out, or all at home
assert le.Game(1, 3).men == [[0, B, B, B]] * 4
g0 = le.Game(1, 3, out=0)
assert g0.men == [[B] * 4] * 4 and g0.ready(0)
# three tries when nobody can move
g.men[0] = [B] * 4
for k in range(3):
	assert g.turn == 0
	assert g.roll() and not g.roll()
	g.die = 2
	g.skip()
assert g.turn == 1
# sending home, and a six goes on
g.men = [[10, B, B, B], [36, B, B, B]]
g.turn, g.die = 0, 6
g.men[0][1] = 0
assert g.field(1, 36) == 16 and g.options() == [1]
g.men[0] = [10, 2, 3, 4]
assert g.move(0) and g.men[1][0] == B and g.turn == 0 and g.die is None

wins = 0
for seed in range(200):
	g = le.Game(0, 4, 1, random.Random(seed), out=seed % 2)
	n = 0
	while g.winner() is None:
		g.level = 1 if g.turn == seed % 4 else 0
		assert g.roll()
		if g.options():
			assert g.move(g.choose())
		else:
			g.skip()
		n += 1
		on = [g.field(p, s) for p in range(4) for s in g.men[p] if 0 <= s < 40]
		assert len(on) == len(set(on)) and n < 5000
		for p in range(4):
			goal = [s for s in g.men[p] if s >= 0]
			assert len(goal) == len(set(goal)) and max(goal + [0]) < le.HOME
	wins += g.winner() == seed % 4
assert wins > 70, wins
print("ludo engine ok, the better player won", wins, "of 200 against three others")
