# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - minigolf: 18 holes seen from above.  Original rules code and
# courses.  Pure Python, no Enigma2 imports, so it can be tested anywhere.
#
# Coordinates are course pixels (the course picture is 900 x 640 on a
# 1280 x 720 screen).  Walls are line segments with a thickness, the ball
# rolls with friction, bounces off walls, bumpers and moving obstacles, slows
# down in sand, rolls down slopes and goes back with a penalty stroke from
# water.

import math

W, H = 900, 640
R = 7.0                      # ball radius
CUP = 11.0                   # cup radius
WALL = 8.0                   # wall thickness
BLADE = 8.0                  # windmill blade thickness
FRICTION = 85.0              # rolling: pixels / s / s
DRAG = 0.5                   # and a part of the speed every second
SAND_FRICTION = 520.0
SAND_DRAG = 2.4
WALL_BOUNCE = 0.78
BUMPER_BOUNCE = 1.0
MIN_SPEED, MAX_SPEED = 40.0, 900.0
SINK_SPEED = 260.0           # faster than this, the ball rolls over the cup
STOP_SPEED = 5.0
MAX_STROKES = 7              # a hole ends at this many strokes
PLAYERS = 4

# ---- the courses --------------------------------------------------------------


def rect(x0, y0, x1, y1):
	return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def octagon(cx, cy, rx, ry):
	pts = []
	for i in range(8):
		a = math.pi / 8 + i * math.pi / 4
		pts.append((round(cx + math.cos(a) * rx / math.cos(math.pi / 8)), round(cy + math.sin(a) * ry / math.cos(math.pi / 8))))
	return pts


def hexagon(cx, cy, rx, ry):
	return [(round(cx + math.cos(i * math.pi / 3) * rx), round(cy + math.sin(i * math.pi / 3) * ry)) for i in range(6)]


