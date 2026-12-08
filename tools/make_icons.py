#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the start menu icons and selection frame (needs Pillow).
# All pictures are drawn here from simple shapes - original artwork.
# Usage: python3 tools/make_icons.py
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "plugin", "images")
SS = 4                      # supersampling
ICON = 150                  # icon size at 1280x720
TILE = (250, 220)           # selection frame size at 1280x720
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
K = ICON * SS


def P(x):
	"""Icon units (0..150) to supersampled pixels."""
	return int(round(x * SS))


def base(top, bottom):
	"""Rounded square with a vertical gradient."""
	img = Image.new("RGBA", (K, K), (0, 0, 0, 0))
	grad = Image.new("RGBA", (K, K))
	gd = ImageDraw.Draw(grad)
	for y in range(K):
		t = y / (K - 1)
		gd.line([(0, y), (K, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)) + (255,))
	mask = Image.new("L", (K, K), 0)
	ImageDraw.Draw(mask).rounded_rectangle([0, 0, K - 1, K - 1], radius=P(26), fill=255)
	img.paste(grad, (0, 0), mask)
	d = ImageDraw.Draw(img)
	d.rounded_rectangle([P(2), P(2), K - P(2), K - P(2)], radius=P(24), outline=(255, 255, 255, 60), width=P(2))
	return img, d


def ball(d, cx, cy, r, color, shine=(255, 255, 255)):
	d.ellipse([P(cx - r), P(cy - r), P(cx + r), P(cy + r)], fill=color)
	dark = tuple(max(0, c - 60) for c in color[:3])
	d.arc([P(cx - r), P(cy - r), P(cx + r), P(cy + r)], 20, 160, fill=dark, width=P(max(1, r / 6)))
	h = r * 0.35
	d.ellipse([P(cx - r * 0.45 - h / 2), P(cy - r * 0.45 - h / 2), P(cx - r * 0.45 + h / 2), P(cy - r * 0.45 + h / 2)], fill=shine + (200,))


def flipper(d, x, y, length, angle, color):
	a = math.radians(angle)
	ex, ey = x + math.cos(a) * length, y + math.sin(a) * length
	r1, r2 = 9, 5
	nx, ny = -math.sin(a), math.cos(a)
	poly = [(x + nx * r1, y + ny * r1), (ex + nx * r2, ey + ny * r2), (ex - nx * r2, ey - ny * r2), (x - nx * r1, y - ny * r1)]
	d.polygon([(P(px), P(py)) for px, py in poly], fill=color)
	d.ellipse([P(x - r1), P(y - r1), P(x + r1), P(y + r1)], fill=color)
	d.ellipse([P(ex - r2), P(ey - r2), P(ex + r2), P(ey + r2)], fill=color)


def pinball():
	img, d = base((70, 30, 120), (25, 10, 60))
	for cx, cy, c in ((48, 48, (255, 90, 160)), (102, 44, (90, 200, 255)), (75, 78, (255, 210, 60))):
		d.ellipse([P(cx - 15), P(cy - 15), P(cx + 15), P(cy + 15)], fill=c)
		d.ellipse([P(cx - 8), P(cy - 8), P(cx + 8), P(cy + 8)], fill=(255, 255, 255))
	flipper(d, 32, 118, 40, 22, (240, 70, 70))
	flipper(d, 118, 118, 40, 158, (240, 70, 70))
	ball(d, 92, 100, 10, (215, 220, 230))
	return img


def card(d, x, y, w, h, suit, color, label):
	d.rounded_rectangle([P(x), P(y), P(x + w), P(y + h)], radius=P(8), fill=(250, 250, 245), outline=(40, 40, 40), width=P(1.5))
	f = ImageFont.truetype(BOLD, P(20))
	d.text((P(x + 7), P(y + 4)), label, font=f, fill=color)
	g = ImageFont.truetype(SANS, P(44))
	d.text((P(x + w / 2), P(y + h / 2 + 8)), suit, font=g, fill=color, anchor="mm")


def solitaire():
	img, d = base((20, 120, 60), (8, 70, 32))
	card(d, 22, 30, 66, 92, "♠", (25, 25, 25), "A")
	card(d, 62, 40, 66, 92, "♥", (210, 30, 40), "K")
	return img


