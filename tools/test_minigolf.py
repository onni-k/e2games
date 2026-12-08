#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Tests for plugin/minigolf_engine.py: the physics, the rules, and that every
# hole can be played (an automatic player gets the ball in).
import math
import os
import sys
from collections import deque

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
import minigolf_engine as mg  # noqa: E402

CELL = 8


def distances(course):
	"""Walking distance (in cells) from every free cell to the cup."""
	cols, rows = mg.W // CELL + 1, mg.H // CELL + 1
	free = {}
	for c in range(cols):
		for r in range(rows):
			x, y = c * CELL, r * CELL
			free[(c, r)] = course.free(x, y) and not course.in_water(x, y)
	start = (int(round(course.cup[0] / CELL)), int(round(course.cup[1] / CELL)))
	dist = {start: 0.0}
	queue = deque([start])
	while queue:
		c, r = queue.popleft()
		for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
			n = (c + dc, r + dr)
			if free.get(n) and n not in dist:
				dist[n] = dist[(c, r)] + math.hypot(dc, dr)
				queue.append(n)
	return dist


def place_cost(dist, course, x, y):
	c, r = int(round(x / CELL)), int(round(y / CELL))
	best = None
	for dc in (-1, 0, 1):
		for dr in (-1, 0, 1):
			d = dist.get((c + dc, r + dr))
			if d is not None and (best is None or d < best):
				best = d
	return 1e6 if best is None else best * CELL


def simulate(course, x, y, angle, power, clock):
	ball = mg.Ball(x, y)
	a = math.radians(angle)
	v = mg.shot_speed(power)
	ball.vx, ball.vy = math.cos(a) * v, math.sin(a) * v
	dt = 1 / 60.0
	still = 0.0
	t = 0.0
	while t < 20:
		what = mg.step_ball(course, ball, clock + t, dt)
		t += dt
		if what:
			return what, ball.x, ball.y
		if ball.speed() < mg.STOP_SPEED:
			still += dt
			if still > 0.25:
				break
		else:
			still = 0.0
	return None, ball.x, ball.y


def best_shot(course, dist, x, y, clock):
	best = None
	for angle in range(0, 360, 4):
		for power in (0.12, 0.22, 0.32, 0.42, 0.52, 0.64, 0.78, 0.92):
			what, ex, ey = simulate(course, x, y, angle, power, clock)
			if what == "cup":
				cost = -1
			elif what == "water":
				cost = 1e5
			else:
				cost = place_cost(dist, course, ex, ey)
			if best is None or cost < best[0]:
				best = (cost, angle, power)
				if cost < 0:
					return best
	return best


def play_hole(n):
	game = mg.Game(1)
	game.start_hole(n)
	dist = distances(game.course)
	assert place_cost(dist, game.course, *game.course.tee) < 1e6, ("tee cut off", n)
	while game.state != game.HOLED:
		cost, angle, power = best_shot(game.course, dist, game.ball.x, game.ball.y, game.clock)
		game.shoot(angle, power)
		while game.state == game.MOVING:
			game.update(1 / 60.0)
	return game.scores[0][n], game.message


def rules():
	g = mg.Game(2)
	assert g.players == 2 and g.hole == 0 and g.state == g.AIM
	# a straight putt on the first hole goes in
	g.shoot(0, 0.75)
	while g.state == g.MOVING:
		g.update(1 / 60.0)
	assert g.state == g.HOLED and g.message == "holed" and g.scores[0][0] == 1, (g.state, g.ball.x)
	g.next()
	assert g.turn == 1 and g.state == g.AIM
	# too soft: stops short; seven strokes end the hole
	for i in range(mg.MAX_STROKES):
		assert g.state == g.AIM
		g.shoot(180, 0.0)
		while g.state == g.MOVING:
			g.update(1 / 60.0)
	assert g.state == g.HOLED and g.scores[1][0] == mg.MAX_STROKES and g.message == "max"
	g.next()
	assert g.hole == 1 and g.turn == 0
	# water: a penalty stroke and back to where the shot was played
	g.start_hole(4)
	tee = (g.ball.x, g.ball.y)
	g.shoot(0, 0.5)
	while g.state == g.MOVING:
		g.update(1 / 60.0)
	assert g.message == "water" and g.strokes == 2 and (g.ball.x, g.ball.y) == tee
	# sand slows the ball much more than grass
	c = mg.Course(3)
	for x, y, want in ((450, 300, True), (200, 300, False)):
		b = mg.Ball(x, y)
		b.vx = 300
		mg.step_ball(c, b, 0, 0.3)
		assert (b.speed() < 150) == want, (x, b.speed())
	# a wall sends the ball back
	c = mg.Course(0)
	b = mg.Ball(780, 280)
	b.vx = 400
	for i in range(30):
		mg.step_ball(c, b, 0, 1 / 60.0)
	assert b.vx < 0 and b.x < 800 - mg.R
	# the slope pulls the ball back down
	c = mg.Course(5)
	b = mg.Ball(400, 320)
	b.vx = 100
	for i in range(120):
		mg.step_ball(c, b, 0, 1 / 60.0)
	assert b.x < 400
	# the end
	g = mg.Game(1)
	for h in range(len(mg.HOLES)):
		g.start_hole(h)
		g.finish_player(3)
		g.next()
	assert g.state == g.OVER and g.total(0) == 54 and g.winners() == [0]


def main():
	rules()
	quick = "--quick" in sys.argv
	total = par = 0
	lines = []
	for n in range(len(mg.HOLES)):
		c = mg.Course(n)
		assert c.free(*c.tee) and c.free(*c.cup), n
		if quick:
			continue
		strokes, how = play_hole(n)
		assert how == "holed" and strokes <= mg.HOLES[n]["par"] + 2, (n, strokes, how)
		total += strokes
		par += mg.HOLES[n]["par"]
		lines.append("%d:%d/%d" % (n + 1, strokes, mg.HOLES[n]["par"]))
	print("minigolf engine ok" + ("" if quick else " - automatic player %d (par %d): %s" % (total, par, " ".join(lines))))


if __name__ == "__main__":
	main()
