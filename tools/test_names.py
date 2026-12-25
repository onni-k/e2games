#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Tests the well-known names (names.py) and the file names/registered.json.
import importlib
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import e2sim  # noqa: E402

e2sim.install("hd", None, "en")
names = importlib.import_module("E2games.names")

with open(os.path.join(ROOT, "src", "E2games", "registry.py"), encoding="utf-8") as f:
	src = f.read()
GAMES = re.findall(r'^\t"(\w+)": \(', src, re.M)
OWN = dict(re.findall(r'^\t\t"(\w+)": (?:_\()?"([^"]+)"\)?,', src, re.M))
assert len(GAMES) == 58 and sorted(OWN) == sorted(GAMES)

# the plugin's own names are not the registered ones
with open(os.path.join(ROOT, "names", "registered.json"), encoding="utf-8") as f:
	pack = json.load(f)
cleaned = names.clean(pack, GAMES)
assert sorted(cleaned) == sorted(pack["names"]), "every name in the file is usable"
registered = {n for v in cleaned.values() for n in v.values()}
assert not registered & set(OWN.values()), registered & set(OWN.values())

# a bad file is refused; bad entries are left out
for bad in ([], {}, {"names": []}, {"names": {"nogame": "X"}}, {"names": {"blocks": ""}}):
	try:
		names.clean(bad, GAMES)
		raise AssertionError("accepted %r" % (bad,))
	except ValueError:
		pass
kept = names.clean({"names": {"blocks": "Tetris", "maze": "x" * 41, "four": {"de": "Vier", "DEU": "no", "": "Four"},
	"dots": "a\nb", "mine": 3, "same": {"": 5}}}, GAMES)
assert kept == {"blocks": {"": "Tetris"}, "four": {"de": "Vier", "": "Four"}}, kept

# the file on the receiver: a name for the language, else for all, else none
folder = tempfile.mkdtemp()
names.PACK_FILE = os.path.join(folder, "e2games_names.json")
assert names.name("blocks", "fi", GAMES) is None and not names.installed()
with open(names.PACK_FILE, "w", encoding="utf-8") as f:
	json.dump(pack, f)
names.forget()
assert names.name("blocks", "fi", GAMES) == "Tetris"
assert names.name("dice", "de", GAMES) == "Kniffel" and names.name("dice", "fi", GAMES) == "Yahtzee"
assert names.name("ludo", "de", GAMES) == "Mensch ärgere Dich nicht" and names.name("ludo", "en", GAMES) is None
assert names.name("pinball", "en", GAMES) is None
with open(names.PACK_FILE, "w", encoding="utf-8") as f:
	f.write("{broken")
names.forget()
assert names.name("blocks", "en", GAMES) is None                  # a damaged file: own names
assert names.remove() and not names.installed() and names.remove()
print("names ok: %d well-known names" % len(cleaned))
