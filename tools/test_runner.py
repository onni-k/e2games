#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Self-test for LCD Runner: every course of every round can be finished by a
# careful player (a bot that knows the rules), and the rules behave.
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
import runner_engine as re_  # noqa: E402

DT = 0.05


def safe_flame(g, c, lvl, need=0.7):
	"""True if column c's flame is no danger at level lvl for the next `need` seconds."""
	col = g.cols[c]
	if col.flame != lvl:
		return True
	for i in range(int(need / DT) + 1):
		t = g.clock + i * DT
		if ((t + col.flame_phase) % re_.FLAME_PERIOD) < re_.FLAME_PERIOD / 2:
			return False
	return True


def lift_at(g, c, lvl, after):
	col = g.cols[c]
	t = g.clock + after
	low, high = col.lift
	return (high if ((t + col.lift_phase) % re_.LIFT_PERIOD) < re_.LIFT_PERIOD / 2 else low) == lvl


def bot_action(g):
	"""One decision for a careful player standing still. Returns True if it acted."""
	c, l = g.col, g.lvl
	g.facing = 1
	if c + 1 >= len(g.cols):
		return False
	col = g.cols[c]
	nxt = g.cols[c + 1]
	# dodge: jump over a shell that is about to arrive, step away from a falling hammer
	for b in g.bullets:
		if b[1] == l and b[0] == c + 1:
			if b[2] < re_.PUNCH_TIME - 0.08:
				return g.punch()          # jump just as it arrives
			return False                  # wait for the right moment
	for h in g.hammers:
		if h[0] == c and h[1] > l:
			if g.plat(c - 1, l) and g._in_view(c - 1) and g.cols[c - 1].flame is None:
				return g.walk(-1)
			if g.plat(c + 1, l) and g._in_view(c + 1) and g.cols[c + 1].flame is None:
				return g.walk(1)
	for b in g.bullets:
		if b[1] == l and b[0] in (c + 2, c + 3):
			return False                  # let it come, then jump over it
	# never move onto a flame column without being able to leave it at once
	if (nxt.flame is not None or (c + 2 < len(g.cols) and g.cols[c + 2].flame is not None and not g.plat(c + 1, l) and not g.plat(c + 1, l + 1))) and c + 3 >= g.view_col() + re_.VIEW and c + 3 < len(g.cols):
		return False
	# do not land where a shell is about to arrive
	for b in g.bullets:
		if 0 <= b[0] - (c + 1) <= 3 or 0 <= b[0] - (c + 2) <= 3:
			if b[1] in (l, l + 1, l - 1):
				return False
	# like a careful player: keep a column of room before the right screen edge
	room = c + 2 < g.view_col() + re_.VIEW or c + 2 >= len(g.cols)
	standing_safe = col.flame is None and (col.lift is None or l in col.plats)
	if not room and standing_safe:
		return False
	# riding a lift: step off when it is level with the next column
	if col.lift is not None and l not in col.plats:
		if g.plat(c + 1, l) and safe_flame(g, c + 1, l) and lift_at(g, c, l, re_.WALK_TIME + 0.05):
			return g.walk(1)
		if l + 1 < re_.LEVELS and g.plat(c + 1, l + 1) and lift_at(g, c, l, re_.JUMP_TIME + 0.05):
			return g.jump()
		return False
	# stepping onto a lift: wait until it is here and stays a moment
	if nxt.lift is not None and not nxt.plats:
		if lift_at(g, c + 1, l, 0.0) and lift_at(g, c + 1, l, re_.WALK_TIME + 0.1):
			return g.walk(1)
		if l + 1 < re_.LEVELS and lift_at(g, c + 1, l + 1, 0.0) and lift_at(g, c + 1, l + 1, re_.JUMP_TIME + 0.1):
			return g.jump()
		lower = [x for x in range(l) if lift_at(g, c + 1, x, 0.0) and lift_at(g, c + 1, x, re_.WALK_TIME + 0.4)]
		if lower:
			return g.walk(1)
		return False
	# hidden items above: punch them
	if (l + 1) in col.items and (l + 1) not in col.used and g.rng.random() < 0.5:
		return g.punch()
	if l + 1 < re_.LEVELS and g.plat(c + 1, l + 1):
		if safe_flame(g, c + 1, l + 1):
			return g.jump()
		return False
	if g.plat(c + 1, l):
		if safe_flame(g, c + 1, l):
			return g.walk(1)
		return False
	lower = [x for x in range(l - 1, -1, -1) if g.plat(c + 1, x)]
	if lower:
		if safe_flame(g, c + 1, lower[0], 0.9):
			return g.walk(1)
		return False
	# a gap: jump across (it lands on the same level or drops lower)
	target = [x for x in range(l, -1, -1) if c + 2 < len(g.cols) and g.plat(c + 2, x)]
	if target and safe_flame(g, c + 2, target[0], 1.0):
		return g.jump()
	return False


