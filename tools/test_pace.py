#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# The pace of the pictures against a drawing thread that needs some time for each.
import importlib
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2sim


def main():
	e2sim.install("hd", tempfile.mkdtemp(), "en")
	pace = importlib.import_module("E2games.pace")
	now = [0.0]
	free = [0.0]                                           # when the drawing thread has done everything
	pace.monotonic = lambda: now[0]

	def shown():
		now[0] = max(now[0], free[0])
		return True

	def run(ms, picture, seconds=30.0):
		"""(longest delay of a picture after 3 seconds, time between two at the end) in milliseconds"""
		p, worst, end = pace.Pace(ms), 0.0, now[0] + seconds
		begin = now[0]
		while now[0] < end:
			tick = now[0]
			p.measure()
			free[0] = max(free[0], now[0]) + picture / 1000.0      # the step is drawn after it
			if tick > begin + 3:
				worst = max(worst, (free[0] - now[0]) * 1000.0)
			now[0] = max(now[0], tick + int(p.ms) / 1000.0)
		return worst, p.ms

	pace.shown = shown
	for tick in (20, 30):
		for picture in (3, 12, 28, 35, 50, 28, 3):
			worst, ms = run(tick, picture)
			assert worst < picture + 35, ("late pictures", tick, picture, worst)
			assert ms <= max(tick, picture * 1.25 + 2) + 1, ("too slow", tick, picture, ms)
	pace.shown = lambda: False                             # an Enigma2 that can not be asked
	assert run(20, 10)[1] == pace.UNKNOWN and run(40, 10)[1] == 40
	print("pace ok")


if __name__ == "__main__":
	main()
