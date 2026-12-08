#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the minigolf graphics (needs Pillow): one picture per hole and the
# moving parts.  Original drawings.
# Usage: python3 tools/make_minigolf.py
import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
sys.path.insert(0, PLUGIN)
import minigolf_engine as mg  # noqa: E402

SS = 3
BALL = 18                     # ball picture (plugin/minigolf.py)
PANEL = (520, 200)
SCORE_PANEL = (860, 300)
POWER = (300, 26)


class Pic(object):
	def __init__(self, w, h, fill=(0, 0, 0, 0)):
		self.w, self.h = w, h
		self.img = Image.new("RGBA", (int(w * SS), int(h * SS)), fill)
		self.d = ImageDraw.Draw(self.img)

	def p(self, pts):
		return [(x * SS, y * SS) for x, y in pts]

	def poly(self, pts, fill):
		self.d.polygon(self.p(pts), fill=fill)

	def line(self, pts, fill, width):
		self.d.line(self.p(pts), fill=fill, width=max(1, int(width * SS)), joint="curve")

	def circle(self, cx, cy, r, fill, outline=None, width=1):
		self.d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=fill,
			outline=outline, width=int(width * SS) if outline else 0)

	def rect(self, x0, y0, x1, y1, fill, outline=None, width=1, radius=0):
		box = [x0 * SS, y0 * SS, x1 * SS, y1 * SS]
		w = int(width * SS) if outline else 0
		if radius:
			self.d.rounded_rectangle(box, radius=radius * SS, fill=fill, outline=outline, width=w)
		else:
			self.d.rectangle(box, fill=fill, outline=outline, width=w)


def mask_of(polys, w, h, holes=()):
	m = Image.new("L", (w * SS, h * SS), 0)
	d = ImageDraw.Draw(m)
	for pts in polys:
		d.polygon([(x * SS, y * SS) for x, y in pts], fill=255)
	for pts in holes:
		d.polygon([(x * SS, y * SS) for x, y in pts], fill=0)
	return m


def layer(w, h, color):
	return Image.new("RGBA", (w * SS, h * SS), color + (255,))


def fairway(w, h, seed):
	"""Grass with mowing stripes."""
	img = layer(w, h, (76, 168, 82))
	d = ImageDraw.Draw(img)
	for k in range(-h, w + h, 60):
		d.polygon([((k) * SS, 0), ((k + 30) * SS, 0), ((k + 30 - h * 0.4) * SS, h * SS), ((k - h * 0.4) * SS, h * SS)], fill=(84, 178, 90, 255))
	return img


def garden(seed):
	w, h = mg.W, mg.H
	img = layer(w, h, (40, 84, 52))
	d = ImageDraw.Draw(img)
	rng = random.Random(seed)
	for i in range(5):
		x, y = rng.uniform(0, w), rng.uniform(0, h)
		r = rng.uniform(10, 18)
		for j in range(4):
			bx, by = x + rng.uniform(-r, r), y + rng.uniform(-r * 0.5, r * 0.5)
			d.ellipse([(bx - r) * SS, (by - r) * SS, (bx + r) * SS, (by + r) * SS], fill=(32, 70, 42, 255))
		for j in range(4):
			bx, by = x + rng.uniform(-r, r) - 2, y + rng.uniform(-r * 0.5, r * 0.5) - 3
			d.ellipse([(bx - r * 0.7) * SS, (by - r * 0.7) * SS, (bx + r * 0.7) * SS, (by + r * 0.7) * SS], fill=(52, 104, 62, 255))
	for i in range(5):
		x, y = rng.uniform(0, w), rng.uniform(0, h)
		c = rng.choice(((240, 220, 90), (240, 120, 150), (250, 250, 250), (180, 140, 240)))
		for j in range(6):
			fx, fy = x + rng.uniform(-14, 14), y + rng.uniform(-10, 10)
			d.ellipse([(fx - 3) * SS, (fy - 3) * SS, (fx + 3) * SS, (fy + 3) * SS], fill=c + (255,))
			d.ellipse([(fx - 1) * SS, (fy - 1) * SS, (fx + 1) * SS, (fy + 1) * SS], fill=(250, 200, 60, 255))
	return img


def chevrons(pts, vec, w, h):
	"""Arrows showing which way the slope runs."""
	img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	vx, vy = vec
	L = math.hypot(vx, vy)
	ux, uy = vx / L, vy / L
	px, py = -uy, ux
	xs = [p[0] for p in pts]
	ys = [p[1] for p in pts]
	for cx in range(int(min(xs)), int(max(xs)) + 1, 36):
		for cy in range(int(min(ys)), int(max(ys)) + 1, 36):
			x, y = cx + 18, cy + 18
			a = (x - ux * 7 + px * 9, y - uy * 7 + py * 9)
			b = (x + ux * 5, y + uy * 5)
			c = (x - ux * 7 - px * 9, y - uy * 7 - py * 9)
			d.line([(a[0] * SS, a[1] * SS), (b[0] * SS, b[1] * SS), (c[0] * SS, c[1] * SS)], fill=(255, 255, 255, 150), width=int(3.5 * SS), joint="curve")
	return img


