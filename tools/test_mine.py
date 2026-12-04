#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Self-test for the Diamond Mine rules: physics, creatures, explosions, caves.
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
import mine_engine as me  # noqa: E402
from mine_engine import EMPTY, DIRT, WALL, STEEL, ROCK, GEM, EXIT, PLAYER, FIREFLY, BUTTERFLY, BOOM  # noqa: E402


def blank(g, player=(10, 10)):
	"""An empty cave with steel borders and the player somewhere."""
	g.rows = [[STEEL if r in (0, me.HEIGHT - 1) or c in (0, me.WIDTH - 1) else EMPTY for c in range(me.WIDTH)] for r in range(me.HEIGHT)]
	g.falling, g.facing, g.booms = set(), {}, {}
	g.player = player
	g.rows[player[0]][player[1]] = PLAYER
	g.exit_pos = (me.HEIGHT - 3, me.WIDTH - 3)
	g.rows[g.exit_pos[0]][g.exit_pos[1]] = EXIT
	g.exit_open = False
	g.collected, g.quota = 0, 2
	g.state = g.PLAY
	g.time_left = 100.0
	g.move_dir = g.queued = None


def steps(g, n):
	for i in range(n):
		g.step()


g = me.Mine(random.Random(1))
g.new_game(0)

# a rock falls through empty space and stops on dirt
blank(g, (20, 30))
g.rows[3][5] = ROCK
g.rows[9][5] = DIRT
steps(g, 10)
assert g.rows[8][5] == ROCK and (8, 5) not in g.falling

# a rock resting on a rock rolls off when the side is free
blank(g, (20, 30))
g.rows[10][5] = ROCK
g.rows[11][5] = DIRT
g.rows[9][5] = ROCK
steps(g, 1)
assert g.rows[9][5] == EMPTY and (g.rows[9][4] == ROCK or g.rows[10][4] == ROCK)

# a rock does not roll off dirt
blank(g, (20, 30))
g.rows[10][5] = DIRT
g.rows[9][5] = ROCK
steps(g, 5)
assert g.rows[9][5] == ROCK

# a standing rock above the player does not hurt; a falling one does
blank(g, (10, 10))
g.rows[9][10] = ROCK
g.rows[11][10] = DIRT
steps(g, 3)
assert g.state == g.PLAY and g.rows[9][10] == ROCK
blank(g, (10, 10))
g.rows[5][10] = ROCK
g.rows[11][10] = DIRT
steps(g, 6)
assert g.state == g.DYING and g.rows[10][10] == BOOM

# walking: digging, collecting, exit opens at the quota, entering it wins
blank(g, (5, 5))
for c in range(4, 10):
	g.rows[6][c] = DIRT
g.rows[5][6] = DIRT
g.rows[5][7] = GEM
g.rows[5][8] = GEM
g.set_direction(me.RIGHT)
steps(g, 3)
assert g.player == (5, 8) and g.collected == 2 and g.exit_open and g.score == 20
# snap: OK held collects without moving
blank(g, (5, 5))
g.rows[5][6] = GEM
g.rows[6][6] = DIRT
g.snap = True
g.set_direction(me.RIGHT)
steps(g, 1)
assert g.player == (5, 5) and g.rows[5][6] == EMPTY and g.collected == 1
g.snap = False
# exit
blank(g, (me.HEIGHT - 3, me.WIDTH - 4))
g.exit_open = True
g.set_direction(me.RIGHT)
steps(g, 1)
assert g.state == g.WON
# a closed exit is a wall
blank(g, (me.HEIGHT - 3, me.WIDTH - 4))
g.set_direction(me.RIGHT)
steps(g, 2)
assert g.state == g.PLAY and g.player == (me.HEIGHT - 3, me.WIDTH - 4)

# pushing a rock sideways into empty space, not into dirt
blank(g, (10, 10))
g.rows[10][11] = ROCK
g.rows[11][11] = DIRT
g.rows[11][12] = DIRT
g.set_direction(me.RIGHT)
steps(g, 1)
assert g.player == (10, 11) and g.rows[10][12] == ROCK
g.rows[10][13] = DIRT
steps(g, 2)
assert g.player == (10, 11) and g.rows[10][12] == ROCK
g.set_direction(None)