HOLES = [
	{"name": "Straight", "par": 2, "outline": rect(100, 250, 800, 390), "tee": (160, 320), "cup": (740, 320)},
	{"name": "Corner", "par": 2, "outline": [(100, 120), (640, 120), (640, 560), (500, 560), (500, 260), (100, 260)],
		"tee": (160, 190), "cup": (570, 500)},
	{"name": "Bumpers", "par": 2, "outline": rect(120, 140, 780, 500), "tee": (180, 320), "cup": (720, 320),
		"bumpers": [(340, 240, 22), (450, 320, 24), (340, 400, 22), (580, 240, 20), (580, 400, 20)]},
	{"name": "Sand trap", "par": 3, "outline": rect(100, 180, 800, 460), "tee": (160, 240), "cup": (740, 400),
		"sand": [rect(380, 180, 520, 405)]},
	{"name": "Pond", "par": 3, "outline": octagon(450, 320, 340, 210), "tee": (160, 320), "cup": (740, 320),
		"water": [octagon(450, 320, 150, 130)]},
	{"name": "Uphill", "par": 2, "outline": rect(100, 260, 800, 380), "tee": (160, 320), "cup": (740, 320),
		"slopes": [(rect(340, 260, 600, 380), (-150, 0))]},
	{"name": "Windmill", "par": 3, "outline": rect(100, 250, 800, 390), "tee": (160, 320), "cup": (740, 320),
		"walls": [[(450, 250), (450, 296)], [(450, 344), (450, 390)]],
		"mills": [(400, 250, 108, 1.3)]},
	{"name": "Zigzag", "par": 3, "outline": rect(100, 100, 800, 540), "tee": (160, 170), "cup": (740, 470),
		"walls": [[(100, 250), (650, 250)], [(250, 390), (800, 390)]]},
	{"name": "Funnel", "par": 2, "outline": hexagon(450, 320, 340, 200), "tee": (180, 320), "cup": (700, 320),
		"walls": [[(450, 147), (600, 296)], [(450, 493), (600, 344)]]},
	{"name": "Hairpin", "par": 3, "outline": rect(100, 120, 800, 520), "tee": (160, 220), "cup": (160, 420),
		"walls": [[(100, 320), (640, 320)]]},
	{"name": "Sand ring", "par": 3, "outline": rect(120, 120, 780, 520), "tee": (200, 320), "cup": (600, 320),
		"sand": [octagon(600, 320, 95, 95)], "fairway": [octagon(600, 320, 38, 38)]},
	{"name": "Gate", "par": 3, "outline": rect(100, 250, 800, 390), "tee": (160, 320), "cup": (740, 320),
		"walls": [[(470, 250), (470, 298)], [(470, 342), (470, 390)]],
		"sliders": [(436, 270, 436, 370, 22, 52, 3.2)]},
	{"name": "Pocket", "par": 3, "outline": rect(120, 120, 780, 520), "tee": (200, 320), "cup": (600, 320),
		"walls": [[(660, 250), (540, 250), (540, 390), (660, 390)]]},
	{"name": "Bowl", "par": 2, "outline": octagon(450, 320, 300, 200), "tee": (210, 220), "cup": (450, 320),
		"slopes": [([(450, 320), (150, 100), (150, 540)], (90, 0)), ([(450, 320), (750, 100), (750, 540)], (-90, 0)),
			([(450, 320), (150, 100), (750, 100)], (0, 90)), ([(450, 320), (150, 540), (750, 540)], (0, -90))]},
	{"name": "Bridge", "par": 2, "outline": rect(100, 180, 800, 460), "tee": (160, 320), "cup": (740, 320),
		"water": [rect(300, 180, 600, 298), rect(300, 342, 600, 460)]},
	{"name": "Pinball", "par": 3, "outline": hexagon(450, 320, 360, 230), "tee": (170, 320), "cup": (650, 220),
		"bumpers": [(300, 220, 20), (300, 420, 20), (420, 320, 22), (540, 210, 20), (540, 430, 20), (640, 320, 22), (420, 470, 16), (420, 170, 16)]},
	{"name": "Maze", "par": 4, "outline": rect(100, 100, 800, 540), "tee": (175, 160), "cup": (700, 180),
		"walls": [[(250, 100), (250, 440)], [(400, 540), (400, 200)], [(550, 100), (550, 440)]]},
	{"name": "Finale", "par": 3, "outline": rect(100, 120, 800, 520), "tee": (160, 400), "cup": (730, 300),
		"slopes": [(rect(240, 120, 380, 520), (0, -110))], "water": [octagon(520, 230, 70, 60)],
		"sand": [rect(520, 420, 680, 520)], "bumpers": [(620, 330, 18)],
		"mills": [(600, 120, 100, 1.0)]},
]


def edges(points, closed=True):
	n = len(points)
	out = []
	for i in range(n if closed else n - 1):
		out.append((points[i], points[(i + 1) % n]))
	return out


def inside(points, x, y):
	"""Point in polygon (even-odd rule)."""
	c = False
	n = len(points)
	j = n - 1
	for i in range(n):
		xi, yi = points[i]
		xj, yj = points[j]
		if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / float(yj - yi) + xi:
			c = not c
		j = i
	return c


def nearest(ax, ay, bx, by, px, py):
	dx, dy = bx - ax, by - ay
	L = dx * dx + dy * dy
	t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
	return ax + dx * t, ay + dy * t