def bubble():
	img, d = base((30, 90, 170), (12, 40, 90))
	colors = [(240, 70, 70), (70, 200, 90), (255, 210, 60), (80, 160, 255), (200, 90, 230)]
	r = 13
	for row in range(3):
		for col in range(4 - (row % 2)):
			cx = 30 + col * 2 * r + (r if row % 2 else 0) + 2
			cy = 30 + row * r * 1.75
			ball(d, cx, cy, r - 1, colors[(row * 3 + col * 2) % 5])
	d.line([P(75), P(128), P(96), P(92)], fill=(255, 255, 255), width=P(3))
	d.polygon([(P(99), P(86)), (P(90), P(94)), (P(100), P(98))], fill=(255, 255, 255))
	ball(d, 75, 128, 11, (255, 210, 60))
	return img


def sudoku():
	img, d = base((235, 240, 250), (190, 200, 225))
	x0, y0, s = 24, 24, 34
	f = ImageFont.truetype(BOLD, P(24))
	nums = {(0, 0): "5", (1, 1): "3", (2, 0): "9", (0, 2): "7", (2, 2): "1", (1, 0): "", (2, 1): "4"}
	for (cx, cy), n in nums.items():
		if n:
			d.text((P(x0 + cx * s + s / 2), P(y0 + cy * s + s / 2)), n, font=f, fill=(30, 50, 110) if n != "4" else (220, 80, 60), anchor="mm")
	for i in range(4):
		w = P(3) if i in (0, 3) else P(1.5)
		d.line([P(x0 + i * s), P(y0), P(x0 + i * s), P(y0 + 3 * s)], fill=(30, 40, 70), width=w)
		d.line([P(x0), P(y0 + i * s), P(x0 + 3 * s), P(y0 + i * s)], fill=(30, 40, 70), width=w)
	return img


def block(d, x, y, s, color):
	d.rectangle([P(x), P(y), P(x + s - 1), P(y + s - 1)], fill=color)
	light = tuple(min(255, c + 70) for c in color)
	dark = tuple(max(0, c - 70) for c in color)
	d.polygon([(P(x), P(y)), (P(x + s - 1), P(y)), (P(x + s - 5), P(y + 4)), (P(x + 4), P(y + 4))], fill=light)
	d.polygon([(P(x), P(y + s - 1)), (P(x + s - 1), P(y + s - 1)), (P(x + s - 5), P(y + s - 5)), (P(x + 4), P(y + s - 5))], fill=dark)


def blocks():
	img, d = base((40, 40, 60), (15, 15, 25))
	s = 20
	cells = [((2, 0), (240, 160, 40)), ((3, 0), (240, 160, 40)), ((3, 1), (240, 160, 40)), ((3, 2), (240, 160, 40)),
		((0, 4), (60, 190, 230)), ((1, 4), (60, 190, 230)), ((2, 4), (60, 190, 230)), ((3, 4), (60, 190, 230)),
		((0, 5), (230, 70, 80)), ((1, 5), (230, 70, 80)), ((1, 3), (120, 210, 80)), ((0, 3), (120, 210, 80)),
		((4, 5), (170, 90, 220)), ((5, 5), (170, 90, 220)), ((5, 4), (170, 90, 220)), ((4, 4), (170, 90, 220)),
		((2, 5), (230, 70, 80)), ((3, 5), (240, 220, 60))]
	for (cx, cy), c in cells:
		block(d, 15 + cx * s, 15 + cy * s, s, c)
	return img


def g2048():
	img, d = base((250, 248, 239), (205, 193, 180))
	d.rounded_rectangle([P(18), P(18), P(132), P(132)], radius=P(14), fill=(237, 194, 46))
	f = ImageFont.truetype(BOLD, P(36))
	d.text((P(75), P(75)), "2048", font=f, fill=(255, 255, 255), anchor="mm")
	return img


