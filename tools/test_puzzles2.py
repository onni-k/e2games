#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Tests Cross Out and Crocodile Camp: the puzzles can be solved, the marks, the
# hints, the crocodiles that come nearer after every stone, the safe camp and
# taking stones back; then both screens.
import importlib
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import crocs_engine as ce  # noqa: E402
import crossout_engine as co  # noqa: E402

# ---- Cross Out ------------------------------------------------------------------------
for size in co.SIZES:
	for seed in range(20):
		g = co.Game(size, rng=random.Random(seed))
		assert len(g.numbers) == size and all(1 <= v <= 9 for row in g.numbers for v in row)
		assert not g.solved
		for r in range(size):                         # the answer is right
			for c in range(size):
				g.marks[r][c] = co.KEEP if g.answer[r][c] else co.CROSS
		assert g.check()
g = co.Game(5, rng=random.Random(7))
assert g.mark(0, 0) and g.marks[0][0] == co.CROSS and g.mark(0, 0) and g.marks[0][0] == co.KEEP and g.mark(0, 0) and g.marks[0][0] == co.BLANK
assert g.mark(1, 1, co.KEEP) and g.mark(1, 1, co.KEEP) and g.marks[1][1] == co.BLANK, "the same key twice: blank again"
for _i in range(25):
	g.hint()
assert g.solved and g.helped and not g.mark(0, 0)
g = co.Game(4, rng=random.Random(3))
for r in range(4):
	if g.rowSums[r] == 0:
		g.fillRow(r)
		assert all(m == co.CROSS for m in g.marks[r])

# ---- Crocodile Camp --------------------------------------------------------------------------
for seed in range(40):
	g = ce.Game(seed=seed, crocs=4)
	assert g.state == ce.PLAY and len(g.crocs) == 4 and g.at(*g.tent) == ce.TENT
	far = g.distances()
	assert all(far[c] >= 6 for c in g.crocs), "the crocodiles start far away"
	assert all(g.at(*c) == ce.WATER for c in g.crocs)
g = ce.Game(seed="a day", crocs=4)
same = ce.Game(seed="a day", crocs=4)
assert g.grid == same.grid and g.crocs == same.crocs, "the map of the day is the same for everybody"
# a stone: the crocodiles come one square nearer
near = g.danger()
spot = next((x, y) for y in range(ce.ROWS) for x in range(ce.COLS) if g.canPlace(x, y) and abs(x - g.tent[0]) + abs(y - g.tent[1]) > 3)
assert g.place(*spot) and g.at(*spot) == ce.STONE and g.stones == 1
assert g.danger() in (near - 1, near) and not g.canPlace(*spot)
assert not g.canPlace(*g.tent) and not any(g.canPlace(*c) for c in g.crocs)
assert g.undo() and g.at(*spot) == ce.GRASS and g.danger() == near and g.stones == 0
# walling the tent in closely makes the camp safe
g = ce.Game(seed=5, crocs=4)
tx, ty = g.tent
for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
	if g.state == ce.PLAY and g.canPlace(tx + dx, ty + dy):
		g.place(tx + dx, ty + dy)
assert g.state == ce.SAFE and g.area() == 1 and not g.canPlace(0, 0), g.state
# doing nothing useful lets a crocodile get to the tent
g = ce.Game(seed=9, crocs=5)
for _i in range(200):
	if g.state != ce.PLAY:
		break
	free = [(x, y) for y in range(ce.ROWS) for x in range(ce.COLS) if g.canPlace(x, y)]
	far = g.distances()
	free.sort(key=lambda p: -far.get(p, 0))
	g.place(*free[0])
assert g.state == ce.EATEN and g.undo() and g.state == ce.PLAY

# ---- the screens ------------------------------------------------------------------------
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2sim  # noqa: E402

e2sim.install("hd", tempfile.mkdtemp(), "en")
plugin = importlib.import_module("E2games.plugin")
session = e2sim.Session()
plugin.openGame(session, "crossout")
e2sim.advance(0.5)
screen = session.top
g = screen.game
for r in range(g.size):
	for c in range(g.size):
		screen.r, screen.c = r, c
		e2sim.press(session, "green" if g.answer[r][c] else "red")
assert g.solved and "Solved" in screen["message"].getText() and screen.settings["best"]
e2sim.press(session, "ok")
assert not screen.game.solved
e2sim.press(session, "blue")
assert screen.game.size == co.SIZES[1]
e2sim.press(session, "exit")
session = e2sim.Session()
plugin.openGame(session, "crocs")
e2sim.advance(0.5)
screen = session.top
g = screen.game
assert g.day and (screen.x, screen.y) == g.tent
tx, ty = g.tent
for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
	screen.x, screen.y = tx + dx, ty + dy
	e2sim.press(session, "ok")
assert g.state == ce.SAFE and "safe" in screen["top"].getText() and screen.settings["best"] >= 1
e2sim.press(session, "yellow")
assert not screen.game.day and screen.game.state == ce.PLAY
e2sim.press(session, "exit")
print("cross out and crocodile camp ok")
