# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Word Tiles: lay crossing words on a board of 15 x 15 squares.
# Pure Python, no Enigma2 imports.  A square is y * 15 + x, a tile a letter or
# "?" for a blank; on the board a blank is written as a small letter.
import random

try:
	from . import wordlist
except ImportError:                    # the tests
	import wordlist

SIZE, RACK, ALL_TILES = 15, 7, 50
LETTERS = wordlist.LETTERS   # older name; each game has the letters of its language
TILES = {                     # language: "letters: how many each, points" (as in the usual sets of each language)
	"de": (("E", 15, 1), ("N", 9, 1), ("S", 7, 1), ("IRTU", 6, 1), ("A", 5, 1), ("D", 4, 1), ("H", 4, 2), ("GLO", 3, 2), ("M", 4, 3), ("B", 2, 3),
		("WZ", 1, 3), ("CFK", 2, 4), ("P", 1, 4), ("\u00c4J\u00dcV", 1, 6), ("\u00d6X", 1, 8), ("QY", 1, 10), ("?", 2, 0)),
	"en": (("E", 12, 1), ("AI", 9, 1), ("O", 8, 1), ("NRT", 6, 1), ("LSU", 4, 1), ("D", 4, 2), ("G", 3, 2), ("BCMP", 2, 3), ("FHVWY", 2, 4), ("K", 1, 5),
		("JX", 1, 8), ("QZ", 1, 10), ("?", 2, 0)),
	"fi": (("AI", 10, 1), ("NT", 9, 1), ("E", 8, 1), ("S", 7, 1), ("KL", 5, 2), ("O\u00c4", 5, 2), ("U", 4, 3), ("M", 3, 3), ("HJPRVY", 2, 4),
		("D\u00d6", 1, 7), ("BFG", 1, 8), ("C", 1, 10), ("?", 2, 0)),
	"sv": (("ARST", 8, 1), ("E", 7, 1), ("N", 6, 1), ("DIL", 5, 1), ("O", 5, 2), ("GKM", 3, 2), ("H", 2, 2), ("F\u00c4V", 2, 3), ("U", 3, 4),
		("BP\u00c5\u00d6", 2, 4), ("JY", 1, 7), ("CX", 1, 8), ("Z", 1, 10), ("?", 2, 0)),
	"es": (("AE", 12, 1), ("O", 9, 1), ("R", 6, 1), ("IS", 6, 1), ("NLU", 5, 1), ("T", 4, 1), ("D", 5, 2), ("G", 2, 2), ("C", 5, 3), ("BMP", 2, 3),
		("H", 2, 4), ("FVY", 1, 4), ("Q", 1, 5), ("J\u00d1X", 1, 8), ("Z", 1, 10), ("?", 2, 0)),
	"it": (("O", 15, 1), ("A", 14, 1), ("I", 12, 1), ("E", 11, 1), ("CRST", 6, 2), ("LMN", 5, 3), ("U", 5, 3), ("BFPV", 3, 5), ("D", 3, 5),
		("G", 2, 8), ("H", 2, 8), ("Z", 2, 8), ("Q", 1, 10), ("?", 2, 0)),
	"pt": (("A", 14, 1), ("E", 11, 1), ("IO", 10, 1), ("S", 8, 1), ("U", 7, 1), ("MR", 6, 1), ("T", 5, 1), ("DL", 5, 2), ("CP", 4, 2), ("N", 4, 3),
		("B", 3, 3), ("\u00c7", 2, 3), ("FGHV", 2, 4), ("J", 2, 5), ("Q", 1, 6), ("XZ", 1, 8), ("?", 3, 0)),
	"el": (("\u0391", 12, 1), ("\u039f", 9, 1), ("\u0395\u0399\u03a4", 8, 1), ("\u0397\u03a3", 7, 1), ("\u039d", 6, 1), ("\u03a1", 5, 2),
		("\u039a\u03a0\u03a5", 4, 2), ("\u039b\u039c\u03a9", 3, 3), ("\u0393\u0394", 2, 4), ("\u0392\u03a6\u03a7", 1, 8),
		("\u0396\u0398\u039e\u03a8", 1, 10), ("?", 2, 0)),
}
_QUARTER = ("3..l...3", ".2...L..", "..2...l.", "l..2...l", "....2...", ".L...L..", "..l...l.", "3..l...2")       # 3, 2: word; L, l: letter times 3, 2
BONUS = [_QUARTER[min(y, 14 - y)][min(x, 14 - x)] for y in range(SIZE) for x in range(SIZE)]
MIDDLE = 7 * SIZE + 7
TARGETS = (13, 24, 999)       # points a move of the computer should bring
PLAY, OVER = "play", "over"


