#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Self-test for the Star Defense rules, with a bot that clears waves.
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
import invaders_engine as ie  # noqa: E402

# layout fits the field
G = ie.Invaders(rng=random.Random(1))
x, y, w, h = G.alien_rect(ie.COLS - 1, ie.ROWS - 1)
assert x + w < ie.FIELD_X + ie.FIELD_W and y + h < ie.BUNKER_Y
assert len(G.blocks) == ie.BUNKERS * sum(r.count("1") for r in ie.BUNKER_SHAPE)
for blk in G.blocks.values():
	assert ie.FIELD_X <= blk[0] and blk[0] + ie.BLOCK_W <= ie.FIELD_X + ie.FIELD_W

# fire starts the game, one shot at a time, a shot kills one creature
assert G.state == G.READY
G.fire(); assert G.state == G.PLAY and G.shot
s = list(G.shot); G.fire(); assert G.shot == s
G.ship_x = G.alien_rect(4, 4)[0] + 10
G.shot = [G.ship_x + 20, ie.BUNKER_Y - 30]   # above the shields
for i in range(100):
	G.move_shot(0.02)
	if not G.shot:
		break
assert len(G.alive()) == ie.COLS * ie.ROWS - 1 and G.score == ie.POINTS[ie.KINDS[4]], G.score

# moving: the ship stays in the field
G.set_move(-1); G.update(10); assert G.ship_x == ie.FIELD_X
G.set_move(1); G.update(10); assert G.ship_x == ie.FIELD_X + ie.FIELD_W - ie.SHIP_W
G.set_move(0)

# fewer creatures march faster
full = ie.Invaders().step_time()
G = ie.Invaders()
for k in list(G.aliens)[:40]:
	G.aliens[k] = False
assert G.step_time() < full / 4

# the formation turns at the edges and comes down
G = ie.Invaders(rng=random.Random(2)); G.state = G.PLAY
y0 = G.form_y
for i in range(2000):
	G.step_timer = 99; G.march(0)
	assert G.form_x >= ie.FIELD_X - 1 and G.form_x + (ie.COLS - 1) * ie.GAP_X + ie.ALIEN_W <= ie.FIELD_X + ie.FIELD_W + 1
	if G.state != G.PLAY:
		break
assert G.form_y > y0

# creatures reaching the bottom end the game
assert G.state == G.DEAD and G.lives == 0
G.update(ie.RESPAWN_TIME + 0.1); assert G.state == G.OVER

# a bomb takes a life and the ship comes back
G = ie.Invaders(rng=random.Random(3)); G.state = G.PLAY
G.bombs = [[G.ship_x + 20, ie.SHIP_Y - 5]]
G.move_bombs(0.05); assert G.state == G.DEAD and G.lives == ie.LIVES - 1
G.update(ie.RESPAWN_TIME + 0.01); assert G.state == G.PLAY

# shields take damage and disappear
G = ie.Invaders(rng=random.Random(4)); G.state = G.PLAY
blk = G.blocks[min(G.blocks)]
for i in range(ie.BLOCK_HP):
	assert G.damage_block(blk[0] + 2, blk[1] + 2, 4, 4)
assert blk[2] == 0 and not G.damage_block(blk[0] + 2, blk[1] + 2, 4, 4)

# saucer
G = ie.Invaders(rng=random.Random(5)); G.state = G.PLAY
G.ufo_timer = 0; G.move_ufo(0.01); assert G.ufo
G.ufo[0] = 300.0
G.shot = [320, ie.UFO_Y + 5]; G.move_shot(0.001)
assert G.ufo is None and G.score in ie.UFO_POINTS and G.popup

# extra life
G = ie.Invaders(); G.add(ie.EXTRA_LIFE); assert G.lives == ie.LIVES + 1

# ---- bot: follow the lowest creature, dodge bombs ---------------------------


def bot(G, rng):
	alive = G.alive()
	if not alive:
		G.set_move(0)
		return
	ship = G.ship_x + ie.SHIP_W / 2.0
	danger = [b for b in G.bombs if b[1] > ie.SHIP_Y - 160 and abs(b[0] - ship) < 45]
	if danger:
		G.set_move(1 if danger[0][0] < ship else -1)
		return
	c, r = max(alive, key=lambda k: (k[1], -abs(G.alien_rect(*k)[0] - G.ship_x)))
	target = G.alien_rect(c, r)[0] + ie.ALIEN_W / 2.0 + G.dir * 12
	G.set_move(0 if abs(target - ship) < 6 else (1 if target > ship else -1))
	if abs(target - ship) < 14:
		G.fire()


waves = 0
for seed in range(5):
	rng = random.Random(seed)
	G = ie.Invaders(rng=random.Random(seed))
	G.fire()
	for i in range(20000):
		if G.state == G.OVER:
			break
		bot(G, rng)
		G.update(0.03)
		assert 0 <= G.lives
		assert ie.FIELD_X <= G.ship_x <= ie.FIELD_X + ie.FIELD_W - ie.SHIP_W
		assert len(G.bombs) <= ie.BOMBS_MAX
	waves += G.wave - 1
assert waves >= 5, waves
print("star defense engine ok, waves cleared by the bot:", waves)
