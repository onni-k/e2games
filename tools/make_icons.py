#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the start menu icons and selection frame (see vector.py).
# All pictures are drawn here from simple shapes - original artwork.
# The newer games use their own pictures (tools/make_suite.py first).
# Usage: python3 tools/make_icons.py
import math
import os

import vector
from vector import Image, ImageChops, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "src", "E2games", "images")
SS = 4                      # supersampling
ICON = 150                  # icon size at 1280x720
TILE = (250, 220)           # selection frame size at 1280x720
BOLD, SANS = "DejaVuSans-Bold.ttf", "DejaVuSans.ttf"
K = ICON * SS


def P(x):
	"""Icon units (0..150) to supersampled pixels."""
	return int(round(x * SS))


def tile():
	"""The shape of an icon, as a mask."""
	mask = Image.new("L", (K, K), 0)
	ImageDraw.Draw(mask).rounded_rectangle([0, 0, K - 1, K - 1], radius=P(26), fill=255)
	return mask


def base(top, bottom):
	"""Rounded square with a vertical gradient."""
	img = Image.new("RGBA", (K, K), (0, 0, 0, 0))
	grad = Image.new("RGBA", (K, K))
	gd = ImageDraw.Draw(grad)
	for y in range(K):
		t = y / (K - 1)
		gd.line([(0, y), (K, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)) + (255,))
	img.paste(grad, (0, 0), tile())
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


def arrows_icon():
	img, d = base((238, 242, 247), (200, 210, 224))
	line = (52, 70, 94)
	for pts, head in (([(30, 120), (30, 60), (80, 60)], "r"), ([(60, 30), (120, 30), (120, 110)], "d"), ([(110, 130), (60, 130)], "l")):
		d.line([(P(x), P(y)) for x, y in pts], fill=line if head != "d" else (255, 140, 26), width=P(7), joint="curve")
		x, y = pts[-1]
		tri = {"r": [(x + 14, y), (x - 2, y - 11), (x - 2, y + 11)], "d": [(x, y + 14), (x - 11, y - 2), (x + 11, y - 2)],
			"l": [(x - 14, y), (x + 2, y - 11), (x + 2, y + 11)]}[head]
		d.polygon([(P(a), P(b)) for a, b in tri], fill=line if head != "d" else (255, 140, 26))
	return img


def domino_icon():
	img, d = base((30, 110, 84), (14, 70, 52))
	spots = {1: [(1, 1)], 3: [(0, 0), (1, 1), (2, 2)], 5: [(0, 0), (2, 0), (1, 1), (0, 2), (2, 2)], 6: [(0, 0), (0, 1), (0, 2), (2, 0), (2, 1), (2, 2)]}

	def tile(x, y, a, b):
		d.rounded_rectangle([P(x), P(y), P(x + 44), P(y + 88)], radius=P(8), fill=(252, 248, 236), outline=(60, 50, 40), width=P(2))
		d.line([(P(x + 7), P(y + 44)), (P(x + 37), P(y + 44))], fill=(120, 110, 95), width=P(2))
		for k, value in enumerate((a, b)):
			for gx, gy in spots[value]:
				cx, cy = x + 10 + gx * 12, y + 10 + k * 44 + gy * 12
				d.ellipse([P(cx - 4), P(cy - 4), P(cx + 4), P(cy + 4)], fill=(35, 35, 35))
	tile(30, 36, 6, 3)
	tile(84, 56, 5, 1)
	return img


