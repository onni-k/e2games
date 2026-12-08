#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the air hockey graphics (needs Pillow).  Original drawings.
# Usage: python3 tools/make_hockey.py
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
sys.path.insert(0, PLUGIN)
import hockey_engine as he  # noqa: E402

SS = 3
RIM = 24                      # plugin/hockey.py


def table():
	W, H = he.W + 2 * RIM, he.H + 2 * RIM
	img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)

	def box(x0, y0, x1, y1, **kw):
		d.rounded_rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], **kw)
	box(0, 0, W, H, radius=(he.CORNER + RIM) * SS, fill=(40, 46, 60))
	box(6, 6, W - 6, H - 6, radius=(he.CORNER + RIM - 6) * SS, fill=(70, 80, 100))
	box(RIM, RIM, RIM + he.W, RIM + he.H, radius=he.CORNER * SS, fill=(222, 236, 246))
	# air holes
	for x in range(RIM + 20, RIM + he.W - 10, 30):
		for y in range(RIM + 20, RIM + he.H - 10, 30):
			d.ellipse([(x - 1.2) * SS, (y - 1.2) * SS, (x + 1.2) * SS, (y + 1.2) * SS], fill=(190, 206, 220))
	cx, cy = RIM + he.W / 2.0, RIM + he.H / 2.0
	red, blue = (210, 60, 60), (60, 110, 200)
	d.line([(cx * SS, RIM * SS), (cx * SS, (RIM + he.H) * SS)], fill=red, width=4 * SS)
	d.ellipse([(cx - 70) * SS, (cy - 70) * SS, (cx + 70) * SS, (cy + 70) * SS], outline=red, width=3 * SS)
	d.ellipse([(cx - 8) * SS, (cy - 8) * SS, (cx + 8) * SS, (cy + 8) * SS], fill=red)
	for x in (RIM + he.W * 0.25, RIM + he.W * 0.75):
		d.line([(x * SS, RIM * SS), (x * SS, (RIM + he.H) * SS)], fill=blue, width=3 * SS)
	g = he.GOAL / 2.0
	for gx, sign in ((RIM, 1), (RIM + he.W, -1)):
		# the crease in front of each goal
		d.pieslice([(gx - g) * SS, (cy - g) * SS, (gx + g) * SS, (cy + g) * SS], -90 if sign > 0 else 90, 90 if sign > 0 else 270,
			fill=(200, 222, 244), outline=blue, width=3 * SS)
		# the goal mouth in the rim
		x0, x1 = (gx - RIM, gx) if sign > 0 else (gx, gx + RIM)
		d.rectangle([x0 * SS, (cy - g) * SS, x1 * SS, (cy + g) * SS], fill=(16, 18, 24))
	return img, W, H


def disc(r, body, ring, knob=None):
	size = 2 * r + 6
	img = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	c = size / 2.0
	d.ellipse([(c - r + 2) * SS, (c - r + 4) * SS, (c + r + 2) * SS, (c + r + 4) * SS], fill=(0, 0, 0, 70))
	d.ellipse([(c - r) * SS, (c - r) * SS, (c + r) * SS, (c + r) * SS], fill=body, outline=ring, width=int(3 * SS))
	if knob:
		d.ellipse([(c - r * 0.45) * SS, (c - r * 0.45) * SS, (c + r * 0.45) * SS, (c + r * 0.45) * SS], fill=knob, outline=ring, width=2 * SS)
		d.ellipse([(c - r * 0.3) * SS, (c - r * 0.38) * SS, (c - r * 0.05) * SS, (c - r * 0.15) * SS], fill=(255, 255, 255, 160))
	else:
		d.ellipse([(c - r * 0.6) * SS, (c - r * 0.6) * SS, (c + r * 0.6) * SS, (c + r * 0.6) * SS], outline=ring, width=int(1.5 * SS))
	return img, size, size


def save(img, w, h, s, path):
	img.resize((int(round(w * s)), int(round(h * s))), Image.BOX).save(path, optimize=True)


def main():
	outdir = os.path.join(PLUGIN, "images", "wqhd", "hockey")
	os.makedirs(outdir, exist_ok=True)
	s = 2.0                  # only wqhd: plugin/imageload.py makes the others
	save(*table(), s=s, path=os.path.join(outdir, "table.png"))
	save(*disc(he.PUCK_R, (30, 30, 36), (70, 70, 80)), s=s, path=os.path.join(outdir, "puck.png"))
	save(*disc(he.PADDLE_R, (220, 50, 50), (140, 20, 20), (240, 90, 90)), s=s, path=os.path.join(outdir, "paddle0.png"))
	save(*disc(he.PADDLE_R, (50, 110, 220), (20, 50, 140), (90, 150, 240)), s=s, path=os.path.join(outdir, "paddle1.png"))
	print("air hockey graphics written")


if __name__ == "__main__":
	main()
