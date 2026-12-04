#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Self-test for the chess rules and computer player.
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
import chess_engine as ce  # noqa: E402


def perft(pos, depth):
	if depth == 0:
		return 1
	n = 0
	for m in pos.legal_moves():
		pos.make(m)
		n += perft(pos, depth - 1)
		pos.unmake()
	return n


# move generator counts against well-known reference positions
P = ce.Position()
assert [perft(P, d) for d in (1, 2, 3)] == [20, 400, 8902]
assert P.fen() == ce.START_FEN
KIWI = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
P = ce.Position(KIWI)
assert [perft(P, d) for d in (1, 2)] == [48, 2039]
assert P.fen() == KIWI
P = ce.Position("8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1")
assert [perft(P, d) for d in (1, 2, 3)] == [14, 191, 2812]
P = ce.Position("r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1")
assert [perft(P, d) for d in (1, 2)] == [6, 264]

# notation, check, mate and draws
P = ce.Position()
for u in ("f2f3", "e7e5", "g2g4"):
	P.push(P.from_uci(u))
m = P.from_uci("d8h4")
assert P.san(m) == "Qh4#"
P.push(m)
assert P.result() == ("b", "mate")
P = ce.Position("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")
assert P.result() == ("draw", "stalemate")
assert ce.Position("8/8/4k3/8/8/3NK3/8/8 w - - 0 1").result() == ("draw", "material")
P = ce.Position()
for i in range(2):
	for u in ("g1f3", "g8f6", "f3g1", "f6g8"):
		P.push(P.from_uci(u))
assert P.result() == ("draw", "repetition")
P = ce.Position("4k3/8/8/8/8/8/8/R3K2R w KQ - 0 1")
assert P.san(P.from_uci("e1g1")) == "O-O" and P.san(P.from_uci("e1c1")) == "O-O-O"
P = ce.Position("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1")
m = P.from_uci("e5d6"); assert P.san(m) == "exd6"; P.push(m)
assert P.piece_at(3, 4) == "." and P.piece_at(3, 5) == "P"
P = ce.Position("4k3/1P6/8/8/8/8/8/4K3 w - - 0 1")
assert P.san(P.from_uci("b7b8q")) == "b8=Q+" and P.from_uci("b7b8n")
P = ce.Position("4k3/8/8/8/8/8/8/R4RK1 w - - 0 1")
assert P.san(P.from_uci("a1d1")) == "Rad1"
P = ce.Position("4k3/8/8/R7/8/8/8/R5K1 w - - 0 1")
assert P.san(P.from_uci("a1a3")) == "R1a3"

# the computer finds mate in one and wins material
P = ce.Position("6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1")
assert P.uci(ce.best_move(P, 1, random.Random(1))) == "d1d8"
P = ce.Position("4k3/8/8/3q4/8/8/8/3RK3 w - - 0 1")
assert P.uci(ce.best_move(P, 1, random.Random(1))) == "d1d5"
fen = P.fen()
ce.best_move(P, 2, random.Random(1), think_time=0.05)    # interrupted search leaves the position as it was
assert P.fen() == fen and not P.history

# time limit
P = ce.Position(KIWI)
t = time.time(); m = ce.best_move(P, 2, think_time=0.5); assert time.time() - t < 1.5 and m in P.legal_moves()

# the computer beats a random player
wins = 0
for seed in range(4):
	rng = random.Random(seed)
	P = ce.Position()
	for ply in range(300):
		if P.result():
			break
		if P.white:
			m = rng.choice(P.legal_moves())
		else:
			m = ce.best_move(P, 1, rng, think_time=0.15)
		P.push(m)
	wins += P.result() == ("b", "mate")
assert wins >= 3, wins
print("chess engine ok")