def sweeper_icon():
	img, d = base((60, 72, 96), (30, 38, 54))
	for gy in range(3):
		for gx in range(3):
			x, y = 20 + gx * 38, 20 + gy * 38
			opened = (gx, gy) in ((0, 0), (1, 0), (0, 1), (0, 2), (2, 2))
			d.rounded_rectangle([P(x), P(y), P(x + 34), P(y + 34)], radius=P(5), fill=(222, 228, 236) if opened else (80, 122, 174))
	font = ImageFont.truetype(BOLD, P(26))
	d.text((P(37 + 38), P(37)), "1", font=font, fill=(30, 90, 220), anchor="mm")
	d.text((P(37), P(37 + 38)), "2", font=font, fill=(30, 140, 60), anchor="mm")
	cx, cy, r = 37 + 76, 37 + 76, 9
	for k in range(8):
		a = k * math.pi / 4
		d.line([(P(cx + math.cos(a) * 4), P(cy + math.sin(a) * 4)), (P(cx + math.cos(a) * 14), P(cy + math.sin(a) * 14))], fill=(25, 25, 30), width=P(3))
	d.ellipse([P(cx - r), P(cy - r), P(cx + r), P(cy + r)], fill=(25, 25, 30))
	d.polygon([(P(73), P(64)), (P(93), P(72)), (P(73), P(80))], fill=(235, 50, 40))
	d.rectangle([P(70), P(62), P(73), P(90)], fill=(40, 40, 40))
	d.rectangle([P(63), P(88), P(82), P(91)], fill=(40, 40, 40))
	return img


