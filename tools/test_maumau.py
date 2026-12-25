#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import maumau_engine as me


def table(*hands, **more):
	"""A game with given hands and top card."""
	g = me.Game(len(hands), rng=random.Random(1))
	g.hands = [list(h) for h in hands]
	g.discard = [more["top"]]
	g.suit = more["top"][1]
	used = set(g.discard) | {c for h in hands for c in h}
	g.pile = [(r, s) for r in me.RANKS for s in range(4) if (r, s) not in used]
	g.turn = 0
	return g


# suit, rank, jack
g = table([(9, 1), (10, 0), (11, 2), (13, 3)], [(8, 0)], [(7, 0)], top=(9, 0))
assert sorted(g.options()) == [(9, 1), (10, 0), (11, 2)]
assert not g.play((13, 3)) and g.play((11, 2)) and g.state == me.SUIT and g.turn == 0
assert g.choose(0) and g.turn == 1 and g.suit == 0 and g.options() == [(8, 0)]
# no jack on a jack
g = table([(11, 1), (9, 0)], [(8, 0)], top=(11, 0))
assert g.options() == [(9, 0)]

# sevens add up, and only a seven saves
g = table([(7, 0), (9, 1)], [(7, 1), (9, 2)], [(9, 0), (13, 1)], top=(9, 0))
assert g.play((7, 0)) and g.owed == 2 and g.options() == [(7, 1)] and g.play((7, 1)) and g.owed == 4 and g.options() == []
assert g.draw() and len(g.hands[2]) == 6 and g.owed == 0 and g.turn == 0

# an eight passes over the next; with two players the same one goes on
g = table([(8, 0), (9, 1)], [(9, 2)], [(9, 3)], top=(9, 0))
assert g.play((8, 0)) and g.turn == 2
g = table([(8, 0), (9, 1)], [(9, 2)], top=(9, 0))
assert g.play((8, 0)) and g.turn == 0

# the card just drawn may be played or kept
g = table([(13, 1)], [(9, 2)], top=(9, 0))
g.pile.append((10, 0))
assert g.draw() and g.turn == 0 and g.options() == [(10, 0)] and not g.draw() and g.keep() and g.turn == 1

# "Mau" must be said before or right after the last card but one
def two(**more):
	g = table([(9, 1), (13, 1)], [(9, 2), (12, 2)], top=(9, 0), **more)
	g.call = True
	return g


g = two()
assert g.play((9, 1)) and g.silent and g.computerStep() and g.last == (0, "silent", 2) and len(g.hands[0]) == 3 and g.turn == 1
assert g.computerStep() and not g.silent
g = two()
assert g.say() and not g.say() and g.play((9, 1)) and not g.silent
g = two()
assert g.play((9, 1)) and g.say() and not g.say() and g.computerStep() and len(g.hands[0]) == 1
g = two()
assert g.say() and g.draw() and not g.said                        # drawing: it must be said again
g = two()
g.call = False
assert not g.say() and g.play((9, 1)) and not g.silent
g = table([(9, 1), (13, 1), (12, 1)], [(9, 2)], top=(9, 0))
g.call = True
assert not g.say()                                                # too early
g = table([(8, 0), (9, 0)], [(9, 2)], top=(9, 0))                 # an eight with two players: my turn again
g.call = True
assert g.play((8, 0)) and g.turn == 0 and g.play((9, 0)) and g.last == (0, "silent", 2) and g.state == me.PLAY and len(g.hands[0]) == 3

# points: a jack as the last card counts double
g = table([(11, 1)], [(1, 2), (13, 0), (11, 3)], top=(9, 0))
assert g.play((11, 1)) and g.winner == 0 and g.points == 2 * (11 + 10 + 20) and g.state == me.ROUND_OVER

wins = [0, 0]
for seed in range(400):
	g = me.Game(2 + seed % 3, 1, 5, 200, random.Random(seed))
	for step in range(20000):
		assert sum(len(h) for h in g.hands) + len(g.pile) + len(g.discard) == 32
		if g.state == me.MATCH_OVER:
			break
		if g.state == me.ROUND_OVER:
			g.deal()
		else:
			g.level = int(g.turn == 0)                        # the normal one against easy ones
			g.computerStep()
	assert g.state == me.MATCH_OVER and max(g.scores) >= 200
	if g.players == 2:
		wins[g.winner] += 1
assert wins[0] > wins[1], wins
print("maumau: PASS (%d : %d against easy)" % tuple(wins))
