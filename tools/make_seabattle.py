#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the Sea Battle graphics (needs Pillow).
# Usage: python3 tools/make_seabattle.py
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
sys.path.insert(0, PLUGIN)
import seabattle_engine as se  # noqa: E402

SS = 4
CELL = 38                     # see plugin/seabattle.py
K = CELL * SS


def q(x):
	return int(round(x * SS))


def sea():
	n = se.SIZE * CELL
	img = Image.new("RGBA", (q(n), q(n)), (0, 0, 0, 255))
	d = ImageDraw.Draw(img)
	for y in range(q(n)):
		t = y / float(q(n))
		d.line([(0, y), (q(n), y)], fill=(int(20 + 10 * t), int(80 + 30 * t), int(140 + 20 * t)))
	rng = random.Random(4)
	for i in range(160):                      # little waves
		x, y = rng.uniform(0, n), rng.uniform(0, n)
		d.arc([q(x - 5), q(y - 2), q(x + 5), q(y + 4)], 200, 340, fill=(120, 180, 220), width=q(1))
	for i in range(se.SIZE + 1):
		d.line([(q(i * CELL), 0), (q(i * CELL), q(n))], fill=(160, 210, 240), width=q(1))
		d.line([(0, q(i * CELL)), (q(n), q(i * CELL))], fill=(160, 210, 240), width=q(1))
	return img


def part(kind, wreck=False):
	"""A piece of a ship pointing right: kind "start" (stern, left), "mid" or "end" (bow, right)."""
	img = Image.new("RGBA", (K, K), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	hull, deck, edge = ((60, 55, 50), (90, 80, 70), (30, 25, 20)) if wreck else ((150, 158, 168), (200, 205, 212), (70, 75, 85))
	m = K / 2.0
	w = K * 0.34
	x0 = q(5) if kind == "start" else 0
	x1 = K - q(1) if kind != "end" else K - q(12)
	d.rectangle([x0, m - w, x1, m + w], fill=hull)
	if kind == "end":
		d.polygon([(x1, m - w), (K - q(2), m), (x1, m + w)], fill=hull)
	if kind == "start":
		d.rounded_rectangle([x0, m - w, x0 + q(14), m + w], radius=q(6), fill=hull)
	d.line([(x0, m - w), (x1, m - w)], fill=edge, width=q(1.5))
	d.line([(x0, m + w), (x1, m + w)], fill=edge, width=q(1.5))
	# deck details
	if kind == "mid":
		d.rectangle([q(10), m - w * 0.55, K - q(10), m + w * 0.55], fill=deck)
		d.ellipse([m - q(4), m - q(4), m + q(4), m + q(4)], fill=edge)
	elif kind == "start":
		d.rectangle([q(14), m - w * 0.6, K - q(4), m + w * 0.6], fill=deck)
	else:
		d.ellipse([q(8), m - q(5), q(18), m + q(5)], fill=edge)
		d.line([(q(13), m), (q(28), m)], fill=edge, width=q(3))
	if wreck:
		for x, y in ((0.3, 0.45), (0.7, 0.55)):
			d.ellipse([K * x - q(3), K * y - q(3), K * x + q(3), K * y + q(3)], fill=(20, 15, 10))
	return img


def turn(img, horizontal):
	return img if horizontal else img.rotate(-90)


def hit():
	img = Image.new("RGBA", (K, K), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	m = K / 2.0
	for k, colour in ((1.0, (230, 60, 20)), (0.65, (255, 170, 30)), (0.3, (255, 240, 150))):
		pts = []
		for i in range(16):
			r = (0.45 if i % 2 == 0 else 0.25) * K * k
			a = math.pi * i / 8
			pts.append((m + math.cos(a) * r, m + math.sin(a) * r))
		d.polygon(pts, fill=colour)
	return img


def miss():
	img = Image.new("RGBA", (K, K), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	m = K / 2.0
	d.ellipse([m - q(9), m - q(9), m + q(9), m + q(9)], outline=(240, 250, 255), width=q(2.5))
	d.ellipse([m - q(3.5), m - q(3.5), m + q(3.5), m + q(3.5)], fill=(240, 250, 255))
	return img


def around():
	img = Image.new("RGBA", (K, K), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	m = K / 2.0
	d.ellipse([m - q(3), m - q(3), m + q(3), m + q(3)], fill=(170, 210, 235))
	return img


def frame(colour):
	img = Image.new("RGBA", (K, K), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.rectangle([q(1), q(1), K - q(1), K - q(1)], outline=colour, width=q(3))
	m = K / 2.0
	if colour == (255, 220, 40):
		# a cross-hair for aiming
		d.line([(m, q(6)), (m, q(14))], fill=colour, width=q(2))
		d.line([(m, K - q(14)), (m, K - q(6))], fill=colour, width=q(2))
		d.line([(q(6), m), (q(14), m)], fill=colour, width=q(2))
		d.line([(K - q(14), m), (K - q(6), m)], fill=colour, width=q(2))
	return img


def save(img, s, path):
	w, h = int(round(img.size[0] / SS * s)), int(round(img.size[1] / SS * s))
	img.resize((w, h), Image.LANCZOS).save(path, optimize=True)


def main():
	pics = {"sea": sea(), "hit": hit(), "miss": miss(), "around": around(),
		"cursor": frame((255, 220, 40)), "good": frame((80, 230, 110)), "bad": frame((240, 60, 60))}
	for kind in ("start", "mid", "end"):
		for wreck in (False, True):
			base = part(kind, wreck)
			for horizontal in (True, False):
				pics["%s%s_%s" % ("wreck_" if wreck else "", "h" if horizontal else "v", kind)] = turn(base, horizontal)
	# only wqhd: the plugin makes hd and fhd copies when it runs (plugin/imageload.py)
	for name, s in (("wqhd", 2.0),):
		outdir = os.path.join(PLUGIN, "images", name, "seabattle")
		os.makedirs(outdir, exist_ok=True)
		for key, img in pics.items():
			save(img, s, os.path.join(outdir, key + ".png"))
	print("sea battle graphics written")


if __name__ == "__main__":
	main()