def hole_picture(n):
	course = mg.Course(n)
	spec = course.spec
	w, h = mg.W, mg.H
	img = garden(100 + n)
	# shadow of the course
	shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
	sd = ImageDraw.Draw(shadow)
	sd.polygon([((x + 5) * SS, (y + 7) * SS) for x, y in course.outline], fill=(0, 0, 0, 110))
	img.alpha_composite(shadow)
	img.paste(fairway(w, h, n), (0, 0), mask_of([course.outline], w, h))
	# slopes
	area = mask_of([course.outline], w, h)
	for pts, vec in course.slopes:
		m = ImageChops.multiply(mask_of([pts], w, h), area)
		tint = Image.new("RGBA", img.size, (0, 0, 0, 0))
		tint.paste(Image.new("RGBA", img.size, (20, 70, 30, 50)), (0, 0), m)
		img.alpha_composite(tint)
		arrows = chevrons(pts, vec, w, h)
		clip = Image.new("RGBA", img.size, (0, 0, 0, 0))
		clip.paste(arrows, (0, 0), Image.composite(arrows.split()[3], Image.new("L", img.size, 0), m))
		img.alpha_composite(clip)
	# sand
	if course.sand:
		sand = layer(w, h, (226, 200, 140))
		sdd = ImageDraw.Draw(sand)
		rng = random.Random(n)
		for i in range(300):
			x, y = rng.uniform(0, w), rng.uniform(0, h)
			sdd.ellipse([(x - 1.5) * SS, (y - 1.5) * SS, (x + 1.5) * SS, (y + 1.5) * SS], fill=(206, 178, 120, 255))
		img.paste(sand, (0, 0), mask_of(course.sand, w, h, course.fairway))
	# water
	if course.water:
		water = layer(w, h, (50, 120, 200))
		wd = ImageDraw.Draw(water)
		rng = random.Random(n + 50)
		for i in range(140):
			x, y = rng.uniform(0, w), rng.uniform(0, h)
			wd.arc([(x - 8) * SS, (y - 3) * SS, (x + 8) * SS, (y + 3) * SS], 200, 340, fill=(140, 190, 240, 255), width=int(1.5 * SS))
		m = mask_of(course.water, w, h)
		img.paste(water, (0, 0), m)
		edge = Image.new("RGBA", img.size, (0, 0, 0, 0))
		ed = ImageDraw.Draw(edge)
		for pts in course.water:
			ed.line([(x * SS, y * SS) for x, y in pts + [pts[0]]], fill=(200, 230, 250, 255), width=int(3 * SS), joint="curve")
		clip = Image.new("RGBA", img.size, (0, 0, 0, 0))
		clip.paste(edge, (0, 0), Image.composite(edge.split()[3], Image.new("L", img.size, 0), mask_of([course.outline], w, h)))
		img.alpha_composite(clip)
	p = Pic(w, h)
	p.img = img
	p.d = ImageDraw.Draw(img)
	# tee mat
	tx, ty = course.tee
	p.rect(tx - 14, ty - 14, tx + 14, ty + 14, (60, 120, 66), (200, 230, 200), 1.5, radius=4)
	# cup and flag
	cx, cy = course.cup
	p.circle(cx, cy, mg.CUP + 1.5, (230, 240, 230))
	p.circle(cx, cy, mg.CUP, (24, 30, 26))
	p.line([(cx + 3, cy - 1), (cx + 3, cy - 46)], (240, 240, 240), 2)
	p.poly([(cx + 4, cy - 46), (cx + 26, cy - 39), (cx + 4, cy - 32)], (230, 50, 50))
	# bumpers
	for bx, by, br in course.bumpers:
		p.circle(bx + 2, by + 3, br, (0, 0, 0, 0))
		p.circle(bx, by, br, (200, 50, 50), (250, 240, 240), 3)
		p.circle(bx, by, br * 0.45, (240, 120, 100))
	# walls: wood with a light top edge
	walls = [course.outline + [course.outline[0]]] + [list(wl) for wl in spec.get("walls", [])]
	for pts in walls:
		p.line([(x + 1.5, y + 2) for x, y in pts], (40, 30, 20), mg.WALL)
	for pts in walls:
		p.line(pts, (150, 100, 56), mg.WALL)
		p.line([(x - 0.8, y - 0.8) for x, y in pts], (196, 146, 90), mg.WALL * 0.35)
	# windmill houses
	for mx, my, L, wsp in course.mills:
		p.rect(mx - 26, my - 52, mx + 26, my - 2, (230, 220, 200), (120, 100, 80), 1.5)
		p.poly([(mx - 32, my - 50), (mx, my - 80), (mx + 32, my - 50)], (170, 60, 50))
		p.rect(mx - 8, my - 22, mx + 8, my - 4, (120, 80, 50))
	return p


