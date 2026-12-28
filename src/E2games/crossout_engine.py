# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Cross Out, a number puzzle: a square of numbers with a sum at the end
# of each row and under each column.  Cross numbers out until the numbers that
# are left add up to the sums, in every row and every column.  A circle marks a
# number you are sure to keep.
# Pure Python, no Enigma2 imports.
import random

SIZES = (5, 4, 6, 7, 8, 3)    # the usual size first
BLANK, CROSS, KEEP = 0, 1, 2


class Game:
	def __init__(self, size=5, rng=None, seed=None):
		self.size = size
		self.rng = rng or random.Random(seed)
		n = size
		while True:
			self.numbers = [[self.rng.randint(1, 9) for _c in range(n)] for _r in range(n)]
			keep = [[self.rng.random() < 0.55 for _c in range(n)] for _r in range(n)]
			self.rowSums = [sum(self.numbers[r][c] for c in range(n) if keep[r][c]) for r in range(n)]
			self.colSums = [sum(self.numbers[r][c] for r in range(n) if keep[r][c]) for c in range(n)]
			crossed = sum(1 for r in range(n) for c in range(n) if not keep[r][c])
			if 0 < crossed < n * n:
				break
		self.answer = keep
		self.marks = [[BLANK] * n for _r in range(n)]
		self.moves = 0
		self.time = 0.0
		self.solved = False
		self.helped = 0

	def mark(self, r, c, what=None):
		"""Cross out, keep, or blank again; without `what` the next of the three."""
		if self.solved:
			return False
		now = self.marks[r][c]
		self.marks[r][c] = (now + 1) % 3 if what is None else (BLANK if now == what else what)
		self.moves += 1
		self.solved = self.check()
		return True

	def rowSum(self, r):
		"""The sum of the numbers of a row that are not crossed out."""
		return sum(self.numbers[r][c] for c in range(self.size) if self.marks[r][c] != CROSS)

	def colSum(self, c):
		return sum(self.numbers[r][c] for r in range(self.size) if self.marks[r][c] != CROSS)

	def rowDone(self, r):
		return self.rowSum(r) == self.rowSums[r]

	def colDone(self, c):
		return self.colSum(c) == self.colSums[c]

	def check(self):
		return all(self.rowDone(i) and self.colDone(i) for i in range(self.size))

	def fillRow(self, r):
		"""The numbers of a row that is right are all kept; with a sum of 0 all are crossed."""
		if self.solved:
			return
		for c in range(self.size):
			if self.marks[r][c] == BLANK:
				self.marks[r][c] = CROSS if self.rowSums[r] == 0 else KEEP if self.rowDone(r) else BLANK
		self.solved = self.check()

	def hint(self):
		"""One number of the answer is marked (a wrong mark is put right first)."""
		if self.solved:
			return None
		cells = [(r, c) for r in range(self.size) for c in range(self.size)]
		wrong = [(r, c) for r, c in cells if self.marks[r][c] != BLANK and (self.marks[r][c] == KEEP) != self.answer[r][c]]
		todo = wrong or [(r, c) for r, c in cells if self.marks[r][c] == BLANK]
		if not todo:
			return None
		r, c = self.rng.choice(todo)
		self.marks[r][c] = KEEP if self.answer[r][c] else CROSS
		self.helped += 1
		self.solved = self.check()
		return r, c