class Course(object):
	"""One hole, ready for the physics."""

	def __init__(self, number):
		spec = HOLES[number]
		self.number = number
		self.spec = spec
		self.par = spec["par"]
		self.outline = spec["outline"]
		self.tee = spec["tee"]
		self.cup = spec["cup"]
		self.segments = edges(self.outline)
		for wall in spec.get("walls", []):
			self.segments += edges(wall, False)
		self.bumpers = spec.get("bumpers", [])
		self.sand = spec.get("sand", [])
		self.fairway = spec.get("fairway", [])     # holes in the sand
		self.water = spec.get("water", [])
		self.slopes = spec.get("slopes", [])
		self.mills = spec.get("mills", [])
		self.sliders = spec.get("sliders", [])

	# ---- moving obstacles ------------------------------------------------------
	def mill_angle(self, mill, clock):
		return (mill[3] * clock) % (math.pi / 2)

	def mill_segments(self, mill, clock):
		x, y, L, w = mill
		a = self.mill_angle(mill, clock)
		out = []
		for k in range(2):
			b = a + k * math.pi / 2
			dx, dy = math.cos(b) * L, math.sin(b) * L
			out.append(((x - dx, y - dy), (x + dx, y + dy)))
		return out

	def slider_box(self, s, clock):
		x0, y0, x1, y1, w, h, period = s
		t = (1 - math.cos(2 * math.pi * clock / period)) / 2.0
		cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
		v = math.pi / period * math.sin(2 * math.pi * clock / period)
		return cx - w / 2.0, cy - h / 2.0, w, h, (x1 - x0) * v, (y1 - y0) * v

	# ---- areas -----------------------------------------------------------------
	def in_sand(self, x, y):
		return any(inside(p, x, y) for p in self.sand) and not any(inside(p, x, y) for p in self.fairway)

	def in_water(self, x, y):
		return any(inside(p, x, y) for p in self.water)

	def slope(self, x, y):
		ax = ay = 0.0
		for pts, (sx, sy) in self.slopes:
			if inside(pts, x, y):
				ax += sx
				ay += sy
		return ax, ay

	def free(self, x, y, clock=None):
		"""Can the ball lie here (still obstacles only, unless clock is given)?"""
		if not inside(self.outline, x, y):
			return False
		for (a, b) in self.segments:
			nx, ny = nearest(a[0], a[1], b[0], b[1], x, y)
			if (x - nx) ** 2 + (y - ny) ** 2 < (R + WALL / 2) ** 2:
				return False
		for bx, by, br in self.bumpers:
			if (x - bx) ** 2 + (y - by) ** 2 < (R + br) ** 2:
				return False
		return True


class Ball(object):
	def __init__(self, x, y):
		self.x, self.y = float(x), float(y)
		self.vx = self.vy = 0.0

	def speed(self):
		return math.hypot(self.vx, self.vy)


def bounce(ball, nx, ny, e, ox=0.0, oy=0.0):
	"""Reflect the ball's speed off a surface with normal n moving at (ox, oy)."""
	rx, ry = ball.vx - ox, ball.vy - oy
	dot = rx * nx + ry * ny
	if dot < 0:
		rx -= (1 + e) * dot * nx
		ry -= (1 + e) * dot * ny
		ball.vx, ball.vy = rx + ox, ry + oy


def push_segment(ball, a, b, reach, e, ox=0.0, oy=0.0):
	nx, ny = nearest(a[0], a[1], b[0], b[1], ball.x, ball.y)
	dx, dy = ball.x - nx, ball.y - ny
	d2 = dx * dx + dy * dy
	if d2 >= reach * reach:
		return False
	d = math.sqrt(d2)
	if d < 1e-6:
		# right on the line: push it out sideways
		sx, sy = b[0] - a[0], b[1] - a[1]
		L = math.hypot(sx, sy) or 1.0
		dx, dy, d = -sy / L, sx / L, 1.0
		if dx * ball.vx + dy * ball.vy > 0:
			dx, dy = -dx, -dy
	nx, ny = dx / d, dy / d
	ball.x += nx * (reach - d)
	ball.y += ny * (reach - d)
	bounce(ball, nx, ny, e, ox, oy)
	return True