# a short tap (pressed and released between steps) still moves one cell
blank(g, (10, 10))
g.set_direction(me.LEFT)
g.set_direction(None)
steps(g, 2)
assert g.player == (10, 9)

# fireflies explode next to the player; butterflies leave gems
blank(g, (10, 10))
g.rows[10][11] = FIREFLY
g.facing[(10, 11)] = me.LEFT
steps(g, 1)
assert g.state == g.DYING
blank(g, (2, 2))
g.rows[10][10] = BUTTERFLY
g.facing[(10, 10)] = me.DOWN
for r, c in ((10, 9), (10, 11), (11, 10)):
	g.rows[r][c] = WALL                    # the butterfly is stuck
g.rows[9][10] = ROCK
g.falling.add((9, 10))
for i in range(6):
	g.step()
assert sum(row.count(GEM) for row in g.rows) >= 6, "butterfly should turn into gems"

# creatures move around in a closed room without leaving it
blank(g, (2, 2))
for r in range(8, 13):
	for c in range(8, 15):
		if r in (8, 12) or c in (8, 14):
			g.rows[r][c] = WALL
g.rows[10][11] = FIREFLY
g.facing[(10, 11)] = me.LEFT
seen = set()
for i in range(60):
	g.step()
	pos = [(r, c) for r in range(me.HEIGHT) for c in range(me.WIDTH) if g.rows[r][c] == FIREFLY]
	assert len(pos) == 1 and 9 <= pos[0][0] <= 11 and 9 <= pos[0][1] <= 13
	seen.add(pos[0])
assert len(seen) >= 4, "firefly should keep moving"

# every cave: size, borders, enough gems, player and exit, and a bot survives a while
t0 = time.time()
for n in range(len(me.CAVES)):
	rows, start, exit_pos = me.build_cave(n)
	assert len(rows) == me.HEIGHT and all(len(r) == me.WIDTH for r in rows)
	assert all(rows[0][c] == STEEL and rows[-1][c] == STEEL for c in range(me.WIDTH))
	gems = sum(r.count(GEM) for r in rows)
	spec = me.CAVES[n]
	reach = me._reach(rows, start)
	reachable = sum(1 for r, c in reach if rows[r][c] == GEM)
	assert reachable >= spec["quota"] + 8 and exit_pos in reach, (n, reachable)
	creatures = sum(r.count(FIREFLY) + r.count(BUTTERFLY) for r in rows)
	assert creatures == spec["fireflies"] + spec["butterflies"], (n, creatures)
	assert rows[start[0]][start[1]] == PLAYER and rows[exit_pos[0]][exit_pos[1]] == EXIT
	# nothing falls on the player at the start
	g = me.Mine(random.Random(n))
	g.new_game(n)
	steps(g, 15)
	assert g.state == g.PLAY, "cave %d kills an idle player" % (n + 1)
print("caves built and checked in %.2f s" % (time.time() - t0))

# random play on every cave: no crashes, consistent state
t0 = time.time()
total_steps = 0
for n in range(len(me.CAVES)):
	g = me.Mine(random.Random(n))
	g.new_game(n)
	rnd = random.Random(100 + n)
	for i in range(1500):
		if rnd.random() < 0.3:
			g.set_direction(rnd.choice((None, me.UP, me.DOWN, me.LEFT, me.RIGHT)))
		g.snap = rnd.random() < 0.05
		g.update(me.TICK)
		total_steps += 1
		if g.state in (g.OVER, g.DONE):
			break
		if g.state == g.PLAY:
			players = [(r, c) for r in range(me.HEIGHT) for c in range(me.WIDTH) if g.rows[r][c] == PLAYER]
			assert players == [g.player], (n, players, g.player)
		for (r, c) in g.falling:
			assert g.rows[r][c] in (ROCK, GEM), (n, r, c, g.rows[r][c])
		for (r, c) in g.facing:
			assert g.rows[r][c] in (FIREFLY, BUTTERFLY)
print("random play: %.2f ms per step" % ((time.time() - t0) * 1000 / total_steps))
print("mine ok")
