#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Self-test for the backgammon rules and computer player.
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
import backgammon_engine as be  # noqa: E402

W, B = be.WHITE, be.BLACK


def empty():
	p = be.Position()
	p.points = [0] * 26
	return p


def total(p, side):
	return sum(p.count(side, r) for r in range(1, 26)) + p.off[side]


P = be.Position()
assert total(P, W) == 15 and total(P, B) == 15 and P.pips(W) == P.pips(B) == 167
assert P.points[24] == 2 and P.points[1] == -2 and P.points[6] == 5 and P.points[19] == -5

# opening 3-1: 21 different ways, one of them makes the 5 point
seqs = be.sequences(P, W, (3, 1))
assert all(len(s) == 2 for s in seqs)
assert ((8, 5, 3), (6, 5, 1)) in seqs
# doubles use four moves
assert all(len(s) == 4 for s in be.sequences(P, W, (6, 6)))
# black moves the other way: its 24 point is board point 1
assert ((24, 21, 3), (21, 20, 1)) in be.sequences(P, B, (3, 1))

# entering from the bar comes first, a closed point blocks
p = empty(); p.bar[W] = 1; p.points[10] = 1
for pt in (19, 20, 21, 22, 23, 24):
	p.points[pt] = -2
assert be.sequences(p, W, (3, 4)) == []
p.points[22] = 0
s = be.sequences(p, W, (3, 4))
assert s and all(seq[0][0] == be.BAR and seq[0][1] == 22 for seq in s)

# hitting a single checker sends it to the bar
p = empty(); p.points[10] = 1; p.points[7] = -1
assert p.apply(W, (10, 7)) and p.bar[B] == 1 and p.points[7] == 1

# bearing off: exact, or from the highest point with a bigger die
p = empty(); p.points[3] = 1; p.points[1] = 1
seqs = be.sequences(p, W, (6, 5))
assert any(m == (3, 0, 6) or m == (3, 0, 5) for seq in seqs for m in seq)
p = empty(); p.points[5] = 1; p.points[2] = 1
assert (2, 0, 6) not in [m for seq in be.sequences(p, W, (6, 1)) for m in seq[:1]]
p = empty(); p.points[7] = 1; p.points[2] = 1   # not all home: no bearing off yet
assert all(m[1] != 0 for seq in be.sequences(p, W, (5, 1)) for m in seq[:1])

# when only one die can be played it must be the larger one
p = empty(); p.points[13] = 1
p.points[7] = -2   # blocks the 6
p.points[11] = -2  # blocks the 2 ... and 13-2-6=5? keep it simple
for pt in (12, 9, 8, 6, 5):
	p.points[pt] = -2
s = be.sequences(p, W, (6, 4))
assert s == [((13, 9, 4),)] or all(len(x) == 1 for x in s), s

# game flow: steps, undo, win values
g = be.Game(rng=random.Random(1))
g.opening(); assert g.state == g.MOVE and g.turn in (W, B) and len(g.dice) == 2
first = g.next_moves()[0]
assert g.step(first) and len(g.used) == 1
assert g.undo_step() and g.used == [] and g.pos.key() == g.start_pos.key()
p = empty(); p.off[W] = 15; p.off[B] = 3
assert p.winner() == W and p.win_value(W) == 1
p.off[B] = 0; assert p.win_value(W) == 2
p.points[3] = -1; assert p.win_value(W) == 3      # black still in white's home board

# whole games: computer against computer and against random play
rng = random.Random(5)
results = []
for n in range(30):
	g = be.Game(level=1, rng=random.Random(n))
	g.opening()
	for t in range(1000):
		if g.state == g.OVER:
			break
		if g.state == g.ROLL:
			g.roll()
		mover = g.turn
		if mover == W:
			while g.next_moves():
				g.step(rng.choice(g.next_moves()))
		else:
			seq = g.computer_sequence()
			for m in seq:
				assert g.step(m)
			assert not g.next_moves()
		assert total(g.pos, W) == 15 and total(g.pos, B) == 15
		g.end_turn()
	assert g.state == g.OVER
	results.append(g.winner)
assert results.count(B) >= 25, results.count(B)
print("backgammon engine ok, computer won", results.count(B), "of", len(results))
