# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Nonogram: the numbers at the edge tell how long the filled runs of a
# row or column are.  Every puzzle can be solved by looking at single lines.
# Pure Python, no Enigma2 imports.  A line is a list: 1 filled, 0 empty, None unknown.
import os

EMPTY, FILLED, CROSS = 0, 1, 2
MOST_RUNS = 6                 # so many numbers fit above a column


def clue(line):
	"""The lengths of the filled runs."""
	found, n = [], 0
	for v in list(line) + [0]:
		if v:
			n += 1
		elif n:
			found.append(n)
			n = 0
	return tuple(found)


def logic(line, runs):
	"""What is sure in a line; None when it cannot be."""
	n, k = len(line), len(runs)
	# before[i][j]: the first i squares can hold the first j runs
	before = [[False] * (k + 1) for i in range(n + 1)]
	before[0][0] = True
	for i in range(1, n + 1):
		for j in range(k + 1):
			ok = line[i - 1] != 1 and before[i - 1][j]
			if not ok and j and runs[j - 1] <= i:
				r = runs[j - 1]
				if 0 not in line[i - r:i]:
					ok = (before[0][0] and j == 1) if i == r else line[i - r - 1] != 1 and before[i - r - 1][j - 1]
			before[i][j] = ok
	if not before[n][k]:
		return None
	can = [[False, False] for i in range(n)]
	seen, todo = set(), [(n, k)]
	while todo:                                    # all ways back
		i, j = todo.pop()
		if (i, j) in seen or not i:
			continue
		seen.add((i, j))
		if line[i - 1] != 1 and before[i - 1][j]:
			can[i - 1][0] = True
			todo.append((i - 1, j))
		if j and runs[j - 1] <= i:
			r = runs[j - 1]
			if 0 not in line[i - r:i]:
				if i == r and j == 1:
					ok = True
				else:
					ok = i > r and line[i - r - 1] != 1 and before[i - r - 1][j - 1]
				if ok:
					for x in range(i - r, i):
						can[x][1] = True
					if i > r:
						can[i - r - 1][0] = True
						todo.append((i - r - 1, j - 1))
	return [1 if one and not zero else 0 if zero and not one else None for zero, one in can]


def solve(rows, columns, grid=None):
	"""Fill in all that single lines tell; None when the numbers do not fit."""
	w, h = len(columns), len(rows)
	grid = [list(r) for r in grid] if grid else [[None] * w for y in range(h)]
	todo = [(0, y) for y in range(h)] + [(1, x) for x in range(w)]
	while todo:
		way, at = todo.pop()
		line = [grid[y][at] for y in range(h)] if way else grid[at]
		new = logic(line, columns[at] if way else rows[at])
		if new is None:
			return None
		for i, v in enumerate(new):
			if v is not None and line[i] is None:
				if way:
					grid[i][at] = v
				else:
					grid[at][i] = v
				if (1 - way, i) not in todo:
					todo.append((1 - way, i))
	return grid


def clues(picture):
	return [clue(r) for r in picture], [clue(c) for c in zip(*picture)]


def solvable(picture):
	grid = solve(*clues(picture))
	return grid is not None and all(None not in r for r in grid)


def randomPicture(size, rng):
	"""A puzzle that can be solved without guessing."""
	while True:
		share = rng.uniform(0.54, 0.66)
		picture = [[int(rng.random() < share) for x in range(size)] for y in range(size)]
		for k in range(3):                            # a few larger patches: easier, and nicer to look at
			x, y, r = rng.randrange(size), rng.randrange(size), rng.randint(1, max(1, size // 6))
			v = int(rng.random() < 0.6)
			for j in range(max(0, y - r), min(size, y + r + 1)):
				for i in range(max(0, x - r), min(size, x + r + 1)):
					picture[j][i] = v
		if all(any(r) for r in picture) and all(1 <= len(clue(c)) <= MOST_RUNS for c in zip(*picture)) and solvable(picture):
			return picture


def load(folder):
	"""The pictures in nonogram_pictures.txt: [[[0, 1, ...], ...], ...]"""
	pictures, now = [], []
	with open(os.path.join(folder, "nonogram_pictures.txt"), encoding="utf-8") as f:
		for line in f.read().split("\n") + [""]:
			line = line.strip()
			if line and line[0] in "#." and set(line) <= set("#."):
				now.append([int(c == "#") for c in line])
			elif now:
				pictures.append(now)
				now = []
	return pictures


class Game:
	def __init__(self, picture, number=None):
		self.picture = picture
		self.number = number          # which of the pictures, None: a random puzzle
		self.rows, self.columns = clues(picture)
		self.w, self.h = len(self.columns), len(self.rows)
		self.grid = [[EMPTY] * self.w for y in range(self.h)]
		self.past = []
		self.hints = 0

	def won(self):
		return [clue([v == FILLED for v in r]) for r in self.grid] == self.rows and [clue([v == FILLED for v in c]) for c in zip(*self.grid)] == self.columns

	def set(self, x, y, value):
		if self.grid[y][x] == value:
			return False
		self.past.append((x, y, self.grid[y][x]))
		del self.past[:-500]
		self.grid[y][x] = value
		return True

	def undo(self):
		if not self.past:
			return None
		x, y, value = self.past.pop()
		self.grid[y][x] = value
		return x, y

	def rowDone(self, y):
		return clue([v == FILLED for v in self.grid[y]]) == self.rows[y]

	def columnDone(self, x):
		return clue([r[x] == FILLED for r in self.grid]) == self.columns[x]

	def hint(self):
		"""Puts one square right: a wrong one first, else one that a line tells."""
		wrong = [(x, y) for y in range(self.h) for x in range(self.w) if self.grid[y][x] and (self.grid[y][x] == FILLED) != bool(self.picture[y][x])]
		if not wrong:
			known = [[{EMPTY: None, FILLED: 1, CROSS: 0}[v] for v in r] for r in self.grid]
			for way in range(2):
				for at in range(self.w if way else self.h):
					line = [r[at] for r in known] if way else known[at]
					new = logic(line, self.columns[at] if way else self.rows[at])
					wrong = wrong or [(at, i) if way else (i, at) for i, v in enumerate(new or ()) if v == 1 and line[i] is None]
		if not wrong:
			wrong = [(x, y) for y in range(self.h) for x in range(self.w) if self.picture[y][x] and self.grid[y][x] != FILLED]
		if not wrong:
			return None
		x, y = wrong[0]
		self.set(x, y, FILLED if self.picture[y][x] else CROSS)
		self.hints += 1
		return x, y