def step_ball(course, ball, clock, dt):
	"""Move the ball by dt.  Returns "cup", "water" or None."""
	speed = ball.speed()
	n = max(1, int(math.ceil(speed * dt / 2.0)))
	h = dt / n
	for k in range(n):
		t = clock + k * h
		ax, ay = course.slope(ball.x, ball.y)
		# a slowly rolling ball near the cup is pulled in by the edge
		cx, cy = course.cup
		dx, dy = cx - ball.x, cy - ball.y
		dist = math.hypot(dx, dy)
		speed = ball.speed()
		if dist < CUP + 3 and speed < 220 and dist > 0:
			ax += dx / dist * 300
			ay += dy / dist * 300
		ball.vx += ax * h
		ball.vy += ay * h
		speed = ball.speed()
		if speed > 0:
			sand = course.in_sand(ball.x, ball.y)
			drop = ((SAND_FRICTION if sand else FRICTION) + (SAND_DRAG if sand else DRAG) * speed) * h
			if drop >= speed and not (ax or ay):
				ball.vx = ball.vy = 0.0
			else:
				f = max(0.0, speed - drop) / speed
				ball.vx *= f
				ball.vy *= f
		ball.x += ball.vx * h
		ball.y += ball.vy * h
		# walls
		reach = R + WALL / 2
		for a, b in course.segments:
			push_segment(ball, a, b, reach, WALL_BOUNCE)
		for bx, by, br in course.bumpers:
			dx, dy = ball.x - bx, ball.y - by
			d = math.hypot(dx, dy)
			if 0 < d < R + br:
				nx, ny = dx / d, dy / d
				ball.x, ball.y = bx + nx * (R + br), by + ny * (R + br)
				bounce(ball, nx, ny, BUMPER_BOUNCE)
		for mill in course.mills:
			mx, my, L, w = mill
			for a, b in course.mill_segments(mill, t):
				# speed of the blade where the ball touches it
				nx, ny = nearest(a[0], a[1], b[0], b[1], ball.x, ball.y)
				ox, oy = -w * (ny - my), w * (nx - mx)
				push_segment(ball, a, b, R + BLADE / 2, 0.6, ox, oy)
		for s in course.sliders:
			x, y, w, hh, ox, oy = course.slider_box(s, t)
			nx = min(max(ball.x, x), x + w)
			ny = min(max(ball.y, y), y + hh)
			dx, dy = ball.x - nx, ball.y - ny
			d = math.hypot(dx, dy)
			if d < R:
				if d < 1e-6:
					dx, dy, d = (ball.x - (x + w / 2.0)), (ball.y - (y + hh / 2.0)), None
					d = math.hypot(dx, dy) or 1.0
					ball.x, ball.y = nx + dx / d * R, ny + dy / d * R
				else:
					ball.x += dx / d * (R - d)
					ball.y += dy / d * (R - d)
				bounce(ball, dx / d, dy / d, 0.6, ox, oy)
		# cup and water
		dist = math.hypot(ball.x - cx, ball.y - cy)
		if dist < CUP - 2 and ball.speed() < SINK_SPEED:
			ball.x, ball.y = cx, cy
			ball.vx = ball.vy = 0.0
			return "cup"
		if course.in_water(ball.x, ball.y):
			return "water"
	return None


def shot_speed(power):
	"""Power 0..1 from the meter to the ball's start speed."""
	return MIN_SPEED + (MAX_SPEED - MIN_SPEED) * max(0.0, min(1.0, power)) ** 1.6


