#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the mahjong tile pictures (needs Pillow and a CJK font such as
# Noto Sans CJK for the characters).  Original drawings.
# Usage: python3 tools/make_mahjong.py
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
sys.path.insert(0, PLUGIN)
import mahjong_engine as mj  # noqa: E402

SS = 4
TW, TH = 50, 64               # tile face (plugin/mahjong.py)
DEPTH = 6
FONTS = ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
	"/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc")
LATIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

RED, GREEN, BLUE, DARK = (200, 40, 40), (30, 130, 60), (30, 70, 160), (30, 30, 40)


def font(size, cjk=True):
	for f in (FONTS if cjk else (LATIN,)):
		if os.path.exists(f):
			return ImageFont.truetype(f, int(size * SS))
	raise SystemExit("no font found")


class Pic(object):
	def __init__(self, w, h):
		self.w, self.h = w, h
		self.img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
		self.d = ImageDraw.Draw(self.img)

	def circle(self, cx, cy, r, fill, outline=None, width=1):
		self.d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=fill, outline=outline,
			width=int(width * SS) if outline else 0)

	def rect(self, x0, y0, x1, y1, fill, outline=None, width=1, radius=0):
		self.d.rounded_rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], radius=radius * SS, fill=fill, outline=outline,
			width=int(width * SS) if outline else 0)

	def line(self, pts, fill, width):
		self.d.line([(x * SS, y * SS) for x, y in pts], fill=fill, width=int(width * SS))

	def poly(self, pts, fill):
		self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=fill)

	def text(self, cx, cy, s, size, fill, cjk=True):
		f = font(size, cjk)
		box = self.d.textbbox((0, 0), s, font=f)
		w, h = box[2] - box[0], box[3] - box[1]
		self.d.text((cx * SS - w / 2.0 - box[0], cy * SS - h / 2.0 - box[1]), s, font=f, fill=fill)


# ---- faces: drawn into the face area (0..TW, 0..TH) --------------------------------
def dots(p, n):
	cx, cy = TW / 2.0, TH / 2.0
	spots = {
		1: [(0, 0)], 2: [(0, -1), (0, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, -1), (-1, 1), (1, 1)],
		5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)], 6: [(-1, -1.2), (1, -1.2), (-1, 0), (1, 0), (-1, 1.2), (1, 1.2)],
		7: [(-1, -1.3), (0, -1.0), (1, -0.7), (-1, 0.4), (1, 0.4), (-1, 1.3), (1, 1.3)],
		8: [(-1, -1.35), (1, -1.35), (-1, -0.45), (1, -0.45), (-1, 0.45), (1, 0.45), (-1, 1.35), (1, 1.35)],
		9: [(x, y) for y in (-1.2, 0, 1.2) for x in (-1, 0, 1)]}[n]
	r = {1: 13, 2: 9, 3: 7.5, 4: 8}.get(n, 6)
	sx, sy = (12, 18) if n != 2 else (0, 13)
	cols = (BLUE, GREEN, RED)
	for k, (x, y) in enumerate(spots):
		col = RED if n == 1 else cols[k % 3] if n in (3, 9) else (GREEN if y < 0 else BLUE) if n in (2, 4, 6, 8) else cols[k % 3]
		px, py = cx + x * sx, cy + y * sy
		p.circle(px, py, r, (250, 250, 245), col, 2)
		p.circle(px, py, r * 0.45, col)


