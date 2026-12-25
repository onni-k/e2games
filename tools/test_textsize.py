#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Checks for the font size a text gets: it has to fit its label, in every language.
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2sim  # noqa: E402

e2sim.install("hd", tempfile.mkdtemp())
from E2games.imageload import LINE_HEIGHT, fittingSize, textLines  # noqa: E402

# room enough: the size stays
assert fittingSize("Snake", 300, 50, 38) == 38
assert fittingSize("", 300, 50, 38) == 38

# too long for one line: smaller, and then it fits
greek = "\u03a4\u03ad\u03c3\u03c3\u03b5\u03c1\u03b1 \u03c3\u03c4\u03b7 \u03c3\u03b5\u03b9\u03c1\u03ac"
size = fittingSize(greek, 280, 50, 38)
assert 25 < size < 38, size
assert textLines(greek, 280, size) == 1

# never below two thirds
assert fittingSize("word " * 500, 300, 50, 30) == 19

# lines are broken between words: three words that do not fit in pairs need three lines
assert textLines("mmmmmmm mmmmmmm mmmmmmm", 200, 20) == 3
assert textLines("a\nb\n\nc", 200, 20) == 4

# a word that is wider than the label can not wrap
assert fittingSize("m" * 12, 200, 100, 24) < 24

# the measured text fits, too (DejaVu is much wider than the fonts of the skins)
from PIL import ImageFont  # noqa: E402
font = [p for p in e2sim.FONTS if os.path.exists(p)][0]
for text in (greek, "Volo in mongolfiera", "SINISTRA / DESTRA: scegli una pedina", "GR\u00d6N: motst\u00e5ndare (datorns niv\u00e5 / tv\u00e5 spelare)"):
	for width in (150, 280, 334):
		size = fittingSize(text, width, 60, 30)
		if size > 19 and "DejaVu" not in font:
			lines = e2sim.wrap(text, ImageFont.truetype(font, size), width)
			assert len(lines) * size * LINE_HEIGHT <= 60 + 0.1 * size, (text, width, size, lines)
print("text sizes ok")
