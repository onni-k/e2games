# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Crocodile Camp: the crocodiles of the lake want to get to your tent.
# Put stones on the grass to wall the camp in; after every stone each crocodile
# comes one square nearer (through the grass and the water, never through trees
# or stones).  When no crocodile can get to the tent any more, the camp is safe:
# the bigger the land within the walls, the better.  A crocodile at the tent
# ends the game.
# Pure Python, no Enigma2 imports.
import random
from collections import deque

COLS, ROWS = 14, 10
GRASS, TREE, WATER, STONE, TENT = ".", "T", "~", "#", "A"
PLAY, SAFE, EATEN = "play", "safe", "eaten"
STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


class Game:
	def __init__(self, seed=None, crocs=4, rng=None):
		self.seed = seed
		self.rng = rng or random.Random(seed)
		for _tries in range(500):
			if self.make(crocs):
				break
		self.state = PLAY
		self.history = []
		self.stones = 0
		self.check()

	# ---- the land --------------------------------------------------------------------------
	def make(self, crocs):
		rng = self.rng
		grid = [[GRASS] * COLS for _r in range(ROWS)]
		for _k in range(rng.randint(3, 5)):                          # ponds, most at the edges
			edge = rng.randrange(4)
			x = {0: 0, 1: COLS - 1}.get(edge, rng.randrange(COLS))
			y = {2: 0, 3: ROWS - 1}.get(edge, rng.randrange(ROWS))
			for _s in range(rng.randint(4, 9)):
				grid[y][x] = WATER
				dx, dy = rng.choice(STEPS)
				x, y = max(0, min(COLS - 1, x + dx)), max(0, min(ROWS - 1, y + dy))
		for _k in range(rng.randint(16, 26)):
			x, y = rng.randrange(COLS), rng.randrange(ROWS)
			if grid[y][x] == GRASS:
				grid[y][x] = TREE
		tx, ty = rng.randint(4, COLS - 5), rng.randint(3, ROWS - 4)
		for y in range(ty - 1, ty + 2):
			for x in range(tx - 1, tx + 2):
				grid[y][x] = GRASS
		grid[ty][tx] = TENT
		self.grid, self.tent = grid, (tx, ty)
		far = self.distances()
		water = [(x, y) for y in range(ROWS) for x in range(COLS) if grid[y][x] == WATER and far.get((x, y), 0) >= 6]
		if len(water) < crocs:
			return False
		self.crocs = rng.sample(water, crocs)
		return all(c in far for c in self.crocs)

	def at(self, x, y):
		return self.grid[y][x]

	def inside(self, x, y):
		return 0 <= x < COLS and 0 <= y < ROWS

	def distances(self):
		"""The number of steps from every square to the tent, for a crocodile."""
		start = self.tent
		far = {start: 0}
		todo = deque([start])
		while todo:
			x, y = todo.popleft()
			for dx, dy in STEPS:
				nx, ny = x + dx, y + dy
				if self.inside(nx, ny) and (nx, ny) not in far and self.grid[ny][nx] in (GRASS, WATER):
					far[(nx, ny)] = far[(x, y)] + 1
					todo.append((nx, ny))
		return far

	def camp(self):
		"""The squares on the side of the tent (where a crocodile could not come from outside)."""
		return set(self.distances())

	def area(self):
		"""The land within the walls: the squares of grass on the side of the tent."""
		return len([1 for x, y in self.camp() if self.grid[y][x] in (GRASS, TENT)])

	# ---- moves ------------------------------------------------------------------------------
	def canPlace(self, x, y):
		return self.state == PLAY and self.inside(x, y) and self.grid[y][x] == GRASS and (x, y) not in self.crocs

	def place(self, x, y):
		if not self.canPlace(x, y):
			return False
		self.history.append((x, y, list(self.crocs)))
		self.grid[y][x] = STONE
		self.stones += 1
		self.moveCrocs()
		self.check()
		return True

	def moveCrocs(self):
		far = self.distances()
		taken = set(self.crocs)
		moved = []
		for i, (x, y) in enumerate(self.crocs):
			if (x, y) not in far:
				moved.append((x, y))
				continue
			best = None
			for dx, dy in STEPS:
				nx, ny = x + dx, y + dy
				d = far.get((nx, ny))
				if d is not None and d < far[(x, y)] and ((nx, ny) not in taken or (nx, ny) == self.tent):
					if best is None or d < best[0]:
						best = (d, (nx, ny))
			if best:
				taken.discard((x, y))
				taken.add(best[1])
				moved.append(best[1])
			else:
				moved.append((x, y))
		self.crocs = moved

	def check(self):
		far = self.distances()
		if self.tent in self.crocs:
			self.state = EATEN
		elif not any(c in far for c in self.crocs):
			self.state = SAFE
		else:
			self.state = PLAY

	def undo(self):
		if not self.history or self.state == SAFE:
			return False
		x, y, crocs = self.history.pop()
		self.grid[y][x] = GRASS
		self.crocs = crocs
		self.stones -= 1
		self.state = PLAY
		self.check()
		return True

	def danger(self):
		"""Steps the nearest crocodile still needs to the tent (None: safe)."""
		far = self.distances()
		steps = [far[c] for c in self.crocs if c in far]
		return min(steps) if steps else None
