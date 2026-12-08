#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the sliding puzzle tiles (needs Pillow): numbered tiles and two
# original pictures cut into tiles, for every board size.
# Usage: python3 tools/make_slide.py
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
sys.path.insert(0, PLUGIN)
import slide_engine as se  # noqa: E402

SS = 3
GAP = 6
TILE = {3: 190, 4: 142, 5: 112}          # plugin/slide.py uses the same numbers
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
PICTURES = ("lake", "balloons")


def inner(n):
	return n * TILE[n] + (n - 1) * GAP


def grad(d, w, h, top, bottom, y0=0, y1=None):
	y1 = h if y1 is None else y1
	for y in range(int(y0), int(y1)):
		t = (y - y0) / float(max(1, y1 - y0 - 1))
		d.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))


def lake(S):
	img = Image.new("RGB", (S, S))
	d = ImageDraw.Draw(img)
	k = S / 600.0
	grad(d, S, S, (250, 190, 120), (120, 170, 220), 0, 330 * k)
	d.ellipse([400 * k, 120 * k, 490 * k, 210 * k], fill=(255, 236, 170))
	d.polygon([(0, 330 * k), (120 * k, 150 * k), (230 * k, 330 * k)], fill=(110, 100, 140))
	d.polygon([(150 * k, 330 * k), (320 * k, 90 * k), (500 * k, 330 * k)], fill=(90, 84, 128))
	d.polygon([(280 * k, 110 * k), (320 * k, 90 * k), (360 * k, 112 * k), (335 * k, 120 * k), (320 * k, 108 * k), (300 * k, 122 * k)], fill=(245, 245, 255))
	d.polygon([(380 * k, 330 * k), (520 * k, 170 * k), (600 * k, 260 * k), (600 * k, 330 * k)], fill=(100, 92, 136))
	grad(d, S, S, (70, 120, 170), (30, 60, 100), 330 * k, 600 * k)
	for i in range(14):
		y = (350 + i * 17) * k
		d.line([(40 * k + i * 13 * k, y), (200 * k + i * 21 * k, y)], fill=(110, 160, 210), width=max(1, int(2 * k)))
	d.ellipse([380 * k, 360 * k, 510 * k, 400 * k], fill=(240, 200, 140))
	# shore with trees and a cabin
	d.polygon([(0, 470 * k), (180 * k, 440 * k), (300 * k, 470 * k), (300 * k, 600 * k), (0, 600 * k)], fill=(70, 120, 60))
	d.polygon([(380 * k, 600 * k), (450 * k, 520 * k), (600 * k, 500 * k), (600 * k, 600 * k)], fill=(60, 110, 55))
	rng = random.Random(4)
	for x in (30, 70, 115, 230, 470, 520, 570):
		h = rng.uniform(90, 140)
		base = 470 if x < 300 else 520
		d.rectangle([(x - 4) * k, (base - 20) * k, (x + 4) * k, base * k], fill=(90, 60, 40))
		d.polygon([(x * k, (base - h) * k), ((x + 26) * k, (base - 14) * k), ((x - 26) * k, (base - 14) * k)], fill=(30, 80, 50))
	d.rectangle([140 * k, 400 * k, 200 * k, 450 * k], fill=(170, 70, 50))
	d.polygon([(130 * k, 402 * k), (170 * k, 370 * k), (210 * k, 402 * k)], fill=(80, 50, 40))
	d.rectangle([164 * k, 422 * k, 178 * k, 450 * k], fill=(240, 220, 160))
	return img