def bamboo(p, n):
	cx, cy = TW / 2.0, TH / 2.0
	if n == 1:
		# a bird made of simple shapes
		p.circle(cx - 2, cy - 4, 10, GREEN)
		p.circle(cx + 6, cy - 14, 6, GREEN)
		p.poly([(cx + 11, cy - 15), (cx + 17, cy - 13), (cx + 11, cy - 11)], (230, 150, 30))
		p.circle(cx + 7, cy - 15, 1.6, (255, 255, 255))
		p.poly([(cx - 10, cy), (cx - 20, cy + 14), (cx - 4, cy + 6)], RED)
		p.line([(cx - 2, cy + 6), (cx - 4, cy + 18)], (150, 90, 30), 2)
		p.line([(cx + 3, cy + 6), (cx + 4, cy + 18)], (150, 90, 30), 2)
		return
	rows = {2: [[0], [0]], 3: [[0], [-1, 1]], 4: [[-1, 1], [-1, 1]], 5: [[-1, 1], [0], [-1, 1]],
		6: [[-1, 0, 1], [-1, 0, 1]], 7: [[0], [-1, 0, 1], [-1, 0, 1]], 8: [[-1, 0, 1], [-1, 1], [-1, 0, 1]],
		9: [[-1, 0, 1], [-1, 0, 1], [-1, 0, 1]]}[n]
	h = (TH - 14) / float(len(rows))
	for r, cols in enumerate(rows):
		y0 = 7 + r * h + 1
		y1 = y0 + h - 3
		for c in cols:
			x = cx + c * 13
			col = RED if (n in (5, 7, 9) and c == 0 and r == (len(rows) // 2 if n != 7 else 0)) else GREEN
			p.rect(x - 3.5, y0, x + 3.5, y1, col, None, 1, radius=3)
			p.line([(x - 3.5, (y0 + y1) / 2.0), (x + 3.5, (y0 + y1) / 2.0)], (250, 250, 240), 1.2)


NUMERALS = u"一二三四五六七八九"


def characters(p, n):
	p.text(TW / 2.0, 19, NUMERALS[n - 1], 22, DARK)
	p.text(TW / 2.0, 45, u"萬", 24, RED)


def wind(p, k):
	ch = u"東南西北"[k]
	p.text(TW / 2.0, TH / 2.0 + 2, ch, 32, BLUE)
	p.text(9, 9, "ESWN"[k], 9, (120, 120, 130), cjk=False)


def dragon(p, k):
	if k == 0:
		p.text(TW / 2.0, TH / 2.0, u"中", 34, RED)
	elif k == 1:
		p.text(TW / 2.0, TH / 2.0, u"發", 32, GREEN)
	else:
		p.rect(9, 9, TW - 9, TH - 9, None, BLUE, 3, radius=3)
		p.rect(14, 14, TW - 14, TH - 14, None, BLUE, 1.5, radius=2)


def flower(p, k):
	cx, cy = TW / 2.0, TH / 2.0 - 2
	cols = [(220, 60, 100), (240, 150, 30), (150, 80, 200), (60, 140, 220)][k]
	p.line([(cx, cy + 4), (cx, cy + 24)], GREEN, 2.5)
	p.poly([(cx, cy + 16), (cx + 10, cy + 10), (cx + 2, cy + 20)], GREEN)
	for i in range(5):
		a = i * 2 * math.pi / 5 - math.pi / 2
		p.circle(cx + math.cos(a) * 7, cy - 6 + math.sin(a) * 7, 5.5, cols)
	p.circle(cx, cy - 6, 3.5, (250, 210, 60))
	p.text(TW - 9, TH - 9, str(k + 1), 9, RED, cjk=False)


def season(p, k):
	cx, cy = TW / 2.0, TH / 2.0 - 2
	if k == 0:          # spring: a sprout
		p.line([(cx, cy + 18), (cx, cy - 2)], GREEN, 2.5)
		p.poly([(cx, cy + 2), (cx - 14, cy - 8), (cx - 2, cy - 2)], (90, 180, 70))
		p.poly([(cx, cy - 2), (cx + 14, cy - 14), (cx + 2, cy - 6)], (90, 180, 70))
	elif k == 1:        # summer: the sun
		for i in range(8):
			a = i * math.pi / 4
			p.line([(cx + math.cos(a) * 11, cy + math.sin(a) * 11), (cx + math.cos(a) * 17, cy + math.sin(a) * 17)], (240, 160, 20), 2.5)
		p.circle(cx, cy, 9, (250, 200, 40))
	elif k == 2:        # autumn: a leaf
		p.poly([(cx, cy - 16), (cx + 13, cy - 2), (cx + 6, cy + 12), (cx, cy + 8), (cx - 6, cy + 12), (cx - 13, cy - 2)], (210, 90, 30))
		p.line([(cx, cy - 12), (cx, cy + 18)], (130, 50, 20), 1.5)
	else:               # winter: a snowflake
		for i in range(3):
			a = i * math.pi / 3
			dx, dy = math.cos(a) * 15, math.sin(a) * 15
			p.line([(cx - dx, cy - dy), (cx + dx, cy + dy)], BLUE, 2.5)
		p.circle(cx, cy, 3, BLUE)
	p.text(TW - 9, TH - 9, str(k + 1), 9, BLUE, cjk=False)


def face(name, p):
	if name.startswith("dot"):
		dots(p, int(name[3:]))
	elif name.startswith("bam"):
		bamboo(p, int(name[3:]))
	elif name.startswith("chr"):
		characters(p, int(name[3:]))
	elif name.startswith("wind"):
		wind(p, "eswn".index(name[-1]))
	elif name.startswith("dragon"):
		dragon(p, "rgw".index(name[-1]))
	elif name.startswith("flower"):
		flower(p, int(name[-1]) - 1)
	else:
		season(p, int(name[-1]) - 1)


def tile(name):
	p = Pic(TW + DEPTH, TH + DEPTH)
	# the tile's thickness to the lower right, then the face
	p.rect(DEPTH, DEPTH, TW + DEPTH, TH + DEPTH, (40, 110, 80), None, 1, radius=6)
	p.rect(DEPTH * 0.5, DEPTH * 0.5, TW + DEPTH * 0.5, TH + DEPTH * 0.5, (225, 215, 190), None, 1, radius=6)
	p.rect(0, 0, TW, TH, (252, 248, 236), (150, 140, 120), 1, radius=6)
	face(name, p)
	return p


def overlay(kind):
	p = Pic(TW, TH)
	if kind == "selected":
		p.rect(0, 0, TW, TH, (255, 220, 60, 90), (255, 190, 0), 3, radius=6)
	elif kind == "hint":
		p.rect(0, 0, TW, TH, (80, 220, 120, 80), (40, 200, 90), 3, radius=6)
	else:
		p.rect(1, 1, TW - 1, TH - 1, None, (60, 160, 255), 3.5, radius=6)
	return p


def save(pic, s, path):
	w, h = int(round(pic.w * s)), int(round(pic.h * s))
	pic.img.resize((w, h), Image.BOX).save(path, optimize=True)


def main():
	outdir = os.path.join(PLUGIN, "images", "wqhd", "mahjong")
	os.makedirs(outdir, exist_ok=True)
	s = 2.0                  # only wqhd: plugin/imageload.py makes the others
	for name in mj.FACES:
		pic = tile(name)
		save(pic, s, os.path.join(outdir, name + ".png"))
		# the same tile a little darker: it can not be taken yet
		dim = Pic(TW + DEPTH, TH + DEPTH)
		shade = Image.new("RGBA", pic.img.size, (60, 50, 30, 0))
		mask = Image.new("L", pic.img.size, 0)
		ImageDraw.Draw(mask).rounded_rectangle([0, 0, TW * SS, TH * SS], radius=6 * SS, fill=70)
		shade.putalpha(mask)
		dim.img = pic.img.copy()
		dim.img.alpha_composite(shade)
		save(dim, s, os.path.join(outdir, name + "_d.png"))
	for kind in ("selected", "hint", "cursor"):
		save(overlay(kind), s, os.path.join(outdir, kind + ".png"))
	print("mahjong graphics written")


if __name__ == "__main__":
	main()
