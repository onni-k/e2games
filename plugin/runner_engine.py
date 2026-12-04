# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - "LCD Runner": a platform game in the style of the old handheld
# LCD games.  Original rules code, characters, graphics and courses.
# Pure Python, no Enigma2 imports, so it can be tested on any machine.
#
# A course is a row of columns.  Each column can have a platform on three
# levels (0 = low, 2 = high).  The screen shows VIEW columns at a time; in
# "scroll" worlds the screen moves on by itself, in "timer" worlds the
# player has to reach the goal before the time runs out.

import random

VIEW = 8
LEVELS = 3
WORLDS = 8
LOOPS = 9
LIVES = 3
EXTRA_LIFE_WORLDS = 4        # an extra life after every fourth cleared world

WALK_TIME = 0.16
JUMP_TIME = 0.4
PUNCH_TIME = 0.3
FALL_TIME = 0.18             # per level
DEATH_TIME = 1.6
CLEAR_TIME = 2.0
STAR_TIME = 10.0
FLAME_PERIOD = 2.4
LIFT_PERIOD = 2.0
BULLET_STEP = 0.35           # seconds per column
HAMMER_STEP = 0.3            # seconds per level of fall

POINTS_COLUMN = 10
POINTS_ITEM = 100
POINTS_ENEMY = 200
POINTS_WORLD = 1000

# world: course length, scrolling ("scroll") or timed ("timer"), seconds per
# scroll step or time limit, and how often the generator adds each feature
WORLD_SPECS = [
	{"length": 40, "mode": "scroll", "speed": 1.3, "gap": 0.15, "climb": 0.20, "flame": 0.00, "lift": 0.00, "item": 0.10},
	{"length": 46, "mode": "scroll", "speed": 1.2, "gap": 0.22, "climb": 0.25, "flame": 0.06, "lift": 0.00, "item": 0.08},
	{"length": 40, "mode": "timer", "time": 70, "gap": 0.18, "climb": 0.20, "flame": 0.00, "lift": 0.14, "item": 0.08},
	{"length": 52, "mode": "scroll", "speed": 1.15, "gap": 0.22, "climb": 0.25, "flame": 0.12, "lift": 0.00, "item": 0.08},
	{"length": 56, "mode": "scroll", "speed": 1.1, "gap": 0.26, "climb": 0.30, "flame": 0.06, "lift": 0.06, "item": 0.07},
	{"length": 46, "mode": "timer", "time": 75, "gap": 0.22, "climb": 0.25, "flame": 0.10, "lift": 0.14, "item": 0.07},
	{"length": 60, "mode": "scroll", "speed": 1.05, "gap": 0.28, "climb": 0.30, "flame": 0.12, "lift": 0.06, "item": 0.06},
	{"length": 64, "mode": "scroll", "speed": 1.0, "gap": 0.30, "climb": 0.30, "flame": 0.15, "lift": 0.08, "item": 0.06},
]


class Column(object):
	__slots__ = ("plats", "items", "used", "flame", "flame_phase", "lift", "lift_phase", "goal")

	def __init__(self):
		self.plats = set()        # fixed platform levels
		self.items = {}           # level -> "star" / "heart" (hidden in a platform, punch from below)
		self.used = set()         # levels whose item has been taken
		self.flame = None         # level of a flame burning on this column's platform
		self.flame_phase = 0.0
		self.lift = None          # (low, high): a lift moving between two levels
		self.lift_phase = 0.0
		self.goal = False


