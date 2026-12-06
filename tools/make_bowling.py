#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the bowling graphics (needs Pillow).
# Usage: python3 tools/make_bowling.py
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
sys.path.insert(0, PLUGIN)
import bowling_engine as be  # noqa: E402

SS = 4
SCALE = 240                   # pixels per metre on a 1280x720 screen (see plugin/bowling.py)
LANE_W = int(round(2 * be.LANE_HALF * SCALE))          # 256
GUT_W = int(round(be.GUTTER * SCALE))                  # 29
FULL_W = LANE_W + 2 * GUT_W
TILE_H = 340
APPROACH_H = 288
DECK_Y0, DECK_Y1 = be.HEAD_PIN - 0.4, be.PIT_END + 0.3
DECK_H = int(round((DECK_Y1 - DECK_Y0) * SCALE))
PIN_BOX = 92
BALL = 60
MINI_W, MINI_H = 50, 640


def q(x):
	return int(round(x * SS))


def wood(d, x0, y0, w, h, base, rng, boards=39):
	bw = w / float(boards)
	for i in range(boards):
		shade = rng.randint(-10, 10)
		color = tuple(max(0, min(255, c + shade)) for c in base)
		d.rectangle([q(x0 + i * bw), q(y0), q(x0 + (i + 1) * bw), q(y0 + h)], fill=color)
		d.line([(q(x0 + i * bw), q(y0)), (q(x0 + i * bw), q(y0 + h))], fill=tuple(c - 25 for c in base), width=q(0.4))


def gutters(d, h):
	for x0 in (0, GUT_W + LANE_W):
		d.rectangle([q(x0), 0, q(x0 + GUT_W), q(h)], fill=(60, 64, 72))
		d.rectangle([q(x0 + 4), 0, q(x0 + GUT_W - 4), q(h)], fill=(40, 43, 50))


def tile():
	img = Image.new("RGBA", (q(FULL_W), q(TILE_H)), (0, 0, 0, 255))
	d = ImageDraw.Draw(img)
	gutters(d, TILE_H)
	wood(d, GUT_W, 0, LANE_W, TILE_H, (214, 168, 110), random.Random(1))
	return img


def approach():
	img = Image.new("RGBA", (q(FULL_W), q(APPROACH_H)), (0, 0, 0, 255))
	d = ImageDraw.Draw(img)
	d.rectangle([0, 0, q(FULL_W), q(APPROACH_H)], fill=(70, 60, 52))
	wood(d, GUT_W, 0, LANE_W, APPROACH_H, (196, 152, 100), random.Random(2))
	d.rectangle([q(GUT_W), 0, q(GUT_W + LANE_W), q(4)], fill=(200, 30, 30))        # foul line
	for row, y in ((0, 48), (1, 150)):
		for i in range(5):
			x = GUT_W + LANE_W / 2.0 + (i - 2) * 5 * LANE_W / 39.0
			d.ellipse([q(x - 3), q(y - 3), q(x + 3), q(y + 3)], fill=(60, 40, 25))
	return img


