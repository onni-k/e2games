#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the Balloon Flight graphics (needs Pillow).  Original drawings.
# Usage: python3 tools/make_balloon.py
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
sys.path.insert(0, PLUGIN)
import balloon_engine as be  # noqa: E402

SS = 4
FW, FH = be.FIELD_W, be.FIELD_H


class Pic(object):
	"""A picture drawn at SS times its size, in picture pixels."""

	def __init__(self, w, h, fill=(0, 0, 0, 0)):
		self.w, self.h = w, h
		self.img = Image.new("RGBA", (int(w * SS), int(h * SS)), fill)
		self.d = ImageDraw.Draw(self.img)

	def p(self, pts):
		return [(x * SS, y * SS) for x, y in pts]

	def poly(self, pts, fill, outline=None, width=1):
		self.d.polygon(self.p(pts), fill=fill)
		if outline:
			self.d.line(self.p(list(pts) + [pts[0]]), fill=outline, width=int(width * SS), joint="curve")

	def rect(self, x0, y0, x1, y1, fill, outline=None, width=1, radius=0):
		box = [x0 * SS, y0 * SS, x1 * SS, y1 * SS]
		if radius:
			self.d.rounded_rectangle(box, radius=radius * SS, fill=fill, outline=outline, width=int(width * SS) if outline else 0)
		else:
			self.d.rectangle(box, fill=fill, outline=outline, width=int(width * SS) if outline else 0)

	def ellipse(self, x0, y0, x1, y1, fill, outline=None, width=1):
		self.d.ellipse([x0 * SS, y0 * SS, x1 * SS, y1 * SS], fill=fill, outline=outline, width=int(width * SS) if outline else 0)

	def circle(self, cx, cy, r, fill, outline=None, width=1):
		self.ellipse(cx - r, cy - r, cx + r, cy + r, fill, outline, width)

	def line(self, pts, fill, width=1):
		self.d.line(self.p(pts), fill=fill, width=max(1, int(width * SS)), joint="curve")

	def gradient(self, top, bottom, y0=0, y1=None):
		y1 = self.h if y1 is None else y1
		for y in range(int(y0 * SS), int(y1 * SS)):
			t = (y - y0 * SS) / float(max(1, (y1 - y0) * SS - 1))
			c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
			self.d.line([(0, y), (self.img.size[0], y)], fill=c + (255,))


def mix(a, b, t):
	return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---- backgrounds ---------------------------------------------------------------
def hills(p, base, color, amp, waves, seed):
	rng = random.Random(seed)
	ph = [rng.uniform(0, 6.28) for i in range(3)]
	pts = [(0, FH)]
	for x in range(0, FW + 10, 10):
		y = base - amp * (0.6 * math.sin(x / waves + ph[0]) + 0.3 * math.sin(x / (waves * 0.43) + ph[1]) + 0.1 * math.sin(x / (waves * 0.17) + ph[2]))
		pts.append((x, y))
	pts.append((FW, FH))
	p.poly(pts, color)


def bg_day():
	p = Pic(FW, FH)
	p.gradient((92, 162, 230), (200, 228, 248))
	sun = Pic(FW, FH)
	sun.circle(720, 110, 70, (255, 250, 210, 90))
	sun.circle(720, 110, 46, (255, 244, 170, 255))
	p.img.alpha_composite(sun.img.filter(ImageFilter.GaussianBlur(SS * 2)))
	hills(p, 470, (150, 196, 170), 40, 90, 1)
	hills(p, 530, (110, 170, 110), 30, 60, 2)
	return p


def bg_dusk():
	p = Pic(FW, FH)
	p.gradient((48, 40, 96), (250, 150, 90), 0, 470)
	p.gradient((250, 150, 90), (250, 190, 120), 470, FH)
	sun = Pic(FW, FH)
	sun.circle(600, 440, 90, (255, 170, 90, 110))
	sun.circle(600, 440, 56, (255, 214, 120, 255))
	p.img.alpha_composite(sun.img.filter(ImageFilter.GaussianBlur(SS * 3)))
	rng = random.Random(5)
	for i in range(40):
		x, y = rng.uniform(0, FW), rng.uniform(10, 200)
		p.circle(x, y, rng.uniform(0.8, 1.6), (255, 240, 220, 200))
	hills(p, 480, (120, 70, 100), 40, 90, 3)
	hills(p, 535, (70, 45, 75), 30, 60, 4)
	return p


