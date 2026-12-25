#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Makes the word lists of Word Tiles and Word Guess, src/E2games/words_<language>.dat.
#
# German: igerman98 by Bjoern Jacke (GPL 2 or 3), https://www.j3e.de/ispell/igerman98/,
#   its folder dicts/ without the lists of names, brands and places, and the endings
#   in a de_DE.aff made from it (hunspell).
# English: ENABLE by Alan Beale and M. Cooper (public domain), enable1.txt.
#
# The words are kept as a graph in which equal ends are shared.  An edge is a number
# of four bytes: bits 0-4 the letter (A = 1), bit 5 a word ends here, bit 6 the last
# edge of its node, bits 7-31 the place of the first edge of the next node (0: none).
# Edge 0 is not used, the first letters begin at edge 1.
#
# Usage: python3 tools/make_words.py de DICTS_FOLDER AFF_FILE | en WORD_FILE
import array
import glob
import gzip
import os
import re
import sys

PLUGIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games")
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÜ"
LONGEST = 15
LISTS = ("adjektive", "anglizismen", "franzoesisch", "klein", "mathematik", "medizin", "seltenes", "verben", "worte", "worte2", "zahlen")
RUDE = re.compile(r"FICK|FOTZE|^WICHS|^NUTTE|^HUREN|^PISS|^KACK|FUCK|CUNT|^SHIT|NIGG|^KIKE|^FAGG|^SPIC[KS]?$|^WHORE|^RAPE|^RAPI(ST|NG)")


def plain(word):
	"""In the letters of the game: ß is SS."""
	for a, b in (('a"', "ä"), ('o"', "ö"), ('u"', "ü"), ('A"', "Ä"), ('O"', "Ö"), ('U"', "Ü"), ("sS", "ß"), ("é", "e"), ("è", "e"), ("ê", "e"), ("á", "a"), ("à", "a"), ("â", "a"), ("ç", "c"), ("ñ", "n"), ("ô", "o"), ("î", "i")):
		word = word.replace(a, b)
	return word


def endings(path):
	"""{flag: [(cut off, put on, what the word must end with)]}, {flag: prefix}"""
	after, before = {}, {}
	with open(path, encoding="latin-1") as f:
		for line in f:
			m = re.match(r"(SFX|PFX)\s+([A-Zp])\s+(\S+)\s+([^\s/]+)\s+(\S+)", line)
			if m and m.group(1) == "SFX":
				cut, put = [t if t != "0" else "" for t in m.group(3, 4)]
				after.setdefault(m.group(2), []).append((cut, put, re.compile(m.group(5) + "$")))
			elif m:
				before[m.group(2)] = m.group(4)
	return after, before


def german(folder, aff):
	after, before = endings(aff)
	words, wrong = set(), set()

	def forms(line):
		word, _slash, flags = line.partition("/")
		word = plain(word)
		found = {word}
		for flag in flags:
			for cut, put, end in after.get(flag, ()):
				if end.search(word) and word.endswith(cut):
					found.add(word[:len(word) - len(cut)] + put)
		for flag in flags:
			if flag in before:
				found |= {before[flag] + w for w in found}
		return found

	for path in sorted(glob.glob(os.path.join(folder, "*"))):
		name = re.match(r"([a-z0-9]+)(-\w+)*-de_(all|DE)(\.txt)?$", os.path.basename(path))
		if not name or name.group(1) not in LISTS + ("blacklist",):
			continue
		with open(path, encoding="latin-1") as f:
			for line in f.read().split("\n"):
				if line and line[0] != "#":
					(wrong if name.group(1) == "blacklist" else words).update(forms(line.strip()))
	# neither abbreviations nor words with other signs
	return {w.replace("ß", "ss").upper() for w in words - wrong if not re.search(r"[A-ZÄÖÜ]", w[1:])}


def graph(words):
	"""The words as a list of edges."""
	known, children = {}, [{}]                 # node -> number; number -> {letter: (word ends, next node)}

	def node(group, at):
		"""The number of the node for the sorted words group, which are the same up to `at`."""
		edges = []
		i = 0
		while i < len(group):
			letter, k = group[i][at], i
			while k < len(group) and group[k][at] == letter:
				k += 1
			ends = len(group[i]) == at + 1
			rest = group[i + ends:k]
			edges.append((LETTERS.index(letter) + 1, ends, node(rest, at + 1) if rest else 0))
			i = k
		key = tuple(edges)
		if key not in known:
			known[key] = len(children)
			children.append(key)
		return known[key]

	order = sorted(words, key=lambda w: [LETTERS.index(c) for c in w])
	root = node(order, 0)
	place, count = {}, 1
	for n in [root] + [n for n in range(1, len(children)) if n != root]:
		place[n] = count
		count += len(children[n])
	out = array.array("I", [0])
	for n in place:
		for i, (letter, ends, after) in enumerate(children[n]):
			out.append(letter | ends << 5 | (i == len(children[n]) - 1) << 6 | (place[after] if after else 0) << 7)
	return out


def main():
	lang = sys.argv[1]
	if lang == "de":
		words = german(*sys.argv[2:4])
	else:
		with open(sys.argv[2], encoding="utf-8") as f:
			words = {w.strip().upper() for w in f}
	words = {w for w in words if 2 <= len(w) <= LONGEST and all(c in LETTERS for c in w) and not RUDE.search(w)}
	edges = graph(words)
	if sys.byteorder == "big":
		edges.byteswap()
	path = os.path.join(PLUGIN, "words_%s.dat" % lang)
	with open(path, "wb") as f:
		f.write(gzip.compress(edges.tobytes(), 9, mtime=0))
	print("%s: %d words, %d edges, %d bytes" % (lang, len(words), len(edges), os.path.getsize(path)))
	return words


if __name__ == "__main__":
	main()
