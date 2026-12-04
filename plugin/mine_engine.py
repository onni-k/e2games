# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - "Diamond Mine": a digging game in the style of the classic
# rocks-and-diamonds games.  Original rules code, graphics and caves.
# Pure Python, no Enigma2 imports, so it can be tested on any machine.
#
# The cave is a grid of single-letter cells; the world moves in steps
# (TICK seconds).  The grid is scanned from the top left each step.

import random

TICK = 0.15                  # seconds per game step
EMPTY, DIRT, WALL, STEEL, ROCK, GEM, EXIT, PLAYER, FIREFLY, BUTTERFLY, BOOM = " .#WO*XPFBE"
ROUND = (ROCK, GEM, WALL)   # things a rock or gem rolls off
CREATURES = (FIREFLY, BUTTERFLY)
UP, RIGHT, DOWN, LEFT = 0, 1, 2, 3
DIRS = ((-1, 0), (0, 1), (1, 0), (0, -1))
LIVES = 3
GEM_POINTS, EXTRA_GEM_POINTS = 10, 20
BOOM_STEPS = 3
DEATH_DELAY = 1.5            # seconds before the cave restarts
WIN_DELAY = 1.5

# Caves are made from a seed, like the classic games did.  Every value is
# deliberate: rock/gem density, creatures, walls (row, col, length, "h"/"v"),
# quota (gems needed to open the exit) and time in seconds.
CAVES = [
	{"seed": 11, "rocks": 0.10, "gems": 0.06, "fireflies": 0, "butterflies": 0,
		"walls": [(7, 6, 14, "h"), (14, 18, 16, "h")], "quota": 12, "time": 150},
	{"seed": 23, "rocks": 0.14, "gems": 0.06, "fireflies": 1, "butterflies": 0,
		"walls": [(6, 4, 12, "h"), (12, 20, 14, "h"), (4, 28, 10, "v")], "quota": 15, "time": 150},
	{"seed": 37, "rocks": 0.16, "gems": 0.05, "fireflies": 2, "butterflies": 0,
		"walls": [(5, 10, 20, "h"), (10, 3, 12, "h"), (15, 18, 18, "h"), (6, 30, 12, "v")], "quota": 18, "time": 160},
	{"seed": 41, "rocks": 0.12, "gems": 0.03, "fireflies": 0, "butterflies": 2,
		"walls": [(8, 6, 26, "h"), (14, 6, 26, "h")], "quota": 20, "time": 160},
	{"seed": 53, "rocks": 0.20, "gems": 0.06, "fireflies": 2, "butterflies": 1,
		"walls": [(4, 8, 8, "v"), (4, 18, 10, "v"), (4, 28, 12, "v"), (17, 4, 30, "h")], "quota": 22, "time": 170},
	{"seed": 67, "rocks": 0.22, "gems": 0.05, "fireflies": 3, "butterflies": 0,
		"walls": [(6, 2, 16, "h"), (6, 22, 16, "h"), (12, 10, 20, "h"), (18, 2, 16, "h")], "quota": 24, "time": 170},
	{"seed": 71, "rocks": 0.18, "gems": 0.04, "fireflies": 1, "butterflies": 3,
		"walls": [(5, 5, 30, "h"), (5, 5, 12, "v"), (5, 34, 12, "v"), (16, 5, 30, "h")], "quota": 28, "time": 180},
	{"seed": 83, "rocks": 0.25, "gems": 0.06, "fireflies": 3, "butterflies": 1,
		"walls": [(3, 12, 14, "v"), (3, 26, 14, "v"), (10, 2, 8, "h"), (10, 30, 8, "h")], "quota": 30, "time": 180},
	{"seed": 97, "rocks": 0.27, "gems": 0.06, "fireflies": 4, "butterflies": 2,
		"walls": [(6, 3, 34, "h"), (12, 3, 34, "h"), (18, 3, 34, "h")], "quota": 34, "time": 190},
	{"seed": 101, "rocks": 0.30, "gems": 0.07, "fireflies": 4, "butterflies": 3,
		"walls": [(4, 6, 6, "v"), (4, 14, 10, "v"), (4, 22, 14, "v"), (4, 30, 10, "v"), (19, 6, 28, "h")], "quota": 40, "time": 200},
]
WIDTH, HEIGHT = 40, 22


