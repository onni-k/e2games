# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Road Race: eight races against seven cars, seen from above.
# The car drives by itself; the player steers, brakes and uses the turbo.
# Pure Python, no Enigma2 imports, so it can be tested on any machine.
#
# Lengths are pixels on a 1280x720 screen.  "pos" counts along the road, "x"
# across the field.  The road is made of strips; its middle changes by a few
# pixels from strip to strip.
import random

FIELD_W, FIELD_H = 890, 720
STRIP = 40                    # length of a strip of road
BEND = 4                      # a strip moves the road sideways by up to 3 times this
MAX_BEND = 3
WIDTHS = (420, 340)           # width of the road: the first races, the others
EDGE = 20                     # free grass between the road and the edge of the field
CAR_W, CAR_L = 40, 72
PLAYER_Y = 560                # where the player's car is on the screen
START_X = 70.0                # the two rows at the start, from the middle of the road
AHEAD = 40                    # strips of road behind the finish

TOP = 620.0                   # pixels per second
KMH = 260.0 / TOP
GAIN = 330.0                  # acceleration
BRAKE = 700.0
GRASS = 230.0                 # top speed beside the road
TURBO, TURBO_TIME, TURBOS = 1.3, 2.0, 3
STEER, STEER_GAIN = 330.0, 1500.0
SKID_TIME = 0.8               # on oil the car does not steer
CRASH_TIME = 0.6

RIVALS = 7
ON = 3                        # places that go on to the next race
READY, RACE, RESULT, WON = "ready", "race", "result", "won"
LEVELS = 3                    # easy, normal, hard
PACE = (0.90, 0.95, 0.985)    # speed of the best rival in the last race

# strips, bends (0 to 1), width of the road, oil, turbo cans, landscape
RACES = (
	(620, 0.4, 0, 0, 2, "meadow"),
	(680, 0.5, 0, 0, 2, "forest"),
	(740, 0.55, 0, 5, 2, "desert"),
	(780, 0.6, 1, 0, 3, "meadow"),
	(820, 0.65, 0, 9, 3, "snow"),
	(860, 0.75, 1, 6, 3, "forest"),
	(900, 0.85, 1, 9, 3, "desert"),
	(960, 1.0, 1, 12, 4, "snow"),
)


class Car:
	"""A rival: `lane` is where it wants to drive, `side` where it is, both from the middle of the road."""

	def __init__(self, number, pos, side, pace):
		self.number, self.pos, self.side, self.lane, self.pace = number, pos, side, side, pace
		self.speed = 0.0
		self.think = 0.0
		self.time = None               # when it was at the finish


