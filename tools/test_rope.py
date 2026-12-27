#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Tests the Rope Swing engine: the swing grows only when the jumper leans with
# it, the place and moment of letting go decide the distance, the shore, the
# wind, the hands that slip and the turns of the players.
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import rope_engine as re  # noqa: E402


def swing(g, seconds, how):
	"""how(game) -> -1, 0, 1: the leaning."""
	for _i in range(int(seconds / 0.02)):
		g.lean(how(g))
		g.update(0.02)


def withSwing(g):
	return 1 if g.speed > 0 else -1


# leaning with the swing makes it big; leaning against it or not at all does not
g = re.Game(rng=random.Random(1))
assert g.state == re.READY and abs(g.angle - re.START) < 1e-9
g.update(1.0)
assert g.state == re.READY, "nothing happens before the push"
g.push()
swing(g, 12, withSwing)
assert g.highest >= re.TOP - 0.01, math.degrees(g.highest)
g2 = re.Game(rng=random.Random(1))
g2.push()
swing(g2, 12, lambda g: -withSwing(g))
g3 = re.Game(rng=random.Random(1))
g3.push()
swing(g3, 12, lambda g: 0)
assert g2.highest <= abs(re.START) + 0.06 and g3.highest <= abs(re.START) + 0.06, (g2.highest, g3.highest)

# where the jump ends: letting go on the way out, on the way back, at the top
best = max(re.flightOf(a, math.sqrt(2 * re.G * re.LENGTH * (math.cos(a) - math.cos(re.TOP))) / re.LENGTH)[0] for a in [i / 100 for i in range(0, 120)])
assert 9.0 < best < 14.0, best
far, where = re.flightOf(math.radians(30), 1.5)
assert where == re.WATER and far > 7, far
d, where = re.flightOf(math.radians(-30), -1.5)                     # on the way back: onto the shore
assert where == re.SHORE and d == 0
d, where = re.flightOf(math.radians(-5), 0.0)                       # straight down from over the shore
assert where == re.SHORE
d, where = re.flightOf(math.radians(10), 0.0)                       # straight down into the water near the shore
assert where == re.WATER and 0 < d < 1.5
assert re.flightOf(math.radians(30), 1.5, 0.7)[0] > far > re.flightOf(math.radians(30), 1.5, -0.7)[0], "the wind"

# a whole game: three jumps each, the best counts; the hands slip after a while
g = re.Game(players=2, rng=random.Random(5))
assert len(g.players) == 2 and g.jumpsEach == 3
for jump in range(6):
	assert g.state == re.READY and g.jumpNumber() == jump // 2 + 1
	g.push()
	if jump == 5:
		swing(g, re.GRIP + 1, withSwing)                             # never lets go
		assert g.state in (re.FLY, re.LANDED)
	else:
		swing(g, 8, withSwing)
		while not (g.speed > 0 and math.radians(25) < g.angle < math.radians(35)):
			g.lean(withSwing(g))
			g.update(0.005)
		g.letGo()
	for _i in range(500):
		if g.state == re.LANDED:
			break
		g.update(0.02)
	assert g.state == re.LANDED and g.landing in (re.WATER, re.SHORE)
	g.next()
assert g.state == re.OVER and all(len(p.jumps) == 3 for p in g.players)
assert max(g.players[0].jumps) > 8, g.players[0].jumps
assert g.players[0].best() == max(g.players[0].jumps) and g.winners()
assert re.Game(jumps=1).jumpsEach == 5 and re.Game(players=9).players.__len__() == 4

# the screen: push off, swing with the held keys, let go, the splash, the next jump
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib  # noqa: E402
import tempfile  # noqa: E402
import e2sim  # noqa: E402

e2sim.install("hd", tempfile.mkdtemp(), "en")
plugin = importlib.import_module("E2games.plugin")
session = e2sim.Session()
plugin.openGame(session, "rope")
e2sim.advance(0.3)
screen = session.top
g = screen.game
e2sim.press(session, "ok")
assert g.state == re.SWING
for _i in range(500):
	screen.held = {105 if g.speed < 0 else 106: 1e12}
	e2sim.advance(0.02)
screen.held = {}
assert g.highest > 1.0
while not (g.speed > 0 and 0.4 < g.angle < 0.55):
	e2sim.advance(0.01)
e2sim.press(session, "ok")
assert g.state == re.FLY
e2sim.advance(3.0)
assert g.state == re.LANDED and g.landing == re.WATER and g.distance > 4
assert "m!" in screen["message"].getText() and screen.drawn.get("splash")
e2sim.press(session, "ok")
assert g.state == re.READY and len(g.players[0].jumps) == 1
e2sim.press(session, "green")
assert len(screen.game.players) == 2
e2sim.press(session, "exit")
print("rope ok, the longest jump %.2f m" % best)
