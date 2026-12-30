#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import time

import wordtiles_engine as wt
from wordlist import Words

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games")

assert len(wt.BONUS) == 225 and [wt.BONUS.count(c) for c in "32Ll"] == [8, 17, 12, 24]
for lang, count in (("de", 102), ("en", 100)):
	assert sum(len(letters) * n for letters, n, _p in wt.TILES[lang]) == count

words = {"en": Words(FOLDER, "en"), "de": Words(FOLDER, "de")}
en = words["en"]
assert "HOUSE" in en and "HOUSES" in en and "HOUSEX" not in en and "HAUS" in words["de"] and "H\u00c4USER" in words["de"] and "XQ" not in words["de"]


def lay(text, square, step):
	return {square + i * step: c for i, c in enumerate(text) if c != " "}


g = wt.Game("en", rng=random.Random(1))
m = wt.MIDDLE
assert g.check(lay("CAT", m - 1, 1), en) == (None, ["CAT"], 10) and g.check(lay("CAT", m - 15, 15), en)[2] == 10
assert g.check(lay("CAT", 0, 1), en)[0] == "middle" and g.check(lay("A", m, 1), en)[0] == "touch" and g.check(lay("CTA", m, 1), en)[0] == ["CTA"]
assert g.check({m: "C", m + 2: "T"}, en)[0] == "gap" and g.check({m: "C", m + 16: "T"}, en)[0] == "line"
g.turn, g.racks[0] = 0, list("CATS?EE")
assert g.play(lay("DOG", m, 1), en) == "line" and g.play(lay("CAT", m - 1, 1), en) is None and g.scores[0] == 10 and len(g.racks[0]) == 7 and g.turn == 1
assert g.check(lay("DOG", 0, 1), en)[0] == "touch" and g.check({m + 2: "S"}, en)[:2] == (None, ["CATS"]) and g.check({m + 2: "s"}, en)[2] == 5
across = g.check(lay("SO", m + 2, 15), en)                      # two words at once
assert across[:2] == (None, ["SO", "CATS"])

# the search finds the same as trying every word at every place
rng = random.Random(3)
for lang in ("en", "de"):
	g = wt.Game(lang, 1, 2, random.Random(5))
	for k in range(4):
		for best in g.think(words[lang]):
			pass
		g.computerPlays(best, words[lang])
	rack = g.racks[g.turn]
	found = {frozenset(laid.items()) for laid in g.moves(words[lang]) if laid}
	assert found and all(g.check(dict(laid), words[lang])[0] is None for laid in found)
	letters = [t for t in set(rack) if t != "?"]
	for s in [s for s in range(225) if not g.board[s]]:            # every single tile and pair of tiles
		for c in letters:
			one = {s: c}
			assert (g.check(one, words[lang])[0] is None) == (frozenset(one.items()) in found), (lang, one)
			for step in (1, 15):
				t = s + step
				while t < 225 and g.board[t] and (step == 15 or t % 15):
					t += step
				if t >= 225 or (step == 1 and t // 15 != s // 15) or g.board[t]:
					continue
				for d in letters:
					if d != c or rack.count(c) > 1:
						two = {s: c, t: d}
						assert (g.check(two, words[lang])[0] is None) == (frozenset(two.items()) in found), (lang, two)

# whole games, two in English and German, one in every other language
worst = 0
import wordlist  # noqa: E402

for lang in wordlist.LANGUAGES:
	if lang not in words:
		words[lang] = Words(FOLDER, lang)
	assert set(c for letters, _n, _p in wt.TILES[lang] for c in letters if c != "?") <= set(wordlist.ALPHABETS[lang]), lang
for seed, lang in enumerate(("de", "en") * 3 + tuple(lang for lang in wordlist.LANGUAGES if lang not in ("de", "en"))):
	g = wt.Game(lang, 1 + seed % 3, 2, random.Random(seed))
	total = len(g.bag) + sum(map(len, g.racks))
	while g.state == wt.PLAY:
		start = time.time()
		for best in g.think(words[lang]):
			pass
		worst = max(worst, time.time() - start)
		assert g.computerPlays(best, words[lang]) is None
		assert len(g.bag) + sum(map(len, g.racks)) + sum(map(bool, g.board)) == total
	assert g.winners() and max(g.scores) > 150
print("wordtiles: PASS (longest search %d ms)" % (worst * 1000))
