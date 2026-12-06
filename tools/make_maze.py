#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the Mouse Maze graphics (needs Pillow). Original characters:
# a mouse, four cats, cheese crumbs and a cake slice.
# Usage: python3 tools/make_maze.py
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
sys.path.insert(0, PLUGIN)
import maze_engine as me  # noqa: E402

SS = 4
TILE = 26                     # tile size on a 1280x720 screen (see plugin/maze.py)
SPRITE = 36                   # characters are a little bigger than a tile
T = TILE * SS
S = SPRITE * SS
WALL_COLORS = (((18, 28, 92), (90, 140, 255)), ((60, 18, 80), (220, 110, 255)))
CAT_COLORS = ((235, 135, 40), (140, 150, 175), (240, 220, 170), (150, 95, 60))


def q(x):
	return int(round(x * SS))


def maze_image(layout, colors):
	fill, edge = colors
	w, h = me.COLS * T, me.ROWS * T
	img = Image.new("RGBA", (w, h), (0, 0, 0, 255))
	d = ImageDraw.Draw(img)

	def wall(c, r):
		return 0 <= r < me.ROWS and 0 <= c < me.COLS and layout[r][c] in "#X"

	for r in range(me.ROWS):
		for c in range(me.COLS):
			ch = layout[r][c]
			x, y = c * T, r * T
			if ch in "#X":
				d.rectangle([x, y, x + T - 1, y + T - 1], fill=fill)
			elif ch == "H":
				d.rectangle([x, y, x + T - 1, y + T - 1], fill=(14, 14, 24))
	# bright edges where a wall meets floor
	lw = q(2.5)
	for r in range(me.ROWS):
		for c in range(me.COLS):
			if not wall(c, r):
				continue
			x, y = c * T, r * T
			for dc, dr, line in ((0, -1, [(x, y + lw // 2), (x + T, y + lw // 2)]), (0, 1, [(x, y + T - lw // 2), (x + T, y + T - lw // 2)]),
					(-1, 0, [(x + lw // 2, y), (x + lw // 2, y + T)]), (1, 0, [(x + T - lw // 2, y), (x + T - lw // 2, y + T)])):
				n = layout[r + dr][c + dc] if 0 <= r + dr < me.ROWS and 0 <= c + dc < me.COLS else "X"
				if n not in "#X":
					d.line(line, fill=edge, width=lw)
	# the cats' door
	for r in range(me.ROWS):
		for c in range(me.COLS):
			if layout[r][c] == "-":
				x, y = c * T, r * T
				d.rectangle([x - q(4), y + T // 2 - q(2), x + T + q(4), y + T // 2 + q(2)], fill=(255, 150, 200))
	return img


def tile_img():
	return Image.new("RGBA", (T, T), (0, 0, 0, 0))


def crumb():
	img = tile_img()
	d = ImageDraw.Draw(img)
	m = T / 2
	d.polygon([(m - q(4), m + q(3)), (m + q(4), m + q(3)), (m + q(1), m - q(4))], fill=(255, 215, 80))
	return img


def big_cheese():
	img = tile_img()
	d = ImageDraw.Draw(img)
	d.polygon([(q(2), q(21)), (q(24), q(21)), (q(24), q(8)), (q(4), q(13))], fill=(250, 200, 40))
	d.polygon([(q(4), q(13)), (q(24), q(8)), (q(24), q(5)), (q(9), q(8))], fill=(255, 230, 120))
	for x, y, r in ((8, 17, 2), (15, 15, 2.5), (20, 18, 1.5)):
		d.ellipse([q(x - r), q(y - r), q(x + r), q(y + r)], fill=(200, 150, 20))
	return img


def sprite():
	return Image.new("RGBA", (S, S), (0, 0, 0, 0))


def mouse(frame):
	"""Facing right."""
	img = sprite()
	d = ImageDraw.Draw(img)
	grey, dark, pink = (190, 190, 200), (110, 110, 125), (250, 160, 175)
	# tail, waving
	tail = [(q(8), q(19)), (q(4), q(16 if frame else 22)), (q(1), q(19))]
	d.line(tail, fill=pink, width=q(2), joint="curve")
	d.ellipse([q(6), q(10), q(28), q(28)], fill=dark)
	d.ellipse([q(7), q(11), q(27), q(27)], fill=grey)
	d.polygon([(q(22), q(12)), (q(35), q(19)), (q(22), q(26))], fill=grey)    # snout
	d.ellipse([q(32), q(17), q(36), q(21)], fill=(40, 30, 35))                  # nose
	d.ellipse([q(14), q(3), q(26), q(15)], fill=dark)                           # ear
	d.ellipse([q(16), q(5), q(24), q(13)], fill=pink)
	d.ellipse([q(24), q(14), q(28), q(18)], fill=(20, 20, 20))                  # eye
	for y in ((18, 15), (21, 22)):
		d.line([(q(30), q(19)), (q(36), q(y[0 if frame else 1]))], fill=(240, 240, 240), width=q(0.8))
	# feet
	for x in ((11, 20) if frame else (13, 22)):
		d.ellipse([q(x), q(25), q(x + 5), q(30)], fill=pink)
	return img


def turn(img, direction):
	if direction == "right":
		return img
	if direction == "left":
		return img.transpose(Image.FLIP_LEFT_RIGHT)
	return img.rotate(90 if direction == "up" else -90)


def hurt():
	img = sprite()
	d = ImageDraw.Draw(img)
	base = mouse(0)
	img.alpha_composite(base.rotate(180))
	for x, y in ((8, 6), (26, 4), (30, 26)):
		d.polygon([(q(x), q(y - 4)), (q(x + 1.2), q(y - 1)), (q(x + 4), q(y)), (q(x + 1.2), q(y + 1)), (q(x), q(y + 4)),
			(q(x - 1.2), q(y + 1)), (q(x - 4), q(y)), (q(x - 1.2), q(y - 1))], fill=(255, 240, 90))
	return img


def cat(color, direction, frame, scared=None):
	img = sprite()
	d = ImageDraw.Draw(img)
	dark = tuple(max(0, c - 70) for c in color)
	# body and legs
	d.ellipse([q(7), q(16), q(29), q(34)], fill=dark)
	d.ellipse([q(8), q(17), q(28), q(33)], fill=color)
	for x in ((9, 22) if frame else (12, 19)):
		d.ellipse([q(x), q(29), q(x + 6), q(35)], fill=dark)
	# tail
	tx = 31 if direction != "right" else 5
	d.line([(q(18), q(28)), (q(tx), q(22 if frame else 26)), (q(tx), q(14 if frame else 18))], fill=dark, width=q(3), joint="curve")
	# head and ears
	d.polygon([(q(7), q(10)), (q(9), q(1)), (q(15), q(7))], fill=dark)
	d.polygon([(q(29), q(10)), (q(27), q(1)), (q(21), q(7))], fill=dark)
	d.ellipse([q(6), q(4), q(30), q(24)], fill=dark)
	d.ellipse([q(7), q(5), q(29), q(23)], fill=color)
	if scared:
		# wide eyes, wobbly mouth
		for x in (13, 23):
			d.ellipse([q(x - 3), q(10), q(x + 3), q(16)], fill=(255, 255, 255))
			d.ellipse([q(x - 1), q(12), q(x + 1), q(14)], fill=(30, 30, 60))
		d.line([(q(11), q(20)), (q(14), q(18)), (q(17), q(20)), (q(20), q(18)), (q(23), q(20)), (q(26), q(18))], fill=scared, width=q(1.2))
		return img
	dx, dy = {"left": (-1.5, 0), "right": (1.5, 0), "up": (0, -1.5), "down": (0, 1.5)}[direction]
	for x in (13, 23):
		d.ellipse([q(x - 3.5), q(9), q(x + 3.5), q(17)], fill=(255, 255, 255))
		d.ellipse([q(x - 1.5 + dx), q(11 + dy), q(x + 1.5 + dx), q(15 + dy)], fill=(40, 120, 40))
	d.polygon([(q(17), q(17)), (q(19), q(17)), (q(18), q(18.5))], fill=(230, 120, 140))
	for y in (18, 20):
		d.line([(q(4), q(y - 1)), (q(13), q(y))], fill=(250, 250, 250), width=q(0.7))
		d.line([(q(23), q(y)), (q(32), q(y - 1))], fill=(250, 250, 250), width=q(0.7))
	return img


def eyes(direction):
	img = sprite()
	d = ImageDraw.Draw(img)
	dx, dy = {"left": (-2, 0), "right": (2, 0), "up": (0, -2), "down": (0, 2)}[direction]
	for x in (13, 23):
		d.ellipse([q(x - 4), q(12), q(x + 4), q(22)], fill=(255, 255, 255))
		d.ellipse([q(x - 2 + dx), q(15 + dy), q(x + 2 + dx), q(19 + dy)], fill=(40, 60, 200))
	return img


def cake():
	img = sprite()
	d = ImageDraw.Draw(img)
	d.polygon([(q(5), q(28)), (q(31), q(28)), (q(31), q(14)), (q(8), q(20))], fill=(250, 235, 210))
	d.polygon([(q(5), q(24)), (q(31), q(24)), (q(31), q(21)), (q(6), q(22))], fill=(200, 90, 120))
	d.polygon([(q(8), q(20)), (q(31), q(14)), (q(31), q(11)), (q(12), q(16))], fill=(255, 250, 245))
	d.ellipse([q(22), q(5), q(30), q(13)], fill=(220, 30, 50))
	d.line([(q(26), q(6)), (q(28), q(2))], fill=(60, 140, 50), width=q(1.5))
	return img


def pictures():
	pics = {"crumb": crumb(), "big": big_cheese(), "bonus": cake(), "hurt": hurt()}
	for f in (0, 1):
		m = mouse(f)
		for direction in me.DIRS:
			pics["mouse_%s%d" % (direction, f)] = turn(m, direction)
		for i, color in enumerate(CAT_COLORS):
			for direction in me.DIRS:
				pics["cat%d_%s%d" % (i, direction, f)] = cat(color, direction, f)
		pics["fright%d" % f] = cat((90, 110, 230), "left", f, scared=(255, 200, 200))
		pics["flash%d" % f] = cat((240, 240, 250), "left", f, scared=(230, 60, 60))
	for direction in me.DIRS:
		pics["eyes_" + direction] = eyes(direction)
	return pics


def save(img, s, path):
	w, h = int(round(img.size[0] / SS * s)), int(round(img.size[1] / SS * s))
	img.resize((w, h), Image.LANCZOS).save(path, optimize=True)


def main():
	pics = pictures()
	mazes = dict(("maze%d" % i, maze_image(layout, WALL_COLORS[i % len(WALL_COLORS)])) for i, layout in enumerate(me.MAZES))
	# only wqhd: the plugin makes hd and fhd copies when it runs (plugin/imageload.py)
	for name, s in (("wqhd", 2.0),):
		outdir = os.path.join(PLUGIN, "images", name, "maze")
		os.makedirs(outdir, exist_ok=True)
		for key, img in list(pics.items()) + list(mazes.items()):
			save(img, s, os.path.join(outdir, key + ".png"))
	print("mouse maze graphics written")


if __name__ == "__main__":
	main()