def mill_frame(L, angle):
	size = int(2 * L + 16)
	p = Pic(size, size)
	c = size / 2.0
	for k in range(4):
		a = angle + k * math.pi / 2
		dx, dy = math.cos(a), math.sin(a)
		nx, ny = -dy, dx
		# a blade: arm and sail
		p.line([(c, c), (c + dx * L, c + dy * L)], (110, 74, 40), mg.BLADE * 0.6)
		s0, s1 = L * 0.3, L * 0.98
		p.poly([(c + dx * s0, c + dy * s0), (c + dx * s1, c + dy * s1),
			(c + dx * s1 + nx * 10, c + dy * s1 + ny * 10), (c + dx * s0 + nx * 10, c + dy * s0 + ny * 10)], (245, 240, 225, 235))
		for t in (0.5, 0.75):
			q = L * t
			p.line([(c + dx * q, c + dy * q), (c + dx * q + nx * 10, c + dy * q + ny * 10)], (150, 120, 90), 1)
	p.circle(c, c, 7, (90, 60, 34), (60, 40, 20), 1.5)
	return p


def slider(w, h):
	p = Pic(w, h)
	p.rect(0.5, 0.5, w - 0.5, h - 0.5, (220, 170, 40), (120, 80, 20), 1.5, radius=3)
	for y in range(6, h - 4, 10):
		p.line([(4, y), (w - 4, y + 6)], (40, 40, 40), 2.5)
	return p


def ball():
	p = Pic(BALL, BALL)
	c = BALL / 2.0
	p.circle(c + 1.2, c + 1.8, mg.R, (0, 0, 0, 90))
	p.circle(c, c, mg.R, (250, 250, 250), (160, 160, 170), 1)
	p.circle(c - 2.2, c - 2.4, 2.2, (255, 255, 255))
	return p


def dot():
	p = Pic(6, 6)
	p.circle(3, 3, 2.4, (255, 255, 255, 220))
	return p


def panel(w, h):
	p = Pic(w, h)
	p.rect(1, 1, w - 1, h - 1, (14, 24, 20, 232), (150, 220, 170), 2, radius=16)
	return p


def power():
	w, h = POWER
	p = Pic(w, h)
	p.rect(0.5, 0.5, w - 0.5, h - 0.5, None, (220, 225, 235), 2, radius=4)
	for k in range(1, 4):
		x = w * k / 4.0
		p.line([(x, 3), (x, h - 3)], (220, 225, 235, 120), 1)
	return p


def save(pic, s, path, rgb=False):
	w, h = int(round(pic.w * s)), int(round(pic.h * s))
	img = pic.img.resize((w, h), Image.BOX)
	if rgb:
		img = img.convert("RGB")
	img.save(path, optimize=True)


def main():
	outdir = os.path.join(PLUGIN, "images", "wqhd", "minigolf")
	os.makedirs(outdir, exist_ok=True)
	s = 2.0                  # only wqhd: plugin/imageload.py makes the others
	for n in range(len(mg.HOLES)):
		save(hole_picture(n), s, os.path.join(outdir, "hole%d.png" % (n + 1)), rgb=True)
	lengths = sorted(set(m[2] for h in mg.HOLES for m in h.get("mills", [])))
	for L in lengths:
		for k in range(18):
			save(mill_frame(L, math.radians(k * 5)), s, os.path.join(outdir, "mill%d_%d.png" % (L, k)))
	sizes = sorted(set((sl[4], sl[5]) for h in mg.HOLES for sl in h.get("sliders", [])))
	for w, h in sizes:
		save(slider(w, h), s, os.path.join(outdir, "slider%dx%d.png" % (w, h)))
	save(ball(), s, os.path.join(outdir, "ball.png"))
	save(dot(), s, os.path.join(outdir, "dot.png"))
	save(panel(*PANEL), s, os.path.join(outdir, "panel.png"))
	save(panel(*SCORE_PANEL), s, os.path.join(outdir, "scorepanel.png"))
	save(power(), s, os.path.join(outdir, "power.png"))
	print("minigolf graphics written")


if __name__ == "__main__":
	main()
