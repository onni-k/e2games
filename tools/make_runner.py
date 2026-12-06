#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the LCD Runner graphics (needs Pillow): an LCD panel with faint
# "ghost" segments at every position, and dark LCD sprites.
# Usage: python3 tools/make_runner.py
import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "plugin")
sys.path.insert(0, PLUGIN)
import runner_engine as re_  # noqa: E402

SS = 4
# layout (pixels on a 1280x720 screen); plugin/runner.py uses the same numbers
PANEL_X, PANEL_Y, PANEL_W, PANEL_H = 30, 40, 900, 640
COL_W = 110
COL_X0 = PANEL_X + 10
LEVEL_TOP = (600, 450, 300, 150)      # platform top for levels 0, 1, 2 (and the cloud row)
PLAT_W, PLAT_H = 100, 22
PLAYER_W, PLAYER_H = 80, 104
ENEMY_W, ENEMY_H = 70, 56
LCD_BG = (196, 204, 178)
GHOST = (188, 196, 171)
INK = (34, 40, 36)


def new(w, h, k):
	return Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0))


def save(img, w, h, s, outdir, name):
	img.resize((int(round(w * s)), int(round(h * s))), Image.LANCZOS).save(os.path.join(outdir, name), optimize=True)


def poly(d, pts, k, color, ox=0, oy=0):
	d.polygon([((x + ox) * k, (y + oy) * k) for x, y in pts], fill=color)


