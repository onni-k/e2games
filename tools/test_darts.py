#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Tests the darts engine: both boards, 501 / 301 with and without double out,
# around the clock, the cottage rounds, the hand and the computer.
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import darts_engine as de

# ---- the darts board ----------------------------------------------------------------
assert de.dartsScore(0, 0) == (50, 2, 25) and de.dartsScore(0, -10) == (25, 1, 25)
assert de.dartsScore(0, -103) == (60, 3, 20)                 # treble 20 straight up
assert de.dartsScore(0, -166) == (40, 2, 20) and de.dartsScore(0, -175) == (0, 0, 0)
assert de.dartsScore(0, 130) == (3, 1, 3)                    # 3 at the bottom
assert de.dartsScore(-103, 0) == (33, 3, 11) and de.dartsScore(103, 0) == (18, 3, 6)
for number in range(1, 21):                                  # the middle of every field is that field
	for mult in (1, 2, 3):
		x, y = de.target(number, mult)
		assert de.dartsScore(x, y) == (number * mult, mult, number), (number, mult)
	x, y = de.target(number, 1, inner=True)
	assert de.dartsScore(x, y) == (number, 1, number)
assert de.segmentName(60, 3, 20) == "T20" and de.segmentName(50, 2, 25) == "BULL" and de.segmentName(0, 0, 0) == "0"

# ---- the cottage board --------------------------------------------------------------
assert de.cottageScore(0, 0) == 10 and de.cottageScore(0, 19.9) == 10 and de.cottageScore(25, 0) == 9
assert de.cottageScore(0, 199) == 1 and de.cottageScore(150, 150) == 0
assert [de.cottageScore(i * 20 + 10, 0) for i in range(11)] == [10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0]


def play(g, spots):
	"""Throws at the given places (the luck taken out)."""
	out = []
	for x, y in spots:
		assert g.state == de.AIM
		out.append(g.land(x, y))
		if g.state == de.TURN_OVER:
			g.nextTurn()
	return out


# ---- 501 ------------------------------------------------------------------------------
g = de.Game(mode=1, players=2, rng=random.Random(1))
assert g.kind == de.X01 and [p.score for p in g.players] == [501, 501]
t20 = de.target(20, 3)
play(g, [t20, t20, t20])
assert g.players[0].score == 321 and g.turn == 1 and g.round == 1
play(g, [(0, 0)] * 3)
assert g.players[1].score == 351 and g.turn == 0 and g.round == 2
# a bust takes the turn back; double out
g.players[0].score = g.turnStart = 40
play(g, [de.target(20, 3)])
assert g.players[0].score == 40 and g.turn == 1                 # too much: bust, the next player
g = de.Game(mode=1, players=2, rng=random.Random(2))
g.players[0].score = g.turnStart = 40
play(g, [de.target(20)])                                         # 20 left
play(g, [de.target(20)])                                         # 0 with a single: bust under double out
assert g.players[0].score == 40 and g.turn == 1
g = de.Game(mode=1, players=2, rng=random.Random(3))
g.players[0].score = g.turnStart = 40
assert g.checkout() == ("D20",)
g.land(*de.target(20, 2))
assert g.winner == 0 and g.state == de.TURN_OVER
g.nextTurn()
assert g.state == de.OVER
g = de.Game(mode=1, players=2, doubleOut=False, rng=random.Random(4))
g.players[0].score = g.turnStart = 20
play(g, [de.target(20)])
assert g.winner == 0
g = de.Game(mode=1, players=2, rng=random.Random(4))
g.players[0].score = g.turnStart = 21
play(g, [de.target(20)])                                         # 1 left under double out: bust
assert g.players[0].score == 21
# finishing ways
assert de.finish(170) == ("T20", "T20", "BULL") and de.finish(169) == () and de.finish(2) == ("D1",)
assert de.finish(3, 1) == () and len(de.finish(3, 1, False)) == 1 and de.finish(181) == ()
for left in range(2, 171):
	way = de.finish(left)
	if way:
		points = {label: p for p, label, _m in de.fields()}
		assert sum(points[label] for label in way) == left and (way[-1].startswith("D") or way[-1] == "BULL"), (left, way)
