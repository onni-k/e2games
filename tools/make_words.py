#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Makes the word lists of Word Tiles and Word Guess, src/E2games/words_<language>.dat.
#
# German: igerman98 by Bjoern Jacke (GPL 2 or 3), https://www.j3e.de/ispell/igerman98/,
#   its folder dicts/ without the lists of names, brands and places, and the endings
#   in a de_DE.aff made from it (hunspell).
# English: ENABLE by Alan Beale and M. Cooper (public domain), enable1.txt.
# Finnish: the word list of Kotus, the Institute for the Languages of Finland
#   (LGPL, EUPL 1.1 or CC BY 3.0), kotus-sanalista_v1.xml; only the base forms, as
#   in Finnish word games.
# Swedish: the dictionary of Göran Andersson (LGPL 3), sv_SE.dic / .aff.
# Spanish: the dictionary of RLA-ES (GPL 3 or later, LGPL 3 or later or MPL 1.1),
#   es_ES.dic / .aff.
# Italian: the dictionary of LibreItalia (GPL 3), it_IT.dic / .aff.
# Portuguese: the dictionary of Natura / Projecto Natura (GPL 2 or later, LGPL 2.1 or
#   MPL 1.1), pt_PT.dic / .aff.
# Greek: the dictionary of elspell (MPL 1.1, GPL 2 or LGPL 2.1), el_GR.dic / .aff.
# The hunspell dictionaries are those of LibreOffice, https://github.com/LibreOffice/dictionaries,
# expanded here with their prefixes and suffixes (not the compounds); names (with a
# capital letter), words marked forbidden, only in compounds or "do not suggest"
# are left out.  Accents are dropped where the game has no tiles for them.
#
# The words are kept as a graph in which equal ends are shared.  An edge is a number
# of four bytes: bits 0-4 the letter (A = 1), bit 5 a word ends here, bit 6 the last
# edge of its node, bits 7-31 the place of the first edge of the next node (0: none).
# Edge 0 is not used, the first letters begin at edge 1.
#
# Usage: python3 tools/make_words.py de DICTS_FOLDER AFF_FILE | en WORD_FILE | fi KOTUS_XML
#        | sv|es|it|pt|el DIC_FILE (the .aff next to it)
import array
import glob
import gzip
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import wordlist  # noqa: E402

PLUGIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games")
LONGEST = 15
LISTS = ("adjektive", "anglizismen", "franzoesisch", "klein", "mathematik", "medizin", "seltenes", "verben", "worte", "worte2", "zahlen")
RUDE = re.compile(r"FICK|FOTZE|^WICHS|^NUTTE|^HUREN|^PISS|^KACK|FUCK|CUNT|^SHIT|NIGG|^KIKE|^FAGG|^SPIC[KS]?$|^WHORE|^RAPE|^RAPI(ST|NG)"
	r"|^PUT[AO]S?$|^MIERD|^CO[ÑN]O|^POLLA|^CAZZ|^MERD|^STRONZ|^TROI|^FODA|^FODER|^CARALH|^CU$|^VITTU|^PASKA|^HUOR|^KUSIP|^JÄVL|^HORA$|^FITTA"
	r"|^ΓΑΜ|^ΜΑΛΑΚ|^ΠΟΥΤΑΝ|^ΠΟΥΣΤ|^ΚΑΡΙΟΛ")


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


def letters(word, alphabet):
	"""The word in the letters of a game, or None: accents go when the game has no tile for them."""
	out = []
	for c in word.upper():
		if c not in alphabet:
			c = unicodedata.normalize("NFD", c)[0]
		if c not in alphabet:
			return None
		out.append(c)
	return "".join(out)


def finnish(path):
	with open(path, encoding="utf-8") as f:
		return {w for w in re.findall(r"<s>([^<]+)</s>", f.read()) if w.islower() and not w.startswith("-")}


