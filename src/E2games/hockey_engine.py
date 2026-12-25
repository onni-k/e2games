# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - air hockey against the computer, seen from above.  Original rules
# code.  Pure Python, no Enigma2 imports, so it can be tested anywhere.
#
# The table is W x H pixels; you play from the left, the computer from the
# right.  Paddles stay in their own half.  First to WIN goals wins.

import math
import random

try:
	from .glide import glide
except ImportError:                    # the tests
	from glide import glide

W, H = 900, 500
GOAL = 170                    # goal mouth width
PUCK_R = 17
PADDLE_R = 30
PUCK_MAX = 1000.0
PUCK_FRICTION = 0.12          # part of the speed lost every second
WALL_BOUNCE = 0.9
PADDLE_BOUNCE = 0.85
PADDLE_ACCEL = 4200.0
# Your paddle, across and up / down: at first, with the key held (glide.py).  A short
# press must be worth it, most players tap: it moves about two paddles far.
PLAYER_SPEED = ((520.0, 900.0), (480.0, 900.0))
PLAYER_FLAT = 0.3             # seconds until a held key gets faster
COAST = 0.12                  # seconds the paddle runs out after the key: one key at a time, so this makes slanting ways
WIN = 7
SERVE_TIME = 1.0
GOAL_TIME = 1.6
CORNER = 70                   # rounded corners of the table
STALL_TIME = 5.0              # a puck that does not move for this long is served again
# computer levels: top speed, reaction (how far ahead it guesses), aim noise
LEVELS = ((220.0, 0.05, 90.0), (340.0, 0.08, 55.0), (440.0, 0.10, 30.0))


class Disc:
	def __init__(self, x, y, r):
		self.x, self.y, self.r = float(x), float(y), r
		self.vx = self.vy = 0.0

	def speed(self):
		return math.hypot(self.vx, self.vy)