def gem(d, cx, cy, w, h, color):
	top = cy - h * 0.45
	mid = cy - h * 0.1
	bot = cy + h * 0.55
	outline = [(cx - w * 0.3, top), (cx + w * 0.3, top), (cx + w * 0.5, mid), (cx, bot), (cx - w * 0.5, mid)]
	d.polygon([(P(x), P(y)) for x, y in outline], fill=color)
	light = tuple(min(255, c + 90) for c in color)
	dark = tuple(max(0, c - 70) for c in color)
	d.polygon([(P(cx - w * 0.3), P(top)), (P(cx + w * 0.3), P(top)), (P(cx + w * 0.15), P(mid)), (P(cx - w * 0.15), P(mid))], fill=light)
	d.polygon([(P(cx + w * 0.15), P(mid)), (P(cx + w * 0.5), P(mid)), (P(cx), P(bot))], fill=dark)
	d.line([(P(cx - w * 0.15), P(mid)), (P(cx), P(bot))], fill=light, width=P(1.5))


def diamond():
	img, d = base((110, 75, 45), (50, 32, 20))
	for x, y in ((18, 108), (40, 120), (118, 112), (104, 126)):
		d.ellipse([P(x - 12), P(y - 9), P(x + 12), P(y + 9)], fill=(140, 120, 100))
	gem(d, 75, 68, 90, 80, (60, 200, 240))
	for x, y in ((30, 30), (122, 40)):
		d.line([P(x - 6), P(y), P(x + 6), P(y)], fill=(255, 255, 255), width=P(2))
		d.line([P(x), P(y - 6), P(x), P(y + 6)], fill=(255, 255, 255), width=P(2))
	return img


def runner():
	img, d = base((190, 200, 170), (150, 160, 130))
	ink = (40, 45, 35)
	d.rectangle([P(10), P(118), P(140), P(122)], fill=ink)
	d.rectangle([P(88), P(118), P(110), P(122)], fill=(150, 160, 130))
	# little running figure
	d.ellipse([P(52), P(28), P(70), P(46)], fill=ink)
	d.line([P(60), P(46), P(54), P(80)], fill=ink, width=P(7))
	d.line([P(57), P(56), P(76), P(66)], fill=ink, width=P(5))
	d.line([P(57), P(56), P(40), P(62)], fill=ink, width=P(5))
	d.line([P(54), P(80), P(70), P(96)], fill=ink, width=P(6))
	d.line([P(70), P(96), P(66), P(114)], fill=ink, width=P(6))
	d.line([P(54), P(80), P(40), P(100)], fill=ink, width=P(6))
	d.line([P(40), P(100), P(28), P(104)], fill=ink, width=P(6))
	# coin and a flying shot
	d.ellipse([P(100), P(36), P(120), P(56)], outline=ink, width=P(4))
	d.rounded_rectangle([P(104), P(84), P(132), P(94)], radius=P(5), fill=ink)
	return img


def snake():
	img, d = base((40, 110, 60), (14, 50, 26))
	body = (100, 210, 95)
	dark = (30, 100, 40)
	path = [(28, 112), (28, 74), (74, 74), (74, 112), (118, 112), (118, 50), (80, 50)]
	for w, c in ((22, dark), (17, body)):
		d.line([(P(x), P(y)) for x, y in path], fill=c, width=P(w), joint="curve")
		for x, y in path[:-1]:
			d.ellipse([P(x - w / 2), P(y - w / 2), P(x + w / 2), P(y + w / 2)], fill=c)
	# head at the end of the path, facing left
	d.ellipse([P(64), P(38), P(92), P(62)], fill=dark)
	d.ellipse([P(66), P(40), P(90), P(60)], fill=body)
	for ey in (45, 55):
		d.ellipse([P(70), P(ey - 3), P(76), P(ey + 3)], fill=(255, 255, 255))
		d.ellipse([P(70), P(ey - 1.5), P(73), P(ey + 1.5)], fill=(20, 20, 20))
	# apple
	d.ellipse([P(26), P(24), P(50), P(48)], fill=(225, 45, 50))
	d.line([P(38), P(26), P(41), P(17)], fill=(90, 60, 30), width=P(3))
	d.ellipse([P(41), P(15), P(52), P(23)], fill=(70, 170, 60))
	return img


