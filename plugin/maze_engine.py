# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Mouse Maze rules: a mouse eats cheese crumbs in a maze while
# cats chase it. A big piece of cheese makes the cats run, and then the mouse
# can catch them. Original mazes and characters.
# Pure Python, no Enigma2 imports, so it can be tested on any machine.
# Positions are in tiles: (column, row) floats, a whole number = tile centre.

import math
import random

# Mazes are written as their left half (14 columns); the right half is a mirror.
# '#' wall, 'X' outside, '.' crumb, 'o' big cheese, ' ' empty floor,
# '-' cat door, 'H' cat home, 'E' cats' exit (in front of the door), 'P' mouse start.
_HALVES = (
	(
		"##############",
		"#...........##",
		"#o###.#####.##",
		"#.###.#####.##",
		"#.............",
		"#.###.#.######",
		"#.....#.......",
		"#####.###.#.##",
		"XXXX#.#......E",
		"#####.#.#####-",
		"     ...#HHHHH",
		"#####.#.######",
		"XXXX#.#.......",
		"#####.#.######",
		"#...........##",
		"#.###.#####...",
		"#o..#.......#.",
		"###.#.#.###.#.",
		"#.....#...#..P",
		"#.#######.###.",
		"#.............",
		"##############",
	), (
		"##############",
		"#.......#.....",
		"#o#####.#.###.",
		"#.#####.#.###.",
		"#.............",
		"###.#.#####.##",
		"###.#...#...##",
		"###.###.#.####",
		"XX#.#........E",
		"XX#.#.#.#####-",
		"   ...#.#HHHHH",
		"XX#.#.#.######",
		"XX#.#.#.......",
		"###.#.#.######",
		"#.......#....#",
		"#.#####.#.##..",
		"#o..#.........",
		"###.#.#####.#.",
		"#.....#......P",
		"#.###.#.###.##",
		"#.............",
		"##############",
	),
)
MAZES = tuple(tuple(row + row[-2::-1] for row in half) for half in _HALVES)
COLS, ROWS = len(MAZES[0][0]), len(MAZES[0])

DIRS = {"up": (0, -1), "left": (-1, 0), "down": (0, 1), "right": (1, 0)}
ORDER = ("up", "left", "down", "right")           # tie-break order for the cats
OPPOSITE = {"up": "down", "down": "up", "left": "right", "right": "left"}

CRUMB, BIG = 10, 50
CAT_POINTS = (200, 400, 800, 1600)
EXTRA_LIFE = 10000
LIVES = 3
MOUSE_SPEED = 7.0             # tiles per second
CAT_SPEED = 6.3
CAT_SPEED_UP = 0.25           # faster per level ...
CAT_SPEED_MAX = 7.4           # ... up to this
TUNNEL_SPEED = 3.5
FRIGHT_SPEED = 4.2
EYES_SPEED = 13.0
LEAVE_SPEED = 3.0
FRIGHT_TIME = 7.0             # seconds, less on later levels
FRIGHT_MIN = 2.0
FLASH_TIME = 2.0              # cats flash before they recover
RELEASE = (0.0, 2.5, 7.0, 12.0)   # seconds after the start before each cat leaves home
# scatter / chase periods in seconds; the last chase lasts until the level ends
MODES = (("scatter", 7), ("chase", 20), ("scatter", 7), ("chase", 20), ("scatter", 5), ("chase", None))
CORNERS = ((COLS - 2, -3), (1, -3), (COLS - 1, ROWS + 1), (0, ROWS + 1))
BONUS_AT = (70, 170)          # crumbs eaten when a bonus appears
BONUS_TIME = 9.0
READY_TIME = 2.0
DYING_TIME = 1.6
CLEAR_TIME = 2.0
HIT = 0.6                     # mouse and cat touch when closer than this (tiles)


def wrap(c):
	return c % COLS


class Mover(object):
	"""Something that walks from tile centre to tile centre."""

	def __init__(self, tile, direction=None):
		self.tile = tile            # last tile centre passed
		self.dir = direction        # None = standing still
		self.p = 0.0                # 0..1 of the way to the next tile

	@property
	def pos(self):
		if not self.dir:
			return float(self.tile[0]), float(self.tile[1])
		dc, dr = DIRS[self.dir]
		return self.tile[0] + dc * self.p, self.tile[1] + dr * self.p

	def next_tile(self, direction=None):
		dc, dr = DIRS[direction or self.dir]
		return wrap(self.tile[0] + dc), self.tile[1] + dr


