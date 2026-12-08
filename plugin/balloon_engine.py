# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - "Balloon Flight": a hot air balloon side-scroller.
# Original rules code, graphics and courses.  Pure Python, no Enigma2
# imports, so it can be tested on any machine.
#
# The balloon stays at the same place on the screen while the landscape
# slides past.  The burner (OK held down) lifts the balloon; without it the
# balloon sinks.  Collect coins and keep clear of everything in the way.
# All coordinates are playfield pixels (900 x 640 at 1280 x 720).

import math
import random

FIELD_W, FIELD_H = 900, 640
BALLOON_X = 170                 # left edge of the balloon picture on the playfield
BALLOON_W, BALLOON_H = 80, 112
ENVELOPE = (40, 38, 32)         # hit circle of the envelope: centre x, y and radius
BASKET = (28, 92, 24, 18)       # hit rectangle of the basket
COIN = 30
COIN_REACH = 30                 # how close the coin centre must come to the balloon

GRAVITY = 150.0                 # sinking without the burner (pixels / s / s)
LIFT = 320.0                    # burner
VENT = 220.0                    # DOWN: let hot air out
DRAG = 1.2
MAX_VY = 190.0
SPEEDS = (65.0, 88.0, 110.0)    # how fast the landscape slides (pixels / s)
DEFAULT_SPEED = 1

LIVES = 3
MAX_LIVES = 5
LIFE_COINS = 100                # an extra life for every 100 coins
POINTS_COIN = 10
POINTS_LEVEL = 100              # times the level number
DYING_TIME = 1.6
SAFE_TIME = 2.5                 # no harm after a new balloon
CLEAR_TIME = 3.0
BANNER_TIME = 2.5

# picture sizes (the graphics script makes them this size)
SIZES = {
	"balloon": (BALLOON_W, BALLOON_H), "balloon_burn": (BALLOON_W, BALLOON_H), "balloon_pop": (BALLOON_W, BALLOON_H),
	"coin0": (COIN, COIN), "coin1": (COIN, COIN), "coin2": (COIN, COIN), "coin3": (COIN, COIN),
	"tree_s": (70, 110), "tree_b": (100, 170), "house": (130, 120), "tower": (66, 280),
	"bird0": (52, 32), "bird1": (52, 32), "storm": (200, 100),
	"stal_d": (76, 250), "stal_u": (76, 250), "bat0": (56, 32), "bat1": (56, 32),
	"crate1": (76, 72), "crate2": (76, 144), "crate3": (76, 216), "pipe": (50, 300),
	"hook": (60, 520), "drone0": (64, 32), "drone1": (64, 32), "rack": (110, 260),
	"finish": (50, 260), "cloud_a": (170, 70), "cloud_b": (120, 50),
}

# theme: ceiling and floor the balloon can not pass (soft limits) and the
# pictures it uses
THEMES = {
	"day": {"top": 8, "floor": 582, "bg": "bg_day", "upper": None, "lower": "ground"},
	"dusk": {"top": 8, "floor": 582, "bg": "bg_dusk", "upper": None, "lower": "ground"},
	"cave": {"top": 62, "floor": 576, "bg": "bg_cave", "upper": "cave_top", "lower": "cave_floor"},
	"hall": {"top": 66, "floor": 580, "bg": "bg_hall", "upper": "hall_top", "lower": "hall_floor"},
}
STRIP_PERIOD = 120              # the ground and ceiling pictures repeat after this many pixels
STRIP_H = 80
CLOUD_SPEED = 0.4               # clouds move slower than the landscape (far away)

# the levels: theme, length, smallest gap, space between obstacles, share of
# moving obstacles
LEVELS = [
	{"theme": "day", "length": 4200, "gap": 250, "space": (260, 380), "movers": 0.20},
	{"theme": "cave", "length": 4400, "gap": 250, "space": (250, 370), "movers": 0.20},
	{"theme": "hall", "length": 4600, "gap": 245, "space": (240, 360), "movers": 0.25},
	{"theme": "dusk", "length": 5000, "gap": 235, "space": (230, 340), "movers": 0.30},
	{"theme": "cave", "length": 5200, "gap": 230, "space": (220, 330), "movers": 0.30},
	{"theme": "hall", "length": 5400, "gap": 225, "space": (210, 320), "movers": 0.35},
	{"theme": "day", "length": 5800, "gap": 220, "space": (200, 300), "movers": 0.40},
	{"theme": "cave", "length": 6000, "gap": 215, "space": (190, 290), "movers": 0.40},
	{"theme": "hall", "length": 6400, "gap": 210, "space": (180, 280), "movers": 0.45},
]
START_X = 700                   # first obstacle (world x)


