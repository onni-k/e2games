#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# The arrow keys as a remote control really sends them (measured on a receiver):
# a short press ends after 0.19 to 0.3 seconds, a key held down sends its first
# repeat only after 0.62 to 0.69 seconds and then one about every 0.11 seconds.
import importlib
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2sim

LEFT, RIGHT, UP, DOWN = 105, 106, 103, 108
FIRST, NEXT = 0.69, 0.12


def send(key, flag):
	for func in list(e2sim._ActionMap.getInstance().bound):
		func(key, flag)


def hold(key, seconds, look=None):
	"""Holds a key down; look() is called every 0.02 seconds.  Returns what it said."""
	seen, t, repeat = [], 0.0, FIRST
	send(key, 0)
	while t < seconds - 0.001:
		e2sim.advance(0.02)
		t += 0.02
		if t >= repeat:
			send(key, 2)
			repeat += NEXT
		if look:
			seen.append(look())
	send(key, 1)
	return seen


def main():
	e2sim.install("hd", tempfile.mkdtemp(), "en")
	plugin = importlib.import_module("E2games.plugin")

	def start(game):
		session = e2sim.Session()
		plugin.openGame(session, game)
		e2sim.advance(0.5)
		return session, session.top

	# games that move cell by cell: a short press is one step, a held key goes on early and without a gap
	for game in ("blocks", "runner"):
		for seconds, least, most in ((0.2, 1, 1), (0.3, 1, 1), (1.4, 6, 14)):
			session, screen = start(game)
			e2sim.press(session, "ok")
			e2sim.advance(1.0)
			steps = []
			if game == "blocks":
				screen.game.move = lambda way: steps.append(e2sim.state["now"])
			else:
				screen.doAction = lambda action: steps.append(e2sim.state["now"]) or True
				screen.game.busy = lambda: bool(steps) and e2sim.state["now"] - steps[-1] < 0.16
			hold(RIGHT, seconds)
			e2sim.advance(1.0)
			assert least <= len(steps) <= most, (game, seconds, len(steps))
			if seconds > 1:
				gaps = [b - a for a, b in zip(steps, steps[1:])]
				assert gaps[0] < 0.45 and max(gaps[1:]) < 0.25, (game, gaps)
			session.top.close()

	session, screen = start("mine")
	e2sim.press(session, "ok")
	e2sim.advance(0.5)
	assert screen.mine.state == screen.mine.PLAY
	assert not any(hold(RIGHT, 0.3, lambda: screen.mine.move_dir)), "a short press walks on"
	e2sim.advance(0.5)
	seen = hold(RIGHT, 1.6, lambda: screen.mine.move_dir)
	assert not any(seen[:15]) and all(seen[21:]), "a held key stops walking"
	e2sim.advance(0.1)
	assert not screen.mine.move_dir
	session.top.close()

	# games that move smoothly: a held key is never lost before it is released, and then at once
	looks = {
		"invaders": (LEFT, lambda s: s.game.move), "bubble": (LEFT, lambda s: s.game.turn), "pinball": (LEFT, lambda s: s.keysHeld),
		"hockey": (UP, lambda s: s.held), "bricks": (LEFT, lambda s: s.held), "tennis": (UP, lambda s: s.held), "darts": (LEFT, lambda s: s.held), "rope": (LEFT, lambda s: s.held),
		"racing": (LEFT, lambda s: s.held), "knight": (LEFT, lambda s: s.held), "balloon": (UP, lambda s: s.held),
		"wanderers": (LEFT, lambda s: s.held)}
	for game, (key, look) in looks.items():
		session, screen = start(game)
		e2sim.press(session, "ok")
		e2sim.advance(0.3)
		seen = hold(key, 1.6, lambda: bool(look(screen)))
		assert all(seen[2:]), "%s loses a held key after %.2f s" % (game, 0.02 * (2 + seen[2:].index(False)))
		e2sim.advance(0.05)
		assert not look(screen), "%s: the key stays down" % game
		# a release that never comes does not leave the key down for good
		send(key, 0)
		e2sim.advance(1.3)
		assert not look(screen), "%s: a lost release" % game
		session.top.close()
	# aiming: a short press is one exact step, a held key turns further and further
	for game in ("billiards", "minigolf"):
		session, screen = start(game)
		module = sys.modules[type(screen).__module__]
		if game == "billiards":
			screen.game.state = screen.game.AIM
			screen.game.two_players = True
		for key, way, speed in ((LEFT, -1, module.AIM_STEP), (RIGHT, 1, module.AIM_STEP), (UP, -1, module.FINE_STEP), (DOWN, 1, module.FINE_STEP)):
			for seconds, least, most in ((0.2, speed[0], speed[0]), (0.3, speed[0], speed[0]), (0.6, 2 * speed[0], 8 * speed[0]), (2.5, speed[2] * 0.9, speed[2] * 1.6)):
				screen.angle = 100.0
				hold(key, seconds)
				turned = (screen.angle - 100.0) * way % 360
				assert least - 0.001 <= turned <= most + 0.001, (game, key, seconds, turned)
				e2sim.advance(0.5)
				assert abs((screen.angle - 100.0) * way % 360 - turned) < 0.001, (game, "turns on after the release")
		screen.angle = 100.0
		e2sim.press(session, "ok")
		assert screen.powerMode
		hold(RIGHT, 1.0)
		assert screen.angle == 100.0, (game, "turns while the power is chosen")
		if game == "billiards":
			screen.powerMode = False
			screen.game.state = screen.game.PLACE
			screen.game.place_head = False
			screen.handX = 100.0
			hold(RIGHT, 0.2)
			assert screen.handX == 106.0
			hold(RIGHT, 3.0)
			assert screen.handX == module.be.W - module.be.R
		session.top.close()
	assert not e2sim.state["problems"], e2sim.state["problems"]
	print("keys ok, %d games" % (len(looks) + 5))


if __name__ == "__main__":
	main()
