#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the backgammon graphics (needs Pillow).
# Usage: python3 tools/make_backgammon.py
import os
import random

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
SS = 4
# board layout on a 1280x720 screen (plugin/backgammon.py uses the same numbers)
BOARD_W, BOARD_H = 890, 600
FRAME = 20
POINT_W, POINT_H = 60, 240
BAR_X, BAR_W = 380, 60
TRAY_X, TRAY_W = 820, 50
CHECKER = 52
DIE = 44
SLAB_W, SLAB_H = 46, 14


def q(x):
	return int(round(x * SS))


def col_x(col):
	return FRAME + col * POINT_W if col < 6 else BAR_X + BAR_W + (col - 6) * POINT_W


def board():
	img = Image.new("RGBA", (q(BOARD_W), q(BOARD_H)), (0, 0, 0, 255))
	d = ImageDraw.Draw(img)
	rng = random.Random(3)
	wood = (110, 62, 30)
	d.rectangle([0, 0, q(BOARD_W), q(BOARD_H)], fill=wood)
	for i in range(220):                      # wood grain
		y = rng.uniform(0, BOARD_H)
		shade = rng.randint(-14, 14)
		d.line([(0, q(y)), (q(BOARD_W), q(y + rng.uniform(-3, 3)))], fill=tuple(max(0, c + shade) for c in wood), width=q(0.8))
	felt = (22, 92, 60)
	for x0, x1 in ((FRAME, BAR_X), (BAR_X + BAR_W, TRAY_X - FRAME)):
		d.rectangle([q(x0), q(FRAME), q(x1), q(BOARD_H - FRAME)], fill=felt)
	d.rectangle([q(TRAY_X), q(FRAME), q(TRAY_X + TRAY_W), q(BOARD_H / 2 - 6)], fill=(60, 34, 16))
	d.rectangle([q(TRAY_X), q(BOARD_H / 2 + 6), q(TRAY_X + TRAY_W), q(BOARD_H - FRAME)], fill=(60, 34, 16))
	colors = ((230, 205, 160), (165, 45, 40))
	for col in range(12):
		x = col_x(col)
		top = [(q(x), q(FRAME)), (q(x + POINT_W), q(FRAME)), (q(x + POINT_W / 2), q(FRAME + POINT_H))]
		bot = [(q(x), q(BOARD_H - FRAME)), (q(x + POINT_W), q(BOARD_H - FRAME)), (q(x + POINT_W / 2), q(BOARD_H - FRAME - POINT_H))]
		d.polygon(top, fill=colors[col % 2])
		d.polygon(bot, fill=colors[(col + 1) % 2])
	return img


def checker(white):
	img = Image.new("RGBA", (q(CHECKER), q(CHECKER)), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	base, edge, ring = ((240, 235, 220), (150, 140, 120), (215, 205, 185)) if white else ((45, 40, 40), (10, 10, 10), (80, 70, 70))
	k = q(CHECKER)
	d.ellipse([q(1), q(2), k - q(1), k], fill=(0, 0, 0, 110))
	d.ellipse([0, 0, k - q(2), k - q(2)], fill=edge)
	d.ellipse([q(2), q(2), k - q(4), k - q(4)], fill=base)
	d.ellipse([q(10), q(10), k - q(12), k - q(12)], outline=ring, width=q(2.5))
	return img


def slab(white):
	img = Image.new("RGBA", (q(SLAB_W), q(SLAB_H)), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	base, edge = ((240, 235, 220), (150, 140, 120)) if white else ((45, 40, 40), (120, 110, 110))
	d.rounded_rectangle([0, 0, q(SLAB_W) - 1, q(SLAB_H) - q(2)], radius=q(3), fill=edge)
	d.rounded_rectangle([q(1), q(1), q(SLAB_W) - q(2), q(SLAB_H) - q(4)], radius=q(3), fill=base)
	return img


def die(value, used):
	img = Image.new("RGBA", (q(DIE), q(DIE)), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	face, pip = ((250, 250, 245), (20, 20, 20)) if not used else ((120, 120, 115), (70, 70, 70))
	d.rounded_rectangle([q(1), q(1), q(DIE - 1), q(DIE - 1)], radius=q(7), fill=(40, 40, 40))
	d.rounded_rectangle([q(2), q(2), q(DIE - 2), q(DIE - 2)], radius=q(6), fill=face)
	spots = {1: [(2, 2)], 2: [(1, 1), (3, 3)], 3: [(1, 1), (2, 2), (3, 3)], 4: [(1, 1), (1, 3), (3, 1), (3, 3)],
		5: [(1, 1), (1, 3), (2, 2), (3, 1), (3, 3)], 6: [(1, 1), (1, 2), (1, 3), (3, 1), (3, 2), (3, 3)]}[value]
	for a, b in spots:
		x, y = DIE * a / 4.0, DIE * b / 4.0
		d.ellipse([q(x - 4), q(y - 4), q(x + 4), q(y + 4)], fill=pip)
	return img


def column(color, top):
	"""Highlight for one point (the triangle and the checkers on it)."""
	img = Image.new("RGBA", (q(POINT_W), q(POINT_H)), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	for i in range(30):
		a = int(110 * (1 - i / 30.0))
		y = i * POINT_H / 30.0
		yy = y if top else POINT_H - y - POINT_H / 30.0
		d.rectangle([0, q(yy), q(POINT_W), q(yy + POINT_H / 30.0)], fill=color + (a,))
	d.rectangle([q(1), q(1), q(POINT_W) - q(1), q(POINT_H) - q(1)], outline=color + (255,), width=q(3))
	return img


def save(img, s, path):
	w, h = int(round(img.size[0] / SS * s)), int(round(img.size[1] / SS * s))
	img.resize((w, h), Image.LANCZOS).save(path, optimize=True)


def main():
	pics = {"board": board(), "white": checker(True), "black": checker(False),
		"slab_white": slab(True), "slab_black": slab(False),
		"sel_top": column((255, 215, 40), True), "sel_bottom": column((255, 215, 40), False),
		"dest_top": column((80, 230, 110), True), "dest_bottom": column((80, 230, 110), False)}
	for v in range(1, 7):
		pics["die%d" % v] = die(v, False)
		pics["used%d" % v] = die(v, True)
	# only wqhd: the plugin makes hd and fhd copies when it runs (plugin/imageload.py)
	for name, s in (("wqhd", 2.0),):
		outdir = os.path.join(PLUGIN, "images", name, "backgammon")
		os.makedirs(outdir, exist_ok=True)
		for key, img in pics.items():
			save(img, s, os.path.join(outdir, key + ".png"))
	print("backgammon graphics written")


if __name__ == "__main__":
	main()