def values(language):
	return {c: points for letters, _n, points in TILES[language] for c in letters}


class Game:
	"""Player 0 is the person."""

	def __init__(self, language="en", computers=1, level=1, rng=None):
		self.rng = rng or random.Random()
		self.language, self.level = language, level
		self.letters = wordlist.ALPHABETS[language]
		self.players = computers + 1
		self.board = [""] * (SIZE * SIZE)
		self.bag = [c for letters, n, _points in TILES[language] for c in letters * n]
		self.rng.shuffle(self.bag)
		self.racks = [[] for p in range(self.players)]
		for p in range(self.players):
			self.fill(p)
		self.scores = [0] * self.players
		self.turn = self.rng.randrange(self.players)
		self.idle = 0                 # turns in a row without points
		self.state = PLAY
		self.last = None              # (player, "word" / "swap" / "pass", words, points)
		self.fresh = []               # the squares of the last move

	def fill(self, player):
		while len(self.racks[player]) < RACK and self.bag:
			self.racks[player].append(self.bag.pop())

	def winners(self):
		return [p for p in range(self.players) if self.scores[p] == max(self.scores)]

	# ---- checking a move ----------------------------------------------------------------
	def word(self, square, step, laid):
		"""The squares of the word through a square; step 1: across, 15: down."""
		def there(s):
			return self.board[s] or laid.get(s)

		def next_(s, way):
			n = s + way * step
			if not 0 <= n < SIZE * SIZE or (step == 1 and n // SIZE != s // SIZE):
				return None
			return n if there(n) else None
		start = square
		while next_(start, -1) is not None:
			start = next_(start, -1)
		found = [start]
		while next_(found[-1], 1) is not None:
			found.append(next_(found[-1], 1))
		return found

	def text(self, squares, laid):
		return "".join(self.board[s] or laid[s] for s in squares)

	def points(self, squares, laid):
		worth, total, times = values(self.language), 0, 1
		for s in squares:
			c = self.board[s] or laid[s]
			p = worth.get(c, 0)                       # small letters, the blanks, count nothing
			if s in laid:
				p *= {"L": 3, "l": 2}.get(BONUS[s], 1)
				times *= {"3": 3, "2": 2}.get(BONUS[s], 1)
			total += p
		return total * times

	def check(self, laid, words):
		"""laid = {square: letter}.  Gives (problem, [words], points); problem is None,
		"line", "gap", "middle", "touch" or a list of words that are not known."""
		if not laid:
			return "line", [], 0
		at = sorted(laid)
		across = len({s // SIZE for s in at}) == 1
		if not across and len({s % SIZE for s in at}) != 1:
			return "line", [], 0
		if len(at) == 1 and len(self.word(at[0], 1, laid)) == 1:
			across = False
		main = self.word(at[0], 1 if across else SIZE, laid)
		if not set(at) <= set(main):
			return "gap", [], 0
		crossing = [w for w in (self.word(s, SIZE if across else 1, laid) for s in at) if len(w) > 1]
		if not any(self.board):
			if MIDDLE not in laid:
				return "middle", [], 0
			if len(at) < 2:
				return "touch", [], 0
		elif len(main) == len(at) and not crossing:
			return "touch", [], 0
		found = ([main] if len(main) > 1 else []) + crossing
		texts = [self.text(w, laid).upper() for w in found]
		total = sum(self.points(w, laid) for w in found) + (ALL_TILES if len(at) == RACK else 0)
		unknown = [t for t in texts if t not in words]
		return (unknown or None), texts, total

	def play(self, laid, words):
		"""Lay tiles from the rack of the player on turn; gives the problem or None."""
		rack = list(self.racks[self.turn])
		for c in laid.values():
			tile = "?" if c.islower() else c
			if tile not in rack:
				return "line"
			rack.remove(tile)
		problem, texts, total = self.check(laid, words)
		if problem:
			return problem
		for s, c in laid.items():
			self.board[s] = c
		self.racks[self.turn] = rack
		self.fill(self.turn)
		self.scores[self.turn] += total
		self.fresh = sorted(laid)
		self.next("word", texts, total)
		return None

	def swap(self, tiles):
		"""Change tiles: only while there are seven in the bag."""
		if not tiles or len(self.bag) < RACK:
			return False
		rack = self.racks[self.turn]
		for t in tiles:
			rack.remove(t)
		self.fill(self.turn)
		self.bag += tiles
		self.rng.shuffle(self.bag)
		self.next("swap", [], len(tiles))
		return True

	def giveUpTurn(self):
		self.next("pass", [], 0)

	def next(self, what, texts, points):
		self.last = (self.turn, what, texts, points)
		self.idle = 0 if what == "word" and points else self.idle + 1
		if not self.racks[self.turn] or self.idle >= 2 * self.players:
			self.finish()
		else:
			self.turn = (self.turn + 1) % self.players

	def finish(self):
		worth = values(self.language)
		left = [sum(worth[t] for t in rack) for rack in self.racks]
		for p in range(self.players):
			self.scores[p] += -left[p] if self.racks[p] else sum(left)
		self.state = OVER

	# ---- the best words ---------------------------------------------------------------------
	def moves(self, words):
		"""Every move of the player on turn, bit by bit: a dict {square: letter}, or
		None now and then, so that the caller can take a break."""
		rack = self.racks[self.turn]
		LETTERS = self.letters        # noqa: N806
		counts = [0] * (len(LETTERS) + 1)                 # 0: the blanks
		for t in rack:
			counts[LETTERS.find(t) + 1] += 1
		empty = not any(self.board)
		lines = [(1, [y * SIZE + x for x in range(SIZE)]) for y in range(SIZE)] + [(SIZE, [y * SIZE + x for y in range(SIZE)]) for x in range(SIZE)]
		lines.sort(key=lambda line: -sum(1 for s in line[1] if self.board[s]))
		for step, line in lines:
			yield from self.lineMoves(words, step, line, counts, len(rack), empty)
			yield None

	def lineMoves(self, words, step, line, counts, tiles, empty):
		other = SIZE if step == 1 else 1
		LETTERS = self.letters        # noqa: N806
		have = [LETTERS.index(self.board[s].upper()) + 1 if self.board[s] else 0 for s in line]
		cross, anchor = [None] * SIZE, [False] * SIZE
		for i, s in enumerate(line):
			if have[i]:
				continue
			squares = self.word(s, other, {s: "-"})
			if len(squares) > 1:                          # the letters that make a word crosswise
				k = squares.index(s)
				head, tail = [self.text(part, {}).upper() for part in (squares[:k], squares[k + 1:])]
				cross[i] = {n for n in range(1, len(LETTERS) + 1) if (counts[n] or counts[0]) and head + LETTERS[n - 1] + tail in words}
				anchor[i] = True
			elif (i and have[i - 1]) or (i < SIZE - 1 and have[i + 1]):
				anchor[i] = True
			elif empty and s == MIDDLE:
				anchor[i] = True
		if not any(anchor):
			return
		edges, found, laid = words.edges, [], {}

		def go(i, node, touched, used):
			"""Go on with a word at place i of the line."""
			if i == SIZE or not node:
				return
			if have[i]:
				e = words.edge(node, have[i])
				if e:
					follow(i, e, touched, used)
				return
			if used == tiles or (not touched and not any(anchor[i:i + tiles - used])):
				return
			fits, touch = cross[i], touched or anchor[i]
			while True:
				e = edges[node]
				n = e & 31
				if (counts[n] or counts[0]) and (fits is None or n in fits):
					for blank in ((0,) if counts[n] else (1,)):
						k = 0 if blank else n
						counts[k] -= 1
						laid[line[i]] = LETTERS[n - 1].lower() if blank else LETTERS[n - 1]
						follow(i, e, touch, used + 1)
						del laid[line[i]]
						counts[k] += 1
				if e & 64:
					return
				node += 1

		def follow(i, e, touched, used):
			if e & 32 and touched and used and (i == SIZE - 1 or not have[i + 1]):
				found.append(dict(laid))
			go(i + 1, e >> 7, touched, used)

		for start in range(SIZE):
			if start and have[start - 1]:
				continue
			go(start, wordlist.ROOT, False, 0)
			if found:
				yield from found
				del found[:]
			else:
				yield None

	def value(self, laid, words):
		"""Points of a move from moves(), less something for a blank."""
		_problem, _texts, total = self.check(laid, words)
		return total, total - 12 * sum(1 for c in laid.values() if c.islower())

	def think(self, words, level=None):
		"""Better and better moves for the player on turn; () when there is none so far."""
		target = TARGETS[self.level if level is None else level]
		best = None
		yield ()
		for laid in self.moves(words):
			if laid:
				total, value = self.value(laid, words)
				rank = -abs(value - target), len(laid)
				if best is None or rank > best[0]:
					best = rank, laid
			yield best[1] if best else ()

	def computerPlays(self, laid, words):
		"""Do what think() has found; without a word change tiles or pass."""
		if laid:
			return self.play(laid, words)
		if len(self.bag) >= RACK:
			rack = list(self.racks[self.turn])
			self.rng.shuffle(rack)
			self.swap(rack[:5])
		else:
			self.giveUpTurn()
		return None
