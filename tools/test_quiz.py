#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys
import tempfile

PLUGIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games")
sys.path.insert(0, PLUGIN)
import quiz_engine as qe  # noqa: E402

both = {lang: qe.load(PLUGIN, lang) for lang in ("de", "el", "en", "es", "fi", "it", "pt", "sv")}
assert qe.load(PLUGIN, "xx") == both["en"]
for lang, questions in both.items():
	with open(os.path.join(PLUGIN, "quiz_%s.txt" % lang), "rb") as f:
		lines = [x for x in f.read().decode("utf-8").splitlines() if x and not x.startswith("#")]
	assert len(lines) == len(questions), "a line does not have seven parts"
	assert len({q[2] for q in questions}) == len(questions)
	for q in questions:
		assert q[0] in qe.GROUPS and q[1] in (1, 2, 3) and len(set((q[3],) + q[4])) == 4, q
		assert len(q[2]) <= 95 and max(len(a) for a in (q[3],) + q[4]) <= 32, q
	for group in qe.GROUPS:
		assert sum(1 for q in questions if q[0] == group) >= 13, group
assert all([q[:2] for q in both[lang]] == [q[:2] for q in both["en"]] for lang in both), "the same questions in every language"

for seed in range(50):
	rng = random.Random(seed)
	questions = both["de"]
	g = qe.Game(questions, rng.choice((None,) + qe.GROUPS), rng=rng)
	assert len(g.round) == 12 and len(set(g.round)) == 12
	assert [q[1] for q in g.round] == sorted(q[1] for q in g.round)
	assert g.useHalf() and not g.useHalf() and len(g.gone) == 2 and g.correct() not in g.gone
	assert g.answer(g.gone[0]) is None and g.useSkip(questions) and not g.useSkip(questions) and len(set(g.round)) == 12
	while g.state != qe.OVER:
		if g.number == 3:
			for k in range(qe.SECONDS):
				g.second()
			assert g.state == qe.SHOW and g.given is None
		else:
			assert g.answer(g.correct())
		g.next()
	assert g.right == 11 and g.number == 11
# a file with lines that do not fit: they are left out, and a group without
# questions plays with all of them
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "quiz_xx.txt"), "wb") as f:
	f.write(b"# a comment|1|a|b|c|d|e\n\n geo | 1 | Where? | Here | There | Up | Down \ngeo|4|level|a|b|c|d\nxyz|1|group|a|b|c|d\n"
		b"geo|2|six parts|a|b|c\nnat|x|no number|a|b|c|d\nhis|1||a|b|c|d\nspo|3|Stra\xdfe?|a|b|c|d\n")
assert qe.load(folder, "xx") == [("geo", 1, "Where?", "Here", ("There", "Up", "Down")), ("spo", 3, "Stra\ufffde?", "a", ("b", "c", "d"))]
with open(os.path.join(folder, "quiz_yy.txt"), "wb") as f:
	f.write(b"nothing of use\n")
with open(os.path.join(folder, "quiz_en.txt"), "wb") as f:
	f.write(b"all|2|English|a|b|c|d\n")
assert qe.load(folder, "yy") == qe.load(folder, "zz") == [("all", 2, "English", "a", ("b", "c", "d"))]
g = qe.Game(qe.load(folder, "xx"), "tec", rng=random.Random(1))
assert g.group is None and len(g.round) == 2
seen = [q[2] for q in qe.Game(both["de"], rng=random.Random(1)).round]
again = [q[2] for q in qe.Game(both["de"], None, seen, random.Random(2)).round]
assert not set(seen) & set(again)
print("quiz engine ok, %d questions" % len(both["de"]))
