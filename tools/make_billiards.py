#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the pool table graphics (needs Pillow).
# Usage: python3 tools/make_billiards.py
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
sys.path.insert(0, PLUGIN)
import billiards_engine as be  # noqa: E402

SS = 4
RAIL = 40                     # wood + cushion around the playing area (see plugin/billiards.py)
CUSH = 12
BALL = 26
ICON = 22
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
COLORS = {1: (240, 200, 30), 2: (30, 70, 200), 3: (210, 40, 40), 4: (110, 40, 150), 5: (240, 120, 30),
	6: (30, 130, 60), 7: (130, 40, 30), 8: (20, 20, 20)}


def q(x):
	return int(round(x * SS))


def table():
	w, h = be.W + 2 * RAIL, be.H + 2 * RAIL
	img = Image.new("RGBA", (q(w), q(h)), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	rng = random.Random(4)
	wood = (96, 52, 24)
	d.rounded_rectangle([0, 0, q(w), q(h)], radius=q(26), fill=wood)
	for i in range(160):
		y = rng.uniform(0, h)
		shade = rng.randint(-12, 12)
		d.line([(0, q(y)), (q(w), q(y + rng.uniform(-2, 2)))], fill=tuple(max(0, c + shade) for c in wood) + (255,), width=q(0.8))
	cloth = (22, 110, 70)
	d.rectangle([q(RAIL - CUSH), q(RAIL - CUSH), q(w - RAIL + CUSH), q(h - RAIL + CUSH)], fill=(16, 84, 52))    # cushions
	d.rectangle([q(RAIL), q(RAIL), q(w - RAIL), q(h - RAIL)], fill=cloth)
	for x, y in be.POCKETS:
		d.ellipse([q(RAIL + x - 24), q(RAIL + y - 24), q(RAIL + x + 24), q(RAIL + y + 24)], fill=(8, 8, 8))
	# diamonds on the rails
	for i in range(1, 8):
		if i == 4:
			continue
		x = RAIL + be.W * i / 8.0
		for y in (RAIL / 2.0 - 6, h - RAIL / 2.0 + 6):
			d.ellipse([q(x - 3), q(y - 3), q(x + 3), q(y + 3)], fill=(235, 225, 190))
	for i in range(1, 4):
		y = RAIL + be.H * i / 4.0
		for x in (RAIL / 2.0 - 6, w - RAIL / 2.0 + 6):
			d.ellipse([q(x - 3), q(y - 3), q(x + 3), q(y + 3)], fill=(235, 225, 190))
	# head line and foot spot
	d.line([(q(RAIL + be.HEAD_X), q(RAIL)), (q(RAIL + be.HEAD_X), q(h - RAIL))], fill=(60, 150, 100), width=q(1))
	fx, fy = be.FOOT
	d.ellipse([q(RAIL + fx - 2), q(RAIL + fy - 2), q(RAIL + fx + 2), q(RAIL + fy + 2)], fill=(60, 150, 100))
	return img


def ball(n, size):
	img = Image.new("RGBA", (q(size), q(size)), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	c = size / 2.0
	r = size / 2.0 - 1.2
	d.ellipse([q(c - r + 1), q(c - r + 1.5), q(c + r + 1), q(c + r + 1.5)], fill=(0, 0, 0, 110))
	white = (245, 243, 232)
	if n == 0:
		d.ellipse([q(c - r), q(c - r), q(c + r), q(c + r)], fill=white)
	elif n <= 8:
		d.ellipse([q(c - r), q(c - r), q(c + r), q(c + r)], fill=COLORS[n])
	else:
		d.ellipse([q(c - r), q(c - r), q(c + r), q(c + r)], fill=white)
		band = Image.new("L", (q(size), q(size)), 0)
		ImageDraw.Draw(band).rectangle([0, q(c - r * 0.55), q(size), q(c + r * 0.55)], fill=255)
		circle = Image.new("L", (q(size), q(size)), 0)
		ImageDraw.Draw(circle).ellipse([q(c - r), q(c - r), q(c + r), q(c + r)], fill=255)
		from PIL import ImageChops
		mask = ImageChops.multiply(band, circle)
		img.paste(Image.new("RGBA", img.size, COLORS[n - 8] + (255,)), (0, 0), mask)
	if n:
		d.ellipse([q(c - r * 0.5), q(c - r * 0.5), q(c + r * 0.5), q(c + r * 0.5)], fill=white)
		font = ImageFont.truetype(FONT, q(r * 0.75))
		d.text((q(c), q(c + 0.3)), str(n), font=font, fill=(20, 20, 20), anchor="mm")
	d.ellipse([q(c - r * 0.65), q(c - r * 0.75), q(c - r * 0.2), q(c - r * 0.35)], fill=(255, 255, 255, 120))
	return img


def dot(size, color):
	img = Image.new("RGBA", (q(size), q(size)), (0, 0, 0, 0))
	ImageDraw.Draw(img).ellipse([0, 0, q(size) - 1, q(size) - 1], fill=color)
	return img


def ring(size, color, width=1.5):
	img = Image.new("RGBA", (q(size), q(size)), (0, 0, 0, 0))
	ImageDraw.Draw(img).ellipse([q(1), q(1), q(size) - q(1), q(size) - q(1)], outline=color, width=q(width))
	return img


def power_frame():
	img = Image.new("RGBA", (q(30), q(300)), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	for i in range(300):
		t = i / 300.0
		d.line([(0, q(i)), (q(30), q(i))], fill=(int(80 + 175 * (1 - t)), int(220 * t + 40), 40, 70), width=SS)
	d.rectangle([0, 0, q(30) - 1, q(300) - 1], outline=(230, 230, 240), width=q(2))
	return img


def save(img, s, path):
	w, h = int(round(img.size[0] / SS * s)), int(round(img.size[1] / SS * s))
	img.resize((w, h), Image.LANCZOS).save(path, optimize=True)


def main():
	pics = {"table": table(), "guide": dot(6, (255, 255, 255, 200)), "ghost": ring(BALL, (255, 255, 255, 230)),
		"aimline": dot(6, (255, 220, 80, 230)), "cue": dot(7, (200, 160, 100, 255)),
		"hand": ring(38, (255, 220, 60, 255), 2.5), "power": power_frame()}
	for n in range(16):
		pics["ball%d" % n] = ball(n, BALL)
		pics["icon%d" % n] = ball(n, ICON)
	# only wqhd: the plugin makes hd and fhd copies when it runs (plugin/imageload.py)
	for name, s in (("wqhd", 2.0),):
		outdir = os.path.join(PLUGIN, "images", name, "billiards")
		os.makedirs(outdir, exist_ok=True)
		for key, img in pics.items():
			save(img, s, os.path.join(outdir, key + ".png"))
	print("billiards graphics written")


if __name__ == "__main__":
	main()
