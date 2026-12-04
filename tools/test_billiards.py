#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Self-test for eight-ball: physics, rules and the computer player.
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
import billiards_engine as be  # noqa: E402


def settle(t, limit=3000):
	n = 0
	while t.moving():
		t.update(0.03)
		n += 1
		assert n < limit
		for b in t.balls:
			if not b.potted:
				assert -be.R <= b.x <= be.W + be.R and -be.R <= b.y <= be.H + be.R
	return n


def only(t, numbers):
	"""Keep just these balls on the table."""
	for b in t.balls:
		if b.n not in numbers:
			b.potted = True


# the rack: 15 balls, 8 in the middle, no overlaps
t = be.Table(random.Random(1))
assert len(t.balls) == 16 and sorted(b.n for b in t.balls) == list(range(16))
assert t.balls[5].n == 8
for a in t.balls:
	for c in t.balls:
		if a is not c:
			assert math.hypot(a.x - c.x, a.y - c.y) >= 2 * be.R - 0.01

# a straight shot: the cue ball stops, the object ball goes on (equal balls)
t = be.Table(); only(t, (0, 1))
t.cue().x, t.cue().y = 200, 225; t.ball(1).x, t.ball(1).y = 400, 225
t.shoot(0, 0.3); settle(t)
assert t.first_hit == 1 and t.ball(1).x > 430 and abs(t.cue().x - 375) < 40, (t.cue().x, t.ball(1).x)
# draw brings the cue ball back, follow takes it on
t = be.Table(); only(t, (0, 1))
t.cue().x, t.cue().y = 200, 225; t.ball(1).x, t.ball(1).y = 400, 225
t.shoot(0, 0.3, -1); settle(t); draw_x = t.cue().x
t = be.Table(); only(t, (0, 1))
t.cue().x, t.cue().y = 200, 225; t.ball(1).x, t.ball(1).y = 400, 225
t.shoot(0, 0.3, 1); settle(t); follow_x = t.cue().x
assert draw_x < 340 and follow_x > 420, (draw_x, follow_x)
# cushions bounce, balls slow down and stop
t = be.Table(); only(t, (0,))
t.cue().x, t.cue().y = 300, 200
t.shoot(90, 0.5); settle(t)
assert not t.cue().potted and "cushion" in t.events
# into a corner pocket
t = be.Table(); only(t, (0, 3))
t.cue().x, t.cue().y = 300, 300; t.ball(3).x, t.ball(3).y = 100, 100
ang = math.degrees(math.atan2(100 - 300, 100 - 300))
t.shoot(ang, 0.5); settle(t)
assert t.ball(3).potted and t.ball(3).pocket == 0 and t.potted[0] == 3
# into a middle pocket
t = be.Table(); only(t, (0, 4))
t.cue().x, t.cue().y = 450, 300; t.ball(4).x, t.ball(4).y = 450, 200
t.shoot(-90, 0.5); settle(t)
assert t.ball(4).potted and t.ball(4).pocket == 1
# aiming line
t = be.Table(); only(t, (0, 5))
t.cue().x, t.cue().y = 200, 225; t.ball(5).x, t.ball(5).y = 400, 225
x, y, hit = t.trace(0); assert hit.n == 5 and abs(x - (400 - 2 * be.R)) < 0.01
x, y, hit = t.trace(90); assert hit is None and abs(y - (be.H - be.R)) < 0.01

# ---- rules -------------------------------------------------------------------
g = be.Game(two_players=True, rng=random.Random(2))
assert g.state == g.PLACE and g.turn == 0
assert not g.place_ok(400, 200) and g.place_ok(150, 225)
g.place_cue(be.HEAD_X, be.H / 2)
g.shoot(0, 1.0)
while not g.update(0.03):
	pass
assert g.state in (g.AIM, g.PLACE) and g.after_break


def setup(g, balls, turn=0, groups=None):
	only(g.table, balls)
	g.after_break = True
	g.place_head = False
	g.turn = turn
	g.state = g.AIM
	if groups:
		g.groups = [groups, be.STRIPES if groups == be.SOLIDS else be.SOLIDS] if turn == 0 else [be.STRIPES if groups == be.SOLIDS else be.SOLIDS, groups]


