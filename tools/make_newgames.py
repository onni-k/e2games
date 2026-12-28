#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the pictures of Cross Out and Crocodile Camp (see vector.py).
# Original artwork from simple shapes.
# Usage: python3 tools/make_newgames.py
import vector
from make_suite import Pic, light

CELL = 72
GOLD = (255, 210, 60)


def crossout():
	p = Pic(CELL, CELL)
	p.rect(3, 3, CELL - 6, CELL - 6, (36, 52, 92), r=10, line=(60, 84, 140), width=2)
	p.save("crossout", "cell")
	p = Pic(CELL, CELL)
	for a, b in (((16, 16), (56, 56)), ((56, 16), (16, 56))):
		p.line([a, b], (236, 70, 64, 200), 7)
	p.save("crossout", "cross")
	p = Pic(CELL, CELL)
	p.disc(36, 36, 27, None, (70, 210, 110), 5)
	p.save("crossout", "keep")
	for name, fill, edge in (("sum", (24, 36, 68), (80, 96, 140)), ("sumDone", (34, 110, 70), (90, 220, 130))):
		p = Pic(CELL, CELL)
		p.rect(6, 6, CELL - 12, CELL - 12, fill, r=CELL // 2 - 6, line=edge, width=3)
		p.save("crossout", name)
	p = Pic(CELL, CELL)
	p.rect(1, 1, CELL - 2, CELL - 2, None, r=12, line=GOLD, width=4)
	p.save("crossout", "cursor")
	p = Pic(300, 300)                                                # the menu icon
	p.rect(0, 0, 300, 300, (24, 36, 68))
	for r in range(3):
		for c in range(3):
			p.rect(30 + c * 70, 30 + r * 70, 64, 64, (40, 58, 102), r=10)
			p.text(62 + c * 70, 62 + r * 70, "%d" % ((r * 3 + c * 5) % 9 + 1), 36, (240, 240, 240))
	p.line([(38, 108), (86, 156)], (236, 70, 64), 8)
	p.line([(86, 108), (38, 156)], (236, 70, 64), 8)
	p.disc(202, 62, 28, None, (70, 210, 110), 6)
	for i in range(3):
		p.rect(240, 30 + i * 70, 50, 64, (34, 110, 70), r=24)
		p.text(265, 62 + i * 70, "%d" % (12 + i * 3), 26, GOLD)
	p.save("crossout", "icon")


C = 60
GRASS, GRASS_SAFE = (92, 160, 72), (130, 196, 96)
WATER, WATER_SAFE = (52, 112, 178), (84, 146, 206)
CROC, CROC_DARK = (78, 124, 58), (46, 80, 36)


def tile(fill, safe=False, kind=""):
	p = Pic(C, C)
	p.rect(0, 0, C, C, fill)
	p.rect(0.5, 0.5, C - 1, C - 1, None, line=light(fill, -14), width=1)
	if kind == "grass":
		for i in range(5):
			x, y = (i * 23) % 50 + 6, (i * 37) % 46 + 8
			p.line([(x, y + 6), (x + 2, y)], light(fill, 24), 1.5)
			p.line([(x + 4, y + 6), (x + 3, y + 1)], light(fill, 18), 1.5)
	if kind == "water":
		for i in range(3):
			y = 14 + i * 16
			p.line([(8 + i * 6, y), (26 + i * 6, y)], light(fill, 30), 2)
	if safe:
		for k in range(6):                                           # a dashed edge
			a = 4 + k * 9
			for x0, y0, x1, y1 in ((a, 2, a + 5, 2), (a, C - 2, a + 5, C - 2), (2, a, 2, a + 5), (C - 2, a, C - 2, a + 5)):
				p.line([(x0, y0), (x1, y1)], (230, 255, 200), 2)
	return p


def crocs():
	tile(GRASS, kind="grass").save("crocs", "grass")
	tile(GRASS_SAFE, True, "grass").save("crocs", "grassSafe")
	tile(WATER, kind="water").save("crocs", "water")
	tile(WATER_SAFE, True, "water").save("crocs", "waterSafe")
	p = tile(GRASS)
	p.rect(26, 34, 8, 20, (110, 76, 44))
	p.disc(30, 26, 18, (40, 110, 52))
	p.disc(22, 20, 10, (54, 132, 64))
	p.disc(38, 22, 9, (48, 122, 58))
	p.save("crocs", "tree")
	p = tile(GRASS)
	p.poly([(8, 46), (14, 18), (32, 10), (50, 16), (54, 44), (40, 52), (18, 52)], (128, 128, 124))
	p.poly([(14, 22), (32, 14), (46, 20), (30, 26)], (166, 166, 160))
	p.save("crocs", "stone")
	p = tile(GRASS)
	p.poly([(30, 8), (54, 50), (6, 50)], (236, 120, 40))
	p.poly([(30, 8), (38, 50), (22, 50)], (180, 70, 30))
	p.poly([(30, 26), (36, 50), (24, 50)], (60, 36, 20))
	p.line([(30, 8), (30, 2)], (110, 76, 44), 2)
	p.save("crocs", "tent")

	def body(p, swim):
		if not swim:
			p.poly([(6, 34), (14, 24), (44, 22), (56, 28), (54, 34), (40, 40), (14, 40)], CROC)
			p.poly([(2, 32), (10, 30), (10, 36)], CROC_DARK)                 # the tail
			for x in (16, 36):
				p.line([(x, 38), (x - 4, 48)], CROC_DARK, 4)
				p.line([(x, 24), (x - 4, 14)], CROC_DARK, 4)
			for k in range(4):
				p.disc(18 + k * 7, 31, 2, CROC_DARK)
		p.poly([(36, 24), (58, 26), (58, 34), (36, 38)], light(CROC, 10))
		for y in (25, 35):
			p.disc(40, y, 4, (250, 240, 120))
			p.disc(41, y, 1.8, (20, 20, 20))
		for k in range(4):
			p.poly([(44 + k * 4, 34), (46 + k * 4, 37), (48 + k * 4, 34)], (250, 250, 240))
	p = Pic(C, C)
	body(p, False)
	p.save("crocs", "croc")
	p = Pic(C, C)
	body(p, True)
	for i in range(2):
		p.line([(22 + i * 6, 44 + i * 4), (56, 44 + i * 4)], light(WATER, 40), 2)
	p.save("crocs", "crocWater")
	p = Pic(C, C)
	p.rect(1, 1, C - 2, C - 2, None, r=8, line=GOLD, width=4)
	p.save("crocs", "cursor")
	p = Pic(300, 300)                                                # the menu icon
	for y in range(5):
		for x in range(5):
			fill = WATER if (x + y * 2) % 7 == 0 or x == 0 else GRASS
			p.rect(x * 60, y * 60, 60, 60, fill)
	for x, y in ((1, 1), (2, 1), (3, 1), (3, 2), (3, 3), (1, 3), (2, 3), (1, 2)):
		p.poly([(x * 60 + 8, y * 60 + 46), (x * 60 + 14, y * 60 + 18), (x * 60 + 32, y * 60 + 10), (x * 60 + 50, y * 60 + 16), (x * 60 + 54, y * 60 + 44)], (128, 128, 124))
	p.poly([(150, 128), (174, 170), (126, 170)], (236, 120, 40))
	q = [(4, 214), (12, 204), (42, 202), (54, 208), (52, 214), (38, 220), (12, 220)]
	p.poly([(x * 1.6, y + (y - 210) * 0.6 + 30) for x, y in q], CROC)
	p.disc(62, 236, 5, (250, 240, 120))
	p.save("crocs", "icon")


def main():
	crossout()
	crocs()
	vector.write()


if __name__ == "__main__":
	main()
