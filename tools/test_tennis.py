#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import tennis_engine as te


def fresh(**ball):
	g = te.Game(1, 11, random.Random(3))
	g.start()
	g.__dict__.update(ball)
	return g


# nothing moves before the start
g = te.Game(1, 11, random.Random(1))
before = g.x, g.y
g.update(0.05, 1)
assert (g.x, g.y) == before and g.bats[0] == te.H / 2.0
assert g.start() and not g.start()

# the middle of the bat sends the ball straight back, its ends send it aside, and it gets faster
for off, way in ((0, 0), (50, 1), (-50, -1)):
	g = fresh(x=70.0, y=300.0 + off, dx=-1.0, dy=0.0)
	g.bats[0] = 300.0
	speed = g.speed
	for k in range(4):
		g.update(0.02)
	assert g.dx > 0 and (g.dy > 0) - (g.dy < 0) == way and g.speed > speed and g.rally == 1, off

# past the bat: a point for the computer, a pause, then the ball goes to the player again
g = fresh(x=70.0, y=600.0, dx=-1.0, dy=0.0)
g.bats[0] = 100.0
for k in range(20):
	g.update(0.02)
assert g.score == [0, 1] and g.state == te.POINT
for k in range(int(te.WAIT / 0.02) + 2):
	g.update(0.02)
assert g.state == te.PLAY and g.dx < 0

# the bats stay on the field
for way in (-1, 1):
	g = fresh()
	for k in range(200):
		g.moveBat(0, way * 20)
	assert te.BAT_H / 2.0 <= g.bats[0] <= te.H - te.BAT_H / 2.0

# the computer knows where the ball arrives, also after bounces
rng = random.Random(5)
for k in range(300):
	g = te.Game(2, 11, rng)
	g.start()
	g.serve(te.COMPUTER)
	g.dx, g.dy = 0.6, rng.choice((-0.8, 0.8))
	goal = g.arrival()
	while g.x < te.W - te.BAT_X - te.BALL_R - 5:
		g.fly(4)
		if g.dx < 0:
			break
	else:
		assert abs(g.y - goal) < 12, (g.y, goal)


def match(level, seed, skill, dt=0.02):
	"""A player who sees the ball late, reckons where it is by now, a little wrong, and
	holds the arrow keys; the remote reports every press as 0.23 seconds or more."""
	rng = random.Random(seed)
	g = te.Game(level, 11, rng)
	g.start()
	seen, off, n, rally, key, until = [], 0.0, 0, -1, 0, 0
	while g.state != te.OVER:
		seen.append((g.y, g.dx, g.dy * g.speed))
		y, dx, speed = seen[max(0, len(seen) - 1 - int(0.22 / dt))]
		if g.rally != rally:
			rally, off = g.rally, rng.gauss(0, skill)
		aim = min(te.H - 20, max(20, y + speed * 0.22 + off)) if dx < 0 else te.H / 2.0
		if n >= until:
			before, key = key, (aim > g.bats[0] + 40) - (aim < g.bats[0] - 40)
			until = n + int(0.23 / dt) if key and key != before else n
		g.update(dt, key)
		n += 1
		assert n < 60000, "endless match"
		assert te.BALL_R <= g.y <= te.H - te.BALL_R and abs(g.dx ** 2 + g.dy ** 2 - 1) < 0.001 and abs(g.dx) > 0.5
	assert max(g.score) == 11 and min(g.score) < 11
	return g.last == te.ME, n * dt, g.longest


share = []
for level in range(3):
	played = [match(level, seed, 32) for seed in range(60)]
	share.append(sum(p[0] for p in played) / 60.0)
	print("level %d: the player wins %d %%, %.0f s a match, longest rally %d" % (level, 100 * share[-1], sum(p[1] for p in played) / 60, max(p[2] for p in played)))
assert share[0] > 0.7 and share[0] > share[1] > share[2] and 0.25 < share[1] < 0.8 and share[2] < 0.5, share

# doing nothing wins nothing, and slow receivers (long steps) play the same game
for level in range(3):
	g = te.Game(level, 11, random.Random(level))
	g.start()
	while g.state != te.OVER:
		g.update(0.06)
	assert g.last == te.COMPUTER
assert sum(match(1, seed, 32, 0.06)[0] for seed in range(30)) >= 5
print("tennis engine ok")