def four():
	img, d = base((40, 90, 210), (18, 45, 130))
	cols = [[1, 2, 1], [2, 1], [1, 2, 2, 1], [2, 1, 1], [1]]
	colors = {1: (230, 50, 55), 2: (250, 205, 40)}
	s = 22
	for c in range(5):
		for r in range(5):
			cx, cy = 31 + c * s, 119 - r * s
			v = cols[c][r] if r < len(cols[c]) else 0
			fill = colors[v] if v else (10, 25, 80)
			d.ellipse([P(cx - 9), P(cy - 9), P(cx + 9), P(cy + 9)], fill=fill)
	return img


def maze_icon():
	img, d = base((24, 34, 110), (8, 12, 50))
	edge = (100, 150, 255)
	for box in ((14, 14, 62, 40), (88, 14, 136, 40), (14, 110, 136, 136), (62, 62, 88, 88)):
		d.rounded_rectangle([P(box[0]), P(box[1]), P(box[2]), P(box[3])], radius=P(4), outline=edge, width=P(3))
	for x in range(28, 130, 16):
		d.polygon([(P(x - 4), P(99)), (P(x + 4), P(99)), (P(x + 1), P(92))], fill=(255, 215, 80))
	# mouse
	grey = (200, 200, 210)
	d.ellipse([P(20), P(54), P(52), P(80)], fill=grey)
	d.polygon([(P(46), P(57)), (P(62), P(67)), (P(46), P(77))], fill=grey)
	d.ellipse([P(26), P(44), P(42), P(60)], fill=(250, 160, 175))
	d.ellipse([P(42), P(60), P(47), P(65)], fill=(20, 20, 20))
	d.line([(P(22), P(70)), (P(10), P(62))], fill=(250, 160, 175), width=P(3))
	# cat face
	orange, dark = (235, 135, 40), (150, 80, 20)
	d.polygon([(P(98), P(56)), (P(102), P(44)), (P(110), P(54))], fill=dark)
	d.polygon([(P(132), P(56)), (P(128), P(44)), (P(120), P(54))], fill=dark)
	d.ellipse([P(96), P(48), P(134), P(82)], fill=orange)
	for x in (108, 122):
		d.ellipse([P(x - 4), P(58), P(x + 4), P(68)], fill=(255, 255, 255))
		d.ellipse([P(x - 4), P(61), P(x), P(65)], fill=(40, 120, 40))
	return img


def invaders_icon():
	img, d = base((20, 20, 60), (4, 4, 20))
	for x, y in ((20, 20), (120, 30), (40, 110), (130, 100), (75, 15)):
		d.ellipse([P(x - 1.5), P(y - 1.5), P(x + 1.5), P(y + 1.5)], fill=(220, 220, 255))
	# two jellyfish creatures
	for cx in (48, 102):
		d.chord([P(cx - 20), P(26), P(cx + 20), P(66)], 180, 360, fill=(90, 220, 255))
		d.rectangle([P(cx - 20), P(45), P(cx + 20), P(48)], fill=(90, 220, 255))
		for i, x in enumerate((-14, -5, 5, 14)):
			d.line([(P(cx + x), P(48)), (P(cx + x + (3 if i % 2 else -3)), P(56)), (P(cx + x), P(63))], fill=(30, 120, 170), width=P(3))
		for x in (-7, 7):
			d.ellipse([P(cx + x - 3), P(34), P(cx + x + 3), P(41)], fill=(255, 255, 255))
	# ship and shot
	d.rectangle([P(73), P(74), P(77), P(92)], fill=(255, 255, 160))
	d.polygon([(P(48), P(136)), (P(62), P(116)), (P(88), P(116)), (P(102), P(136))], fill=(80, 140, 230))
	d.polygon([(P(75), P(98)), (P(83), P(114)), (P(83), P(136)), (P(67), P(136)), (P(67), P(114))], fill=(225, 230, 245))
	d.ellipse([P(71), P(108), P(79), P(119)], fill=(70, 200, 255))
	return img