def codebreak_icon():
	img, d = base((134, 100, 66), (90, 64, 40))
	colours = [(225, 50, 50), (245, 215, 40), (60, 170, 70), (40, 110, 225)]
	for row, order in enumerate(((0, 1, 2, 3), (2, 0, 3, 1))):
		y = 44 + row * 40
		for i, c in enumerate(order):
			x = 12 + i * 26
			d.ellipse([P(x), P(y), P(x + 24), P(y + 24)], fill=colours[c])
			d.ellipse([P(x + 5), P(y + 4), P(x + 11), P(y + 10)], fill=(255, 255, 255, 140))
		for k in range(4):
			px_, py_ = 119 + (k % 2) * 11, y + 2 + (k // 2) * 11
			col = (20, 20, 20) if k < row + 1 else (245, 245, 245)
			d.ellipse([P(px_), P(py_), P(px_ + 8), P(py_ + 8)], fill=col)
	return img


def knight_icon():
	img, d = base((40, 36, 84), (14, 14, 36))
	d.ellipse([P(96), P(18), P(128), P(50)], fill=(244, 240, 214))
	# a grave and the ground
	d.rectangle([P(0), P(122), P(150), P(150)], fill=(66, 52, 44))
	d.rectangle([P(0), P(118), P(150), P(126)], fill=(70, 120, 60))
	d.rounded_rectangle([P(98), P(80), P(130), P(124)], radius=P(14), fill=(140, 140, 152), outline=(84, 84, 98), width=P(2))
	d.line([(P(114), P(92)), (P(114), P(110))], fill=(84, 84, 98), width=P(2))
	d.line([(P(106), P(98)), (P(122), P(98))], fill=(84, 84, 98), width=P(2))
	# the knight's helmet with its plume and a lance
	d.line([(P(18), P(112)), (P(96), P(56))], fill=(150, 104, 60), width=P(5))
	d.polygon([(P(92), P(52)), (P(108), P(44)), (P(100), P(62))], fill=(200, 208, 222))
	d.ellipse([P(26), P(50), P(76), P(100)], fill=(178, 188, 204), outline=(26, 24, 34), width=P(2))
	d.rectangle([P(48), P(70), P(76), P(76)], fill=(26, 24, 34))
	d.polygon([(P(40), P(54)), (P(28), P(30)), (P(12), P(38)), (P(16), P(62))], fill=(214, 40, 46))
	return img


def wanderers_icon():
	img, d = base((30, 34, 60), (10, 12, 24))
	# ground with a stair of bricks and the door home
	d.rectangle([P(0), P(118), P(150), P(150)], fill=(120, 82, 48))
	d.rectangle([P(0), P(114), P(150), P(120)], fill=(84, 160, 60))
	for i in range(4):
		d.rectangle([P(70 + i * 12), P(108 - i * 8), P(86 + i * 12), P(114 - i * 8)], fill=(200, 160, 100), outline=(60, 40, 24))
	d.rectangle([P(112), P(56), P(140), P(86)], fill=(220, 200, 160), outline=(100, 80, 60), width=P(2))
	d.polygon([(P(108), P(58)), (P(126), P(40)), (P(144), P(58))], fill=(170, 50, 40))
	d.rounded_rectangle([P(119), P(66), P(133), P(86)], radius=P(6), fill=(255, 210, 100))

	def gnome(x, y, s=1.0):
		d.rectangle([P(x - 6 * s), P(y - 16 * s), P(x + 6 * s), P(y)], fill=(48, 110, 210), outline=(20, 16, 24), width=P(1))
		d.ellipse([P(x - 6 * s), P(y - 28 * s), P(x + 6 * s), P(y - 16 * s)], fill=(246, 204, 164), outline=(20, 16, 24), width=P(1))
		d.pieslice([P(x - 4 * s), P(y - 24 * s), P(x + 6 * s), P(y - 12 * s)], 0, 180, fill=(240, 240, 236))
		d.polygon([(P(x - 7 * s), P(y - 25 * s)), (P(x + 7 * s), P(y - 25 * s)), (P(x - 2 * s), P(y - 44 * s))], fill=(220, 44, 40), outline=(20, 16, 24))
	gnome(28, 114)
	gnome(52, 114, 0.9)
	gnome(96, 92, 0.9)
	return img


def rings_icon():
	img, d = base((70, 52, 40), (40, 28, 20))
	colours = [(230, 60, 60), (250, 200, 40), (60, 180, 80), (50, 120, 230)]
	cx, cy = 75, 75
	for k, r in enumerate((22, 42, 62)):
		d.ellipse([P(cx - r - 6), P(cy - r - 6), P(cx + r + 6), P(cy + r + 6)], outline=(36, 26, 20), width=P(10))
		for j in range(8 if k else 6):
			n = 8 if k else 6
			a = math.radians(-90 + j * 360.0 / n + (12 if k == 1 else 0))
			x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
			c = colours[(j + (1 if k == 1 else 0)) % 4]
			d.ellipse([P(x - 7), P(y - 7), P(x + 7), P(y + 7)], fill=c, outline=(30, 20, 16), width=P(1))
	d.ellipse([P(cx - 10), P(cy - 10), P(cx + 10), P(cy + 10)], fill=(200, 160, 100))
	return img


def hexsort_icon():
	img, d = base((40, 46, 80), (20, 24, 44))
	colours = [(226, 64, 60), (246, 212, 50), (56, 112, 226), (70, 180, 80)]

	def hexagon(cx, cy, r):
		return [(P(cx + r * math.cos(math.radians(a))), P(cy + r * math.sin(math.radians(a)))) for a in (-90, -30, 30, 90, 150, 210)]
	for (cx, cy), stack in (((48, 100), (0, 0, 1)), ((102, 100), (2, 2)), ((75, 62), (3, 1, 1, 1))):
		for k, c in enumerate(stack):
			y = cy - k * 7
			dark = tuple(int(v * 0.55) for v in colours[c])
			d.polygon(hexagon(cx, y + 5, 24), fill=dark)
			d.polygon(hexagon(cx, y, 24), fill=colours[c], outline=(20, 20, 30))
	return img


def scene(top, bottom, *pictures):
	"""An icon made of the pictures of the game: (file, middle x, middle y, height, angle)."""
	img, d = base(top, bottom)
	layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
	for name, x, y, h, angle in pictures:
		pic = Image.open(name + ".png")
		pic = pic.resize((P(h * pic.size[0] / pic.size[1]), P(h)), Image.LANCZOS).rotate(angle, Image.BICUBIC, expand=True)
		layer.alpha_composite(pic, (max(0, P(x) - pic.size[0] // 2), max(0, P(y) - pic.size[1] // 2)))
	layer.putalpha(ImageChops.multiply(layer.getchannel("A"), tile()))
	img.alpha_composite(layer)
	return img


NAVY, DEEP = (44, 66, 124), (18, 28, 60)
FELT, FELT_DARK = (26, 124, 78), (10, 66, 42)
SCENES = {
	"maumau": (FELT, FELT_DARK, ("cards/c07h", 44, 82, 84, 18), ("cards/c08s", 106, 82, 84, -18), ("cards/c11d", 75, 74, 92, 0)),
	"roulette": (FELT, FELT_DARK, ("roulette/wheel", 75, 75, 118, 0), ("roulette/ball", 75, 37, 12, 0)),
	"barricade": (NAVY, DEEP, ("barricade/red", 40, 96, 48, 0), ("barricade/wall", 75, 56, 52, 0), ("barricade/blue", 110, 96, 48, 0), ("barricade/yellow", 75, 112, 48, 0)),
	"reversi": ((30, 140, 84), (12, 74, 46), ("reversi/black", 48, 48, 60, 0), ("reversi/white", 102, 48, 60, 0), ("reversi/white", 48, 102, 60, 0), ("reversi/black", 102, 102, 60, 0)),
	"bricks": (NAVY, DEEP, ("bricks/brick1", 42, 34, 23, 0), ("bricks/brick3", 97, 34, 23, 0), ("bricks/brick4", 53, 58, 23, 0), ("bricks/brick5", 108, 58, 23, 0), ("bricks/ball", 92, 90, 18, 0), ("bricks/bat1", 75, 120, 14, 0)),
	"darts": ((40, 60, 104), (16, 24, 52), ("darts/board_darts", 75, 75, 124, 0), ("darts/dart0", 86, 64, 40, 0), ("darts/dart1", 66, 84, 40, 0), ("darts/dart0", 92, 92, 40, 0)),
	"rope": ((120, 180, 228), (44, 104, 170), ("rope/icon", 75, 75, 150, 0)),
	"tennis": (NAVY, DEEP, ("tennis/bat0", 34, 92, 68, 0), ("tennis/bat1", 116, 56, 68, 0), ("tennis/ball", 82, 64, 22, 0), ("tennis/ball", 64, 76, 14, 0), ("tennis/ball", 50, 85, 9, 0)),
	"racing": ((60, 150, 80), (26, 88, 48), ("racing/road1_3", 75, 27, 15, 0), ("racing/road1_3", 75, 42, 15, 0), ("racing/road1_3", 75, 57, 15, 0), ("racing/road1_3", 75, 72, 15, 0), ("racing/road1_3", 75, 87, 15, 0), ("racing/road1_3", 75, 102, 15, 0),
		("racing/road1_3", 75, 117, 15, 0), ("racing/car1", 100, 50, 56, 0), ("racing/car0", 50, 62, 56, 0), ("racing/me", 76, 98, 64, 0)),
	"rummy": (FELT, FELT_DARK, ("cards/c05h", 40, 84, 80, 22), ("cards/c06h", 64, 74, 80, 7), ("cards/c07h", 88, 74, 80, -7), ("table/joker", 112, 84, 80, -22)),
	"spider": (FELT, FELT_DARK, ("cards/c13s", 52, 58, 78, 0), ("cards/c12s", 66, 76, 78, 0), ("cards/c11s", 80, 94, 78, 0), ("cards/c10s", 94, 108, 70, 0)),
	"nonogram": (NAVY, DEEP) + tuple(("nonogram/%s" % ("picture" if c == "#" else "empty"), 35 + 20 * (i % 5), 35 + 20 * (i // 5), 20, 0) for i, c in enumerate(".#.#." "#####" "#####" ".###." "..#..")),
	"schafkopf": ((60, 110, 170), (24, 52, 96), ("schafkopf/a4", 44, 82, 88, 16), ("schafkopf/h7", 106, 82, 88, -16), ("schafkopf/l4", 75, 74, 92, 0)),
	"skat": (FELT, FELT_DARK, ("cards/c11c", 36, 86, 78, 24), ("cards/c11s", 62, 74, 78, 8), ("cards/c11h", 88, 74, 78, -8), ("cards/c11d", 114, 86, 78, -24)),
	"wordtiles": ((160, 60, 56), (90, 26, 30), ("wordtiles/iconw", 48, 50, 50, 0), ("wordtiles/icono", 102, 50, 50, 0), ("wordtiles/iconr", 48, 104, 50, 0), ("wordtiles/icond", 102, 104, 50, 0)),
	"wordguess": (NAVY, DEEP, ("wordguess/right", 40, 50, 32, 0), ("wordguess/no", 75, 50, 32, 0), ("wordguess/near", 110, 50, 32, 0), ("wordguess/right", 40, 88, 32, 0), ("wordguess/right", 75, 88, 32, 0), ("wordguess/right", 110, 88, 32, 0)),
	"memory": (NAVY, DEEP, ("memory/back", 46, 52, 56, 8), ("menu/chess", 104, 52, 56, -8), ("menu/chess", 50, 106, 56, -6), ("memory/back", 106, 106, 56, 6)),
	"ristiseiska": (FELT, FELT_DARK, ("cards/c06c", 46, 76, 74, 16), ("cards/c08c", 104, 76, 74, -16), ("cards/c07c", 75, 70, 84, 0)),
	"mustamaija": (FELT, FELT_DARK, ("cards/c13s", 50, 82, 78, 18), ("cards/c01h", 100, 82, 78, -18), ("cards/c12s", 75, 72, 90, 0)),
	"crossout": (NAVY, DEEP, ("crossout/icon", 75, 75, 130, 0)),
	"crocs": ((92, 160, 72), (52, 112, 178), ("crocs/icon", 75, 75, 130, 0)),
	"blackjack": (FELT, FELT_DARK, ("cards/c01s", 58, 74, 92, 14), ("cards/c11h", 94, 80, 92, -10)),
	"jpoker": (FELT, FELT_DARK, ("cards/c13h", 44, 84, 80, 20), ("cards/c13s", 106, 84, 80, -20), ("jpoker/joker", 75, 74, 96, 0)),
	"dice": (NAVY, DEEP, ("dice/die5", 54, 56, 58, 14), ("dice/die6", 102, 72, 58, -12), ("dice/die3", 62, 110, 50, -6)),
	"same": (NAVY, DEEP) + tuple(("same/%s" % n, 39 + 24 * (i % 4), 39 + 24 * (i // 4), 24, 0) for i, n in enumerate(
		("s0", "s1", "s1", "s3", "s2", "m0", "m0", "s1", "s3", "m0", "m0", "s2", "s1", "s2", "s3", "s0"))),
	"checkers": ((150, 98, 56), (84, 52, 28), ("checkers/board", 75, 75, 300, 0), ("checkers/white", 54, 96, 48, 0), ("checkers/blackking", 96, 54, 48, 0)),
	"mill": ((206, 164, 108), (160, 116, 70), ("mill/board", 75, 75, 140, 0), ("mill/white", 27, 27, 28, 0), ("mill/white", 75, 27, 28, 0), ("mill/white", 123, 27, 28, 0),
		("mill/black", 75, 100, 28, 0), ("mill/black", 107, 75, 28, 0)),
	"halma": (NAVY, DEEP, ("halma/board", 75, 75, 106, 0), ("halma/red", 58, 84, 26, 0), ("halma/red", 75, 66, 26, 0), ("halma/blue", 94, 84, 26, 0)),
	"ludo": ((246, 232, 196), (214, 192, 146), ("ludo/red", 46, 50, 54, 0), ("ludo/blue", 104, 50, 54, 0), ("ludo/yellow", 46, 106, 54, 0), ("ludo/green", 104, 106, 54, 0), ("ludo/die6", 75, 77, 36, 10)),
	"sokoban": (NAVY, DEEP, ("sokoban/wall", 39, 39, 36, 0), ("sokoban/wall", 75, 39, 36, 0), ("sokoban/wall", 111, 39, 36, 0), ("sokoban/right", 39, 75, 36, 0), ("sokoban/box", 75, 75, 36, 0),
		("sokoban/goal", 111, 75, 36, 0), ("sokoban/wall", 39, 111, 36, 0), ("sokoban/done", 75, 111, 36, 0), ("sokoban/wall", 111, 111, 36, 0)),
	"tanks": ((40, 52, 104), (232, 146, 92), ("tanks/bang", 108, 46, 46, 0), ("tanks/barrel45", 62, 88, 74, 0), ("tanks/red", 60, 104, 40, 0)),
}


def quiz_icon():
	img, d = base((120, 70, 190), (54, 26, 104))
	d.ellipse([P(26), P(26), P(124), P(124)], fill=(255, 210, 60))
	d.ellipse([P(34), P(34), P(116), P(116)], fill=(70, 36, 128))
	d.text((P(75), P(76)), "?", font=ImageFont.truetype(BOLD, P(66)), fill=(255, 255, 255), anchor="mm")
	return img


def frame():
	w, h = TILE[0] * SS, TILE[1] * SS
	img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.rounded_rectangle([0, 0, w - 1, h - 1], radius=P(20), fill=(90, 150, 255, 70), outline=(140, 200, 255, 255), width=P(4))
	return img


def star():
	"""The mark of a favourite, at the corner of its tile."""
	n = 64 * SS
	img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
	points = []
	for k in range(10):
		r = n * (0.47 if k % 2 == 0 else 0.2)
		a = math.radians(-90 + k * 36)
		points.append((n / 2 + r * math.cos(a), n * 0.52 + r * math.sin(a)))
	d = ImageDraw.Draw(img)
	d.polygon(points, fill=(255, 210, 60, 255))
	d.line(points + points[:2], fill=(120, 80, 0, 255), width=2 * SS, joint="curve")
	return img


ICONS = {"pinball": pinball, "solitaire": solitaire, "bubble": bubble, "sudoku": sudoku, "blocks": blocks,
	"2048": g2048, "mine": diamond, "runner": runner, "snake": snake, "four": four, "maze": maze_icon, "invaders": invaders_icon, "chess": chess_icon, "backgammon": backgammon_icon, "bowling": bowling_icon, "billiards": billiards_icon, "lastcard": lastcard_icon, "seabattle": seabattle_icon, "balloon": balloon_icon, "minigolf": minigolf_icon, "mahjong": mahjong_icon, "dots": dots_icon, "slide": slide_icon, "hockey": hockey_icon, "arrows": arrows_icon, "domino": domino_icon, "sweeper": sweeper_icon, "codebreak": codebreak_icon, "knight": knight_icon, "wanderers": wanderers_icon, "rings": rings_icon, "hexsort": hexsort_icon, "quiz": quiz_icon}


def save(img, size, path):
	img.resize(size, Image.LANCZOS).save(path, optimize=True)


def main():
	pics = {name: fn() for name, fn in ICONS.items()}
	for name, pic in pics.items():
		pic.save("/images/wqhd/menu/%s.png" % name)          # some scenes show other icons
	pics.update((name, scene(*parts)) for name, parts in SCENES.items())
	sel = frame()
	# only wqhd: the plugin makes hd and fhd copies when it runs (src/E2games/imageload.py)
	for name, s in (("wqhd", 2.0),):
		outdir = os.path.join(OUT, name, "menu")
		n = int(round(ICON * s))
		for key, img in pics.items():
			save(img, (n, n), os.path.join(outdir, "%s.png" % key))
		save(sel, (int(round(TILE[0] * s)), int(round(TILE[1] * s))), os.path.join(outdir, "select.png"))
		save(star(), (64, 64), os.path.join(outdir, "star.png"))
	print("menu icons written")


if __name__ == "__main__":
	main()
	vector.write()
