#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the snake graphics (needs Pillow).
# Usage: python3 tools/make_snake.py
import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
sys.path.insert(0, PLUGIN)
import snake_engine as se  # noqa: E402

SS = 4
CELL = 36                     # cell size on a 1280x720 screen (see plugin/snake.py)
BORDER = 10
C = CELL * SS
GREEN = (96, 205, 92)
DARK = (34, 110, 44)
LIGHT = (160, 240, 140)
HALF = 0.36                   # half the body width, as a share of a cell
EDGE = {"u": (0.5, 0.0), "d": (0.5, 1.0), "l": (0.0, 0.5), "r": (1.0, 0.5)}


def cell():
	return Image.new("RGBA", (C, C), (0, 0, 0, 0))


def arm(d, side, w, fill):
	"""Rectangle from the cell centre to one edge."""
	m = C / 2
	if side == "u":
		d.rectangle([m - w, 0, m + w, m], fill=fill)
	elif side == "d":
		d.rectangle([m - w, m, m + w, C], fill=fill)
	elif side == "l":
		d.rectangle([0, m - w, m, m + w], fill=fill)
	else:
		d.rectangle([m, m - w, C, m + w], fill=fill)


def body(sides):
	img = cell()
	d = ImageDraw.Draw(img)
	m = C / 2
	for w, fill in ((HALF * C, DARK), (HALF * C - 2.5 * SS, GREEN)):
		for s in sides:
			arm(d, s, w, fill)
		d.ellipse([m - w, m - w, m + w, m + w], fill=fill)
	# a row of scales along the body
	for s in sides:
		ex, ey = EDGE[s]
		x, y = m + (ex * C - m) * 0.55, m + (ey * C - m) * 0.55
		d.ellipse([x - 2.5 * SS, y - 2.5 * SS, x + 2.5 * SS, y + 2.5 * SS], fill=LIGHT)
	d.ellipse([m - 3 * SS, m - 3 * SS, m + 3 * SS, m + 3 * SS], fill=LIGHT)
	return img


def rotate(img, direction):
	"""Pictures are drawn facing right; turn them to face `direction`."""
	angle = {"right": 0, "up": 90, "left": 180, "down": 270}[direction]
	return img.rotate(angle) if angle else img


def head():
	img = cell()
	d = ImageDraw.Draw(img)
	m = C / 2
	for w, fill in ((HALF * C + SS, DARK), (HALF * C - 1.5 * SS, GREEN)):
		d.rectangle([0, m - w, m, m + w], fill=fill)
		d.ellipse([m - w - 0.12 * C, m - w, m + w + 0.12 * C, m + w], fill=fill)
	for ey in (-1, 1):
		x, y = m + 0.12 * C, m + ey * 0.17 * C
		d.ellipse([x - 4.5 * SS, y - 4.5 * SS, x + 4.5 * SS, y + 4.5 * SS], fill=(255, 255, 255))
		d.ellipse([x - 1 * SS, y - 2.5 * SS, x + 4 * SS, y + 2.5 * SS], fill=(20, 20, 20))
	# tongue
	d.line([(m + 0.45 * C, m), (C - SS, m)], fill=(230, 50, 60), width=int(1.8 * SS))
	return img


def tail():
	"""Points left (towards the end), joins the body at the right edge."""
	img = cell()
	d = ImageDraw.Draw(img)
	m = C / 2
	for w, fill in ((HALF * C, DARK), (HALF * C - 2.5 * SS, GREEN)):
		d.polygon([(C, m - w), (C, m + w), (0.12 * C, m + w * 0.25), (0.12 * C, m - w * 0.25)], fill=fill)
	return img


def apple():
	img = cell()
	d = ImageDraw.Draw(img)
	m = C / 2
	r = 0.36 * C
	d.ellipse([m - r, m - r + 0.06 * C, m + r, m + r + 0.06 * C], fill=(150, 20, 30))
	r2 = r - 2 * SS
	d.ellipse([m - r2, m - r2 + 0.06 * C, m + r2, m + r2 + 0.06 * C], fill=(225, 45, 50))
	d.ellipse([m - 0.2 * C, m - 0.12 * C, m - 0.06 * C, m + 0.02 * C], fill=(255, 170, 170))
	d.line([(m, m - 0.22 * C), (m + 0.04 * C, m - 0.42 * C)], fill=(90, 60, 30), width=int(2.5 * SS))
	d.ellipse([m + 0.04 * C, m - 0.44 * C, m + 0.3 * C, m - 0.3 * C], fill=(70, 170, 60))
	return img