def play(g, angle, power, spin=0):
	g.shoot(angle, power, spin)
	n = 0
	while not g.update(0.03):
		n += 1
		assert n < 3000


# potting decides the groups and the player goes on
g = be.Game(two_players=True)
setup(g, (0, 3, 8, 12))
c, b = g.table.cue(), g.table.ball(3)
c.x, c.y, b.x, b.y = 300, 300, 100, 100
g.table.ball(8).x, g.table.ball(8).y = 700, 300
g.table.ball(12).x, g.table.ball(12).y = 700, 100
play(g, math.degrees(math.atan2(-200, -200)), 0.5)
assert g.groups[0] == be.SOLIDS and g.groups[1] == be.STRIPES and g.turn == 0 and g.message == "again"
# hitting the other group first is a foul: ball in hand for the other player
c.x, c.y = 600, 100
play(g, 0, 0.3)
assert g.state == g.PLACE and g.turn == 1 and g.message == "foul_wrong"
# the black too early loses
g = be.Game(two_players=True)
setup(g, (0, 1, 8), groups=be.SOLIDS)
c, b8 = g.table.cue(), g.table.ball(8)
c.x, c.y, b8.x, b8.y = 300, 300, 100, 100
g.table.ball(1).x, g.table.ball(1).y = 700, 300
play(g, math.degrees(math.atan2(-200, -200)), 0.5)
assert g.state == g.OVER and g.winner == 1 and g.message == "eight_early"
# the black after clearing the group wins
g = be.Game(two_players=True)
setup(g, (0, 8), groups=be.SOLIDS)
c, b8 = g.table.cue(), g.table.ball(8)
c.x, c.y, b8.x, b8.y = 300, 300, 100, 100
play(g, math.degrees(math.atan2(-200, -200)), 0.5)
assert g.state == g.OVER and g.winner == 0 and g.wins == [1, 0]
# the cue ball in a pocket: foul, ball in hand
g = be.Game(two_players=True)
setup(g, (0, 2, 9))
c = g.table.cue(); c.x, c.y = 100, 100
g.table.ball(2).x, g.table.ball(2).y = 500, 300
g.table.ball(9).x, g.table.ball(9).y = 700, 300
play(g, 225, 0.4)
assert g.state == g.PLACE and g.turn == 1 and g.table.cue().potted and g.message in ("foul_cue", "foul_miss")
assert g.place_cue(450, 225) and g.state == g.AIM

# ---- computer player ------------------------------------------------------------
g = be.Game(level=1, rng=random.Random(3))
setup(g, (0, 1, 2, 9, 10, 8), turn=1, groups=be.SOLIDS)
pos = {0: (450, 300), 1: (200, 120), 2: (650, 330), 9: (300, 350), 10: (780, 90), 8: (450, 150)}
for n, (x, y) in pos.items():
	g.table.ball(n).x, g.table.ball(n).y = x, y
shot = g.plan_shot(0)
assert shot and shot[2] > 0
x, y, hit = g.table.trace(shot[0])
assert hit.n in (1, 2), hit.n
# whole games: computer against a random player, and against itself
wins = 0
for seed in range(6):
	rng = random.Random(seed)
	g = be.Game(level=1, rng=random.Random(seed))
	for k in range(400):
		if g.state == g.OVER:
			break
		if g.state == g.PLACE:
			if g.turn == 1:
				g.place_cue(*g.computer_place())
			else:
				for i in range(50):
					if g.place_cue(rng.uniform(20, be.HEAD_X if g.place_head else 880), rng.uniform(20, 430)):
						break
			continue
		if g.turn == 1:
			ang, power, v = g.plan_shot()
		else:
			ang, power = rng.uniform(0, 360), rng.uniform(0.2, 0.8)
		play(g, ang, power)
		on = [b for b in g.table.balls if not b.potted]
		assert len(set((round(b.x, 3), round(b.y, 3)) for b in on)) == len(on)
	assert g.state == g.OVER, (seed, k)
	wins += g.winner == 1
assert wins >= 5, wins
print("billiards engine ok, computer won", wins, "of 6")
