# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - sliding puzzle: put the tiles in order by sliding them into the
# empty square.  Pure Python, no Enigma2 imports, so it can be tested anywhere.
# Puzzles are mixed with random legal moves, so every one can be solved.

import random

SIZES = (3, 4, 5)
MOVES = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}


class Game(object):
	PLAY, SOLVED = "play", "solved"

	def __init__(self, size=4, seed=None):
		self.rng = random.Random(seed)
		self.new_game(size)

	def new_game(self, size=None):
		if size is not None:
			self.n = size
		n = self.n
		self.tiles = list(range(1, n * n)) + [0]
		self.mix()
		self.moves = 0
		self.time = 0.0
		self.started = False
		self.state = self.PLAY
		self.last = None          # (tile, from cell, to cell) of the last slide

	def mix(self):
		n = self.n
		steps = 40 * n * n
		back = None
		for k in range(steps):
			options = [d for d in MOVES.values() if d != back and self.can_slide(d)]
			d = self.rng.choice(options)
			self.slide(d, count=False)
			back = (-d[0], -d[1])
		if self.solved():
			self.mix()

	def empty(self):
		i = self.tiles.index(0)
		return i % self.n, i // self.n

	def can_slide(self, d):
		"""Can a tile move in direction d into the empty square?"""
		ex, ey = self.empty()
		tx, ty = ex - d[0], ey - d[1]
		return 0 <= tx < self.n and 0 <= ty < self.n

	def slide(self, d, count=True):
		if not self.can_slide(d):
			return None
		n = self.n
		ex, ey = self.empty()
		tx, ty = ex - d[0], ey - d[1]
		a, b = ty * n + tx, ey * n + ex
		tile = self.tiles[a]
		self.tiles[a], self.tiles[b] = 0, tile
		if count:
			self.moves += 1
			self.started = True
			self.last = (tile, (tx, ty), (ex, ey))
			if self.solved():
				self.state = self.SOLVED
		return tile

	def slide_name(self, name):
		if self.state != self.PLAY:
			return None
		return self.slide(MOVES[name])

	def click(self, x, y):
		"""Slide the tile at x, y (and any between it and the gap) if it is
		in the gap's row or column.  Returns the number of tiles moved."""
		ex, ey = self.empty()
		if (x, y) == (ex, ey) or (x != ex and y != ey) or self.state != self.PLAY:
			return 0
		d = ((ex > x) - (ex < x), (ey > y) - (ey < y))
		count = 0
		while self.empty() != (x, y):
			self.slide(d)
			count += 1
		return count

	def solved(self):
		return self.tiles == list(range(1, self.n * self.n)) + [0]

	def position(self, tile):
		i = self.tiles.index(tile)
		return i % self.n, i // self.n

	def correct(self):
		return sum(1 for i, t in enumerate(self.tiles) if t and t == i + 1)
