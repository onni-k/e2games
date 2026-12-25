#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import racing_engine as re

DT = 0.035
LATE = 8                      # steps until the driver reacts: 0.28 seconds, like a person


def driver(g, skill=1.0):
	"""Looks at the road ahead and steers round the cars: (steer, brake)."""
	look = g.pos + 130
	mid, room = g.middle(look), g.width / 2.0 - re.CAR_W * 0.7
	best = None
	for f in (-0.85, -0.45, 0.0, 0.45, 0.85):
		x = mid + f * room
		cost = abs(x - g.x) * 0.4 + abs(f) * 20
		for c in g.cars:
			gap = c.pos - g.pos
			if -re.CAR_L < gap < 330 and abs(g.middle(c.pos) + c.side - g.middle(g.pos) - f * room) < re.CAR_W * 1.3:
				cost += 400 - gap
		for kind, pos, tx in g.things:
			if 0 < pos - g.pos < 350 and abs(tx - g.middle(pos) - f * room) < re.CAR_W * 1.2:
				cost += 300 if kind == "oil" else -100
		if best is None or cost < best[0]:
			best = (cost, x)
	aim = best[1]
	if g.turbos and g.speed > 560 and g.rng.random() < 0.02 * skill:
		g.useTurbo()
	slack = 14 / skill
	return (aim > g.x + slack) - (aim < g.x - slack), False


# every road stays in the field and bends smoothly
for race in range(len(re.RACES)):
	for seed in range(25):
		g = re.Game(race, 1, random.Random(seed))
		assert len(g.mid) == len(g.bend) + 1 and len(g.bend) * re.STRIP > g.finish + re.FIELD_H
		for k, b in enumerate(g.bend):
			assert abs(b) <= re.MAX_BEND and g.mid[k + 1] - g.mid[k] == b * re.BEND
			assert g.width / 2 + 10 <= g.mid[k] <= re.FIELD_W - g.width / 2 - 10, (race, seed, k, g.mid[k])
		assert all(0 < x < re.FIELD_W for _kind, _pos, x in g.things + g.scenery)
		assert all(abs(x - g.middle(pos)) > g.width / 2 + 20 for _kind, pos, x in g.scenery)

# nothing moves before the start; the turbo is faster and runs out
g = re.Game(0, 1, random.Random(1))
g.update(1.0)
assert g.pos == 0 and not g.useTurbo() and g.start() and not g.start()
g.cars = []
g.bend = [0] * len(g.bend)
g.mid = [re.FIELD_W // 2] * len(g.mid)
g.things = []
for k in range(120):
	g.update(DT)
assert abs(g.speed - re.TOP) < 1 and g.useTurbo() and g.turbos == re.TURBOS - 1 and not g.useTurbo()
for k in range(30):
	g.update(DT)
assert g.speed > re.TOP * 1.2
for k in range(60):
	g.update(DT)
assert abs(g.speed - re.TOP) < 1
# braking, and slow on the grass
for k in range(40):
	g.update(DT, 0, True)
assert g.speed < 150
g.x = 60.0
for k in range(100):
	g.update(DT)
assert g.beside() and g.speed <= re.GRASS + 1
# a car in front: a crash, never one car inside the other
g.x = g.middle(g.pos)
g.speed = 600.0
g.cars = [re.Car(0, g.pos + 200, 0.0, 0.5)]
g.cars[0].speed = 300.0
for k in range(40):
	g.update(DT)
	assert g.cars[0].pos - g.pos >= re.CAR_L - 1 or abs(g.middle(g.cars[0].pos) + g.cars[0].side - g.x) >= re.CAR_W - 1
	if g.crash > 0:
		break
assert g.crash > 0 and g.speed < 320
# a can gives a turbo, oil takes the steering away
g.cars = []
g.things = [["can", g.pos + 100, g.x]]
n = g.turbos
for k in range(40):
	g.update(DT)
assert g.turbos == n + 1 and not g.things
g.speed = 600.0
g.things = [["oil", g.pos + 100, g.x]]
for k in range(20):
	g.update(DT)
	if g.skid > 0:
		break
assert g.skid > 0

# whole races: a careful driver gets on, one who does nothing does not
places = {}
for level in range(re.LEVELS):
	for race in range(len(re.RACES)):
		for seed in range(6):
			g = re.Game(race, level, random.Random(100 + seed))
			g.start()
			seen = [(0, False)] * LATE
			while g.state == re.RACE:
				seen.append(driver(g))
				g.update(DT, *seen.pop(0))
				assert g.time < 200 and 0 < g.x < re.FIELD_W and -200 < g.speed <= re.TOP * re.TURBO + 1
			assert 25 < g.time < 110, (race, g.time)
			places.setdefault((level, race), []).append(g.place)
			before = g.race
			ok = g.passed()
			assert g.state == (re.WON if ok and race == 7 else re.RESULT)
			g.goOn()
			assert g.state == re.WON or g.race == before + ok
for level in range(re.LEVELS):
	print("level", level, "places:", ["%.1f" % (sum(places[level, r]) / 6.0) for r in range(8)])
	assert sum(sum(p <= re.ON for p in places[level, r]) for r in range(8)) >= 30 - 8 * level, "too hard"
assert sum(places[2, 7]) > 1.5 * len(places[2, 7]), "the last race is too easy"
lucky = 0
for seed in range(14):
	g = re.Game(1 + seed % 7, 0, random.Random(seed))
	g.start()
	while g.state == re.RACE and g.time < 200:
		g.update(DT)
	lucky += g.state != re.RACE and g.place <= re.ON
assert lucky <= 3, "too easy"               # now and then the others push the car back to the road
print("racing engine ok")