class Cat(Mover):
	def __init__(self, index, home, outside):
		Mover.__init__(self, outside if index == 0 else home, "left")
		self.index = index
		self.home = home            # (x, y) inside the pen
		self.state = "out" if index == 0 else "home"   # home, leave, out, eyes, enter
		self.frightened = False
		self.free_pos = None        # float position while moving inside the pen
		if index:
			self.free_pos = (float(home[0]), float(home[1]))
			self.dir = "up"


class Maze(object):
	READY, PLAY, DYING, CLEAR, PAUSE, OVER = "ready", "play", "dying", "clear", "pause", "over"

	def __init__(self, highscore=0, rng=None):
		self.highscore = highscore
		self.rng = rng or random.Random()
		self.new_game()

	# ---- setup -------------------------------------------------------------
	def new_game(self):
		self.score = 0
		self.lives = LIVES
		self.level = 1
		self.next_extra = EXTRA_LIFE
		self.new_highscore = False
		self.state = self.READY
		self.paused_from = None
		self.start_level()

	def start_level(self):
		self.layout = MAZES[(self.level - 1) % len(MAZES)]
		self.crumbs = {}
		for r, row in enumerate(self.layout):
			for c, ch in enumerate(row):
				if ch == ".":
					self.crumbs[(c, r)] = CRUMB
				elif ch == "o":
					self.crumbs[(c, r)] = BIG
				elif ch == "P":
					self.start = (c, r)
				elif ch == "E":
					self.exit = (c, r)
		self.total = len(self.crumbs)
		self.eaten = 0
		self.reset_positions()

	def reset_positions(self):
		self.mouse = Mover(self.start, None)
		self.want = "left"          # the mouse starts walking left
		ec, er = self.exit
		pen = er + 2
		self.cats = [Cat(0, (ec, pen), self.exit), Cat(1, (ec, pen), self.exit),
			Cat(2, (ec - 2, pen), self.exit), Cat(3, (ec + 2, pen), self.exit)]
		self.clock = 0.0            # time since the level (re)started, for releases
		self.mode_index = 0
		self.mode_time = 0.0
		self.fright_left = 0.0
		self.cat_chain = 0
		self.bonus = None           # (tile, time left, points)
		self.bonus_given = sum(1 for n in BONUS_AT if self.eaten >= n)
		self.state_time = 0.0
		self.events = []            # sounds / effects since the last update
		self.popup = None           # (x, y, points, time left)
		self.mouth = 0.0

	# ---- maze ---------------------------------------------------------------
	def cell(self, c, r):
		if r < 0 or r >= ROWS:
			return "X"
		return self.layout[r][wrap(c)]

	def open_for_mouse(self, tile):
		return self.cell(*tile) not in "#X-H"

	def open_for_cat(self, tile):
		return self.cell(*tile) not in "#X-H"

	def in_tunnel(self, mover):
		c, r = mover.tile
		return self.cell(c, r) == " " and (c < 5 or c >= COLS - 5)

	# ---- control -----------------------------------------------------------
	def steer(self, direction):
		if direction in DIRS:
			self.want = direction
		if self.state == self.READY and self.state_time >= READY_TIME * 0.5:
			self.state = self.PLAY

	def toggle_pause(self):
		if self.state == self.PAUSE:
			self.state = self.paused_from
		elif self.state in (self.READY, self.PLAY):
			self.paused_from = self.state
			self.state = self.PAUSE

	# ---- running -----------------------------------------------------------
	def update(self, dt):
		self.events = []
		if self.state in (self.PAUSE, self.OVER):
			return
		self.state_time += dt
		if self.popup:
			x, y, pts, left = self.popup
			self.popup = (x, y, pts, left - dt) if left > dt else None
		if self.state == self.READY:
			if self.state_time >= READY_TIME:
				self.state, self.state_time = self.PLAY, 0.0
			return
		if self.state == self.DYING:
			if self.state_time >= DYING_TIME:
				self.lives -= 1
				if self.lives <= 0:
					self.state = self.OVER
					self.events.append("over")
				else:
					self.reset_positions()
					self.state = self.READY
			return
		if self.state == self.CLEAR:
			if self.state_time >= CLEAR_TIME:
				self.level += 1
				self.start_level()
				self.state = self.READY
			return
		# play: small steps so fast movers never jump over each other
		steps = max(1, int(math.ceil(dt / 0.02)))
		for i in range(steps):
			self.play_step(dt / steps)
			if self.state != self.PLAY:
				break

	def play_step(self, dt):
		self.clock += dt
		self.mouth += dt
		self.update_mode(dt)
		self.move_mouse(MOUSE_SPEED * dt)
		self.eat()
		if self.state != self.PLAY:
			return
		for cat in self.cats:
			self.move_cat(cat, dt)
		self.collide()
		if self.bonus:
			tile, left, pts = self.bonus
			self.bonus = (tile, left - dt, pts) if left > dt else None

	def update_mode(self, dt):
		if self.fright_left > 0:
			self.fright_left -= dt
			if self.fright_left <= 0:
				for cat in self.cats:
					cat.frightened = False
			return                  # the scatter / chase clock stops while cats are frightened
		name, length = MODES[self.mode_index]
		if length is None:
			return
		self.mode_time += dt
		if self.mode_time >= length:
			self.mode_time = 0.0
			self.mode_index += 1
			for cat in self.cats:
				if cat.state == "out":
					self.reverse(cat)

	def mode(self):
		return MODES[self.mode_index][0]

	def reverse(self, mover):
		if mover.dir:
			mover.tile = mover.next_tile()
			mover.p = 1.0 - mover.p
			mover.dir = OPPOSITE[mover.dir]

	def move_mouse(self, dist):
		m = self.mouse
		if m.dir and self.want == OPPOSITE[m.dir]:
			self.reverse(m)
		if not m.dir:
			if self.open_for_mouse(m.next_tile(self.want)):
				m.dir = self.want
			else:
				return
		m.p += dist
		while m.p >= 1.0:
			m.p -= 1.0
			m.tile = m.next_tile()
			self.eat()
			if self.open_for_mouse(m.next_tile(self.want)):
				m.dir = self.want
			elif not self.open_for_mouse(m.next_tile()):
				m.p = 0.0           # wall ahead: stop at the centre
				m.dir = None
				return

	def eat(self):
		m = self.mouse
		tile = m.tile if m.p < 0.5 or not m.dir else m.next_tile()
		value = self.crumbs.pop(tile, None)
		if value:
			self.eaten += 1
			self.add(value)
			if value == BIG:
				self.events.append("big")
				self.frighten()
			else:
				self.events.append("crumb")
			if self.bonus_given < len(BONUS_AT) and self.eaten >= BONUS_AT[self.bonus_given]:
				self.bonus_given += 1
				self.bonus = ((self.exit[0], self.exit[1] + 4), BONUS_TIME, min(1000, 100 * self.level))
			if not self.crumbs:
				self.state, self.state_time = self.CLEAR, 0.0
				self.events.append("clear")
				return
		if self.bonus and self.bonus[0] == tile:
			pts = self.bonus[2]
			self.add(pts)
			self.popup = (float(tile[0]), float(tile[1]), pts, 1.5)
			self.bonus = None
			self.events.append("bonus")

	def frighten(self):
		self.fright_left = max(FRIGHT_MIN, FRIGHT_TIME - 0.5 * (self.level - 1))
		self.cat_chain = 0
		for cat in self.cats:
			if cat.state in ("out", "home", "leave"):
				cat.frightened = True
				if cat.state == "out":
					self.reverse(cat)

	def add(self, points):
		self.score += points
		if self.score >= self.next_extra:
			self.lives += 1
			self.next_extra += EXTRA_LIFE
			self.events.append("life")
		if self.score > self.highscore:
			self.highscore = self.score
			self.new_highscore = True

	# ---- cats ---------------------------------------------------------------
	def cat_speed(self, cat):
		if cat.state == "eyes":
			return EYES_SPEED
		if cat.state in ("home", "leave", "enter"):
			return LEAVE_SPEED
		if self.in_tunnel(cat):
			return TUNNEL_SPEED
		if cat.frightened:
			return FRIGHT_SPEED
		return min(CAT_SPEED_MAX, CAT_SPEED + CAT_SPEED_UP * (self.level - 1))

	def move_cat(self, cat, dt):
		dist = self.cat_speed(cat) * dt
		if cat.state == "home":
			# bob up and down until it is time to leave
			x, y = cat.free_pos
			hy = cat.home[1]
			y += (-dist if cat.dir == "up" else dist)
			if abs(y - hy) >= 0.4:
				y = hy + (0.4 if y > hy else -0.4)
				cat.dir = OPPOSITE[cat.dir]
			cat.free_pos = (x, y)
			if self.clock >= RELEASE[cat.index] / (1 + 0.15 * (self.level - 1)):
				cat.state = "leave"
			return
		if cat.state in ("leave", "enter"):
			x, y = cat.free_pos
			ex, ey = self.exit
			hx, hy = cat.home
			if cat.state == "leave":
				# first to the middle of the pen, then up through the door
				if x != ex:
					x = self.approach(x, ex, dist)
					cat.dir = "right" if ex > x else "left"
				else:
					y = self.approach(y, ey, dist)
					cat.dir = "up"
				done = (x, y) == (ex, ey)
			else:
				# down through the door, then to its own place
				if y != hy:
					y = self.approach(y, hy, dist)
					cat.dir = "down"
				else:
					x = self.approach(x, hx, dist)
					cat.dir = "right" if hx > x else "left"
				done = (x, y) == (hx, hy)
			cat.free_pos = (x, y)
			if done:
				if cat.state == "leave":
					cat.state = "out"
					cat.tile, cat.p, cat.dir, cat.free_pos = self.exit, 0.0, "left", None
				else:
					cat.state = "leave"     # back to life, out again
					cat.frightened = False
			return
		# out in the maze, or eyes going home
		cat.p += dist
		while cat.p >= 1.0:
			cat.p -= 1.0
			cat.tile = cat.next_tile()
			if cat.state == "eyes" and cat.tile == self.exit:
				cat.state = "enter"
				cat.free_pos = (float(self.exit[0]), float(self.exit[1]))
				cat.dir = "down"
				return
			cat.dir = self.choose(cat)

	@staticmethod
	def approach(value, goal, step):
		if abs(goal - value) <= step:
			return float(goal)
		return value + (step if goal > value else -step)

	def target(self, cat):
		if cat.state == "eyes":
			return self.exit
		if self.mode() == "scatter":
			return CORNERS[cat.index]
		mc, mr = self.mouse.tile
		dc, dr = DIRS[self.mouse.dir or self.want]
		if cat.index == 0:
			return (mc, mr)
		if cat.index == 1:
			return (mc + 4 * dc, mr + 4 * dr)
		if cat.index == 2:
			ac, ar = mc + 2 * dc, mr + 2 * dr
			bc, br = self.cats[0].tile
			return (2 * ac - bc, 2 * ar - br)
		cc, cr = cat.tile
		if (cc - mc) ** 2 + (cr - mr) ** 2 > 64:
			return (mc, mr)
		return CORNERS[3]

	def choose(self, cat):
		options = [d for d in ORDER if d != OPPOSITE[cat.dir] and self.open_for_cat(cat.next_tile(d))]
		if not options:
			return OPPOSITE[cat.dir]
		if cat.frightened and cat.state == "out":
			return self.rng.choice(options)
		tc, tr = self.target(cat)
		best, best_d = options[0], None
		for d in options:
			nc, nr = cat.next_tile(d)
			dist = (nc - tc) ** 2 + (nr - tr) ** 2
			if best_d is None or dist < best_d:
				best, best_d = d, dist
		return best

	def cat_pos(self, cat):
		return cat.free_pos if cat.free_pos is not None else cat.pos

	def collide(self):
		mx, my = self.mouse.pos
		for cat in self.cats:
			if cat.state != "out":
				continue
			cx, cy = cat.pos
			dx = abs(mx - cx)
			dx = min(dx, COLS - dx)  # across the tunnel
			if dx + abs(my - cy) >= HIT:
				continue
			if cat.frightened:
				cat.frightened = False
				cat.state = "eyes"
				pts = CAT_POINTS[min(self.cat_chain, len(CAT_POINTS) - 1)]
				self.cat_chain += 1
				self.add(pts)
				self.popup = (cx, cy, pts, 1.2)
				self.events.append("cat")
			else:
				self.state, self.state_time = self.DYING, 0.0
				self.events.append("caught")
				return

	# ---- drawing -----------------------------------------------------------
	def cat_look(self, cat):
		"""Picture for a cat: normal, fright, flash or eyes."""
		if cat.state in ("eyes", "enter"):
			return "eyes"
		if cat.frightened:
			if self.fright_left < FLASH_TIME and int(self.fright_left * 5) % 2 == 0:
				return "flash"
			return "fright"
		return "cat%d" % cat.index
