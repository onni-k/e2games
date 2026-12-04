# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - eight-ball pool: table physics (seen from above), rules and a
# computer player.
# Pure Python, no Enigma2 imports, so it can be tested on any machine.
# Units are pixels of the playing area on a 1280x720 screen: x 0..W, y 0..H.

import math
import random

W, H = 900.0, 450.0
R = 12.0                      # ball radius
FRICTION = 150.0              # slowing down while rolling (px/s^2)
CUSHION = 0.75                # cushions give back this much speed
BALL_BOUNCE = 0.95
MAX_SPEED = 1700.0
MIN_SPEED = 60.0
STOP = 4.0                    # slower than this: the ball stops
POCKET_R = 24.0               # a ball whose centre gets this close drops
CORNER_MOUTH = 34.0           # cushions stop this far from a corner ...
SIDE_MOUTH = 26.0             # ... and this far from the middle of a long side
POCKETS = ((-6.0, -6.0), (W / 2, -14.0), (W + 6.0, -6.0), (-6.0, H + 6.0), (W / 2, H + 14.0), (W + 6.0, H + 6.0))
HEAD_X = W / 4.0              # the break is played from behind this line
FOOT = (W * 0.75, H / 2.0)    # front ball of the rack
SPIN_FOLLOW, SPIN_DRAW = 0.35, -0.5
SOLIDS, STRIPES = tuple(range(1, 8)), tuple(range(9, 16))
LEVELS = ({"aim": 2.2, "power": 0.18}, {"aim": 0.55, "power": 0.06})


class Ball(object):
	def __init__(self, n, x, y):
		self.n = n                  # 0 = cue ball, 8 = black
		self.x, self.y = x, y
		self.vx = self.vy = 0.0
		self.potted = False
		self.pocket = None

	def moving(self):
		return not self.potted and (self.vx or self.vy)


def rack(rng):
	"""The fifteen balls in a triangle: 8 in the middle, a solid and a stripe at the back corners."""
	order = list(range(1, 16))
	order.remove(8)
	rng.shuffle(order)
	spots = []
	dx = R * 2 * math.cos(math.radians(30)) + 0.3
	for row in range(5):
		for i in range(row + 1):
			spots.append((FOOT[0] + row * dx, FOOT[1] + (i - row / 2.0) * (2 * R + 0.3)))
	numbers = [None] * 15
	numbers[4] = 8                  # middle of the third row
	corners = (10, 14)
	solid = [n for n in order if n < 8][0]
	stripe = [n for n in order if n > 8][0]
	numbers[corners[0]], numbers[corners[1]] = (solid, stripe) if rng.random() < 0.5 else (stripe, solid)
	rest = [n for n in order if n not in (solid, stripe)]
	for i in range(15):
		if numbers[i] is None:
			numbers[i] = rest.pop()
	return [Ball(numbers[i], x, y) for i, (x, y) in enumerate(spots)]


