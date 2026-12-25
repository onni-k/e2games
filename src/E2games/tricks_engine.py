# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - what the trick-taking games (Schafkopf, Skat) share: which card wins,
# and computer players.  A computer player deals the cards it cannot see at
# random, again and again, plays each deal to the end in a simple way, and takes
# the card that did best.
# Pure Python, no Enigma2 imports.
#
# A card is a number: suit * 8 + rank, suits 0 clubs / acorns, 1 spades / leaves,
# 2 hearts, 3 diamonds / bells; ranks 0-7: 7, 8, 9, jack, queen, king, 10, ace.
SEVEN, EIGHT, NINE, JACK, QUEEN, KING, TEN, ACE = range(8)
VALUES = [(0, 0, 0, 2, 3, 4, 10, 11)[c % 8] for c in range(32)]
TRUMP = 4                     # the group of the trumps; the others are the suits


def ranking(trumps, ranks=(ACE, TEN, KING, QUEEN, JACK, NINE, EIGHT, SEVEN)):
	"""(group, power) of every card; trumps and ranks from the highest down."""
	group, power = [c // 8 for c in range(32)], [0] * 32
	for c in range(32):
		power[c] = 8 - ranks.index(c % 8)
	for i, c in enumerate(trumps):
		group[c], power[c] = TRUMP, 100 - i
	return group, power


def winning(trick, group, power):
	"""The place in the trick [(player, card), ...] that wins."""
	best = 0
	for i in range(1, len(trick)):
		c, b = trick[i][1], trick[best][1]
		if (group[c] == group[b] and power[c] > power[b]) or (group[c] == TRUMP and group[b] != TRUMP):
			best = i
	return best


def allowed(hand, trick, group, called=None):
	"""The cards that may be played.  called: the called ace of Schafkopf, as long as
	its holder has not led away from it."""
	bound = called is not None and called in hand
	if not trick:
		if bound:
			suit = [c for c in hand if group[c] == group[called]]
			if len(suit) < 4:                           # not enough to run away
				return [c for c in hand if c == called or group[c] != group[called]]
		return hand[:]
	lead = group[trick[0][1]]
	if bound and lead == group[called]:
		return [called]
	follow = [c for c in hand if group[c] == lead]
	if follow:
		return follow
	return [c for c in hand if c != called] if bound and len(hand) > 1 else hand[:]


def pick(cards, trick, side, player, group, power, size, rng):
	"""A card for the simple player of the playouts."""
	if len(cards) == 1:
		return cards[0]
	if not trick:
		if side[player]:
			trumps = [c for c in cards if group[c] == TRUMP]
			if trumps and rng.random() < 0.75:
				return max(trumps, key=power.__getitem__) if rng.random() < 0.6 else min(trumps, key=power.__getitem__)
		else:
			plain = [c for c in cards if group[c] != TRUMP]
			if plain and rng.random() < 0.9:
				cards = plain
		aces = [c for c in cards if c % 8 == ACE and group[c] != TRUMP]
		if aces and rng.random() < 0.8:
			return rng.choice(aces)
		return rng.choice(cards)
	at = winning(trick, group, power)
	best = trick[at][1]
	last = len(trick) == size - 1
	ours = side[trick[at][0]] == side[player]
	if ours and (last or power[best] > 94 or (power[best] == 8 and group[best] != TRUMP) or rng.random() < 0.4):
		return max(cards, key=lambda c: VALUES[c] * 4 - power[c] * (1 if group[c] == TRUMP else 0.2))       # give points
	trump = group[best] == TRUMP
	beat = [c for c in cards if (group[c] == group[best] and power[c] > power[best]) or (group[c] == TRUMP and not trump)]
	if beat and not ours:
		if last:
			return max(beat, key=lambda c: VALUES[c] * 3 - power[c] * 0.3)
		if rng.random() < 0.8:
			return max(beat, key=power.__getitem__) if rng.random() < 0.5 else rng.choice(beat)
	return min(cards, key=lambda c: VALUES[c] * 3 + power[c] * 0.3)           # nothing to win: a cheap card


def pickNull(cards, trick, side, player, group, power, size, rng):
	"""The same when the single player must not get a trick."""
	if len(cards) == 1:
		return cards[0]
	if not trick:
		return min(cards, key=power.__getitem__) if rng.random() < 0.7 else rng.choice(cards)
	best = trick[winning(trick, group, power)][1]
	under = [c for c in cards if group[c] != group[best] or power[c] < power[best]]
	if side[player]:
		return max(under, key=power.__getitem__) if under else min(cards, key=power.__getitem__)
	if len(trick) == size - 1 and side[trick[0][0]] + side[trick[1][0]] and side[trick[winning(trick, group, power)][0]] and under:
		return max(under, key=power.__getitem__)
	return max(cards, key=power.__getitem__) if rng.random() < 0.6 else rng.choice(cards)


def playOut(hands, trick, turn, side, group, power, points, rng, called=None, null=False):
	"""Play a deal to the end; a full trick is taken first.  points = [defenders, declarers], tricks = the same.
	Gives (points, tricks) of what comes from now on, points included."""
	size, choose = len(hands), pickNull if null else pick
	points, tricks = points[:], [0, 0]
	while True:
		if len(trick) == size:
			turn = trick[winning(trick, group, power)][0]
			points[side[turn]] += sum(VALUES[c] for _p, c in trick)
			tricks[side[turn]] += 1
			trick = []
			if null and side[turn]:
				return points, tricks
		hand = hands[turn]
		if not hand:                                   # only between two tricks
			return points, tricks
		card = choose(allowed(hand, trick, group, called), trick, side, turn, group, power, size, rng)
		if called is not None:
			if card == called or (not trick and called in hand and group[card] == group[called]):
				called = None
		hand.remove(card)
		trick.append((turn, card))
		turn = (turn + 1) % size


def deal(unseen, needed, fits, rng):
	"""Give the unseen cards to the players who need them: {player: number}.
	fits(player, card) says what a player can have; when no such deal is found
	soon, what they can have is forgotten."""
	for attempt in range(12):
		cards = unseen[:]
		rng.shuffle(cards)
		strict = attempt < 11
		if strict:                                    # the cards that fit least go first
			cards.sort(key=lambda c: sum(1 for p in needed if fits(p, c)))
		room, hands = dict(needed), {p: [] for p in needed}
		for card in cards:
			places = [p for p in room if room[p] and (not strict or fits(p, card))]
			if not places:
				break
			p = rng.choices(places, [room[p] for p in places])[0]
			hands[p].append(card)
			room[p] -= 1
		else:
			return hands
	return None


def ideas(options, rounds, tryCard):
	"""Try every card in many deals; gives the best one so far again and again.
	tryCard(card, round) gives how well it went."""
	total, best = dict.fromkeys(options, 0.0), options[0]
	for k in range(rounds):
		for card in options:
			total[card] += tryCard(card, k)
			if k:
				yield best
		best = max(options, key=total.__getitem__)
		yield best
