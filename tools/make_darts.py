#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the pictures of Darts: the cottage board of rings, the darts board,
# the darts of four players, the aim and the hand (see vector.py).  Original artwork.
# Usage: python3 tools/make_darts.py
import math
import os
import sys

import vector
from make_suite import GOLD, Pic, light

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import darts_engine as de  # noqa: E402

SIZE = 660                    # the board on a 1280x720 screen
MM = SIZE / 2.0 / de.DARTS_R  # pixels for a millimetre
WHITE, BLACK = (246, 236, 206), (26, 26, 30)
RED, GREEN = (208, 40, 44), (26, 140, 72)
WIRE = (190, 196, 204)
DART_COLOURS = ((70, 140, 240), (232, 84, 62), (90, 190, 90), (236, 196, 60))


def arc(m, r, a0, a1, step=3.0):
	"""Points on a circle of radius r (px) from angle a0 to a1 (degrees, clockwise from the top)."""
	n = max(2, int(abs(a1 - a0) / step) + 1)
	return [(m + math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1))) * r, m - math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))) * r) for i in range(n)]


def field(p, m, r0, r1, a0, a1, colour):
	p.poly(arc(m, r1, a0, a1) + arc(m, r0, a1, a0), colour)


def dartsBoard():
	m = SIZE / 2.0
	p = Pic(SIZE, SIZE, 4)
	p.disc(m, m, m - 0.5, (14, 14, 18))
	p.disc(m, m, m - 6, BLACK)
	p.disc(m, m, de.DOUBLE_OUT * MM + 2, (8, 8, 10))
	for i, number in enumerate(de.NUMBERS):
		a0, a1 = i * 18 - 9, i * 18 + 9
		dark = i % 2 == 0
		single = BLACK if dark else WHITE
		ring = RED if dark else GREEN
		field(p, m, de.OUTER_BULL * MM, de.TREBLE_IN * MM, a0, a1, single)
		field(p, m, de.TREBLE_IN * MM, de.TREBLE_OUT * MM, a0, a1, ring)
		field(p, m, de.TREBLE_OUT * MM, de.DOUBLE_IN * MM, a0, a1, single)
		field(p, m, de.DOUBLE_IN * MM, de.DOUBLE_OUT * MM, a0, a1, ring)
		a = math.radians(i * 18)
		d = (de.DOUBLE_OUT + 28) * MM
		p.text(m + math.sin(a) * d, m - math.cos(a) * d, str(number), 30, (240, 240, 240))
	p.disc(m, m, de.OUTER_BULL * MM, GREEN)
	p.disc(m, m, de.BULL * MM, RED)
	for r in (de.OUTER_BULL, de.TREBLE_IN, de.TREBLE_OUT, de.DOUBLE_IN, de.DOUBLE_OUT):
		p.disc(m, m, r * MM, line=WIRE, width=1.0)
	p.disc(m, m, de.BULL * MM, line=WIRE, width=0.8)
	for i in range(20):
		a = math.radians(i * 18 - 9)
		p.line([(m + math.sin(a) * de.OUTER_BULL * MM, m - math.cos(a) * de.OUTER_BULL * MM),
			(m + math.sin(a) * de.DOUBLE_OUT * MM, m - math.cos(a) * de.DOUBLE_OUT * MM)], WIRE, 1.0)
	p.disc(m, m, (de.DOUBLE_OUT + 50) * MM, line=(70, 70, 76), width=1.5)
	p.save("darts", "board_darts")


def cottageBoard():
	"""Round pine board with ten painted rings, 10 in the middle."""
	m = SIZE / 2.0
	p = Pic(SIZE, SIZE, 4)
	pine, dark = (214, 168, 104), (150, 104, 56)
	p.disc(m, m, m - 0.5, dark)
	p.disc(m, m, m - 7, pine)
	for k in range(7):                                  # grain of the wood, inside the edge
		y = m + (k - 3) * 92
		half = math.sqrt(max(0.0, (m - 14) ** 2 - (y - m) ** 2)) - 6
		p.line([(m - half, y + 4), (m - half / 3, y - 6), (m + half / 3, y + 8), (m + half, y - 2)], light(pine, -18), 1.6)
	p.disc(m, m, m - 7, line=light(dark, 20), width=3)
	colours = ((250, 248, 240), (40, 40, 44))
	for ring in range(1, 11):                           # 1 outside first, 10 in the middle last
		r = (11 - ring) * de.COTTAGE_RING * MM
		fill = (226, 46, 40) if ring == 10 else (250, 214, 70) if ring == 9 else colours[ring % 2]
		p.disc(m, m, r, fill, (30, 30, 30), 1.2)
		if ring < 10:
			ink = (250, 248, 240) if fill == colours[1] else (30, 30, 34)
			for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
				d = (10.5 - ring) * de.COTTAGE_RING * MM
				p.text(m + dx * d, m + dy * d, str(ring), 17, ink)
	p.text(m, m, "10", 20, (255, 255, 255))
	for a in (45, 135, 225, 315):                       # nails of the hanger
		x, y = m + math.sin(math.radians(a)) * (m - 22), m - math.cos(math.radians(a)) * (m - 22)
		p.disc(x, y, 5, (120, 120, 126), (60, 60, 66), 1)
	p.save("darts", "board_cottage")


def dart(i, colour):
	"""A dart in the board, seen from the front: the point in the middle (13, 13)."""
	p = Pic(40, 40)
	p.line([(13, 13), (24, 24)], (150, 150, 160), 2.6)            # shaft
	p.poly([(22, 22), (38, 25), (31, 31), (25, 38)], colour)       # flight
	p.poly([(22, 22), (31, 31), (25, 38)], light(colour, -40))
	p.disc(13, 13, 2.6, (230, 230, 236), (60, 60, 70), 0.8)
	p.save("darts", "dart%d" % i)


def aim():
	p = Pic(44, 44)
	for w, c in ((5.0, (0, 0, 0)), (2.4, (255, 255, 255))):
		p.disc(22, 22, 13, line=c, width=w)
		for a, b in (((22, 2), (22, 12)), ((22, 32), (22, 42)), ((2, 22), (12, 22)), ((32, 22), (42, 22))):
			p.line([a, b], c, w)
	p.disc(22, 22, 2.2, GOLD)
	p.save("darts", "aim")


def main():
	dartsBoard()
	cottageBoard()
	for i, c in enumerate(DART_COLOURS):
		dart(i, c)
	aim()
	vector.write()


if __name__ == "__main__":
	main()
