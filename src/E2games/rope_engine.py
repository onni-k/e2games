# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Rope Swing: a rope hangs from the beam of a high frame in the middle
# of a lake.  The jumper gets going with a kick, swings higher by leaning with
# the swing (LEFT / RIGHT) - with enough speed all the way round - lets go with
# OK and flies: forwards (to the right) the metres count up, backwards they
# count down.  The players take turns; the most metres in all win.
# Pure Python, no Enigma2 imports.  Metres and seconds; x from the point under
# the beam (to the right), y upwards from the water.
import math
import random

G = 9.81
PIVOT = (0.0, 8.0)            # the beam
LENGTH = 5.0                  # the rope; it is taut enough to go round and round
KICK = 1.2                    # rad/s of the first push, forwards
PUMP = 1.5                    # rad/s2 the jumper adds when leaning with the swing (or takes when against it)
DAMPING = 0.36
GRIP = 25.0                   # seconds until the hands slip
WIND = 0.7                    # m/s2 of wind, at most, one way or the other
JUMPS = (3, 5, 1)             # jumps for each player
PLAYERS = 3                   # the usual number of players
MOST = 4
STEP = 0.01                   # seconds of one step of the swing and the flight
LEVELS = (0.16, 0.08, 0.03)   # how far (radians) a computer jumper may miss its moment

READY, SWING, FLY, LANDED, OVER = "ready", "swing", "fly", "landed", "over"


class Player:
	def __init__(self, name, computer=False):
		self.name = name
		self.computer = computer
		self.jumps = []           # metres, minus for a jump backwards

	def best(self):
		return max(self.jumps) if self.jumps else 0.0

	def total(self):
		return round(sum(self.jumps), 2)


class Game:
	def __init__(self, players=PLAYERS, jumps=0, names=None, computers=(), level=1, rng=None):
		self.rng = rng or random.Random()
		names = list(names or [])
		n = max(1, min(MOST, players))
		self.players = [Player(names[i] if i < len(names) else "", i in computers) for i in range(n)]
		self.jumpsEach = JUMPS[jumps % len(JUMPS)]
		self.level = level % len(LEVELS)
		self.turn = 0
		self.state = READY
		self.newJump()

	def newJump(self):
		self.angle, self.speed = 0.0, 0.0
		self.x, self.y = self.hands()
		self.vx = self.vy = 0.0
		self.time = 0.0
		self.flight = 0.0
		self.top = self.y                 # the highest point of the flight
		self.wind = round(self.rng.uniform(-WIND, WIND), 1)
		self.distance = 0.0
		self.highest = 0.0                # the biggest swing, radians from straight down (pi = over the beam)
		self.rounds = 0                   # times the jumper went over the beam
		self.leaning = 0
		self.plan = None                  # a computer jumper: (time to wait, the angle to let go)

	def player(self):
		return self.players[self.turn]

	# ---- the rope ------------------------------------------------------------------------------------
	def hands(self):
		"""Where the jumper holds the rope."""
		return PIVOT[0] + LENGTH * math.sin(self.angle), PIVOT[1] - LENGTH * math.cos(self.angle)

	def swingAngle(self):
		"""The angle of the rope, -pi..pi, 0 = straight down, plus = forwards."""
		return math.atan2(math.sin(self.angle), math.cos(self.angle))

	def push(self):
		"""The kick that starts the swing."""
		if self.state == READY:
			self.state = SWING
			self.speed = KICK

	def lean(self, direction):
		"""-1 = lean backwards, 1 = forwards, 0 = not."""
		self.leaning = direction

	def update(self, dt):
		"""Time goes on (in small steps)."""
		left = dt
		while left > 1e-9:
			h = min(STEP, left)
			left -= h
			if self.state == SWING:
				if self.player().computer:
					self.autopilot()
				if self.state == SWING:
					self.swingStep(h)
			elif self.state == FLY:
				self.flyStep(h)
			else:
				break

	def swingStep(self, h):
		self.time += h
		before = math.floor((self.angle + math.pi) / (2 * math.pi))
		acc = -(G / LENGTH) * math.sin(self.angle) + PUMP * self.leaning - DAMPING * self.speed
		self.speed += acc * h
		self.angle += self.speed * h
		if math.floor((self.angle + math.pi) / (2 * math.pi)) != before:
			self.rounds += 1
		self.highest = max(self.highest, abs(self.swingAngle()))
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
		self.top = self.y
		self.state = FLY

	# ---- a computer jumper ------------------------------------------------------------------------------
	def autopilot(self):
		if self.plan is None:
			miss = LEVELS[self.level]
			self.plan = (self.rng.uniform(9.0, 16.0), 0.78 + self.rng.uniform(-miss, miss))
		wait, aim = self.plan
		self.lean(1 if self.speed >= 0 else -1)
		a = self.swingAngle()
		if self.time >= wait and self.speed > 0 and aim - 0.05 <= a <= aim + 0.05:
			self.letGo()

	# ---- the flight -----------------------------------------------------------------------------------
	def flyStep(self, h):
		self.flight += h
		self.vx += self.wind * h
		self.vy -= G * h
		self.x += self.vx * h
		self.y += self.vy * h
		self.top = max(self.top, self.y)
		if self.y <= 0:
			self.land()

	def land(self):
		self.y = 0.0
		self.distance = round(self.x, 2)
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
		return sorted(range(len(self.players)), key=lambda i: (-self.players[i].total(), i))

	def winners(self):
		best = max(p.total() for p in self.players)
		return [i for i, p in enumerate(self.players) if p.total() == best]


def flightOf(angle, speed, wind=0.0):
	"""Where a jumper lands who lets go at this angle and speed: (metres, the highest point)."""
	g = Game(rng=random.Random(0))
	g.state, g.angle, g.speed, g.wind = SWING, angle, speed, wind
	g.letGo()
	for _i in range(20000):
		if g.state != FLY:
			break
		g.flyStep(STEP)
	return g.distance, g.top
