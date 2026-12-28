#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the pictures of Rope Swing: the sky, the far shore and the lake as
# pieces that the screen moves with the jumper, the frame with the beam, clouds,
# the distance buoys, a piece of rope, the jumper on the rope at every angle, in
# the air and the splash (see vector.py).  Original artwork.
# Usage: python3 tools/make_rope.py
import math
import os
import sys

import vector
from make_suite import Pic, light

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import rope_engine as re  # noqa: E402

W, H = 900, 720               # the scene, left of the side panel
SCALE = 40.0                  # pixels for a metre, as in rope.py
WATER_H = 420
FAR_H = 70
FRAME_W, FRAME_H = 720, 372   # the frame; the middle of the beam at FRAME_X, FRAME_Y
FRAME_X, FRAME_Y = 360, 20
POST = 8.0                    # the posts, metres left and right of the middle
SKIN, TRUNKS, HAIR = (238, 196, 158), (214, 52, 48), (96, 62, 34)
HANG_STEP = 10                # degrees between the pictures on the rope
HANG = list(range(-170, 181, HANG_STEP))
HANG_SIZE = 240               # the hands in the middle
FLY = 8                       # pictures of a jumper turning in the air
SIZE = 120
MARKS = range(-80, 81, 5)     # buoys every 5 m
WOOD = (130, 92, 56)


def box(p, x, y, w, h, colour):
	p.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], colour)


def sky():
	p = Pic(W, H, 4)
	for i in range(18):
		c = (70 + i * 7, 130 + i * 6, 214 + i * 2)
		box(p, 0, i * 40, W, 41, c)
	p.save("rope", "sky")


def far():
	"""The forest on the other side of the lake; the piece repeats to the left and right."""
	p = Pic(W, FAR_H, 4)
	for k in range(18):
		x = k * 50 + 25
		h = 30 + (k * 37) % 34
		p.poly([(x - 30, FAR_H - 8), (x, FAR_H - 8 - h), (x + 30, FAR_H - 8)], (40 + k % 3 * 8, 96 + k % 2 * 10, 60))
	box(p, 0, FAR_H - 10, W, 10, (64, 112, 70))
	p.save("rope", "far")


def water():
	p = Pic(W, WATER_H, 4)
	for i in range(14):
		c = (92 - i * 3, 150 - i * 3, 204 - i * 2)
		box(p, 0, i * 30, W, 31, c)
	for k in range(26):
		y = 10 + k * 16
		for j in range(3):
			x = (k * 137 + j * 300) % W
			n = 50 + (k * 31 + j * 17) % 60
			p.line([(x, y), (min(W, x + n), y)], (128, 182, 228), 2)
	p.save("rope", "water")


def frame():
	"""The posts on their rocks and the beam the rope hangs from."""
	p = Pic(FRAME_W, FRAME_H)
	water = FRAME_Y + re.PIVOT[1] * SCALE
	for side in (-1, 1):
		x = FRAME_X + side * POST * SCALE
		p.poly([(x - 46, water + 20), (x - 30, water - 10), (x + 30, water - 12), (x + 48, water + 20)], (120, 120, 116))
		p.disc(x - 12, water - 8, 14, (150, 150, 146))
		p.poly([(x - 9, water - 6), (x - 7, FRAME_Y - 4), (x + 7, FRAME_Y - 4), (x + 9, water - 6)], WOOD)
		p.line([(x - 3, water - 20), (x - 3, FRAME_Y + 10)], light(WOOD, 25), 2)
		p.line([(x, FRAME_Y + 60), (x - side * 60, FRAME_Y + 8)], light(WOOD, -20), 6)
	box(p, FRAME_X - POST * SCALE - 14, FRAME_Y - 10, 2 * POST * SCALE + 28, 16, light(WOOD, -10))
	box(p, FRAME_X - POST * SCALE - 14, FRAME_Y - 10, 2 * POST * SCALE + 28, 4, light(WOOD, 30))
	p.disc(FRAME_X, FRAME_Y + 4, 7, (70, 70, 70))
	p.save("rope", "frame")


def clouds():
	shapes = (((0, 0, 46), (52, -14, 54), (108, 4, 42), (60, 20, 40)),
		((0, 0, 36), (40, -10, 44), (84, 0, 36)),
		((0, 6, 40), (44, -16, 50), (98, -6, 52), (146, 8, 38), (72, 18, 44)))
	for i, parts in enumerate(shapes):
		p = Pic(260, 130)
		for alpha, grow in ((150, 1.0), (230, 0.78)):
			for x, y, r in parts:
				p.disc(50 + x, 68 + y, r * grow, (255, 255, 255, alpha))
		p.save("rope", "cloud%d" % i)


def buoys():
	for metre in MARKS:
		p = Pic(70, 60)
		colour = (250, 120, 40) if metre > 0 else (250, 220, 60) if metre < 0 else (240, 240, 240)
		p.poly([(23, 36), (47, 36), (42, 46), (28, 46)], light(colour, -60))
		p.disc(35, 30, 10, colour, (40, 40, 40), 1)
		p.text(35, 12, "%d" % metre, 16, (255, 255, 255))
		p.save("rope", "m%d" % metre)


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
		p = Pic(HANG_SIZE, HANG_SIZE)
		r = math.radians(a)
		person(p, (HANG_SIZE / 2, HANG_SIZE / 2), (math.sin(r), math.cos(r)))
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


def icon():
	"""A small scene for the menu icon."""
	p = Pic(300, 300)
	box(p, 0, 0, 300, 200, (120, 180, 228))
	box(p, 0, 200, 300, 100, (44, 104, 170))
	box(p, 30, 40, 240, 12, light(WOOD, -10))
	for x in (40, 260):
		box(p, x - 6, 40, 12, 170, WOOD)
	p.line([(150, 46), (205, 150)], (196, 160, 100), 4)
	person(p, (205, 150), (0.45, 0.89))
	p.save("rope", "icon")


def main():
	sky()
	far()
	water()
	frame()
	clouds()
	buoys()
	rope()
	hanging()
	flying()
	splash()
	icon()
	vector.write()


if __name__ == "__main__":
	main()
