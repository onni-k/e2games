# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - mahjong solitaire (tile matching).  Original rules code and
# layouts.  Pure Python, no Enigma2 imports, so it can be tested anywhere.
#
# Tiles lie in layers.  A tile is free when nothing lies on it and its left or
# its right side is open.  Two free tiles with the same picture can be taken
# away; any two flowers match, and any two seasons.  Deals are made by
# playing a random game backwards, so every deal can be cleared.

import random

# 34 kinds x 4, then 4 flowers and 4 seasons (one of each): 144 tiles
SUITS = ("dot", "bam", "chr")
KINDS = ["%s%d" % (s, n) for s in SUITS for n in range(1, 10)]
KINDS += ["wind_e", "wind_s", "wind_w", "wind_n", "dragon_r", "dragon_g", "dragon_w"]
FLOWERS = ["flower%d" % n for n in range(1, 5)]
SEASONS = ["season%d" % n for n in range(1, 5)]
FACES = KINDS + FLOWERS + SEASONS


def match_class(face):
	if face.startswith("flower"):
		return "flower"
	if face.startswith("season"):
		return "season"
	return face


def full_set():
	"""The 144 tiles as pairs that match: [(a, b), ...]."""
	pairs = []
	for k in KINDS:
		pairs += [(k, k), (k, k)]
	pairs += [(FLOWERS[0], FLOWERS[1]), (FLOWERS[2], FLOWERS[3])]
	pairs += [(SEASONS[0], SEASONS[1]), (SEASONS[2], SEASONS[3])]
	return pairs


# ---- layouts: (layer, x, y) in half tiles; a tile covers x..x+2, y..y+2 ----
def block(layer, x0, y0, cols, rows):
	return [(layer, x0 + 2 * c, y0 + 2 * r) for r in range(rows) for c in range(cols)]


def turtle():
	t = []
	for row, (first, n) in enumerate(((1, 12), (3, 8), (2, 10), (1, 12), (1, 12), (2, 10), (3, 8), (1, 12))):
		t += block(0, 2 * first, 2 * row, n, 1)
	t += [(0, 0, 7), (0, 26, 7), (0, 28, 7)]
	t += block(1, 8, 2, 6, 6)
	t += block(2, 10, 4, 4, 4)
	t += block(3, 12, 6, 2, 2)
	t += [(4, 13, 7)]
	return t


def pyramid():
	t = block(0, 4, 2, 10, 6)
	t += block(1, 5, 3, 8, 5)
	t += block(2, 8, 4, 6, 4)
	t += block(3, 10, 5, 4, 3)
	t += block(4, 13, 6, 2, 2)
	return t


def wall():
	t = block(0, 0, 4, 15, 4)
	t += block(1, 1, 5, 14, 3)
	t += block(2, 6, 6, 8, 2)
	t += block(3, 11, 7, 2, 1)
	return t


def fortress():
	t = []
	# four towers and walls between them
	for x, y in ((0, 0), (22, 0), (0, 10), (22, 10)):
		t += block(0, x, y, 3, 3)
		t += block(1, x + 1, y + 1, 2, 2)
		t += [(2, x + 2, y + 2)]
	t += block(0, 6, 2, 8, 1) + block(0, 6, 12, 8, 1)
	t += block(0, 2, 6, 1, 2) + block(0, 24, 6, 1, 2)
	t += block(0, 8, 6, 6, 2)
	t += block(1, 10, 7, 4, 1)
	return t


LAYOUTS = [("Turtle", turtle()), ("Pyramid", pyramid()), ("Wall", wall()), ("Fortress", fortress())]


class Board(object):
	def __init__(self, positions):
		self.positions = list(positions)
		self.index = dict((p, i) for i, p in enumerate(self.positions))
		n = len(self.positions)
		# neighbours worked out once
		self.above = [[] for i in range(n)]
		self.left = [[] for i in range(n)]
		self.right = [[] for i in range(n)]
		for i, (l, x, y) in enumerate(self.positions):
			for j, (l2, x2, y2) in enumerate(self.positions):
				if i == j or abs(y2 - y) >= 2:
					continue
				if l2 == l + 1 and abs(x2 - x) < 2:
					self.above[i].append(j)
				elif l2 == l and x2 - x == -2:
					self.left[i].append(j)
				elif l2 == l and x2 - x == 2:
					self.right[i].append(j)

	def free(self, i, present):
		if any(present[j] for j in self.above[i]):
			return False
		return not any(present[j] for j in self.left[i]) or not any(present[j] for j in self.right[i])

	def free_list(self, present):
		return [i for i in range(len(self.positions)) if present[i] and self.free(i, present)]


