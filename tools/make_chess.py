#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the chess graphics (needs Pillow). The pieces are drawn from the
# chess symbols of the DejaVu Sans font (free licence).
# Usage: python3 tools/make_chess.py
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
SS = 4
SQ = 76                       # square size on a 1280x720 screen (see plugin/chess.py)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
LIGHT, DARK = (238, 216, 176), (176, 128, 86)
GLYPHS = {"K": "♚", "Q": "♛", "R": "♜", "B": "♝", "N": "♞", "P": "♟"}


def q(x):
	return int(round(x * SS))


def board():
	k = SQ * SS
	img = Image.new("RGBA", (8 * k, 8 * k), (0, 0, 0, 255))
	d = ImageDraw.Draw(img)
	for r in range(8):
		for c in range(8):
			color = LIGHT if (r + c) % 2 == 0 else DARK
			d.rectangle([c * k, r * k, (c + 1) * k - 1, (r + 1) * k - 1], fill=color)
	return img


def piece(kind, white):
	k = SQ * SS
	img = Image.new("RGBA", (k, k), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	font = ImageFont.truetype(FONT, q(68))
	fill, edge = ((250, 250, 245), (30, 30, 30)) if white else ((35, 35, 40), (225, 225, 225))
	# soft shadow
	d.text((k / 2 + q(1.5), k / 2 + q(4.5)), GLYPHS[kind], font=font, fill=(0, 0, 0, 90), anchor="mm")
	d.text((k / 2, k / 2 + q(3)), GLYPHS[kind], font=font, fill=fill, anchor="mm", stroke_width=q(1.6), stroke_fill=edge)
	return img


def overlay(kind):
	k = SQ * SS
	img = Image.new("RGBA", (k, k), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	if kind == "cursor":
		d.rectangle([q(2), q(2), k - q(2), k - q(2)], outline=(255, 220, 40, 255), width=q(5))
	elif kind == "selected":
		d.rectangle([0, 0, k - 1, k - 1], fill=(80, 200, 90, 130))
	elif kind == "last":
		d.rectangle([0, 0, k - 1, k - 1], fill=(250, 230, 70, 95))
	elif kind == "check":
		for i in range(12, 0, -1):
			r = k / 2 * i / 12
			d.ellipse([k / 2 - r, k / 2 - r, k / 2 + r, k / 2 + r], fill=(230, 30, 30, int(200 * (1 - i / 12.0) + 20)))
	elif kind == "dot":
		d.ellipse([k / 2 - q(11), k / 2 - q(11), k / 2 + q(11), k / 2 + q(11)], fill=(40, 120, 50, 170))
	elif kind == "ring":
		d.ellipse([q(3), q(3), k - q(3), k - q(3)], outline=(40, 120, 50, 190), width=q(6))
	return img


def save(img, s, path):
	w, h = int(round(img.size[0] / SS * s)), int(round(img.size[1] / SS * s))
	img.resize((w, h), Image.LANCZOS).save(path, optimize=True)


def main():
	pics = {"board": board()}
	for kind in GLYPHS:
		pics["w" + kind] = piece(kind, True)
		pics["b" + kind] = piece(kind, False)
	for kind in ("cursor", "selected", "last", "check", "dot", "ring"):
		pics[kind] = overlay(kind)
	# only wqhd: the plugin makes hd and fhd copies when it runs (plugin/imageload.py)
	for name, s in (("wqhd", 2.0),):
		outdir = os.path.join(PLUGIN, "images", name, "chess")
		os.makedirs(outdir, exist_ok=True)
		for key, img in pics.items():
			save(img, s, os.path.join(outdir, key + ".png"))
	print("chess graphics written")


if __name__ == "__main__":
	main()
