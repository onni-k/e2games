# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Rope Swing: a rope hangs from a branch at the shore of a lake.  The
# jumper pushes off the bank, swings higher by leaning with the swing (LEFT /
# RIGHT), lets go with OK and flies into the lake: the further, the better.
# Pure Python, no Enigma2 imports.  Metres and seconds; x from the edge of the
# shore towards the lake, y upwards from the water.
import math
import random

G = 9.81
PIVOT = (0.0, 7.0)            # the branch, above the edge of the shore
LENGTH = 5.0                  # the rope
BANK = 1.0                    # the shore is 1 m above the water
START = -0.75                 # the angle of the rope when the jumper stands on the bank (radians, minus = towards the shore)
PUMP = 1.15                   # rad/s2 the jumper adds when leaning with the swing (or takes when against it)
DAMPING = 0.07
TOP = math.radians(78)        # the rope can not swing higher than this
GRIP = 20.0                   # seconds until the hands slip
WIND = 0.7                    # m/s2 of wind, at most, one way or the other
JUMPS = (3, 5, 1)             # jumps for each player
STEP = 0.01                   # seconds of one step of the swing and the flight

READY, SWING, FLY, LANDED, OVER = "ready", "swing", "fly", "landed", "over"
WATER, SHORE = "water", "shore"


class Player:
	def __init__(self, name):
		self.name = name
		self.jumps = []           # metres (0 for a jump that ended on the shore)

	def best(self):
		return max(self.jumps) if self.jumps else 0.0


class Game:
	def __init__(self, players=1, jumps=0, names=None, rng=None):
		self.rng = rng or random.Random()
		names = list(names or [])
		self.players = [Player(names[i] if i < len(names) else "") for i in range(max(1, min(4, players)))]
		self.jumpsEach = JUMPS[jumps % len(JUMPS)]
		self.turn = 0
		self.state = READY
		self.newJump()

	def newJump(self):
		self.angle, self.speed = START, 0.0
		self.x, self.y = self.hands()
		self.vx = self.vy = 0.0
		self.time = 0.0
		self.flight = 0.0
		self.wind = round(self.rng.uniform(-WIND, WIND), 1)
		self.landing = None           # WATER or SHORE
		self.distance = 0.0
		self.highest = abs(START)
		self.leaning = 0

	def player(self):
		return self.players[self.turn]

	# ---- the rope ------------------------------------------------------------------------------------
	def hands(self):
		"""Where the jumper holds the rope."""
		return PIVOT[0] + LENGTH * math.sin(self.angle), PIVOT[1] - LENGTH * math.cos(self.angle)

	def push(self):
		"""Push off the bank."""
		if self.state == READY:
			self.state = SWING
			self.speed = 0.25

	def lean(self, direction):
		"""-1 = lean towards the shore, 1 = towards the lake, 0 = not."""
		self.leaning = direction

	def update(self, dt):
		"""Time goes on (in small steps)."""
		left = dt
		while left > 1e-9:
			h = min(STEP, left)
			left -= h
			if self.state == SWING:
				self.swingStep(h)
			elif self.state == FLY:
				self.flyStep(h)
			else:
				break

	def swingStep(self, h):
		self.time += h
		push = PUMP * self.leaning if self.leaning else 0.0
		acc = -(G / LENGTH) * math.sin(self.angle) + push - DAMPING * self.speed
		self.speed += acc * h
		self.angle += self.speed * h
		if abs(self.angle) > TOP:                       # as high as a rope swings
			self.angle = math.copysign(TOP, self.angle)
			self.speed = 0.0
		if self.angle < START - 0.05 and self.speed < 0:  # back at the bank: the feet touch it
			self.angle = START - 0.05
			self.speed = abs(self.speed) * 0.3
		self.highest = max(self.highest, abs(self.angle))
		self.x, self.y = self.hands()
		if self.time >= GRIP:
			self.letGo()

	def letGo(self):
		"""OK: let go of the rope (also when the hands slip)."""
		if self.state != SWING:
			return
		self.x, self.y = self.hands()
		self.vx = LENGTH * self.speed * math.cos(self.angle)
		self.vy = LENGTH * self.speed * math.sin(self.angle)
		self.state = FLY

	# ---- the flight -----------------------------------------------------------------------------------
	def flyStep(self, h):
		self.flight += h
		self.vx += self.wind * h
		self.vy -= G * h
		x0 = self.x
		self.x += self.vx * h
		self.y += self.vy * h
		if self.x < 0 and (self.y <= BANK or x0 >= 0 > self.x and self.y < BANK):
			self.land(SHORE)
		elif self.y <= 0:
			self.land(WATER if self.x >= 0 else SHORE)

	def land(self, where):
		self.landing = where
		self.y = max(self.y, BANK if where == SHORE else 0.0)
		self.distance = round(self.x, 2) if where == WATER else 0.0
		self.player().jumps.append(self.distance)
		self.state = LANDED

	def next(self):
		"""After a jump: the next jumper, or the end."""
		if self.state != LANDED:
			return
		if self.turn == len(self.players) - 1 and len(self.player().jumps) >= self.jumpsEach:
			self.state = OVER
			return
		self.turn = (self.turn + 1) % len(self.players)
		self.state = READY
		self.newJump()

	# ---- what the screen shows ---------------------------------------------------------------------------
	def jumpNumber(self):
		return len(self.player().jumps) + (0 if self.state in (LANDED, OVER) else 1)

	def gripLeft(self):
		return max(0.0, GRIP - self.time)

	def standings(self):
		return sorted(range(len(self.players)), key=lambda i: (-self.players[i].best(), i))

	def winners(self):
		best = max(p.best() for p in self.players)
		return [i for i, p in enumerate(self.players) if p.best() == best]


def flightOf(angle, speed, wind=0.0):
	"""Where a jumper lands who lets go at this angle and speed (for the tests and the tips): (metres, where)."""
	g = Game(rng=random.Random(0))
	g.state, g.angle, g.speed, g.wind = SWING, angle, speed, wind
	g.letGo()
	for _i in range(2000):
		if g.state != FLY:
			break
		g.flyStep(STEP)
	return g.distance, g.landing
