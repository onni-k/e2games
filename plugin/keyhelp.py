# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - colour key help: one line per colour button, written in that
# colour, at the bottom of a screen's help text and in the remote's order.
from Components.Label import Label

COLORS = (("red", "#ff5a5a"), ("green", "#4cd964"), ("yellow", "#ffd23c"), ("blue", "#4a9dff"))
LINE = 1.4                    # line height as a multiple of the font size


def _lines(text, width, size):
	"""Rough number of lines a text needs (labels wrap long lines)."""
	per_line = max(10, int(width / (size * 0.52)))
	return sum(max(1, -(-len(part) // per_line)) for part in text.split("\n"))


def _height(text, width, size):
	return int(round(_lines(text, width, size) * size * LINE))


def keyHeight(entries, width, size):
	"""Space the colour lines need, including a gap above them."""
	used = [_height(entries[c], width, size) for c, fg in COLORS if c in entries]
	return sum(used) + int(size * 0.8) if used else 0


def keySkin(entries, x, bottom, width, size, px, background="#000000", z=9):
	"""Skin widgets for the colour lines, ending at `bottom` (unscaled pixels)."""
	parts = []
	y = bottom - keyHeight(entries, width, size) + int(size * 0.8)
	for color, foreground in COLORS:
		if color not in entries:
			continue
		h = _height(entries[color], width, size)
		parts.append('<widget name="help_%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="left" valign="top" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" />' % (
			color, px(x), px(y), px(width), px(h), px(size), foreground, background, z))
		y += h
	return "\n".join(parts)


def keyLabels(screen, entries):
	for color, foreground in COLORS:
		if color in entries:
			screen["help_" + color] = Label(entries[color])
