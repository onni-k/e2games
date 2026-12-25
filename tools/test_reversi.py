#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import reversi_engine as re


def perft(me, other, depth):
	if not depth:
		return 1
	todo = re.moves(me, other)
	if not todo:
		return perft(other, me, depth - 1) if re.moves(other, me) else 1
	total = 0
	for s in re.squares(todo):
		change = re.turned(me, other, 1 << s)
		total += perft(other & ~change, me | change | 1 << s, depth - 1)
	return total


# the known numbers of games
g = re.Game()
assert [perft(g.discs[re.BLACK], g.discs[re.WHITE], d) for d in range(1, 7)] == [4, 12, 56, 244, 1396, 8200]
assert sorted(g.moves()) == [19, 26, 37, 44] and not g.play(0)
assert g.play(19) and g.count(re.BLACK) == 4 and g.count(re.WHITE) == 1 and g.side == re.WHITE
assert g.undo() and g.count(re.BLACK) == 2 and g.side == re.BLACK and not g.undo()

# a side without a move is passed over, and the game ends when nobody can move
g.discs = {re.BLACK: 0b1, re.WHITE: 0b10 | 0b10 << 8}
assert g.moves() == [2, 18] and g.play(2) and g.side == re.BLACK and g.passed == re.WHITE
g.discs = {re.BLACK: 0b111, re.WHITE: 0}
assert g.winner() == re.BLACK

wins = 0
for seed in range(20):
	g = re.Game(random.Random(seed))
	good = re.BLACK if seed % 2 else re.WHITE
	while g.winner() is None:
		total = g.count(re.BLACK) + g.count(re.WHITE)
		re.LEVELS = ((1, 9), (2, 9), (3, 9))
		assert g.play(g.bestMove(1) if g.side == good and total < 54 else g.rng.choice(g.moves()))
		assert g.count(re.BLACK) + g.count(re.WHITE) == total + 1
	wins += g.winner() == good
assert wins >= 17, wins
print("reversi engine ok, the computer won %d of 20 against random moves" % wins)
