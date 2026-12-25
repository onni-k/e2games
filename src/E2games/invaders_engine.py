# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Star Defense rules: a formation of space creatures marches side
# to side and down; the player's ship shoots them from below, hiding behind
# shields. Original creatures and graphics.
# Pure Python, no Enigma2 imports, so it can be tested on any machine.
# Units are pixels of a 1280x720 screen; positions are top-left corners.

import random

try:
	from .glide import glide
except ImportError:                    # the tests
	from glide import glide

FIELD_X, FIELD_Y, FIELD_W, FIELD_H = 40, 40, 740, 650
COLS, ROWS = 9, 5
ALIEN_W, ALIEN_H = 40, 30
GAP_X, GAP_Y = 56, 44
KINDS = (2, 1, 1, 0, 0)          # creature kind by row (top first)
POINTS = (10, 20, 30)            # by kind
START_Y = FIELD_Y + 70
WAVE_DROP = 20                   # each new wave starts this much lower ...
WAVE_DROP_MAX = 4                # ... for at most this many waves
STEP_X, STEP_DOWN = 10, 18
STEP_TIME = 0.55                 # seconds per march step with a full formation
STEP_MIN = 0.035
WAVE_SPEEDUP = 0.08              # each wave marches a little faster
SHIP_W, SHIP_H = 52, 32
SHIP_Y = FIELD_Y + FIELD_H - SHIP_H - 14
SHIP_SPEED = 340.0, 800.0        # pixels per second: at first, with the key held (glide.py)
SHOT_W, SHOT_H = 4, 16
SHOT_SPEED = 720.0
BOMB_W, BOMB_H = 8, 18
BOMB_SPEED = 250.0
BOMBS_MAX = 3
BOMB_TIME = 1.1                  # seconds between creature shots, shorter on later waves
BUNKERS = 4
BLOCK_W, BLOCK_H = 20, 14
BUNKER_SHAPE = ("01110", "11111", "11011")   # blocks of one shield, top row first
BUNKER_Y = SHIP_Y - 90
BLOCK_HP = 3
UFO_W, UFO_H = 64, 28
UFO_Y = FIELD_Y + 26
UFO_SPEED = 150.0
UFO_EVERY = (18.0, 30.0)         # seconds between saucers
UFO_POINTS = (50, 100, 150, 300)
LIVES = 3
EXTRA_LIFE = 1500
RESPAWN_TIME = 1.4
WAVE_PAUSE = 1.6
BOOM_TIME = 0.3


def hit(ax, ay, aw, ah, bx, by, bw, bh):
	return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


