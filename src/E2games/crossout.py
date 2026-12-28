# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Cross Out screen.
from time import monotonic

from . import _
from . import crossout_engine as engine
from . import theme
from .gamescreen import GameScreen

CELL = 72
MOST = max(engine.SIZES)
TICK_MS = 1000


class E2CrossOut(GameScreen):
	NAME = "crossout"
	ENGINE = engine
	GAME_CLASS = engine.Game
	NUMBERS = True

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.r = self.c = 0
		self.since = monotonic()
		for i in range(MOST * MOST):
			self.pix("cell%d" % i, 0, 0, CELL, CELL, 2)
			self.label("n%d" % i, 0, 0, CELL, CELL, 34, theme.TEXT, "center", z=8)
			self.pix("mark%d" % i, 0, 0, CELL, CELL, 9)
		for i in range(MOST):
			for kind in ("row", "col"):
				self.pix("%sBack%d" % (kind, i), 0, 0, CELL, CELL, 2)
				self.label("%sSum%d" % (kind, i), 0, 0, CELL, CELL, 30, theme.GOLD, "center", z=8)
		self.pix("cursor", 0, 0, CELL, CELL, 10)
		self.messageArea = (190, 270, 540, 150)

	def newGame(self):
		return engine.Game(self.size())

	def size(self):
		size = self.settings.get("size", engine.SIZES[0])
		return size if size in engine.SIZES else engine.SIZES[0]

	def finished(self):
		return self.game.solved

	def helpLines(self):
		return [_("Arrows: move"), _("OK: cross out / keep / blank"), _("RED: cross out - GREEN: keep"), _("0: hint"), _("EXIT: save and back to menu"), "",
			_("Cross numbers out until the numbers left in each row and column add up to the sum at its end. A circle marks a number you keep. A row or column that is right lights up.")]

	def colourKeys(self):
		return {"red": (_("cross out"), lambda: self.markNow(engine.CROSS)), "green": (_("keep"), lambda: self.markNow(engine.KEEP)),
			"yellow": (_("new puzzle"), self.restart), "blue": (_("size (new puzzle)"), self.nextSize)}

	# ---- keys ------------------------------------------------------------------------
	def keyMove(self, dx, dy):
		n = self.game.size
		self.c, self.r = (self.c + dx) % n, (self.r + dy) % n
		self.draw()

	def keyOk(self):
		if self.game.solved:
			return self.restart()
		self.markNow(None)

	def markNow(self, what):
		g = self.game
		if g.mark(self.r, self.c, what):
			self.afterMove()

	def keyNumber(self, n):
		if n == 0 and self.game.hint():
			self.afterMove()

	def afterMove(self):
		g = self.game
		if g.solved:
			self.tick()
			key = str(g.size)
			best = self.settings.setdefault("best", {})
			if not g.helped and (key not in best or g.time < best[key]):
				best[key] = round(g.time)
				self.keep()
		self.draw()

	def nextSize(self):
		sizes = list(engine.SIZES)
		self.settings["size"] = sizes[(sizes.index(self.size()) + 1) % len(sizes)]
		self.restart()

	def restart(self):
		self.game = self.newGame()
		self.r = self.c = 0
		self.since = monotonic()
		self.draw()

	# ---- time -------------------------------------------------------------------------
	def started(self):
		self.since = monotonic()
		self.repeat(TICK_MS)

	def tick(self):
		now = monotonic()
		if not self.game.solved:
			self.game.time += min(now - self.since, 5.0)
		self.since = now

	def step(self):
		self.tick()
		self.drawSide()

	# ---- drawing ---------------------------------------------------------------------
	def origin(self):
		n = self.game.size
		return 30 + (860 - (n + 1) * CELL) // 2, 20 + (680 - (n + 1) * CELL) // 2

	def draw(self):
		g = self.game
		n = g.size
		x0, y0 = self.origin()
		for i in range(MOST * MOST):
			r, c = divmod(i, MOST)
			there = r < n and c < n
			x, y = x0 + c * CELL, y0 + r * CELL
			self.place("cell%d" % i, "cell" if there else None, x, y)
			if there:
				self.moveLabel("n%d" % i, x, y)
				mark = g.marks[r][c]
				self.place("mark%d" % i, {engine.CROSS: "cross", engine.KEEP: "keep"}.get(mark), x, y)
			else:
				self.place("mark%d" % i, None)
			self.setText("n%d" % i, str(g.numbers[r][c]) if there else "")
		for i in range(MOST):
			there = i < n
			rx, ry = x0 + n * CELL, y0 + i * CELL
			cx, cy = x0 + i * CELL, y0 + n * CELL
			self.place("rowBack%d" % i, ("sumDone" if g.rowDone(i) else "sum") if there else None, rx, ry)
			self.place("colBack%d" % i, ("sumDone" if g.colDone(i) else "sum") if there else None, cx, cy)
			if there:
				self.moveLabel("rowSum%d" % i, rx, ry)
				self.moveLabel("colSum%d" % i, cx, cy)
			self.setText("rowSum%d" % i, str(g.rowSums[i]) if there else "")
			self.setText("colSum%d" % i, str(g.colSums[i]) if there else "")
		self.place("cursor", None if g.solved else "cursor", x0 + self.c * CELL, y0 + self.r * CELL)
		text = ""
		if g.solved:
			text = _("Solved in %s!") % self.clock(g.time) + "\n" + _("Press OK for a new puzzle")
		self.message(text)
		self.drawSide()

	@staticmethod
	def clock(seconds):
		seconds = int(seconds)
		return "%d:%02d" % (seconds // 60, seconds % 60)

	def drawSide(self):
		g = self.game
		best = self.settings.get("best", {}).get(str(g.size))
		info = [_("Time: %s") % self.clock(g.time), _("Best: %s") % (self.clock(best) if best is not None else "-")]
		if g.helped:
			info.append(_("Hints: %d") % g.helped)
		self.side("%d x %d" % (g.size, g.size), info, "")