def arrows():
	img = Image.new("RGBA", (q(LANE_W), q(60)), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	for i in range(7):
		x = LANE_W / 2.0 + (i - 3) * 5 * LANE_W / 39.0
		y = 34 - (3 - abs(i - 3)) * 8
		d.polygon([(q(x), q(y - 14)), (q(x - 5), q(y + 6)), (q(x + 5), q(y + 6))], fill=(70, 45, 25))
	return img


def deck():
	img = Image.new("RGBA", (q(FULL_W), q(DECK_H)), (0, 0, 0, 255))
	d = ImageDraw.Draw(img)
	gutters(d, DECK_H)
	wood(d, GUT_W, 0, LANE_W, DECK_H, (226, 186, 132), random.Random(3))

	def sy(wy):
		return (DECK_Y1 - wy) * SCALE

	# the pit and the back of the machine
	d.rectangle([0, 0, q(FULL_W), q(sy(be.DECK_END))], fill=(12, 12, 16))
	d.rectangle([0, 0, q(FULL_W), q(sy(be.PIT_END + 0.1))], fill=(30, 30, 46))
	for x, y in be.PIN_SPOTS:
		cx, cy = GUT_W + LANE_W / 2.0 + x * SCALE, sy(y)
		d.ellipse([q(cx - 9), q(cy - 9), q(cx + 9), q(cy + 9)], outline=(150, 110, 70), width=q(1.5))
	return img


def pin_standing():
	img = Image.new("RGBA", (q(PIN_BOX), q(PIN_BOX)), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	c = PIN_BOX / 2.0
	r = be.PIN_R * SCALE
	d.ellipse([q(c - r + 1), q(c - r + 3), q(c + r + 1), q(c + r + 3)], fill=(0, 0, 0, 90))
	d.ellipse([q(c - r), q(c - r), q(c + r), q(c + r)], fill=(235, 235, 235))
	d.ellipse([q(c - r * 0.72), q(c - r * 0.72), q(c + r * 0.72), q(c + r * 0.72)], fill=(250, 250, 250))
	d.ellipse([q(c - r * 0.55), q(c - r * 0.55), q(c + r * 0.55), q(c + r * 0.55)], outline=(210, 30, 40), width=q(2.2))
	d.ellipse([q(c - r * 0.25), q(c - r * 0.25), q(c + r * 0.25), q(c + r * 0.25)], fill=(255, 255, 255))
	return img


def pin_lying(angle):
	"""A pin on its side, seen from above, pointing at `angle` degrees."""
	k = q(PIN_BOX)
	img = Image.new("RGBA", (k, k), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	c = PIN_BOX / 2.0
	# drawn pointing right, then turned
	L = 0.38 * SCALE
	x0 = c - L / 2
	d.ellipse([q(x0), q(c - 13), q(x0 + 30), q(c + 13)], fill=(235, 235, 235))          # body
	d.rectangle([q(x0 + 15), q(c - 8), q(x0 + 58), q(c + 8)], fill=(235, 235, 235))       # neck
	d.ellipse([q(x0 + 52), q(c - 9), q(x0 + L), q(c + 9)], fill=(235, 235, 235))         # head
	d.rectangle([q(x0 + 40), q(c - 8), q(x0 + 44), q(c + 8)], fill=(210, 30, 40))
	d.rectangle([q(x0 + 47), q(c - 8), q(x0 + 50), q(c + 8)], fill=(210, 30, 40))
	return img.rotate(angle, resample=Image.BICUBIC)


def ball(frame):
	img = Image.new("RGBA", (q(BALL), q(BALL)), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	c = BALL / 2.0
	r = be.BALL_R * SCALE
	d.ellipse([q(c - r + 2), q(c - r + 4), q(c + r + 2), q(c + r + 4)], fill=(0, 0, 0, 100))
	d.ellipse([q(c - r), q(c - r), q(c + r), q(c + r)], fill=(30, 60, 160))
	rng = random.Random(5)
	for i in range(12):                        # marbled surface
		a, rr = rng.uniform(0, 2 * math.pi), rng.uniform(0, r * 0.8)
		x, y = c + math.cos(a) * rr, c + math.sin(a) * rr
		s = rng.uniform(3, 8)
		d.ellipse([q(x - s), q(y - s / 2), q(x + s), q(y + s / 2)], fill=(60, 100, 210))
	# finger holes travel round as the ball rolls
	t = frame / 4.0 * 2 * math.pi
	for dx, dy in ((-5, 0), (5, 0), (0, 9)):
		y = c + (dy - 4) * math.cos(t) + math.sin(t) * 10
		x = c + dx
		if abs(y - c) < r - 5 and math.cos(t) > -0.6:
			d.ellipse([q(x - 3), q(y - 3), q(x + 3), q(y + 3)], fill=(10, 15, 40))
	d.ellipse([q(c - r * 0.6), q(c - r * 0.7), q(c - r * 0.2), q(c - r * 0.35)], fill=(170, 200, 255, 160))
	return img


def dot(size, color):
	img = Image.new("RGBA", (q(size), q(size)), (0, 0, 0, 0))
	ImageDraw.Draw(img).ellipse([0, 0, q(size) - 1, q(size) - 1], fill=color)
	return img


def ring(size, color):
	img = Image.new("RGBA", (q(size), q(size)), (0, 0, 0, 0))
	ImageDraw.Draw(img).ellipse([q(1), q(1), q(size) - q(1), q(size) - q(1)], outline=color, width=q(2))
	return img


def mini_lane():
	img = Image.new("RGBA", (q(MINI_W), q(MINI_H)), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.rectangle([0, 0, q(MINI_W), q(MINI_H)], fill=(60, 64, 72))
	d.rectangle([q(6), 0, q(MINI_W - 6), q(MINI_H)], fill=(214, 168, 110))
	pit = MINI_H * (1 - be.DECK_END / be.PIT_END)
	d.rectangle([0, 0, q(MINI_W), q(pit)], fill=(20, 20, 26))
	return img


def power_frame():
	img = Image.new("RGBA", (q(30), q(300)), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	for i in range(300):
		t = i / 300.0
		color = (int(80 + 175 * (1 - t)), int(220 * t + 40), 40, 70)
		d.line([(0, q(i)), (q(30), q(i))], fill=color, width=SS)
	d.rectangle([0, 0, q(30) - 1, q(300) - 1], outline=(230, 230, 240), width=q(2))
	return img


def save(img, s, path):
	w, h = int(round(img.size[0] / SS * s)), int(round(img.size[1] / SS * s))
	img.resize((w, h), Image.LANCZOS).save(path, optimize=True)


def main():
	pics = {"tile": tile(), "approach": approach(), "arrows": arrows(), "deck": deck(),
		"pin": pin_standing(), "guide": dot(10, (255, 230, 90, 220)), "mini": mini_lane(),
		"mini_ball": dot(10, (40, 90, 230)), "mini_pin": dot(7, (255, 255, 255)),
		"diagram_up": dot(24, (245, 245, 245)), "diagram_down": ring(24, (90, 100, 130)), "power": power_frame()}
	for i in range(16):
		pics["lying%d" % i] = pin_lying(i * 22.5)
	for f in range(4):
		pics["ball%d" % f] = ball(f)
	# only wqhd: the plugin makes hd and fhd copies when it runs (plugin/imageload.py)
	for name, s in (("wqhd", 2.0),):
		outdir = os.path.join(PLUGIN, "images", name, "bowling")
		os.makedirs(outdir, exist_ok=True)
		for key, img in pics.items():
			save(img, s, os.path.join(outdir, key + ".png"))
	print("bowling graphics written")


if __name__ == "__main__":
	main()