def build_course(world, loop, rng=None):
	"""A course that can always be finished with the walk / jump rules."""
	spec = WORLD_SPECS[world]
	rng = rng or random.Random(world * 1009 + loop * 7919 + 17)
	length = spec["length"] + 4 * min(loop, 4)
	cols = [Column() for i in range(length)]
	level = 0
	c = 0
	safe = 4                       # first columns are flat and safe
	landing = False                # this column is where a gap or a lift ends
	while c < length:
		col = cols[c]
		col.plats.add(level)
		if c >= length - 3:
			c += 1
			continue
		if c < safe:
			c += 1
			continue
		x = rng.random()
		if x < spec["gap"] and c + 2 < length - 2:
			# gap of one column; the next platform is on the same level or lower
			level = max(0, level - (1 if rng.random() < 0.3 else 0))
			c += 2
			landing = True
			continue
		x = rng.random()
		if x < spec["lift"] and c + 2 < length - 2:
			# a lift column between two levels
			nxt = rng.choice([l for l in range(LEVELS) if l != level])
			lift_col = cols[c + 1]
			lift_col.lift = (min(level, nxt), max(level, nxt))
			lift_col.lift_phase = rng.random() * LIFT_PERIOD
			level = nxt
			c += 2
			landing = True
			continue
		# flames and hidden items on a plain walking column
		if rng.random() < spec["flame"] and not landing:
			col.flame = level
			col.flame_phase = rng.random() * FLAME_PERIOD
		elif rng.random() < spec["item"] and level < LEVELS - 1:
			col.plats.add(level + 1)
			col.items[level + 1] = "heart" if rng.random() < 0.45 else "star"
		# the next column goes up or down now and then
		if rng.random() < spec["climb"]:
			level = min(LEVELS - 1, level + 1) if rng.random() < 0.55 else max(0, level - 1 - (1 if rng.random() < 0.3 else 0))
		landing = False
		c += 1
	cols[-1].goal = True
	return cols


