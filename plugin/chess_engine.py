# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - chess rules and computer player.
# Pure Python, no Enigma2 imports, so it can be tested on any machine.
# The board is a 120-square "mailbox": a 10 x 12 list where the real 8 x 8
# squares are 21..98 and everything around them is off the board.
# Pieces: "PNBRQK" white, "pnbrqk" black, "." empty, " " off the board.

import random
import time

START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
N, S, E, W = -10, 10, 1, -1
DIRECTIONS = {
	"N": (N + N + E, N + N + W, S + S + E, S + S + W, E + E + N, E + E + S, W + W + N, W + W + S),
	"B": (N + E, N + W, S + E, S + W),
	"R": (N, S, E, W),
	"Q": (N, S, E, W, N + E, N + W, S + E, S + W),
	"K": (N, S, E, W, N + E, N + W, S + E, S + W),
}
SLIDES = {"N": False, "B": True, "R": True, "Q": True, "K": False}
VALUE = {"P": 100, "N": 320, "B": 330, "R": 500, "Q": 900, "K": 0}
MATE = 100000

# piece-square tables, from white's side, a8 first (bonus in centipawns)
PST = {
	"P": (0, 0, 0, 0, 0, 0, 0, 0,
		50, 50, 50, 50, 50, 50, 50, 50,
		10, 10, 20, 30, 30, 20, 10, 10,
		5, 5, 10, 25, 25, 10, 5, 5,
		0, 0, 0, 20, 20, 0, 0, 0,
		5, -5, -10, 0, 0, -10, -5, 5,
		5, 10, 10, -20, -20, 10, 10, 5,
		0, 0, 0, 0, 0, 0, 0, 0),
	"N": (-50, -40, -30, -30, -30, -30, -40, -50,
		-40, -20, 0, 0, 0, 0, -20, -40,
		-30, 0, 10, 15, 15, 10, 0, -30,
		-30, 5, 15, 20, 20, 15, 5, -30,
		-30, 0, 15, 20, 20, 15, 0, -30,
		-30, 5, 10, 15, 15, 10, 5, -30,
		-40, -20, 0, 5, 5, 0, -20, -40,
		-50, -40, -30, -30, -30, -30, -40, -50),
	"B": (-20, -10, -10, -10, -10, -10, -10, -20,
		-10, 0, 0, 0, 0, 0, 0, -10,
		-10, 0, 5, 10, 10, 5, 0, -10,
		-10, 5, 5, 10, 10, 5, 5, -10,
		-10, 0, 10, 10, 10, 10, 0, -10,
		-10, 10, 10, 10, 10, 10, 10, -10,
		-10, 5, 0, 0, 0, 0, 5, -10,
		-20, -10, -10, -10, -10, -10, -10, -20),
	"R": (0, 0, 0, 0, 0, 0, 0, 0,
		5, 10, 10, 10, 10, 10, 10, 5,
		-5, 0, 0, 0, 0, 0, 0, -5,
		-5, 0, 0, 0, 0, 0, 0, -5,
		-5, 0, 0, 0, 0, 0, 0, -5,
		-5, 0, 0, 0, 0, 0, 0, -5,
		-5, 0, 0, 0, 0, 0, 0, -5,
		0, 0, 0, 5, 5, 0, 0, 0),
	"Q": (-20, -10, -10, -5, -5, -10, -10, -20,
		-10, 0, 0, 0, 0, 0, 0, -10,
		-10, 0, 5, 5, 5, 5, 0, -10,
		-5, 0, 5, 5, 5, 5, 0, -5,
		0, 0, 5, 5, 5, 5, 0, -5,
		-10, 5, 5, 5, 5, 5, 0, -10,
		-10, 0, 5, 0, 0, 0, 0, -10,
		-20, -10, -10, -5, -5, -10, -10, -20),
	"K": (-30, -40, -40, -50, -50, -40, -40, -30,
		-30, -40, -40, -50, -50, -40, -40, -30,
		-30, -40, -40, -50, -50, -40, -40, -30,
		-30, -40, -40, -50, -50, -40, -40, -30,
		-20, -30, -30, -40, -40, -30, -30, -20,
		-10, -20, -20, -20, -20, -20, -20, -10,
		20, 20, 0, 0, 0, 0, 20, 20,
		20, 30, 10, 0, 0, 10, 30, 20),
	"K_END": (-50, -40, -30, -20, -20, -30, -40, -50,
		-30, -20, -10, 0, 0, -10, -20, -30,
		-30, -10, 20, 30, 30, 20, -10, -30,
		-30, -10, 30, 40, 40, 30, -10, -30,
		-30, -10, 30, 40, 40, 30, -10, -30,
		-30, -10, 20, 30, 30, 20, -10, -30,
		-30, -30, 0, 0, 0, 0, -30, -30,
		-50, -30, -30, -30, -30, -30, -30, -50),
}
# computer levels: search depth limit, thinking time and some randomness
LEVELS = ({"depth": 1, "time": 0.5, "noise": 60}, {"depth": 3, "time": 1.5, "noise": 10}, {"depth": 6, "time": 3.0, "noise": 0})


