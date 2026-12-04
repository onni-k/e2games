# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - backgammon rules and computer player.
# Pure Python, no Enigma2 imports, so it can be tested on any machine.
#
# Points are numbered 1..24 from white's side: white moves 24 -> 1 and bears
# off from 1..6, black moves 1 -> 24 and bears off from 19..24.
# points[p] > 0: white checkers, < 0: black checkers.
# Moves are worked out "relative" to the player on turn: that player always
# moves from 24 towards 1, point 25 is the bar and 0 is off the board.

import random

WHITE, BLACK = 1, -1
BAR, OFF = 25, 0
CHECKERS = 15
START = {24: 2, 13: 5, 8: 3, 6: 5}          # each side's checkers, relative points
# chance (out of 36) that a checker this many pips away hits a single checker
HIT_CHANCE = (0, 11, 12, 14, 15, 15, 17, 6, 6, 5, 3, 2, 3, 0, 0, 1, 1, 0, 1, 0, 1, 0, 0, 0, 1)
LEVELS = ({"noise": 6.0}, {"noise": 0.0})


def rel_point(p, side):
	"""Board point number <-> relative point for side (it is its own inverse)."""
	if p in (BAR, OFF):
		return p
	return p if side == WHITE else 25 - p


class Position(object):
	def __init__(self):
		self.points = [0] * 26
		for p, n in START.items():
			self.points[p] += n
			self.points[25 - p] -= n
		self.bar = {WHITE: 0, BLACK: 0}
		self.off = {WHITE: 0, BLACK: 0}

	def copy(self):
		c = Position.__new__(Position)
		c.points = list(self.points)
		c.bar = dict(self.bar)
		c.off = dict(self.off)
		return c

	def key(self):
		return (tuple(self.points), self.bar[WHITE], self.bar[BLACK], self.off[WHITE], self.off[BLACK])

	def count(self, side, rel):
		"""Own checkers of side at relative point rel (25 = bar)."""
		if rel == BAR:
			return self.bar[side]
		n = self.points[rel_point(rel, side)] * side
		return n if n > 0 else 0

	def opponent_at(self, side, rel):
		n = -self.points[rel_point(rel, side)] * side
		return n if n > 0 else 0

	def pips(self, side):
		total = self.bar[side] * 25
		for rel in range(1, 25):
			total += self.count(side, rel) * rel
		return total

	def all_home(self, side):
		if self.bar[side]:
			return False
		for rel in range(7, 25):
			if self.count(side, rel):
				return False
		return True

	# ---- single checker moves ----------------------------------------------
	def single_moves(self, side, die):
		"""Relative (from, to) moves of one checker with one die."""
		out = []
		if self.bar[side]:
			to = 25 - die
			if self.opponent_at(side, to) <= 1:
				out.append((BAR, to))
			return out
		home = self.all_home(side)
		highest = 0
		if home:
			for rel in range(6, 0, -1):
				if self.count(side, rel):
					highest = rel
					break
		for rel in range(24, 0, -1):
			if not self.count(side, rel):
				continue
			to = rel - die
			if to >= 1:
				if self.opponent_at(side, to) <= 1:
					out.append((rel, to))
			elif home and (to == 0 or rel == highest):
				out.append((rel, OFF))
		return out

	def apply(self, side, move):
		"""Play relative move (from, to); returns True if it hit a checker."""
		frm, to = move
		if frm == BAR:
			self.bar[side] -= 1
		else:
			self.points[rel_point(frm, side)] -= side
		if to == OFF:
			self.off[side] += 1
			return False
		p = rel_point(to, side)
		hit = False
		if self.points[p] == -side:
			self.points[p] = 0
			self.bar[-side] += 1
			hit = True
		self.points[p] += side
		return hit

	def winner(self):
		for side in (WHITE, BLACK):
			if self.off[side] == CHECKERS:
				return side
		return None

	def win_value(self, winner):
		"""1 = single game, 2 = gammon, 3 = backgammon."""
		loser = -winner
		if self.off[loser]:
			return 1
		if self.bar[loser]:
			return 3
		for rel in range(19, 25):                 # loser still in the winner's home board
			if self.count(loser, rel):
				return 3
		return 2


def sequences(pos, side, dice):
	"""All legal ways to play the roll: list of tuples of (from, to, die).
	Uses as many dice as possible, and the larger die when only one can be used."""
	if dice[0] == dice[1]:
		orders = [[dice[0]] * 4]
	else:
		orders = [list(dice), [dice[1], dice[0]]]
	found = set()
	best = [0]

	def walk(p, left, done):
		moved = False
		if left:
			die = left[0]
			seen = set()
			for mv in p.single_moves(side, die):
				if mv in seen:
					continue
				seen.add(mv)
				q = p.copy()
				q.apply(side, mv)
				walk(q, left[1:], done + ((mv[0], mv[1], die),))
				moved = True
		if not moved:
			if len(done) > best[0]:
				best[0] = len(done)
			found.add(done)

	for order in orders:
		walk(pos, order, ())
	out = [s for s in found if len(s) == best[0]]
	if best[0] == 1 and dice[0] != dice[1]:
		big = max(dice)
		if any(s[0][2] == big for s in out):
			out = [s for s in out if s[0][2] == big]
	if best[0] == 0:
		return []
	return sorted(out)


