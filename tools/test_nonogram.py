#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import time

import nonogram_engine as no

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games")

assert no.clue([0, 1, 1, 0, 1]) == (2, 1) and no.clue([0, 0]) == ()
assert no.logic([None] * 5, (4,)) == [None, 1, 1, 1, None] and no.logic([None] * 5, ()) == [0] * 5
assert no.logic([0, None, None], (3,)) is None and no.logic([1, None, None, None], (1, 1)) == [1, 0, None, None]

# against trying every line
rng = random.Random(1)
for k in range(400):
	n = rng.randint(1, 9)
	real = [rng.randint(0, 1) for i in range(n)]
	known = [v if rng.random() < 0.3 else None for v in real]
	fits = [line for line in ([m >> i & 1 for i in range(n)] for m in range(1 << n)) if no.clue(line) == no.clue(real) and all(b in (None, a) for a, b in zip(line, known))]
	want = [column[0] if len(set(column)) == 1 else None for column in zip(*fits)]
	assert no.logic(known, no.clue(real)) == want, (real, known)

pictures = no.load(FOLDER)
assert len(pictures) == 158
for picture in pictures:
	assert len({len(r) for r in picture}) == 1 and len(picture) <= 15 and len(picture[0]) <= 15 and no.solvable(picture)
	rows, columns = no.clues(picture)
	assert max(map(len, rows)) <= 8 and max(map(len, columns)) <= 5

# the tips alone solve a puzzle
for number in range(0, 158, 12):
	g = no.Game(pictures[number], number)
	g.set(0, 0, no.CROSS if pictures[number][0][0] else no.FILLED)
	while not g.won():
		assert g.hint()
	assert g.grid[0][0] != (no.CROSS if pictures[number][0][0] else no.FILLED)
	while g.undo():
		pass
	assert not any(any(r) for r in g.grid)

worst = 0
for size in (5, 10, 15):
	for seed in range(25):
		start = time.time()
		picture = no.randomPicture(size, random.Random(seed))
		worst = max(worst, time.time() - start)
		assert no.solvable(picture) and max(len(c) for c in no.clues(picture)[1]) <= no.MOST_RUNS
print("nonogram: PASS (%d pictures, random puzzle at most %d ms)" % (len(pictures), worst * 1000))