def star():
	img = cell()
	d = ImageDraw.Draw(img)
	m = C / 2
	pts = []
	for i in range(10):
		r = (0.46 if i % 2 == 0 else 0.2) * C
		a = math.radians(-90 + i * 36)
		pts.append((m + r * math.cos(a), m + 0.03 * C + r * math.sin(a)))
	d.polygon(pts, fill=(180, 120, 0))
	inner = [(m + (x - m) * 0.82, m + 0.03 * C + (y - m - 0.03 * C) * 0.82) for x, y in pts]
	d.polygon(inner, fill=(255, 210, 50))
	return img


def board(walls):
	w = se.COLS * CELL * SS + 2 * BORDER * SS
	h = se.ROWS * CELL * SS + 2 * BORDER * SS
	img = Image.new("RGBA", (w, h), (0, 0, 0, 255))
	d = ImageDraw.Draw(img)
	b = BORDER * SS
	for r in range(se.ROWS):
		for c in range(se.COLS):
			color = (22, 52, 34) if (r + c) % 2 else (26, 60, 39)
			d.rectangle([b + c * C, b + r * C, b + (c + 1) * C - 1, b + (r + 1) * C - 1], fill=color)
	if walls:
		# brick edge: the snake must not touch it
		brick = (150, 80, 50)
		mortar = (70, 40, 30)
		d.rectangle([0, 0, w - 1, b - 1], fill=brick)
		d.rectangle([0, h - b, w - 1, h - 1], fill=brick)
		d.rectangle([0, 0, b - 1, h - 1], fill=brick)
		d.rectangle([w - b, 0, w - 1, h - 1], fill=brick)
		step = 3 * b
		for x in range(0, w, step):
			d.line([(x, 0), (x, b)], fill=mortar, width=SS)
			d.line([(x + step // 2, h - b), (x + step // 2, h)], fill=mortar, width=SS)
		for y in range(0, h, step):
			d.line([(0, y), (b, y)], fill=mortar, width=SS)
			d.line([(w - b, y + step // 2), (w, y + step // 2)], fill=mortar, width=SS)
	else:
		# open edge: a dashed line shows the snake can pass through
		d.rectangle([0, 0, w - 1, h - 1], fill=(10, 20, 14))
		d.rectangle([b, b, w - b - 1, h - b - 1], outline=(0, 0, 0))
		for r in range(se.ROWS):
			for c in range(se.COLS):
				color = (22, 52, 34) if (r + c) % 2 else (26, 60, 39)
				d.rectangle([b + c * C, b + r * C, b + (c + 1) * C - 1, b + (r + 1) * C - 1], fill=color)
		dash = (90, 160, 110)
		for x in range(b, w - b, 2 * C // 3):
			d.line([(x, b // 2), (x + C // 3, b // 2)], fill=dash, width=2 * SS)
			d.line([(x, h - b // 2), (x + C // 3, h - b // 2)], fill=dash, width=2 * SS)
		for y in range(b, h - b, 2 * C // 3):
			d.line([(b // 2, y), (b // 2, y + C // 3)], fill=dash, width=2 * SS)
			d.line([(w - b // 2, y), (w - b // 2, y + C // 3)], fill=dash, width=2 * SS)
	return img


def pictures():
	pics = {}
	for sides in ("ud", "lr", "ul", "ur", "dl", "dr"):
		pics["body_" + sides] = body(sides)
	h, t = head(), tail()
	for direction in ("up", "down", "left", "right"):
		pics["head_" + direction] = rotate(h, direction)
		# tail_<dir>: <dir> is where the rest of the body is
		pics["tail_" + direction] = rotate(t, direction)
	pics["apple"] = apple()
	pics["bonus"] = star()
	pics["crash"] = crash()
	return pics


def crash():
	img = cell()
	d = ImageDraw.Draw(img)
	m = C / 2
	pts = []
	for i in range(16):
		r = (0.5 if i % 2 == 0 else 0.25) * C
		a = math.radians(i * 22.5)
		pts.append((m + r * math.cos(a), m + r * math.sin(a)))
	d.polygon(pts, fill=(255, 120, 30))
	d.polygon([(m + (x - m) * 0.55, m + (y - m) * 0.55) for x, y in pts], fill=(255, 235, 90))
	return img


def save(img, s, path):
	w, h = int(round(img.size[0] / SS * s)), int(round(img.size[1] / SS * s))
	img.resize((w, h), Image.LANCZOS).save(path, optimize=True)


def main():
	pics = pictures()
	boards = {"board_walls": board(True), "board_open": board(False)}
	# only wqhd: the plugin makes hd and fhd copies when it runs (plugin/imageload.py)
	for name, s in (("wqhd", 2.0),):
		outdir = os.path.join(PLUGIN, "images", name, "snake")
		os.makedirs(outdir, exist_ok=True)
		for key, img in list(pics.items()) + list(boards.items()):
			save(img, s, os.path.join(outdir, key + ".png"))
	print("snake graphics written")


if __name__ == "__main__":
	main()
