# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Last Card: a shedding card game with colours and numbers.
# Get rid of all your cards first; match the top card by colour or by symbol.
# Pure Python, no Enigma2 imports, so it can be tested on any machine.
#
# A card is a (colour, kind) pair: colour "r", "y", "g", "b" or "w" (wild),
# kind "0".."9", "skip", "rev", "draw2", "wild" or "wild4".
#
# House rules (can be switched on): after a 0 everybody passes the whole hand
# on to the next player, after a 7 the player swaps hands with somebody.

import random

COLOURS = ("r", "y", "g", "b")
ACTIONS = ("skip", "rev", "draw2")
HAND = 7
TARGET = 500                  # a match is won by the first to this many points
POINTS = {"skip": 20, "rev": 20, "draw2": 20, "wild": 50, "wild4": 50}
LEVELS = ("easy", "normal")


def deck():
	cards = []
	for c in COLOURS:
		cards.append((c, "0"))
		for k in [str(n) for n in range(1, 10)] + list(ACTIONS):
			cards += [(c, k), (c, k)]
	cards += [("w", "wild")] * 4 + [("w", "wild4")] * 4
	return cards


def value(card):
	k = card[1]
	return POINTS.get(k, int(k) if k.isdigit() else 0)


class Game:
	"""Player 0 is the person; players 1.. are the computer."""
	PLAY, COLOUR, SWAP, ROUND_OVER, MATCH_OVER = "play", "colour", "swap", "round", "match"

	def __init__(self, players=4, level=1, rng=None, house=False):
		self.house = house
		self.players = max(2, min(4, players))
		self.level = level
		self.rng = rng or random.Random()
		self.scores = [0] * self.players
		self.dealer = self.rng.randrange(self.players)
		self.new_round()

	def new_match(self, players=None):
		if players:
			self.players = max(2, min(4, players))
		self.scores = [0] * self.players
		self.new_round()

	# ---- dealing --------------------------------------------------------
	def new_round(self):
		self.pile = deck()
		self.rng.shuffle(self.pile)
		self.hands = [[self.pile.pop() for i in range(HAND)] for p in range(self.players)]
		# the first card of the discard pile must not be a wild one
		while True:
			first = self.pile.pop()
			if first[0] != "w":
				break
			self.pile.insert(0, first)
		self.discard = [first]
		self.colour = first[0]
		self.direction = 1
		self.dealer = (self.dealer + 1) % self.players
		self.turn = (self.dealer + 1) % self.players
		self.drawn = None           # card the player just drew and may still play
		self.state = self.PLAY
		self.winner = None
		self.round_points = 0
		self.note = None            # the last change of hands: ("pass",) or ("swap", player, other)
		self.log = []               # what happened, newest last: (player, what, card)
		# the first card works as if the dealer had played it
		kind = first[1]
		if kind == "skip":
			self.advance()
		elif kind == "rev":
			self.direction = -1
			if self.players == 2:
				self.advance()
			else:
				self.turn = (self.dealer - 1) % self.players
		elif kind == "draw2":
			self.give(self.turn, 2)
			self.advance()

	def top(self):
		return self.discard[-1]

	def draw_card(self):
		if not self.pile:
			# shuffle the discard pile (all but the top card) back in
			top = self.discard.pop()
			self.pile = self.discard
			self.rng.shuffle(self.pile)
			self.discard = [top]
		return self.pile.pop() if self.pile else None

	def give(self, player, n):
		for i in range(n):
			card = self.draw_card()
			if card:
				self.hands[player].append(card)

	def advance(self, steps=1):
		self.turn = (self.turn + self.direction * steps) % self.players

	def next_player(self):
		return (self.turn + self.direction) % self.players

	# ---- rules ------------------------------------------------------------
	def playable(self, card, hand=None):
		if card[1] == "wild":
			return True
		if card[1] == "wild4":
			# only when nothing else in the hand matches the colour
			hand = self.hands[self.turn] if hand is None else hand
			return not any(c[0] == self.colour for c in hand if c != card)
		return card[0] == self.colour or card[1] == self.top()[1]

	def options(self, player=None):
		"""Indexes of the cards in the hand that may be played now."""
		player = self.turn if player is None else player
		hand = self.hands[player]
		if self.drawn is not None:
			i = self.drawn
			return [i] if self.playable(hand[i], hand) else []
		return [i for i, c in enumerate(hand) if self.playable(c, hand)]

	def play(self, index, colour=None):
		"""Play card index of the player on turn; wild cards need a colour."""
		if self.state != self.PLAY or index not in self.options():
			return False
		player = self.turn
		if player == 0:
			self.note = None
		card = self.hands[player].pop(index)
		self.discard.append(card)
		self.drawn = None
		self.log.append((player, "play", card))
		if card[0] == "w":
			if colour not in COLOURS:
				self.state = self.COLOUR       # wait for choose_colour()
				return True
			self.colour = colour
		else:
			self.colour = card[0]
		self.after_play(card)
		return True

	def choose_colour(self, colour):
		if self.state == self.COLOUR and colour in COLOURS:
			self.colour = colour
			self.state = self.PLAY
			self.after_play(self.top())

	def after_play(self, card):
		player = self.turn
		if not self.hands[player]:
			self.end_round(player)
			return
		kind = card[1]
		if self.house and kind == "7":
			if self.players > 2:
				self.state = self.SWAP         # wait for swap()
			else:
				self.swap(1 - player)
			return
		if self.house and kind == "0":
			order = [(player + self.direction * i) % self.players for i in range(self.players)]
			hands = [self.hands[p] for p in order]
			for i, p in enumerate(order):
				self.hands[p] = hands[i - 1]
			self.note = ("pass",)
			self.log.append((player, "pass", 0))
		if kind == "skip":
			self.advance(2)
		elif kind == "rev":
			self.direction = -self.direction
			self.advance(2 if self.players == 2 else 1)
		elif kind == "draw2":
			victim = self.next_player()
			self.give(victim, 2)
			self.log.append((victim, "draw", 2))
			self.advance(2)
		elif kind == "wild4":
			victim = self.next_player()
			self.give(victim, 4)
			self.log.append((victim, "draw", 4))
			self.advance(2)
		else:
			self.advance()

	def swap(self, other):
		"""After a 7 of the house rules: the player on turn swaps hands with another one."""
		player = self.turn
		if other == player or not 0 <= other < self.players:
			return False
		self.hands[player], self.hands[other] = self.hands[other], self.hands[player]
		if 0 in (player, other) or self.note is None:
			self.note = ("swap", player, other)
		self.log.append((player, "swap", other))
		self.state = self.PLAY
		self.advance()
		return True

	def best_swap(self):
		"""The player with the fewest cards."""
		others = [p for p in range(self.players) if p != self.turn]
		if self.level == 0:
			return self.rng.choice(others)
		return min(others, key=lambda p: (len(self.hands[p]), self.rng.random()))

	def draw(self):
		"""The player on turn takes a card; returns True if it can be played now."""
		if self.state != self.PLAY or self.drawn is not None:
			return False
		if self.turn == 0:
			self.note = None
		card = self.draw_card()
		if card is None:
			self.pass_turn()
			return False
		hand = self.hands[self.turn]
		hand.append(card)
		self.log.append((self.turn, "draw", 1))
		if self.playable(card, hand):
			self.drawn = len(hand) - 1
			return True
		self.pass_turn()
		return False

	def pass_turn(self):
		"""After drawing a playable card the player may keep it instead."""
		self.drawn = None
		self.advance()

	def end_round(self, winner):
		self.winner = winner
		self.round_points = sum(value(c) for p in range(self.players) for c in self.hands[p])
		self.scores[winner] += self.round_points
		self.state = self.MATCH_OVER if self.scores[winner] >= TARGET else self.ROUND_OVER
		self.log.append((winner, "won", self.round_points))

	# ---- computer ---------------------------------------------------------
	def best_colour(self, hand):
		counts = dict.fromkeys(COLOURS, 0)
		for c in hand:
			if c[0] in counts:
				counts[c[0]] += 1 + (1 if c[1] in ACTIONS else 0)
		best = max(counts.values())
		return self.rng.choice([c for c in COLOURS if counts[c] == best])

	def computer_move(self):
		"""(card index, colour) for the computer on turn, or None to draw."""
		hand = self.hands[self.turn]
		opts = self.options()
		if not opts:
			return None
		if self.level == 0:
			i = self.rng.choice(opts)
			return i, self.best_colour([c for k, c in enumerate(hand) if k != i])
		nxt = len(self.hands[self.next_player()])

		def score(i):
			card = hand[i]
			s = value(card)                      # get rid of expensive cards
			if card[0] == "w":
				s -= 60 if nxt > 2 else -40      # keep wild cards for later, unless someone is close
			if card[1] in ("draw2", "skip", "wild4") and nxt <= 2:
				s += 80                          # stop the next player from winning
			if card[0] == self.colour:
				s += 5
			if self.house and len(hand) > 1:
				if card[1] == "7":               # what the change of hands brings
					s += 8 * (len(hand) - 1 - min(len(h) for p, h in enumerate(self.hands) if p != self.turn))
				elif card[1] == "0":
					s += 8 * (len(hand) - 1 - len(self.hands[(self.turn - self.direction) % self.players]))
			# keep the colours we have many of
			s += 2 * sum(1 for c in hand if c[0] == card[0])
			return s + self.rng.random()
		i = max(opts, key=score)
		return i, self.best_colour([c for k, c in enumerate(hand) if k != i])

	def computer_turn(self):
		"""Let the computer on turn act once: play, or draw (and maybe play the drawn card)."""
		move = self.computer_move()
		if move is None:
			if self.draw():
				move = self.computer_move()
				if move is None:
					self.pass_turn()
			if move is None:
				return
		self.play(*move)
		if self.state == self.SWAP:
			self.swap(self.best_swap())
