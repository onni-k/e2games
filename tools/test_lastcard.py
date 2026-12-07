#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Self-test for Last Card.
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
import lastcard_engine as le  # noqa: E402

D = le.deck()
assert len(D) == 108 and D.count(("w", "wild")) == 4 and D.count(("r", "0")) == 1 and D.count(("b", "7")) == 2


def total(g):
	return len(g.pile) + len(g.discard) + sum(len(h) for h in g.hands)


def setup(g, top, colour=None, hands=None, turn=0):
	g.discard = [top]
	g.colour = colour or top[0]
	if hands:
		for p, h in enumerate(hands):
			g.hands[p] = list(h)
	g.turn = turn
	g.direction = 1
	g.drawn = None
	g.state = g.PLAY


g = le.Game(players=4, rng=random.Random(1))
assert all(len(h) == 7 or len(h) == 9 for h in g.hands) and total(g) == 108 and g.top()[0] != "w"

# matching colour or symbol
setup(g, ("r", "5"), hands=[[("r", "1"), ("b", "5"), ("g", "7"), ("w", "wild")]])
assert g.options() == [0, 1, 3]
# wild draw four only without the colour in hand
setup(g, ("r", "5"), hands=[[("r", "1"), ("w", "wild4")]])
assert g.options() == [0]
setup(g, ("r", "5"), hands=[[("g", "1"), ("w", "wild4")]])
assert g.options() == [1]

# skip, reverse, draw two
setup(g, ("r", "5"), hands=[[("r", "skip"), ("r", "1")], [("b", "1")] * 3, [("b", "1")] * 3, [("b", "1")] * 3])
assert g.play(0) and g.turn == 2
setup(g, ("r", "5"), hands=[[("r", "rev"), ("r", "1")], [("b", "1")] * 3, [("b", "1")] * 3, [("b", "1")] * 3])
assert g.play(0) and g.turn == 3 and g.direction == -1
setup(g, ("r", "5"), hands=[[("r", "draw2"), ("r", "1")], [("b", "1")] * 3, [("b", "1")] * 3, [("b", "1")] * 3])
assert g.play(0) and g.turn == 2 and len(g.hands[1]) == 5
# wild: choose the colour, then the next player
setup(g, ("r", "5"), hands=[[("w", "wild4"), ("g", "1")], [("b", "1")] * 3, [("b", "1")] * 3, [("b", "1")] * 3])
assert g.play(0) and g.state == g.COLOUR and g.turn == 0
g.choose_colour("y"); assert g.colour == "y" and g.turn == 2 and len(g.hands[1]) == 7
# drawing: a playable card may be played or kept
setup(g, ("r", "5"), hands=[[("b", "1")], [("b", "1")] * 3, [("b", "1")] * 3, [("b", "1")] * 3])
g.pile.append(("r", "9"))
assert g.draw() and g.options() == [1]
assert not g.play(0)
g.pass_turn(); assert g.turn == 1 and len(g.hands[0]) == 2
setup(g, ("r", "5"), hands=[[("b", "1")], [("b", "1")] * 3, [("b", "1")] * 3, [("b", "1")] * 3])
g.pile.append(("g", "8"))
assert not g.draw() and g.turn == 1
# two players: reverse works like skip
g2 = le.Game(players=2, rng=random.Random(2))
setup(g2, ("r", "5"), hands=[[("r", "rev"), ("r", "1")], [("b", "1")] * 3])
assert g2.play(0) and g2.turn == 0
# going out scores the cards left in the other hands
setup(g, ("r", "5"), hands=[[("r", "1")], [("b", "skip"), ("w", "wild")], [("g", "3")], [("y", "9")]])
assert g.play(0) and g.state == g.ROUND_OVER and g.winner == 0 and g.round_points == 20 + 50 + 3 + 9

# whole matches between computer players never break the rules
for seed in range(12):
	g = le.Game(players=2 + seed % 3, level=seed % 2, rng=random.Random(seed))
	rounds = 0
	for step in range(20000):
		if g.state == g.MATCH_OVER:
			break
		if g.state == g.ROUND_OVER:
			rounds += 1
			g.new_round()
			continue
		before = total(g)
		top = g.top()
		colour_before = g.colour
		g.computer_turn()
		if g.state == g.COLOUR:
			g.choose_colour(g.best_colour(g.hands[g.turn]))
		assert total(g) == 108 == before
		new = g.top()
		if len(g.discard) > 1 and g.discard[-2] is top and new is not top:
			assert new[0] == "w" or new[0] == colour_before or new[1] == top[1], (top, colour_before, new)
	assert g.state == g.MATCH_OVER and max(g.scores) >= le.TARGET, (seed, g.scores)
print("last card engine ok")
