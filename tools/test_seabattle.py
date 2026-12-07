#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Self-test for Sea Battle.
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
import seabattle_engine as se  # noqa: E402

# placing: inside the sea, ships never touch
b = se.Board()
assert b.place(5, 0, 0, True) and not b.place(3, 5, 0, True) and not b.place(3, 0, 1, True)
assert not b.place(3, 5, 1, False), "touching at a corner"
assert b.place(3, 6, 0, False) and not b.place(4, 8, 0, True)
for seed in range(50):
	b = se.Board()
	b.place_random(random.Random(seed))
	assert sorted(len(s.cells) for s in b.ships) == sorted(se.FLEET)
	cells = {}
	for i, s in enumerate(b.ships):
		for c in s.cells:
			assert 0 <= c[0] < se.SIZE and 0 <= c[1] < se.SIZE
			cells[c] = i
	for c, i in cells.items():
		for n in se.neighbours(c):
			assert cells.get(n, i) == i, "ships touch"

# shooting: miss, hit, sunk, water round a sunk ship marked, no second shot
b = se.Board(); b.place(2, 3, 3, True)
assert b.fire((0, 0)) == se.MISS and b.fire((0, 0)) is None
assert b.fire((3, 3)) == se.HIT and b.fire((4, 3)) == "sunk"
assert b.shots[(2, 2)] == se.AROUND and b.shots[(5, 4)] == se.AROUND and b.all_sunk()
assert b.fire((5, 3)) is None

# game flow: placing, turns (a hit shoots again), winning
g = se.Game(rng=random.Random(1))
assert g.state == g.PLACE
assert g.place_next(0, 0, True) and not g.place_next(0, 1, True)
g.undo_place(); assert g.placing == 0 and not g.boards[0].ships
for i, (c, r) in enumerate(((0, 0), (0, 2), (0, 4), (0, 6), (0, 8))):
	assert g.place_next(c, r, True), i
assert g.state == g.PLAY
g.turn = 0
enemy = g.boards[1]
water = [(c, r) for r in range(10) for c in range(10) if not enemy.ship_at((c, r))][0]
assert g.shoot(water) == se.MISS and g.turn == 1
g.turn = 0
part = enemy.ships[0].cells[0]
assert g.shoot(part) in (se.HIT, "sunk") and g.turn == 0
for s in enemy.ships:
	for c in s.cells:
		g.shoot(c)
assert g.state == g.OVER and g.winner == 0 and g.wins == [1, 0]

# the computer: normal needs fewer shots than easy, and both only shoot free cells
for level in (0, 1):
	total = 0
	for seed in range(30):
		g = se.Game(level=level, rng=random.Random(seed))
		g.place_all_random()
		board = g.boards[0]
		shots = 0
		while not board.all_sunk():
			cell = g.computer_target()
			assert cell not in board.shots
			board.fire(cell)
			shots += 1
			assert shots <= 100
		total += shots
	if level == 0:
		easy = total / 30.0
	else:
		normal = total / 30.0
assert normal < easy - 5 and normal < 55, (easy, normal)
print("sea battle engine ok, shots to win: easy %.1f, normal %.1f" % (easy, normal))
