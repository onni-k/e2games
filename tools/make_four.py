#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the four in a row graphics (needs Pillow).
# Usage: python3 tools/make_four.py
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
sys.path.insert(0, PLUGIN)
import four_engine as fe  # noqa: E402

SS = 4
CELL = 80                     # see plugin/four.py
PAD = 16
HOLE = 33                     # hole radius
DISC = 34                     # disc radius (a little bigger: the board edge hides it)


def board():
	w, h = (fe.COLS * CELL + 2 * PAD) * SS, (fe.ROWS * CELL + 2 * PAD) * SS
	img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.rounded_rectangle([0, 0, w - 1, h - 1], radius=18 * SS, fill=(28, 72, 190, 255))
	d.rounded_rectangle([3 * SS, 3 * SS, w - 3 * SS, h - 3 * SS], radius=15 * SS, outline=(80, 130, 240, 255), width=2 * SS)
	for c in range(fe.COLS):
		for r in range(fe.ROWS):
			cx, cy = (PAD + c * CELL + CELL / 2) * SS, (PAD + r * CELL + CELL / 2) * SS
			d.ellipse([cx - (HOLE + 3) * SS, cy - (HOLE + 3) * SS, cx + (HOLE + 3) * SS, cy + (HOLE + 3) * SS], fill=(16, 44, 130, 255))
			d.ellipse([cx - HOLE * SS, cy - HOLE * SS, cx + HOLE * SS, cy + HOLE * SS], fill=(0, 0, 0, 0))
	return img


def disc(color, dark, light):
	k = CELL * SS
	img = Image.new("RGBA", (k, k), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	m = k / 2
	r = DISC * SS
	d.ellipse([m - r, m - r, m + r, m + r], fill=dark)
	r2 = r - 4 * SS
	d.ellipse([m - r2, m - r2, m + r2, m + r2], fill=color)
	r3 = r - 12 * SS
	d.ellipse([m - r3, m - r3, m + r3, m + r3], outline=dark, width=2 * SS)
	d.ellipse([m - r2 * 0.6, m - r2 * 0.7, m - r2 * 0.25, m - r2 * 0.35], fill=light)
	return img


def ring():
	k = CELL * SS
	img = Image.new("RGBA", (k, k), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	m = k / 2
	r = (HOLE + 4) * SS
	d.ellipse([m - r, m - r, m + r, m + r], outline=(255, 255, 255, 255), width=5 * SS)
	return img


def save(img, s, path):
	w, h = int(round(img.size[0] / SS * s)), int(round(img.size[1] / SS * s))
	img.resize((w, h), Image.LANCZOS).save(path, optimize=True)


def main():
	pics = {
		"board": board(),
		"red": disc((225, 45, 50), (140, 20, 25), (255, 160, 160)),
		"yellow": disc((250, 205, 40), (170, 125, 10), (255, 245, 180)),
		"ring": ring(),
	}
	# only wqhd: the plugin makes hd and fhd copies when it runs (plugin/imageload.py)
	for name, s in (("wqhd", 2.0),):
		outdir = os.path.join(PLUGIN, "images", name, "four")
		os.makedirs(outdir, exist_ok=True)
		for key, img in pics.items():
			save(img, s, os.path.join(outdir, key + ".png"))
	print("four in a row graphics written")


if __name__ == "__main__":
	main()
