# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Brick Breaker: bat, ball and a wall of bricks.
# Pure Python, no Enigma2 imports.  Places are pixels on a 1280x720 screen,
# from the top left corner of the field.
import math
import random

try:
	from .glide import glide
except ImportError:                    # the tests
	from glide import glide

W, H = 860, 680
COLS, ROWS = 14, 9
BRICK_W, BRICK_H, WALL_X, WALL_Y = 60, 26, 10, 50
BAT_Y, BAT_H = 640, 18
BATS = (90, 130, 190)
BALL_R = 9
START_SPEED, MOST_SPEED = 330.0, 620.0
BAT_SPEED = 500.0, 950.0      # at first, with the key held (glide.py)
GIFTS = ("wide", "slow", "balls", "life")
GIFT_W, GIFT_H, GIFT_SPEED = 44, 22, 150.0
LONG = 14.0                   # seconds a wide bat lasts
LIVES = 3
EXTRA_LIFE = 10000
LEVELS = (                    # 1-6: a brick of that colour, S: needs two hits, X: cannot be broken
	("", "11111111111111", "22222222222222", "33333333333333", "44444444444444", "55555555555555"),
	("......11......", ".....1221.....", "....123321....", "...12344321...", "..1234554321..", ".123456654321.", "12345666654321"),
	("1.2.3.4.5.6.1.", ".2.3.4.5.6.1.2", "3.4.5.6.1.2.3.", ".4.5.6.1.2.3.4", "5.6.1.2.3.4.5.", ".6.1.2.3.4.5.6"),
	("SSSSSSSSSSSSSS", "S111111111111S", "S1..........1S", "S1..333333..1S", "S1..........1S", "S111111111111S", "SSSSS....SSSSS"),
	("..44......44..", ".4444....4444.", "44444444444444", "44444444444444", ".444444444444.", "..4444444444..", "....444444....", "......44......"),
	("22X22....22X22", "22X22....22X22", "33333SSSS33333", "33333SSSS33333", "55555....55555", "55X55....55X55"),
	("1............1", "21..........12", "321........123", "4321......1234", "54321....12345", "654321..123456", "SSSSSS..SSSSSS"),
	("..5..5..5..5..", ".555555555555.", "55S55S55S55S55", "55555555555555", "..5........5..", ".55........55.", "X............X"),
	("X333X333X333XX", ".3S3.3S3.3S3..", ".333.333.333..", "..............", "..222.222.222.", "..2S2.2S2.2S2.", "XX222X222X222X"),
	("SSSSSSSSSSSSSS", "61616161616161", "16161616161616", "SS.SS.SS.SS.SS", "52525252525252", "25252525252525", "X..X..XX..X..X"),
)
READY, PLAY, LOST, NEXT, OVER = "ready", "play", "lost", "next", "over"


class Ball:
	def __init__(self, x, y, dx, dy):
		self.x, self.y, self.dx, self.dy = x, y, dx, dy         # dx, dy: the way, 1 long


