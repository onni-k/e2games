#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the Diamond Mine tile graphics (needs Pillow).
# Usage: python3 tools/make_mine.py
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
SS = 4
T = 48                       # tile size on a 1280x720 screen


def new(k):
	return Image.new("RGBA", (int(T * k), int(T * k)), (0, 0, 0, 0))


def save(img, k, s, outdir, name):
	# tiles are opaque on black: a see-through pixel would show the TV picture
	img = img.resize((int(round(T * s)), int(round(T * s))), Image.LANCZOS)
	black = Image.new("RGBA", img.size, (0, 0, 0, 255))
	black.alpha_composite(img)
	black.convert("RGB").save(os.path.join(outdir, name), optimize=True)


def circle(d, x, y, r, k, **kw):
	d.ellipse(((x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k), **kw)


def dirt(k):
	img = new(k)
	d = ImageDraw.Draw(img)
	d.rectangle((0, 0, T * k, T * k), fill=(92, 58, 30, 255))
	rnd = random.Random(5)
	for i in range(70):
		x, y = rnd.uniform(0, T), rnd.uniform(0, T)
		c = rnd.choice(((120, 80, 44), (70, 42, 20), (140, 98, 58), (60, 36, 16)))
		circle(d, x, y, rnd.uniform(0.8, 2.2), k, fill=c + (255,))
	return img


def wall(k):
	img = new(k)
	d = ImageDraw.Draw(img)
	d.rectangle((0, 0, T * k, T * k), fill=(70, 66, 62, 255))
	bh = T / 4.0
	for row in range(4):
		off = 0 if row % 2 == 0 else T / 4.0
		for i in range(-1, 3):
			x0 = off + i * T / 2.0
			y0 = row * bh
			d.rectangle(((x0 + 1.2) * k, (y0 + 1.2) * k, (x0 + T / 2.0 - 1.2) * k, (y0 + bh - 1.2) * k), fill=(168, 74, 52, 255))
			d.line(((x0 + 2) * k, (y0 + 2) * k, (x0 + T / 2.0 - 3) * k, (y0 + 2) * k), fill=(200, 110, 86, 255), width=int(k))
	return img


def steel(k):
	img = new(k)
	d = ImageDraw.Draw(img)
	d.rectangle((0, 0, T * k, T * k), fill=(110, 120, 134, 255))
	d.rectangle((2 * k, 2 * k, (T - 2) * k, (T - 2) * k), fill=(140, 150, 164, 255))
	d.line((2 * k, 2 * k, (T - 2) * k, 2 * k), fill=(200, 208, 220, 255), width=int(2 * k))
	d.line((2 * k, 2 * k, 2 * k, (T - 2) * k), fill=(200, 208, 220, 255), width=int(2 * k))
	for x, y in ((8, 8), (T - 8, 8), (8, T - 8), (T - 8, T - 8)):
		circle(d, x, y, 2.6, k, fill=(80, 88, 100, 255))
		circle(d, x - 0.7, y - 0.7, 1.2, k, fill=(220, 226, 236, 255))
	return img


def rock(k):
	img = new(k)
	d = ImageDraw.Draw(img)
	c = T / 2.0
	pts = []
	rnd = random.Random(3)
	for i in range(14):
		a = i * 2 * math.pi / 14
		r = 20 + rnd.uniform(-2.2, 1.5)
		pts.append(((c + math.cos(a) * r) * k, (c + 1 + math.sin(a) * r * 0.92) * k))
	d.polygon(pts, fill=(96, 92, 88, 255))
	for i in range(16):
		t = i / 15.0
		circle(d, c - 5 * t, c - 5 * t, 17 * (1 - 0.75 * t), k, fill=(int(110 + 80 * t), int(106 + 78 * t), int(100 + 76 * t), 255))
	for x, y, r in ((30, 30, 3), (16, 31, 2), (31, 17, 2)):
		circle(d, x, y, r, k, fill=(80, 76, 72, 255))
	return img


def gem(k, frame):
	img = new(k)
	d = ImageDraw.Draw(img)
	c = T / 2.0
	top, mid, bot = 9, 19, 41
	outline = [(c - 17, mid), (c - 9, top), (c + 9, top), (c + 17, mid), (c, bot)]
	facets = [
		([(c - 17, mid), (c - 9, top), (c - 4, mid)], (120, 230, 255)),
		([(c - 9, top), (c + 9, top), (c + 4, mid), (c - 4, mid)], (190, 250, 255)),
		([(c + 9, top), (c + 17, mid), (c + 4, mid)], (90, 200, 240)),
		([(c - 17, mid), (c - 4, mid), (c, bot)], (40, 150, 220)),
		([(c - 4, mid), (c + 4, mid), (c, bot)], (70, 190, 245)),
		([(c + 4, mid), (c + 17, mid), (c, bot)], (20, 110, 190)),
	]
	for poly, col in facets:
		d.polygon([(x * k, y * k) for x, y in poly], fill=col + (255,))
	d.line([(x * k, y * k) for x, y in outline + outline[:1]], fill=(10, 60, 110, 255), width=int(1.2 * k))
	if frame:
		sx, sy = c + 7, top + 4
		for a in range(4):
			ang = a * math.pi / 2
			d.line((sx * k, sy * k, (sx + math.cos(ang) * 7) * k, (sy + math.sin(ang) * 7) * k), fill=(255, 255, 255, 255), width=int(1.6 * k))
		circle(d, sx, sy, 2, k, fill=(255, 255, 255, 255))
	return img


def exit_door(k, state):
	"""state 0 = closed, 1/2 = open (blinking)."""
	img = steel(k) if state == 0 else new(k)
	d = ImageDraw.Draw(img)
	if state == 0:
		d.rectangle((14 * k, 10 * k, (T - 14) * k, (T - 4) * k), fill=(100, 108, 120, 255), outline=(70, 76, 86, 255), width=int(1.5 * k))
		return img
	glow = (255, 230, 90) if state == 1 else (120, 255, 140)
	d.rectangle((0, 0, T * k, T * k), fill=(30, 26, 10, 255))
	for i in range(6):
		t = i / 5.0
		pad = 4 + 14 * t
		col = tuple(int(v * (0.35 + 0.65 * t)) for v in glow)
		d.rectangle((pad * k, pad * k, (T - pad) * k, (T - pad) * k), fill=col + (255,))
	return img


def player(k, facing, frame):
	img = new(k)
	d = ImageDraw.Draw(img)
	c = T / 2.0
	# legs
	step = 3 if frame else -3
	d.line(((c - 4) * k, 34 * k, (c - 4 - step) * k, 44 * k), fill=(40, 60, 140, 255), width=int(5 * k))
	d.line(((c + 4) * k, 34 * k, (c + 4 + step) * k, 44 * k), fill=(40, 60, 140, 255), width=int(5 * k))
	# body
	d.rounded_rectangle(((c - 9) * k, 19 * k, (c + 9) * k, 36 * k), radius=4 * k, fill=(230, 120, 30, 255))
	d.line(((c - 9) * k, 27 * k, (c + 9) * k, 27 * k), fill=(250, 220, 60, 255), width=int(2 * k))
	# arms
	d.line(((c - 9) * k, 22 * k, (c - 14) * k, (31 - step) * k), fill=(230, 120, 30, 255), width=int(4 * k))
	d.line(((c + 9) * k, 22 * k, (c + 14) * k, (31 + step) * k), fill=(230, 120, 30, 255), width=int(4 * k))
	# head and helmet with a lamp
	circle(d, c, 13, 7, k, fill=(245, 205, 160, 255))
	d.chord(((c - 9) * k, 3 * k, (c + 9) * k, 19 * k), 180, 360, fill=(250, 210, 40, 255))
	lx = c + 6 * facing
	circle(d, lx, 8, 2.6, k, fill=(255, 255, 210, 255))
	ex = c + 3 * facing
	circle(d, ex, 13.5, 1.2, k, fill=(30, 30, 30, 255))
	return img


def firefly(k, frame):
	img = new(k)
	d = ImageDraw.Draw(img)
	c = T / 2.0
	a = frame * math.pi / 4
	for i in range(4):
		ang = a + i * math.pi / 2
		x, y = c + math.cos(ang) * 12, c + math.sin(ang) * 12
		circle(d, x, y, 6, k, fill=(255, 140, 30, 255))
	circle(d, c, c, 9, k, fill=(255, 220, 80, 255))
	circle(d, c, c, 4, k, fill=(255, 255, 230, 255))
	return img


def butterfly(k, frame):
	img = new(k)
	d = ImageDraw.Draw(img)
	c = T / 2.0
	w = 18 if frame == 0 else 11
	for side in (-1, 1):
		d.ellipse(((c + side * 2 - (w if side < 0 else 0)) * k, 8 * k, (c + side * 2 + (w if side > 0 else 0)) * k, 26 * k), fill=(70, 120, 255, 255))
		d.ellipse(((c + side * 2 - (w * 0.8 if side < 0 else 0)) * k, 24 * k, (c + side * 2 + (w * 0.8 if side > 0 else 0)) * k, 40 * k), fill=(170, 80, 240, 255))
	d.rounded_rectangle(((c - 2.5) * k, 9 * k, (c + 2.5) * k, 40 * k), radius=2 * k, fill=(30, 20, 40, 255))
	return img


def boom(k, frame):
	img = new(k)
	d = ImageDraw.Draw(img)
	c = T / 2.0
	rnd = random.Random(frame + 9)
	r = (12, 20, 16)[frame]
	cols = ((255, 255, 200), (255, 180, 60), (200, 90, 40))
	circle(d, c, c, r + 4, k, fill=cols[2] + (200,))
	for i in range(9):
		a = rnd.uniform(0, 2 * math.pi)
		dist = rnd.uniform(0, r)
		circle(d, c + math.cos(a) * dist, c + math.sin(a) * dist, rnd.uniform(4, 9), k, fill=cols[1] + (255,))
	circle(d, c, c, r * 0.5, k, fill=cols[0] + (255,))
	return img.filter(ImageFilter.GaussianBlur(0.6 * k))


def main():
	# only wqhd: the plugin makes hd and fhd copies when it runs (plugin/imageload.py)
	for name, s in (("wqhd", 2.0),):
		outdir = os.path.join(PLUGIN, "images", name, "mine")
		os.makedirs(outdir, exist_ok=True)
		k = SS * s
		tiles = {
			"dirt": dirt(k), "wall": wall(k), "steel": steel(k), "rock": rock(k),
			"gem0": gem(k, 0), "gem1": gem(k, 1),
			"exit0": exit_door(k, 0), "exit1": exit_door(k, 1), "exit2": exit_door(k, 2),
			"playerR0": player(k, 1, 0), "playerR1": player(k, 1, 1),
			"playerL0": player(k, -1, 0), "playerL1": player(k, -1, 1),
			"firefly0": firefly(k, 0), "firefly1": firefly(k, 1),
			"butterfly0": butterfly(k, 0), "butterfly1": butterfly(k, 1),
			"boom0": boom(k, 0), "boom1": boom(k, 1), "boom2": boom(k, 2),
		}
		for key, img in tiles.items():
			save(img, k, s, outdir, key + ".png")


if __name__ == "__main__":
	main()