def triangle(w, h, down, parts=4):
	"""Hit rectangles for a spike: base at the top (down=True) or bottom."""
	boxes = []
	for i in range(parts):
		bw = w * 0.7 * (parts - i) / parts
		y0 = h * i / parts
		hh = h / parts
		if not down:
			y0 = h - y0 - hh
		boxes.append(("r", (w - bw) / 2.0, y0, bw, hh))
	return boxes


# hit shapes per picture: ("r", x, y, w, h) or ("c", x, y, r), picture-relative
HITS = {
	"tree_s": [("c", 35, 40, 30), ("r", 29, 66, 12, 44)],
	"tree_b": [("c", 50, 52, 40), ("c", 50, 92, 36), ("r", 42, 120, 16, 50)],
	"house": [("r", 8, 50, 114, 70), ("r", 22, 16, 86, 34)],
	"tower": [("r", 8, 46, 50, 234), ("r", 23, 4, 20, 42)],
	"bird": [("c", 26, 17, 13)],
	"storm": [("r", 14, 14, 172, 62)],
	"stal_d": triangle(76, 250, True),
	"stal_u": triangle(76, 250, False),
	"bat": [("c", 28, 16, 12)],
	"crate1": [("r", 3, 3, 70, 69)],
	"crate2": [("r", 3, 3, 70, 141)],
	"crate3": [("r", 3, 3, 70, 213)],
	"pipe": [("r", 6, 0, 38, 300)],
	"hook": [("r", 27, 0, 6, 460), ("r", 3, 462, 54, 56)],
	"drone": [("r", 6, 6, 52, 22)],
	"rack": [("r", 4, 4, 102, 256)],
}


class Thing(object):
	"""An obstacle or decoration in the world."""
	__slots__ = ("kind", "x", "y", "vx", "amp", "freq", "phase", "base", "anim", "hits", "id")

	def __init__(self, kind, x, y, vx=0.0, amp=0.0, freq=0.0, phase=0.0, anim=False):
		self.kind = kind
		self.x = float(x)
		self.y = float(y)
		self.base = float(y)
		self.vx = vx              # moves to the left in the world by itself
		self.amp = amp            # up and down
		self.freq = freq
		self.phase = phase
		self.anim = anim          # two pictures (wings)
		self.hits = HITS.get(kind, [])
		self.id = 0

	def picture(self, clock):
		if self.anim:
			return "%s%d" % (self.kind, int(clock * 6 + self.phase * 3) % 2)
		return self.kind

	def width(self):
		return SIZES[self.picture(0)][0]

	def move(self, clock, dt):
		if self.vx:
			self.x -= self.vx * dt
		if self.amp:
			self.y = self.base + self.amp * math.sin(2 * math.pi * self.freq * clock + self.phase)


def circleRect(cx, cy, r, x, y, w, h):
	nx = min(max(cx, x), x + w)
	ny = min(max(cy, y), y + h)
	return (cx - nx) ** 2 + (cy - ny) ** 2 < r * r


def rectRect(a, b):
	return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def touches(thing, bx, by):
	"""Does the balloon with its picture at world bx, by touch the thing?"""
	ex, ey, er = bx + ENVELOPE[0], by + ENVELOPE[1], ENVELOPE[2]
	basket = (bx + BASKET[0], by + BASKET[1], BASKET[2], BASKET[3])
	for h in thing.hits:
		if h[0] == "r":
			x, y, w, hh = thing.x + h[1], thing.y + h[2], h[3], h[4]
			if circleRect(ex, ey, er, x, y, w, hh) or rectRect(basket, (x, y, w, hh)):
				return True
		else:
			cx, cy, r = thing.x + h[1], thing.y + h[2], h[3]
			if (cx - ex) ** 2 + (cy - ey) ** 2 < (r + er) ** 2 or circleRect(cx, cy, r, *basket):
				return True
	return False