class Game:
	def __init__(self, level=0, rng=None):
		self.rng = rng or random.Random()
		self.score = 0
		self.lives = LIVES
		self.level = level
		self.held = 0.0               # how long the arrow key is down
		self.start()

	def start(self):
		"""The wall of the level; from the last level on they begin again, faster."""
		rows = LEVELS[self.level % len(LEVELS)]
		self.bricks = {}              # (column, row) -> [kind, hits it needs, 0 for never]
		for r, row in enumerate(rows):
			for c, kind in enumerate(row):
				if kind not in ". ":
					self.bricks[c, r] = [kind, {"S": 2, "X": 0}.get(kind, 1)]
		self.ready()

	def ready(self):
		self.state = READY
		self.bat = W / 2.0
		self.width = 1
		self.wide = 0.0
		self.speed = min(MOST_SPEED - 100, START_SPEED + 12 * self.level)
		self.balls = [Ball(self.bat, BAT_Y - BALL_R, 0, -1)]
		self.gifts = []               # [kind, x, y]

	def left(self):
		return sum(1 for kind, hits in self.bricks.values() if hits)

	def launch(self):
		if self.state == READY:
			a = self.rng.uniform(-0.5, 0.5)
			self.balls[0].dx, self.balls[0].dy = math.sin(a), -math.cos(a)
			self.state = PLAY
			return True
		return False

	def goOn(self):
		"""After a lost ball or a cleared level."""
		if self.state == LOST:
			self.ready()
		elif self.state == NEXT:
			self.level += 1
			self.start()

	def addScore(self, points):
		before = self.score
		self.score += points
		if self.score // EXTRA_LIFE > before // EXTRA_LIFE:
			self.lives += 1

	# ---- the course of time ----------------------------------------------------------
	def update(self, dt, way=0):
		"""way: -1, 0 or 1, the arrow key that is held down."""
		if self.state not in (READY, PLAY):
			return
		half = BATS[self.width] / 2.0
		self.held, move = glide(self.held, way, dt, *BAT_SPEED)
		self.bat = max(half, min(W - half, self.bat + move))
		if self.state == READY:
			self.balls[0].x = self.bat
			return
		if self.wide > 0:
			self.wide -= dt
			if self.wide <= 0:
				self.width = 1
		self.speed = min(MOST_SPEED, self.speed + 2.2 * dt)
		steps = max(1, int(math.ceil(self.speed * dt / (BALL_R * 0.8))))
		for ball in list(self.balls):
			for k in range(steps):
				if not self.fly(ball, self.speed * dt / steps):
					self.balls.remove(ball)
					break
				if self.state != PLAY:
					return
		self.fall(dt)
		if not self.balls:
			self.lives -= 1
			self.state = LOST if self.lives else OVER

	def fly(self, ball, way):
		"""One small step; False when the ball is lost."""
		ball.x += ball.dx * way
		self.hitBrick(ball, True)
		if self.state != PLAY:
			return True
		ball.y += ball.dy * way
		self.hitBrick(ball, False)
		if ball.x < BALL_R:
			ball.x, ball.dx = BALL_R, abs(ball.dx)
		elif ball.x > W - BALL_R:
			ball.x, ball.dx = W - BALL_R, -abs(ball.dx)
		if ball.y < BALL_R:
			ball.y, ball.dy = BALL_R, abs(ball.dy)
		half = BATS[self.width] / 2.0
		if ball.dy > 0 and BAT_Y - BALL_R <= ball.y <= BAT_Y + BAT_H and abs(ball.x - self.bat) <= half + BALL_R:
			a = max(-1.0, min(1.0, (ball.x - self.bat) / half)) * 1.05      # the edge of the bat sends it aside
			ball.dx, ball.dy = math.sin(a), -math.cos(a)
			ball.y = BAT_Y - BALL_R
		return ball.y < H + BALL_R

	def hitBrick(self, ball, sideways):
		c0, c1 = [int((ball.x + d - WALL_X) // BRICK_W) for d in (-BALL_R, BALL_R)]
		r0, r1 = [int((ball.y + d - WALL_Y) // BRICK_H) for d in (-BALL_R, BALL_R)]
		hit = [(c, r) for c in range(c0, c1 + 1) for r in range(r0, r1 + 1) if (c, r) in self.bricks]
		if not hit:
			return
		c, r = min(hit, key=lambda p: abs(WALL_X + (p[0] + 0.5) * BRICK_W - ball.x) / BRICK_W + abs(WALL_Y + (p[1] + 0.5) * BRICK_H - ball.y) / BRICK_H)
		if sideways:
			right = ball.dx < 0
			ball.x = WALL_X + (c + right) * BRICK_W + (BALL_R + 0.01) * (1 if right else -1)
			ball.dx = -ball.dx
		else:
			below = ball.dy < 0
			ball.y = WALL_Y + (r + below) * BRICK_H + (BALL_R + 0.01) * (1 if below else -1)
			ball.dy = -ball.dy
			if abs(ball.dx) < 0.06:                # never for ever up and down
				ball.dx = 0.12 if self.rng.random() < 0.5 else -0.12
		if abs(ball.dy) < 0.15:                        # nor from side to side
			ball.dy = 0.2 if ball.dy > 0 else -0.2
		n = math.hypot(ball.dx, ball.dy)
		ball.dx, ball.dy = ball.dx / n, ball.dy / n
		self.breakBrick(c, r)

	def breakBrick(self, c, r):
		brick = self.bricks[c, r]
		if not brick[1]:
			return
		brick[1] -= 1
		self.addScore(20 if brick[0] == "S" else 10 * int(brick[0]) + 10)
		if brick[1]:
			return
		del self.bricks[c, r]
		if self.rng.random() < 0.13 and len(self.gifts) < 3:
			kind = self.rng.choice(("wide", "wide", "slow", "slow", "balls", "balls", "balls", "life"))
			self.gifts.append([kind, WALL_X + (c + 0.5) * BRICK_W, WALL_Y + (r + 0.5) * BRICK_H])
		if not self.left():
			self.addScore(500 + 100 * self.level)
			self.state = NEXT

	def fall(self, dt):
		for gift in list(self.gifts):
			gift[2] += GIFT_SPEED * dt
			if abs(gift[2] - BAT_Y - BAT_H / 2.0) < (GIFT_H + BAT_H) / 2.0 and abs(gift[1] - self.bat) < (GIFT_W + BATS[self.width]) / 2.0:
				self.gifts.remove(gift)
				self.take(gift[0])
			elif gift[2] > H + GIFT_H:
				self.gifts.remove(gift)

	def take(self, kind):
		self.addScore(50)
		if kind == "wide":
			self.width, self.wide = 2, LONG
		elif kind == "slow":
			self.speed = max(START_SPEED * 0.85, self.speed * 0.7)
		elif kind == "life":
			self.lives += 1
		elif self.balls:
			first = self.balls[0]
			for turn in (-0.45, 0.45):
				a = math.atan2(first.dy, first.dx) + turn
				dx, dy = math.cos(a), math.sin(a)
				if len(self.balls) < 6:
					self.balls.append(Ball(first.x, first.y, dx, dy if abs(dy) > 0.2 else -0.3))
