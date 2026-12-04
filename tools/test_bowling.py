#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Self-test for bowling: scoring and the lane physics.
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
import bowling_engine as be  # noqa: E402

# ---- scoring -------------------------------------------------------------------
assert be.scores([10] * 12)[-1] == 300
assert be.scores([9, 0] * 10)[-1] == 90
assert be.scores([5, 5] * 10 + [5])[-1] == 150
assert be.scores([10, 7, 3, 9, 0, 10, 0, 8, 8, 2, 0, 6, 10, 10, 10, 8, 1]) == [20, 39, 48, 66, 74, 84, 90, 120, 148, 167]
assert be.scores([10, 3]) == [None, None]    # a strike waits for two more balls
assert be.scores([10, 3, 4]) == [17, 24]
assert be.scores([7, 3]) == [None]
assert be.marks([10, 7, 3, 0, 5]) == [["", "X"], ["7", "/"], ["-", "5"]]
assert be.marks([0] * 18 + [10, 7, 3]) [-1] == ["X", "7", "/"]
assert be.marks([0] * 18 + [10, 10, 10])[-1] == ["X", "X", "X"]
assert be.marks([0] * 18 + [6, 4, 10])[-1] == ["6", "/", "X"]

# game flow: frames, the tenth frame's extra balls
G = be.Game(rng=random.Random(1))
for i in range(12):
	assert G.state == G.AIM
	G.throw(0.08, 0, 0, 0.8)
	G.lane.done = True
	G.lane.pins = [be.Pin(k) for k in range(10)]
	for p in G.lane.pins:
		p.standing = False
	G.finish_roll()
assert G.state == G.OVER and G.total() == 300 and len(G.rolls) == 12 and G.new_highscore
G = be.Game(rng=random.Random(1))


def roll(G, n):
	"""Pretend a roll knocks down n of the standing pins."""
	G.throw(0, 0, 0, 0.5)
	G.lane.done = True
	for i in G.before[:n]:
		G.lane.pins[i].standing = False
	G.finish_roll()


for i in range(9):
	roll(G, 3); roll(G, 4)
assert G.frame == 9 and G.state == G.AIM
roll(G, 3); roll(G, 4); assert G.state == G.OVER and G.total() == 70
G = be.Game()
for i in range(18):
	roll(G, 0)
roll(G, 4); roll(G, 6); assert G.state == G.AIM and len(G.standing) == 10
roll(G, 5); assert G.state == G.OVER and G.total() == 15
G = be.Game()
for i in range(18):
	roll(G, 0)
roll(G, 10); assert len(G.standing) == 10
roll(G, 7); assert len(G.standing) == 3
roll(G, 3); assert G.state == G.OVER and G.total() == 20

# ---- physics ------------------------------------------------------------------
assert len(be.PIN_SPOTS) == 10 and be.PIN_SPOTS[0] == (0.0, be.HEAD_PIN)


def throw(x, angle=0, spin=0, power=0.8, seed=0, standing=None):
	L = be.Lane(standing, rng=random.Random(seed))
	L.throw(x, angle, spin, power)
	t = 0
	while not L.done:
		L.update(0.03)
		t += 1
		assert t < 1000
		for p in L.pins:
			if not p.gone:
				assert abs(p.x) <= be.LANE_HALF + 0.2 and p.y <= be.PIT_END + 0.5
	return L


# a gutter ball knocks nothing down
L = throw(0.5, angle=2.0)
assert L.gutter and L.knocked(range(10)) == 0
# hitting the pocket knocks down more than hitting the edge
pocket = sum(throw(0.08, seed=s).knocked(range(10)) for s in range(20)) / 20.0
edge = sum(throw(0.3, seed=s).knocked(range(10)) for s in range(20)) / 20.0
strikes = sum(throw(0.08, seed=s).knocked(range(10)) == 10 for s in range(20))
assert pocket > 8.5 and edge < pocket - 1.0 and 3 <= strikes <= 18, (pocket, edge, strikes)
# spin hooks the ball after the oiled part of the lane
L = be.Lane(standing=[])
L.throw(0.3, 0, -3, 0.7)
while L.ball["y"] < be.OIL_END:
	L.update(0.02)
x_oil = L.ball["x"]
while L.ball["y"] < be.HEAD_PIN:
	L.update(0.02)
assert abs(x_oil - 0.3) < 0.02 and L.ball["x"] < x_oil - 0.1
# a spare: only the pins still standing are there
L = throw(-0.15, standing=[3, 6])
assert all(L.pins[i].gone for i in (0, 1, 2, 4, 5, 7, 8, 9))
# angles and power are limited
L = be.Lane(); L.throw(9, 30, 0, 5)
assert abs(L.ball["x"]) < be.LANE_HALF and math.hypot(L.ball["vx"], L.ball["vy"]) <= be.MAX_SPEED + 1e-9
print("bowling engine ok, pocket %.1f edge %.1f strikes %d/20" % (pocket, edge, strikes))