class Level(object):
	"""The obstacles, coins and clouds of one level, made from a seed."""

	def __init__(self, number, seed=None):
		spec = LEVELS[number]
		self.number = number
		self.spec = spec
		self.theme = THEMES[spec["theme"]]
		self.length = spec["length"]
		self.rng = random.Random(1000 + number if seed is None else seed)
		self.things = []
		self.coins = []           # [x, y] of the coin's top left corner
		self.clouds = []
		self.build()
		for i, t in enumerate(self.things):
			t.id = i

	# ---- building -------------------------------------------------------
	def add(self, kind, x, y, **kw):
		t = Thing(kind, x, y, **kw)
		self.things.append(t)
		return t

	def coinRow(self, x, y, n, rise=0.0):
		"""n coins in a row starting at x with their centres around y."""
		for i in range(n):
			cy = y + rise * (i - (n - 1) / 2.0)
			self.coins.append([x + i * 44 - COIN / 2.0, cy - COIN / 2.0])

	def build(self):
		rng = self.rng
		spec = self.spec
		top, floor = self.theme["top"], self.theme["floor"]
		maker = {"day": self.country, "dusk": self.country, "cave": self.cave, "hall": self.hall}[spec["theme"]]
		x = START_X
		while x < self.length - 500:
			mover = rng.random() < spec["movers"]
			width, gap_top, gap_bottom = maker(x, mover)
			# coins: a row through the free gap, sometimes another before the next one
			mid = (gap_top + gap_bottom) / 2.0
			n = rng.choice((3, 4, 5))
			self.coinRow(x + width / 2.0 - (n - 1) * 22, mid, n)
			space = rng.uniform(*spec["space"]) + (100 if mover else 0)
			if rng.random() < 0.45 and space > 300:
				cy = rng.uniform(top + 80, floor - 80)
				self.coinRow(x + width + space / 2.0 - 44, cy, 3, rng.choice((-20, 0, 20)))
			x += width + space
		self.add("finish", self.length, floor - 252)
		self.dropBadCoins()
		self.coins.sort()
		if spec["theme"] in ("day", "dusk"):
			cx = 0.0
			while cx < self.length * CLOUD_SPEED + FIELD_W:
				self.clouds.append((rng.choice(("cloud_a", "cloud_b")), cx, rng.uniform(20, 200)))
				cx += rng.uniform(260, 520)

	def dropBadCoins(self):
		"""No coin inside an obstacle (moving ones at their middle place)."""
		keep = []
		for cx, cy in self.coins:
			box = (cx, cy, COIN, COIN)
			bad = False
			for t in self.things:
				if t.x > cx + 60 or t.x + SIZES[t.picture(0)][0] < cx - 60:
					continue
				for h in t.hits:
					if h[0] == "r":
						r = (t.x + h[1] - 6, t.y + h[2] - 6, h[3] + 12, h[4] + 12)
					else:
						r = (t.x + h[1] - h[3] - 6, t.y + h[2] - h[3] - 6, 2 * h[3] + 12, 2 * h[3] + 12)
					if rectRect(box, r):
						bad = True
						break
				if bad:
					break
			top, floor = self.theme["top"], self.theme["floor"]
			if not bad and top + 10 <= cy and cy + COIN <= floor - 10:
				keep.append([cx, cy])
		self.coins = keep

	def country(self, x, mover):
		rng = self.rng
		top, floor = self.theme["top"], self.theme["floor"]
		if mover:
			# a few birds flying at different heights
			n = rng.choice((1, 2, 2, 3))
			heights = rng.sample(range(int(top + 30), int(floor - 120), 90), n)
			for i, y in enumerate(sorted(heights)):
				self.add("bird", x + i * 70, y, vx=rng.uniform(25, 55), amp=rng.uniform(10, 25),
					freq=rng.uniform(0.3, 0.6), phase=rng.uniform(0, 6.28), anim=True)
			gaps = sorted(heights)
			# the coins go between the birds or under them
			y = gaps[-1] + 60
			return 70 * n, y, min(floor - 20, y + 140)
		kind = rng.choice(("tree_s", "tree_b", "tree_b", "house", "tower") + (("storm",) if self.number >= 3 else ()))
		if kind == "storm":
			# a thunder cloud up high and a tree or house under it
			below = rng.choice(("tree_s", "house"))
			self.add("storm", x - 40, top + rng.uniform(0, 30))
			w, h = SIZES[below]
			self.add(below, x + (120 - w) / 2.0, floor - h + 4)
			return 120, top + 110, floor - h
		w, h = SIZES[kind]
		self.add(kind, x, floor - h + 4)
		if kind != "tower" and rng.random() < 0.4:
			# two in a row
			kind2 = rng.choice(("tree_s", "tree_b"))
			w2, h2 = SIZES[kind2]
			self.add(kind2, x + w + 10, floor - h2 + 4)
			h = max(h, h2)
			w = w + 10 + w2
		return w, max(top + 20, floor - h - 200), floor - h

	def spikePair(self, x, kind_top, kind_bottom, gap, w):
		"""A spike from the ceiling and one from the floor with a gap between."""
		rng = self.rng
		top, floor = self.theme["top"], self.theme["floor"]
		lo, hi = top + 40 + gap / 2.0, floor - 40 - gap / 2.0
		mid = rng.uniform(lo, hi)
		tip_top, tip_bottom = mid - gap / 2.0, mid + gap / 2.0
		if kind_top:
			ht = SIZES[kind_top][1]
			self.add(kind_top, x, tip_top - ht)
		if kind_bottom:
			self.add(kind_bottom, x, tip_bottom)
		return w, tip_top, tip_bottom

	def cave(self, x, mover):
		rng = self.rng
		top, floor = self.theme["top"], self.theme["floor"]
		gap = self.spec["gap"]
		if mover:
			n = rng.choice((1, 2, 2, 3))
			for i in range(n):
				y = rng.uniform(top + 40, floor - 120)
				self.add("bat", x + i * 80, y, vx=rng.uniform(20, 40), amp=rng.uniform(25, 55),
					freq=rng.uniform(0.25, 0.45), phase=rng.uniform(0, 6.28), anim=True)
			return 80 * n, top + 40, floor - 40
		what = rng.random()
		if what < 0.5:
			return self.spikePair(x, "stal_d", "stal_u", gap + rng.uniform(0, 60), 76)
		if what < 0.75:
			# only from above: long spike, go under it
			tip = rng.uniform(floor - gap - 120, floor - gap)
			self.add("stal_d", x, tip - SIZES["stal_d"][1])
			return 76, tip + 10, floor - 10
		tip = rng.uniform(top + gap, top + gap + 120)
		self.add("stal_u", x, tip)
		return 76, top + 10, tip - 10

	def hall(self, x, mover):
		rng = self.rng
		top, floor = self.theme["top"], self.theme["floor"]
		gap = self.spec["gap"]
		if mover:
			if rng.random() < 0.5:
				# a crate hanging from a crane, going up and down
				amp = rng.uniform(40, 70)
				low = floor - gap - 10           # lowest bottom of the crate
				bottom = low - amp
				self.add("hook", x, bottom - SIZES["hook"][1], amp=amp, freq=rng.uniform(0.15, 0.3), phase=rng.uniform(0, 6.28))
				return 60, low + 20, floor - 10
			n = rng.choice((1, 2))
			for i in range(n):
				y = rng.uniform(top + 40, floor - 110)
				self.add("drone", x + i * 90, y, vx=rng.uniform(15, 40), amp=rng.uniform(40, 90),
					freq=rng.uniform(0.25, 0.5), phase=rng.uniform(0, 6.28), anim=True)
			return 90 * n, top + 40, floor - 40
		what = rng.random()
		if what < 0.45:
			# crates on the floor and a pipe from the ceiling
			n = rng.choice((1, 2, 3))
			ch = SIZES["crate%d" % n][1]
			self.add("crate%d" % n, x, floor - ch + 4)
			room = floor - ch - top
			if room - gap > 40:
				tip = rng.uniform(top + 30, floor - ch - gap)
				self.add("pipe", x + 13, tip - SIZES["pipe"][1])
				return 76, tip + 10, floor - ch - 10
			return 76, top + 20, floor - ch - 10
		if what < 0.7:
			h = SIZES["rack"][1]
			self.add("rack", x, floor - h + 4)
			return 110, top + 20, floor - h - 10
		tip = rng.uniform(floor - gap - 140, floor - gap)
		self.add("pipe", x, tip - SIZES["pipe"][1])
		return 50, tip + 10, floor - 10

	# ---- questions --------------------------------------------------------
	def coinsTotal(self):
		return len(self.coins)


