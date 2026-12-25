#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import barricade_engine as be

assert len(be.FIELDS) == 112 and be.FIELDS[be.GOAL] == (8, 0) and len(be.START) == 11
far = be.ways(set())
assert len(far) == 112 and len({far[f] for f in be.FIRST}) <= 2

# all of the throw is used, nobody turns round on the way or jumps over a barricade
g = be.Game(1, 1, rng=random.Random(1))
g.turn, g.barricades = 0, set()
g.state, g.die = be.MOVE, 1
assert g.options() == [(0, be.FIRST[0])]
g.die = 3
assert {be.FIELDS[f][0] for _m, f in g.options()} == {0, 4}
assert g.move(0, g.options()[0][1]) and g.turn == 1 and g.men[0].count(be.HOME) == 4
g = be.Game(1, 1, rng=random.Random(1))
g.turn, g.state, g.die = 0, be.MOVE, 5
lands = [f for _m, f in g.options()]
assert be.START[0] in lands or be.START[1] in lands
g.die = 6
assert not any(f in {n for b in be.START[:2] for n in be.NEAR[b] if be.FIELDS[n][1] == 11} for _m, f in g.options())

# a man that is hit starts over; a barricade is put elsewhere, but not in the lowest row
g = be.Game(1, 1, rng=random.Random(1))
g.turn, g.state, g.die = 0, be.MOVE, 1
g.men[1][2] = be.FIRST[0]
assert g.move(0, be.FIRST[0]) and g.men[1][2] == be.HOME
wall = be.START[0]
near = next(n for n in be.NEAR[wall] if be.FIELDS[n][1] == 12)
g.turn, g.state, g.die = 0, be.MOVE, 1
g.men[0][0] = near
assert g.move(0, wall) and g.state == be.PLACE and wall not in g.barricades
assert not g.put(be.FIRST[1]) and not g.put(wall) and not g.put(be.GOAL) and g.put(near) and len(g.barricades) == 11 and g.turn == 1

# the goal needs the exact throw
g = be.Game(1, 1, rng=random.Random(1))
g.barricades = set()
g.men[0][0] = be.NEAR[be.GOAL][0]
g.turn, g.state, g.die = 0, be.MOVE, 2
assert (0, be.GOAL) not in g.options()
g.die = 1
assert g.move(0, be.GOAL) and g.state == be.OVER and g.winner() == 0

wins, turns = [0, 0], 0
for seed in range(60):
	g = be.Game(0, 2 + seed % 3, 1, random.Random(seed))
	for step in range(6000):
		g.level = int(g.turn == 0)
		if g.state == be.ROLL:
			g.roll()
		elif g.state == be.PLACE:
			assert g.put(g.choosePlace())
		elif g.state == be.OVER:
			break
		elif g.options():
			assert g.move(*g.choose())
		else:
			assert g.skip()
		assert len(g.barricades) == 11 - (g.state == be.PLACE)
		men = [f for m in g.men for f in m if f != be.HOME]
		assert len(set(men)) == len(men) and not set(men) & g.barricades
	assert g.state == be.OVER, seed
	turns = max(turns, step)
	if g.players == 2:
		wins[g.winner()] += 1
assert wins[0] > wins[1], wins
print("barricade: PASS (%d : %d against easy, longest game %d steps)" % (wins[0], wins[1], turns))
