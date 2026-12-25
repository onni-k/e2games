# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Word Guess screen.
from . import _
from . import theme
from . import wordguess_engine as engine
from .gamescreen import GameScreen
from .imageload import PLUGIN_DIR
from .registry import language
from .wordlist import LANGUAGES, Words

CELL, STEP, X, Y = 66, 72, 283, 20
KEY_W, KEY_H, KEY_STEP, KEY_Y = 66, 62, 72, 470
KEYS = 29
MARKS = ("no", "near", "right")


class E2WordGuess(GameScreen):
	NAME = "wordguess"
	ENGINE = engine
	GAME_CLASS = engine.Game

	def build(self):
		self.words = {}
		self.game = self.savedGame() or self.newGame()
		self.cursor = (1, 4)
		self.note = ""
		for r in range(engine.TRIES):
			for c in range(engine.LENGTH):
				self.pix("c%d_%d" % (r, c), X + c * STEP, Y + r * STEP, CELL, CELL, 2)
				self.label("l%d_%d" % (r, c), X + c * STEP, Y + r * STEP, CELL, CELL, 38, theme.TEXT, "center")
		for i in range(KEYS):
			self.pix("k%d" % i, 0, 0, KEY_W, KEY_H, 2)
			self.label("t%d" % i, 0, 0, KEY_W, KEY_H, 28, theme.TEXT, "center")
		self.pix("cursor", 0, 0, KEY_W + 8, KEY_H + 8, 5)
		self.messageArea = (190, 180, 540, 130)

	def lang(self):
		wanted = self.settings.get("language") or language()
		return wanted if wanted in LANGUAGES else "en"

	def known(self):
		lang = self.game.language
		if lang not in self.words:
			self.words = {lang: Words(PLUGIN_DIR, lang)}
		return self.words[lang]

	def newGame(self):
		return engine.Game(self.lang(), self.settings.get("seen", []))

	def finished(self):
		return self.game.state != engine.PLAY

	def helpLines(self):
		return [_("Arrows: choose a letter"), _("OK: write it; with five letters: try the word"), _("EXIT: save and back to menu"), "",
			_("Find the word in six tries. Green: right. Yellow: in the word, but at another place. Grey: not in the word. The word can have a letter twice.")]

	def colourKeys(self):
		return {"red": (_("delete a letter"), self.keyDelete), "green": (_("try the word"), self.keyTry),
			"yellow": (_("new word"), self.restart), "blue": (_("language (new word)"), self.nextLanguage)}

	NUMBERS = True

	# ---- keys -----------------------------------------------------------------------
	def rows(self):
		return engine.KEYS[self.game.language]

	def restart(self):
		self.game = self.newGame()
		self.note = ""
		self.cursor = (1, 4)
		self.draw()

	def nextLanguage(self):
		self.settings["language"] = LANGUAGES[(LANGUAGES.index(self.lang()) + 1) % len(LANGUAGES)]
		self.restart()

	def keyMove(self, dx, dy):
		r, c = self.cursor
		rows = self.rows()
		if dy:
			new = (r + dy) % len(rows)
			c = int(round(c + (len(rows[new]) - len(rows[r])) / 2.0))
			r = new
			c = max(0, min(len(rows[r]) - 1, c))
		else:
			c = (c + dx) % len(rows[r])
		self.cursor = (r, c)
		self.draw()

	def keyOk(self):
		g = self.game
		if g.state != engine.PLAY:
			return self.restart()
		if len(g.word) == engine.LENGTH:
			return self.keyTry()
		g.add(self.rows()[self.cursor[0]][self.cursor[1]])
		self.note = ""
		self.draw()

	def keyDelete(self):
		if self.game.delete():
			self.note = ""
			self.draw()

	def keyNumber(self, n):
		if n == 0 and self.game.help():
			self.draw()

	def keyTry(self):
		g = self.game
		problem = g.enter(self.known())
		if problem and g.state == engine.PLAY:
			self.note = _("The word needs five letters") if problem == "short" else _("%s is not in the word list") % g.word
		else:
			self.note = ""
			if g.state != engine.PLAY and not problem:
				self.count()
		self.draw()

	def count(self):
		g = self.game
		won = g.state == engine.WON
		self.settings["played"] = self.settings.get("played", 0) + 1
		self.settings["won"] = self.settings.get("won", 0) + won
		self.settings["row"] = self.settings.get("row", 0) + 1 if won else 0
		self.settings["bestRow"] = max(self.settings.get("bestRow", 0), self.settings["row"])
		self.settings["seen"] = (self.settings.get("seen", []) + [g.answer])[-300:]
		self.keep()

	# ---- drawing ------------------------------------------------------------------------
	def draw(self):
		g = self.game
		for r in range(engine.TRIES):
			word, marks = g.guesses[r] if r < len(g.guesses) else (g.word if r == len(g.guesses) else "", None)
			for c in range(engine.LENGTH):
				letter = word[c] if c < len(word) else ""
				self.place("c%d_%d" % (r, c), MARKS[marks[c]] if marks else "typed" if letter else "free")
				self.setText("l%d_%d" % (r, c), letter)
		known = g.letters()
		i = 0
		for r, row in enumerate(self.rows()):
			left = 460 - (len(row) * KEY_STEP - KEY_STEP + KEY_W) // 2
			for c, letter in enumerate(row):
				x, y = left + c * KEY_STEP, KEY_Y + r * (KEY_H + 8)
				self.place("k%d" % i, "key" + MARKS[known[letter]] if letter in known else "key", x, y)
				self.moveBox("t%d" % i, x, y)
				self.setText("t%d" % i, letter)
				if (r, c) == self.cursor:
					self.place("cursor", "cursor", x - 4, y - 4)
				i += 1
		for i in range(i, KEYS):
			self.place("k%d" % i, None)
			self.setText("t%d" % i, "")
		s = self.settings
		info = [_("Words found: %d of %d") % (s.get("won", 0), s.get("played", 0)), _("In a row: %d (best %d)") % (s.get("row", 0), s.get("bestRow", 0)),
			_("Tip: letter %d is %s") % (g.tip + 1, g.answer[g.tip]) if g.tip is not None else _("0: a tip (once)")]
		status = self.note or (_("OK: try the word") if len(g.word) == engine.LENGTH else "")
		self.side(_("Language: %s") % {"en": _("English"), "de": _("German")}[g.language], info, status)
		text = ""
		if g.state != engine.PLAY:
			text = (_("Found!") if g.state == engine.WON else _("The word was %s") % g.answer) + "\n" + _("Press OK for a new word")
		self.message(text)