def build_cave(number):
	"""Return (rows, start, exit) for a cave; rows is a list of lists of cells."""
	spec = CAVES[number]
	rng = random.Random(spec["seed"])
	rows = [[DIRT] * WIDTH for r in range(HEIGHT)]
	for r in range(HEIGHT):
		for c in range(WIDTH):
			if r in (0, HEIGHT - 1) or c in (0, WIDTH - 1):
				rows[r][c] = STEEL
				continue
			x = rng.random()
			if x < spec["rocks"]:
				rows[r][c] = ROCK
			elif x < spec["rocks"] + spec["gems"]:
				rows[r][c] = GEM
			elif x < spec["rocks"] + spec["gems"] + 0.03:
				rows[r][c] = EMPTY
	for r0, c0, length, way in spec["walls"]:
		gap = 2 + int(rng.random() * (length - 4)) if length >= 10 else -1   # one way through long walls
		for i in range(length):
			r, c = (r0, c0 + i) if way == "h" else (r0 + i, c0)
			if 0 < r < HEIGHT - 1 and 0 < c < WIDTH - 1:
				rows[r][c] = DIRT if i == gap else WALL
	start = (2, 2)
	exit_pos = (HEIGHT - 3, WIDTH - 3)
	# safe start: nothing that can fall on the player in the first steps
	for r in range(1, 5):
		for c in range(1, 5):
			if rows[r][c] in (ROCK, GEM, WALL):
				rows[r][c] = DIRT
	rows[start[0]][start[1]] = PLAYER
	rows[exit_pos[0]][exit_pos[1]] = EXIT
	# creatures live in small empty rooms so they can move at once
	for kind, count in ((FIREFLY, spec["fireflies"]), (BUTTERFLY, spec["butterflies"])):
		for i in range(count):
			for attempt in range(200):
				r = 3 + int(rng.random() * (HEIGHT - 8))
				c = 3 + int(rng.random() * (WIDTH - 8))
				if abs(r - start[0]) + abs(c - start[1]) < 12:
					continue
				room = [(r + dr, c + dc) for dr in range(3) for dc in range(3)]
				if any(rows[y][x] in (WALL, STEEL, EXIT, PLAYER, FIREFLY, BUTTERFLY) for y, x in room):
					continue
				for y, x in room:
					rows[y][x] = EMPTY
				rows[r + 1][c + 1] = kind
				# a lid of dirt so rocks above do not fall in straight away
				for x in range(c - 1, c + 4):
					if rows[r - 1][x] in (ROCK, GEM):
						rows[r - 1][x] = DIRT
				break
	_make_reachable(rows, start, exit_pos, spec["quota"] + 8, rng)
	return rows, start, exit_pos


def _reach(rows, start):
	"""Cells the player can reach by digging only (rocks and walls block)."""
	seen = set([start])
	todo = [start]
	while todo:
		r, c = todo.pop()
		for dr, dc in DIRS:
			p = (r + dr, c + dc)
			if p not in seen and rows[p[0]][p[1]] in (DIRT, EMPTY, GEM, EXIT):
				seen.add(p)
				todo.append(p)
	return seen


def _make_reachable(rows, start, exit_pos, need, rng):
	"""Open gaps in walls (and rock piles) until the exit can be reached by
	digging, then add gems where the player can dig if there are too few."""
	for attempt in range(400):
		seen = _reach(rows, start)
		if exit_pos in seen:
			break
		# a blocking cell on the edge of the reachable area, with new ground behind it
		edge = []
		for r, c in seen:
			for dr, dc in DIRS:
				r1, c1, r2, c2 = r + dr, c + dc, r + 2 * dr, c + 2 * dc
				if not (0 < r2 < HEIGHT - 1 and 0 < c2 < WIDTH - 1):
					continue
				if rows[r1][c1] in (WALL, ROCK) and (r2, c2) not in seen and rows[r2][c2] in (DIRT, EMPTY, GEM, EXIT, WALL, ROCK):
					edge.append((r1, c1))
		if edge:
			edge.sort()
			r, c = edge[int(rng.random() * len(edge))]
			rows[r][c] = DIRT
			continue
		break
	seen = sorted(p for p in _reach(rows, start) if rows[p[0]][p[1]] == DIRT and p[0] > 4)
	gems = sum(1 for r, c in _reach(rows, start) if rows[r][c] == GEM)
	while gems < need and seen:
		r, c = seen.pop(int(rng.random() * len(seen)))
		rows[r][c] = GEM
		gems += 1