class Game(object):
	AIM, MOVING, HOLED, OVER = "aim", "moving", "holed", "over"

	def __init__(self, players=1):
		self.players = max(1, min(PLAYERS, players))
		self.clock = 0.0
		self.new_game()

	def new_game(self, players=None):
		if players is not None:
			self.players = max(1, min(PLAYERS, players))
		self.scores = [[None] * len(HOLES) for p in range(self.players)]
		self.start_hole(0)

	def start_hole(self, number):
		self.hole = number
		self.course = Course(number)
		self.turn = 0
		self.start_player()

	def start_player(self):
		self.ball = Ball(*self.course.tee)
		self.last = self.course.tee      # where the last shot was played from
		self.strokes = 0
		self.state = self.AIM
		self.message = None
		self.timer = 0.0
		self.still = 0.0

	# ---- playing -------------------------------------------------------------
	def shoot(self, angle, power):
		"""angle in degrees (0 = right, 90 = down), power 0..1."""
		if self.state != self.AIM:
			return False
		a = math.radians(angle)
		v = shot_speed(power)
		self.last = (self.ball.x, self.ball.y)
		self.ball.vx, self.ball.vy = math.cos(a) * v, math.sin(a) * v
		self.strokes += 1
		self.state = self.MOVING
		self.message = None
		self.still = 0.0
		self.timer = 0.0
		return True

	def update(self, dt):
		"""Run the game; returns True when something new happened for the screen."""
		self.clock += dt
		if self.state == self.MOVING:
			self.timer += dt
			what = step_ball(self.course, self.ball, self.clock - dt, dt)
			if what == "cup":
				self.holed()
				return True
			if what == "water":
				self.strokes += 1                    # penalty stroke
				self.ball = Ball(*self.last)
				self.message = "water"
				return self.rest()
			if self.ball.speed() < STOP_SPEED:
				self.still += dt
			else:
				self.still = 0.0
			if self.still > 0.25 or self.timer > 25:
				self.ball.vx = self.ball.vy = 0.0
				return self.rest()
		return False

	def rest(self):
		"""The ball stopped (not in the cup)."""
		if self.strokes >= MAX_STROKES:
			self.message = "max"
			self.finish_player(MAX_STROKES)
			return True
		self.state = self.AIM
		return True

	def holed(self):
		self.message = "holed"
		self.finish_player(min(self.strokes, MAX_STROKES))

	def finish_player(self, strokes):
		self.scores[self.turn][self.hole] = strokes
		self.state = self.HOLED
		self.timer = 0.0

	def next(self):
		"""After a holed ball: the next player, the next hole or the end."""
		if self.state != self.HOLED:
			return
		if self.turn + 1 < self.players:
			self.turn += 1
			self.start_player()
		elif self.hole + 1 < len(HOLES):
			self.start_hole(self.hole + 1)
		else:
			self.state = self.OVER

	# ---- questions -----------------------------------------------------------
	def total(self, player):
		return sum(s for s in self.scores[player] if s is not None)

	def par_played(self, player):
		return sum(HOLES[i]["par"] for i, s in enumerate(self.scores[player]) if s is not None)

	def to_par(self, player):
		return self.total(player) - self.par_played(player)

	def winners(self):
		best = min(self.total(p) for p in range(self.players))
		return [p for p in range(self.players) if self.total(p) == best]

	def trace(self, angle, length=220.0):
		"""Points along the aim line, bouncing off still walls (for the guide)."""
		x, y = self.ball.x, self.ball.y
		a = math.radians(angle)
		dx, dy = math.cos(a), math.sin(a)
		course = self.course
		pts = []
		step = 4.0
		gone = 0.0
		bounced = 0
		while gone < length:
			nx, ny = x + dx * step, y + dy * step
			hit = None
			for s in course.segments:
				px, py = nearest(s[0][0], s[0][1], s[1][0], s[1][1], nx, ny)
				if (nx - px) ** 2 + (ny - py) ** 2 < (R + WALL / 2) ** 2:
					hit = (nx - px, ny - py)
					break
			if hit is None:
				for bx, by, br in course.bumpers:
					if (nx - bx) ** 2 + (ny - by) ** 2 < (R + br) ** 2:
						hit = (nx - bx, ny - by)
						break
			if hit is not None:
				if bounced:
					break
				bounced += 1
				d = math.hypot(*hit) or 1.0
				hx, hy = hit[0] / d, hit[1] / d
				dot = dx * hx + dy * hy
				dx, dy = dx - 2 * dot * hx, dy - 2 * dot * hy
				continue
			x, y = nx, ny
			gone += step
			pts.append((x, y))
		return pts
