#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# An error in a game must never reach Enigma2: every game is opened from the
# menu, loses its game object while it runs, and has to come back to the menu.
import importlib
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2sim


def main():
	e2sim.install("hd", tempfile.mkdtemp(), "en")
	plugin = importlib.import_module("E2games.plugin")
	guard = importlib.import_module("E2games.guard")
	registry = importlib.import_module("E2games.registry")
	guard.traceback.print_exc = lambda *args: None         # expected here
	guard.print = lambda *args: None
	caught = 0
	told = []
	report = guard.report
	guard.report = lambda where, err: (told.append(where), report(where, err))
	for game in registry.GAMES:
		session = e2sim.Session()
		plugin.main(session)
		menu = session.top
		plugin.openGame(session, game)
		e2sim.advance(0.5)
		screen = session.top
		if screen is menu:
			raise AssertionError("%s did not open" % game)
		screen.game = None
		for key in ("ok", "right", "down", "ok", "1", "yellow"):
			if session.top is screen:
				e2sim.press(session, key)
				e2sim.advance(1.5)
		while session.top is not screen and type(session.top).__name__ == "SeatsScreen":
			session.top.close(None)                   # YELLOW: the seats of a new game
		if session.top is screen:
			screen.close()
		assert screen not in session.stack, game
		assert not e2sim._ActionMap.getInstance().bound, "%s still listens to the keys" % game
		assert not [t for t in e2sim.state["timers"] if any(t is part for part in vars(screen).values())], "%s: a timer still runs" % game
		assert not told or guard.lastError or type(session.top).__name__ == "MessageBox", "%s: nobody is told about the error" % game
		caught += bool(told)
		del told[:]
		guard.takeError()
		while session.stack:
			session.top.close()
	# five games do not need their game object for these keys
	assert caught >= len(registry.GAMES) - 5, "only %d errors caught" % caught
	print("guard ok - %d games, %d errors caught" % (len(registry.GAMES), caught))


if __name__ == "__main__":
	main()
