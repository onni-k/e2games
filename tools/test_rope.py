#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Tests the Rope Swing engine: the swing grows only when the jumper leans with
# it and goes round and round when it is fast; letting go decides the distance,
# forwards and backwards; the wind, the hands that slip, the computer jumpers and
# the turns of the players; then the screen with the view that follows the jumper.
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


# leaning with the swing makes it big, round and round; leaning against it or not at all does not
g = re.Game(players=1, rng=random.Random(1))
assert g.state == re.READY and g.angle == 0
g.update(1.0)
assert g.state == re.READY, "nothing happens before the push"
g.push()
swing(g, 15, withSwing)
assert g.rounds >= 2 and g.highest > 3.1, (g.rounds, g.highest)
fastest = abs(g.speed)
g2 = re.Game(players=1, rng=random.Random(1))
g2.push()
swing(g2, 12, lambda g: -withSwing(g))
g3 = re.Game(players=1, rng=random.Random(1))
g3.push()
swing(g3, 12, lambda g: 0)
assert g2.highest < 0.5 and g3.highest < 0.8 and g2.rounds == g3.rounds == 0, (g2.highest, g3.highest)

# where the jump ends: forwards plus, backwards minus, straight up high into the clouds
best = max(re.flightOf(a / 100, fastest)[0] for a in range(-314, 315, 2))
assert 40 < best < 80, best
back = min(re.flightOf(a / 100, -fastest)[0] for a in range(-314, 315, 2))
assert abs(back + best) < 0.5, (back, best)
far, top = re.flightOf(math.radians(40), 2.5)
assert far > 8, far
d, top = re.flightOf(math.pi / 2, fastest)                          # the rope level, going up
assert top > 18 and abs(d - re.LENGTH) < 0.2, (d, top)
d, top = re.flightOf(0.0, 0.0)                                       # straight down
assert d == 0.0
assert re.flightOf(math.radians(30), 2.0, 0.7)[0] > re.flightOf(math.radians(30), 2.0)[0] > re.flightOf(math.radians(30), 2.0, -0.7)[0], "the wind"

# a whole game: three players, three jumps each, all the metres count; the hands slip after a while
g = re.Game(rng=random.Random(5))
assert len(g.players) == re.PLAYERS == 3 and g.jumpsEach == 3
for jump in range(9):
	assert g.state == re.READY and g.jumpNumber() == jump // 3 + 1 and g.turn == jump % 3
	g.push()
	if jump == 8:
		swing(g, re.GRIP + 1, withSwing)                             # never lets go
		assert g.state in (re.FLY, re.LANDED)
	else:
		swing(g, 6, withSwing)
		want = math.radians(45 if jump % 3 else 135)                     # the first player jumps backwards
		while not abs(math.atan2(g.speed * math.sin(g.angle), g.speed * math.cos(g.angle)) - want) < 0.05:
			g.lean(withSwing(g))
			g.update(0.002)
		g.letGo()
	for _i in range(2000):
		if g.state == re.LANDED:
			break
		g.update(0.02)
	assert g.state == re.LANDED
	g.next()
assert g.state == re.OVER and all(len(p.jumps) == 3 for p in g.players)
assert max(g.players[0].jumps[:2]) < -5 and min(g.players[1].jumps) > 5, [p.jumps for p in g.players]
assert g.players[1].total() == round(sum(g.players[1].jumps), 2) and g.winners() and g.standings()[-1] == 0
assert re.Game(jumps=1).jumpsEach == 5 and len(re.Game(players=9).players) == re.MOST

# computer jumpers jump far on their own
g = re.Game(players=2, computers=(0, 1), rng=random.Random(3))
while g.state != re.OVER:
	g.push()
	while g.state in (re.SWING, re.FLY):
		g.update(0.02)
	g.next()
assert all(20 < j < 80 for p in g.players for j in p.jumps), [p.jumps for p in g.players]

# the screen: push off, swing with the held keys, let go, the view follows, the splash, the next jump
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
assert len(g.players) == 3 and not g.players[0].computer and g.players[1].computer and g.players[2].computer
assert screen.turnSeat() == 0
e2sim.press(session, "ok")
assert g.state == re.SWING
for _i in range(600):
	screen.held = {105 if g.speed < 0 else 106: 1e12}
	e2sim.advance(0.02)
screen.held = {}
assert g.rounds >= 1
while not (g.speed > 0 and 0.70 < g.swingAngle() < 0.85):
	e2sim.advance(0.005)
e2sim.press(session, "ok")
assert g.state == re.FLY
e2sim.advance(1.2)
assert abs(screen.camera[0] - g.x) < 4 and screen.camera[0] > 5, (screen.camera, g.x)
e2sim.advance(6.0)
assert g.state == re.LANDED and g.distance > 20
assert "m!" in screen["message"].getText() and screen.drawn.get("splash")
e2sim.press(session, "ok")
assert g.state == re.READY and g.turn == 1 and len(g.players[0].jumps) == 1
e2sim.advance(80)                                                  # the computers jump on their own
assert g.turn == 0 and all(len(p.jumps) == 1 for p in g.players), [p.jumps for p in g.players]
assert abs(screen.camera[0] - 0) < 1, "the view is back at the frame"
# a phone on the seat holds LEFT / RIGHT
assert screen.phoneAct(0, {"do": "key", "key": "ok", "down": True}) and g.state == re.SWING
screen.phoneAct(0, {"do": "key", "key": "right", "down": True})
e2sim.advance(0.1)
assert g.leaning == 1
screen.phoneAct(0, {"do": "key", "key": "right", "down": False})
e2sim.advance(0.1)
assert g.leaning == 0
assert not screen.phoneAct(1, {"do": "key", "key": "ok"}), "not the turn of seat 2"
# GREEN: the seats of a new game
e2sim.press(session, "green")
seats = session.top
assert type(seats).__name__ == "SeatsScreen" and seats.kinds == ["remote", "computer", "computer"]
e2sim.press(session, "left")
e2sim.press(session, "down")
e2sim.press(session, "down")
e2sim.press(session, "right")
e2sim.press(session, "ok")
assert session.top is screen
assert len(screen.game.players) == 2 and not screen.game.players[1].computer, [p.computer for p in screen.game.players]
e2sim.press(session, "exit")
print("rope ok, the longest jump %.2f m" % best)