def chess_icon():
	img, d = base((120, 85, 50), (60, 40, 22))
	light, dark = (238, 216, 176), (176, 128, 86)
	s = 30
	for r in range(4):
		for c in range(4):
			d.rectangle([P(15 + c * s), P(15 + r * s), P(15 + (c + 1) * s), P(15 + (r + 1) * s)], fill=light if (r + c) % 2 == 0 else dark)
	f = ImageFont.truetype(SANS, P(64))
	d.text((P(55), P(80)), "\u265e", font=f, fill=(250, 250, 245), anchor="mm", stroke_width=P(1.5), stroke_fill=(30, 30, 30))
	d.text((P(100), P(84)), "\u265a", font=f, fill=(35, 35, 40), anchor="mm", stroke_width=P(1.5), stroke_fill=(225, 225, 225))
	return img


def backgammon_icon():
	img, d = base((22, 92, 60), (12, 56, 36))
	for i in range(5):
		x = 14 + i * 25
		color = (230, 205, 160) if i % 2 == 0 else (165, 45, 40)
		d.polygon([(P(x), P(14)), (P(x + 22), P(14)), (P(x + 11), P(70))], fill=color)
	for k in range(3):
		d.ellipse([P(15), P(110 - k * 20), P(37), P(132 - k * 20)], fill=(240, 235, 220), outline=(150, 140, 120), width=P(1.5))
	for k in range(2):
		d.ellipse([P(40), P(110 - k * 20), P(62), P(132 - k * 20)], fill=(45, 40, 40), outline=(10, 10, 10), width=P(1.5))
	for x, y, n in ((78, 86, 5), (106, 100, 3)):
		d.rounded_rectangle([P(x), P(y), P(x + 30), P(y + 30)], radius=P(5), fill=(250, 250, 245), outline=(40, 40, 40), width=P(1.5))
		spots = {5: [(1, 1), (1, 3), (2, 2), (3, 1), (3, 3)], 3: [(1, 1), (2, 2), (3, 3)]}[n]
		for a, b in spots:
			cx, cy = x + 30 * a / 4.0, y + 30 * b / 4.0
			d.ellipse([P(cx - 2.8), P(cy - 2.8), P(cx + 2.8), P(cy + 2.8)], fill=(20, 20, 20))
	return img


def bowling_icon():
	img, d = base((60, 40, 110), (20, 12, 50))
	# lane in perspective
	d.polygon([(P(52), P(20)), (P(98), P(20)), (P(136), P(140)), (P(14), P(140))], fill=(214, 168, 110))
	for x0, x1 in ((60, 30), (75, 75), (90, 120)):
		d.line([(P(x0), P(20)), (P(x1), P(140))], fill=(190, 145, 90), width=P(1))
	# pins
	for x, y, s in ((60, 28, 0.8), (75, 28, 0.8), (90, 28, 0.8), (67, 38, 0.9), (83, 38, 0.9), (75, 48, 1.0)):
		w, h = 6 * s, 20 * s
		d.ellipse([P(x - w), P(y), P(x + w), P(y + h)], fill=(245, 245, 245))
		d.ellipse([P(x - w * 0.6), P(y - h * 0.35), P(x + w * 0.6), P(y + h * 0.15)], fill=(245, 245, 245))
		d.rectangle([P(x - w * 0.6), P(y + h * 0.12), P(x + w * 0.6), P(y + h * 0.2)], fill=(210, 30, 40))
	# ball
	d.ellipse([P(52), P(88), P(98), P(134)], fill=(30, 60, 160))
	d.ellipse([P(60), P(96), P(72), P(106)], fill=(140, 180, 255))
	for x, y in ((74, 102), (84, 102), (79, 112)):
		d.ellipse([P(x - 3), P(y - 3), P(x + 3), P(y + 3)], fill=(10, 15, 40))
	return img


