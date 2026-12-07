# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Sea Battle: sink the other side's fleet on a 10 x 10 sea.
# Ships may not touch each other, not even at the corners. A hit gives
# another shot; the water round a sunk ship is marked automatically.
# Pure Python, no Enigma2 imports, so it can be tested on any machine.

import random

SIZE = 10
FLEET = (5, 4, 3, 3, 2)
MISS, HIT, AROUND = "miss", "hit", "around"
LEVELS = ("easy", "normal")


def neighbours(cell, diagonal=True):
	c, r = cell
	for dc in (-1, 0, 1):
		for dr in (-1, 0, 1):
			if (dc or dr) and (diagonal or not (dc and dr)):
				n = (c + dc, r + dr)
				if 0 <= n[0] < SIZE and 0 <= n[1] < SIZE:
					yield n


def ship_cells(length, c, r, horizontal):
	return [(c + i, r) if horizontal else (c, r + i) for i in range(length)]


class Ship(object):
	def __init__(self, cells):
		self.cells = list(cells)
		self.hits = set()

	@property
	def horizontal(self):
		return len(self.cells) < 2 or self.cells[0][1] == self.cells[1][1]

	def sunk(self):
		return len(self.hits) == len(self.cells)


class Board(object):
	def __init__(self):
		self.ships = []
		self.shots = {}             # cell -> MISS / HIT / AROUND

	def ship_at(self, cell):
		for s in self.ships:
			if cell in s.cells:
				return s
		return None

	def can_place(self, length, c, r, horizontal, ignore=None):
		cells = ship_cells(length, c, r, horizontal)
		if not all(0 <= x < SIZE and 0 <= y < SIZE for x, y in cells):
			return False
		taken = set()
		for s in self.ships:
			if s is ignore:
				continue
			for cell in s.cells:
				taken.add(cell)
				taken.update(neighbours(cell))
		return not any(cell in taken for cell in cells)

	def place(self, length, c, r, horizontal):
		if not self.can_place(length, c, r, horizontal):
			return None
		ship = Ship(ship_cells(length, c, r, horizontal))
		self.ships.append(ship)
		return ship

	def place_random(self, rng, fleet=FLEET):
		while True:
			self.ships = []
			ok = True
			for length in fleet:
				spots = [(c, r, h) for h in (True, False) for c in range(SIZE) for r in range(SIZE) if self.can_place(length, c, r, h)]
				if not spots:
					ok = False
					break
				self.place(length, *rng.choice(spots))
			if ok:
				return

	def fire(self, cell):
		"""MISS, HIT or "sunk"; None if the cell was already shot at."""
		if cell in self.shots or not (0 <= cell[0] < SIZE and 0 <= cell[1] < SIZE):
			return None
		ship = self.ship_at(cell)
		if ship is None:
			self.shots[cell] = MISS
			return MISS
		self.shots[cell] = HIT
		ship.hits.add(cell)
		if ship.sunk():
			for part in ship.cells:
				for n in neighbours(part):
					if n not in self.shots:
						self.shots[n] = AROUND
			return "sunk"
		return HIT

	def all_sunk(self):
		return bool(self.ships) and all(s.sunk() for s in self.ships)

	def afloat(self):
		return [len(s.cells) for s in self.ships if not s.sunk()]


class Game(object):
	"""The person (0) places a fleet and shoots at the computer's sea (1)."""
	PLACE, PLAY, OVER = "place", "play", "over"

	def __init__(self, level=1, rng=None):
		self.level = level
		self.rng = rng or random.Random()
		self.wins = [0, 0]
		self.new_game()

	def new_game(self):
		self.boards = [Board(), Board()]   # boards[0] = your sea, boards[1] = the computer's sea
		self.boards[1].place_random(self.rng)
		self.state = self.PLACE
		self.placing = 0                   # index in FLEET of the ship being placed
		self.turn = 0
		self.winner = None
		self.last = [None, None]           # last shot result of each side

	# ---- placing your fleet -----------------------------------------------
	def place_next(self, c, r, horizontal):
		if self.state != self.PLACE:
			return False
		if not self.boards[0].place(FLEET[self.placing], c, r, horizontal):
			return False
		self.placing += 1
		if self.placing == len(FLEET):
			self.start()
		return True

	def undo_place(self):
		if self.state == self.PLACE and self.boards[0].ships:
			self.boards[0].ships.pop()
			self.placing -= 1

	def place_all_random(self):
		if self.state == self.PLACE:
			self.boards[0].place_random(self.rng)
			self.placing = len(FLEET)
			self.start()

	def start(self):
		self.state = self.PLAY
		self.turn = self.rng.randrange(2)

	# ---- shooting -------------------------------------------------------
	def shoot(self, cell):
		"""The side on turn shoots at the other's sea."""
		if self.state != self.PLAY:
			return None
		target = self.boards[1 - self.turn]
		result = target.fire(cell)
		if result is None:
			return None
		self.last[self.turn] = (cell, result)
		if target.all_sunk():
			self.state = self.OVER
			self.winner = self.turn
			self.wins[self.turn] += 1
		elif result == MISS:
			self.turn = 1 - self.turn       # a hit or a sinking gives another shot
		return result

	# ---- computer -------------------------------------------------------
	def computer_target(self):
		board = self.boards[0]
		shots = board.shots
		open_hits = [cell for cell, v in shots.items() if v == HIT and not board.ship_at(cell).sunk()]
		free = [(c, r) for r in range(SIZE) for c in range(SIZE) if (c, r) not in shots]
		if self.level == 0:
			if open_hits:
				near = [n for h in open_hits for n in neighbours(h, diagonal=False) if n not in shots]
				if near:
					return self.rng.choice(near)
			return self.rng.choice(free)
		# normal: count how many ways the ships still afloat could lie on each cell
		weight = dict((cell, 0) for cell in free)
		blocked = set(cell for cell, v in shots.items() if v != HIT)
		blocked.update(cell for cell, v in shots.items() if v == HIT and board.ship_at(cell).sunk())
		for length in board.afloat():
			for horizontal in (True, False):
				for c in range(SIZE):
					for r in range(SIZE):
						cells = ship_cells(length, c, r, horizontal)
						if not all(0 <= x < SIZE and 0 <= y < SIZE for x, y in cells):
							continue
						if any(cell in blocked for cell in cells):
							continue
						covered = sum(1 for cell in cells if cell in open_hits)
						if open_hits and not covered:
							continue
						bonus = 1 + 20 * covered
						for cell in cells:
							if cell in weight:
								weight[cell] += bonus
		best = max(weight.values()) if weight else 0
		choices = [cell for cell, w in weight.items() if w == best]
		if not best:
			return self.rng.choice(free)
		return self.rng.choice(choices)