class Mine(object):
	SELECT, PLAY, DYING, WON, OVER, DONE = range(6)

	def __init__(self, rng=None):
		self.rng = rng or random.Random()
		self.state = self.SELECT
		self.cave = 0
		self.score = 0
		self.lives = LIVES
		self.unlocked = 1         # how many caves the player may choose from
		self.rows = []
		self.falling = set()
		self.facing = {}          # creature position -> direction
		self.booms = {}           # explosion position -> [step, result]
		self.player = (0, 0)
		self.exit_pos = (0, 0)
		self.exit_open = False
		self.collected = 0
		self.quota = 0
		self.time_left = 0.0
		self.acc = 0.0
		self.wait = 0.0
		self.steps = 0
		self.move_dir = None      # direction the player is moving (held key)
		self.queued = None        # a short key press that must not be lost
		self.snap = False         # OK held: dig or collect without moving
		self.player_dir = RIGHT
		self.events = []          # sounds-like notes for the screen: "gem", "boom", ...

	# ---- game control -------------------------------------------------------
	def new_game(self, cave=0):
		self.score = 0
		self.lives = LIVES
		self.start_cave(cave)

	def start_cave(self, cave):
		self.cave = cave
		self.rows, start, self.exit_pos = build_cave(cave)
		spec = CAVES[cave]
		self.player = start
		self.falling = set()
		self.facing = {}
		self.booms = {}
		for r in range(HEIGHT):
			for c in range(WIDTH):
				if self.rows[r][c] in CREATURES:
					self.facing[(r, c)] = LEFT
		self.exit_open = False
		self.collected = 0
		self.quota = spec["quota"]
		self.time_left = float(spec["time"])
		self.acc = 0.0
		self.steps = 0
		self.move_dir = None
		self.queued = None
		self.snap = False
		self.player_dir = RIGHT
		self.state = self.PLAY

	def restart_cave(self):
		"""Give up the cave (costs a life), like the classic games."""
		if self.state == self.PLAY:
			self._explode(self.player, EMPTY)

	def set_direction(self, direction):
		"""Held direction key (None = no key)."""
		self.move_dir = direction
		if direction is not None:
			self.queued = direction

	def get(self, r, c):
		return self.rows[r][c]

	# ---- time -------------------------------------------------------------
	def update(self, dt):
		self.events = []
		if self.state in (self.DYING, self.WON):
			self.wait -= dt
			# the world keeps moving a little so explosions finish
			self._advance(dt)
			if self.wait <= 0.0:
				if self.state == self.WON:
					self._next_cave()
				else:
					self.lives -= 1
					if self.lives > 0:
						self.start_cave(self.cave)
					else:
						self.state = self.OVER
			return
		if self.state != self.PLAY:
			return
		self.time_left -= dt
		if self.time_left <= 0.0:
			self.time_left = 0.0
			self._explode(self.player, EMPTY)
		self._advance(dt)

	def _advance(self, dt):
		self.acc += dt
		count = 0
		while self.acc >= TICK and count < 3:
			self.acc -= TICK
			count += 1
			self.step()
		if self.acc > TICK:
			self.acc = 0.0

	def _next_cave(self):
		if self.cave + 1 < len(CAVES):
			self.unlocked = max(self.unlocked, self.cave + 2)
			self.start_cave(self.cave + 1)
		else:
			self.state = self.DONE

	# ---- one world step ---------------------------------------------------
	def step(self):
		self.steps += 1
		moved = set()
		if self.state == self.PLAY:
			self._player_step(moved)
		rows = self.rows
		for r in range(HEIGHT):
			row = rows[r]
			for c in range(WIDTH):
				cell = row[c]
				if cell in (EMPTY, DIRT, WALL, STEEL, EXIT, PLAYER) or (r, c) in moved:
					continue
				if cell == ROCK or cell == GEM:
					self._fall(r, c, moved)
				elif cell in CREATURES:
					self._creature(r, c, moved)
				elif cell == BOOM:
					self._boom(r, c)

	def _player_step(self, moved):
		direction = self.move_dir if self.move_dir is not None else self.queued
		self.queued = None
		if direction is None:
			return
		if direction in (LEFT, RIGHT):
			self.player_dir = direction
		r, c = self.player
		dr, dc = DIRS[direction]
		nr, nc = r + dr, c + dc
		target = self.rows[nr][nc]
		if target == GEM and (nr, nc) in self.falling:
			return                    # cannot catch a falling gem from below
		if target in (EMPTY, DIRT, GEM) or (target == EXIT and self.exit_open):
			if target == GEM:
				self._collect()
			if self.snap and target != EXIT:
				self.rows[nr][nc] = EMPTY
				return
			if target == EXIT:
				self.rows[r][c] = EMPTY
				self.rows[nr][nc] = PLAYER
				self.player = (nr, nc)
				self._win()
				return
			self.rows[r][c] = EMPTY
			self.rows[nr][nc] = PLAYER
			self.player = (nr, nc)
			moved.add((nr, nc))
		elif target == ROCK and dr == 0 and not self.snap and (nr, nc) not in self.falling:
			beyond = (nr, nc + dc)
			if self.rows[beyond[0]][beyond[1]] == EMPTY:
				self.rows[beyond[0]][beyond[1]] = ROCK
				self.rows[nr][nc] = PLAYER
				self.rows[r][c] = EMPTY
				self.player = (nr, nc)
				moved.add(beyond)
				moved.add((nr, nc))

	def _collect(self):
		self.collected += 1
		self.score += EXTRA_GEM_POINTS if self.exit_open else GEM_POINTS
		self.events.append("gem")
		if not self.exit_open and self.collected >= self.quota:
			self.exit_open = True
			self.events.append("open")

	def _win(self):
		self.score += int(self.time_left) * 2
		self.time_left = 0.0
		self.state = self.WON
		self.wait = WIN_DELAY
		self.unlocked = max(self.unlocked, min(len(CAVES), self.cave + 2))

	def _fall(self, r, c, moved):
		rows = self.rows
		cell = rows[r][c]
		pos = (r, c)
		below = rows[r + 1][c]
		if below == EMPTY:
			self._move(pos, (r + 1, c), moved)
			self.falling.add((r + 1, c))
			return
		if pos in self.falling and below in (PLAYER, FIREFLY, BUTTERFLY):
			self.falling.discard(pos)
			self._explode((r + 1, c), GEM if below == BUTTERFLY else EMPTY)
			return
		if below in ROUND:
			for dc in (-1, 1):
				if rows[r][c + dc] == EMPTY and rows[r + 1][c + dc] == EMPTY:
					self._move(pos, (r, c + dc), moved)
					self.falling.add((r, c + dc))
					return
		self.falling.discard(pos)

	def _move(self, src, dst, moved):
		self.rows[dst[0]][dst[1]] = self.rows[src[0]][src[1]]
		self.rows[src[0]][src[1]] = EMPTY
		self.falling.discard(src)
		moved.add(dst)

	def _creature(self, r, c, moved):
		pos = (r, c)
		for dr, dc in DIRS:
			if self.rows[r + dr][c + dc] == PLAYER:
				kind = self.rows[r][c]
				self._explode(pos, GEM if kind == BUTTERFLY else EMPTY)
				return
		kind = self.rows[r][c]
		d = self.facing.get(pos, LEFT)
		turn = -1 if kind == FIREFLY else 1          # fireflies hug the left, butterflies the right
		first = (d + turn) % 4
		order = ((first, True), (d, True), ((d - turn) % 4, False))
		for nd, moves in order:
			dr, dc = DIRS[nd]
			if moves and self.rows[r + dr][c + dc] == EMPTY:
				dst = (r + dr, c + dc)
				self._move(pos, dst, moved)
				del self.facing[pos]
				self.facing[dst] = nd
				return
			if not moves:
				self.facing[pos] = nd
				return

	def _explode(self, center, result):
		r0, c0 = center
		chained = []
		for r in range(r0 - 1, r0 + 2):
			for c in range(c0 - 1, c0 + 2):
				cell = self.rows[r][c]
				if cell in (STEEL, EXIT):
					continue
				if cell == PLAYER:
					self._player_dies()
				if cell in CREATURES and (r, c) != center:
					chained.append(((r, c), GEM if cell == BUTTERFLY else EMPTY))
				self.rows[r][c] = BOOM
				self.booms[(r, c)] = [0, result]
				self.falling.discard((r, c))
				self.facing.pop((r, c), None)
		self.events.append("boom")
		for pos, res in chained:
			# the neighbour creature explodes too, around itself
			for r in range(pos[0] - 1, pos[0] + 2):
				for c in range(pos[1] - 1, pos[1] + 2):
					cell = self.rows[r][c]
					if cell in (STEEL, EXIT):
						continue
					if cell == PLAYER:
						self._player_dies()
					if cell != BOOM or (r, c) == pos:
						self.rows[r][c] = BOOM
						self.booms[(r, c)] = [0, res]
						self.falling.discard((r, c))
						self.facing.pop((r, c), None)

	def _boom(self, r, c):
		state = self.booms.get((r, c))
		if state is None:
			self.rows[r][c] = EMPTY
			return
		state[0] += 1
		if state[0] > BOOM_STEPS:
			self.rows[r][c] = state[1]
			del self.booms[(r, c)]

	def boom_step(self, r, c):
		state = self.booms.get((r, c))
		return min(state[0], BOOM_STEPS - 1) if state else 0

	def _player_dies(self):
		if self.state == self.PLAY:
			self.state = self.DYING
			self.wait = DEATH_DELAY
			self.events.append("dead")