def billiards_icon():
	img, d = base((22, 110, 70), (12, 70, 44))
	d.rounded_rectangle([P(8), P(8), P(142), P(142)], radius=P(22), outline=(96, 52, 24), width=P(9))
	for x, y in ((18, 18), (132, 18), (18, 132), (132, 132)):
		d.ellipse([P(x - 9), P(y - 9), P(x + 9), P(y + 9)], fill=(8, 8, 8))
	colors = ((240, 200, 30), (30, 70, 200), (210, 40, 40), (20, 20, 20), (240, 120, 30), (30, 130, 60))
	spots = ((96, 66), (110, 58), (110, 74), (124, 50), (124, 66), (124, 82))
	for (x, y), c in zip(spots, colors):
		d.ellipse([P(x - 8), P(y - 8), P(x + 8), P(y + 8)], fill=c)
		d.ellipse([P(x - 4.5), P(y - 6), P(x - 1), P(y - 2.5)], fill=(255, 255, 255))
	d.ellipse([P(36), P(92), P(54), P(110)], fill=(245, 243, 232))
	d.line([(P(30), P(116)), (P(6), P(140))], fill=(200, 160, 100), width=P(5))
	for i in range(5):
		x, y = 56 + i * 8, 92 - i * 5
		d.ellipse([P(x - 1.5), P(y - 1.5), P(x + 1.5), P(y + 1.5)], fill=(255, 255, 255))
	return img


def lastcard_icon():
	img, d = base((20, 110, 55), (8, 60, 30))
	colours = ((40, 100, 210), (40, 155, 70), (240, 185, 25), (215, 45, 45))
	f = ImageFont.truetype(BOLD, P(30))
	for i, c in enumerate(colours):
		card = Image.new("RGBA", (P(60), P(90)), (0, 0, 0, 0))
		cd = ImageDraw.Draw(card)
		cd.rounded_rectangle([0, 0, P(60) - 1, P(90) - 1], radius=P(7), fill=(250, 250, 248))
		cd.rounded_rectangle([P(4), P(4), P(56), P(86)], radius=P(5), fill=c)
		cd.ellipse([P(10), P(25), P(50), P(65)], fill=(250, 250, 248))
		cd.text((P(30), P(45)), ("7", "+2", "3", "1")[i], font=f, fill=c, anchor="mm")
		card = card.rotate(30 - i * 20, resample=Image.BICUBIC, expand=True)
		img.alpha_composite(card, (P(8 + i * 22), P(18 + abs(i - 1.5) * 6)))
	return img


def seabattle_icon():
	img, d = base((30, 110, 175), (10, 45, 90))
	for i in range(5):
		y = 104 + i * 9
		d.arc([P(4), P(y - 6), P(146), P(y + 10)], 200, 340, fill=(150, 205, 240), width=P(2))
	hull = [(P(16), P(88)), (P(134), P(88)), (P(120), P(110)), (P(30), P(110))]
	d.polygon(hull, fill=(150, 158, 168))
	d.rectangle([P(46), P(70), P(100), P(88)], fill=(185, 190, 198))
	d.rectangle([P(62), P(52), P(84), P(70)], fill=(200, 205, 212))
	d.rectangle([P(70), P(36), P(74), P(52)], fill=(90, 95, 105))
	d.line([(P(100), P(78)), (P(124), P(72))], fill=(70, 75, 85), width=P(4))
	for k, c in ((1.0, (230, 60, 20)), (0.6, (255, 170, 30)), (0.3, (255, 240, 150))):
		pts = []
		for i in range(16):
			r = (22 if i % 2 == 0 else 12) * k
			a = math.pi * i / 8
			pts.append((P(36 + math.cos(a) * r), P(40 + math.sin(a) * r)))
		d.polygon(pts, fill=c)
	return img


def balloon_icon():
	img, d = base((110, 180, 240), (200, 230, 250))
	d.polygon([(P(0), P(150)), (P(0), P(122)), (P(40), P(108)), (P(80), P(120)), (P(120), P(104)), (P(150), P(116)), (P(150), P(150))], fill=(100, 170, 100))
	cx, cy, r = 75, 52, 34
	pts = []
	for i in range(0, 361, 6):
		a = math.radians(i)
		x, y = cx + math.sin(a) * r, cy - math.cos(a) * r
		if math.cos(a) < 0:
			t = -math.cos(a)
			x, y = cx + math.sin(a) * r * (1 - 0.62 * t ** 1.6), cy + t * (r + 8)
		pts.append((P(x), P(y)))
	d.polygon(pts, fill=(220, 50, 50))
	d.polygon([(P(64), P(20)), (P(75), P(18)), (P(78), P(93)), (P(72), P(93))], fill=(255, 210, 60))
	d.line([(P(66), P(92)), (P(68), P(104))], fill=(70, 50, 30), width=P(2))
	d.line([(P(84), P(92)), (P(82), P(104))], fill=(70, 50, 30), width=P(2))
	d.rounded_rectangle([P(66), P(104), P(84), P(118)], radius=P(2), fill=(170, 120, 60))
	for x, y in ((112, 40), (124, 62)):
		d.ellipse([P(x - 8), P(y - 8), P(x + 8), P(y + 8)], fill=(240, 180, 30), outline=(160, 100, 10), width=P(2))
	return img