def solvable_deal(board, pairs, rng, present=None, tries=200):
	"""Faces for the positions (only those present) so that the deal can be
	cleared: take away random free pairs until empty, then put the tiles
	back in the same places."""
	if present is None:
		present = [True] * len(board.positions)
	for attempt in range(tries):
		left = list(present)
		faces = [None] * len(board.positions)
		order = list(pairs)
		rng.shuffle(order)
		ok = True
		for a, b in order:
			free = board.free_list(left)
			if len(free) < 2:
				ok = False
				break
			# prefer a pair that does not block itself
			i, j = rng.sample(free, 2)
			faces[i], faces[j] = a, b
			left[i] = left[j] = False
		if ok:
			return faces
	return None


class Game(object):
	PLAY, WON, STUCK, LOST = "play", "won", "stuck", "lost"

	def __init__(self, layout=0, seed=None):
		self.rng = random.Random(seed)
		self.layout = layout
		self.new_game(layout)

	def new_game(self, layout=None):
		if layout is not None:
			self.layout = layout % len(LAYOUTS)
		name, positions = LAYOUTS[self.layout]
		self.board = Board(positions)
		n = len(positions)
		pairs = full_set()
		self.rng.shuffle(pairs)
		pairs = pairs[:n // 2]
		self.faces = solvable_deal(self.board, pairs, self.rng)
		self.present = [True] * n
		self.selected = None
		self.history = []         # (i, j) taken pairs
		self.shuffles = 0
		self.time = 0.0
		self.update_state()

	def tiles_left(self):
		return sum(self.present)

	def is_free(self, i):
		return self.present[i] and self.board.free(i, self.present)

	def matches(self, i, j):
		return i != j and match_class(self.faces[i]) == match_class(self.faces[j])

	def moves(self):
		"""Pairs of free tiles that match."""
		groups = {}
		for i in self.board.free_list(self.present):
			groups.setdefault(match_class(self.faces[i]), []).append(i)
		out = []
		for tiles in groups.values():
			for a in range(len(tiles)):
				for b in range(a + 1, len(tiles)):
					out.append((tiles[a], tiles[b]))
		return out

	def update_state(self):
		if self.tiles_left() == 0:
			self.state = self.WON
		elif not self.moves():
			self.state = self.STUCK
		else:
			self.state = self.PLAY

	def select(self, i):
		"""Choose a tile: returns "removed", "selected", "deselected" or None."""
		if self.state == self.WON or not self.is_free(i):
			return None
		if self.selected is None:
			self.selected = i
			return "selected"
		if self.selected == i:
			self.selected = None
			return "deselected"
		if self.matches(self.selected, i):
			j = self.selected
			self.present[i] = self.present[j] = False
			self.history.append((j, i))
			self.selected = None
			self.update_state()
			return "removed"
		self.selected = i
		return "selected"

	def undo(self):
		if not self.history:
			return False
		i, j = self.history.pop()
		self.present[i] = self.present[j] = True
		self.selected = None
		self.update_state()
		return True

	def hint(self):
		m = self.moves()
		return m[0] if m else None

	def shuffle(self):
		"""Deal the tiles that are left again, so that they can be cleared."""
		idx = [i for i in range(len(self.present)) if self.present[i]]
		groups = {}
		for i in idx:
			groups.setdefault(match_class(self.faces[i]), []).append(self.faces[i])
		pairs = []
		for faces in groups.values():
			for k in range(0, len(faces), 2):
				pairs.append((faces[k], faces[k + 1]))
		faces = solvable_deal(self.board, pairs, self.rng, self.present)
		if faces is None:
			# the tiles that are left lie so that no deal can clear them
			# (for example two on top of each other): the game is lost
			self.state = self.LOST
			return False
		for i in idx:
			self.faces[i] = faces[i]
		self.selected = None
		self.history = []          # undo can not go back past a shuffle
		self.shuffles += 1
		self.update_state()
		return True

	def nearest(self, i, dx, dy):
		"""The free tile nearest to tile i in direction (dx, dy)."""
		l, x, y = self.board.positions[i]
		best = None
		for j in self.board.free_list(self.present):
			if j == i:
				continue
			l2, x2, y2 = self.board.positions[j]
			ex, ey = x2 - x - (l2 - l) * 0.2, y2 - y - (l2 - l) * 0.2
			along = ex * dx + ey * dy
			if along <= 0.5:
				continue
			side = abs(ex * dy - ey * dx)
			cost = along + side * 2.5
			if best is None or cost < best[0]:
				best = (cost, j)
		return None if best is None else best[1]

	def first_free(self):
		free = self.board.free_list(self.present)
		if not free:
			return None
		return min(free, key=lambda i: (self.board.positions[i][2], self.board.positions[i][1]))