def hunspell(dic):
	"""The words of a hunspell dictionary with their prefixes and suffixes (two steps)."""
	aff = dic[:-4] + ".aff"
	with open(aff, "rb") as f:
		head = f.read(4000).decode("latin-1")
	code = re.search(r"^SET\s+(\S+)", head, re.M)
	code = code.group(1) if code else "latin-1"
	code = {"ISO8859-7": "iso8859-7", "ISO8859-1": "latin-1"}.get(code, code)
	marks, rules = {}, {}
	with open(aff, encoding=code, errors="replace") as f:
		lines = f.read().split("\n")
	for line in lines:
		part = line.split()
		if len(part) >= 2 and part[0] in ("NEEDAFFIX", "FORBIDDENWORD", "ONLYINCOMPOUND", "NOSUGGEST", "FLAG"):
			marks[part[0]] = part[1]
	assert marks.get("FLAG", "UTF-8") == "UTF-8", "only flags of one letter"
	bad = {marks.get(k) for k in ("FORBIDDENWORD", "ONLYINCOMPOUND", "NOSUGGEST")} - {None}
	need = marks.get("NEEDAFFIX")
	for line in lines:
		part = line.split()
		if len(part) < 4 or part[0] not in ("SFX", "PFX"):
			continue
		kind, flag = part[0], part[1]
		if part[2] in ("Y", "N") and len(part) == 4 and part[3].isdigit():
			rules[flag] = (kind, part[2] == "Y", [])
			continue
		if flag not in rules or len(part) < 5:
			continue
		strip = "" if part[2] == "0" else part[2]
		add, _slash, more = part[3].partition("/")
		add = "" if add == "0" else add
		cond = part[4]
		test = re.compile((cond + "$") if kind == "SFX" else ("^" + cond)) if cond != "." else None
		rules[flag][2].append((strip, add, more, test))

	def apply(word, flags, depth, prefixed):
		out = []
		for flag in flags:
			rule = rules.get(flag)
			if not rule:
				continue
			kind, cross, items = rule
			if kind == "PFX" and prefixed:
				continue
			for strip, add, more, test in items:
				if test and not test.search(word):
					continue
				if kind == "SFX":
					if strip and not word.endswith(strip):
						continue
					new = word[:len(word) - len(strip)] + add
				else:
					if strip and not word.startswith(strip):
						continue
					new = add + word[len(strip):]
				if not (need and need in more) and not (bad & set(more)):
					out.append(new)
				if depth:
					nxt = more + ("".join(f for f in flags if cross and rules.get(f, ("", False))[0] == "PFX" and rules[f][1]) if kind == "SFX" else "")
					out += apply(new, nxt, depth - 1, prefixed or kind == "PFX")
		return out

	words = set()
	with open(dic, encoding=code, errors="replace") as f:
		next(f)
		for line in f:
			line = line.strip().split("\t")[0].split(" ")[0]
			if not line:
				continue
			word, _slash, flags = line.replace("\\/", "\x00").partition("/")
			word = word.replace("\x00", "/")
			if not word[:1].islower() or bad & set(flags):
				continue
			if not (need and need in flags):
				words.add(word)
			words.update(apply(word, flags, 1, False))
	return words


def graph(words, alphabet):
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
			edges.append((alphabet.index(letter) + 1, ends, node(rest, at + 1) if rest else 0))
			i = k
		key = tuple(edges)
		if key not in known:
			known[key] = len(children)
			children.append(key)
		return known[key]

	order = sorted(words, key=lambda w: [alphabet.index(c) for c in w])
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
	alphabet = wordlist.ALPHABETS[lang]
	if lang == "de":
		words = german(*sys.argv[2:4])
	elif lang == "fi":
		words = finnish(sys.argv[2])
	elif lang == "en":
		with open(sys.argv[2], encoding="utf-8") as f:
			words = {w.strip().upper() for w in f}
	else:
		words = hunspell(sys.argv[2])
	words = {letters(w, alphabet) for w in words if not re.search(r"[\s'.\-0-9]", w)} - {None}
	words = {w for w in words if 2 <= len(w) <= LONGEST and not RUDE.search(w)}
	if lang not in ("en", "de"):                    # no abbreviations without a vowel (VD, LP, DR)
		words = {w for w in words if re.search("[AEIOUYÅÄÖΑΕΗΙΟΥΩ]", w)}
	edges = graph(words, alphabet)
	if sys.byteorder == "big":
		edges.byteswap()
	path = os.path.join(PLUGIN, "words_%s.dat" % lang)
	with open(path, "wb") as f:
		f.write(gzip.compress(edges.tobytes(), 9, mtime=0))
	print("%s: %d words, %d edges, %d bytes" % (lang, len(words), len(edges), os.path.getsize(path)))
	return words


if __name__ == "__main__":
	main()
