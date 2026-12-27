#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the pictures of Rope Swing: the lake with the shore, the tree and the
# distance marks, a piece of rope, the jumper on the rope at every angle, in the
# air and the splash (see vector.py).  Original artwork.
# Usage: python3 tools/make_rope.py
import math
import os
import sys

import vector
from make_suite import Pic, light

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import rope_engine as re  # noqa: E402

W, H = 900, 720               # the scene, left of the side panel
SCALE = 44.0                  # pixels for a metre
X0, Y0 = 230, 560             # the edge of the shore at the water
SKIN, TRUNKS, HAIR = (238, 196, 158), (214, 52, 48), (96, 62, 34)
HANG_STEP = 10                # degrees between the pictures on the rope
HANG = list(range(-80, 81, HANG_STEP))
FLY = 8                       # pictures of a jumper turning in the air
SIZE = 120                    # the pictures of the jumper; the hands in the middle


def sx(x):
	return X0 + x * SCALE


def sy(y):
	return Y0 - y * SCALE


def box(p, x, y, w, h, colour):
	p.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], colour)


def scene():
	p = Pic(W, H, 4)
	for i in range(15):                                              # the sky, lighter towards the lake
		c = (110 + i * 8, 170 + i * 5, 228 + i * 2)
		box(p, 0, i * 40, W, 41, c)
	p.disc(760, 110, 46, (255, 236, 150))
	for k in range(14):                                              # the forest on the other side
		x = 260 + k * 52
		h = 70 + (k * 37) % 50
		p.poly([(x - 34, 512), (x, 512 - h), (x + 34, 512)], (40 + k % 3 * 8, 96 + k % 2 * 10, 60))
	box(p, 230, 505, W - 230, 12, (64, 112, 70))                     # the shore on the other side
	box(p, 230, 516, W - 230, Y0 - 516, (92, 150, 204))              # the lake far away
	for k in range(3):
		box(p, 230, 520 + k * 14, W - 230, 2, (128, 180, 226))
	box(p, 0, Y0, W, H - Y0, (44, 104, 170))                          # the lake
	for k in range(9):
		y = Y0 + 12 + k * 18
		p.line([(240 + (k * 53) % 90, y), (300 + (k * 71) % 120, y)], (90, 150, 210), 2)
		p.line([(520 + (k * 37) % 110, y + 6), (600 + (k * 29) % 90, y + 6)], (90, 150, 210), 2)
	p.poly([(0, sy(re.BANK) - 6), (X0 - 20, sy(re.BANK) - 4), (X0 + 4, sy(re.BANK) + 4), (X0 + 10, Y0 + 18), (0, Y0 + 18)], (114, 84, 52))
	p.poly([(0, sy(re.BANK) - 10), (X0 - 10, sy(re.BANK) - 8), (X0 + 2, sy(re.BANK) + 2), (0, sy(re.BANK) + 2)], (76, 150, 64))
	for k in range(5):
		p.disc(20 + k * 44, sy(re.BANK) + 22, 8, (140, 140, 138))   # stones of the bank
	trunk = (112, 78, 46)
	p.poly([(70, sy(re.BANK)), (98, 150), (128, 150), (150, sy(re.BANK))], trunk)
	px, py = sx(re.PIVOT[0]), sy(re.PIVOT[1])
	p.poly([(110, 250), (px + 30, py - 10), (px + 34, py + 4), (118, 276)], trunk)    # the branch over the shore
	p.disc(px, py, 7, light(trunk, -25))
	for cx, cy, r in ((70, 120, 70), (150, 90, 80), (230, 150, 60), (40, 200, 55), (180, 200, 50)):
		p.disc(cx, cy, r, (52, 120, 58))
	for cx, cy, r in ((110, 70, 40), (200, 120, 34)):
		p.disc(cx, cy, r, (70, 142, 70))
	for metre in range(1, 15):                                       # the distance marks
		x = sx(metre)
		big = metre % 2 == 0
		p.line([(x, Y0 + 2), (x, Y0 + (24 if big else 12))], (240, 240, 240), 2)
		if big:
			p.disc(x, Y0 - 2, 6, (250, 120, 40), (40, 40, 40), 1)
			p.text(x, Y0 + 40, "%d m" % metre, 18, (250, 250, 250))
	p.save("rope", "scene")


def rope():
	p = Pic(8, 8)
	p.disc(4, 4, 3.2, (196, 160, 100), (120, 90, 50), 0.8)
	p.save("rope", "rope")


def person(p, at, d, spread=0.0):
	"""A jumper whose body goes from point `at` (the hands) along direction d."""
	n = (d[1], -d[0])

	def pt(u, w):
		return (at[0] + d[0] * u + n[0] * w, at[1] + d[1] * u + n[1] * w)
	arm = 7 + spread * 18
	p.line([pt(0, -3), pt(28, -arm)], SKIN, 5)                       # arms up to the rope
	p.line([pt(0, 3), pt(28, arm)], SKIN, 5)
	p.poly([pt(26, -9), pt(26, 9), pt(56, 8), pt(56, -8)], SKIN)    # body
	p.poly([pt(52, -9), pt(52, 9), pt(66, 9), pt(66, -9)], TRUNKS)
	leg = 4 + spread * 10
	p.line([pt(64, -5), pt(98, -leg)], SKIN, 6)
	p.line([pt(64, 5), pt(98, leg)], SKIN, 6)
	p.disc(*pt(17, 0), 10, SKIN)
	p.disc(*pt(13, 0), 9, HAIR)
	p.disc(*pt(18, 0), 8, SKIN)


def hanging():
	for a in HANG:
		p = Pic(SIZE, SIZE)
		r = math.radians(a)
		person(p, (SIZE / 2, SIZE / 2 - 50), (math.sin(r), math.cos(r)))
		p.save("rope", "hang%+d" % a)


def flying():
	for i in range(FLY):
		p = Pic(SIZE, SIZE)
		r = math.radians(i * 360 / FLY)
		d = (math.sin(r), math.cos(r))
		person(p, (SIZE / 2 - d[0] * 50, SIZE / 2 - d[1] * 50), d, spread=1.0)
		p.save("rope", "fly%d" % i)


def splash():
	for i in range(3):
		p = Pic(140, 90)
		for k in range(9):
			a = math.radians(-80 + k * 20)
			length = (22 + 30 * (i + 1) / 3) * (1.2 - abs(k - 4) / 8)
			x, y = 70 + math.sin(a) * length * 1.1, 84 - math.cos(a) * length
			p.line([(70 + math.sin(a) * 8, 82), (x, y)], (220, 240, 255), 4 - i)
			p.disc(x, y, 4 - i * 0.8, (240, 250, 255))
		p.poly([(30 - i * 8, 86), (110 + i * 8, 86), (100 + i * 6, 76), (40 - i * 6, 76)], (200, 230, 250))
		p.save("rope", "splash%d" % i)


def main():
	scene()
	rope()
	hanging()
	flying()
	splash()
	vector.write()


if __name__ == "__main__":
	main()