def play_world(world, loop, seed, max_time=400.0):
	g = re_.Runner(random.Random(seed))
	g.new_game()
	g.world, g.loop = world, loop
	g.start_world()
	g.lives = 1
	t = 0.0
	while t < max_time:
		if g.state == g.PLAY and not g.busy():
			bot_action(g)
		g.update(DT)
		t += DT
		if g.state == g.CLEARED:
			return True, g
		if g.state in (g.DYING, g.OVER):
			return False, g
	return False, g


# basic rules
g = re_.Runner(random.Random(1))
g.new_game()
assert g.state == g.PLAY and g.col == 1 and g.lvl == 0 and g.plat(1, 0)
assert g.walk(1) and not g.walk(1)            # busy while walking
for i in range(5):
	g.update(DT)
assert g.col == 2 and g.action is None
# walking into a pit kills
g.cols[3].plats.clear()
g.cols[3].lift = None
g.walk(1)
for i in range(30):
	g.update(DT)
assert g.state in (g.DYING, g.OVER)
# items: punching a star block gives the star once
g.start_world()
col = g.cols[g.col]
col.plats.add(1)
col.items[1] = "star"
assert g.punch() and g.star > 0 and 1 in col.used
for i in range(10):
	g.update(DT)
g.star = 0.0
assert g.punch() and g.star == 0.0
# a hidden heart gives a life
col.items[1] = "heart"
col.used.clear()
lives = g.lives
for i in range(10):
	g.update(DT)
assert g.punch() and g.lives == lives + 1
# the left edge pushes an idle player along; he falls at the first gap
g.start_world()
for i in range(int(40 / DT)):
	g.update(DT)
	if g.state != g.PLAY:
		break
	assert g.col >= g.view_col(), "the player must never be left behind the screen edge"
assert g.state == g.DYING and g.col > 3, "idle player should be carried to a gap and fall"
# carried along on a platform, he stays alive
g.start_world()
for c in g.cols:
	c.plats = set([0]); c.lift = None; c.flame = None
for i in range(int(15 / DT)):
	g.update(DT)
assert g.state == g.PLAY and g.col == g.view_col() > 5

# saving and continuing
import json
g.start_world()
g.lives = 4
g.score = 1234
g.walk(1)
for i in range(10):
	g.update(DT)
data = json.loads(json.dumps(g.to_dict()))
h = re_.Runner(random.Random(9))
h.from_dict(data)
assert (h.world, h.loop, h.score, h.lives, h.col, h.lvl) == (g.world, g.loop, g.score, 4, g.col, g.lvl) and h.score > 1234 and h.state == h.PLAY
g._die()
d = g.to_dict()
assert d["lives"] == 3 and "col" not in d
g.lives = 1
assert g.to_dict() is None
try:
	h.from_dict({"world": 99, "loop": 0, "score": 0, "lives": 3})
	assert False
except ValueError:
	pass

# every world of the first two rounds can be finished by a careful player
for loop in (0, 1):
	for world in range(re_.WORLDS):
		ok = False
		for seed in range(6):
			done, g = play_world(world, loop, seed)
			if done:
				ok = True
				break
		assert ok, "world %d round %d could not be finished (died at column %d of %d)" % (world + 1, loop + 1, g.col, len(g.cols))
	print("round %d: all %d worlds finished by the bot" % (loop + 1, re_.WORLDS))

# later rounds run without errors
for loop in (2, 5, 8):
	for world in range(re_.WORLDS):
		play_world(world, loop, 1, 60.0)
print("runner ok")