class Game:
	def __init__(self, race=0, level=1, rng=None):
		self.rng = rng or random.Random()
		self.level = level
		self.race = race
		self.setUp()

	# ---- before the start --------------------------------------------------------
	def setUp(self):
		strips, bends, narrow, oil, cans, self.land = RACES[self.race]
		self.narrow = narrow
		self.width = WIDTHS[narrow]
		self.finish = strips * STRIP
		while True:
			self.makeRoad(strips + AHEAD, bends)
			if self.bendy() > 0.05 + 0.12 * bends:
				break                                    # else it is too straight
		self.makeThings(strips, oil, cans)
		best = PACE[self.level] - 0.05 * (1 - self.race / float(len(RACES) - 1))
		self.cars = []
		for i in range(RIVALS):                          # the best one starts in front
			row = i // 2
			self.cars.append(Car(i, 480 - 110 * row - 45 * (i % 2), (START_X if i % 2 else -START_X), best - 0.022 * i))
		self.pos, self.x = 0.0, self.middle(0) + START_X
		self.speed = self.drift = 0.0
		self.turbos, self.turbo = TURBOS, 0.0
		self.skid = self.crash = 0.0
		self.time = 0.0
		self.place = RIVALS + 1
		self.state = READY

	def makeRoad(self, strips, bends):
		"""bend[k] is how much strip k goes aside, mid[k] the middle of the road where it begins."""
		low = EDGE + self.width / 2 + 24
		high = FIELD_W - low
		self.mid, self.bend = [FIELD_W // 2], []
		bend = want = 0
		left = 18                                        # straight at the start
		for k in range(strips):
			if left <= 0:
				if self.rng.random() < 0.35 + 0.5 * bends:
					most = 1 + int(bends * (MAX_BEND - 1) + self.rng.random())
					want = self.rng.choice((-1, 1)) * self.rng.randint(1, min(MAX_BEND, most))
					left = self.rng.randint(8, 22)
				else:
					want = 0
					left = self.rng.randint(5, 16 - int(8 * bends))
			x = self.mid[-1]
			if (x < low and want < 0) or (x > high and want > 0):
				want = -want if self.rng.random() < bends else 0
			bend += (want > bend) - (want < bend)
			self.bend.append(bend)
			self.mid.append(x + BEND * bend)
			left -= 1

	def bendy(self):
		"""The part of the way on which somebody who only drives straight on is beside the road."""
		return sum(1 for x in self.mid if abs(x - self.mid[0] - START_X) > self.width / 2) / float(len(self.mid))

	def makeThings(self, strips, oil, cans):
		"""What lies on the road ([kind, pos, x]) and what stands beside it."""
		self.things = []
		for kind, count in (("oil", oil), ("can", cans)):
			for i in range(count):
				k = 40 + int((strips - 60) * (i + 0.2 + 0.6 * self.rng.random()) / count)
				self.things.append([kind, k * STRIP, self.mid[k] + self.rng.choice((-1, 0, 1)) * self.width * 0.29])
		self.scenery = []
		for k in range(0, strips + AHEAD, 4):
			spot = k + self.rng.randint(0, 3)
			if spot < len(self.mid):
				left = self.mid[spot] - self.width / 2 - 50
				right = self.mid[spot] + self.width / 2 + 50
				room = [(a, b) for a, b in ((30, left), (right, FIELD_W - 30)) if b > a]
				if room:
					a, b = self.rng.choice(room)
					self.scenery.append((self.rng.randint(0, 2), spot * STRIP, int(a + (b - a) * self.rng.random())))

	def start(self):
		if self.state == READY:
			self.state = RACE
			return True
		return False

	def goOn(self):
		"""After a race: the next one, or the same again."""
		if self.state == RESULT:
			if self.passed():
				self.race += 1
			self.setUp()

	def passed(self):
		return self.place <= ON

	# ---- the road -------------------------------------------------------------------
	def middle(self, pos):
		k = max(0, min(len(self.bend) - 1, int(pos // STRIP)))
		return self.mid[k] + BEND * self.bend[k] * max(0.0, min(1.0, pos / STRIP - k))

	def beside(self):
		"""The car has left the road."""
		return abs(self.x - self.middle(self.pos)) > self.width / 2.0

	def progress(self):
		return min(100, int(100 * self.pos / self.finish))

	# ---- the course of time ------------------------------------------------------------
	def useTurbo(self):
		if self.state != RACE or not self.turbos or self.turbo > 0 or self.crash > 0:
			return False
		self.turbos -= 1
		self.turbo = TURBO_TIME
		return True

	def update(self, dt, steer=0, brake=False):
		if self.state != RACE:
			return
		self.time += dt
		for name in ("turbo", "skid", "crash"):
			setattr(self, name, max(0.0, getattr(self, name) - dt))
		self.drive(dt, steer, brake)
		for car in self.cars:
			self.driveRival(car, dt)
		self.touch()
		self.take()
		self.place = 1 + sum(1 for c in self.cars if c.time is not None or c.pos > self.pos)
		if self.pos >= self.finish:
			self.place = 1 + sum(1 for c in self.cars if c.time is not None)
			self.state = WON if self.passed() and self.race == len(RACES) - 1 else RESULT

	def drive(self, dt, steer, brake):
		top = TOP * (TURBO if self.turbo > 0 else 1.0)
		if self.beside():
			top = GRASS
		if brake:
			self.speed = max(120.0, self.speed - BRAKE * dt) if self.speed > 120 else self.speed + GAIN * dt
		elif self.speed > top:
			self.speed = max(top, self.speed - BRAKE * dt)
		else:
			self.speed = min(top, self.speed + GAIN * (2.0 if self.turbo > 0 else 1.0) * dt)
		if self.skid <= 0:
			want = steer * STEER * min(1.0, self.speed / 200.0)
			step = STEER_GAIN * dt
			self.drift += max(-step, min(step, want - self.drift))
		self.x = max(CAR_W, min(FIELD_W - CAR_W, self.x + self.drift * dt))
		self.pos += self.speed * dt

	def driveRival(self, car, dt):
		top = TOP * car.pace
		car.think -= dt
		room = self.width / 2.0 - CAR_W * 0.75
		ahead = self.ahead(car, car.lane)
		if car.think <= 0:
			car.think = 0.3 + 0.4 * self.rng.random()
			if ahead is not None or self.rng.random() < 0.06:
				lanes = [f * room for f in (-0.85, 0.0, 0.85)]
				free = [s for s in lanes if abs(s - car.lane) > 20 and self.ahead(car, s) is None]
				if free:
					car.lane = min(free, key=lambda s: abs(s - car.side))
					ahead = None
		if ahead is not None:
			top = min(top, max(60.0, ahead - 15))
		change = (GAIN if car.speed < top else -BRAKE) * dt
		car.speed = min(top, car.speed + change) if change > 0 else max(top, car.speed + change)
		step = 130.0 * dt * min(1.0, car.speed / 200.0)
		car.side += max(-step, min(step, max(-room, min(room, car.lane)) - car.side))
		car.pos += car.speed * dt
		if car.time is None and car.pos >= self.finish:
			car.time = self.time

	def ahead(self, car, lane):
		"""The speed of what drives close in front of a car in a lane, or None."""
		found = None
		for other in self.cars:
			if other is not car and 0 < other.pos - car.pos < 1.9 * CAR_L and min(abs(other.side - lane), abs(other.lane - lane)) < CAR_W * 1.25:
				found = other.speed if found is None else min(found, other.speed)
		if 0 < self.pos - car.pos < 1.9 * CAR_L and abs(self.x - self.middle(self.pos) - lane) < CAR_W * 1.25:
			found = self.speed if found is None else min(found, self.speed)
		return found

	def touch(self):
		"""The player's car and the others."""
		for car in self.cars:
			gap = car.pos - self.pos
			aside = self.middle(car.pos) + car.side - self.x
			if abs(gap) >= CAR_L or abs(aside) >= CAR_W:
				continue
			if CAR_L - abs(gap) < (CAR_W - abs(aside)) * 1.2:      # one drove into the back of the other
				if gap > 0:
					if self.crash <= 0 and self.speed - car.speed > 60:
						self.crash = CRASH_TIME
						self.turbo = 0.0
						self.speed = car.speed * 0.45
					else:
						self.speed = min(self.speed, car.speed * 0.95)
					self.pos = car.pos - CAR_L
				else:
					car.speed = min(car.speed, self.speed * 0.9)
					car.pos = self.pos - CAR_L
			else:                                                   # side by side
				push = CAR_W - abs(aside)
				self.x += -push if aside > 0 else push
				self.drift = -80.0 if aside > 0 else 80.0
				self.speed *= 0.985

	def take(self):
		for thing in list(self.things):
			kind, pos, x = thing
			if abs(pos - self.pos) < CAR_L / 2 + 14 and abs(x - self.x) < CAR_W / 2 + 18:
				if kind == "can":
					self.turbos += 1
					self.things.remove(thing)
				elif self.skid <= 0 and self.speed > 200 and abs(pos - self.pos) < CAR_L / 2:
					self.skid = SKID_TIME
					self.drift = self.rng.choice((-1, 1)) * 130.0
					self.things.remove(thing)
