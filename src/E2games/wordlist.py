# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - the word lists of Word Tiles and Word Guess (tools/make_words.py says
# where the words come from and how the files are made).
# Pure Python, no Enigma2 imports.
import array
import gzip
import os
import sys

LATIN = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ALPHABETS = {                 # the letters of each language, in the order of the word lists
	"en": LATIN,
	"de": LATIN + "\u00c4\u00d6\u00dc",
	"fi": LATIN + "\u00c5\u00c4\u00d6",
	"sv": LATIN + "\u00c5\u00c4\u00d6",
	"es": LATIN + "\u00d1",
	"it": LATIN,
	"pt": LATIN + "\u00c7",
	"el": "\u0391\u0392\u0393\u0394\u0395\u0396\u0397\u0398\u0399\u039a\u039b\u039c\u039d\u039e\u039f\u03a0\u03a1\u03a3\u03a4\u03a5\u03a6\u03a7\u03a8\u03a9",
}
LETTERS = ALPHABETS["de"]     # older name
LANGUAGES = ("en", "de", "fi", "sv", "es", "it", "pt", "el")
ENDS, LAST = 32, 64           # bits of an edge
ROOT = 1


def languageNames():
	"""The names of the languages of the word lists, in the language of the receiver."""
	from . import _           # only in Enigma2
	return {"en": _("English"), "de": _("German"), "fi": _("Finnish"), "sv": _("Swedish"), "es": _("Spanish"),
		"it": _("Italian"), "pt": _("Portuguese"), "el": _("Greek")}


class Words:
	def __init__(self, folder, language):
		self.letters = ALPHABETS[language]
		with gzip.open(os.path.join(folder, "words_%s.dat" % language), "rb") as f:
			self.edges = array.array("I", f.read())
		if sys.byteorder == "big":
			self.edges.byteswap()

	def edge(self, node, letter):
		"""The edge of a letter (1-29) from a node, or 0."""
		edges = self.edges
		while node:
			e = edges[node]
			if e & 31 == letter:
				return e
			if e & LAST:
				return 0
			node += 1
		return 0

	def __contains__(self, word):
		node, e = ROOT, 0
		for c in word:
			e = self.edge(node, self.letters.find(c) + 1) if node else 0
			if not e:
				return False
			node = e >> 7
		return bool(e & ENDS)