def bg_cave():
	p = Pic(FW, FH)
	p.gradient((30, 26, 36), (50, 40, 46))
	rng = random.Random(7)
	soft = Pic(FW, FH)
	soft.img = p.img.copy()
	soft.d = ImageDraw.Draw(soft.img)
	for i in range(26):
		x, y = rng.uniform(-50, FW), rng.uniform(40, FH - 60)
		w, h = rng.uniform(80, 220), rng.uniform(50, 160)
		c = mix((38, 32, 42), (64, 52, 56), rng.random())
		soft.ellipse(x, y, x + w, y + h, c + (255,))
	p.img = soft.img.filter(ImageFilter.GaussianBlur(SS * 8))
	p.d = ImageDraw.Draw(p.img)
	for i in range(9):
		x, y = rng.uniform(20, FW - 20), rng.uniform(120, FH - 120)
		col = rng.choice(((90, 200, 230), (160, 110, 230), (90, 220, 160)))
		glow = Pic(FW, FH)
		glow.circle(x, y - 8, 14, col + (60,))
		p.img.alpha_composite(glow.img.filter(ImageFilter.GaussianBlur(SS * 4)))
		p.d = ImageDraw.Draw(p.img)
		for k in range(3):
			a = rng.uniform(-0.6, 0.6) - math.pi / 2
			L = rng.uniform(10, 20)
			p.poly([(x - 3, y), (x + math.cos(a) * L, y + math.sin(a) * L), (x + 3, y)], mix(col, (255, 255, 255), 0.2))
	return p


def bg_hall():
	p = Pic(FW, FH)
	p.gradient((70, 82, 98), (110, 116, 124))
	# big windows high on the wall
	for x in range(40, FW, 180):
		p.rect(x, 110, x + 120, 300, (170, 200, 225), (60, 70, 82), 3)
		for k in range(1, 3):
			p.line([(x + 40 * k, 110), (x + 40 * k, 300)], (60, 70, 82), 2)
		p.line([(x, 205), (x + 120, 205)], (60, 70, 82), 2)
	# steel pillars
	for x in range(150, FW, 180):
		p.rect(x, 0, x + 20, FH, (78, 86, 96))
		p.rect(x + 3, 0, x + 7, FH, (110, 118, 128))
	# far shelves
	for x in range(10, FW, 180):
		p.rect(x, 400, x + 120, 590, (84, 88, 96))
		for y in (440, 490, 540):
			p.rect(x, y, x + 120, y + 5, (120, 90, 60))
			p.rect(x + 10, y - 28, x + 50, y, (150, 120, 80))
			p.rect(x + 66, y - 22, x + 110, y, (130, 104, 70))
	return p


# ---- ground and ceiling strips (repeat every STRIP_PERIOD) -----------------------
SW = FW + be.STRIP_PERIOD
SH = be.STRIP_H
PER = be.STRIP_PERIOD


