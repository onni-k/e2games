#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Tests for plugin/dots_engine.py
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
import dots_engine as de  # noqa: E402


def draw(game, cells):
	"""Draw a line along cells with the cursor, like a player."""
	cx, cy = game.cursor
	tx, ty = cells[0]
	while (cx, cy) != (tx, ty):
		if game.pen is not None:
			game.press()
		step = ((tx > cx) - (tx < cx), 0) if cx != tx else (0, (ty > cy) - (ty < cy))
		game.move(*step)
		cx, cy = game.cursor
	game.press()
	for a, b in zip(cells, cells[1:]):
		assert game.move(b[0] - a[0], b[1] - a[1]), (a, b)


def main():
	t0 = time.time()
	for n in de.SIZES:
		for number in range(8):
			pieces, dots = de.make_puzzle(n, number)
			cells = [c for p in pieces for c in p]
			assert len(cells) == n * n == len(set(cells)), (n, number)
			assert len(dots) == de.colours_for(n) <= de.MAX_COLOURS
			for p in pieces:
				assert len(p) >= 3
				for a, b in zip(p, p[1:]):
					assert de.neighbours(a, b)
		# the same number gives the same puzzle
		assert de.make_puzzle(n, 3) == de.make_puzzle(n, 3)
	took = time.time() - t0
	# playing: draw every solution line by hand
	g = de.Game(6, 2)
	for c, piece in enumerate(g.solution):
		draw(g, piece)
		assert g.connected(c) and g.pen is None
	assert g.state == g.SOLVED and g.fill_percent() == 100
	# crossing a line cuts it; going back takes the line back
	g = de.Game(7, 1)
	a = g.solution[0]
	draw(g, a)
	assert g.connected(0)
	b = g.solution[1]
	g.cursor = b[0]
	g.press()
	assert g.pen == 1
	g.clear()
	assert g.paths[1] == [] and g.pen is None
	# hint fills one colour with its solution
	g = de.Game(5, 0)
	for k in range(g.colours):
		g.hint()
	assert g.state == g.SOLVED and g.hints == g.colours
	# a line may not run into another colour's dot
	g = de.Game(5, 4)
	d0 = g.dots[0][0]
	g.cursor = d0
	g.press()
	blocked = 0
	for dx, dy in de.DIRS:
		nxt = (d0[0] + dx, d0[1] + dy)
		if nxt in g.dot_at and g.dot_at[nxt] != 0:
			assert not g.move(dx, dy)
			blocked += 1
	print("connect dots engine ok (48 puzzles in %.1f s)" % took)


if __name__ == "__main__":
	main()