def evaluate(pos, side):
	"""How good the position is for side (bigger is better)."""
	opp = -side
	if pos.off[side] == CHECKERS:
		return 10000.0
	my_pips, opp_pips = pos.pips(side), pos.pips(opp)
	# is there still contact (can the sides still hit each other)?
	my_back = 25 if pos.bar[side] else max([r for r in range(1, 25) if pos.count(side, r)] or [0])
	opp_back_rel = 0 if pos.bar[opp] else min([r for r in range(1, 25) if pos.opponent_at(side, r)] or [26])
	contact = my_back > opp_back_rel
	score = (opp_pips - my_pips) * 1.0
	score += pos.off[side] * 6.0 - pos.off[opp] * 2.0
	if not contact:
		# pure race: bear off and keep pips low
		return score * 2.0 + pos.off[side] * 4.0
	score -= pos.bar[side] * 12.0
	score += pos.bar[opp] * 10.0
	# made points, home board and blocks of points in a row
	run = 0
	for rel in range(1, 25):
		n = pos.count(side, rel)
		if n >= 2:
			value = 5.0 if rel <= 6 else (6.0 if rel == 7 else 2.5)
			if rel > 18:
				value = 1.5
			score += value
			run += 1
			score += run * 1.5
			if n > 4:
				score -= (n - 4) * 1.0        # too many checkers on one point
		else:
			run = 0
	# blots and the chance they are hit
	shooters = [(r, pos.opponent_at(side, r)) for r in range(1, 25) if pos.opponent_at(side, r)]
	for rel in range(1, 25):
		if pos.count(side, rel) != 1:
			continue
		chance = 0
		if pos.bar[opp]:
			chance += HIT_CHANCE[min(24, rel)] * 2 if rel <= 6 else 0
		for r, n in shooters:
			if r < rel:
				chance += HIT_CHANCE[rel - r]
		chance = min(chance, 36)
		# a hit blot loses its pips; worse when the opponent's home board is strong
		home = sum(1 for r in range(19, 25) if pos.opponent_at(side, r) >= 2)
		score -= chance / 36.0 * (25 - rel + 8 + home * 3) * 0.9
	return score


def best_sequence(pos, side, dice, level=1, rng=None):
	rng = rng or random.Random()
	options = sequences(pos, side, dice)
	if not options:
		return ()
	noise = LEVELS[max(0, min(level, len(LEVELS) - 1))]["noise"]
	best, best_v = options[0], None
	seen = {}
	for seq in options:
		q = pos.copy()
		for frm, to, die in seq:
			q.apply(side, (frm, to))
		k = q.key()
		if k not in seen:
			seen[k] = evaluate(q, side)
		v = seen[k] + (rng.uniform(-noise, noise) if noise else 0)
		if best_v is None or v > best_v:
			best, best_v = seq, v
	return best


class Game(object):
	"""A match: the player is WHITE; BLACK is the computer or player two."""
	OPENING, ROLL, MOVE, OVER = "opening", "roll", "move", "over"

	def __init__(self, level=1, two_players=False, rng=None):
		self.level = level
		self.two_players = two_players
		self.rng = rng or random.Random()
		self.score = {WHITE: 0, BLACK: 0}
		self.new_game()

	def new_game(self):
		self.pos = Position()
		self.turn = WHITE
		self.dice = ()               # the roll
		self.used = []               # moves played this turn (relative, with die)
		self.options = []            # legal sequences for this roll
		self.state = self.OPENING
		self.winner = None
		self.points_won = 0
		self.opening_dice = None

	def computer_turn(self):
		return not self.two_players and self.turn == BLACK and self.state in (self.ROLL, self.MOVE)

	def opening(self):
		"""Both roll one die; the higher starts and plays both dice."""
		while True:
			a, b = self.rng.randint(1, 6), self.rng.randint(1, 6)
			if a != b:
				break
		self.opening_dice = (a, b)
		self.turn = WHITE if a > b else BLACK
		self.start_turn((a, b))

	def roll(self):
		self.start_turn((self.rng.randint(1, 6), self.rng.randint(1, 6)))

	def start_turn(self, dice):
		self.dice = dice
		self.used = []
		self.start_pos = self.pos.copy()         # for taking back moves of this turn
		self.options = sequences(self.pos, self.turn, dice)
		self.state = self.MOVE

	def dice_left(self):
		"""Dice values not used yet this turn."""
		left = list(self.dice) * (2 if self.dice and self.dice[0] == self.dice[1] else 1)
		for frm, to, die in self.used:
			left.remove(die)
		return left

	def next_moves(self):
		"""Legal next (from, to, die) steps for the turn so far."""
		n = len(self.used)
		prefix = tuple(self.used)
		out = []
		for seq in self.options:
			if seq[:n] == prefix and len(seq) > n and seq[n] not in out:
				out.append(seq[n])
		return out

	def turn_done(self):
		return self.state == self.MOVE and not self.next_moves()

	def step(self, move):
		"""Play one (from, to, die) step; it must be in next_moves()."""
		if move not in self.next_moves():
			return False
		self.pos.apply(self.turn, move[:2])
		self.used.append(move)
		winner = self.pos.winner()
		if winner:
			self.state = self.OVER
			self.winner = winner
			self.points_won = self.pos.win_value(winner)
			self.score[winner] += self.points_won
		return True

	def undo_step(self):
		if not self.used or self.state != self.MOVE:
			return False
		moves = list(self.used)
		self.pos = self.start_pos.copy()
		self.used = []
		for m in moves[:-1]:
			self.pos.apply(self.turn, m[:2])
			self.used.append(m)
		return True

	def end_turn(self):
		if self.state == self.OVER:
			return
		self.turn = -self.turn
		self.dice = ()
		self.used = []
		self.options = []
		self.state = self.ROLL

	def computer_sequence(self):
		return best_sequence(self.pos, self.turn, self.dice, self.level, self.rng)
