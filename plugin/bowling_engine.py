# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - ten-pin bowling: lane and pin physics (seen from above) and scoring.
# Pure Python, no Enigma2 imports, so it can be tested on any machine.
# Units are metres and seconds. x = across the lane (0 = middle, + = right),
# y = along the lane from the foul line (0) towards the pins.

import math
import random

LANE_HALF = 0.533             # half the lane width
GUTTER = 0.12                 # gutter width on each side
HEAD_PIN = 18.29              # distance from the foul line to the head pin
PIN_SPACE = 0.3048            # distance between pin centres
DECK_END = HEAD_PIN + 0.86    # behind the pin deck is the pit
PIT_END = DECK_END + 0.45
BALL_R = 0.109
PIN_R = 0.061
BALL_MASS = 7.0
PIN_MASS = 1.5
OIL_END = 10.0                # the ball only hooks after the oiled part of the lane
HOOK = 0.2                    # sideways acceleration per spin step (m/s^2)
BALL_FRICTION = 0.07          # slowing down of the ball (m/s^2)
PIN_FRICTION = 2.2            # pins sliding on the deck slow down fast
DOWN_SPEED = 1.0              # a pin moved faster than this falls over
FALL_TIME = 0.35              # seconds a falling pin keeps hitting others
LYING = 1.6                   # a pin lying down reaches this many pin radii
PIN_BOUNCE = 0.5
PIN_SCATTER = 0.6             # pins fly off up to this many radians to either side
ROLL_TIME_MAX = 9.0
SETTLE_TIME = 1.6             # after the ball reaches the pit, wait this long
MIN_SPEED, MAX_SPEED = 5.5, 9.5
MAX_ANGLE = 2.2               # degrees left or right
SPIN_STEPS = 3                # spin from -3 (hooks left) to 3 (hooks right)


def pin_spots():
	"""Pin positions 1..10 (index 0..9): head pin first, back row last."""
	spots = []
	row_gap = PIN_SPACE * math.sqrt(3) / 2.0
	for row in range(4):
		for i in range(row + 1):
			x = (i - row / 2.0) * PIN_SPACE
			spots.append((x, HEAD_PIN + row * row_gap))
	# usual numbering: 1 / 2 3 / 4 5 6 / 7 8 9 10, left to right as the bowler sees them
	return spots


PIN_SPOTS = pin_spots()


class Pin(object):
	def __init__(self, index):
		self.index = index
		self.x, self.y = PIN_SPOTS[index]
		self.vx = self.vy = 0.0
		self.standing = True
		self.down = False           # knocked over this roll (or before)
		self.fall = 0.0             # time since it started to fall
		self.angle = 0.0            # direction it lies in when down
		self.gone = False           # fell into the pit or the gutter: no longer on the deck


