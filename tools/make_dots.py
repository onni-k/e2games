#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the Connect Dots graphics (needs Pillow): a grid, dots and the
# cursor for every grid size.
# Usage: python3 tools/make_dots.py
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
sys.path.insert(0, PLUGIN)
import dots_engine as de  # noqa: E402

SS = 4
BOARD = 640                   # plugin/dots.py
COLOURS = de.COLOURS


def rgb(h):
	return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def cell(n):
	return BOARD // n


def grid(n):
	c = cell(n)
	size = c * n
	img = Image.new("RGBA", (size * SS, size * SS), (12, 16, 30, 255))
	d = ImageDraw.Draw(img)
	for i in range(n + 1):
		w = 2 * SS if i in (0, n) else int(1.2 * SS)
		d.line([(i * c * SS, 0), (i * c * SS, size * SS)], fill=(70, 80, 110), width=w)
		d.line([(0, i * c * SS), (size * SS, i * c * SS)], fill=(70, 80, 110), width=w)
	return img, size, size


def dot(n, colour):
	c = cell(n)
	r = c * 0.36
	img = Image.new("RGBA", (c * SS, c * SS), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	m = c / 2.0
	col = rgb(colour)
	dark = tuple(max(0, v - 70) for v in col)
	light = tuple(min(255, v + 70) for v in col)
	d.ellipse([(m - r) * SS, (m - r) * SS, (m + r) * SS, (m + r) * SS], fill=col, outline=dark, width=int(max(1.5, c * 0.03) * SS))
	d.ellipse([(m - r * 0.55) * SS, (m - r * 0.6) * SS, (m - r * 0.1) * SS, (m - r * 0.15) * SS], fill=light)
	return img, c, c


def cursor(n, pen):
	c = cell(n)
	img = Image.new("RGBA", (c * SS, c * SS), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	w = (4 if pen else 3) * SS
	col = (255, 210, 40) if pen else (255, 255, 255)
	d.rounded_rectangle([2 * SS, 2 * SS, (c - 2) * SS, (c - 2) * SS], radius=6 * SS, outline=col, width=w)
	return img, c, c


def save(img, w, h, s, path):
	img.resize((int(round(w * s)), int(round(h * s))), Image.BOX).save(path, optimize=True)


def main():
	outdir = os.path.join(PLUGIN, "images", "wqhd", "dots")
	os.makedirs(outdir, exist_ok=True)
	s = 2.0                  # only wqhd: plugin/imageload.py makes the others
	for n in de.SIZES:
		save(*grid(n), s=s, path=os.path.join(outdir, "grid%d.png" % n))
		for k in range(de.colours_for(n)):
			save(*dot(n, COLOURS[k]), s=s, path=os.path.join(outdir, "dot%d_%d.png" % (n, k)))
		save(*cursor(n, False), s=s, path=os.path.join(outdir, "cursor%d.png" % n))
		save(*cursor(n, True), s=s, path=os.path.join(outdir, "pen%d.png" % n))
	print("connect dots graphics written")


if __name__ == "__main__":
	main()
