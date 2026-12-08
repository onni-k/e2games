#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Tests for plugin/balloon_engine.py: every level can be flown through, and an
# automatic pilot gets through them all.
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin"))
import balloon_engine as be  # noqa: E402


def blocked(level, x, y):
	"""Would a balloon at world x, height y touch a standing obstacle?"""
	for t in level.things:
		if t.vx or t.amp or not t.hits:
			continue
		if t.x > x + be.BALLOON_W + 5 or t.x + be.SIZES[t.picture(0)][0] < x - 5:
			continue
		if be.touches(t, x, y):
			return True
	return False


def check_passable(n):
	"""At every x there is a height free of standing obstacles, and the free
	heights of neighbouring places overlap (the balloon can follow them)."""
	level = be.Level(n)
	theme = level.theme
	heights = range(int(theme["top"]), int(theme["floor"] - be.BALLOON_H) + 1, 4)
	prev = None
	for x in range(0, level.length + 100, 8):
		free = set(y for y in heights if not blocked(level, x, y))
		assert free, (n, x)
		if prev is not None:
			# moving 8 pixels on, the balloon climbs or sinks at most ~20 pixels
			assert any(abs(a - b) <= 20 for a in free for b in prev), (n, x)
		prev = free
	return level


class Ghost(object):
	"""Where a thing will be after tau seconds."""
	def __init__(self, t, game, tau):
		self.hits = t.hits
		self.x = t.x - t.vx * tau
		self.y = t.y
		if t.amp:
			self.y = t.base + t.amp * be.math.sin(2 * be.math.pi * t.freq * (game.clock + tau) + t.phase)


C = ((1, 0), (0, 0), (0, 1))
PLANS = [(a, b, c) for a in C for b in C for c in C]
STEP = 0.06


def survive(game, plan, things):
	"""How long (s) a balloon flying this plan stays clear, and where it ends."""
	theme = game.level.theme
	speed = be.SPEEDS[game.speed]
	y, vy = game.y, game.vy
	bx = game.balloon_world_x()
	tau = 0.0
	for i in range(int(1.8 / STEP)):
		burn, vent = plan[0] if tau < 0.3 else (plan[1] if tau < 0.8 else plan[2])
		acc = be.GRAVITY - (be.LIFT if burn else 0.0) + (be.VENT if vent else 0.0)
		vy += acc * STEP
		vy -= vy * be.DRAG * STEP
		vy = max(-be.MAX_VY, min(be.MAX_VY * (1.3 if vent else 1.0), vy))
		y = min(max(y + vy * STEP, theme["top"]), theme["floor"] - be.BALLOON_H)
		tau += STEP
		x = bx + speed * tau
		for t in things:
			if be.touches(Ghost(t, game, tau), x, y):
				return tau, y
	return tau, y


def pilot(game):
	"""Automatic pilot: try a few burner plans and take the one that keeps
	clear longest (and nearest the middle)."""
	if int(game.clock / 0.09) == getattr(game, "_pilot_at", -1):
		return
	game._pilot_at = int(game.clock / 0.09)
	bx = game.balloon_world_x()
	speed = be.SPEEDS[game.speed]
	things = [t for t in game.near(bx - 120, bx + be.BALLOON_W + speed * 2 + 120) if t.hits]
	theme = game.level.theme
	mid = (theme["top"] + theme["floor"] - be.BALLOON_H) / 2.0
	best = None
	for plan in PLANS:
		tau, y = survive(game, plan, things)
		score = tau * 1000 - abs(y - mid) * 0.5
		if best is None or score > best[0]:
			best = (score, plan)
	game.set_controls(*best[1][0])


def fly_all(speed):
	game = be.Game(speed=speed)
	game.new_game()
	crashes = 0
	coins = 0
	dt = 0.03
	steps = 0
	while game.state not in (game.OVER, game.WON) and steps < 200000:
		if game.state == game.PLAY:
			pilot(game)
		before = game.lives
		game.update(dt)
		if game.lives < before:
			crashes += 1
		if game.state == game.CLEARED and game.timer >= be.CLEAR_TIME - dt / 2:
			coins += game.got
		steps += 1
	return game, crashes, coins


def main():
	total = 0
	for n in range(len(be.LEVELS)):
		level = check_passable(n)
		total += level.coinsTotal()
		assert level.coinsTotal() > 25, (n, level.coinsTotal())
	# physics: the burner lifts, without it the balloon sinks
	g = be.Game()
	g.new_game()
	y0 = g.y
	g.set_controls(True, False)
	for i in range(30):
		g.update(0.03)
	assert g.y < y0 - 20
	g.set_controls(False, False)
	for i in range(80):
		g.update(0.03)
	assert g.vy > 0
	# a crash costs a life and gives a safe new balloon
	g = be.Game()
	g.new_game()
	g.crash()
	assert g.state == g.DYING and g.lives == be.LIVES - 1
	for i in range(100):
		g.update(0.03)
		if g.state == g.PLAY:
			break
	assert g.state == g.PLAY and g.safe > 0
	results = []
	for speed in range(len(be.SPEEDS)):
		game, crashes, coins = fly_all(speed)
		assert game.state == game.WON, (speed, game.number, crashes)
		results.append("%d: %d crashes, %d/%d coins, score %d" % (speed, crashes, coins, total, game.score))
	print("balloon engine ok - " + "; ".join(results))


if __name__ == "__main__":
	main()
