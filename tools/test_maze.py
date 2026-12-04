#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Self-test for the Mouse Maze rules: maze checks, rules, and a bot that
# clears levels.
import os
import random
import sys
from collections import deque

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
import maze_engine as me  # noqa: E402

WALK = ".o PE"

# ---- the mazes: mirrored, no dead ends, everything reachable --------------
for layout in me.MAZES:
	assert len(layout) == me.ROWS and all(len(r) == me.COLS for r in layout)
	assert all(r == r[::-1] for r in layout)
	cells = [(c, r) for r in range(me.ROWS) for c in range(me.COLS) if layout[r][c] in WALK]
	for c, r in cells:
		n = sum(1 for dc, dr in me.DIRS.values() if 0 <= r + dr < me.ROWS and layout[r + dr][(c + dc) % me.COLS] in WALK)
		assert n >= 2, ("dead end", c, r)
	seen, todo = {cells[0]}, [cells[0]]
	while todo:
		c, r = todo.pop()
		for dc, dr in me.DIRS.values():
			t = ((c + dc) % me.COLS, r + dr)
			if 0 <= t[1] < me.ROWS and layout[t[1]][t[0]] in WALK and t not in seen:
				seen.add(t); todo.append(t)
	assert len(seen) == len(cells)
	assert sum(r.count("P") for r in layout) == 1 and sum(r.count("E") for r in layout) == 1
	assert sum(r.count("o") for r in layout) == 4
	ex = [(c, r) for r in range(me.ROWS) for c in range(me.COLS) if layout[r][c] == "E"][0]
	assert layout[ex[1] + 1][ex[0]] == "-" and layout[ex[1] + 2][ex[0]] == "H"
	assert layout[ex[1] + 4][ex[0]] in WALK, "bonus place"

# ---- basic rules -----------------------------------------------------------
G = me.Maze(rng=random.Random(1))
assert G.state == G.READY and G.lives == me.LIVES and G.total == len(G.crumbs)
G.update(me.READY_TIME + 0.01); assert G.state == G.PLAY
start = G.mouse.tile
G.update(0.5)
assert G.mouse.pos[0] < start[0] and G.score > 0, (G.mouse.pos, G.score)
# reversing is immediate
x0 = G.mouse.pos[0]; G.steer("right"); G.update(0.1); assert G.mouse.pos[0] > x0
# a wall stops the mouse at a tile centre
G.steer("down"); G.update(3.0)
assert G.mouse.dir is None or G.open_for_mouse(G.mouse.next_tile())
assert abs(G.mouse.pos[0] - round(G.mouse.pos[0])) < 1e-6 or abs(G.mouse.pos[1] - round(G.mouse.pos[1])) < 1e-6

# big cheese frightens the cats, catching them scores 200, 400, ...
G = me.Maze(rng=random.Random(2)); G.state = G.PLAY
for cat in G.cats:
	cat.state, cat.free_pos, cat.p = "out", None, 0.0
G.frighten()
assert all(c.frightened for c in G.cats)
m = G.mouse
for i, cat in enumerate(G.cats[:2]):
	cat.tile, cat.dir, cat.p = m.tile, "left", 0.0
	G.collide()
	assert cat.state == "eyes"
assert G.score == 600, G.score
# an unfrightened cat catches the mouse; a life is lost after the animation
G.cats[2].frightened = False; G.cats[2].tile = m.tile; G.cats[2].p = 0.0; G.collide()
assert G.state == G.DYING
G.update(me.DYING_TIME + 0.01); assert G.lives == me.LIVES - 1 and G.state == G.READY

# eyes go home and come out again
G = me.Maze(rng=random.Random(3)); G.state = G.PLAY
cat = G.cats[0]; cat.state = "eyes"; cat.tile = (1, 1); cat.dir = "right"; cat.p = 0.0
G.mouse.tile = (1, 20)
for i in range(400):
	G.move_cat(cat, 0.03)
	if cat.state == "out":
		break
assert cat.state == "out" and not cat.frightened and cat.tile == G.exit, cat.state

# extra life
G = me.Maze(); G.add(me.EXTRA_LIFE); assert G.lives == me.LIVES + 1

# ---- bot: walk to the nearest crumb away from cats --------------------------


def bot_dir(G):
	m = G.mouse
	start = m.next_tile() if m.dir and m.p >= 0.5 else m.tile
	danger = set()
	for cat in G.cats:
		if cat.state == "out" and not cat.frightened:
			c, r = cat.tile
			for dc in range(-1, 2):
				for dr in range(-1, 2):
					danger.add(((c + dc) % me.COLS, r + dr))
	prev = {start: None}
	q = deque([start])
	goal = None
	while q:
		t = q.popleft()
		if t in G.crumbs and t != start:
			goal = t
			break
		for d in me.ORDER:
			dc, dr = me.DIRS[d]
			n = ((t[0] + dc) % me.COLS, t[1] + dr)
			if n not in prev and G.open_for_mouse(n) and n not in danger:
				prev[n] = (t, d)
				q.append(n)
	if goal is None:
		return random.choice(list(me.DIRS))
	while prev[goal][0] != start:
		goal = prev[goal][0]
	return prev[goal][1]


def run(seed, steps, cats_free=True):
	random.seed(seed)
	G = me.Maze(rng=random.Random(seed))
	G.lives = 30
	for t in range(steps):
		if G.state == G.OVER or G.level > 2:
			break
		d = bot_dir(G)
		if d:
			G.steer(d)
		G.update(0.04)
		for cat in G.cats:
			if not cats_free:
				cat.state, cat.free_pos = "home", cat.free_pos or (float(cat.home[0]), float(cat.home[1]))
			if cat.state in ("out", "eyes"):
				assert G.open_for_cat(cat.tile), (cat.index, cat.tile)
			x, y = G.cat_pos(cat)
			assert -1 <= x <= me.COLS and 0 <= y < me.ROWS
		assert G.open_for_mouse(G.mouse.tile)
		assert G.cat_look(G.cats[0]) in ("cat0", "fright", "flash", "eyes")
	return G


# with the cats kept at home the bot clears both mazes
for seed in range(2):
	G = run(seed, 20000, cats_free=False)
	assert G.level == 3, (seed, G.level, len(G.crumbs))
# with the cats out: the rules hold, cats get caught and the mouse gets caught
caught = cats = 0
for seed in range(6):
	G = run(seed, 4000)
	caught += me.LIVES * 10 - G.lives
	cats += G.score > 2000
	assert G.score > 500, G.score
assert caught > 0
print("maze engine ok", caught, cats)
