#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import bricks_engine as be

for rows in be.LEVELS:
	assert len(rows) <= be.ROWS and all(len(r) in (0, be.COLS) for r in rows), rows

# a brick is hit from below and sends the ball back; a grey one needs two hits
g = be.Game(3, random.Random(1))
assert g.launch() and not g.launch()
ball = g.balls[0]
c, r = 0, 6
ball.x, ball.y, ball.dx, ball.dy = be.WALL_X + 30, be.WALL_Y + 7 * be.BRICK_H + be.BALL_R + 2, 0.0, -1.0
g.update(0.02)
assert g.bricks[c, r] == ["S", 1] and ball.dy > 0 and g.score == 20
# a lost ball costs a life
g.gifts = []
ball.x, ball.y, ball.dx, ball.dy = 20, be.H - 5, 0.0, 1.0
g.bat = 700.0
for k in range(5):
	g.update(0.02)
assert g.state == be.LOST and g.lives == be.LIVES - 1
g.goOn()
assert g.state == be.READY
# the gifts
g.launch()
g.take("balls")
assert len(g.balls) == 3
g.take("wide")
assert g.width == 2
for k in range(int(be.LONG * 50) + 5):
	g.bricks[99, 99] = ["X", 0]
	g.balls = [be.Ball(400, 500, 0.6, -0.8)]
	g.update(0.02)
assert g.width == 1

# a player who follows the ball clears every level, and the ball never gets stuck
for level in range(len(be.LEVELS)):
	g = be.Game(level, random.Random(level))
	g.lives = 99
	n, quiet, before = 0, 0, g.score
	while g.state != be.NEXT:
		if g.state in (be.READY, be.LOST):
			g.goOn()
			g.launch()
		low = max(g.balls, key=lambda b: b.y if b.dy > 0 else b.y - 999)
		aim = low.x + 38 * (1 if (n // 200) % 2 else -1)
		g.update(0.04, (aim > g.bat + 12) - (aim < g.bat - 12))
		quiet = 0 if g.score != before else quiet + 1
		before = g.score
		n += 1
		assert quiet < 6000 and n < 60000, (level, n, g.left())
		for b in g.balls:
			assert 0 <= b.x <= be.W and abs(b.dx ** 2 + b.dy ** 2 - 1) < 0.01
	assert not g.left()
	g.goOn()
	assert g.level == level + 1 and g.state == be.READY
print("bricks engine ok, %d levels cleared" % len(be.LEVELS))