def balloons(S):
	img = Image.new("RGB", (S, S))
	d = ImageDraw.Draw(img)
	k = S / 600.0
	grad(d, S, S, (70, 140, 220), (190, 225, 250))
	for cx, cy, r in ((120, 100, 40), (180, 90, 50), (240, 105, 36), (470, 200, 40), (520, 190, 50)):
		d.ellipse([(cx - r) * k, (cy - r * 0.6) * k, (cx + r) * k, (cy + r * 0.6) * k], fill=(250, 252, 255))
	d.polygon([(0, 480 * k), (150 * k, 420 * k), (320 * k, 470 * k), (480 * k, 410 * k), (600 * k, 450 * k), (600 * k, 600 * k), (0, 600 * k)], fill=(120, 180, 100))
	d.polygon([(0, 540 * k), (200 * k, 500 * k), (420 * k, 540 * k), (600 * k, 510 * k), (600 * k, 600 * k), (0, 600 * k)], fill=(80, 150, 70))
	# a village on the hills
	for x, y, c in ((60, 500, (230, 120, 90)), (110, 492, (240, 220, 160)), (360, 520, (200, 90, 80)), (520, 470, (240, 200, 120))):
		d.rectangle([x * k, y * k, (x + 36) * k, (y + 28) * k], fill=c)
		d.polygon([((x - 4) * k, y * k), ((x + 18) * k, (y - 18) * k), ((x + 40) * k, y * k)], fill=(150, 60, 50))
		d.rectangle([(x + 14) * k, (y + 12) * k, (x + 22) * k, (y + 28) * k], fill=(100, 70, 50))
	for x, y in ((20, 520), (170, 515), (250, 545), (430, 530), (580, 495), (470, 560)):
		d.rectangle([(x - 3) * k, y * k, (x + 3) * k, (y + 16) * k], fill=(90, 60, 40))
		d.ellipse([(x - 16) * k, (y - 26) * k, (x + 16) * k, (y + 4) * k], fill=(40, 110, 50))
	d.line([(0, 575 * k), (180 * k, 560 * k), (330 * k, 585 * k), (600 * k, 560 * k)], fill=(220, 200, 150), width=int(8 * k))
	for cx, cy, r, cols in ((170, 260, 70, ((220, 50, 50), (255, 210, 60))), (390, 150, 55, ((50, 110, 210), (250, 250, 250))),
			(470, 340, 45, ((40, 160, 90), (250, 170, 40))), (300, 400, 30, ((150, 70, 180), (250, 230, 120)))):
		pts = []
		for i in range(0, 361, 6):
			a = math.radians(i)
			x, y = cx + math.sin(a) * r, cy - math.cos(a) * r
			if math.cos(a) < 0:
				t = -math.cos(a)
				x, y = cx + math.sin(a) * r * (1 - 0.62 * t ** 1.6), cy + t * (r * 1.2)
			pts.append((x * k, y * k))
		d.polygon(pts, fill=cols[0])
		for off in (-0.45, 0.2):
			strip = []
			for i in range(0, 181, 6):
				a = math.radians(i - 90)
				t = math.sin(a)
				y = cy + t * r if t < 0 else cy + t * r * 1.2
				w = math.cos(a) * (1 - (0.62 * t ** 1.6 if t > 0 else 0))
				strip.append(((cx + (off - 0.12) * r * w) * k, y * k))
			for i in range(180, -1, -6):
				a = math.radians(i - 90)
				t = math.sin(a)
				y = cy + t * r if t < 0 else cy + t * r * 1.2
				w = math.cos(a) * (1 - (0.62 * t ** 1.6 if t > 0 else 0))
				strip.append(((cx + (off + 0.12) * r * w) * k, y * k))
			d.polygon(strip, fill=cols[1])
		by = cy + r * 1.2
		d.line([((cx - r * 0.3) * k, by * k), ((cx - r * 0.18) * k, (by + r * 0.35) * k)], fill=(80, 60, 40), width=max(1, int(1.5 * k)))
		d.line([((cx + r * 0.3) * k, by * k), ((cx + r * 0.18) * k, (by + r * 0.35) * k)], fill=(80, 60, 40), width=max(1, int(1.5 * k)))
		d.rectangle([(cx - r * 0.2) * k, (by + r * 0.35) * k, (cx + r * 0.2) * k, (by + r * 0.6) * k], fill=(160, 110, 60))
	return img


def number_tile(n, t):
	T = TILE[n]
	img = Image.new("RGBA", (T * SS, T * SS), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.rounded_rectangle([0, 0, T * SS - 1, T * SS - 1], radius=10 * SS, fill=(40, 90, 160))
	d.rounded_rectangle([3 * SS, 3 * SS, (T - 3) * SS, (T - 6) * SS], radius=8 * SS, fill=(70, 130, 210))
	f = ImageFont.truetype(FONT, int(T * 0.42 * SS))
	s = str(t)
	box = d.textbbox((0, 0), s, font=f)
	d.text(((T * SS - (box[2] - box[0])) / 2 - box[0], (T * SS - (box[3] - box[1])) / 2 - box[1] - 2 * SS), s, font=f, fill=(255, 255, 255))
	return img


def picture_tile(pic, n, t):
	T = TILE[n]
	row, col = (t - 1) // n, (t - 1) % n
	x, y = col * (T + GAP), row * (T + GAP)
	img = pic.crop((x * SS, y * SS, (x + T) * SS, (y + T) * SS)).convert("RGBA")
	mask = Image.new("L", img.size, 0)
	ImageDraw.Draw(mask).rounded_rectangle([0, 0, T * SS - 1, T * SS - 1], radius=8 * SS, fill=255)
	img.putalpha(mask)
	d = ImageDraw.Draw(img)
	# a small number in the corner helps
	r = max(10, T * 0.12)
	d.ellipse([4 * SS, 4 * SS, (4 + 2 * r) * SS, (4 + 2 * r) * SS], fill=(0, 0, 0, 120))
	f = ImageFont.truetype(FONT, int(r * 1.1 * SS))
	s = str(t)
	box = d.textbbox((0, 0), s, font=f)
	d.text(((4 + r) * SS - (box[2] - box[0]) / 2 - box[0], (4 + r) * SS - (box[3] - box[1]) / 2 - box[1]), s, font=f, fill=(255, 255, 255))
	return img


def save(img, size, s, path):
	img.resize((int(round(size * s)), int(round(size * s))), Image.BOX).save(path, optimize=True)


def main():
	outdir = os.path.join(PLUGIN, "images", "wqhd", "slide")
	os.makedirs(outdir, exist_ok=True)
	s = 2.0                  # only wqhd: plugin/imageload.py makes the others
	for n in se.SIZES:
		T = TILE[n]
		for t in range(1, n * n):
			save(number_tile(n, t), T, s, os.path.join(outdir, "n%d_%d.png" % (n, t)))
		for name, maker in (("lake", lake), ("balloons", balloons)):
			pic = maker(inner(n) * SS)
			for t in range(1, n * n):
				save(picture_tile(pic, n, t), T, s, os.path.join(outdir, "%s%d_%d.png" % (name, n, t)))
			# the whole picture, small, to show what it should look like
			pic.resize((200 * SS, 200 * SS), Image.BOX).resize((int(200 * s), int(200 * s)), Image.BOX).save(os.path.join(outdir, "%s_small.png" % name), optimize=True)
	print("sliding puzzle graphics written")


if __name__ == "__main__":
	main()