class Game(object):
	TITLE, PLAY, DYING, CLEARED, OVER, WON = "title", "play", "dying", "cleared", "over", "won"

	def __init__(self, highscore=0, reached=0, speed=DEFAULT_SPEED):
		self.highscore = highscore
		self.reached = max(0, min(len(LEVELS) - 1, reached))   # highest level reached
		self.speed = speed if 0 <= speed < len(SPEEDS) else DEFAULT_SPEED
		self.start_level = self.reached
		self.state = self.TITLE
		self.level = None
		self.number = 0
		self.score = 0
		self.lives = LIVES
		self.coins_all = 0
		self.new_highscore = False
		self.reset_flight(0)

	def reset_flight(self, number):
		self.number = number
		self.level = Level(number)
		self.coins = [list(c) for c in self.level.coins]
		self.got = 0              # coins taken on this level
		self.cam = 0.0            # world x of the playfield's left edge
		self.clock = 0.0
		self.timer = 0.0
		self.y = (self.level.theme["top"] + self.level.theme["floor"] - BALLOON_H) / 2.0
		self.vy = 0.0
		self.safe = 0.0
		self.burning = False
		self.venting = False
		self.banner = BANNER_TIME

	# ---- control --------------------------------------------------------
	def choose_level(self, step):
		if self.state == self.TITLE:
			self.start_level = (self.start_level + step) % (self.reached + 1)

	def new_game(self):
		self.score = 0
		self.lives = LIVES
		self.coins_all = 0
		self.new_highscore = False
		self.reset_flight(self.start_level)
		self.state = self.PLAY

	def to_title(self):
		self.state = self.TITLE
		self.start_level = self.reached
		self.reset_flight(self.start_level)

	def set_controls(self, burn, vent):
		self.burning = bool(burn)
		self.venting = bool(vent) and not burn

	def theme(self):
		return self.level.theme

	# ---- running ----------------------------------------------------------
	def balloon_world_x(self):
		return self.cam + BALLOON_X

	def update(self, dt):
		if self.state in (self.TITLE, self.OVER, self.WON):
			self.clock += dt
			return
		self.clock += dt
		self.banner = max(0.0, self.banner - dt)
		level = self.level
		theme = level.theme
		if self.state == self.CLEARED:
			self.timer -= dt
			self.fly(dt, theme, burn=self.y > theme["floor"] - BALLOON_H - 120)
			self.cam += SPEEDS[self.speed] * dt * 0.6
			if self.timer <= 0:
				self.next_level()
			return
		if self.state == self.DYING:
			self.timer -= dt
			self.vy = min(MAX_VY * 1.5, self.vy + GRAVITY * 2.5 * dt)
			self.y = min(theme["floor"] - BALLOON_H, self.y + self.vy * dt)
			if self.timer <= 0:
				self.respawn()
			return
		self.cam += SPEEDS[self.speed] * dt
		for t in level.things:
			if t.vx or t.amp:
				t.move(self.clock, dt)
		self.fly(dt, theme, self.burning, self.venting)
		self.safe = max(0.0, self.safe - dt)
		bx = self.balloon_world_x()
		# coins
		ex, ey = bx + BALLOON_W / 2.0, self.y + BALLOON_H / 2.0
		reach = ENVELOPE[2] + COIN_REACH
		for c in self.coins:
			if c[0] > bx + BALLOON_W + 20:
				break
			if c[0] < bx - 60:
				continue
			cx, cy = c[0] + COIN / 2.0, c[1] + COIN / 2.0
			if (cx - ex) ** 2 + ((cy - ey) * 0.85) ** 2 < reach * reach:
				self.take(c)
		self.coins = [c for c in self.coins if c[0] is not None]
		# obstacles
		if self.safe <= 0:
			for t in self.near(bx - 30, bx + BALLOON_W + 30):
				if t.hits and touches(t, bx, self.y):
					self.crash()
					return
		if bx + BALLOON_W / 2.0 >= level.length + 25:
			self.cleared()

	def fly(self, dt, theme, burn=False, vent=False):
		acc = GRAVITY - (LIFT if burn else 0.0) + (VENT if vent else 0.0)
		self.vy += acc * dt
		self.vy -= self.vy * DRAG * dt
		self.vy = max(-MAX_VY, min(MAX_VY * (1.3 if vent else 1.0), self.vy))
		self.y += self.vy * dt
		if self.y < theme["top"]:
			self.y = theme["top"]
			self.vy = max(0.0, self.vy)
		if self.y > theme["floor"] - BALLOON_H:
			self.y = theme["floor"] - BALLOON_H
			self.vy = min(0.0, self.vy)

	def near(self, x0, x1):
		for t in self.level.things:
			w = SIZES[t.picture(0)][0]
			if t.x <= x1 and t.x + w >= x0:
				yield t

	def take(self, coin):
		coin[0] = None
		self.got += 1
		self.coins_all += 1
		self.add_score(POINTS_COIN)
		if self.coins_all % LIFE_COINS == 0 and self.lives < MAX_LIVES:
			self.lives += 1

	def add_score(self, points):
		self.score += points
		if self.score > self.highscore:
			self.highscore = self.score
			self.new_highscore = True

	def crash(self):
		self.lives -= 1
		self.state = self.DYING
		self.timer = DYING_TIME
		self.vy = 0.0
		self.burning = self.venting = False

	def respawn(self):
		if self.lives <= 0:
			self.state = self.OVER
			return
		self.state = self.PLAY
		self.y = self.safe_height()
		self.vy = 0.0
		self.safe = SAFE_TIME

	def safe_height(self):
		"""A height with nothing in the way for a while ahead."""
		theme = self.level.theme
		bx = self.balloon_world_x()
		things = [t for t in self.near(bx - 20, bx + 260) if t.hits]
		mid = (theme["top"] + theme["floor"] - BALLOON_H) / 2.0
		best = mid
		for d in range(0, 400, 10):
			for y in (mid - d, mid + d):
				if y < theme["top"] or y > theme["floor"] - BALLOON_H:
					continue
				if not any(touches(t, bx + dx, y) for t in things for dx in (0, 80, 160, 240)):
					return y
		return best

	def cleared(self):
		self.state = self.CLEARED
		self.timer = CLEAR_TIME
		self.add_score(POINTS_LEVEL * (self.number + 1))
		if self.number + 1 < len(LEVELS):
			self.reached = max(self.reached, self.number + 1)

	def next_level(self):
		if self.number + 1 >= len(LEVELS):
			self.state = self.WON
			return
		self.reset_flight(self.number + 1)
		self.state = self.PLAY

	def skip_clear(self):
		"""OK during the level end: go on at once."""
		if self.state == self.CLEARED:
			self.timer = 0.0
			self.next_level()

	# ---- for drawing ------------------------------------------------------
	def visible_things(self):
		for t in self.level.things:
			w = SIZES[t.picture(0)][0]
			sx = t.x - self.cam
			if sx < FIELD_W and sx + w > 0:
				yield t, sx

	def visible_coins(self):
		for c in self.coins:
			sx = c[0] - self.cam
			if sx >= FIELD_W:
				break
			if sx + COIN > 0:
				yield c, sx

	def visible_clouds(self):
		cam = self.cam * CLOUD_SPEED
		for kind, x, y in self.level.clouds:
			sx = x - cam
			if sx >= FIELD_W:
				break
			if sx + SIZES[kind][0] > 0:
				yield kind, sx, y

	def coin_picture(self):
		return "coin%d" % (int(self.clock * 8) % 4)

	def balloon_picture(self):
		if self.state == self.DYING:
			return "balloon_pop"
		if self.burning and self.state == self.PLAY:
			return "balloon_burn"
		return "balloon"

	def balloon_visible(self):
		if self.state in (self.TITLE, self.OVER, self.WON):
			return self.state == self.TITLE
		if self.safe > 0 and int(self.clock * 8) % 2:
			return False
		return True

	def progress(self):
		return max(0.0, min(1.0, self.balloon_world_x() / float(self.level.length)))