class Table(object):
	def __init__(self, rng=None):
		self.rng = rng or random.Random()
		self.balls = [Ball(0, HEAD_X, H / 2.0)] + rack(self.rng)
		self.reset_shot()

	def reset_shot(self):
		self.first_hit = None       # number of the first ball the cue ball touched
		self.potted = []            # numbers potted during this shot, in order
		self.cushion_after = False
		self.events = []            # "ball", "cushion", "pocket" for sounds

	def cue(self):
		return self.balls[0]

	def ball(self, n):
		for b in self.balls:
			if b.n == n:
				return b
		return None

	def on_table(self):
		return [b for b in self.balls if not b.potted]

	def moving(self):
		return any(b.moving() for b in self.balls)

	def free(self, x, y, ignore=None):
		"""True if a ball fits at (x, y)."""
		if not (R <= x <= W - R and R <= y <= H - R):
			return False
		for b in self.balls:
			if b is not ignore and not b.potted and (b.x - x) ** 2 + (b.y - y) ** 2 < (2 * R + 0.5) ** 2:
				return False
		return True

	def place(self, ball, x, y):
		"""Put a potted or moved ball at the nearest free place to (x, y)."""
		for k in range(200):
			a = k * 0.7
			rr = k * 1.5
			px, py = x + math.cos(a) * rr, y + math.sin(a) * rr
			if self.free(px, py, ball):
				ball.x, ball.y = px, py
				ball.vx = ball.vy = 0.0
				ball.potted = False
				ball.pocket = None
				return

	# ---- shooting and moving --------------------------------------------
	def shoot(self, angle, power, spin=0):
		"""angle in degrees (0 = right, 90 = down), power 0..1, spin -1 draw / 0 / 1 follow."""
		self.reset_shot()
		speed = MIN_SPEED + (MAX_SPEED - MIN_SPEED) * max(0.0, min(1.0, power))
		a = math.radians(angle)
		c = self.cue()
		c.vx, c.vy = math.cos(a) * speed, math.sin(a) * speed
		self.spin = spin
		self.shot_dir = (math.cos(a), math.sin(a))
		self.shot_speed = speed

	def update(self, dt):
		moving = [b for b in self.balls if b.moving()]
		if not moving:
			return
		fastest = max(math.hypot(b.vx, b.vy) for b in moving)
		steps = max(1, int(math.ceil(fastest * dt / (R * 0.4))))
		h = dt / steps
		for i in range(steps):
			self.step(h)

	def step(self, h):
		balls = [b for b in self.balls if not b.potted]
		for b in balls:
			if not (b.vx or b.vy):
				continue
			speed = math.hypot(b.vx, b.vy)
			ns = speed - FRICTION * h
			if ns < STOP:
				b.vx = b.vy = 0.0
				continue
			k = ns / speed
			b.vx *= k
			b.vy *= k
			b.x += b.vx * h
			b.y += b.vy * h
			self.cushions(b)
			self.pockets(b)
		live = [b for b in self.balls if not b.potted]
		for i in range(len(live)):
			a = live[i]
			for j in range(i + 1, len(live)):
				c = live[j]
				if not (a.vx or a.vy or c.vx or c.vy):
					continue
				dx, dy = c.x - a.x, c.y - a.y
				d2 = dx * dx + dy * dy
				if d2 >= 4 * R * R or d2 == 0:
					continue
				self.collide(a, c, math.sqrt(d2), dx, dy)

	def in_mouth(self, b):
		"""Near a pocket the cushions stop and the ball can roll in."""
		x, y = b.x, b.y
		near_x = x < CORNER_MOUTH or x > W - CORNER_MOUTH
		near_y = y < CORNER_MOUTH or y > H - CORNER_MOUTH
		if near_x and near_y:
			return True
		if abs(x - W / 2) < SIDE_MOUTH and (y < R * 1.5 or y > H - R * 1.5):
			return True
		return False

	def cushions(self, b):
		if self.in_mouth(b):
			return
		hit = False
		if b.x < R:
			b.x, b.vx, hit = R + (R - b.x), -b.vx * CUSHION, True
		elif b.x > W - R:
			b.x, b.vx, hit = (W - R) - (b.x - (W - R)), -b.vx * CUSHION, True
		if b.y < R:
			b.y, b.vy, hit = R + (R - b.y), -b.vy * CUSHION, True
		elif b.y > H - R:
			b.y, b.vy, hit = (H - R) - (b.y - (H - R)), -b.vy * CUSHION, True
		if hit:
			self.events.append("cushion")
			if self.first_hit is not None:
				self.cushion_after = True

	def pockets(self, b):
		for i, (px, py) in enumerate(POCKETS):
			if (b.x - px) ** 2 + (b.y - py) ** 2 < POCKET_R * POCKET_R:
				self.drop(b, i)
				return
		# a ball that leaves the table through a mouth also drops
		if b.x < -R or b.x > W + R or b.y < -R or b.y > H + R:
			best = min(range(6), key=lambda i: (b.x - POCKETS[i][0]) ** 2 + (b.y - POCKETS[i][1]) ** 2)
			self.drop(b, best)

	def drop(self, b, pocket):
		b.potted = True
		b.pocket = pocket
		b.vx = b.vy = 0.0
		self.potted.append(b.n)
		self.events.append("pocket")

	def collide(self, a, c, dist, dx, dy):
		nx, ny = dx / dist, dy / dist
		rel = (a.vx - c.vx) * nx + (a.vy - c.vy) * ny
		overlap = 2 * R - dist
		a.x -= nx * overlap / 2
		a.y -= ny * overlap / 2
		c.x += nx * overlap / 2
		c.y += ny * overlap / 2
		if rel <= 0:
			return
		j = rel * (1 + BALL_BOUNCE) / 2.0
		a.vx -= j * nx
		a.vy -= j * ny
		c.vx += j * nx
		c.vy += j * ny
		self.events.append("ball")
		for cue, other in ((a, c), (c, a)):
			if cue.n == 0 and self.first_hit is None:
				self.first_hit = other.n
				# top or back spin: the cue ball runs on or comes back a little
				if self.spin:
					k = (SPIN_FOLLOW if self.spin > 0 else SPIN_DRAW) * rel
					cue.vx += self.shot_dir[0] * k
					cue.vy += self.shot_dir[1] * k

	# ---- aiming help ------------------------------------------------------
	def trace(self, angle):
		"""Where the cue ball goes in a straight line: (end x, end y, ball hit or None).
		For a ball hit, the end is the cue ball's centre when it touches."""
		c = self.cue()
		a = math.radians(angle)
		dx, dy = math.cos(a), math.sin(a)
		best_t, best_ball = None, None
		for b in self.balls:
			if b.potted or b is c:
				continue
			# solve |c + t d - b| = 2R
			fx, fy = c.x - b.x, c.y - b.y
			bq = fx * dx + fy * dy
			cq = fx * fx + fy * fy - 4 * R * R
			disc = bq * bq - cq
			if disc < 0:
				continue
			t = -bq - math.sqrt(disc)
			if t > 0 and (best_t is None or t < best_t):
				best_t, best_ball = t, b
		# the cushion line
		tc = []
		if dx > 0:
			tc.append((W - R - c.x) / dx)
		if dx < 0:
			tc.append((R - c.x) / dx)
		if dy > 0:
			tc.append((H - R - c.y) / dy)
		if dy < 0:
			tc.append((R - c.y) / dy)
		t_wall = min(t for t in tc if t >= 0) if tc else 0
		if best_t is not None and best_t < t_wall:
			return c.x + dx * best_t, c.y + dy * best_t, best_ball
		return c.x + dx * t_wall, c.y + dy * t_wall, None


