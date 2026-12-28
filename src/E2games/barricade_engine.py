# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Barricade: bring one of your five men past the barricades to the goal.
# Any throw brings a man out, the whole throw has to be used, and nobody jumps
# over a barricade.  Who lands on one puts it somewhere else.
# Pure Python, no Enigma2 imports.
import heapq
import random

ROWS = ("........G........", "#################", "#...............#", "#################", "........#........", "......#####......", "......#...#......",
	"....#########....", "....#.......#....", "..#############..", "..#...#...#...#..", "#################", "#...#...#...#...#", "#################")
FIELDS = [(x, y) for y, row in enumerate(ROWS) for x, c in enumerate(row) if c != "."]         # field 0 is the goal
GOAL = 0
_at = {p: i for i, p in enumerate(FIELDS)}
NEAR = [[_at[p] for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if p in _at] for x, y in FIELDS]
LOWEST = len(ROWS) - 1        # no barricade in this row
FIRST = [_at[x, LOWEST] for x in (2, 6, 10, 14)]          # where the men of each colour come out
START = [_at[p] for p in ((0, 11), (4, 11), (8, 11), (12, 11), (16, 11), (6, 7), (10, 7), (8, 5), (8, 4), (8, 3), (8, 1))]
MEN = 5
HOME = -1
ROLL, MOVE, PLACE, OVER = "roll", "move", "place", "over"


def ways(barricades, price=5):
	"""How far it is from every field to the goal; a barricade counts as a detour."""
	far = {GOAL: 0}
	queue = [(0, GOAL)]
	while queue:
		d, f = heapq.heappop(queue)
		if d > far[f]:
			continue
		for n in NEAR[f]:
			new = d + 1 + (price if f in barricades else 0)
			if new < far.get(n, 999):
				far[n] = new
				heapq.heappush(queue, (new, n))
	return far


class Game:
	def __init__(self, humans=1, computers=2, level=1, rng=None):
		self.humans, self.players = humans, humans + computers
		self.level = level
		self.rng = rng or random.Random()
		self.seats = {2: (0, 2), 3: (0, 1, 2), 4: (0, 1, 2, 3)}[self.players]       # colours
		self.men = [[HOME] * MEN for p in range(self.players)]
		self.barricades = set(START)
		self.turn = self.rng.randrange(self.players)
		self.die = None
		self.state = ROLL
		self.last = None              # (from, to)

	def isComputer(self, player=None):
		player = self.turn if player is None else player
		robots = getattr(self, "robots", None)        # the seats of the computers, when they are not the last ones
		return robots[player] if robots else player >= self.humans

	def winner(self):
		return next((p for p in range(self.players) if GOAL in self.men[p]), None)

	def roll(self):
		if self.state != ROLL:
			return False
		self.die = self.rng.randint(1, 6)
		self.state = MOVE
		return True

	def reach(self, player, man, steps):
		"""The fields a man can get to with exactly so many steps."""
		start = self.men[player][man]
		if start == HOME:
			start, steps = FIRST[self.seats[player]], steps - 1
		now = {(start, None)}
		for k in range(steps):
			now = {(n, f) for f, before in now if not (k and f in self.barricades) for n in NEAR[f] if n != before}
		own = set(self.men[player])
		return {f for f, _before in now if f not in own}

	def options(self):
		"""[(man, field)]; of the men at home only one is named."""
		if self.state != MOVE:
			return []
		found, home = [], False
		for man, field in enumerate(self.men[self.turn]):
			if field == HOME:
				if home:
					continue
				home = True
			found += [(man, f) for f in sorted(self.reach(self.turn, man, self.die))]
		return found

	def skip(self):
		if self.state != MOVE or self.options():
			return False
		self.advance()
		return True

	def move(self, man, field):
		if (man, field) not in self.options():
			return False
		self.last = (self.men[self.turn][man], field)
		self.men[self.turn][man] = field
		for p in range(self.players):
			if p != self.turn and field in self.men[p]:
				self.men[p][self.men[p].index(field)] = HOME
		if field == GOAL:
			self.state = OVER
		elif field in self.barricades:
			self.barricades.remove(field)
			self.state = PLACE
		else:
			self.advance()
		return True

	def free(self):
		"""Where a barricade may be put."""
		taken = self.barricades | {f for men in self.men for f in men}
		return [f for f in range(1, len(FIELDS)) if f not in taken and FIELDS[f][1] != LOWEST]

	def put(self, field):
		if self.state != PLACE or field not in self.free():
			return False
		self.barricades.add(field)
		self.advance()
		return True

	def advance(self):
		self.die = None
		self.turn = (self.turn + 1) % self.players
		self.state = ROLL

	# ---- computer ----------------------------------------------------------------------
	def left(self, player, far):
		"""How far the best man of a player still has to go."""
		return min(far[FIRST[self.seats[player]] if f == HOME else f] + (f == HOME) for f in self.men[player])

	def choose(self):
		"""(man, field) for the computer."""
		options = self.options()
		if self.level == 0 and self.rng.random() < 0.5:
			return self.rng.choice(options)
		far = ways(self.barricades)
		longest = max(far.values())

		def worth(option):
			man, field = option
			if field == GOAL:
				return 10000
			at = self.men[self.turn][man]
			here = longest + 1 if at == HOME else far[at]
			value = (here - far[field]) * (1.6 if here == self.left(self.turn, far) else 1.0) - 0.15 * far[field]
			for p in range(self.players):
				if p != self.turn and field in self.men[p]:
					value += 4 + 0.8 * (longest - far[field])
			if field in self.barricades:
				value += 6
			return value + self.rng.random() * 0.5
		return max(options, key=worth)

	def choosePlace(self):
		"""Where the computer puts a barricade: in the way of who is ahead, not in its own."""
		free = self.free()
		if self.level == 0 and self.rng.random() < 0.5:
			return self.rng.choice(free)
		far = ways(self.barricades)
		others = sorted((self.left(p, far), p) for p in range(self.players) if p != self.turn)
		mine = self.left(self.turn, far)
		near = set()
		for _d, p in others:                      # the next fields on the ways of the others
			for f in self.men[p]:
				f = FIRST[self.seats[p]] if f == HOME else f
				for k in range(7):
					steps = [n for n in NEAR[f] if far[n] < far[f]]
					if not steps:
						break
					f = min(steps, key=far.__getitem__)
					near.add(f)
		best = None
		for f in [f for f in free if f in near] or free:
			new = ways(self.barricades | {f})
			value = sum((self.left(p, new) - d) * (2.0 if i == 0 else 1.0) for i, (d, p) in enumerate(others)) - 1.5 * (self.left(self.turn, new) - mine)
			value += self.rng.random() * 0.2
			if best is None or value > best[0]:
				best = value, f
		return best[1]
