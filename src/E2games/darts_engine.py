# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Darts on two boards: the cottage board of rings 1 to 10 (as at a
# Finnish summer cottage) and the darts board of 20 numbers with doubles and
# trebles.  Pure Python, no Enigma2 imports.
#
# Places are millimetres on the board, from its middle, y downwards.  The
# player aims with the arrow keys; the hand is never quite still (the aim moves
# about a little, less when the aim has not been moved for a while), and the
# dart lands near the place the aim had at the moment of the throw.
import math
import random

# ---- the boards -------------------------------------------------------------------------
NUMBERS = (20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5)   # clockwise from the top
BULL, OUTER_BULL = 6.35, 15.9                 # radii of the darts board (mm)
TREBLE_IN, TREBLE_OUT = 99.0, 107.0
DOUBLE_IN, DOUBLE_OUT = 162.0, 170.0
DARTS_R = 226.0                               # the whole board with the ring of numbers
COTTAGE_RING = 20.0                           # the cottage board: ten rings of 20 mm, 10 in the middle
COTTAGE_R = 10 * COTTAGE_RING
COTTAGE_EDGE = 226.0                          # the wood around the rings

COTTAGE, X01, CLOCK = "cottage", "x01", "clock"
MODES = ((COTTAGE, 0), (X01, 501), (X01, 301), (CLOCK, 0))      # (game, start) in the order of the menu
ROUNDS = (5, 10, 3)                           # cottage: rounds of three darts
DARTS_PER_TURN = 3
LEVELS = (30.0, 19.0, 11.0)                   # the computer: how far off its darts go (mm, one standard deviation)

# the hand: the aim moves about (mm); calm after a while without moving the aim
WOBBLE_MOST, WOBBLE_LEAST = 19.0, 8.0
CALM_TIME = 1.4               # seconds until the hand is calm
SPREAD = 5.0                  # the rest of luck (mm)
HAND = {COTTAGE: 1.8}         # the cottage board is thrown from further away
AIM_SPEED = 95.0, 260.0       # mm per second: at first, with the key held
AIM_LIMIT = 230.0

AIM, TURN_OVER, OVER = "aim", "turnover", "over"


def polar(x, y):
	"""Distance from the middle and the angle clockwise from the top (degrees)."""
	return math.hypot(x, y), math.degrees(math.atan2(x, -y)) % 360.0