def square(col, row):
	"""Mailbox index of column 0..7 (a..h) and row 0..7 (rank 1..8)."""
	return 91 - row * 10 + col


def col_row(sq):
	return sq % 10 - 1, 9 - sq // 10


def name(sq):
	c, r = col_row(sq)
	return "abcdefgh"[c] + str(r + 1)


def parse_square(text):
	return square("abcdefgh".index(text[0]), int(text[1]) - 1)


def pst_index(sq, white):
	c, r = col_row(sq)
	return (7 - r) * 8 + c if white else r * 8 + c


def is_white(p):
	return p.isupper()


class Position(object):
	def __init__(self, fen=START_FEN):
		self.set_fen(fen)

	def set_fen(self, fen):
		parts = fen.split()
		self.board = [" "] * 120
		rows = parts[0].split("/")
		for i, row in enumerate(rows):
			c = 0
			for ch in row:
				if ch.isdigit():
					for k in range(int(ch)):
						self.board[square(c, 7 - i)] = "."
						c += 1
				else:
					self.board[square(c, 7 - i)] = ch
					c += 1
		self.white = parts[1] == "w"
		self.castling = "" if parts[2] == "-" else parts[2]
		self.ep = None if parts[3] == "-" else parse_square(parts[3])
		self.halfmove = int(parts[4]) if len(parts) > 4 else 0
		self.fullmove = int(parts[5]) if len(parts) > 5 else 1
		self.history = []
		self.seen = {}
		self.seen[self.key()] = 1

	def fen(self):
		rows = []
		for r in range(7, -1, -1):
			row, empty = "", 0
			for c in range(8):
				p = self.board[square(c, r)]
				if p == ".":
					empty += 1
				else:
					if empty:
						row += str(empty)
						empty = 0
					row += p
			if empty:
				row += str(empty)
			rows.append(row)
		return "%s %s %s %s %d %d" % ("/".join(rows), "w" if self.white else "b", self.castling or "-",
			name(self.ep) if self.ep else "-", self.halfmove, self.fullmove)

	def key(self):
		return ("".join(self.board), self.white, self.castling, self.ep)

	def piece_at(self, col, row):
		return self.board[square(col, row)]

	def king(self, white):
		k = "K" if white else "k"
		return self.board.index(k)

	# ---- attacks and moves -------------------------------------------------
	def attacked(self, sq, by_white):
		b = self.board
		# pawns
		if by_white:
			if b[sq + S + E] == "P" or b[sq + S + W] == "P":
				return True
		else:
			if b[sq + N + E] == "p" or b[sq + N + W] == "p":
				return True
		for kind in ("N", "K"):
			target = kind if by_white else kind.lower()
			for d in DIRECTIONS[kind]:
				if b[sq + d] == target:
					return True
		rook, bishop, queen = ("R", "B", "Q") if by_white else ("r", "b", "q")
		for d in DIRECTIONS["R"]:
			t = sq + d
			while b[t] == ".":
				t += d
			if b[t] == rook or b[t] == queen:
				return True
		for d in DIRECTIONS["B"]:
			t = sq + d
			while b[t] == ".":
				t += d
			if b[t] == bishop or b[t] == queen:
				return True
		return False

	def in_check(self, white=None):
		if white is None:
			white = self.white
		return self.attacked(self.king(white), not white)

	def pseudo_moves(self, captures_only=False):
		b = self.board
		white = self.white
		moves = []
		for sq in range(21, 99):
			p = b[sq]
			if p in ". " or is_white(p) != white:
				continue
			kind = p.upper()
			if kind == "P":
				fwd = N if white else S
				start_row = 1 if white else 6
				last_row = 7 if white else 0
				c, r = col_row(sq)
				t = sq + fwd
				if b[t] == "." and not captures_only:
					if col_row(t)[1] == last_row:
						for promo in "QRBN":
							moves.append((sq, t, promo))
					else:
						moves.append((sq, t, None))
						if r == start_row and b[t + fwd] == ".":
							moves.append((sq, t + fwd, None))
				elif b[t] == "." and col_row(t)[1] == last_row:
					moves.append((sq, t, "Q"))      # promotion counts as a forcing move
				for side in (E, W):
					t = sq + fwd + side
					q = b[t]
					if (q not in ". " and is_white(q) != white) or t == self.ep:
						if col_row(t)[1] == last_row:
							for promo in "QRBN":
								moves.append((sq, t, promo))
						else:
							moves.append((sq, t, None))
				continue
			for d in DIRECTIONS[kind]:
				t = sq + d
				while True:
					q = b[t]
					if q == " ":
						break
					if q == ".":
						if not captures_only:
							moves.append((sq, t, None))
					else:
						if is_white(q) != white:
							moves.append((sq, t, None))
						break
					if not SLIDES[kind]:
						break
					t += d
			if kind == "K" and not captures_only:
				self.castle_moves(sq, moves)
		return moves

	def castle_moves(self, sq, moves):
		b = self.board
		white = self.white
		home = 95 if white else 25
		if sq != home or self.attacked(sq, not white):
			return
		k, q = ("K", "Q") if white else ("k", "q")
		if k in self.castling and b[sq + 1] == "." and b[sq + 2] == "." and \
				not self.attacked(sq + 1, not white) and not self.attacked(sq + 2, not white):
			moves.append((sq, sq + 2, None))
		if q in self.castling and b[sq - 1] == "." and b[sq - 2] == "." and b[sq - 3] == "." and \
				not self.attacked(sq - 1, not white) and not self.attacked(sq - 2, not white):
			moves.append((sq, sq - 2, None))

	def make(self, move):
		frm, to, promo = move
		b = self.board
		p = b[frm]
		captured = b[to]
		ep_capture = None
		undo = (move, captured, self.castling, self.ep, self.halfmove, self.fullmove, None)
		kind = p.upper()
		if kind == "P" and to == self.ep:
			ep_capture = to + (S if self.white else N)
			captured = b[ep_capture]
			b[ep_capture] = "."
			undo = (move, ".", self.castling, self.ep, self.halfmove, self.fullmove, ep_capture)
		b[to] = p if not promo else (promo if self.white else promo.lower())
		b[frm] = "."
		if kind == "K" and abs(to - frm) == 2:
			if to > frm:
				b[frm + 1], b[frm + 3] = b[frm + 3], "."
			else:
				b[frm - 1], b[frm - 4] = b[frm - 4], "."
		# castling rights
		rights = self.castling
		if rights:
			for sq_, flags in ((95, "KQ"), (25, "kq"), (98, "K"), (91, "Q"), (28, "k"), (21, "q")):
				if frm == sq_ or to == sq_:
					for f in flags:
						rights = rights.replace(f, "")
			self.castling = rights
		self.ep = (frm + to) // 2 if kind == "P" and abs(to - frm) == 20 else None
		self.halfmove = 0 if kind == "P" or captured != "." else self.halfmove + 1
		if not self.white:
			self.fullmove += 1
		self.white = not self.white
		self.history.append(undo)
		return captured

	def unmake(self):
		move, captured, castling, ep, halfmove, fullmove, ep_capture = self.history.pop()
		frm, to, promo = move
		b = self.board
		self.white = not self.white
		p = b[to]
		if promo:
			p = "P" if self.white else "p"
		b[frm] = p
		b[to] = captured
		if ep_capture:
			b[ep_capture] = "p" if self.white else "P"
		if p.upper() == "K" and abs(to - frm) == 2:
			if to > frm:
				b[frm + 3], b[frm + 1] = b[frm + 1], "."
			else:
				b[frm - 4], b[frm - 1] = b[frm - 1], "."
		self.castling, self.ep, self.halfmove, self.fullmove = castling, ep, halfmove, fullmove

	def legal_moves(self):
		out = []
		white = self.white
		for m in self.pseudo_moves():
			self.make(m)
			if not self.attacked(self.king(white), not white):
				out.append(m)
			self.unmake()
		return out

	# ---- game level: play, repetition, results ------------------------------
	def push(self, move):
		"""Play a legal move in the real game (keeps the repetition count)."""
		san = self.san(move)
		self.make(move)
		k = self.key()
		self.seen[k] = self.seen.get(k, 0) + 1
		return san

	def pop(self):
		k = self.key()
		self.seen[k] -= 1
		if not self.seen[k]:
			del self.seen[k]
		self.unmake()

	def insufficient(self):
		pieces = [p for p in self.board if p not in ". "]
		others = [p for p in pieces if p.upper() != "K"]
		if not others:
			return True
		if len(others) == 1 and others[0].upper() in "NB":
			return True
		return False

	def result(self):
		"""None while the game goes on, else (winner, reason); winner "w", "b" or "draw"."""
		if not self.legal_moves():
			if self.in_check():
				return ("b" if self.white else "w", "mate")
			return ("draw", "stalemate")
		if self.insufficient():
			return ("draw", "material")
		if self.halfmove >= 100:
			return ("draw", "fifty")
		if self.seen.get(self.key(), 0) >= 3:
			return ("draw", "repetition")
		return None

	def san(self, move):
		"""Standard algebraic notation of a legal move (before it is played)."""
		frm, to, promo = move
		p = self.board[frm]
		kind = p.upper()
		if kind == "K" and abs(to - frm) == 2:
			text = "O-O" if to > frm else "O-O-O"
		else:
			capture = self.board[to] != "." or (kind == "P" and to == self.ep)
			if kind == "P":
				text = (name(frm)[0] + "x" if capture else "") + name(to)
				if promo:
					text += "=" + promo
			else:
				text = kind
				others = [m for m in self.legal_moves() if m[1] == to and m[0] != frm and self.board[m[0]] == p]
				if others:
					same_col = any(col_row(m[0])[0] == col_row(frm)[0] for m in others)
					same_row = any(col_row(m[0])[1] == col_row(frm)[1] for m in others)
					if not same_col:
						text += name(frm)[0]
					elif not same_row:
						text += name(frm)[1]
					else:
						text += name(frm)
				text += ("x" if capture else "") + name(to)
		self.make(move)
		if self.in_check():
			text += "#" if not self.legal_moves() else "+"
		self.unmake()
		return text

	def uci(self, move):
		return name(move[0]) + name(move[1]) + (move[2].lower() if move[2] else "")

	def from_uci(self, text):
		frm, to = parse_square(text[:2]), parse_square(text[2:4])
		promo = text[4].upper() if len(text) > 4 else None
		for m in self.legal_moves():
			if m[0] == frm and m[1] == to and m[2] == promo:
				return m
		return None

	# ---- evaluation ----------------------------------------------------------
	def evaluate(self):
		"""Score in centipawns for the side to move."""
		b = self.board
		score = 0
		material = 0
		for sq in range(21, 99):
			p = b[sq]
			if p in ". " or p in "Kk":
				continue
			if p.upper() != "P":
				material += VALUE[p.upper()]
		endgame = material <= 2600
		for sq in range(21, 99):
			p = b[sq]
			if p in ". ":
				continue
			white = is_white(p)
			kind = p.upper()
			table = PST["K_END"] if kind == "K" and endgame else PST[kind]
			v = VALUE[kind] + table[pst_index(sq, white)]
			score += v if white else -v
		return score if self.white else -score


