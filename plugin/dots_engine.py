# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - "Connect Dots": join each pair of dots of one colour with a line.
# Lines go from square to square (not diagonally) and may not cross; a
# perfect solution fills every square.  Original rules code and puzzle
# generator.  Pure Python, no Enigma2 imports, so it can be tested anywhere.
#
# Puzzles are made by laying one random path through every square of the
# grid and cutting it into pieces: the ends of the pieces are the dots, so
# every puzzle can be solved and filled.

import random

SIZES = (5, 6, 7, 8, 9, 10)
MAX_COLOURS = 12
COLOURS = ("#e53935", "#1e88e5", "#43a047", "#fdd835", "#fb8c00", "#00bcd4",
	"#d81b60", "#8d6e63", "#8e24aa", "#eeeeee", "#c0ca33", "#f48fb1")
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def colours_for(n):
	return n if n < 9 else n + 1


def hamiltonian(n, rng, steps=None):
	"""A random path through every square: a snake, mixed by "backbite" moves."""
	path = []
	for r in range(n):
		row = [(c, r) for c in range(n)]
		path += row if r % 2 == 0 else row[::-1]
	steps = steps or 25 * n * n
	for k in range(steps):
		if rng.random() < 0.5:
			path.reverse()
		# backbite at the end: join the end to a neighbour and reverse the tail
		end = path[-1]
		pos = dict((p, i) for i, p in enumerate(path))
		nbrs = [(end[0] + dx, end[1] + dy) for dx, dy in DIRS]
		nbrs = [q for q in nbrs if q in pos and pos[q] != len(path) - 2]
		if not nbrs:
			continue
		q = rng.choice(nbrs)
		i = pos[q]
		path[i + 1:] = path[i + 1:][::-1]
	return path


def cut(path, k, rng, shortest=3):
	"""Cut the path into k pieces of at least `shortest` squares."""
	n = len(path)
	for attempt in range(200):
		points = sorted(rng.sample(range(shortest, n - shortest + 1), k - 1))
		bounds = [0] + points + [n]
		if all(bounds[i + 1] - bounds[i] >= shortest for i in range(k)):
			return [path[bounds[i]:bounds[i + 1]] for i in range(k)]
	size = n // k
	return [path[i * size:(i + 1) * size if i < k - 1 else n] for i in range(k)]


def neighbours(a, b):
	return abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1


def good_piece(piece):
	"""A piece whose two ends touch, or that touches itself a lot, makes a
	dull or ambiguous puzzle."""
	if neighbours(piece[0], piece[-1]):
		return False
	return True


def make_puzzle(n, number):
	"""Puzzle `number` of size n: (solution pieces, dots)."""
	rng = random.Random(n * 100003 + number * 7919 + 17)
	k = colours_for(n)
	for attempt in range(60):
		path = hamiltonian(n, rng)
		pieces = cut(path, k, rng, max(3, n * n // (k * 2)))
		if all(good_piece(p) for p in pieces):
			break
	dots = [(p[0], p[-1]) for p in pieces]
	return pieces, dots


class Game(object):
	PLAY, SOLVED = "play", "solved"

	def __init__(self, size=5, number=0):
		self.new_puzzle(size, number)

	def new_puzzle(self, size, number):
		self.n = size
		self.number = number
		self.solution, self.dots = make_puzzle(size, number)
		self.colours = len(self.dots)
		self.dot_at = {}
		for c, (a, b) in enumerate(self.dots):
			self.dot_at[a] = c
			self.dot_at[b] = c
		self.paths = [[] for c in range(self.colours)]   # squares in order, from a dot
		self.pen = None            # colour being drawn
		self.cursor = self.dots[0][0]
		self.moves = 0
		self.hints = 0
		self.state = self.PLAY

	# ---- questions -----------------------------------------------------
	def owner(self, cell):
		"""The colour whose line goes through the square (or None)."""
		for c, p in enumerate(self.paths):
			if cell in p:
				return c
		return None

	def connected(self, c):
		p = self.paths[c]
		a, b = self.dots[c]
		return len(p) >= 2 and set((p[0], p[-1])) == set((a, b))

	def connected_count(self):
		return sum(1 for c in range(self.colours) if self.connected(c))

	def filled(self):
		cells = set(self.dot_at)
		for p in self.paths:
			cells.update(p)
		return len(cells)

	def fill_percent(self):
		return int(100 * self.filled() / float(self.n * self.n))

	def inside(self, cell):
		return 0 <= cell[0] < self.n and 0 <= cell[1] < self.n

	# ---- changes ---------------------------------------------------------
	def cut_from(self, c, cell):
		"""Shorten line c so that it ends before `cell`."""
		p = self.paths[c]
		if cell in p:
			del p[p.index(cell):]
		if len(p) == 1:
			# a lone dot without line
			del p[:]

	def press(self):
		"""OK on the cursor: start or stop drawing."""
		if self.state != self.PLAY:
			return
		cell = self.cursor
		if self.pen is not None:
			self.pen = None
			return
		if cell in self.dot_at:
			c = self.dot_at[cell]
			# start a new line from this dot
			self.paths[c] = [cell]
			self.pen = c
			return
		c = self.owner(cell)
		if c is not None:
			# go on from this square: cut what comes after it
			p = self.paths[c]
			del p[p.index(cell) + 1:]
			self.pen = c

	def move(self, dx, dy):
		"""Move the cursor; while drawing, the line follows."""
		if self.state != self.PLAY:
			return False
		nxt = (self.cursor[0] + dx, self.cursor[1] + dy)
		if not self.inside(nxt):
			return False
		if self.pen is None:
			self.cursor = nxt
			return True
		c = self.pen
		p = self.paths[c]
		if self.connected(c) and nxt not in p:
			# a finished line can only be pulled back
			return False
		if nxt in p:
			# going back along the line takes it back
			del p[p.index(nxt) + 1:]
			self.cursor = nxt
			return True
		if nxt in self.dot_at and self.dot_at[nxt] != c:
			return False          # another colour's dot
		if nxt in self.dot_at and nxt == p[0]:
			return False
		other = self.owner(nxt)
		if other is not None and other != c:
			self.cut_from(other, nxt)
		p.append(nxt)
		self.cursor = nxt
		self.moves += 1
		if nxt in self.dot_at:
			# reached the other dot: the line is done
			self.pen = None
			self.check()
		return True

	def clear(self, c=None):
		"""Take away a colour's line (the one under the cursor or being drawn)."""
		if c is None:
			c = self.pen if self.pen is not None else self.dot_at.get(self.cursor, self.owner(self.cursor))
		if c is None:
			return False
		self.paths[c] = []
		if self.pen == c:
			self.pen = None
		return True

	def hint(self):
		"""Draw the solution line of one colour that is not right yet."""
		for c in range(self.colours):
			sol = self.solution[c]
			if self.paths[c] != sol and self.paths[c] != sol[::-1]:
				for cell in sol:
					other = self.owner(cell)
					if other is not None and other != c:
						self.cut_from(other, cell)
				self.paths[c] = list(sol)
				self.pen = None
				self.hints += 1
				self.cursor = sol[-1]
				self.check()
				return c
		return None

	def check(self):
		if all(self.connected(c) for c in range(self.colours)) and self.filled() == self.n * self.n:
			self.state = self.SOLVED
			self.pen = None
		return self.state == self.SOLVED