def dartsScore(x, y):
	"""(points, multiplier, number) where a dart lands on the darts board;
	number 25 for the bull, 0 for a miss."""
	d, a = polar(x, y)
	if d <= BULL:
		return 50, 2, 25
	if d <= OUTER_BULL:
		return 25, 1, 25
	if d > DOUBLE_OUT:
		return 0, 0, 0
	number = NUMBERS[int(((a + 9.0) % 360.0) // 18.0)]
	mult = 3 if TREBLE_IN < d <= TREBLE_OUT else 2 if DOUBLE_IN < d <= DOUBLE_OUT else 1
	return number * mult, mult, number


def cottageScore(x, y):
	"""Points 10 (the middle) to 1 (the outer ring), 0 off the rings."""
	d = math.hypot(x, y)
	return max(0, 10 - int(d // COTTAGE_RING)) if d < COTTAGE_R else 0


def segmentName(points, mult, number):
	if not mult:
		return "0"
	if number == 25:
		return "BULL" if mult == 2 else "25"
	return ("", "", "D", "T")[mult] + str(number)


def target(number, mult=1, inner=False):
	"""The middle of a field of the darts board."""
	if number == 25:
		return (0.0, 0.0) if mult == 2 else (0.0, -(BULL + OUTER_BULL) / 2.0)
	a = math.radians(NUMBERS.index(number) * 18.0)
	d = {3: (TREBLE_IN + TREBLE_OUT) / 2.0, 2: (DOUBLE_IN + DOUBLE_OUT) / 2.0}.get(mult, (OUTER_BULL + TREBLE_IN) / 2.0 if inner else (TREBLE_OUT + DOUBLE_IN) / 2.0)
	return math.sin(a) * d, -math.cos(a) * d


class Player:
	def __init__(self, name, computer):
		self.name = name
		self.computer = computer
		self.score = 0                # points (cottage), what is left (x01), the number to hit (clock)
		self.throws = []              # (points, label) of every dart
		self.turns = 0


class Game:
	def __init__(self, mode=0, rounds=0, players=1, level=1, doubleOut=True, names=None, rng=None, computers=None):
		"""mode: index of MODES; players: 1 = against the computer, 2-4 people at
		one remote; level of the computer; doubleOut for 501 / 301."""
		self.rng = rng or random.Random()
		self.mode = mode % len(MODES)
		self.kind, self.start = MODES[self.mode]
		self.rounds = ROUNDS[rounds % len(ROUNDS)]
		self.level = level % len(LEVELS)
		self.doubleOut = doubleOut
		names = list(names or [])
		if computers is not None:                   # who plays on each seat: True for the computer
			self.players = [Player(names[i] if i < len(names) else "", bool(c)) for i, c in enumerate(computers[:4])]
		elif players <= 1:
			self.players = [Player(names[0] if names else "", False), Player("", True)]
		else:
			self.players = [Player(names[i] if i < len(names) else "", False) for i in range(min(4, players))]
		for p in self.players:
			p.score = self.start if self.kind == X01 else 1 if self.kind == CLOCK else 0
		self.turn = 0                 # whose turn
		self.round = 1
		self.darts = []               # (x, y, points, label) of this turn
		self.turnStart = self.players[0].score
		self.bust = False
		self.winner = None
		self.state = AIM
		self.aimX, self.aimY = 0.0, 0.0
		self.time = self.rng.uniform(0, 100)
		self.calm = 0.0
		self.held = 0.0
		self.phase = (self.rng.uniform(0, 6.3), self.rng.uniform(0, 6.3))

	# ---- the board ----------------------------------------------------------------------
	def score(self, x, y):
		"""(points, label, number, mult) of a dart at x, y."""
		if self.kind == COTTAGE:
			points = cottageScore(x, y)
			return points, str(points), points, 1
		points, mult, number = dartsScore(x, y)
		return points, segmentName(points, mult, number), number, mult

	def player(self):
		return self.players[self.turn]

	def computerTurn(self):
		return self.state == AIM and self.player().computer

	# ---- the hand ---------------------------------------------------------------------------
	def wobble(self):
		"""How far the hand is off the aim now (mm)."""
		calm = min(1.0, self.calm / CALM_TIME)
		size = (WOBBLE_MOST + (WOBBLE_LEAST - WOBBLE_MOST) * calm) * HAND.get(self.kind, 1.0)
		t = self.time
		a, b = self.phase
		return (size * (0.7 * math.sin(1.7 * t + a) + 0.3 * math.sin(4.3 * t + b)),
			size * (0.7 * math.sin(2.3 * t + b) + 0.3 * math.cos(3.7 * t + a)))

	def pointer(self):
		"""Where the dart would go now, without the last bit of luck."""
		wx, wy = self.wobble()
		return self.aimX + wx, self.aimY + wy

	def update(self, dt, dx=0, dy=0):
		"""Time goes on; dx, dy (-1, 0, 1): arrow keys held."""
		self.time += dt
		if dx or dy:
			self.held += dt
			speed = AIM_SPEED[1] if self.held > 0.6 else AIM_SPEED[0]
			length = math.hypot(dx, dy)
			self.aimX = max(-AIM_LIMIT, min(AIM_LIMIT, self.aimX + dx / length * speed * dt))
			self.aimY = max(-AIM_LIMIT, min(AIM_LIMIT, self.aimY + dy / length * speed * dt))
			self.calm = 0.0
		else:
			self.held = 0.0
			self.calm += dt

	def nudge(self, dx, dy, step=4.0):
		"""A short press of an arrow key moves the aim a little."""
		self.aimX = max(-AIM_LIMIT, min(AIM_LIMIT, self.aimX + dx * step))
		self.aimY = max(-AIM_LIMIT, min(AIM_LIMIT, self.aimY + dy * step))
		self.calm = 0.0

	# ---- throwing -----------------------------------------------------------------------------
	def throw(self):
		"""The player throws at the place the hand is now; returns the dart (x, y, points, label)."""
		if self.state != AIM:
			return None
		px, py = self.pointer()
		spread = SPREAD * HAND.get(self.kind, 1.0)
		return self.land(px + self.rng.gauss(0, spread), py + self.rng.gauss(0, spread))

	def computerThrow(self):
		tx, ty = self.computerAim()
		sigma = LEVELS[self.level] * HAND.get(self.kind, 1.0)
		return self.land(tx + self.rng.gauss(0, sigma), ty + self.rng.gauss(0, sigma))

	def land(self, x, y):
		points, label, number, mult = self.score(x, y)
		p = self.player()
		dart = (x, y, points, label)
		self.darts.append(dart)
		p.throws.append((points, label))
		if self.kind == COTTAGE:
			p.score += points
		elif self.kind == CLOCK:
			if mult and number == (25 if p.score == 21 else p.score):
				p.score += 1
				if p.score > 21:
					self.winner = self.turn
		else:
			left = p.score - points
			if left < 0 or (self.doubleOut and (left == 1 or (left == 0 and mult != 2))):
				self.bust = True
				p.score = self.turnStart
			else:
				p.score = left
				if left == 0:
					self.winner = self.turn
		if self.winner is not None or self.bust or len(self.darts) >= DARTS_PER_TURN:
			self.state = TURN_OVER
			self.player().turns += 1
			if self.winner is None and self.kind == COTTAGE and self.turn == len(self.players) - 1 and self.round >= self.rounds:
				self.finishCottage()
		return dart

	def finishCottage(self):
		best = max(p.score for p in self.players)
		leaders = [i for i, p in enumerate(self.players) if p.score == best]
		self.winner = leaders[0] if len(leaders) == 1 else -1          # -1: a draw

	def nextTurn(self):
		"""After a turn: the next player, or the end."""
		if self.state != TURN_OVER:
			return
		if self.winner is not None:
			self.state = OVER
			return
		self.darts = []
		self.bust = False
		self.turn = (self.turn + 1) % len(self.players)
		if self.turn == 0:
			self.round += 1
		self.turnStart = self.player().score
		self.aimX, self.aimY = 0.0, 0.0
		self.calm = 0.0
		self.state = AIM

	# ---- the computer --------------------------------------------------------------------------------
	def computerAim(self):
		p = self.player()
		if self.kind == COTTAGE:
			return 0.0, 0.0
		if self.kind == CLOCK:
			return target(25, 2) if p.score == 21 else target(p.score)
		left = p.score
		if self.doubleOut:
			if left == 50:
				return target(25, 2)
			if left <= 40 and left % 2 == 0:
				return target(left // 2, 2)
			if left <= 60:                          # leave a double: 32, 40 or anything even
				for keep in (32, 40, 16, 24, 20, 8, 36, 12, 4, 28):
					if 1 <= left - keep <= 20:
						return target(left - keep)
				return target(1 if left % 2 else 2)
			if left <= 100 and (left - 60) % 2 == 0 and left - 60 >= 2:
				return target(20, 3)
			if left <= 100:
				return target(19, 3)
			return target(20, 3)
		if left == 50 or left == 25:
			return target(25, 2 if left == 50 else 1)
		if left <= 20:
			return target(left)
		if left <= 40 and left % 2 == 0:
			return target(left // 2, 2)
		if left <= 60 and left % 3 == 0:
			return target(left // 3, 3)
		if left <= 60:
			return target(min(20, left - 40) if left > 40 else left % 20 or 20)
		return target(20, 3)

	# ---- what the screen shows --------------------------------------------------------------------------
	def turnPoints(self):
		return sum(d[2] for d in self.darts)

	def standings(self):
		"""Players in the order of the game: best first."""
		key = {COTTAGE: lambda i: -self.players[i].score, X01: lambda i: self.players[i].score,
			CLOCK: lambda i: -self.players[i].score}[self.kind]
		return sorted(range(len(self.players)), key=lambda i: (key(i), i))

	def checkout(self):
		"""A way to finish from what is left (x01): up to three darts, or ()."""
		if self.kind != X01:
			return ()
		left = self.player().score
		darts = DARTS_PER_TURN - len(self.darts)
		return finish(left, darts, self.doubleOut)


FAVOURITE_DOUBLES = (20, 16, 18, 12, 10, 8, 14, 6, 4, 2)


def fields():
	"""Every field of the darts board as (points, label, mult), in the order a
	player would choose them: trebles, singles, the doubles players like, the bull."""
	out = [(3 * n, "T%d" % n, 3) for n in range(20, 0, -1)] + [(n, str(n), 1) for n in range(20, 0, -1)] + [(25, "25", 1)]
	doubles = list(FAVOURITE_DOUBLES) + [n for n in range(20, 0, -1) if n not in FAVOURITE_DOUBLES]
	return out + [(2 * n, "D%d" % n, 2) for n in doubles] + [(50, "BULL", 2)]


_finishes = {}


def finish(left, darts=3, doubleOut=True):
	"""The labels of a way to score exactly `left` with at most `darts` darts
	(the last a double, or the bull, when doubleOut), or ()."""
	key = (left, darts, doubleOut)
	if key not in _finishes:
		_finishes[key] = _finish(left, darts, doubleOut)
	return _finishes[key]


_pairs = []


def _twoDarts():
	"""{sum: (label, label)} of any two darts, the first way found (big fields first)."""
	if not _pairs:
		table = {}
		for points, label, _m in fields():
			for p2, l2, _m2 in fields():
				table.setdefault(points + p2, (label, l2))
		_pairs.append(table)
	return _pairs[0]


def _finish(left, darts, doubleOut):
	if left <= 0 or left > 180:
		return ()
	all_ = fields()
	ends = [f for f in all_ if f[2] == 2] if doubleOut else all_
	for points, label, _m in ends:
		if darts >= 1 and points == left:
			return (label,)
	if darts >= 2:
		for p2, l2, _m2 in ends:                     # the favourite double first
			for points, label, _m in all_:
				if points + p2 == left:
					return (label, l2)
	if darts >= 3:
		pairs = _twoDarts()
		for p3, l3, _m3 in ends:
			if left - p3 in pairs:
				return pairs[left - p3] + (l3,)
	return ()
