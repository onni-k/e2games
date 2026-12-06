#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the Star Defense graphics (needs Pillow). Original creatures:
# a jellyfish, a beetle and a one-eyed blob; a fighter ship and a saucer.
# Usage: python3 tools/make_invaders.py
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
sys.path.insert(0, PLUGIN)
import invaders_engine as ie  # noqa: E402

SS = 4


def q(x):
	return int(round(x * SS))


def canvas(w, h):
	img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
	return img, ImageDraw.Draw(img)


def jelly(frame):
	"""Kind 0 (bottom rows): a jellyfish with waving tentacles."""
	img, d = canvas(ie.ALIEN_W, ie.ALIEN_H)
	color, dark = (90, 220, 255), (30, 120, 170)
	for i, x in enumerate((9, 15, 21, 27, 33)):
		sway = (3 if (i + frame) % 2 else -3)
		d.line([(q(x), q(15)), (q(x + sway), q(22)), (q(x), q(29))], fill=dark, width=q(2.4), joint="curve")
	d.chord([q(5), q(2), q(35), q(30)], 180, 360, fill=color)
	d.rectangle([q(5), q(15), q(35), q(18)], fill=color)
	for x in (14, 26):
		d.ellipse([q(x - 3), q(8), q(x + 3), q(14)], fill=(255, 255, 255))
		d.ellipse([q(x - 1.3), q(10), q(x + 1.3), q(13)], fill=(10, 30, 60))
	return img


def beetle(frame):
	"""Kind 1 (middle rows): a round beetle with legs and feelers."""
	img, d = canvas(ie.ALIEN_W, ie.ALIEN_H)
	color, dark = (140, 235, 90), (60, 140, 40)
	for side in (-1, 1):
		for i, y in enumerate((13, 19, 25)):
			x0 = 20 + side * 9
			x1 = 20 + side * (18 if (i + frame) % 2 else 16)
			d.line([(q(x0), q(y)), (q(x1), q(y + (2 if frame else -2)))], fill=dark, width=q(2))
		d.line([(q(20 + side * 4), q(6)), (q(20 + side * (10 if frame else 8)), q(1))], fill=dark, width=q(1.8))
	d.ellipse([q(9), q(5), q(31), q(29)], fill=dark)
	d.ellipse([q(10), q(6), q(30), q(28)], fill=color)
	d.line([(q(20), q(12)), (q(20), q(28))], fill=dark, width=q(1.5))
	for x in (15, 25):
		d.ellipse([q(x - 2.5), q(8), q(x + 2.5), q(13)], fill=(255, 255, 230))
		d.ellipse([q(x - 1), q(9.5), q(x + 1), q(12)], fill=(20, 20, 20))
	return img


def blob(frame):
	"""Kind 2 (top row): a one-eyed blob that pulses."""
	img, d = canvas(ie.ALIEN_W, ie.ALIEN_H)
	color, dark = (255, 110, 200), (160, 40, 120)
	w = 15 if frame else 13
	d.ellipse([q(20 - w - 1), q(3), q(20 + w + 1), q(28)], fill=dark)
	d.ellipse([q(20 - w), q(4), q(20 + w), q(27)], fill=color)
	for x in (20 - w + 3, 20 + w - 3):
		d.ellipse([q(x - 3), q(22), q(x + 3), q(29)], fill=dark)
	d.ellipse([q(13), q(8), q(27), q(22)], fill=(255, 255, 255))
	d.ellipse([q(17 + (1 if frame else -1)), q(12), q(23 + (1 if frame else -1)), q(18)], fill=(90, 20, 140))
	return img


def ship():
	img, d = canvas(ie.SHIP_W, ie.SHIP_H)
	body, dark = (220, 225, 240), (110, 120, 150)
	d.polygon([(q(2), q(30)), (q(14), q(16)), (q(38), q(16)), (q(50), q(30))], fill=dark)        # wings
	d.polygon([(q(4), q(29)), (q(15), q(18)), (q(37), q(18)), (q(48), q(29))], fill=(80, 140, 230))
	d.polygon([(q(26), q(0)), (q(33), q(14)), (q(33), q(31)), (q(19), q(31)), (q(19), q(14))], fill=body)  # body
	d.ellipse([q(22), q(9), q(30), q(19)], fill=(70, 200, 255))                                    # canopy
	d.rectangle([q(21), q(29), q(31), q(32)], fill=(255, 160, 40))                                 # engine
	return img


