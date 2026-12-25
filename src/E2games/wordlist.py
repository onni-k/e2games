# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - the word lists of Word Tiles and Word Guess (tools/make_words.py says
# where the words come from and how the files are made).
# Pure Python, no Enigma2 imports.
import array
import gzip
import os
import sys

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ\u00c4\u00d6\u00dc"
LANGUAGES = ("en", "de")
ENDS, LAST = 32, 64           # bits of an edge
ROOT = 1


class Words:
	def __init__(self, folder, language):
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
			e = self.edge(node, LETTERS.find(c) + 1) if node else 0
			if not e:
				return False
			node = e >> 7
		return bool(e & ENDS)