class Invaders:
	READY, PLAY, DEAD, WAVE, PAUSE, OVER = "ready", "play", "dead", "wave", "pause", "over"

	def __init__(self, highscore=0, rng=None):
		self.highscore = highscore
		self.rng = rng or random.Random()
		self.new_game()

	# ---- setup -------------------------------------------------------------
	def new_game(self):
		self.score = 0
		self.lives = LIVES
		self.wave = 1
		self.next_extra = EXTRA_LIFE
		self.new_highscore = False
		self.state = self.READY
		self.paused_from = None
		self.ship_x = FIELD_X + (FIELD_W - SHIP_W) / 2.0
		self.move = 0                # -1 left, 0 still, 1 right
		self.held = 0.0              # how long the arrow key is down
		self.build_bunkers()
		self.start_wave()

	def build_bunkers(self):
		self.blocks = {}             # index -> [x, y, hp]
		bw = len(BUNKER_SHAPE[0]) * BLOCK_W
		space = (FIELD_W - BUNKERS * bw) / float(BUNKERS + 1)
		n = 0
		for b in range(BUNKERS):
			bx = FIELD_X + space + b * (bw + space)
			for r, row in enumerate(BUNKER_SHAPE):
				for c, ch in enumerate(row):
					if ch == "1":
						self.blocks[n] = [int(bx + c * BLOCK_W), BUNKER_Y + r * BLOCK_H, BLOCK_HP]
					n += 1

	def start_wave(self):
		self.aliens = {}             # (col, row) -> alive
		for r in range(ROWS):
			for c in range(COLS):
				self.aliens[(c, r)] = True
		self.form_x = float(FIELD_X + 20)
		self.form_y = float(START_Y + WAVE_DROP * min(self.wave - 1, WAVE_DROP_MAX))
		self.dir = 1
		self.step_timer = 0.0
		self.frame = 0
		self.shot = None             # [x, y]
		self.bombs = []              # [x, y]
		self.bomb_timer = 1.5
		self.ufo = None              # [x, direction, points]
		self.ufo_timer = self.rng.uniform(*UFO_EVERY)
		self.booms = []              # [x, y, kind, time left]
		self.popup = None            # (x, y, text, time left)
		self.state_time = 0.0
		self.events = []

	# ---- helpers -----------------------------------------------------------
	def alien_rect(self, c, r):
		return (self.form_x + c * GAP_X, self.form_y + r * GAP_Y, ALIEN_W, ALIEN_H)

	def alive(self):
		return [k for k, v in self.aliens.items() if v]

	def step_time(self):
		share = len(self.alive()) / float(COLS * ROWS)
		t = STEP_TIME * share / (1.0 + WAVE_SPEEDUP * (self.wave - 1))
		return max(STEP_MIN, t)

	def add(self, points):
		self.score += points
		if self.score >= self.next_extra:
			self.lives += 1
			self.next_extra += EXTRA_LIFE
			self.events.append("life")
		if self.score > self.highscore:
			self.highscore = self.score
			self.new_highscore = True

	# ---- control -----------------------------------------------------------
	def set_move(self, direction):
		self.move = direction

	def fire(self):
		if self.state == self.READY:
			self.state = self.PLAY
		if self.state == self.PLAY and self.shot is None:
			self.shot = [self.ship_x + (SHIP_W - SHOT_W) / 2.0, SHIP_Y - SHOT_H]
			self.events.append("fire")

	def toggle_pause(self):
		if self.state == self.PAUSE:
			self.state = self.paused_from
		elif self.state not in (self.OVER,):
			self.paused_from = self.state
			self.state = self.PAUSE

	# ---- running -----------------------------------------------------------
	def update(self, dt, pace=1.0):
		self.events = []
		if self.state in (self.PAUSE, self.OVER):
			return
		self.state_time += dt
		self.booms = [[x, y, k, t - dt] for x, y, k, t in self.booms if t > dt]
		if self.popup:
			x, y, text, t = self.popup
			self.popup = (x, y, text, t - dt) if t > dt else None
		if self.state == self.READY:
			self.move_ship(dt, pace)
			return
		if self.state == self.DEAD:
			if self.state_time >= RESPAWN_TIME:
				if self.lives <= 0:
					self.state = self.OVER
					self.events.append("over")
				else:
					self.state = self.PLAY
					self.ship_x = FIELD_X + (FIELD_W - SHIP_W) / 2.0
			self.move_bombs(dt)
			return
		if self.state == self.WAVE:
			if self.state_time >= WAVE_PAUSE:
				self.wave += 1
				self.start_wave()
				self.state = self.PLAY
			return
		self.move_ship(dt, pace)
		self.move_shot(dt)
		self.march(dt)
		self.drop_bombs(dt)
		self.move_bombs(dt)
		self.move_ufo(dt)
		if not self.alive() and self.state == self.PLAY:
			self.state, self.state_time = self.WAVE, 0.0
			self.shot = None
			self.bombs = []
			self.ufo = None
			self.events.append("wave")

	def move_ship(self, dt, pace):
		# a slow game does not make the player's hand slower: the key counts in real time
		self.held, way = glide(self.held, self.move, dt / pace, *SHIP_SPEED)
		x = self.ship_x + way * pace
		self.ship_x = max(FIELD_X, min(FIELD_X + FIELD_W - SHIP_W, x))

	def move_shot(self, dt):
		if not self.shot:
			return
		x, y = self.shot
		# move in small steps so the shot cannot jump over a creature
		steps = max(1, int(SHOT_SPEED * dt / 10) + 1)
		for i in range(steps):
			y -= SHOT_SPEED * dt / steps
			if y < FIELD_Y:
				self.shot = None
				return
			if self.shot_hits(x, y):
				self.shot = None
				return
		self.shot = [x, y]

	def shot_hits(self, x, y):
		for (c, r) in self.alive():
			if hit(x, y, SHOT_W, SHOT_H, *self.alien_rect(c, r)):
				self.aliens[(c, r)] = False
				ax, ay = self.alien_rect(c, r)[:2]
				self.booms.append([ax, ay, "alien", BOOM_TIME])
				self.add(POINTS[KINDS[r]])
				self.events.append("alien")
				return True
		if self.ufo and hit(x, y, SHOT_W, SHOT_H, self.ufo[0], UFO_Y, UFO_W, UFO_H):
			pts = self.ufo[2]
			self.booms.append([self.ufo[0], UFO_Y, "ufo", BOOM_TIME * 2])
			self.popup = (self.ufo[0], UFO_Y, str(pts), 1.2)
			self.add(pts)
			self.ufo = None
			self.events.append("ufo")
			return True
		for b in self.bombs:
			if hit(x, y, SHOT_W, SHOT_H, b[0], b[1], BOMB_W, BOMB_H):
				self.bombs.remove(b)
				self.booms.append([b[0] - 10, b[1], "spark", BOOM_TIME])
				return True
		return self.damage_block(x, y, SHOT_W, SHOT_H)

	def damage_block(self, x, y, w, h, amount=1):
		for k, blk in self.blocks.items():
			if blk[2] > 0 and hit(x, y, w, h, blk[0], blk[1], BLOCK_W, BLOCK_H):
				blk[2] -= amount
				return True
		return False

	def march(self, dt):
		self.step_timer += dt
		if self.step_timer < self.step_time():
			return
		self.step_timer = 0.0
		self.frame ^= 1
		alive = self.alive()
		if not alive:
			return
		cols = [c for c, r in alive]
		left = self.form_x + min(cols) * GAP_X
		right = self.form_x + max(cols) * GAP_X + ALIEN_W
		if (self.dir > 0 and right + STEP_X > FIELD_X + FIELD_W) or (self.dir < 0 and left - STEP_X < FIELD_X):
			self.form_y += STEP_DOWN
			self.dir = -self.dir
		else:
			self.form_x += self.dir * STEP_X
		self.events.append("step")
		# creatures crush the shields they touch, and win if they reach the ship
		for (c, r) in alive:
			ax, ay, aw, ah = self.alien_rect(c, r)
			for blk in self.blocks.values():
				if blk[2] > 0 and hit(ax, ay, aw, ah, blk[0], blk[1], BLOCK_W, BLOCK_H):
					blk[2] = 0
			if ay + ah >= SHIP_Y:
				self.lives = 0
				self.ship_hit()
				return

	def drop_bombs(self, dt):
		self.bomb_timer -= dt
		if self.bomb_timer > 0 or len(self.bombs) >= BOMBS_MAX:
			return
		self.bomb_timer = max(0.35, BOMB_TIME - 0.08 * (self.wave - 1)) * self.rng.uniform(0.6, 1.4)
		# the lowest creature of a column fires; often the one above the ship
		bottoms = {}
		for (c, r) in self.alive():
			if r > bottoms.get(c, -1):
				bottoms[c] = r
		if not bottoms:
			return
		ship_col = int((self.ship_x + SHIP_W / 2.0 - self.form_x) // GAP_X)
		if ship_col in bottoms and self.rng.random() < 0.4:
			c = ship_col
		else:
			c = self.rng.choice(sorted(bottoms))
		ax, ay, aw, ah = self.alien_rect(c, bottoms[c])
		self.bombs.append([ax + (aw - BOMB_W) / 2.0, ay + ah])

	def move_bombs(self, dt):
		keep = []
		for b in self.bombs:
			b[1] += BOMB_SPEED * dt
			if b[1] > FIELD_Y + FIELD_H:
				continue
			if self.damage_block(b[0], b[1], BOMB_W, BOMB_H):
				continue
			if self.state == self.PLAY and hit(b[0], b[1], BOMB_W, BOMB_H, self.ship_x + 4, SHIP_Y + 6, SHIP_W - 8, SHIP_H - 6):
				self.ship_hit()
				continue
			keep.append(b)
		self.bombs = keep

	def ship_hit(self):
		if self.state != self.PLAY:
			return
		self.lives = max(0, self.lives - 1)
		self.state, self.state_time = self.DEAD, 0.0
		self.booms.append([self.ship_x, SHIP_Y, "ship", RESPAWN_TIME])
		self.shot = None
		self.events.append("hit")
		if self.score > self.highscore:
			self.highscore = self.score

	def move_ufo(self, dt):
		if self.ufo:
			self.ufo[0] += self.ufo[1] * UFO_SPEED * dt
			if self.ufo[0] < FIELD_X - UFO_W or self.ufo[0] > FIELD_X + FIELD_W:
				self.ufo = None
			return
		self.ufo_timer -= dt
		if self.ufo_timer <= 0 and len(self.alive()) > 6:
			self.ufo_timer = self.rng.uniform(*UFO_EVERY)
			direction = self.rng.choice((-1, 1))
			x = FIELD_X - UFO_W if direction > 0 else FIELD_X + FIELD_W
			self.ufo = [float(x), direction, self.rng.choice(UFO_POINTS)]
			self.events.append("saucer")
