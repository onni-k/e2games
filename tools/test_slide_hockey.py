#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Tests for src/E2games/slide_engine.py and src/E2games/hockey_engine.py
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import hockey_engine as he
import slide_engine as se


def slide_tests():
	for n in se.SIZES:
		g = se.Game(n, seed=n)
		assert not g.solved() and sorted(g.tiles) == list(range(n * n))
		# parity: a mixed board can be solved (count inversions)
		t = [x for x in g.tiles if x]
		inv = sum(1 for i in range(len(t)) for j in range(i + 1, len(t)) if t[i] > t[j])
		ex, ey = g.empty()
		if n % 2:
			assert inv % 2 == 0
		else:
			assert (inv + (n - 1 - ey)) % 2 == 0
	g = se.Game(3, seed=1)
	g.tiles = [1, 2, 3, 4, 5, 6, 7, 0, 8]
	assert g.slide_name("up") is None          # nothing below the gap
	assert g.slide_name("left") == 8 and g.state == g.SOLVED and g.moves == 1
	g = se.Game(4, seed=2)
	g.tiles = list(range(1, 16)) + [0]
	g.state = g.PLAY
	assert g.click(0, 3) == 3 and g.empty() == (0, 3) and g.moves == 3


def bot_keys(game):
	"""A simple player for the left side: go behind the puck and push."""
	p, pk = game.player, game.puck
	if pk.x < he.W / 2.0:
		gx, gy = he.W, he.H / 2.0
		dx, dy = gx - pk.x, gy - pk.y
		L = math.hypot(dx, dy) or 1.0
		tx, ty = pk.x - dx / L * 25, pk.y - dy / L * 25
	else:
		tx, ty = 90, he.H / 2.0 + (pk.y - he.H / 2.0) * 0.5
	dx, dy = tx - p.x, ty - p.y
	return ((dx > 8) - (dx < -8), (dy > 8) - (dy < -8))


def hockey_tests():
	# a puck shot straight into the empty right goal scores
	g = he.Game(1, seed=1)
	g.state = g.PLAY
	g.computer.y = 40
	g.puck.x, g.puck.y, g.puck.vx, g.puck.vy = he.W - 100, he.H / 2.0, 900, 0
	g.computer_target = lambda: (g.computer.x, 40)
	ev = None
	for i in range(30):
		ev = g.update(1 / 30.0, (0, 0)) or ev
		if g.state == g.GOAL_PAUSE:
			break
	assert ev == "goal0" and g.score == [1, 0], (ev, g.score)
	# the wall bounces it back
	g = he.Game(1, seed=2)
	g.state = g.PLAY
	g.puck.x, g.puck.y, g.puck.vx, g.puck.vy = 300, 40, 0, -600
	g.update(0.1, (0, 0))
	assert g.puck.vy > 0
	# the paddle stays in its half and moves with the arrows
	g = he.Game(1, seed=3)
	for i in range(60):
		g.update(1 / 30.0, (1, 0))
	assert g.player.x <= he.W / 2.0 - he.PADDLE_R + 0.01 and g.player.x > 300
	# whole games against the computer end, and better levels win more
	results = []
	for level in range(len(he.LEVELS)):
		won = [0, 0]
		for k in range(3):
			g = he.Game(level, seed=10 + k)
			t = 0.0
			while g.state != g.OVER and t < 900:
				g.update(1 / 30.0, bot_keys(g))
				t += 1 / 30.0
			assert g.state == g.OVER, (level, g.score, t)
			won[g.winner] += 1
		results.append(won[1])
	assert results[2] >= results[0], results
	# your paddle moves slower up and down than across
	g = he.Game(1, seed=4)
	g.state = g.PLAY
	for i in range(30):
		g.update(1 / 30.0, (0, 1))
	assert abs(g.player.vy) <= he.PLAYER_SPEED[1][1] + 0.01
	g.update(1 / 30.0, (0, 0))
	assert g.player.vy == 0
	# a short press, as remotes report it, moves it a little, a long one right across the table
	for press, least, most in ((0.23, 100, 160), (0.9, 420, 440)):
		g = he.Game(1, seed=4)
		g.player.y = he.PADDLE_R
		for i in range(int(press * 100)):
			g.update(0.01, (0, 1))
		assert least <= g.player.y - he.PADDLE_R <= most, (press, g.player.y)
	return results


def main():
	slide_tests()
	r = hockey_tests()
	print("sliding puzzle and air hockey engines ok (computer won %s of 3 against the test player at each level)" % r)


if __name__ == "__main__":
	main()