def minigolf_icon():
	img, d = base((40, 120, 60), (20, 70, 36))
	d.polygon([(P(18), P(40)), (P(132), P(28)), (P(140), P(120)), (P(24), P(132))], fill=(84, 178, 90), outline=(150, 100, 56), width=P(5))
	d.ellipse([P(96), P(50), P(114), P(68)], fill=(24, 30, 26), outline=(230, 240, 230), width=P(2))
	d.line([(P(107), P(58)), (P(107), P(14))], fill=(240, 240, 240), width=P(3))
	d.polygon([(P(108), P(14)), (P(132), P(22)), (P(108), P(30))], fill=(230, 50, 50))
	d.ellipse([P(40), P(92), P(58), P(110)], fill=(250, 250, 250), outline=(160, 160, 170), width=P(1))
	for i in range(5):
		x, y = 62 + i * 8, 88 - i * 6
		d.ellipse([P(x - 2), P(y - 2), P(x + 2), P(y + 2)], fill=(255, 255, 255))
	return img


def mahjong_icon():
	img, d = base((40, 110, 80), (16, 60, 40))
	for k, (x, y) in enumerate(((28, 40), (72, 40), (50, 26))):
		d.rounded_rectangle([P(x + 4), P(y + 6), P(x + 48), P(y + 70)], radius=P(6), fill=(30, 90, 60))
		d.rounded_rectangle([P(x), P(y), P(x + 44), P(y + 64)], radius=P(6), fill=(252, 248, 236), outline=(150, 140, 120), width=P(1))
	d.ellipse([P(58), P(38), P(86), P(66)], fill=(250, 250, 245), outline=(200, 40, 40), width=P(3))
	d.ellipse([P(66), P(46), P(78), P(58)], fill=(200, 40, 40))
	for i in range(3):
		d.rounded_rectangle([P(62 + i * 8), P(70), P(67 + i * 8), P(84)], radius=P(2), fill=(30, 130, 60))
	return img


def dots_icon():
	img, d = base((24, 30, 56), (10, 14, 30))
	c = 30
	for i in range(5):
		d.line([(P(15 + i * c), P(15)), (P(15 + i * c), P(135))], fill=(60, 70, 100), width=P(1))
		d.line([(P(15), P(15 + i * c)), (P(135), P(15 + i * c))], fill=(60, 70, 100), width=P(1))
	def cell(x, y):
		return P(15 + x * c + c / 2.0), P(15 + y * c + c / 2.0)
	for colour, path in (((229, 57, 53), [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2)]), ((30, 136, 229), [(0, 1), (0, 2), (0, 3), (1, 3), (2, 3), (3, 3)]),
			((253, 216, 53), [(3, 0), (3, 1), (3, 2)])):
		d.line([cell(*p) for p in path], fill=colour, width=P(10), joint="curve")
		for p in (path[0], path[-1]):
			x, y = cell(*p)
			d.ellipse([x - P(11), y - P(11), x + P(11), y + P(11)], fill=colour)
	return img