def periodic_edge(seed, amp, base, step=8):
	rng = random.Random(seed)
	pts = [base + rng.uniform(-amp, amp) for i in range(PER // step)]
	return [(x, pts[(x // step) % len(pts)]) for x in range(0, SW + step, step)]


def ground():
	p = Pic(SW, SH)
	p.rect(0, 12, SW, SH, (120, 84, 50))
	rng = random.Random(3)
	stones = [(rng.uniform(0, PER), rng.uniform(30, 74), rng.uniform(3, 7)) for i in range(7)]
	for k in range(0, SW, PER):
		for x, y, r in stones:
			p.ellipse(k + x - r, y - r * 0.7, k + x + r, y + r * 0.7, (150, 110, 70))
	p.rect(0, 10, SW, 26, (84, 160, 70))
	tufts = [(rng.uniform(0, PER), rng.uniform(4, 9)) for i in range(14)]
	for k in range(0, SW, PER):
		for x, h in tufts:
			p.poly([(k + x - 3, 12), (k + x, 12 - h), (k + x + 3, 12)], (100, 180, 80))
	return p


def cave_top():
	p = Pic(SW, SH)
	edge = periodic_edge(11, 6, 66)
	p.poly([(0, 0)] + edge + [(SW, 0)], (82, 68, 72))
	edge2 = [(x, y - 10) for x, y in edge]
	p.poly([(0, 0)] + edge2 + [(SW, 0)], (104, 88, 90))
	return p


def cave_floor():
	p = Pic(SW, SH)
	edge = periodic_edge(12, 5, 12)
	p.poly([(0, SH)] + edge + [(SW, SH)], (100, 84, 86))
	edge2 = [(x, y + 8) for x, y in edge]
	p.poly([(0, SH)] + edge2 + [(SW, SH)], (82, 68, 72))
	return p


def hall_top():
	p = Pic(SW, SH)
	p.rect(0, 0, SW, 52, (60, 64, 72))
	p.rect(0, 52, SW, 60, (200, 160, 40))
	p.rect(0, 60, SW, 66, (90, 94, 104))
	for k in range(0, SW, PER):
		# truss under the roof
		p.line([(k, 60), (k + PER / 2.0, 20), (k + PER, 60)], (120, 126, 136), 4)
		p.circle(k + PER / 2.0, 30, 6, (250, 240, 190))
	return p


def hall_floor():
	p = Pic(SW, SH)
	p.rect(0, 10, SW, SH, (120, 122, 126))
	p.rect(0, 10, SW, 16, (150, 152, 156))
	for k in range(0, SW, PER):
		for i in range(4):
			x = k + i * 30
			p.poly([(x, 22), (x + 15, 22), (x + 30, 34), (x + 15, 34)], (220, 180, 40))
		p.line([(k + 60, 40), (k + 60, SH)], (100, 102, 106), 2)
	return p


# ---- the balloon -----------------------------------------------------------------
def envelope(p, colors):
	cx, cy, r = 40, 38, 36
	# a teardrop: circle on top, narrowing to the mouth
	outline = []
	for i in range(0, 361, 6):
		a = math.radians(i)
		x = cx + math.sin(a) * r
		y = cy - math.cos(a) * r
		if math.cos(a) < 0:
			# lower half: pinch towards the mouth
			t = -math.cos(a)
			x = cx + math.sin(a) * r * (1 - 0.62 * t ** 1.6)
			y = cy + t * (r + 8)
		outline.append((x, y))
	p.poly(outline, colors[0])
	# stripes (gores)
	for k, off in enumerate((-0.62, -0.2, 0.2, 0.62)):
		if k % 2:
			continue
		pts = []
		for i in range(0, 181, 6):
			a = math.radians(i - 90)
			t = math.sin(a)
			y = cy + t * r if t < 0 else cy + t * (r + 8)
			w = math.cos(a) * (1 - (0.62 * t ** 1.6 if t > 0 else 0))
			pts.append((cx + (off - 0.18) * r * w, y))
		for i in range(180, -1, -6):
			a = math.radians(i - 90)
			t = math.sin(a)
			y = cy + t * r if t < 0 else cy + t * (r + 8)
			w = math.cos(a) * (1 - (0.62 * t ** 1.6 if t > 0 else 0))
			pts.append((cx + (off + 0.18) * r * w, y))
		p.poly(pts, colors[1])
	p.line(outline + [outline[0]], (90, 30, 30), 1.2)
	p.ellipse(cx - 20, cy - 28, cx - 6, cy - 8, (255, 160, 150))


def basket(p):
	p.line([(27, 80), (30, 94)], (70, 50, 30), 1.2)
	p.line([(53, 80), (50, 94)], (70, 50, 30), 1.2)
	p.line([(36, 82), (36, 94)], (70, 50, 30), 1)
	p.line([(44, 82), (44, 94)], (70, 50, 30), 1)
	p.rect(28, 94, 52, 110, (170, 120, 60), (100, 66, 30), 1.2, radius=2)
	for y in (99, 104):
		p.line([(29, y), (51, y)], (130, 90, 44), 1)


def balloon(burn):
	p = Pic(be.BALLOON_W, be.BALLOON_H)
	envelope(p, ((220, 50, 50), (255, 210, 60)))
	if burn:
		p.poly([(34, 92), (40, 66), (46, 92)], (255, 150, 30))
		p.poly([(37, 92), (40, 76), (43, 92)], (255, 240, 150))
	else:
		p.rect(37, 88, 43, 93, (60, 60, 60))
	basket(p)
	return p


def balloon_pop():
	p = Pic(be.BALLOON_W, be.BALLOON_H)
	rng = random.Random(9)
	pts = []
	for i in range(14):
		a = 2 * math.pi * i / 14
		r = rng.uniform(14, 26)
		pts.append((40 + math.cos(a) * r * 1.3, 66 + math.sin(a) * r * 0.7))
	p.poly(pts, (200, 50, 50), (90, 30, 30), 1.2)
	p.poly([(28, 62), (40, 54), (50, 64), (38, 70)], (240, 200, 60))
	for x, y in ((14, 40), (64, 36), (40, 26)):
		p.line([(x - 5, y), (x + 5, y)], (255, 255, 255), 2)
		p.line([(x, y - 5), (x, y + 5)], (255, 255, 255), 2)
	basket(p)
	return p


# ---- coins -----------------------------------------------------------------------
def coin(frame):
	p = Pic(be.COIN, be.COIN)
	w = (1.0, 0.65, 0.18, 0.65)[frame]
	c = be.COIN / 2.0
	r = c - 1.5
	p.ellipse(c - r * w, c - r, c + r * w, c + r, (240, 180, 30), (160, 100, 10), 1.4)
	if w > 0.3:
		p.ellipse(c - r * w * 0.62, c - r * 0.62, c + r * w * 0.62, c + r * 0.62, (255, 214, 70))
		p.line([(c, c - r * 0.4), (c, c + r * 0.4)], (190, 130, 20), 2.2 * w)
	p.ellipse(c - r * w * 0.6, c - r * 0.75, c - r * w * 0.1, c - r * 0.4, (255, 250, 210))
	return p


# ---- countryside -----------------------------------------------------------------
def tree_s():
	p = Pic(70, 110)
	p.rect(29, 62, 41, 110, (110, 74, 40))
	p.circle(35, 42, 30, (54, 130, 60))
	p.circle(24, 50, 16, (64, 146, 66))
	p.circle(46, 30, 14, (80, 164, 80))
	return p


def tree_b():
	p = Pic(100, 170)
	p.rect(42, 110, 58, 170, (100, 66, 36))
	p.poly([(50, 2), (92, 128), (8, 128)], (40, 110, 60))
	p.poly([(50, 2), (78, 70), (22, 70)], (54, 132, 72))
	p.poly([(50, 40), (86, 110), (14, 110)], (46, 120, 64))
	return p


def house():
	p = Pic(130, 120)
	p.rect(10, 50, 120, 120, (230, 214, 180), (120, 100, 80), 1.5)
	p.poly([(2, 54), (65, 10), (128, 54)], (180, 60, 50), (110, 40, 34), 1.5)
	p.rect(90, 16, 104, 40, (140, 70, 60))
	p.rect(54, 80, 76, 120, (130, 84, 50))
	for x in (22, 90):
		p.rect(x, 66, x + 22, 88, (150, 200, 230), (120, 100, 80), 1.5)
	return p


def tower():
	p = Pic(66, 280)
	p.rect(8, 46, 58, 280, (200, 196, 186), (130, 126, 118), 1.5)
	p.poly([(33, 2), (58, 50), (8, 50)], (70, 90, 110))
	p.line([(33, 2), (33, -8)], (60, 60, 60), 2)
	for y in (80, 150, 220):
		p.rect(24, y, 42, y + 30, (60, 60, 70), radius=8)
	p.circle(33, 64, 9, (240, 236, 220), (90, 90, 90), 1.5)
	return p


def bird(frame):
	p = Pic(52, 32)
	p.ellipse(14, 12, 38, 24, (60, 60, 70))
	p.circle(40, 15, 6, (60, 60, 70))
	p.poly([(45, 14), (52, 16), (45, 18)], (240, 170, 40))
	p.circle(41, 13, 1.3, (255, 255, 255))
	if frame == 0:
		p.poly([(18, 16), (26, 0), (32, 16)], (80, 80, 92))
	else:
		p.poly([(18, 18), (26, 32), (32, 18)], (80, 80, 92))
	p.poly([(16, 16), (4, 12), (6, 20)], (60, 60, 70))
	return p


def storm():
	p = Pic(200, 100)
	soft = Pic(200, 100)
	for x, y, r in ((50, 50, 34), (95, 38, 40), (145, 50, 34), (75, 62, 30), (125, 64, 30), (30, 62, 22), (172, 62, 22)):
		soft.circle(x, y, r, (80, 84, 100, 255))
	p.img.alpha_composite(soft.img.filter(ImageFilter.GaussianBlur(SS)))
	p.poly([(100, 70), (86, 88), (98, 88), (88, 100), (112, 82), (100, 82), (110, 70)], (255, 230, 90))
	return p


def cloud(w, h):
	p = Pic(w, h)
	soft = Pic(w, h)
	n = 5
	for i in range(n):
		x = w * (0.18 + 0.64 * i / (n - 1))
		r = h * (0.32 if i in (0, n - 1) else 0.42)
		soft.circle(x, h * 0.58, r, (255, 255, 255, 230))
	soft.ellipse(w * 0.1, h * 0.5, w * 0.9, h * 0.92, (255, 255, 255, 230))
	p.img.alpha_composite(soft.img.filter(ImageFilter.GaussianBlur(SS * 1.5)))
	return p


# ---- cave --------------------------------------------------------------------------
def stalactite(down):
	w, h = be.SIZES["stal_d"]
	p = Pic(w, h)
	rng = random.Random(21)
	pts = [(0, 0)]
	n = 10
	for i in range(1, n):
		t = i / float(n)
		half = (1 - t) * w / 2.0
		pts.append((w / 2.0 - half + rng.uniform(-3, 3), t * h))
	pts.append((w / 2.0, h))
	for i in range(n - 1, 0, -1):
		t = i / float(n)
		half = (1 - t) * w / 2.0
		pts.append((w / 2.0 + half + rng.uniform(-3, 3), t * h))
	pts.append((w, 0))
	p.poly(pts, (110, 92, 96), (60, 48, 54), 1.5)
	p.poly([(w * 0.42, 0), (w * 0.5, h * 0.9), (w * 0.47, 0)], (150, 130, 132))
	if not down:
		p.img = p.img.transpose(Image.FLIP_TOP_BOTTOM)
	return p


def bat(frame):
	p = Pic(56, 32)
	p.ellipse(22, 10, 34, 26, (110, 90, 130))
	p.poly([(24, 12), (25, 6), (28, 11)], (110, 90, 130))
	p.poly([(32, 12), (31, 6), (28, 11)], (110, 90, 130))
	p.circle(25.5, 15, 1.4, (255, 80, 80))
	p.circle(30.5, 15, 1.4, (255, 80, 80))
	if frame == 0:
		p.poly([(23, 16), (2, 4), (6, 14), (12, 12), (14, 20)], (140, 118, 160))
		p.poly([(33, 16), (54, 4), (50, 14), (44, 12), (42, 20)], (140, 118, 160))
	else:
		p.poly([(23, 16), (4, 28), (10, 20), (16, 24)], (140, 118, 160))
		p.poly([(33, 16), (52, 28), (46, 20), (40, 24)], (140, 118, 160))
	return p


# ---- hall ----------------------------------------------------------------------------
def crate_box(p, x, y, w, h):
	p.rect(x, y, x + w, y + h, (190, 140, 80), (110, 74, 36), 2)
	p.rect(x + 5, y + 5, x + w - 5, y + h - 5, None, (140, 96, 50), 1.5)
	p.line([(x + 6, y + 6), (x + w - 6, y + h - 6)], (140, 96, 50), 3)


def crates(n):
	w, h = be.SIZES["crate%d" % n]
	p = Pic(w, h)
	for i in range(n):
		crate_box(p, 2, h - (i + 1) * 72 + 1, 72, 70)
	return p


def pipe():
	w, h = be.SIZES["pipe"]
	p = Pic(w, h)
	p.rect(8, 0, 42, h - 14, (120, 150, 170))
	p.rect(13, 0, 19, h - 14, (170, 196, 214))
	for y in range(40, h - 20, 80):
		p.rect(4, y, 46, y + 10, (90, 110, 128), radius=2)
	p.rect(2, h - 18, 48, h, (200, 70, 50), (120, 40, 30), 1.5, radius=3)
	return p


def hook():
	w, h = be.SIZES["hook"]
	p = Pic(w, h)
	p.rect(28, 0, 32, 450, (60, 60, 64))
	p.rect(22, 444, 38, 456, (230, 180, 40), radius=3)
	p.line([(30, 456), (30, 462)], (60, 60, 64), 3)
	p.line([(30, 462), (8, 470)], (60, 60, 64), 1.5)
	p.line([(30, 462), (52, 470)], (60, 60, 64), 1.5)
	crate_box(p, 4, 466, 52, 52)
	return p


def drone(frame):
	p = Pic(64, 32)
	p.rect(20, 12, 44, 24, (60, 64, 72), radius=4)
	p.circle(32, 18, 3, (90, 220, 120) if frame else (240, 80, 60))
	p.line([(8, 12), (56, 12)], (60, 64, 72), 2.5)
	for x in (8, 56):
		p.rect(x - 2, 8, x + 2, 13, (60, 64, 72))
		half = 9 if frame else 4
		p.ellipse(x - half, 5, x + half, 9, (150, 160, 170, 200))
	p.line([(24, 24), (20, 30)], (60, 64, 72), 1.5)
	p.line([(40, 24), (44, 30)], (60, 64, 72), 1.5)
	return p


def rack():
	w, h = be.SIZES["rack"]
	p = Pic(w, h)
	for x in (4, w - 10):
		p.rect(x, 0, x + 6, h, (60, 110, 180))
	rng = random.Random(4)
	for y in (8, 90, 172, h - 10):
		p.rect(4, y, w - 4, y + 8, (230, 130, 40))
		if y < h - 20:
			x = 12
			while x < w - 30:
				bw = rng.uniform(22, 36)
				bh = rng.uniform(30, 60)
				p.rect(x, y - bh, x + bw, y, (170, 130, 80), (110, 80, 40), 1)
				x += bw + 4
	return p


def finish():
	p = Pic(50, 260)
	p.rect(4, 0, 10, 260, (230, 230, 230), (120, 120, 120), 1)
	for i in range(4):
		for j in range(3):
			c = (30, 30, 30) if (i + j) % 2 else (250, 250, 250)
			p.rect(10 + i * 10, 4 + j * 10, 20 + i * 10, 14 + j * 10, c)
	return p


# ---- panel and icons ------------------------------------------------------------------
def panel():
	p = Pic(520, 240)
	p.rect(2, 2, 518, 238, (14, 20, 36, 225), (150, 190, 230), 2, radius=18)
	return p


def heart():
	p = Pic(26, 24)
	p.circle(8, 8, 6.5, (240, 70, 80))
	p.circle(18, 8, 6.5, (240, 70, 80))
	p.poly([(2, 10), (13, 22), (24, 10)], (240, 70, 80))
	return p


def save(pic, s, path):
	w, h = int(round(pic.w * s)), int(round(pic.h * s))
	img = pic.img.resize((w, h), Image.LANCZOS)
	if path.endswith("bg_cave.png") or "/bg_" in path:
		img = img.convert("RGB")
	img.save(path, optimize=True)


def main():
	pics = {
		"bg_day": bg_day(), "bg_dusk": bg_dusk(), "bg_cave": bg_cave(), "bg_hall": bg_hall(),
		"ground": ground(), "cave_top": cave_top(), "cave_floor": cave_floor(),
		"hall_top": hall_top(), "hall_floor": hall_floor(),
		"balloon": balloon(False), "balloon_burn": balloon(True), "balloon_pop": balloon_pop(),
		"tree_s": tree_s(), "tree_b": tree_b(), "house": house(), "tower": tower(),
		"bird0": bird(0), "bird1": bird(1), "storm": storm(),
		"cloud_a": cloud(*be.SIZES["cloud_a"]), "cloud_b": cloud(*be.SIZES["cloud_b"]),
		"stal_d": stalactite(True), "stal_u": stalactite(False), "bat0": bat(0), "bat1": bat(1),
		"crate1": crates(1), "crate2": crates(2), "crate3": crates(3), "pipe": pipe(), "hook": hook(),
		"drone0": drone(0), "drone1": drone(1), "rack": rack(), "finish": finish(),
		"panel": panel(), "heart": heart(),
	}
	for i in range(4):
		pics["coin%d" % i] = coin(i)
	for name, pic in pics.items():
		if name in be.SIZES:
			assert (pic.w, pic.h) == be.SIZES[name], name
	# only wqhd: the plugin makes hd and fhd copies when it runs (plugin/imageload.py)
	for res, s in (("wqhd", 2.0),):
		outdir = os.path.join(PLUGIN, "images", res, "balloon")
		os.makedirs(outdir, exist_ok=True)
		for key, pic in pics.items():
			save(pic, s, os.path.join(outdir, key + ".png"))
	print("balloon graphics written")


if __name__ == "__main__":
	main()
