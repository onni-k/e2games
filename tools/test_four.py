#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Self-test for the four in a row rules and computer player.
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
import four_engine as fe  # noqa: E402

R, Y = fe.RED, fe.YELLOW
assert len(fe.LINES) == 69


def board(*cols):
	b = fe.Board()
	for c, discs in enumerate(cols):
		for d in discs:
			b.drop(c, d)
	return b


# wins in every direction
assert board([R, R, R, R]).winner_line()[0] == R
assert board([R], [R], [R], [R]).winner_line()[0] == R
assert board([R], [Y, R], [Y, Y, R], [Y, Y, Y, R]).winner_line()[0] == R
assert board([Y, Y, Y, R], [Y, Y, R], [Y, R], [R]).winner_line()[0] == R
assert board([R, R, R], [Y, Y, Y]).winner_line() == (fe.EMPTY, None)
# wins_at matches a real drop
rng = random.Random(1)
for n in range(300):
	b = fe.Board(); disc = R
	while not b.full():
		c = rng.choice([c for c in range(fe.COLS) if b.can_drop(c)])
		w = b.wins_at(c, disc)
		b.drop(c, disc)
		assert w == (b.winner_line()[0] == disc), b.cols
		if w:
			break
		disc = fe.other(disc)

# the computer takes a win and blocks one on every level
for level in range(3):
	assert fe.best_move(board([Y, Y, Y], [R, R]), Y, level) == 0
	assert fe.best_move(board([R, R, R], [Y], [Y]), Y, level) == 0
	assert fe.best_move(board([], [R], [R], [R]), Y, level) in (0, 4)

# the normal and hard players beat a random player
for level in (1, 2):
	wins = 0
	for seed in range(10):
		rng = random.Random(seed)
		g = fe.Game(level=level, rng=rng)
		while g.state == g.PLAY:
			if g.turn == R:
				g.play(rng.choice([c for c in range(fe.COLS) if g.board.can_drop(c)]))
			else:
				g.play(g.computer_move(think_time=0.5))
		wins += g.winner == Y
	assert wins >= 9, (level, wins)

# thinking time is capped
b = fe.Board()
t = time.time(); c = fe.best_move(b, Y, 2, think_time=0.3); assert time.time() - t < 1.0 and b.can_drop(c)

# match flow: turns, full column, draw, stats, starting player alternates
g = fe.Game(two_players=True)
assert g.turn == R and not g.computer_turn()
for i in range(fe.ROWS):
	assert g.play(0) == i
assert g.play(0) is None and g.turn == R
g = fe.Game(level=0)
g.board = board([R, Y, R, Y, R, Y], [R, Y, R, Y, R, Y], [Y, R, Y, R, Y, R], [R, Y, R, Y, R, Y], [R, Y, R, Y, R, Y], [Y, R, Y, R, Y, R], [R, Y, R, Y, R])
assert g.board.winner_line()[0] == fe.EMPTY
g.turn = Y; g.play(6); assert g.state == g.OVER and g.winner == fe.EMPTY and g.stats["draw"] == 1
g.new_game(); assert g.turn == Y and g.computer_turn()
g.new_game(); assert g.turn == R
g.move_cursor(-4); assert g.cursor == 6
print("four in a row engine ok")
