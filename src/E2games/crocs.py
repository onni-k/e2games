# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Crocodile Camp screen.
import datetime

from . import _
from . import crocs_engine as engine
from . import theme
from .gamescreen import GameScreen

CELL = 60
X0, Y0 = 30, 70
CROCS = (4, 3, 5, 6)          # the usual number first
MOST = max(CROCS)
FIRST_DAY = datetime.date(2026, 1, 1)
TERRAIN = {engine.GRASS: "grass", engine.TREE: "tree", engine.WATER: "water", engine.STONE: "stone", engine.TENT: "tent"}


def today():
	return (datetime.date.today() - FIRST_DAY).days + 1


class E2Crocs(GameScreen):
	NAME = "crocs"
	ENGINE = engine
	GAME_CLASS = engine.Game

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.x, self.y = self.game.tent
		self.label("top", X0, 14, 860, 46, 26, theme.GOLD, "center")
		for y in range(engine.ROWS):
			for x in range(engine.COLS):
				self.pix("c%d_%d" % (x, y), X0 + x * CELL, Y0 + y * CELL, CELL, CELL, 2)
		for i in range(MOST):
			self.pix("croc%d" % i, 0, 0, CELL, CELL, 4)
		self.pix("cursor", 0, 0, CELL, CELL, 5)
		self.messageArea = (190, 270, 540, 150)

	def crocs(self):
		n = self.settings.get("crocs", CROCS[0])
		return n if n in CROCS else CROCS[0]

	def newGame(self, day=None):
		if day is None and self.settings.get("daily", True):
			day = today()
		if day:
			g = engine.Game(seed="crocs-%d-%d" % (day, self.crocs()), crocs=self.crocs())
		else:
			g = engine.Game(crocs=self.crocs())
		g.day = day
		return g

	def finished(self):
		return self.game.state == engine.SAFE

	def helpLines(self):
		return [_("Arrows: move"), _("OK: put a stone"), _("RED: take the stone back"), _("EXIT: save and back to menu"), "",
			_("The crocodiles want to get to your tent. Wall the camp in with stones on the grass: after every stone each crocodile comes one square nearer, through grass and water but not through trees or stones. When none can get to the tent, the camp is safe - the more land within the walls, the better.")]

	def colourKeys(self):
		return {"red": (_("take the stone back"), self.keyUndo), "green": (_("map of the day"), self.dailyGame),
			"yellow": (_("new map"), self.randomGame), "blue": (_("crocodiles (new map)"), self.nextCrocs)}

	# ---- keys ------------------------------------------------------------------------
	def keyMove(self, dx, dy):
		self.x = (self.x + dx) % engine.COLS
		self.y = (self.y + dy) % engine.ROWS
		self.draw()

	def keyOk(self):
		g = self.game
		if g.state == engine.SAFE:
			return self.dailyGame() if g.day else self.randomGame()
		if g.place(self.x, self.y):
			if g.state == engine.SAFE:
				self.remember()
			self.draw()

	def keyUndo(self):
		if self.game.undo():
			self.draw()

	def remember(self):
		g = self.game
		if g.day:
			key = "%d-%d" % (g.day, self.crocs())
			best = self.settings.setdefault("days", {})
			if g.area() > best.get(key, 0):
				if len(best) > 30:                     # only the latest days are kept
					best.clear()
				best[key] = g.area()
		self.settings["best"] = max(self.settings.get("best", 0), g.area())
		self.keep()

	def dailyGame(self):
		self.settings["daily"] = True
		self.restart()

	def randomGame(self):
		self.settings["daily"] = False
		self.restart()

	def nextCrocs(self):
		self.settings["crocs"] = CROCS[(CROCS.index(self.crocs()) + 1) % len(CROCS)]
		self.restart()

	def restart(self):
		self.game = self.newGame()
		self.x, self.y = self.game.tent
		self.draw()

	# ---- drawing ---------------------------------------------------------------------
	def draw(self):
		g = self.game
		safe = g.camp() if g.state == engine.SAFE else set()
		for y in range(engine.ROWS):
			for x in range(engine.COLS):
				kind = TERRAIN[g.at(x, y)]
				if (x, y) in safe and kind in ("grass", "water"):
					kind += "Safe"
				self.place("c%d_%d" % (x, y), kind, X0 + x * CELL, Y0 + y * CELL)
		for i in range(MOST):
			if i < len(g.crocs):
				x, y = g.crocs[i]
				self.place("croc%d" % i, "crocWater" if g.at(x, y) == engine.WATER else "croc", X0 + x * CELL, Y0 + y * CELL)
			else:
				self.place("croc%d" % i, None)
		self.place("cursor", "cursor" if g.state == engine.PLAY else None, X0 + self.x * CELL, Y0 + self.y * CELL)
		danger = g.danger()
		if g.state == engine.SAFE:
			top = _("The camp is safe: %d squares of land!") % g.area()
		elif g.state == engine.EATEN:
			top = _("A crocodile got to the tent!")
		else:
			top = _("Stones: %d    The nearest crocodile: %d squares away") % (g.stones, danger)
		self.setText("top", top)
		text = ""
		if g.state == engine.SAFE:
			text = _("Safe! %d squares of land with %d stones") % (g.area(), g.stones) + "\n" + _("Press OK for a new map")
		elif g.state == engine.EATEN:
			text = _("A crocodile got to the tent!") + "\n" + _("RED: take the stone back")
		self.message(text)
		info = [_("Map of the day %d") % g.day if g.day else _("Random map"), _("Crocodiles: %d") % len(g.crocs)]
		if g.day:
			best = self.settings.get("days", {}).get("%d-%d" % (g.day, self.crocs()))
			info.append(_("Best today: %s") % (best or "-"))
		info.append(_("Best of all: %d") % self.settings.get("best", 0))
		self.side(_("Wall in the camp"), info, "")
