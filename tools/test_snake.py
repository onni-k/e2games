#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Self-test for the snake rules.
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
import snake_engine as se  # noqa: E402

S = se.Snake(rng=random.Random(1))
assert S.state == S.READY and len(S.body) == se.START_LEN
head = S.body[0]
# a turn backwards does not start the game, a real turn does
S.turn("left"); assert S.state == S.READY
S.turn("up"); assert S.state == S.PLAY and S.turns == ["up"]
S.turn("up"); S.turn("down"); assert S.turns == ["up"]          # repeat / reverse ignored
S.turn("left"); S.turn("down"); assert S.turns == ["up", "left"]  # only two wait
S.update(S.step_time() + 0.001)
assert S.body[0] == (head[0], head[1] - 1) and S.direction == "up"
assert len(S.body) == se.START_LEN

# eating: grows, scores, apple moves
S = se.Snake(rng=random.Random(2)); S.start()
h = S.body[0]; S.apple = (h[0] + 1, h[1])
S.step(); assert S.score == se.APPLE_POINTS[1] and S.eaten == 1 and S.apple not in S.body
n = len(S.body); S.apple = (0, 0); S.step(); assert len(S.body) == n + 1
assert S.highscore == S.score and S.new_highscore

# walls kill, wrap mode goes through
S = se.Snake(rng=random.Random(3)); S.start()
S.body = [(se.COLS - 1, 5), (se.COLS - 2, 5), (se.COLS - 3, 5)]; S.apple = (0, 0)
S.step(); assert S.state == S.OVER and "crash" in S.events
S = se.Snake(walls=False, rng=random.Random(3)); S.start()
S.body = [(se.COLS - 1, 5), (se.COLS - 2, 5), (se.COLS - 3, 5)]; S.apple = (3, 3)
S.step(); assert S.state == S.PLAY and S.body[0] == (0, 5)
assert S.pieces()[(0, 5)] == "head_right" and S.pieces()[(se.COLS - 1, 5)] == "body_lr"

# biting itself; moving into the cell the tail just left is fine
S = se.Snake(rng=random.Random(4)); S.start()
S.body = [(5, 5), (6, 5), (6, 6), (5, 6)]; S.direction = "down"; S.apple = (0, 0)
S.step(); assert S.state == S.PLAY, "tail cell is free"
S = se.Snake(rng=random.Random(4)); S.start()
S.body = [(5, 5), (6, 5), (6, 6), (5, 6), (4, 6)]; S.direction = "down"; S.apple = (0, 0)
S.step(); assert S.state == S.OVER

# pieces: corners and tail
S = se.Snake(rng=random.Random(5))
S.body = [(5, 4), (5, 5), (6, 5), (7, 5)]
p = S.pieces()
assert p[(5, 4)] == "head_up" and p[(5, 5)] == "body_ur" and p[(6, 5)] == "body_lr" and p[(7, 5)] == "tail_left", p
for name in p.values():
	assert name.split("_")[1] in ("up", "down", "left", "right", "ud", "lr", "ul", "ur", "dl", "dr"), name

# bonus after every fifth apple, worth less over time, disappears
S = se.Snake(rng=random.Random(6)); S.start()
for i in range(se.BONUS_EVERY):
	h = S.body[0]; S.apple = (h[0] + 1, h[1]); S.bonus = None if i < se.BONUS_EVERY - 1 else S.bonus
	S.step()
assert S.bonus is not None and S.bonus_value() == se.BONUS_POINTS
S.update(se.BONUS_TIME / 2); assert S.state != S.PLAY or S.bonus is None or S.bonus_value() < se.BONUS_POINTS
S = se.Snake(rng=random.Random(6)); S.start(); S.bonus = (0, 0); S.bonus_left = 0.01; S.apple = (20, 2)
S.update(0.02); assert S.bonus is None

# speed and high scores per mode
S = se.Snake(speed=2, highscores={"w2": 100, "o0": 7}); assert S.highscore == 100
S.set_mode(walls=False, speed=0); assert S.highscore == 7 and S.mode() == "o0"
assert se.Snake(speed=0).step_time() > se.Snake(speed=2).step_time()
S.eaten = 1000; assert S.step_time() >= se.SPEEDS[0] * se.FASTEST - 1e-9

# pause stops time
S = se.Snake(rng=random.Random(7)); S.start(); S.toggle_pause()
b = list(S.body); S.update(5); assert S.body == b; S.toggle_pause(); assert S.state == S.PLAY

# random play never breaks the rules
for seed in range(40):
	rng = random.Random(seed)
	S = se.Snake(walls=bool(seed % 2), speed=seed % 3, rng=rng)
	S.start()
	for i in range(3000):
		if rng.random() < 0.3:
			S.turn(rng.choice(list(se.DIRS)))
		S.update(0.05)
		if S.state == S.OVER:
			break
		assert len(set(S.body)) == len(S.body)
		assert all(0 <= c < se.COLS and 0 <= r < se.ROWS for c, r in S.body)
		assert S.apple not in S.body
		assert len(S.pieces()) == len(S.body)
print("snake engine ok")
