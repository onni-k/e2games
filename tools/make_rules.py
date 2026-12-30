#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Writes src/E2games/rules_en.txt from GAMES.md: the rules of every game, shown
# by the INFO key (rules.py).  "Pinball tables" goes with Pinball, "Last Card with
# phones" with Last Card.  Other languages: rules_<lang>.txt in the same form,
# translated by hand from this file (all eight languages have one; a game that
# is missing there is shown with its help, or in English).
# Usage: python3 tools/make_rules.py
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
EXTRA = {"Pinball tables": "pinball", "Last Card with phones": "lastcard"}


def games():
	with open(os.path.join(ROOT, "src", "E2games", "registry.py"), encoding="utf-8") as f:
		src = f.read()
	ids = re.findall(r'^\t"(\w+)": \(', src, re.M)
	own = dict(re.findall(r'^\t\t"(\w+)": (?:_\()?"([^"]+)"\)?,', src, re.M))
	return ids, {name: game for game, name in own.items()}


def sections():
	"""{game: [paragraphs]} from GAMES.md."""
	ids, byName = games()
	with open(os.path.join(ROOT, "GAMES.md"), encoding="utf-8") as f:
		text = f.read()
	out = {}
	for block in re.split(r"\n\s*\n", text):
		block = " ".join(line.strip() for line in block.strip().splitlines())
		m = re.match(r"([A-Za-z0-9][A-Za-z0-9' &-]*)(?: \([^)]*\))?: (.*)", block)
		if not m:
			continue
		name, body = m.groups()
		game = EXTRA.get(name) or byName.get(name)
		if game:
			body = body[:1].upper() + body[1:]
			out.setdefault(game, []).append(body if name not in EXTRA else "%s: %s" % (name, body))
	missing = [g for g in ids if g not in out]
	if missing:
		raise SystemExit("no rules in GAMES.md for: %s" % ", ".join(missing))
	return ids, out


def main():
	ids, out = sections()
	path = os.path.join(ROOT, "src", "E2games", "rules_en.txt")
	with open(path, "w", encoding="utf-8") as f:
		f.write("# The rules of the games (made from GAMES.md by tools/make_rules.py), GPL-3.0-or-later\n")
		for game in ids:
			f.write("\n[%s]\n%s\n" % (game, "\n\n".join(out[game])))
	print("%s: %d games" % (os.path.relpath(path, ROOT), len(ids)))


if __name__ == "__main__":
	main()