# ---- the game ----------------------------------------------------------------

class Game(object):
	"""Eight-ball for two players (0 and 1); player 1 can be the computer."""
	PLACE, AIM, MOVING, OVER = "place", "aim", "moving", "over"

	def __init__(self, level=1, two_players=False, rng=None):
		self.level = level
		self.two_players = two_players
		self.rng = rng or random.Random()
		self.wins = [0, 0]
		self.breaker = 0
		self.new_game()

	def new_game(self):
		self.table = Table(self.rng)
		self.turn = self.breaker
		self.breaker = 1 - self.breaker      # players take turns to break
		self.groups = [None, None]           # SOLIDS / STRIPES once decided
		self.state = self.PLACE
		self.place_head = True               # the break is played from behind the head line
		self.after_break = False
		self.winner = None
		self.message = "break"               # what just happened, for the screen
		self.potted_by = [[], []]

	def computer_turn(self):
		return not self.two_players and self.turn == 1 and self.state in (self.PLACE, self.AIM)

	def targets(self, player):
		"""Balls the player should hit first."""
		group = self.groups[player]
		if group is None:
			return [b.n for b in self.table.on_table() if b.n not in (0, 8)]
		left = [b.n for b in self.table.on_table() if b.n in group]
		return left if left else [8]

	# ---- ball in hand ------------------------------------------------------
	def place_ok(self, x, y):
		if self.place_head and x > HEAD_X:
			return False
		return self.table.free(x, y, self.table.cue())

	def place_cue(self, x, y):
		if not self.place_ok(x, y):
			return False
		c = self.table.cue()
		c.x, c.y = x, y
		c.potted = False
		c.vx = c.vy = 0.0
		self.state = self.AIM
		return True

	# ---- shots -------------------------------------------------------------
	def shoot(self, angle, power, spin=0):
		if self.state != self.AIM:
			return
		self.shot_targets = self.targets(self.turn)
		self.table.shoot(angle, power, spin)
		self.state = self.MOVING

	def update(self, dt):
		if self.state != self.MOVING:
			return False
		self.table.update(dt)
		if not self.table.moving():
			self.end_shot()
			return True
		return False

	def end_shot(self):
		t = self.table
		me, other = self.turn, 1 - self.turn
		potted = t.potted
		cue_potted = 0 in potted
		eight = 8 in potted
		targets_before = self.shot_targets
		was_break = not self.after_break
		if was_break:
			foul = cue_potted or t.first_hit is None      # on the break any ball may be hit first
		else:
			foul = cue_potted or t.first_hit is None or t.first_hit not in targets_before
		self.after_break = True
		self.place_head = False
		for n in potted:
			if n not in (0, 8):
				self.potted_by[me if self.groups[me] is None or n in self.groups[me] else other].append(n)
		# the black
		if eight:
			if was_break:
				t.place(t.ball(8), FOOT[0], FOOT[1])      # potted on the break: back on its spot
			else:
				cleared = self.groups[me] is not None and targets_before == [8]
				self.finish(me if cleared and not foul else other, "eight" if cleared and not foul else "eight_early" if not cleared else "eight_foul")
				return
		# groups are decided by the first ball potted after the break
		if self.groups[me] is None and not was_break and not foul:
			own = [n for n in potted if n not in (0, 8)]
			if own:
				group = SOLIDS if own[0] < 8 else STRIPES
				self.groups[me] = group
				self.groups[other] = STRIPES if group == SOLIDS else SOLIDS
				self.potted_by = [[], []]
				for n in range(1, 16):
					if n != 8 and t.ball(n).potted:
						self.potted_by[0 if n in self.groups[0] else 1].append(n)
		good = [n for n in potted if n not in (0, 8) and (self.groups[me] is None or n in self.groups[me])]
		if cue_potted:
			t.cue().potted = True
		if foul:
			self.turn = other
			self.state = self.PLACE
			self.message = "foul_cue" if cue_potted else ("foul_miss" if t.first_hit is None else "foul_wrong")
		elif good:
			self.state = self.AIM
			self.message = "again"
		else:
			self.turn = other
			self.state = self.AIM
			self.message = "miss"

	def finish(self, winner, reason):
		self.winner = winner
		self.wins[winner] += 1
		self.state = self.OVER
		self.message = reason

	# ---- computer player ---------------------------------------------------------
	def computer_place(self):
		"""Best place for the cue ball when the computer has it in hand."""
		t = self.table
		best, best_v = None, None
		xs = [x for x in range(40, int(W) - 39, 60) if not self.place_head or x <= HEAD_X]
		for x in xs:
			for y in range(40, int(H) - 39, 60):
				if not self.place_ok(x, y):
					continue
				c = t.cue()
				old = (c.x, c.y, c.potted)
				c.x, c.y, c.potted = x, y, False
				shot = self.plan_shot(0)
				c.x, c.y, c.potted = old
				v = shot[2] if shot else -1
				if best_v is None or v > best_v:
					best, best_v = (x, y), v
		return best or (HEAD_X, H / 2)

	def plan_shot(self, noise=1):
		"""(angle, power, value) for the computer's shot, or None."""
		t = self.table
		c = t.cue()
		if not self.after_break:
			# the break: hard at the front ball
			ang = math.degrees(math.atan2(FOOT[1] - c.y, FOOT[0] - c.x))
			return ang, 1.0, 1.0
		balls = [b for b in t.on_table() if b.n != 0]
		best = None
		for n in self.targets(self.turn):
			b = t.ball(n)
			for px, py in POCKETS:
				# aim a little inside the pocket
				tx, ty = px + (W / 2 - px) * 0.03, py + (H / 2 - py) * 0.03
				d2 = math.hypot(tx - b.x, ty - b.y)
				if d2 == 0:
					continue
				ux, uy = (tx - b.x) / d2, (ty - b.y) / d2
				gx, gy = b.x - ux * 2 * R, b.y - uy * 2 * R      # where the cue ball must be at contact
				d1 = math.hypot(gx - c.x, gy - c.y)
				if d1 < 1:
					continue
				vx, vy = (gx - c.x) / d1, (gy - c.y) / d1
				cut = vx * ux + vy * uy                           # cos of the cut angle
				if cut < 0.3:
					continue
				if not self.clear(c.x, c.y, gx, gy, (0, n)) or not self.clear(b.x, b.y, tx, ty, (0, n)):
					continue
				if not (R <= gx <= W - R and R <= gy <= H - R):
					continue
				value = cut * cut / (1 + d1 / 600.0 + d2 / 400.0)
				# the speed the object ball needs, and the cue ball speed to give it that
				v_obj = math.sqrt(2 * FRICTION * d2) * 1.25 + 80
				v_cue = math.sqrt((v_obj / (cut * (1 + BALL_BOUNCE) / 2.0)) ** 2 + 2 * FRICTION * d1)
				power = (v_cue - MIN_SPEED) / (MAX_SPEED - MIN_SPEED)
				if power > 1.0:
					continue
				if best is None or value > best[2]:
					best = (math.degrees(math.atan2(vy, vx)), max(0.12, power), value)
		if best is None:
			# no clear pot: at least hit one of our own balls
			for n in sorted(self.targets(self.turn), key=lambda n: math.hypot(t.ball(n).x - c.x, t.ball(n).y - c.y)):
				b = t.ball(n)
				if self.clear(c.x, c.y, b.x, b.y, (0, n)):
					return math.degrees(math.atan2(b.y - c.y, b.x - c.x)), 0.35, 0.0
			b = t.ball(self.targets(self.turn)[0])
			return math.degrees(math.atan2(b.y - c.y, b.x - c.x)), 0.4, 0.0
		if noise:
			conf = LEVELS[max(0, min(self.level, len(LEVELS) - 1))]
			ang = best[0] + self.rng.gauss(0, conf["aim"])
			power = max(0.08, min(1.0, best[1] * (1 + self.rng.uniform(-conf["power"], conf["power"]))))
			return ang, power, best[2]
		return best

	def clear(self, x0, y0, x1, y1, skip):
		"""No ball (other than those in skip) lies across the path of a ball from p0 to p1."""
		dx, dy = x1 - x0, y1 - y0
		L2 = dx * dx + dy * dy
		if L2 == 0:
			return True
		for b in self.table.on_table():
			if b.n in skip:
				continue
			t = max(0.0, min(1.0, ((b.x - x0) * dx + (b.y - y0) * dy) / L2))
			px, py = x0 + dx * t, y0 + dy * t
			if (b.x - px) ** 2 + (b.y - py) ** 2 < (2 * R) ** 2:
				return False
		return True

