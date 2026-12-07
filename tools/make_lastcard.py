#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the Last Card graphics (needs Pillow). Original card design.
# Usage: python3 tools/make_lastcard.py
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
sys.path.insert(0, PLUGIN)
import lastcard_engine as le  # noqa: E402

SS = 4
CW, CH = 90, 135              # card size on a 1280x720 screen (see plugin/lastcard.py)
SW, SH = 46, 69               # small card backs for the computer players
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
COLOURS = {"r": (215, 45, 45), "y": (240, 185, 25), "g": (40, 155, 70), "b": (40, 100, 210)}


def q(x):
	return int(round(x * SS))


def blank(fill):
	img = Image.new("RGBA", (q(CW), q(CH)), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.rounded_rectangle([0, 0, q(CW) - 1, q(CH) - 1], radius=q(9), fill=(30, 30, 30))
	d.rounded_rectangle([q(1.5), q(1.5), q(CW - 1.5), q(CH - 1.5)], radius=q(8), fill=(250, 250, 248))
	d.rounded_rectangle([q(6), q(6), q(CW - 6), q(CH - 6)], radius=q(6), fill=fill)
	return img, d


def quadrants(d, cx, cy, r):
	for i, c in enumerate(("r", "y", "g", "b")):
		d.pieslice([q(cx - r), q(cy - r), q(cx + r), q(cy + r)], 90 * i - 90, 90 * i, fill=COLOURS[c])


def skip_sign(d, cx, cy, r, colour, width):
	d.ellipse([q(cx - r), q(cy - r), q(cx + r), q(cy + r)], outline=colour, width=q(width))
	a = math.radians(45)
	d.line([(q(cx - r * math.cos(a)), q(cy + r * math.sin(a))), (q(cx + r * math.cos(a)), q(cy - r * math.sin(a)))], fill=colour, width=q(width))


def reverse_sign(d, cx, cy, r, colour, width):
	# two arrows going opposite ways
	for sign in (1, -1):
		y = cy - sign * r * 0.35
		x0, x1 = cx - sign * r * 0.8, cx + sign * r * 0.6
		d.line([(q(x0), q(y)), (q(x1), q(y))], fill=colour, width=q(width))
		d.polygon([(q(x1 + sign * r * 0.4), q(y)), (q(x1 - sign * r * 0.05), q(y - r * 0.32)), (q(x1 - sign * r * 0.05), q(y + r * 0.32))], fill=colour)


def symbol(d, kind, cx, cy, size, colour, on_wild=False):
	"""Draw the card's symbol centred at (cx, cy) with height about size."""
	font = ImageFont.truetype(BOLD, q(size))
	if kind.isdigit():
		d.text((q(cx), q(cy)), kind, font=font, fill=colour, anchor="mm")
		if kind in ("6", "9"):
			d.line([(q(cx - size * 0.25), q(cy + size * 0.48)), (q(cx + size * 0.25), q(cy + size * 0.48))], fill=colour, width=q(max(1, size / 14)))
	elif kind == "skip":
		skip_sign(d, cx, cy, size * 0.42, colour, max(1.2, size / 9))
	elif kind == "rev":
		reverse_sign(d, cx, cy, size * 0.5, colour, max(1.2, size / 9))
	elif kind == "draw2":
		d.text((q(cx), q(cy)), "+2", font=ImageFont.truetype(BOLD, q(size * 0.8)), fill=colour, anchor="mm")
	elif kind == "wild":
		quadrants(d, cx, cy, size * 0.45)
	elif kind == "wild4":
		d.text((q(cx), q(cy)), "+4", font=ImageFont.truetype(BOLD, q(size * 0.8)), fill=colour, anchor="mm")


def face(card):
	colour, kind = card
	fill = COLOURS.get(colour, (35, 35, 40))
	img, d = blank(fill)
	cx, cy = CW / 2.0, CH / 2.0
	# a big white circle in the middle with the symbol in the card colour
	r = 30
	d.ellipse([q(cx - r), q(cy - r), q(cx + r), q(cy + r)], fill=(250, 250, 248))
	if kind == "wild4":
		quadrants(d, cx, cy, r - 3)
		d.ellipse([q(cx - 15), q(cy - 15), q(cx + 15), q(cy + 15)], fill=(250, 250, 248))
		symbol(d, kind, cx, cy, 24, (30, 30, 30))
	else:
		symbol(d, kind, cx, cy, 40, fill if colour != "w" else (30, 30, 30))
	# small symbols in two corners
	small = Image.new("RGBA", img.size, (0, 0, 0, 0))
	sd = ImageDraw.Draw(small)
	symbol(sd, kind, 17, 19, 17, (255, 255, 255))
	img.alpha_composite(small)
	img.alpha_composite(small.rotate(180))
	return img


def back(w, h):
	img = Image.new("RGBA", (q(w), q(h)), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	k = w / float(CW)
	d.rounded_rectangle([0, 0, q(w) - 1, q(h) - 1], radius=q(9 * k), fill=(30, 30, 30))
	d.rounded_rectangle([q(1.5), q(1.5), q(w - 1.5), q(h - 1.5)], radius=q(8 * k), fill=(250, 250, 248))
	d.rounded_rectangle([q(5 * k), q(5 * k), q(w - 5 * k), q(h - 5 * k)], radius=q(6 * k), fill=(25, 30, 80))
	# diagonal stripes
	stripes = Image.new("RGBA", img.size, (0, 0, 0, 0))
	sd = ImageDraw.Draw(stripes)
	for i in range(-20, 40):
		x = i * 12 * k
		sd.line([(q(x), 0), (q(x + h), q(h))], fill=(45, 55, 130, 255), width=q(4 * k))
	mask = Image.new("L", img.size, 0)
	ImageDraw.Draw(mask).rounded_rectangle([q(5 * k), q(5 * k), q(w - 5 * k), q(h - 5 * k)], radius=q(6 * k), fill=255)
	img.paste(stripes, (0, 0), Image.composite(stripes.split()[3], Image.new("L", img.size, 0), mask))
	cx, cy, r = w / 2.0, h / 2.0, 22 * k
	quadrants(d, cx, cy, r)
	d.ellipse([q(cx - r * 0.62), q(cy - r * 0.62), q(cx + r * 0.62), q(cy + r * 0.62)], fill=(25, 30, 80))
	d.text((q(cx), q(cy)), "E2", font=ImageFont.truetype(BOLD, q(13 * k)), fill=(255, 255, 255), anchor="mm")
	return img


def frame():
	img = Image.new("RGBA", (q(CW + 8), q(CH + 8)), (0, 0, 0, 0))
	ImageDraw.Draw(img).rounded_rectangle([q(1), q(1), q(CW + 7), q(CH + 7)], radius=q(12), outline=(255, 230, 60), width=q(4))
	return img


def dot(colour):
	img = Image.new("RGBA", (q(36), q(36)), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.ellipse([0, 0, q(36) - 1, q(36) - 1], fill=(250, 250, 248))
	d.ellipse([q(3), q(3), q(33), q(33)], fill=COLOURS[colour])
	return img


def ring():
	img = Image.new("RGBA", (q(48), q(48)), (0, 0, 0, 0))
	ImageDraw.Draw(img).ellipse([q(1), q(1), q(47), q(47)], outline=(255, 230, 60), width=q(4))
	return img


def save(img, s, path):
	w, h = int(round(img.size[0] / SS * s)), int(round(img.size[1] / SS * s))
	img.resize((w, h), Image.LANCZOS).save(path, optimize=True)


def main():
	pics = {"back": back(CW, CH), "back_small": back(SW, SH), "frame": frame(), "ring": ring()}
	for card in set(le.deck()):
		pics["%s_%s" % card] = face(card)
	for c in le.COLOURS:
		pics["dot_" + c] = dot(c)
	# only wqhd: the plugin makes hd and fhd copies when it runs (plugin/imageload.py)
	for name, s in (("wqhd", 2.0),):
		outdir = os.path.join(PLUGIN, "images", name, "lastcard")
		os.makedirs(outdir, exist_ok=True)
		for key, img in pics.items():
			save(img, s, os.path.join(outdir, key + ".png"))
	print("last card graphics written")


if __name__ == "__main__":
	main()
