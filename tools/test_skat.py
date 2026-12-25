#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import skat_engine as sk
import tricks_engine as te

C, S, H, D = 0, 8, 16, 24
SEVEN, EIGHT, NINE, JACK, QUEEN, KING, TEN, ACE = range(8)
assert sk.BIDS[:12] == [18, 20, 22, 23, 24, 27, 30, 33, 35, 36, 40, 44] and sk.BIDS[-1] == 264 and {46, 48, 50, 59, 60} <= set(sk.BIDS)
assert sk.matadors([C + JACK, S + JACK, D + JACK], sk.GRAND) == 2 and sk.matadors([D + JACK], sk.GRAND) == 3 and sk.matadors([], sk.HEARTS) == 11
assert te.winning([(0, H + ACE), (1, D + JACK), (2, H + TEN)], *sk.RULES[sk.HEARTS]) == 1 and te.winning([(0, H + TEN), (1, H + JACK), (2, H + QUEEN)], *sk.RULES[sk.NULL]) == 2


def game(mine=None):
	g = sk.Game(rng=random.Random(1))
	g.dealer = 1
	mine = mine or [C + JACK, S + JACK, C + ACE, C + TEN, C + KING, C + SEVEN, S + ACE, H + ACE, H + SEVEN, D + EIGHT]
	g.deal(mine + [c for c in range(32) if c not in mine])
	return g


# the dealer is 2: player 0 is forehand and hears 1, then 2
g = game()
assert (g.speaker, g.listener) == (1, 0) and g.asked() == 1 and g.say(True) and g.value == 18 and g.asked() == 0
assert g.say(True) and g.asked() == 1 and g.say(True) and g.value == 20 and g.say(True) and g.say(False) and g.asked() == 2 and g.say(False)
assert g.player == 0 and g.state == sk.SKAT and g.value == 20
# all pass: forehand may still play for 18, or everybody has passed
g = game()
assert g.say(False) and g.say(False) and g.asked() == 0 and g.nextValue() == 18 and g.say(True) and g.player == 0 and g.value == 18
g = game()
assert g.say(False) and g.say(False) and g.say(False) and g.state == sk.DONE and g.result is None and g.asked() in (0, 1, 2)


def finish(declare, points, tricks=(3, 7), value=18, hand=False, open_=False, mine=None):
	g = game(mine)
	g.won(0)
	g.value = value
	if hand:
		assert g.playHand()
	else:
		assert g.takeSkat() and not g.discard([1]) and g.discard([c for c in g.hands[0] if c % 8 != te.JACK][-2:])
	assert g.declare(declare, open_)
	g.points, g.tricks = [120 - points, points], list(tricks)
	g.settle()
	return g.result["change"]


# with two, game three, times twelve; hand one more; lost counts double
assert finish(sk.CLUBS, 61) == 36 and finish(sk.CLUBS, 60) == -72 and finish(sk.CLUBS, 90) == 48 and finish(sk.CLUBS, 120, (0, 10)) == 60
assert finish(sk.CLUBS, 61, hand=True) == 48 and finish(sk.GRAND, 70) == 72 and finish(sk.CLUBS, 30) == -96
assert finish(sk.NULL, 0, (10, 0)) == 23 and finish(sk.NULL, 0, (9, 1)) == -46 and finish(sk.NULL, 0, (10, 0), hand=True, open_=True) == 59
assert finish(sk.CLUBS, 70, value=40) == -96 and finish(sk.NULL, 0, (10, 0), value=24) == -48                           # bid too high

sk.LEVELS = (2, 3)
done, won, over = 0, 0, 0
for seed in range(200):
	g = sk.Game(1, 0, random.Random(seed))
	while g.state in (sk.BID, sk.SKAT, sk.DISCARD, sk.DECLARE):
		assert g.computerSays()
	while g.state == sk.PLAY:
		if g.full():
			g.collect()
			continue
		for card in g.think():
			pass
		assert g.play(card)
	if g.result:
		assert g.game == sk.NULL or (sum(g.points) == 120 and sum(g.tricks) == 10)
		done += 1
		won += g.result["won"]
		over += g.result["over"]
assert done > 120 and won > done * 0.6 and over < done * 0.1, (done, won, over)
print("skat: PASS (%d deals played, %d won by the player, %d bid too high)" % (done, won, over))
