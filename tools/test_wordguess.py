#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import wordguess_engine as wg
from wordlist import Words

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games")

N, Y, G = wg.NO, wg.NEAR, wg.RIGHT
assert wg.compare("APPLE", "APPLE") == [G] * 5 and wg.compare("LEVEL", "HELLO") == [Y, G, N, N, Y]
assert wg.compare("EERIE", "THREE") == [Y, N, G, N, G] and wg.compare("SPEED", "ABIDE") == [N, N, Y, N, Y]

import wordlist  # noqa: E402

for lang in wordlist.LANGUAGES:
	words, answers = Words(FOLDER, lang), wg.answers(lang)
	unknown = [w for w in answers if w not in words]
	assert not unknown, unknown
	assert len(set(answers)) == len(answers) >= (250 if lang in ("en", "de") else 120), (lang, len(answers))
	keys = "".join(wg.KEYS[lang])
	assert sorted(keys) == sorted(wordlist.ALPHABETS[lang]), lang
	assert len(set(keys)) == len(keys) and all(c in keys for w in answers for c in w), lang

words = Words(FOLDER, "en")
g = wg.Game("en", rng=random.Random(1))
g.answer = "HOUSE"
assert g.enter(words) == "short" and not g.delete()
for c in "XXXXXX":
	g.add(c)
assert g.word == "XXXXX" and g.enter(words) == "unknown" and not g.guesses
for word in ("MOUSE", "HORSE", "CHAIR", "TABLE", "WATER", "HOUSE"):
	while g.delete():
		pass
	for c in word:
		assert g.add(c)
	assert g.enter(words) is None
assert g.state == wg.WON and not g.add("A") and g.letters()["U"] == G and g.letters()["C"] == N
assert wg.Game("en", seen=[w for w in wg.answers("en") if w != "ZEBRA"]).answer == "ZEBRA"
g = wg.Game("de", rng=random.Random(1))
assert g.help() and not g.help() and 0 <= g.tip < 5
print("wordguess: PASS (%d and %d words)" % (len(wg.answers("en")), len(wg.answers("de"))))