class Lane(object):
	"""One roll: a ball rolls down the lane into the pins that are still standing."""

	def __init__(self, standing=None, rng=None):
		self.rng = rng or random.Random()
		self.pins = [Pin(i) for i in range(10)]
		for p in self.pins:
			if standing is not None and p.index not in standing:
				p.standing, p.down, p.gone = False, True, True
		self.ball = None
		self.time = 0.0
		self.pit_time = None
		self.done = False
		self.gutter = False
		self.hits = []              # (x, y) of pin hits, for sounds / effects

	def throw(self, x, angle, spin, power):
		"""x: start position, angle: degrees (+ right), spin: -3..3, power: 0..1."""
		speed = MIN_SPEED + (MAX_SPEED - MIN_SPEED) * max(0.0, min(1.0, power))
		a = math.radians(max(-MAX_ANGLE, min(MAX_ANGLE, angle)))
		self.ball = {"x": max(-LANE_HALF + BALL_R, min(LANE_HALF - BALL_R, x)), "y": 0.0,
			"vx": speed * math.sin(a), "vy": speed * math.cos(a), "spin": spin, "roll": 0.0}
		self.time = 0.0

	def standing(self):
		return [p.index for p in self.pins if p.standing]

	def knocked(self, before):
		return len([i for i in before if not self.pins[i].standing])

	# ---- simulation ----------------------------------------------------
	def update(self, dt):
		if self.done or not self.ball:
			return
		steps = max(1, int(math.ceil(dt / 0.003)))
		h = dt / steps
		for i in range(steps):
			self.step(h)
			if self.done:
				return

	def step(self, h):
		self.time += h
		b = self.ball
		if b["y"] < PIT_END:
			# the ball
			if not self.gutter:
				if b["y"] > OIL_END:
					b["vx"] += b["spin"] * HOOK * h
				speed = math.hypot(b["vx"], b["vy"])
				if speed > 0:
					k = max(0.0, speed - BALL_FRICTION * h) / speed
					b["vx"] *= k
					b["vy"] *= k
				if abs(b["x"]) > LANE_HALF and b["y"] < HEAD_PIN - 0.3:
					# off the edge before the pins: into the gutter, straight to the pit
					self.gutter = True
					b["x"] = math.copysign(LANE_HALF + GUTTER / 2.0, b["x"])
					b["vx"] = 0.0
			b["x"] += b["vx"] * h
			b["y"] += b["vy"] * h
			b["roll"] += math.hypot(b["vx"], b["vy"]) * h
			if not self.gutter and abs(b["x"]) > LANE_HALF + GUTTER / 2.0:
				b["x"] = math.copysign(LANE_HALF + GUTTER / 2.0, b["x"])
				b["vx"] = -b["vx"] * 0.3
			if not self.gutter:
				for p in self.pins:
					if not p.gone:
						self.collide_ball(b, p)
		elif self.pit_time is None:
			self.pit_time = self.time
		# the pins
		pins = [p for p in self.pins if not p.gone]
		for p in pins:
			if p.vx or p.vy:
				speed = math.hypot(p.vx, p.vy)
				k = max(0.0, speed - PIN_FRICTION * h) / speed if speed else 0.0
				p.vx *= k
				p.vy *= k
				p.x += p.vx * h
				p.y += p.vy * h
			if p.down and not p.standing:
				p.fall += h
			if abs(p.x) > LANE_HALF + 0.02 or p.y > DECK_END:
				p.gone = True
				self.knock(p)
		for i in range(len(pins)):
			for j in range(i + 1, len(pins)):
				self.collide_pins(pins[i], pins[j])
		# finished?
		if self.pit_time is not None and self.time - self.pit_time > SETTLE_TIME:
			self.done = True
		if self.time > ROLL_TIME_MAX:
			self.done = True

	def knock(self, p):
		if p.standing:
			p.standing = False
			p.down = True
			p.fall = 0.0
			p.angle = math.atan2(p.vy, p.vx) if (p.vx or p.vy) else self.rng.uniform(0, 2 * math.pi)

	def collide_ball(self, b, p):
		dx, dy = p.x - b["x"], p.y - b["y"]
		dist = math.hypot(dx, dy)
		if dist >= BALL_R + PIN_R or dist == 0:
			return
		nx, ny = dx / dist, dy / dist
		rel = (b["vx"] - p.vx) * nx + (b["vy"] - p.vy) * ny
		if rel <= 0:
			return
		e = 0.75
		j = (1 + e) * rel / (1 / BALL_MASS + 1 / PIN_MASS)
		b["vx"] -= j / BALL_MASS * nx
		b["vy"] -= j / BALL_MASS * ny
		# a pin flies off a little to one side, as real pins tumble
		turn = self.rng.uniform(-0.25, 0.25)
		c, s = math.cos(turn), math.sin(turn)
		px, py = nx * c - ny * s, nx * s + ny * c
		p.vx += j / PIN_MASS * px
		p.vy += j / PIN_MASS * py
		overlap = BALL_R + PIN_R - dist
		p.x += nx * overlap
		p.y += ny * overlap
		self.hits.append((p.x, p.y))
		if math.hypot(p.vx, p.vy) > DOWN_SPEED:
			self.knock(p)

	def collide_pins(self, a, c):
		# a pin lying down reaches further than a standing one
		ra = PIN_R * (LYING if a.down else 1.0)
		rc = PIN_R * (LYING if c.down else 1.0)
		dx, dy = c.x - a.x, c.y - a.y
		dist = math.hypot(dx, dy)
		if dist >= ra + rc or dist == 0:
			return
		nx, ny = dx / dist, dy / dist
		rel = (a.vx - c.vx) * nx + (a.vy - c.vy) * ny
		if rel <= 0:
			return
		j = (1 + PIN_BOUNCE) * rel / 2.0
		turn = self.rng.uniform(-PIN_SCATTER, PIN_SCATTER)
		cs, sn = math.cos(turn), math.sin(turn)
		px, py = nx * cs - ny * sn, nx * sn + ny * cs
		a.vx -= j * px
		a.vy -= j * py
		c.vx += j * px
		c.vy += j * py
		self.hits.append((c.x, c.y))
		for p in (a, c):
			if math.hypot(p.vx, p.vy) > DOWN_SPEED:
				self.knock(p)


# ---- scoring ------------------------------------------------------------------

