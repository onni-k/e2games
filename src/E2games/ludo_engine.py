# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Ludo: rules and computer players for two to four colours.
import random

TRACK = 40                    # fields round the board; each colour starts 10 further on
HOME = 44                     # steps 40-43 are the four own goal fields
BASE = -1                     # a man not on the board yet


class Game:
	def __init__(self, humans=1, computers=3, level=1, rng=None, out=1):
		"""out: men that stand on the start field already; with 0 the first six must be thrown"""
		self.rng = rng or random.Random()
		self.players = humans + computers
		self.humans = humans
		self.level = level
		# two players sit opposite each other
		self.seats = {2: (0, 2), 3: (0, 1, 2), 4: (0, 1, 2, 3)}[self.players]
		self.out = out
		self.men = [[0 if out else BASE, BASE, BASE, BASE] for p in range(self.players)]
		self.turn = 0
		self.die = None
		self.tries = 0
		self.last = None                             # (player, man, from, to, who was sent home)

	def isComputer(self, player=None):
		player = self.turn if player is None else player
		robots = getattr(self, "robots", None)        # the seats of the computers, when they are not the last ones
		return robots[player] if robots else player >= self.humans

	def field(self, player, step):
		"""The field of the track for a step of a player, None at home and in the goal."""
		return (step + self.seats[player] * 10) % TRACK if 0 <= step < TRACK else None

	def at(self, field):
		"""(player, man) on a field of the track."""
		for p in range(self.players):
			for m, step in enumerate(self.men[p]):
				if step != BASE and self.field(p, step) == field:
					return p, m
		return None

	def ready(self, player):
		"""Nobody to move: all men at home or as far as possible in the goal."""
		inside = sorted(s for s in self.men[player] if s != BASE)
		return all(s == HOME - len(inside) + i for i, s in enumerate(inside))

	def options(self, die=None):
		"""The men that can move with the die."""
		die = die or self.die
		men = self.men[self.turn]
		if die is None:
			return []
		found = []
		for m, step in enumerate(men):
			if step == BASE:
				if die == 6 and 0 not in men:
					found.append(m)
				continue
			to = step + die
			if to >= HOME or to in men:
				continue
			if any(step < s <= to for s in men if s >= TRACK):
				continue                         # no jumping over men in the goal
			found.append(m)
		if die == 6 and BASE in men:
			out = [m for m in found if men[m] == BASE]
			if out:
				return out                       # a six must bring a man out
			if 0 in men and men.index(0) in found:
				return [men.index(0)]            # and the start must be made free for it
		elif 0 in men and BASE in men and men.index(0) in found:
			return [men.index(0)]
		return found

	def roll(self):
		"""Throw the die; False when a man must be moved first."""
		if self.die is not None or self.winner() is not None:
			return False
		self.die = self.rng.randint(1, 6)
		self.tries += 1
		return True

	def skip(self):
		"""After a throw without a possible move: throw again or next player."""
		six = self.die == 6
		again = six or (self.ready(self.turn) and self.tries < 3)
		self.die = None
		if six:
			self.tries = 0
		if not again:
			self.next()

	def next(self):
		self.turn = (self.turn + 1) % self.players
		self.die, self.tries = None, 0

	def target(self, man):
		step = self.men[self.turn][man]
		return 0 if step == BASE else step + self.die

	def move(self, man):
		"""Move a man; True when it was possible."""
		if man not in self.options():
			return False
		old, to = self.men[self.turn][man], self.target(man)
		sent = self.at(self.field(self.turn, to)) if to < TRACK else None
		if sent:
			self.men[sent[0]][sent[1]] = BASE
		self.men[self.turn][man] = to
		self.last = (self.turn, man, old, to, sent)
		six = self.die == 6
		self.die = None
		self.tries = 0
		if self.winner() is None and not six:
			self.next()
		return True

	def winner(self):
		for p in range(self.players):
			if all(s >= TRACK for s in self.men[p]):
				return p
		return None

	# ---- computer player ----------------------------------------------------------
	def danger(self, step):
		"""How many men of the others could reach this step with one throw."""
		field = self.field(self.turn, step)
		if field is None:
			return 0
		n = 0
		for p in range(self.players):
			if p != self.turn:
				for s in self.men[p]:
					if 0 <= s < TRACK and 1 <= (field - self.field(p, s)) % TRACK <= 6 and s + (field - self.field(p, s)) % TRACK < TRACK:
						n += 1
				if BASE in self.men[p] and field == self.field(p, 0):
					n += 1
		return n

	def choose(self):
		"""The man the computer moves."""
		def value(m):
			old, to = self.men[self.turn][m], self.target(m)
			sent = self.at(self.field(self.turn, to)) if to < TRACK else None
			points = to * 0.1 + self.rng.random() * 0.5
			if sent:
				points += 20 + self.men[sent[0]][sent[1]] * 0.5
			if to >= TRACK > old:
				points += 15
			if old >= TRACK:
				points -= 3
			points += (self.danger(old) * (5 + old * 0.3) if old >= 0 else 0) - self.danger(to) * (5 + to * 0.3)
			return points
		options = self.options()
		return self.rng.choice(options) if self.level == 0 else max(options, key=value)
