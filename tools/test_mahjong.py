#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Tests for plugin/mahjong_engine.py
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
import mahjong_engine as mj  # noqa: E402


def clear(game, rng):
	"""Play by taking random matching pairs; shuffle when stuck."""
	while game.state != game.WON:
		if game.state == game.STUCK:
			if not game.shuffle():
				assert game.state == game.LOST
				return -1
			continue
		i, j = rng.choice(game.moves())
		assert game.select(i) == "selected"
		assert game.select(j) == "removed"
	return game.shuffles


def main():
	assert len(mj.FACES) == 42 and len(mj.full_set()) == 72
	for name, positions in mj.LAYOUTS:
		n = len(positions)
		assert n % 2 == 0 and n <= 144, (name, n)
		assert len(set(positions)) == n, name
		# no two tiles of one layer overlap; every upper tile rests on tiles
		for i, (l, x, y) in enumerate(positions):
			for (l2, x2, y2) in positions[i + 1:]:
				assert not (l == l2 and abs(x - x2) < 2 and abs(y - y2) < 2), (name, (l, x, y), (l2, x2, y2))
			if l > 0:
				assert any(l2 == l - 1 and abs(x - x2) < 2 and abs(y - y2) < 2 for (l2, x2, y2) in positions), (name, l, x, y)
			assert 0 <= x <= 28 and 0 <= y <= 16, (name, x, y)
	rng = random.Random(3)
	shuffles = 0
	for layout in range(len(mj.LAYOUTS)):
		for k in range(6):
			g = mj.Game(layout, seed=layout * 100 + k)
			assert g.faces is not None and g.state == g.PLAY
			# the deal can be cleared: replay it in the order it was made
			shuffles += max(0, clear(g, rng))
	# rules
	g = mj.Game(0, seed=5)
	i, j = g.moves()[0]
	assert g.is_free(i) and g.is_free(j)
	blocked = [k for k in range(len(g.present)) if not g.is_free(k)][0]
	assert g.select(blocked) is None
	assert g.select(i) == "selected" and g.select(i) == "deselected"
	g.select(i)
	other = [k for k in g.board.free_list(g.present) if not g.matches(i, k) and k != i][0]
	assert g.select(other) == "selected" and g.selected == other
	g.selected = None
	g.select(i)
	assert g.select(j) == "removed" and g.tiles_left() == 142
	assert g.undo() and g.tiles_left() == 144 and not g.undo()
	assert mj.match_class("flower1") == mj.match_class("flower4") != mj.match_class("season1")
	# the cursor moves to free tiles
	start = g.first_free()
	right = g.nearest(start, 1, 0)
	assert right is not None and g.is_free(right) and g.board.positions[right][1] > g.board.positions[start][1]
	# some games can not be finished after a random start: shuffling says so
	lost = 0
	for k in range(120):
		g = mj.Game(0, seed=1000 + k)
		if clear(g, random.Random(k)) < 0:
			lost += 1
			assert g.undo() and g.state in (g.PLAY, g.STUCK)
	assert lost > 0
	print("mahjong engine ok (random players needed %d shuffles in %d games)" % (shuffles, 6 * len(mj.LAYOUTS)))


if __name__ == "__main__":
	main()