def scores(rolls):
	"""Running total after each frame, None where it cannot be counted yet."""
	out = []
	total = 0
	i = 0
	for frame in range(10):
		if i >= len(rolls):
			break
		if frame == 9:
			tenth = rolls[i:i + 3]
			need = 3 if (len(tenth) >= 1 and tenth[0] == 10) or (len(tenth) >= 2 and tenth[0] + tenth[1] == 10) else 2
			if len(tenth) < need:
				out.append(None)
				break
			total += sum(tenth[:need])
			out.append(total)
			break
		if rolls[i] == 10:
			if len(rolls) < i + 3:
				out.append(None)
				i += 1
				continue
			total += 10 + rolls[i + 1] + rolls[i + 2]
			out.append(total)
			i += 1
		else:
			if len(rolls) < i + 2:
				out.append(None)
				break
			if rolls[i] + rolls[i + 1] == 10:
				if len(rolls) < i + 3:
					out.append(None)
					i += 2
					continue
				total += 10 + rolls[i + 2]
			else:
				total += rolls[i] + rolls[i + 1]
			out.append(total)
			i += 2
	# once a frame is unknown, later totals are unknown too
	seen_none = False
	for k in range(len(out)):
		if out[k] is None:
			seen_none = True
		if seen_none:
			out[k] = None
	return out


def marks(rolls):
	"""Text for the small boxes of each frame: "X", "/", "-" or a number."""
	frames = []
	i = 0
	for frame in range(10):
		if i >= len(rolls):
			break
		if frame < 9:
			if rolls[i] == 10:
				frames.append(["", "X"])
				i += 1
				continue
			first = rolls[i]
			box = ["-" if first == 0 else str(first)]
			if i + 1 < len(rolls):
				second = rolls[i + 1]
				box.append("/" if first + second == 10 else ("-" if second == 0 else str(second)))
			frames.append(box)
			i += 2
		else:
			box = []
			standing = 10
			for k, n in enumerate(rolls[i:i + 3]):
				if n == standing and standing == 10:
					box.append("X")
					standing = 10
				elif n == standing:
					box.append("/")
					standing = 10
				else:
					box.append("-" if n == 0 else str(n))
					standing -= n
			frames.append(box)
	return frames


class Game(object):
	"""A game of ten frames for one player."""
	AIM, ROLL, OVER = "aim", "roll", "over"

	def __init__(self, highscore=0, rng=None):
		self.highscore = highscore
		self.rng = rng or random.Random()
		self.new_game()

	def new_game(self):
		self.rolls = []
		self.frame = 0              # 0..9
		self.ball_in_frame = 0      # 0, 1 (and 2 in the tenth)
		self.standing = list(range(10))
		self.lane = Lane(self.standing, self.rng)
		self.state = self.AIM
		self.last = None            # what the last roll did: "strike", "spare", "gutter", number
		self.new_highscore = False

	def total(self):
		s = [v for v in scores(self.rolls) if v is not None]
		return s[-1] if s else 0

	def throw(self, x, angle, spin, power):
		if self.state != self.AIM:
			return
		self.before = list(self.standing)
		self.lane = Lane(self.standing, self.rng)
		self.lane.throw(x, angle, spin, power)
		self.state = self.ROLL

	def update(self, dt):
		if self.state != self.ROLL:
			return False
		self.lane.update(dt)
		if self.lane.done:
			self.finish_roll()
			return True
		return False

	def finish_roll(self):
		lane = self.lane
		n = lane.knocked(self.before)
		self.rolls.append(n)
		left = [i for i in self.before if lane.pins[i].standing]
		full_rack = len(self.before) == 10
		if n == 10 and full_rack:
			self.last = "strike"
		elif not left:
			self.last = "spare"
		elif lane.gutter and n == 0:
			self.last = "gutter"
		else:
			self.last = n
		# next ball
		if self.frame < 9:
			if not left or self.ball_in_frame == 1:
				self.frame += 1
				self.ball_in_frame = 0
				self.standing = list(range(10))
			else:
				self.ball_in_frame = 1
				self.standing = left
		else:
			tenth = self.rolls[len(self.rolls) - (self.ball_in_frame + 1):]
			bonus = tenth[0] == 10 or (len(tenth) >= 2 and tenth[0] + tenth[1] == 10)
			self.ball_in_frame += 1
			if self.ball_in_frame == 3 or (self.ball_in_frame == 2 and not bonus):
				self.state = self.OVER
				if self.total() > self.highscore:
					self.highscore = self.total()
					self.new_highscore = True
				return
			self.standing = left if left else list(range(10))
		self.lane = Lane(self.standing, self.rng)
		self.state = self.AIM
