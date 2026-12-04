# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - four in a row rules and computer player.
# Pure Python, no Enigma2 imports, so it can be tested on any machine.
# The board is a list of COLS columns, each a list of discs from the bottom up;
# a disc is 1 (red, the player) or 2 (yellow, the computer or player two).

import random
import time

COLS, ROWS = 7, 6
EMPTY, RED, YELLOW = 0, 1, 2
WIN_SCORE = 1000000
# computer levels: search depth and how often an easy player makes a random move
LEVELS = ({"depth": 2, "blunder": 0.25}, {"depth": 4, "blunder": 0.0}, {"depth": 8, "blunder": 0.0})
THINK_TIME = 1.2              # seconds the computer may think at most
CENTRE_ORDER = (3, 2, 4, 1, 5, 0, 6)


def other(disc):
	return YELLOW if disc == RED else RED


def lines():
	"""Every group of four cells in a row, as (column, row) lists."""
	out = []
	for c in range(COLS):
		for r in range(ROWS):
			for dc, dr in ((1, 0), (0, 1), (1, 1), (1, -1)):
				cells = [(c + i * dc, r + i * dr) for i in range(4)]
				if all(0 <= x < COLS and 0 <= y < ROWS for x, y in cells):
					out.append(cells)
	return out


LINES = lines()


class Board(object):
	def __init__(self):
		self.cols = [[] for i in range(COLS)]
		self.moves = []

	def copy(self):
		b = Board()
		b.cols = [list(c) for c in self.cols]
		b.moves = list(self.moves)
		return b

	def at(self, c, r):
		col = self.cols[c]
		return col[r] if r < len(col) else EMPTY

	def can_drop(self, c):
		return 0 <= c < COLS and len(self.cols[c]) < ROWS

	def drop(self, c, disc):
		"""Drop a disc; returns the row it lands in."""
		self.cols[c].append(disc)
		self.moves.append(c)
		return len(self.cols[c]) - 1

	def undo(self):
		c = self.moves.pop()
		self.cols[c].pop()

	def full(self):
		return len(self.moves) == COLS * ROWS

	def winner_line(self):
		"""(disc, four cells) for a finished line, or (EMPTY, None)."""
		for cells in LINES:
			d = self.at(*cells[0])
			if d and all(self.at(x, y) == d for x, y in cells[1:]):
				return d, cells
		return EMPTY, None

	def wins_at(self, c, disc):
		"""True if dropping disc into column c makes four."""
		r = len(self.cols[c])
		for dc, dr in ((1, 0), (0, 1), (1, 1), (1, -1)):
			n = 1
			for sign in (1, -1):
				x, y = c + sign * dc, r + sign * dr
				while 0 <= x < COLS and 0 <= y < ROWS and self.at(x, y) == disc:
					n += 1
					x += sign * dc
					y += sign * dr
			if n >= 4:
				return True
		return False

	def score(self, disc):
		"""Heuristic value of the position for disc."""
		total = 0
		opp = other(disc)
		for c in range(COLS):
			total += 3 * sum(1 for d in self.cols[c] if d == disc) * (3 - abs(3 - c)) // 3
		for cells in LINES:
			mine = theirs = 0
			for x, y in cells:
				d = self.at(x, y)
				if d == disc:
					mine += 1
				elif d == opp:
					theirs += 1
			if mine and not theirs:
				total += (0, 1, 5, 40)[mine]
			elif theirs and not mine:
				total -= (0, 1, 6, 60)[theirs]
		return total


class TimeUp(Exception):
	pass


def best_move(board, disc, level=1, rng=None, think_time=THINK_TIME):
	"""Column for the computer to play."""
	rng = rng or random.Random()
	options = [c for c in CENTRE_ORDER if board.can_drop(c)]
	if not options:
		return None
	opp = other(disc)
	# always take a win and always block a win, even on the easy level
	for c in options:
		if board.wins_at(c, disc):
			return c
	for c in options:
		if board.wins_at(c, opp):
			return c
	conf = LEVELS[max(0, min(level, len(LEVELS) - 1))]
	if conf["blunder"] and rng.random() < conf["blunder"]:
		return rng.choice(options)
	deadline = time.time() + think_time
	best = options[0]
	# iterative deepening: keep the result of the deepest search that finished
	for depth in range(1, conf["depth"] + 1):
		try:
			value, move = _search(board.copy(), disc, depth, -WIN_SCORE * 2, WIN_SCORE * 2, deadline, rng)
		except TimeUp:
			break
		if move is not None:
			best = move
		if value >= WIN_SCORE // 2:
			break
	return best


def _search(board, disc, depth, alpha, beta, deadline, rng):
	if time.time() > deadline:
		raise TimeUp()
	options = [c for c in CENTRE_ORDER if board.can_drop(c)]
	for c in options:
		if board.wins_at(c, disc):
			return WIN_SCORE + depth, c          # sooner wins are better
	if not options:
		return 0, None
	if depth == 0:
		return board.score(disc), None
	best_value, best_move_ = -WIN_SCORE * 2, options[0]
	for c in options:
		board.drop(c, disc)
		value = -_search(board, other(disc), depth - 1, -beta, -alpha, deadline, rng)[0]
		board.undo()
		if value > best_value or (value == best_value and rng.random() < 0.3):
			best_value, best_move_ = value, c
		alpha = max(alpha, value)
		if alpha >= beta:
			break
	return best_value, best_move_


class Game(object):
	"""One match: the player is RED; YELLOW is the computer or player two."""
	PLAY, OVER = "play", "over"

	def __init__(self, level=1, two_players=False, rng=None):
		self.level = level
		self.two_players = two_players
		self.rng = rng or random.Random()
		self.first = RED
		self.stats = {"win": 0, "loss": 0, "draw": 0}
		self.new_game(first=RED)

	def new_game(self, first=None):
		self.board = Board()
		self.first = first if first is not None else other(self.first)   # take turns to start
		self.turn = self.first
		self.cursor = 3
		self.state = self.PLAY
		self.winner = EMPTY
		self.line = None
		self.last = None            # (column, row) of the latest disc

	def computer_turn(self):
		return not self.two_players and self.turn == YELLOW and self.state == self.PLAY

	def move_cursor(self, step):
		self.cursor = (self.cursor + step) % COLS

	def play(self, column):
		"""Drop the current player's disc; returns the row or None if not allowed."""
		if self.state != self.PLAY or not self.board.can_drop(column):
			return None
		disc = self.turn
		row = self.board.drop(column, disc)
		self.last = (column, row)
		winner, line = self.board.winner_line()
		if winner:
			self.state, self.winner, self.line = self.OVER, winner, line
			self.count(winner)
		elif self.board.full():
			self.state = self.OVER
			self.count(EMPTY)
		else:
			self.turn = other(disc)
		return row

	def count(self, winner):
		if self.two_players:
			return
		key = "draw" if winner == EMPTY else ("win" if winner == RED else "loss")
		self.stats[key] += 1

	def computer_move(self, think_time=THINK_TIME):
		return best_move(self.board, YELLOW, self.level, self.rng, think_time)
