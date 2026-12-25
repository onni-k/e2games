# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Nonogram screen.
import random

from . import _
from . import nonogram_engine as engine
from . import theme
from .gamescreen import GameScreen
from .imageload import PLUGIN_DIR

MOST = 15
KINDS = ("pictures", 5, 10, 15)          # pictures, or random puzzles of a size
AREA_X, AREA_Y, AREA_W, AREA_H = 30, 14, 860, 692
ROW_W, COLUMN_H = 170, 146      # room for the numbers


class E2Nonogram(GameScreen):
	NAME = "nonogram"
	ENGINE = engine
	GAME_CLASS = engine.Game
	NUMBERS = True

	def build(self):
		self.pictures = engine.load(PLUGIN_DIR)
		self.game = self.savedGame() or self.newGame()
		self.cursor = [0, 0]
		self.won = self.game.won()
		self.box("ground", 0, 0, 10, 10, theme.LINE, 1)
		for i in range(MOST * MOST):
			self.pix("c%d" % i, 0, 0, 36, 36, 3)
		for i in range(MOST):
			self.label("row%d" % i, 0, 0, ROW_W, 36, 21, theme.TEXT, "right")
			self.label("col%d" % i, 0, 0, 36, COLUMN_H, 18, theme.TEXT, "center", "bottom")
		for i in range(4):                            # thicker lines after five squares
			self.box("line%d" % i, 0, 0, 10, 10, theme.CAPTION, 4)
		self.box("barRow", 0, 0, 10, 10, theme.PANEL, 1)
		self.box("barColumn", 0, 0, 10, 10, theme.PANEL, 1)
		self.pix("cursor", 0, 0, 36, 36, 6)
		self.messageArea = (190, 560, 540, 100)

	def kind(self):
		kind = self.settings.get("kind", KINDS[0])
		return kind if kind in KINDS else KINDS[0]

	def newGame(self):
		kind = self.kind()
		if kind == "pictures":
			number = self.settings.get("picture", 0) % len(self.pictures)
			return engine.Game(self.pictures[number], number)
		return engine.Game(engine.randomPicture(kind, random.Random()))

	def finished(self):
		return self.won

	def helpLines(self):
		return [_("OK: fill a square or empty it"), _("RED: mark a square that stays empty"), _("1 / 3: previous / next picture"), _("0: take back"), _("EXIT: save and back to menu"), "",
			_("The numbers tell how long the filled runs of a row or column are, in this order. Between two runs at least one square is empty. Nothing has to be guessed.")]

	def colourKeys(self):
		return {"red": (_("mark"), self.keyCross), "green": (_("tip"), self.keyHint), "yellow": (_("new puzzle"), self.keyNew),
			"blue": (_("pictures / random puzzles"), self.nextKind)}

	# ---- keys --------------------------------------------------------------------------
	def restart(self):
		self.game = self.newGame()
		self.won = False
		self.cursor = [0, 0]
		self.draw()

	def turnPage(self, by):
		self.settings["picture"] = (self.settings.get("picture", 0) + by) % len(self.pictures)

	def keyNew(self):
		if self.kind() == "pictures" and self.won:
			self.turnPage(1)
		self.restart()

	def nextKind(self):
		self.settings["kind"] = KINDS[(KINDS.index(self.kind()) + 1) % len(KINDS)]
		self.restart()

	def keyMove(self, dx, dy):
		self.cursor = [(self.cursor[0] + dx) % self.game.w, (self.cursor[1] + dy) % self.game.h]
		self.draw()

	def put(self, value):
		if self.won:
			return self.keyNew()
		x, y = self.cursor
		self.game.set(x, y, engine.EMPTY if self.game.grid[y][x] == value else value)
		self.changed()

	def keyOk(self):
		self.put(engine.FILLED)

	def keyCross(self):
		if not self.won:
			self.put(engine.CROSS)

	def keyHint(self):
		if not self.won:
			at = self.game.hint()
			if at:
				self.cursor = list(at)
			self.changed()

	def keyNumber(self, n):
		if n == 0 and not self.won:
			at = self.game.undo()
			if at:
				self.cursor = list(at)
				self.draw()
		elif n in (1, 3) and self.kind() == "pictures":
			self.turnPage(n - 2)
			self.restart()

	def changed(self):
		self.won = self.game.won()
		if self.won and self.game.number is not None:
			done = set(self.settings.get("done", []))
			self.settings["done"] = sorted(done | {self.game.number})
			self.keep()
		self.draw()

	# ---- drawing ---------------------------------------------------------------------------
	def draw(self):
		g = self.game
		size = 36 if max(g.w, g.h) > 11 else 48
		left = AREA_X + ROW_W + (AREA_W - ROW_W - g.w * size) // 2 - 40 * (g.w * size < 500)
		top = AREA_Y + COLUMN_H + (AREA_H - COLUMN_H - g.h * size) // 2
		at = left, top, size
		self.moveBox("ground", left - 2, top - 2, g.w * size + 4, g.h * size + 4)
		names = {engine.EMPTY: "empty", engine.FILLED: "full", engine.CROSS: "cross"}
		for i in range(MOST * MOST):
			y, x = divmod(i, MOST)
			if x < g.w and y < g.h:
				value = g.grid[y][x]
				name = "picture" if self.won and value == engine.FILLED else "empty" if self.won else names[value]
				self.place("c%d" % i, "%s:%d" % (name, size), left + x * size, top + y * size)
			else:
				self.place("c%d" % i, None)
		for i in range(MOST):
			if i < g.h:
				self.moveBox("row%d" % i, left - ROW_W - 10, top + i * size, ROW_W, size)
				self.setText("row%d" % i, "  ".join(str(n) for n in g.rows[i]) or "0")
				self.tint("row%d" % i, g.rowDone(i))
			else:
				self.setText("row%d" % i, "")
			if i < g.w:
				self.moveBox("col%d" % i, left + i * size, top - COLUMN_H - 6, size, COLUMN_H)
				self.setText("col%d" % i, "\n".join(str(n) for n in g.columns[i]) or "0")
				self.tint("col%d" % i, g.columnDone(i))
			else:
				self.setText("col%d" % i, "")
		lines = [(left + x * size - 1, top, 2, g.h * size) for x in (5, 10) if x < g.w] + [(left, top + y * size - 1, g.w * size, 2) for y in (5, 10) if y < g.h]
		for i in range(4):
			self.setShown("line%d" % i, i < len(lines) and not self.won)
			if i < len(lines):
				self.moveBox("line%d" % i, *lines[i])
		x, y = self.cursor
		self.moveBox("barRow", left - ROW_W - 14, top + y * size, ROW_W + 10, size)
		self.moveBox("barColumn", left + x * size, top - COLUMN_H - 8, size, COLUMN_H + 4)
		self.place("cursor", None if self.won else "cursor:%d" % at[2], left + x * size, top + y * size)
		if g.number is not None:
			sub = _("Picture %d of %d") % (g.number + 1, len(self.pictures))
			info = [_("Solved: %d") % len(self.settings.get("done", []))]
			if g.number in self.settings.get("done", []) and not self.won:
				info.append(_("Already solved"))
		else:
			sub, info = _("Random puzzle"), []
		info = ["%d x %d" % (g.w, g.h)] + info + [_("Tips: %d") % g.hints]
		self.side(sub, info)
		self.message(_("Solved!") + "\n" + _("Press OK for the next puzzle") if self.won else "")

	def tint(self, name, done):
		"""The numbers of a finished line are grey."""
		if self.drawn.get("tint_" + name) != done:
			self.drawn["tint_" + name] = done
			from enigma import gRGB
			self[name].instance.setForegroundColor(gRGB(int((theme.MUTED if done else theme.TEXT)[1:], 16)))
