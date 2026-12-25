# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Reversi rules and computer player.
# Pure Python, no Enigma2 imports.  The discs of a side are the bits of a
# number: bit 0 is the top left square, bit 63 the bottom right one.
import random
import time

BLACK, WHITE = 1, -1
LEVELS = ((1, 0.3), (3, 0.8), (8, 1.4))       # moves ahead, seconds
ALL = (1 << 64) - 1
NOT_LEFT, NOT_RIGHT = 0xfefefefefefefefe, 0x7f7f7f7f7f7f7f7f
WAYS = ((1, NOT_LEFT), (-1, NOT_RIGHT), (8, ALL), (-8, ALL), (9, NOT_LEFT), (7, NOT_RIGHT), (-7, NOT_LEFT), (-9, NOT_RIGHT))
CORNERS = 0x8100000000000081
NEXT = ((0, 0x0302), (7, 0xc040), (56, 0x0203000000000000), (63, 0x40c0000000000000))        # squares that give a corner away


def shift(b, way, mask):
	return ((b << way) if way > 0 else (b >> -way)) & mask & ALL


def moves(me, other):
	"""The squares where `me` can put a disc, as bits."""
	free, found = ~(me | other) & ALL, 0
	for way, mask in WAYS:
		line = shift(me, way, mask) & other
		for k in range(5):
			line |= shift(line, way, mask) & other
		found |= shift(line, way, mask) & free
	return found


def turned(me, other, square):
	"""The discs that turn over when `me` plays on a square (one bit)."""
	found = 0
	for way, mask in WAYS:
		line, at = 0, shift(square, way, mask)
		while at & other:
			line |= at
			at = shift(at, way, mask)
		if at & me:
			found |= line
	return found


def squares(bits):
	return [i for i in range(64) if bits >> i & 1]


def count(bits):
	return bin(bits).count("1")


def rate(me, other):
	"""How good the position is for `me`, who is on turn."""
	value = 25 * (count(me & CORNERS) - count(other & CORNERS))
	taken = me | other
	for corner, near in NEXT:
		if not taken >> corner & 1:
			value -= 8 * (count(me & near) - count(other & near))
	value += 4 * (count(moves(me, other)) - count(moves(other, me)))
	return value - (count(me) - count(other)) // 2          # few discs are good until the end


class TimeUp(Exception):
	pass


class Game:
	def __init__(self, rng=None):
		self.rng = rng or random.Random()
		self.discs = {BLACK: 1 << 28 | 1 << 35, WHITE: 1 << 27 | 1 << 36}
		self.side = BLACK
		self.past = []
		self.last = None
		self.passed = None            # the side that could not move

	def moves(self):
		return squares(moves(self.discs[self.side], self.discs[-self.side]))

	def play(self, square):
		if square not in self.moves():
			return False
		me, other = self.discs[self.side], self.discs[-self.side]
		self.past.append((me if self.side == BLACK else other, other if self.side == BLACK else me, self.side, self.last, self.passed))
		change = turned(me, other, 1 << square)
		self.discs = {self.side: me | change | 1 << square, -self.side: other & ~change}
		self.last = square
		self.passed = None
		self.side = -self.side
		if not self.moves():
			self.side = -self.side
			if self.moves():
				self.passed = -self.side
		return True

	def undo(self):
		if not self.past:
			return False
		black, white, self.side, self.last, self.passed = self.past.pop()
		self.discs = {BLACK: black, WHITE: white}
		return True

	def count(self, side):
		return count(self.discs[side])

	def winner(self):
		if self.moves():
			return None
		more = self.count(BLACK) - self.count(WHITE)
		return 0 if not more else BLACK if more > 0 else WHITE

	# ---- computer player ----------------------------------------------------------
	def search(self, me, other, depth, alpha, beta):
		self.nodes += 1
		if self.nodes % 64 == 0 and time.monotonic() > self.deadline:
			raise TimeUp()
		todo = moves(me, other)
		if not todo:
			if not moves(other, me):
				return 1000 * (count(me) - count(other))
			return -self.search(other, me, depth, -beta, -alpha)
		if depth <= 0:
			return rate(me, other)
		for square in sorted(squares(todo), key=lambda s: not CORNERS >> s & 1):
			change = turned(me, other, 1 << square)
			alpha = max(alpha, -self.search(other & ~change, me | change | 1 << square, depth - 1, -beta, -alpha))
			if alpha >= beta:
				break
		return alpha

	def bestMove(self, level=1):
		todo = self.moves()
		if len(todo) < 2:
			return todo[0] if todo else None
		self.rng.shuffle(todo)
		if level == 0 and self.rng.random() < 0.3:
			return todo[0]
		me, other = self.discs[self.side], self.discs[-self.side]
		depth, seconds = LEVELS[level]
		if level and 64 - count(me | other) <= (8, 10)[level - 1]:
			depth = 12                         # the end is played out
		self.nodes, self.deadline = 0, time.monotonic() + seconds
		best = todo[0]
		for d in range(1, depth + 1):
			alpha, found = -10 ** 9, None
			try:
				for square in todo:
					change = turned(me, other, 1 << square)
					value = -self.search(other & ~change, me | change | 1 << square, d - 1, -10 ** 9, -alpha)
					if value > alpha:
						alpha, found = value, square
			except TimeUp:
				break
			best = found
			todo.remove(best)
			todo.insert(0, best)
		return best