def circle(d, x, y, r, k, color):
	d.ellipse(((x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k), fill=color)


# ---- shapes (drawn at a given offset so the panel can reuse them as ghosts) ----
def draw_platform(d, k, color, ox, oy, kind="plain"):
	d.rectangle((ox * k, oy * k, (ox + PLAT_W) * k, (oy + PLAT_H) * k), fill=color)
	if kind == "block":
		for i in range(4):
			x = ox + 14 + i * 24
			poly(d, [(x, oy + 4), (x + 7, oy + PLAT_H / 2), (x, oy + PLAT_H - 4), (x - 7, oy + PLAT_H / 2)], k, LCD_BG + (255,))
	elif kind == "used":
		d.rectangle(((ox + 6) * k, (oy + 6) * k, (ox + PLAT_W - 6) * k, (oy + PLAT_H - 6) * k), fill=LCD_BG + (255,))
	elif kind == "lift":
		for x in (ox + 14, ox + PLAT_W - 14):
			d.line((x * k, (oy - 34) * k, x * k, oy * k), fill=color, width=int(3 * k))
		d.line(((ox + 14) * k, (oy - 34) * k, (ox + PLAT_W - 14) * k, (oy - 34) * k), fill=color, width=int(3 * k))
	else:
		for i in range(1, 5):
			x = ox + i * PLAT_W / 5.0
			d.line((x * k, (oy + 3) * k, x * k, (oy + PLAT_H - 3) * k), fill=LCD_BG + (255,), width=int(2 * k))


def draw_player(d, k, color, ox, oy, facing, pose):
	"""A little runner with a round cap; pose: stand, run, jump, fall."""
	f = facing
	cx = ox + PLAYER_W / 2.0

	def X(x):
		return cx + f * x
	# head and cap
	circle(d, X(0), oy + 20, 13, k, color)
	poly(d, [(X(-14), oy + 16), (X(14), oy + 16), (X(24), oy + 22), (X(-14), oy + 22)], k, color)
	circle(d, X(5), oy + 19, 3, k, LCD_BG + (255,))
	# body
	poly(d, [(X(-11), oy + 36), (X(11), oy + 36), (X(13), oy + 68), (X(-13), oy + 68)], k, color)
	if pose == "stand":
		arms = [((-11, 40), (-18, 62)), ((11, 40), (18, 62))]
		legs = [((-6, 68), (-8, 102)), ((6, 68), (8, 102))]
	elif pose == "run":
		arms = [((-11, 40), (-24, 52)), ((11, 40), (24, 56))]
		legs = [((-6, 68), (-22, 98)), ((6, 68), (20, 92))]
	elif pose == "jump":
		arms = [((-11, 40), (-22, 22)), ((11, 40), (20, 18))]
		legs = [((-6, 68), (-18, 86)), ((6, 68), (16, 96))]
	else:
		arms = [((-11, 40), (-26, 30)), ((11, 40), (26, 30))]
		legs = [((-6, 68), (-14, 100)), ((6, 68), (14, 100))]
	for (x0, y0), (x1, y1) in arms:
		d.line((X(x0) * k, (oy + y0) * k, X(x1) * k, (oy + y1) * k), fill=color, width=int(7 * k))
	for (x0, y0), (x1, y1) in legs:
		d.line((X(x0) * k, (oy + y0) * k, X(x1) * k, (oy + y1) * k), fill=color, width=int(9 * k))
		poly(d, [(X(x1) - 6, oy + y1 - 3), (X(x1) + f * 12, oy + y1 - 3), (X(x1) + f * 12, oy + y1 + 2), (X(x1) - 6, oy + y1 + 2)], k, color)


def draw_flame(d, k, color, ox, oy, frame):
	"""Three flame tongues that flicker between two frames."""
	cx, base = ox + ENEMY_W / 2.0, oy + 80
	tongues = ((-16, 46, -5), (0, 74, 4), (16, 52, 6)) if frame == 0 else ((-16, 56, 5), (0, 64, -5), (16, 44, -4))
	for dx, h, lean in tongues:
		x = cx + dx
		pts = [(x - 12, base)]
		for i in range(1, 8):
			t = i / 8.0
			pts.append((x - 12 * (1 - t) ** 0.7 + lean * t * t, base - h * t))
		pts.append((x + lean, base - h))
		for i in range(7, 0, -1):
			t = i / 8.0
			pts.append((x + 12 * (1 - t) ** 0.7 + lean * t * t, base - h * t))
		pts.append((x + 12, base))
		poly(d, pts, k, color)
	poly(d, [(cx - 7, base), (cx, base - 26), (cx + 7, base)], k, LCD_BG + (255,))


def draw_shell(d, k, color, ox, oy):
	"""A flying shell that points left."""
	poly(d, [(ox + 4, oy + 28), (ox + 24, oy + 6), (ox + 62, oy + 6), (ox + 62, oy + 50), (ox + 24, oy + 50)], k, color)
	circle(d, ox + 24, oy + 22, 5, k, LCD_BG + (255,))
	for i in range(3):
		d.line(((ox + 66 + i * 4) * k, (oy + 14 + i * 12) * k, (ox + 70 + i * 4) * k, (oy + 14 + i * 12) * k), fill=color, width=int(3 * k))


def draw_hammer(d, k, color, ox, oy, frame):
	cx, cy = ox + ENEMY_W / 2.0, oy + ENEMY_H / 2.0
	a = math.radians(30 if frame == 0 else -30)
	hx, hy = math.sin(a), -math.cos(a)
	d.line(((cx - hx * 22) * k, (cy - hy * 22) * k, (cx + hx * 14) * k, (cy + hy * 14) * k), fill=color, width=int(6 * k))
	px, py = -hy, hx
	head = [(cx + hx * 14 + px * 16, cy + hy * 14 + py * 16), (cx + hx * 26 + px * 16, cy + hy * 26 + py * 16),
		(cx + hx * 26 - px * 16, cy + hy * 26 - py * 16), (cx + hx * 14 - px * 16, cy + hy * 14 - py * 16)]
	poly(d, head, k, color)


def draw_cloud(d, k, color, ox, oy):
	for x, y, r in ((22, 40, 18), (44, 30, 22), (68, 40, 18), (44, 46, 16)):
		circle(d, ox + x, oy + y, r, k, color)
	circle(d, ox + 38, oy + 32, 4, k, LCD_BG + (255,))
	circle(d, ox + 52, oy + 32, 4, k, LCD_BG + (255,))
	d.line(((ox + 36) * k, (oy + 46) * k, (ox + 54) * k, (oy + 46) * k), fill=LCD_BG + (255,), width=int(3 * k))


def draw_flag(d, k, color, ox, oy):
	d.line(((ox + 30) * k, oy * k, (ox + 30) * k, (oy + 110) * k), fill=color, width=int(5 * k))
	poly(d, [(ox + 32, oy + 4), (ox + 78, oy + 20), (ox + 32, oy + 36)], k, color)
	circle(d, ox + 30, oy, 6, k, color)


def draw_star(d, k, color, ox, oy):
	cx, cy = ox + 25, oy + 25
	pts = []
	for i in range(10):
		r = 22 if i % 2 == 0 else 9
		a = -math.pi / 2 + i * math.pi / 5
		pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
	poly(d, pts, k, color)


def draw_heart(d, k, color, ox, oy):
	circle(d, ox + 16, oy + 18, 11, k, color)
	circle(d, ox + 34, oy + 18, 11, k, color)
	poly(d, [(ox + 6, oy + 22), (ox + 44, oy + 22), (ox + 25, oy + 45)], k, color)


# ---- positions -------------------------------------------------------------
def col_x(c):
	return COL_X0 + c * COL_W


def panel(k):
	img = Image.new("RGBA", (int(PANEL_W * k), int(PANEL_H * k)), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.rounded_rectangle((0, 0, PANEL_W * k - 1, PANEL_H * k - 1), radius=14 * k, fill=(60, 64, 70, 255))
	d.rounded_rectangle((8 * k, 8 * k, (PANEL_W - 8) * k, (PANEL_H - 8) * k), radius=10 * k, fill=LCD_BG + (255,))
	g = GHOST + (255,)
	ox, oy = -PANEL_X, -PANEL_Y
	for c in range(re_.VIEW):
		x = col_x(c) + (COL_W - PLAT_W) / 2.0
		for lvl in range(re_.LEVELS):
			top = LEVEL_TOP[lvl]
			draw_platform(d, k, g, x + ox, top + oy)
			draw_player(d, k, g, col_x(c) + (COL_W - PLAYER_W) / 2.0 + ox, top - PLAYER_H + oy, 1, "stand")
			draw_shell(d, k, g, col_x(c) + (COL_W - ENEMY_W) / 2.0 + ox, top - 72 + oy)
		draw_cloud(d, k, g, col_x(c) + (COL_W - 90) / 2.0 + ox, LEVEL_TOP[3] - 100 + oy)
	return img


def main():
	# only wqhd: the plugin makes hd and fhd copies when it runs (plugin/imageload.py)
	for name, s in (("wqhd", 2.0),):
		outdir = os.path.join(PLUGIN, "images", name, "runner")
		os.makedirs(outdir, exist_ok=True)
		k = SS * s
		ink = INK + (255,)
		save(panel(k), PANEL_W, PANEL_H, s, outdir, "panel.png")
		for kind in ("plain", "block", "used", "lift"):
			h = PLAT_H + 36
			img = new(PLAT_W, h, k)
			draw_platform(ImageDraw.Draw(img), k, ink, 0, 36, kind)
			save(img, PLAT_W, h, s, outdir, "plat_%s.png" % kind)
		for facing, side in ((1, "R"), (-1, "L")):
			for pose in ("stand", "run", "jump", "fall"):
				img = new(PLAYER_W, PLAYER_H, k)
				draw_player(ImageDraw.Draw(img), k, ink, 0, 0, facing, pose)
				save(img, PLAYER_W, PLAYER_H, s, outdir, "player_%s%s.png" % (pose, side))
		for frame in (0, 1):
			img = new(ENEMY_W, 82, k)
			draw_flame(ImageDraw.Draw(img), k, ink, 0, 0, frame)
			save(img, ENEMY_W, 82, s, outdir, "flame%d.png" % frame)
			img = new(ENEMY_W, ENEMY_H, k)
			draw_hammer(ImageDraw.Draw(img), k, ink, 0, 0, frame)
			save(img, ENEMY_W, ENEMY_H, s, outdir, "hammer%d.png" % frame)
		img = new(ENEMY_W + 10, ENEMY_H, k)
		draw_shell(ImageDraw.Draw(img), k, ink, 0, 0)
		save(img, ENEMY_W + 10, ENEMY_H, s, outdir, "shell.png")
		img = new(90, 70, k)
		draw_cloud(ImageDraw.Draw(img), k, ink, 0, 0)
		save(img, 90, 70, s, outdir, "cloud.png")
		img = new(90, 116, k)
		draw_flag(ImageDraw.Draw(img), k, ink, 6, 6)
		save(img, 90, 116, s, outdir, "flag.png")
		img = new(50, 50, k)
		draw_star(ImageDraw.Draw(img), k, ink, 0, 0)
		save(img, 50, 50, s, outdir, "star.png")
		img = new(50, 50, k)
		draw_heart(ImageDraw.Draw(img), k, ink, 0, 0)
		save(img, 50, 50, s, outdir, "heart.png")


if __name__ == "__main__":
	main()