assert de.Game(mode=2).players[0].score == 301

# ---- around the clock -------------------------------------------------------------------
g = de.Game(mode=3, players=2, rng=random.Random(5))
assert g.kind == de.CLOCK and g.players[0].score == 1
play(g, [de.target(1), de.target(2, 3), de.target(5)])
assert g.players[0].score == 3                                   # 5 is not 3
g.players[1].score = 21
g.turnStart = 21
play(g, [de.target(25, 1)])                                      # the bull at the end, either ring
assert g.winner == 1

# ---- the cottage board ------------------------------------------------------------------
g = de.Game(mode=0, rounds=0, players=1, rng=random.Random(6))
assert g.kind == de.COTTAGE and g.rounds == 5 and g.players[1].computer and not g.players[0].computer
for r in range(5):
	assert g.round == r + 1
	play(g, [(0, 0)] * 3)                                         # 30 for the person
	play(g, [(0, 45)] * 3)                                        # 24 for the computer
assert g.state == de.OVER and g.winner == 0 and [p.score for p in g.players] == [150, 120]
g = de.Game(mode=0, rounds=2, players=2, rng=random.Random(7))
assert g.rounds == 3
for r in range(3):
	play(g, [(0, 0)] * 3 + [(0, 0)] * 3)
assert g.winner == -1                                            # the same points: a draw

# ---- the hand ---------------------------------------------------------------------------
g = de.Game(mode=1, rng=random.Random(8))
g.update(0.5, 1, 0)
assert g.aimX > 40 and g.calm == 0
far = []
for _i in range(100):
	g.time += 0.05
	far.append(math.hypot(*g.wobble()))
far = max(far)
calm = []
for _i in range(200):
	g.update(0.03)
	calm.append(math.hypot(*g.wobble()))
assert max(calm[-60:]) <= de.WOBBLE_LEAST * 1.42 < far <= de.WOBBLE_MOST * 1.42
for _i in range(500):
	g.update(0.2, 1, 1)
assert g.aimX == g.aimY == de.AIM_LIMIT
x, y, _p, _l = g.throw()
assert math.hypot(x - g.pointer()[0], y - g.pointer()[1]) < 40

# ---- the computer -----------------------------------------------------------------------
for level, least in ((0, 14000), (2, 21000)):
	rng = random.Random(10 + level)
	total = 0
	for _game in range(40):
		g = de.Game(mode=1, players=2, level=level, rng=rng)
		g.players[0].computer = True
		for _dart in range(400):
			if g.state == de.OVER:
				break
			if g.state == de.TURN_OVER:
				g.nextTurn()
				continue
			total += g.computerThrow()[2]
		assert g.state == de.OVER, "a computer game of 501 ends"
	assert total > 0
# a better computer finishes 501 in fewer darts
darts = []
for level in (0, 2):
	rng = random.Random(20)
	count = 0
	for _game in range(30):
		g = de.Game(mode=1, players=2, level=level, rng=rng)
		g.players[0].computer = True
		while g.state != de.OVER:
			if g.state == de.TURN_OVER:
				g.nextTurn()
			else:
				g.computerThrow()
				count += 1
	darts.append(count)
assert darts[1] < darts[0], darts
for kind in (0, 3):
	g = de.Game(mode=kind, players=1, level=1, rng=random.Random(30))
	g.players[0].computer = True
	for _i in range(2000):
		if g.state == de.OVER:
			break
		if g.state == de.TURN_OVER:
			g.nextTurn()
		else:
			g.computerThrow()
	assert g.state == de.OVER, kind
print("darts engine ok, darts per game of 501: easy %d, hard %d" % tuple(d // 30 for d in darts))
