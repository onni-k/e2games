#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Tests the rules of the games (rules.py): every game has its rules in English
# (rules_en.txt, made from GAMES.md) and in every language of E2games, the files
# are read right, a language without a file shows the help of the game or the
# English rules,
# and the INFO key opens them in a game and in the start menu.
import importlib
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import e2sim  # noqa: E402

with open(os.path.join(ROOT, "src", "E2games", "registry.py"), encoding="utf-8") as f:
	GAMES = re.findall(r'^\t"(\w+)": \(', f.read(), re.M)

# rules_en.txt is the same as GAMES.md makes it
with open(os.path.join(ROOT, "src", "E2games", "rules_en.txt"), encoding="utf-8") as f:
	written = f.read()
subprocess.run([sys.executable, os.path.join(HERE, "make_rules.py")], check=True, capture_output=True)
with open(os.path.join(ROOT, "src", "E2games", "rules_en.txt"), encoding="utf-8") as f:
	assert f.read() == written, "rules_en.txt is older than GAMES.md: python3 tools/make_rules.py"

e2sim.install("hd", tempfile.mkdtemp(), "fi")
rules = importlib.import_module("E2games.rules")
LANGS = ("en", "de", "el", "es", "fi", "it", "pt", "sv")
for lang in LANGS:
	texts = rules.load(lang)
	assert sorted(texts) == sorted(GAMES), (lang, sorted(set(GAMES) ^ set(texts)))
	assert all(len(t) > 60 and not t.startswith("[") for t in texts.values()), lang
assert "\n\n" in rules.text("lastcard", "fi") and "Viimeinen kortti puhelimilla" in rules.text("lastcard", "fi")
assert rules.text("darts", "sv", ["Pilar: sikta"]).startswith(rules.load("sv")["darts"]), "own rules before the help"
assert rules.text("darts", "xx", ["Help", "", "more"]).startswith("Help\n\nmore\n\n")
assert rules.text("darts", "xx").endswith(rules.load("en", "rules_original")["darts"]), "the game at a table in English"
assert rules.text("darts", "sv").endswith(rules.load("sv", "rules_original")["darts"])
# the rules of the games at a table: the same games in every language, each with a link
originals = {lang: rules.load(lang, "rules_original") for lang in LANGS}
assert len(originals["en"]) > 30
for lang in LANGS:
	assert sorted(originals[lang]) == sorted(originals["en"]), (lang, set(originals[lang]) ^ set(originals["en"]))
assert set(originals["en"]) <= set(GAMES), set(originals["en"]) - set(GAMES)
for lang, texts in originals.items():
	for game, t in texts.items():
		assert len(t) > 150 and ("Wikipedia: https://" in t or game in ("four", "seabattle")), (lang, game)
assert "Wikipedia: https://fi.wikipedia.org/wiki/Shakki" in rules.text("chess", "fi")
assert rules.text("rope", "fi") == rules.load("fi")["rope"], "no game at a table for Rope Swing"
assert rules.text("blocks", "xx") == rules.text("blocks", "en")
assert rules.load("xx") == {}

plugin = importlib.import_module("E2games.plugin")
session = e2sim.Session()
plugin.openGame(session, "blocks")
e2sim.advance(0.3)
game = session.top
e2sim.press(session, "info")
page = session.top
assert type(page).__name__ == "E2gamesRules" and page["text"].getText() == rules.text("blocks", "fi")
assert "Palikat" in page["title"].getText()
e2sim.press(session, "down")
e2sim.press(session, "ok")
assert session.top is game
e2sim.press(session, "exit")
menu = session.open(plugin.E2gamesMenu)
e2sim.advance(0.3)
e2sim.press(session, "info")
assert type(session.top).__name__ == "E2gamesRules"
e2sim.press(session, "info")
assert session.top is menu
print("rules ok: %d games in %d languages" % (len(GAMES), len(LANGS)))