class TimeUp(Exception):
	pass


class Searcher(object):
	def __init__(self, pos, deadline, rng, noise=0):
		self.pos = pos
		self.deadline = deadline
		self.rng = rng
		self.noise = noise
		self.nodes = 0
		self.killers = {}

	def order(self, moves, ply, best=None):
		b = self.pos.board
		killers = self.killers.get(ply, ())

		def score(m):
			if m == best:
				return 100000
			s = 0
			if b[m[1]] != ".":
				s = 10000 + VALUE[b[m[1]].upper()] * 10 - VALUE[b[m[0]].upper()] // 10
			elif m[2]:
				s = 9000
			elif m in killers:
				s = 5000
			return s
		return sorted(moves, key=score, reverse=True)

	def tick(self):
		self.nodes += 1
		if self.nodes & 511 == 0 and time.time() > self.deadline:
			raise TimeUp()

	def quiesce(self, alpha, beta, depth=0):
		self.tick()
		pos = self.pos
		stand = pos.evaluate()
		if stand >= beta:
			return beta
		if stand > alpha:
			alpha = stand
		if depth > 6:
			return alpha
		white = pos.white
		for m in self.order(pos.pseudo_moves(captures_only=True), 99):
			pos.make(m)
			if pos.attacked(pos.king(white), not white):
				pos.unmake()
				continue
			v = -self.quiesce(-beta, -alpha, depth + 1)
			pos.unmake()
			if v >= beta:
				return beta
			if v > alpha:
				alpha = v
		return alpha

	def search(self, depth, alpha, beta, ply, best=None):
		self.tick()
		pos = self.pos
		if ply and (pos.halfmove >= 100 or pos.seen.get(pos.key(), 0) >= 2):
			return 0, None
		in_check = pos.in_check()
		if in_check:
			depth += 1
		if depth <= 0:
			return self.quiesce(alpha, beta), None
		white = pos.white
		best_move = None
		legal = 0
		for m in self.order(pos.pseudo_moves(), ply, best):
			pos.make(m)
			if pos.attacked(pos.king(white), not white):
				pos.unmake()
				continue
			legal += 1
			# (if time runs out the caller restores the position from a copy)
			k = pos.key()
			pos.seen[k] = pos.seen.get(k, 0) + 1
			if ply == 0 and self.noise:
				# easier levels: exact value of every first move, plus a little chance
				v = -self.search(depth - 1, -MATE * 2, MATE * 2, ply + 1)[0]
				v += self.rng.randint(-self.noise, self.noise)
			else:
				v = -self.search(depth - 1, -beta, -alpha, ply + 1)[0]
			pos.seen[k] -= 1
			if not pos.seen[k]:
				del pos.seen[k]
			pos.unmake()
			if v > alpha:
				alpha = v
				best_move = m
				if v >= beta:
					if pos.board[m[1]] == ".":
						ks = self.killers.setdefault(ply, [])
						if m not in ks:
							ks.insert(0, m)
							del ks[2:]
					return beta, m
		if not legal:
			return (-MATE + ply if in_check else 0), None
		return alpha, best_move


def best_move(pos, level=1, rng=None, think_time=None):
	"""Move for the computer to play in pos (a legal move), or None if there is none."""
	rng = rng or random.Random()
	moves = pos.legal_moves()
	if not moves:
		return None
	if len(moves) == 1:
		return moves[0]
	conf = LEVELS[max(0, min(level, len(LEVELS) - 1))]
	limit = conf["time"] if think_time is None else think_time
	searcher = Searcher(pos, time.time() + limit, rng, conf["noise"])
	best = rng.choice(moves)
	saved = (list(pos.board), pos.white, pos.castling, pos.ep, pos.halfmove, pos.fullmove, len(pos.history), dict(pos.seen))
	for depth in range(1, conf["depth"] + 1):
		try:
			value, move = searcher.search(depth, -MATE * 2, MATE * 2, 0, best)
		except TimeUp:
			# put the position back exactly as it was
			pos.board, pos.white, pos.castling, pos.ep, pos.halfmove, pos.fullmove = list(saved[0]), saved[1], saved[2], saved[3], saved[4], saved[5]
			del pos.history[saved[6]:]
			pos.seen = saved[7]
			break
		if move:
			best = move
		if abs(value) >= MATE - 100:
			break
	return best
