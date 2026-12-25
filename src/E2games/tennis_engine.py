# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Table Tennis: two bats and a ball, the player on the left.
# Pure Python, no Enigma2 imports.  Places are pixels on a 1280x720 screen,
# from the top left corner of the field.
import math
import random

try:
	from .glide import glide
except ImportError:                    # the tests
	from glide import glide

W, H = 860, 680
BAT_W, BAT_H = 16, 110
BAT_X = 36                    # from the edge of the field to the bat
BALL_R = 10
BAT_SPEED = 460.0, 900.0      # at first, with the key held (glide.py)
START_SPEED, MOST_SPEED = 430.0, 1000.0
FASTER = 1.05                 # with every hit
STEEP = 0.95                  # the way off the end of a bat, from straight ahead
LEVELS = ((330.0, 58.0), (440.0, 38.0), (580.0, 30.0))         # the computer: speed of its bat, how far off it guesses
POINTS = (11, 21, 5)          # to win
WAIT = 1.1                    # seconds between a point and the next ball
READY, PLAY, POINT, OVER = "ready", "play", "point", "over"
ME, COMPUTER = 0, 1


class Game:
	def __init__(self, level=1, target=11, rng=None):
		self.rng = rng or random.Random()
		self.level, self.target = level, target
		self.score = [0, 0]
		self.bats = [H / 2.0, H / 2.0]        # the middle of each bat
		self.last = None                      # who made the last point
		self.longest = 0
		self.held = 0.0                       # how long the arrow key is down
		self.wait = 0.0
		self.state = READY
		self.serve(self.rng.choice((ME, COMPUTER)))

	def serve(self, to):
		"""The ball in the middle, on its way to one of the players."""
		a = self.rng.uniform(0.15, 0.6) * self.rng.choice((-1, 1))
		self.x, self.y = W / 2.0, H / 2.0 + self.rng.uniform(-140, 140)
		self.dx, self.dy = math.cos(a) * (1 if to == COMPUTER else -1), math.sin(a)
		self.speed = START_SPEED
		self.rally = 0
		self.guess()

	def start(self):
		if self.state == READY:
			self.state = PLAY
			return True
		return False

	# ---- the computer ----------------------------------------------------------------
	def arrival(self):
		"""Where the ball will reach the computer's bat, with all bounces."""
		way = (W - BAT_X - BALL_R - self.x) / max(0.05, self.dx)
		room = H - 2.0 * BALL_R
		y = (self.y - BALL_R + self.dy * way) % (2 * room)
		return BALL_R + (y if y <= room else 2 * room - y)

	def guess(self):
		"""Called when the ball changes sides: where the computer sends its bat."""
		if self.dx > 0:
			off = LEVELS[self.level][1] * self.speed / START_SPEED
			self.goal = self.arrival() + self.rng.gauss(0, off) + self.rng.uniform(-28, 28)
		else:
			self.goal = H / 2.0

	# ---- the course of time ----------------------------------------------------------
	def moveBat(self, who, way):
		self.bats[who] = max(BAT_H / 2.0, min(H - BAT_H / 2.0, self.bats[who] + way))

	def update(self, dt, way=0):
		"""way: -1, 0 or 1, the arrow key that is held down."""
		if self.state not in (PLAY, POINT):
			return
		self.held, move = glide(self.held, way, dt, *BAT_SPEED)
		self.moveBat(ME, move)
		most = LEVELS[self.level][0] * dt
		self.moveBat(COMPUTER, max(-most, min(most, self.goal - self.bats[COMPUTER])))
		if self.state == POINT:
			self.wait -= dt
			if self.wait <= 0:
				self.serve(1 - self.last)
				self.state = PLAY
			return
		steps = max(1, int(math.ceil(self.speed * dt / (BALL_R * 0.8))))
		way = self.speed * dt / steps
		for k in range(steps):
			self.fly(way)
			if self.state != PLAY:
				return

	def fly(self, way):
		"""One small step of the ball."""
		self.x += self.dx * way
		self.y += self.dy * way
		if self.y < BALL_R:
			self.y, self.dy = 2 * BALL_R - self.y, abs(self.dy)
		elif self.y > H - BALL_R:
			self.y, self.dy = 2 * (H - BALL_R) - self.y, -abs(self.dy)
		who = COMPUTER if self.dx > 0 else ME
		front = BAT_X + BAT_W + BALL_R        # how far from the edge the ball meets the bat
		edge = W - self.x if who == COMPUTER else self.x
		if front - BAT_W - BALL_R <= edge <= front and abs(self.y - self.bats[who]) <= BAT_H / 2.0 + BALL_R:
			self.hit(who, front)
		elif edge < -BALL_R:
			self.point(1 - who)

	def hit(self, who, front):
		a = max(-1.0, min(1.0, (self.y - self.bats[who]) / (BAT_H / 2.0))) * STEEP
		self.dx, self.dy = math.cos(a) * (1 if who == ME else -1), math.sin(a)
		self.x = front if who == ME else W - front
		self.speed = min(MOST_SPEED, self.speed * FASTER)
		self.rally += 1
		self.longest = max(self.longest, self.rally)
		self.guess()

	def point(self, who):
		self.score[who] += 1
		self.last = who
		self.goal = H / 2.0
		self.wait = WAIT
		self.state = OVER if self.score[who] >= self.target else POINT