def ufo():
	img, d = canvas(ie.UFO_W, ie.UFO_H)
	d.ellipse([q(20), q(1), q(44), q(17)], fill=(150, 230, 255))
	d.ellipse([q(2), q(9), q(62), q(25)], fill=(150, 70, 40))
	d.ellipse([q(3), q(10), q(61), q(23)], fill=(235, 120, 60))
	for i, x in enumerate((12, 22, 32, 42, 52)):
		d.ellipse([q(x - 2.5), q(14), q(x + 2.5), q(19)], fill=(255, 240, 120) if i % 2 else (255, 255, 255))
	return img


def shot():
	img, d = canvas(ie.SHOT_W, ie.SHOT_H)
	d.rounded_rectangle([0, 0, q(ie.SHOT_W) - 1, q(ie.SHOT_H) - 1], radius=q(2), fill=(255, 255, 160))
	return img


def bomb():
	img, d = canvas(ie.BOMB_W, ie.BOMB_H)
	pts = [(q(4), q(0)), (q(7), q(4)), (q(1), q(9)), (q(7), q(14)), (q(4), q(18))]
	d.line(pts, fill=(255, 90, 90), width=q(2.5), joint="curve")
	return img


def block(hp):
	img, d = canvas(ie.BLOCK_W, ie.BLOCK_H)
	green = {3: (70, 220, 110), 2: (60, 170, 90), 1: (50, 120, 70)}[hp]
	d.rectangle([0, 0, q(ie.BLOCK_W) - 1, q(ie.BLOCK_H) - 1], fill=green)
	rng = random.Random(hp)
	for i in range(3 - hp):
		for j in range(5):
			x, y = rng.uniform(0, ie.BLOCK_W), rng.uniform(0, ie.BLOCK_H)
			r = rng.uniform(1.5, 3)
			d.ellipse([q(x - r), q(y - r), q(x + r), q(y + r)], fill=(0, 0, 0, 0))
	return img


def burst(w, h, colors, points=12):
	img, d = canvas(w, h)
	cx, cy = w / 2.0, h / 2.0
	for k, color in enumerate(colors):
		scale = 1.0 - 0.35 * k
		pts = []
		for i in range(points * 2):
			r = (0.5 if i % 2 == 0 else 0.22) * scale
			a = math.pi * i / points
			pts.append((q(cx + math.cos(a) * w * r), q(cy + math.sin(a) * h * r)))
		d.polygon(pts, fill=color)
	return img


def field():
	w, h = ie.FIELD_W, ie.FIELD_H
	img = Image.new("RGBA", (w * SS, h * SS), (4, 6, 20, 255))
	d = ImageDraw.Draw(img)
	rng = random.Random(7)
	for i in range(140):
		x, y = rng.uniform(0, w), rng.uniform(0, h - 40)
		r = rng.choice((0.6, 0.8, 1.0, 1.4))
		v = rng.randint(90, 230)
		d.ellipse([q(x - r), q(y - r), q(x + r), q(y + r)], fill=(v, v, min(255, v + 25)))
	gy = ie.SHIP_Y - ie.FIELD_Y + ie.SHIP_H + 6
	d.rectangle([0, q(gy), q(w), q(gy + 2)], fill=(70, 220, 110))
	d.rectangle([0, 0, q(w) - 1, q(h) - 1], outline=(40, 50, 100), width=q(2))
	return img


def pictures():
	pics = {"ship": ship(), "ufo": ufo(), "shot": shot(), "bomb": bomb(), "field": field()}
	for f in (0, 1):
		pics["alien0_%d" % f] = jelly(f)
		pics["alien1_%d" % f] = beetle(f)
		pics["alien2_%d" % f] = blob(f)
	for hp in (1, 2, 3):
		pics["block%d" % hp] = block(hp)
	pics["boom_alien"] = burst(ie.ALIEN_W, ie.ALIEN_H, ((255, 160, 40), (255, 240, 120)))
	pics["boom_ufo"] = burst(ie.UFO_W, ie.UFO_H, ((255, 120, 40), (255, 230, 90)), 16)
	pics["boom_ship"] = burst(ie.SHIP_W, ie.SHIP_H, ((255, 80, 40), (255, 200, 60), (255, 255, 200)), 10)
	pics["boom_spark"] = burst(28, 28, ((255, 255, 255), (255, 200, 120)), 6)
	return pics


def save(img, s, path):
	w, h = int(round(img.size[0] / SS * s)), int(round(img.size[1] / SS * s))
	img.resize((w, h), Image.LANCZOS).save(path, optimize=True)


def main():
	pics = pictures()
	# only wqhd: the plugin makes hd and fhd copies when it runs (plugin/imageload.py)
	for name, s in (("wqhd", 2.0),):
		outdir = os.path.join(PLUGIN, "images", name, "invaders")
		os.makedirs(outdir, exist_ok=True)
		for key, img in pics.items():
			save(img, s, os.path.join(outdir, key + ".png"))
	print("star defense graphics written")


if __name__ == "__main__":
	main()