class Game:
	PLAY, GOAL_PAUSE, SERVE, OVER = "play", "goal", "serve", "over"

	def __init__(self, level=1, seed=None):
		self.level = level
		self.rng = random.Random(seed)
		self.wins = [0, 0]
		self.held = [0.0, 0.0]
		self.new_game()

	def new_game(self):
		self.score = [0, 0]
		self.player = Disc(110, H / 2.0, PADDLE_R)
		self.computer = Disc(W - 110, H / 2.0, PADDLE_R)
		self.puck = Disc(W / 2.0, H / 2.0, PUCK_R)
		self.winner = None
		self.last_goal = None
		self.serve(0 if self.rng.random() < 0.5 else 1)

	def serve(self, side):
		"""Put the puck on the side of the player who lost the last goal."""
		p = self.puck
		p.x = W / 2.0 - 140 if side == 0 else W / 2.0 + 140
		p.y = H / 2.0
		p.vx = p.vy = 0.0
		self.player.x = min(self.player.x, p.x - 90.0 if side == 0 else W / 2.0 - 60)      # you stay where you are, off the puck
		self.computer.x, self.computer.y = W - 110.0, H / 2.0
		self.player.vx = self.player.vy = self.computer.vx = self.computer.vy = 0.0
		self.state = self.SERVE
		self.timer = SERVE_TIME
		self.aim_noise = 0.0
		self.still = 0.0

	# ---- running -------------------------------------------------------------
	def update(self, dt, keys):
		"""keys: (dx, dy) of the arrows held down, each -1, 0 or 1.
		Returns "goal0" (you scored), "goal1", "hit", "wall" or None."""
		if self.state == self.OVER:
			return None
		if self.state == self.GOAL_PAUSE:
			self.move_player(dt, keys)           # already get ready for the next one
			self.timer -= dt
			if self.timer <= 0:
				if self.winner is not None:
					self.state = self.OVER
				else:
					self.serve(0 if self.last_goal == 1 else 1)
			return None
		event = None
		steps = max(1, int(math.ceil(dt / 0.005)))
		h = dt / steps
		for k in range(steps):
			self.move_player(h, keys)
			if self.state == self.SERVE:
				self.timer -= h
				if self.timer <= 0:
					self.state = self.PLAY
			else:
				self.move_computer(h)
			e = self.move_puck(h)
			if self.state == self.PLAY:
				self.still = self.still + h if self.puck.speed() < 25 else 0.0
				if self.still > STALL_TIME:
					# stuck somewhere: serve again on the side where it lies
					self.serve(0 if self.puck.x < W / 2.0 else 1)
					return "stall"
			if e:
				event = e
				if e.startswith("goal"):
					return e
		return event

	def accelerate(self, d, ax, ay, h, top):
		d.vx += ax * h
		d.vy += ay * h
		s = d.speed()
		if s > top:
			d.vx *= top / s
			d.vy *= top / s

	def move_player(self, h, keys):
		p = self.player
		# each direction on its own: a key held speeds up, without a key it runs out
		for i, axis in enumerate(("vx", "vy")):
			self.held[i], way = glide(self.held[i], keys[i], h, *PLAYER_SPEED[i], flat=PLAYER_FLAT)
			v = getattr(p, axis)
			if keys[i]:
				v = way / h
			else:
				less = PLAYER_SPEED[i][0] * h / COAST
				v = max(0.0, abs(v) - less) * (1 if v > 0 else -1)
			setattr(p, axis, v)
		self.slide_paddle(p, h, 0)

	def slide_paddle(self, p, h, side):
		p.x += p.vx * h
		p.y += p.vy * h
		lo = p.r if side == 0 else W / 2.0 + p.r
		hi = W / 2.0 - p.r if side == 0 else W - p.r
		if p.x < lo:
			p.x, p.vx = lo, 0.0
		if p.x > hi:
			p.x, p.vx = hi, 0.0
		if p.y < p.r:
			p.y, p.vy = p.r, 0.0
		if p.y > H - p.r:
			p.y, p.vy = H - p.r, 0.0

	def computer_target(self):
		top, ahead, noise = LEVELS[self.level]
		pk = self.puck
		px, py = pk.x + pk.vx * ahead, pk.y + pk.vy * ahead
		px = min(max(px, PUCK_R), W - PUCK_R)
		py = min(max(py, PUCK_R), H - PUCK_R)
		if pk.x > W / 2.0 - 40 and (pk.vx > -150 or pk.x > W * 0.7):
			# attack: come at the puck from behind, aiming at your goal
			gx, gy = 0.0, H / 2.0 + self.aim_noise
			dx, dy = px - gx, py - gy
			L = math.hypot(dx, dy) or 1.0
			return px + dx / L * (PUCK_R + PADDLE_R - 6), py + dy / L * (PUCK_R + PADDLE_R - 6)
		# defend: between the puck and the goal
		gx = W - 70.0
		t = 0.25
		y = H / 2.0 + (py - H / 2.0) * 0.6
		return gx - (gx - px) * t * 0.3, min(max(y, H / 2.0 - GOAL / 2.0), H / 2.0 + GOAL / 2.0)

	def move_computer(self, h):
		top, ahead, noise = LEVELS[self.level]
		c = self.computer
		tx, ty = self.computer_target()
		dx, dy = tx - c.x, ty - c.y
		dist = math.hypot(dx, dy)
		if dist > 1:
			want = min(top, dist * 8)
			wx, wy = dx / dist * want, dy / dist * want
			ax, ay = (wx - c.vx) * 12, (wy - c.vy) * 12
			a = math.hypot(ax, ay)
			if a > PADDLE_ACCEL:
				ax, ay = ax / a * PADDLE_ACCEL, ay / a * PADDLE_ACCEL
			self.accelerate(c, ax, ay, h, top)
		else:
			c.vx *= 0.8
			c.vy *= 0.8
		self.slide_paddle(c, h, 1)

	def move_puck(self, h):
		pk = self.puck
		event = None
		f = max(0.0, 1 - PUCK_FRICTION * h)
		pk.vx *= f
		pk.vy *= f
		pk.x += pk.vx * h
		pk.y += pk.vy * h
		for paddle in (self.player, self.computer):
			if self.hit(paddle):
				event = "hit"
				if paddle is self.computer:
					self.aim_noise = self.rng.uniform(-1, 1) * LEVELS[self.level][2]
		# goals
		in_mouth = abs(pk.y - H / 2.0) < GOAL / 2.0 - 2
		if pk.x < -PUCK_R and in_mouth:
			return self.goal(1)
		if pk.x > W + PUCK_R and in_mouth:
			return self.goal(0)
		# walls (the goal mouths are open)
		if pk.y < pk.r:
			pk.y, pk.vy = pk.r, abs(pk.vy) * WALL_BOUNCE
			event = "wall"
		if pk.y > H - pk.r:
			pk.y, pk.vy = H - pk.r, -abs(pk.vy) * WALL_BOUNCE
			event = "wall"
		if not in_mouth:
			if pk.x < pk.r:
				pk.x, pk.vx = pk.r, abs(pk.vx) * WALL_BOUNCE
				event = "wall"
			if pk.x > W - pk.r:
				pk.x, pk.vx = W - pk.r, -abs(pk.vx) * WALL_BOUNCE
				event = "wall"
		# rounded corners
		for cx in (CORNER, W - CORNER):
			for cy in (CORNER, H - CORNER):
				if (pk.x - cx) * (cx - W / 2.0) > 0 and (pk.y - cy) * (cy - H / 2.0) > 0:
					dx, dy = pk.x - cx, pk.y - cy
					d = math.hypot(dx, dy)
					if d > CORNER - pk.r:
						nx, ny = dx / d, dy / d
						pk.x, pk.y = cx + nx * (CORNER - pk.r), cy + ny * (CORNER - pk.r)
						dot = pk.vx * nx + pk.vy * ny
						if dot > 0:
							pk.vx -= (1 + WALL_BOUNCE) * dot * nx
							pk.vy -= (1 + WALL_BOUNCE) * dot * ny
						event = "wall"
		if in_mouth:
			# the posts at the ends of the goal mouth
			for gx in (0.0, float(W)):
				for gy in (H / 2.0 - GOAL / 2.0, H / 2.0 + GOAL / 2.0):
					dx, dy = pk.x - gx, pk.y - gy
					d = math.hypot(dx, dy)
					if 0 < d < pk.r:
						nx, ny = dx / d, dy / d
						pk.x, pk.y = gx + nx * pk.r, gy + ny * pk.r
						dot = pk.vx * nx + pk.vy * ny
						if dot < 0:
							pk.vx -= 2 * dot * nx
							pk.vy -= 2 * dot * ny
		# a puck pinned against a wall pushes the paddle away instead
		for paddle in (self.player, self.computer):
			dx, dy = paddle.x - pk.x, paddle.y - pk.y
			d = math.hypot(dx, dy)
			reach = pk.r + paddle.r
			if 0 < d < reach:
				paddle.x, paddle.y = pk.x + dx / d * reach, pk.y + dy / d * reach
				paddle.vx = paddle.vy = 0.0
		s = pk.speed()
		if s > PUCK_MAX:
			pk.vx *= PUCK_MAX / s
			pk.vy *= PUCK_MAX / s
		return event

	def hit(self, paddle):
		pk = self.puck
		dx, dy = pk.x - paddle.x, pk.y - paddle.y
		d = math.hypot(dx, dy)
		reach = pk.r + paddle.r
		if d >= reach or d == 0:
			return False
		nx, ny = dx / d, dy / d
		pk.x, pk.y = paddle.x + nx * reach, paddle.y + ny * reach
		rx, ry = pk.vx - paddle.vx, pk.vy - paddle.vy
		dot = rx * nx + ry * ny
		if dot < 0:
			rx -= (1 + PADDLE_BOUNCE) * dot * nx
			ry -= (1 + PADDLE_BOUNCE) * dot * ny
			pk.vx, pk.vy = rx + paddle.vx, ry + paddle.vy
			return True
		return False

	def goal(self, side):
		self.score[side] += 1
		self.last_goal = side
		self.state = self.GOAL_PAUSE
		self.timer = GOAL_TIME
		if self.score[side] >= WIN:
			self.winner = side
			self.wins[side] += 1
		return "goal%d" % side