def slide_icon():
	img, d = base((50, 70, 110), (20, 28, 50))
	n = 0
	for r in range(3):
		for c in range(3):
			n += 1
			if n == 9:
				continue
			x, y = 18 + c * 39, 18 + r * 39
			d.rounded_rectangle([P(x), P(y), P(x + 35), P(y + 35)], radius=P(5), fill=(70, 130, 210))
			f = ImageFont.truetype(BOLD, P(22))
			s = str(n if n != 8 else 8)
			box = d.textbbox((0, 0), s, font=f)
			d.text((P(x + 17.5) - (box[2] - box[0]) / 2 - box[0], P(y + 17.5) - (box[3] - box[1]) / 2 - box[1]), s, font=f, fill=(255, 255, 255))
	d.line([(P(98), P(113)), (P(118), P(113))], fill=(255, 210, 60), width=P(4))
	d.polygon([(P(118), P(105)), (P(128), P(113)), (P(118), P(121))], fill=(255, 210, 60))
	return img


def hockey_icon():
	img, d = base((220, 236, 246), (180, 200, 220))
	d.line([(P(75), P(8)), (P(75), P(142))], fill=(210, 60, 60), width=P(3))
	d.ellipse([P(50), P(50), P(100), P(100)], outline=(210, 60, 60), width=P(3))
	d.ellipse([P(18), P(52), P(64), P(98)], fill=(220, 50, 50), outline=(140, 20, 20), width=P(3))
	d.ellipse([P(31), P(65), P(51), P(85)], fill=(240, 90, 90), outline=(140, 20, 20), width=P(2))
	d.ellipse([P(88), P(40), P(114), P(66)], fill=(30, 30, 36))
	for k in range(3):
		d.line([(P(80 - k * 6), P(70 + k * 5)), (P(92 - k * 6), P(62 + k * 5))], fill=(120, 130, 150), width=P(2))
	return img


def other():
	"""Installed game from another plugin: a simple game pad."""
	img, d = base((70, 80, 110), (30, 35, 55))
	pad = (225, 230, 240)
	d.rounded_rectangle([P(18), P(50), P(132), P(104)], radius=P(26), fill=pad)
	d.ellipse([P(14), P(70), P(60), P(124)], fill=pad)
	d.ellipse([P(90), P(70), P(136), P(124)], fill=pad)
	ink = (50, 55, 75)
	d.rectangle([P(36), P(70), P(46), P(98)], fill=ink)
	d.rectangle([P(27), P(79), P(55), P(89)], fill=ink)
	for cx, cy, c in ((104, 72, (230, 70, 80)), (118, 84, (70, 190, 90)), (104, 96, (80, 150, 255)), (90, 84, (240, 200, 50))):
		d.ellipse([P(cx - 6), P(cy - 6), P(cx + 6), P(cy + 6)], fill=c)
	return img


def frame():
	w, h = TILE[0] * SS, TILE[1] * SS
	img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.rounded_rectangle([0, 0, w - 1, h - 1], radius=P(20), fill=(90, 150, 255, 70), outline=(140, 200, 255, 255), width=P(4))
	return img


ICONS = {"pinball": pinball, "solitaire": solitaire, "bubble": bubble, "sudoku": sudoku, "blocks": blocks,
	"2048": g2048, "mine": diamond, "runner": runner, "snake": snake, "four": four, "maze": maze_icon, "invaders": invaders_icon, "chess": chess_icon, "backgammon": backgammon_icon, "bowling": bowling_icon, "billiards": billiards_icon, "lastcard": lastcard_icon, "seabattle": seabattle_icon, "balloon": balloon_icon, "minigolf": minigolf_icon, "mahjong": mahjong_icon, "dots": dots_icon, "slide": slide_icon, "hockey": hockey_icon, "other": other}


def save(img, size, path):
	img.resize(size, Image.LANCZOS).save(path, optimize=True)


def main():
	pics = dict((name, fn()) for name, fn in ICONS.items())
	sel = frame()
	# only wqhd: the plugin makes hd and fhd copies when it runs (plugin/imageload.py)
	for name, s in (("wqhd", 2.0),):
		outdir = os.path.join(OUT, name, "menu")
		os.makedirs(outdir, exist_ok=True)
		n = int(round(ICON * s))
		for key, img in pics.items():
			save(img, (n, n), os.path.join(outdir, "%s.png" % key))
		save(sel, (int(round(TILE[0] * s)), int(round(TILE[1] * s))), os.path.join(outdir, "select.png"))
	print("menu icons written")


if __name__ == "__main__":
	main()