class Runner(object):
	TITLE, PLAY, DYING, CLEARED, OVER = range(5)

	def __init__(self, rng=None, highscore=0):
		self.rng = rng or random.Random()
		self.highscore = highscore
		self.new_highscore = False
		self.state = self.TITLE
		self.world = 0
		self.loop = 0
		self.score = 0
		self.lives = LIVES
		self.cols = []
		self.clock = 0.0
		self.view = 0.0
		self.wait = 0.0
		self.reset_player()

	def reset_player(self):
		self.col = 1
		self.lvl = 0
		self.facing = 1
		self.action = None        # ("walk"|"jump"|"punch"|"fall", from, to, time, total)
		self.star = 0.0
		self.bullets = []         # [column, level, time to next step]
		self.hammers = []         # [column, level, time to next step]; level LEVELS = in the cloud
		self.cloud = None         # column of the hammer thrower, or None
		self.cloud_dir = 1
		self.spawn_time = 0.0
		self.drop_time = 0.0
		self.time_left = 0.0
		self.best_col = 1
		self.note = ""
		self.note_time = 0.0

	# ---- game control -------------------------------------------------------
	def new_game(self):
		self.score = 0
		self.lives = LIVES
		self.new_highscore = False
		self.world = 0
		self.loop = 0
		self.start_world()

	def start_world(self):
		self.cols = build_course(self.world, self.loop)
		self.clock = 0.0
		self.view = 0.0
		self.reset_player()
		spec = WORLD_SPECS[self.world]
		if spec["mode"] == "timer":
			self.time_left = float(spec["time"])
		self.cloud = 4 if self.loop >= 2 else None
		self.state = self.PLAY

	def scrolling(self):
		return WORLD_SPECS[self.world]["mode"] == "scroll"

	def scroll_step(self):
		return WORLD_SPECS[self.world]["speed"] * (0.9 ** min(self.loop, 6))

	def view_col(self):
		return int(self.view)

	def _add(self, points):
		self.score += points
		if self.score > self.highscore:
			self.highscore = self.score
			self.new_highscore = True

	# ---- the course -------------------------------------------------------
	def lift_level(self, c):
		col = self.cols[c]
		low, high = col.lift
		return high if ((self.clock + col.lift_phase) % LIFT_PERIOD) < LIFT_PERIOD / 2 else low

	def plat(self, c, lvl):
		if c < 0 or c >= len(self.cols) or not 0 <= lvl < LEVELS:
			return False
		col = self.cols[c]
		if lvl in col.plats:
			return True
		return col.lift is not None and self.lift_level(c) == lvl

	def flame_on(self, c):
		col = self.cols[c]
		if col.flame is None:
			return False
		return ((self.clock + col.flame_phase) % FLAME_PERIOD) < FLAME_PERIOD / 2

	def _in_view(self, c):
		return self.view_col() <= c < self.view_col() + VIEW and c < len(self.cols)

	# ---- player actions -------------------------------------------------------
	def busy(self):
		return self.state != self.PLAY or self.action is not None

	def walk(self, direction):
		if self.busy():
			return False
		self.facing = direction
		c2 = self.col + direction
		if not self._in_view(c2):
			return False
		self.action = ["walk", (self.col, self.lvl), (c2, self.lvl), 0.0, WALK_TIME]
		return True

	def jump(self):
		"""Jump forward: up one level, across a gap, or onto the next column."""
		if self.busy():
			return False
		c, l, d = self.col, self.lvl, self.facing
		lower_next = any(self.plat(c + d, x) for x in range(l))
		if l + 1 < LEVELS and self.plat(c + d, l + 1) and self._in_view(c + d):
			target = (c + d, l + 1)
		elif not self.plat(c + d, l) and self._in_view(c + 2 * d):
			target = (c + 2 * d, l)          # across a gap
		elif self._in_view(c + d) and (self.plat(c + d, l) or lower_next):
			target = (c + d, l)
		else:
			target = (c, l)                  # never jump blindly off the screen edge into a pit
		self.action = ["jump", (c, l), target, 0.0, JUMP_TIME]
		return True

	def punch(self):
		"""Jump straight up and hit the platform above (items hide there)."""
		if self.busy():
			return False
		self.action = ["punch", (self.col, self.lvl), (self.col, self.lvl), 0.0, PUNCH_TIME]
		above = self.lvl + 1
		col = self.cols[self.col]
		if above in col.items and above not in col.used and above in col.plats:
			col.used.add(above)
			item = col.items[above]
			self._add(POINTS_ITEM)
			if item == "star":
				self.star = STAR_TIME
				self._note("star")
			else:
				self.lives += 1
				self._note("life")
		return True

	def airborne(self):
		return self.action is not None and self.action[0] in ("jump", "punch")

	def draw_position(self):
		"""(column, level) as floats for drawing, following the current move."""
		if self.action is None:
			return float(self.col), float(self.lvl)
		kind, (c0, l0), (c1, l1), t, total = self.action
		f = min(1.0, t / total)
		if kind == "punch":
			return float(c0), l0 + 0.45 * (1 - abs(2 * f - 1))
		if kind == "jump":
			arc = 0.75 * (1 - (2 * f - 1) ** 2)
			return c0 + (c1 - c0) * f, l0 + (l1 - l0) * f + arc
		return c0 + (c1 - c0) * f, l0 + (l1 - l0) * f

	def _note(self, text):
		self.note = text
		self.note_time = 2.0

	# ---- time -------------------------------------------------------------
	def update(self, dt):
		if self.note_time > 0.0:
			self.note_time -= dt
			if self.note_time <= 0.0:
				self.note = ""
		if self.state in (self.DYING, self.CLEARED):
			self.wait -= dt
			if self.wait <= 0.0:
				if self.state == self.CLEARED:
					self._next_world()
				else:
					self.lives -= 1
					if self.lives > 0:
						self.start_world()
					else:
						self.state = self.OVER
			return
		if self.state != self.PLAY:
			return
		self.clock += dt
		if self.star > 0.0:
			self.star = max(0.0, self.star - dt)
		# the screen
		end = max(0, len(self.cols) - VIEW)
		if self.scrolling():
			self.view = min(float(end), self.view + dt / self.scroll_step())
			if self.col < self.view_col() and self.action is None:
				self._pushed()
				if self.state != self.PLAY:
					return
		else:
			self.time_left -= dt
			if self.time_left <= 0.0:
				self.time_left = 0.0
				self._die()
				return
			self.view = float(max(0, min(end, self.col - 3)))
		self._update_action(dt)
		if self.state != self.PLAY:
			return
		self._update_enemies(dt)
		if self.state != self.PLAY:
			return
		# standing in a flame
		if not self.airborne() and self.action is None and self.flame_on(self.col) and self.cols[self.col].flame == self.lvl:
			if self.star <= 0.0:
				self._die()
				return
		# a lift carries the player standing on it
		col = self.cols[self.col]
		if self.action is None and col.lift is not None and self.lvl not in col.plats:
			low, high = col.lift
			if self.lvl in (low, high):
				self.lvl = self.lift_level(self.col)
		# the ground can move away
		if self.action is None and not self.plat(self.col, self.lvl):
			self._start_fall()

	def _update_action(self, dt):
		if self.action is None:
			return
		self.action[3] += dt
		kind, src, dst, t, total = self.action
		if t < total:
			return
		self.action = None
		self.col, self.lvl = dst
		if kind == "fall" and dst[1] < 0:
			self._die()
			return
		if self.scrolling() and self.col < self.view_col():
			self._pushed()
			return
		enemy = self._enemy_at(self.col, self.lvl)
		if enemy is not None and kind != "punch":
			if self._hit():
				return
			if enemy in self.bullets:
				self.bullets.remove(enemy)
			else:
				self.hammers.remove(enemy)
		if self.col > self.best_col:
			self._add(POINTS_COLUMN * (self.col - self.best_col))
			self.best_col = self.col
		if not self.plat(self.col, self.lvl):
			self._start_fall()
			return
		if self.cols[self.col].goal:
			self._clear()

	def _pushed(self):
		"""The left edge of the screen pushes a player who stays behind: he is
		carried along on his level and falls when there is nothing below him."""
		self.col = self.view_col()
		if self.cols[self.col].goal and self.plat(self.col, self.lvl):
			self._clear()
		elif not self.plat(self.col, self.lvl):
			self._start_fall()

	def _start_fall(self):
		below = [l for l in range(self.lvl - 1, -1, -1) if self.plat(self.col, l)]
		target = below[0] if below else -1
		levels = self.lvl - target
		self.action = ["fall", (self.col, self.lvl), (self.col, target), 0.0, FALL_TIME * max(1, levels)]

	def _update_enemies(self, dt):
		# Like on an LCD screen, shells and hammers jump one segment at a time.
		# A shell hits when it steps onto a player who is on the ground, so a
		# well-timed jump lets it pass underneath.  Hammers hit in the air too.
		if self.loop >= 1:
			self.spawn_time -= dt
			if self.spawn_time <= 0.0:
				self.spawn_time = self.rng.uniform(2.5, 6.0) / (1 + 0.15 * self.loop)
				self.bullets.append([self.view_col() + VIEW, self.rng.randrange(LEVELS), BULLET_STEP])
			alive = []
			for b in self.bullets:
				b[2] -= dt
				if b[2] <= 0.0:
					b[2] += BULLET_STEP
					b[0] -= 1
					if b[0] < self.view_col():
						continue
					if b[0] == self.col and b[1] == self.lvl and not self.airborne():
						if self._hit():
							return
						continue
				alive.append(b)
			self.bullets = alive
		if self.cloud is not None:
			left = self.view_col()
			self.cloud += self.cloud_dir * dt / 0.8
			if self.cloud > left + VIEW - 1:
				self.cloud, self.cloud_dir = float(left + VIEW - 1), -1
			elif self.cloud < left:
				self.cloud, self.cloud_dir = float(left), 1
			self.drop_time -= dt
			if self.drop_time <= 0.0:
				self.drop_time = self.rng.uniform(2.0, 4.0) / (1 + 0.1 * self.loop)
				self.hammers.append([int(round(self.cloud)), LEVELS, HAMMER_STEP])
			alive = []
			for h in self.hammers:
				h[2] -= dt
				if h[2] <= 0.0:
					h[2] += HAMMER_STEP
					h[1] -= 1
					if h[1] < 0:
						continue
					if h[0] == self.col and h[1] == self.lvl:
						if self._hit():
							return
						continue
				alive.append(h)
			self.hammers = alive

	def _hit(self):
		"""An enemy reached the player: with a star it is destroyed, otherwise the player dies.
		Returns True if the player died."""
		if self.star > 0.0:
			self._add(POINTS_ENEMY)
			return False
		self._die()
		return True

	def _enemy_at(self, c, lvl):
		for b in self.bullets:
			if b[0] == c and b[1] == lvl:
				return b
		for h in self.hammers:
			if h[0] == c and h[1] == lvl:
				return h
		return None

	def _die(self):
		self.state = self.DYING
		self.wait = DEATH_TIME
		self.action = None

	def _clear(self):
		self.state = self.CLEARED
		self.wait = CLEAR_TIME
		if (self.loop * WORLDS + self.world + 1) % EXTRA_LIFE_WORLDS == 0:
			self.lives += 1
			self._note("life")
		bonus = POINTS_WORLD * (self.loop + 1)
		if not self.scrolling():
			bonus += int(self.time_left) * 10
		self._add(bonus)

	def _next_world(self):
		self.world += 1
		if self.world >= WORLDS:
			self.world = 0
			self.loop = min(LOOPS - 1, self.loop + 1)
		self.start_world()

	# ---- saving -----------------------------------------------------------
	def to_dict(self):
		"""The game to continue later, or None when there is nothing to continue."""
		if self.state == self.DYING:
			if self.lives <= 1:
				return None
			return {"world": self.world, "loop": self.loop, "score": self.score, "lives": self.lives - 1}
		if self.state == self.CLEARED:
			world, loop = self.world + 1, self.loop
			if world >= WORLDS:
				world, loop = 0, min(LOOPS - 1, loop + 1)
			return {"world": world, "loop": loop, "score": self.score, "lives": self.lives}
		if self.state != self.PLAY:
			return None
		used = [[c, l] for c, col in enumerate(self.cols) for l in col.used]
		return {"world": self.world, "loop": self.loop, "score": self.score, "lives": self.lives,
			"col": self.col, "lvl": self.lvl, "facing": self.facing, "view": self.view, "clock": self.clock,
			"time_left": self.time_left, "best_col": self.best_col, "star": self.star, "used": used}

	def from_dict(self, data):
		world, loop = int(data["world"]), int(data["loop"])
		if not (0 <= world < WORLDS and 0 <= loop < LOOPS) or int(data["lives"]) < 1:
			raise ValueError("bad saved game")
		self.world, self.loop = world, loop
		self.start_world()
		self.score = int(data["score"])
		self.lives = int(data["lives"])
		self.new_highscore = False
		if "col" not in data:
			return                    # saved between worlds or after a lost life
		col, lvl = int(data["col"]), int(data["lvl"])
		view = float(data["view"])
		for c, l in data.get("used", []):
			if 0 <= c < len(self.cols):
				self.cols[c].used.add(int(l))
		self.clock = float(data.get("clock", 0.0))
		if not (0 <= col < len(self.cols) and 0 <= lvl < LEVELS and self.plat(col, lvl) and 0.0 <= view <= col):
			return                    # odd position: start the world from the beginning
		self.col, self.lvl, self.view = col, lvl, view
		self.facing = 1 if int(data.get("facing", 1)) >= 0 else -1
		self.time_left = float(data.get("time_left", self.time_left))
		self.best_col = int(data.get("best_col", col))
		self.star = max(0.0, min(STAR_TIME, float(data.get("star", 0.0))))
