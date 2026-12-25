#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import schafkopf_engine as sk
import tricks_engine as te

A, L, H, B = 0, 8, 16, 24                     # acorns, leaves, hearts, bells + rank
SEVEN, EIGHT, NINE, UNTER, OBER, KING, TEN, ACE = range(8)
assert sum(te.VALUES) == 120
order = sk.trumps(sk.CALL)
assert len(order) == 14 and order[:2] == [A + OBER, L + OBER] and order[4] == A + UNTER and order[8] == H + ACE and len(sk.trumps(sk.WENZ)) == 4


def win(kind, suit, *cards):
	return te.winning(list(enumerate(cards)), *sk.rules(kind, suit))


assert win(sk.CALL, L, B + ACE, B + TEN, H + SEVEN, B + UNTER) == 3 and win(sk.CALL, L, B + SEVEN, L + ACE, B + TEN, A + ACE) == 2
assert win(sk.WENZ, None, H + ACE, A + OBER, B + UNTER, L + ACE) == 2 and win(sk.SOLO, sk.BELLS, H + ACE, B + SEVEN, A + TEN, H + TEN) == 1

# an ace can be called with another card of the suit, and without having it; never hearts
hand = [A + ACE, A + SEVEN, L + SEVEN, B + OBER, H + ACE, H + SEVEN, H + TEN, L + UNTER]
assert sk.callable_(hand) == [sk.LEAVES]


def deal(*hands):
	g = sk.Game(rng=random.Random(1))
	g.dealer = 2
	g.deal([list(h) for h in hands])
	assert g.turn == 0
	return g


mine = [A + OBER, L + OBER, H + OBER, A + UNTER, H + ACE, H + TEN, L + SEVEN, B + ACE]
partner = [L + ACE, L + TEN, L + KING, B + OBER, H + SEVEN, A + ACE, A + TEN, B + SEVEN]
rest = [c for c in range(32) if c not in mine + partner]
g = deal(mine, partner, rest[:8], rest[8:])
assert not g.bid((sk.CALL, sk.BELLS)) and g.bid((sk.CALL, sk.LEAVES)) and (sk.CALL, sk.ACORNS) not in g.bids()
assert g.bid(None) and g.bid(None) and g.bid(None) and g.state == sk.PLAY and g.partner == 1 and g.runners() == 5
# the partner must put the ace when its suit is led, and may not lead the suit away with three cards
assert g.play(L + SEVEN) and g.options() == [L + ACE]
g = deal(mine, partner, rest[:8], rest[8:])
g.bid((sk.CALL, sk.LEAVES))
[g.bid(None) for p in range(3)]
g.turn = 1
assert L + TEN not in g.options() and L + ACE in g.options() and A + ACE in g.options()
four = [L + ACE, L + TEN, L + KING, L + NINE, H + SEVEN, A + ACE, A + TEN, B + SEVEN]
assert L + NINE in te.allowed(four, [], sk.rules(sk.CALL, None)[0], L + ACE)
assert L + ACE not in te.allowed(partner, [(0, A + SEVEN)], sk.rules(sk.CALL, None)[0], L + ACE) and te.allowed([L + ACE, B + SEVEN], [(0, A + SEVEN)], sk.rules(sk.CALL, None)[0], L + ACE) == [B + SEVEN]

# prices: a solo is paid by all three
g = deal(mine, partner, rest[:8], rest[8:])
g.bid((sk.SOLO, sk.HEARTS))
[g.bid(None) for p in range(3)]
g.points, g.tricks = [40, 80], [3, 5]
g.settle()
assert g.result["price"] == 50 + 10 * 3 and g.scores == [240, -80, -80, -80] and not g.result["schneider"]
g = deal(mine, partner, rest[:8], rest[8:])
g.bid((sk.CALL, sk.LEAVES))
[g.bid(None) for p in range(3)]
g.points, g.tricks = [60, 60], [3, 5]
g.settle()
assert not g.result["won"] and g.scores == [-70, -70, 70, 70]

sk.LEVELS = (2, 3)
done, won = 0, 0
for seed in range(220):
	g = sk.Game(1, 0, random.Random(seed))
	while g.state == sk.BID:
		assert g.computerBid()
	while g.state == sk.PLAY:
		if g.full():
			g.collect()
			continue
		for card in g.think():
			pass
		assert g.play(card)
	if g.result:
		assert sum(g.points) == 120 and sum(g.tricks) == 8 and sum(g.scores) == 0
		done += 1
		won += g.result["won"]
assert done > 90 and won > done * 0.6, (done, won)
print("schafkopf: PASS (%d deals played, %d won by the player)" % (done, won))
