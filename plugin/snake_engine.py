# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - snake rules.
# Pure Python, no Enigma2 imports, so it can be tested on any machine.
# Cells are (column, row) pairs; the snake is a list from head to tail.

import random

COLS, ROWS = 24, 16
DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
OPPOSITE = {"up": "down", "down": "up", "left": "right", "right": "left"}
START_LEN = 4
# seconds per step for each speed, sped up a little by every apple eaten
SPEEDS = (0.24, 0.17, 0.12)
SPEEDUP = 0.015               # 1.5 % faster per apple
FASTEST = 0.55                # never faster than this share of the start speed
APPLE_POINTS = (5, 10, 15)    # by speed
BONUS_EVERY = 5               # a bonus appears after every fifth apple
BONUS_TIME = 7.0              # seconds the bonus stays
BONUS_POINTS = 50             # most points for the bonus, less the longer it waits
GROW = 1                      # cells the snake grows per apple
MAX_TURNS = 2                 # turns that can wait for the next step


class Snake(object):
	READY, PLAY, PAUSE, OVER = "ready", "play", "pause", "over"

	def __init__(self, walls=True, speed=1, highscores=None, rng=None):
		self.walls = walls          # False: the snake goes through the edge to the other side
		self.speed = speed
		self.highscores = dict(highscores or {})
		self.rng = rng or random.Random()
		self.new_game()

	# ---- setup -------------------------------------------------------------
	def mode(self):
		"""Key for the high score table: walls on/off and speed."""
		return "%s%d" % ("w" if self.walls else "o", self.speed)

	@property
	def highscore(self):
		return self.highscores.get(self.mode(), 0)

	def new_game(self):
		row = ROWS // 2
		col = COLS // 3
		self.body = [(col - i, row) for i in range(START_LEN)]
		self.direction = "right"
		self.turns = []
		self.grow = 0
		self.score = 0
		self.eaten = 0
		self.state = self.READY
		self.new_highscore = False
		self.timer = 0.0
		self.bonus = None
		self.bonus_left = 0.0
		self.events = []            # "eat", "bonus", "crash" since the last update
		self.crash_at = None        # cell shown as the crash when the game ends
		self.apple = self.free_cell()

	def set_mode(self, walls=None, speed=None):
		if walls is not None:
			self.walls = walls
		if speed is not None:
			self.speed = speed % len(SPEEDS)
		self.new_game()

	def free_cell(self):
		taken = set(self.body)
		if getattr(self, "bonus", None):
			taken.add(self.bonus)
		if getattr(self, "apple", None):
			taken.add(self.apple)
		free = [(c, r) for r in range(ROWS) for c in range(COLS) if (c, r) not in taken]
		return self.rng.choice(free) if free else None

	# ---- control -----------------------------------------------------------
	def turn(self, direction):
		"""Queue a turn; a turn back into the snake or a repeat is ignored."""
		if direction not in DIRS:
			return
		if self.state == self.OVER:
			return
		if self.state == self.READY:
			if direction == OPPOSITE[self.direction]:
				return
			self.state = self.PLAY
		last = self.turns[-1] if self.turns else self.direction
		if direction == last or direction == OPPOSITE[last] or len(self.turns) >= MAX_TURNS:
			return
		self.turns.append(direction)

	def start(self):
		if self.state == self.READY:
			self.state = self.PLAY
		elif self.state == self.OVER:
			self.new_game()

	def toggle_pause(self):
		if self.state == self.PLAY:
			self.state = self.PAUSE
		elif self.state == self.PAUSE:
			self.state = self.PLAY

	def step_time(self):
		return SPEEDS[self.speed] * max(FASTEST, 1.0 - SPEEDUP * self.eaten)

	def bonus_value(self):
		if not self.bonus:
			return 0
		return max(10, int(round(BONUS_POINTS * self.bonus_left / BONUS_TIME)))

	# ---- running -----------------------------------------------------------
	def update(self, dt):
		"""Advance by dt seconds; returns True when the snake moved."""
		if self.state != self.PLAY:
			return False
		moved = False
		if self.bonus:
			self.bonus_left -= dt
			if self.bonus_left <= 0:
				self.bonus = None
				moved = True
		self.timer += dt
		while self.timer >= self.step_time() and self.state == self.PLAY:
			self.timer -= self.step_time()
			self.step()
			moved = True
		return moved

	def step(self):
		if self.turns:
			self.direction = self.turns.pop(0)
		dx, dy = DIRS[self.direction]
		c, r = self.body[0]
		c, r = c + dx, r + dy
		if not self.walls:
			c, r = c % COLS, r % ROWS
		head = (c, r)
		# the tail moves away this step unless the snake is growing
		body = self.body if self.grow else self.body[:-1]
		if not (0 <= c < COLS and 0 <= r < ROWS) or head in body:
			self.crash_at = head if (0 <= c < COLS and 0 <= r < ROWS) else self.body[0]
			self.crash()
			return
		self.body.insert(0, head)
		if self.grow:
			self.grow -= 1
		else:
			self.body.pop()
		if head == self.apple:
			self.eaten += 1
			self.score += APPLE_POINTS[self.speed]
			self.grow += GROW
			self.events.append("eat")
			self.apple = None
			self.apple = self.free_cell()
			if self.eaten % BONUS_EVERY == 0 and self.bonus is None:
				self.bonus = self.free_cell()
				self.bonus_left = BONUS_TIME
			if self.apple is None:
				self.finish()        # the whole board is snake: nothing left to eat
				return
		elif head == self.bonus:
			self.score += self.bonus_value()
			self.events.append("bonus")
			self.bonus = None
		self.check_highscore()

	def check_highscore(self):
		if self.score > self.highscore:
			self.highscores[self.mode()] = self.score
			self.new_highscore = True

	def crash(self):
		self.events.append("crash")
		self.finish()

	def finish(self):
		self.check_highscore()
		self.state = self.OVER
		self.bonus = None

	# ---- drawing -----------------------------------------------------------
	def neighbour_dir(self, a, b):
		"""Direction from cell a to the next cell b (handles wrapping)."""
		dc = (b[0] - a[0]) % COLS
		dr = (b[1] - a[1]) % ROWS
		if dc == 1:
			return "right"
		if dc == COLS - 1:
			return "left"
		if dr == 1:
			return "down"
		return "up"

	def pieces(self):
		"""{cell: picture name} for the snake: head_<dir>, tail_<dir>, body_<a><b>."""
		out = {}
		body = self.body
		for i, cell in enumerate(body):
			if i == 0:
				out[cell] = "head_" + (self.neighbour_dir(body[1], cell) if len(body) > 1 else self.direction)
			elif i == len(body) - 1:
				out[cell] = "tail_" + self.neighbour_dir(cell, body[i - 1])
			else:
				a = self.neighbour_dir(cell, body[i - 1])[0]
				b = self.neighbour_dir(cell, body[i + 1])[0]
				out[cell] = "body_" + "".join(sorted(a + b, key="udlr".index))
		return out
