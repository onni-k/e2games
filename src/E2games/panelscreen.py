# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - for games with more settings than colour keys: "new game" opens a
# panel with the settings.  Also rows of cards, and computer players that think
# in small steps, so that the receiver goes on answering.
#
# A game has options(), gameKeys() and gameOk(), gameMove(), gameNumber()
# instead of colourKeys(), keyOk(), keyMove() and keyNumber(), and newGame().
from time import monotonic

from enigma import gFont

from . import _
from . import theme
from .gamescreen import GameScreen
from .imageload import fittingSize

ROWS = 5
SLICE = 0.04                  # seconds of thinking at a time


class PanelScreen(GameScreen):
	THINK = 2.5                   # seconds a computer player may think
	PANEL_W = 620

	def buildPanel(self):
		"""The widgets of the panel, over everything else: last in build()."""
		self.panelOpen = False
		self.panelRow = 0
		self.panelNow = {}
		self.thought = None
		x, y, w, h = 460 - self.PANEL_W // 2, 170, self.PANEL_W, 120 + ROWS * 44
		self.box("panelEdge", x - 3, y - 3, w + 6, h + 6, theme.CAPTION, 70)
		self.box("panelBack", x, y, w, h, theme.PANEL, 71)
		self.label("panelTitle", x + 24, y + 12, w - 48, 40, 28, theme.TEXT, z=73, bg=theme.PANEL)
		self.box("panelBar", x + 12, y + 62, w - 24, 40, theme.LINE, 72)
		for i in range(ROWS):
			self.label("panelName%d" % i, x + 24, y + 62 + i * 44, w // 2 - 24, 40, 23, theme.SOFT, z=73, bg=theme.PANEL)
			self.label("panelValue%d" % i, x + w // 2, y + 62 + i * 44, w // 2 - 24, 40, 23, theme.GOLD, "right", z=73, bg=theme.PANEL)
		self.label("panelHelp", x + 24, y + h - 50, w - 48, 40, 18, theme.CAPTION, z=73, bg=theme.PANEL)
		self.panelAt = (x + 12, y + 62)

	# ---- to be filled in by the games --------------------------------------------
	def options(self):
		"""[(name in the settings, title, [(value, text), ...]), ...], the first value is the usual one"""
		return []

	def gameKeys(self):
		return {}

	def gameOk(self):
		pass

	def gameMove(self, dx, dy):
		pass

	def gameNumber(self, n):
		pass

	def newGame(self):
		raise NotImplementedError

	def begin(self):
		"""After a new game was made, and when a saved one goes on."""

	def option(self, name):
		values = [v for v, _text in dict((o[0], o[2]) for o in self.options())[name]]
		now = self.settings.get(name)
		return now if now in values else values[0]

	# ---- keys -------------------------------------------------------------------------
	def colourKeys(self):
		return {c: (text, lambda func=func: self.panelOpen or func()) for c, (text, func) in self.gameKeys().items()} | {
			"yellow": (_("new game"), self.keyPanel)}

	def keyPanel(self):
		if getattr(self, "openSeats", None):         # the players and the settings on the screen of the seats
			return self.openSeats()
		if self.panelOpen:
			return self.closePanel()
		self.panelOpen = True
		self.panelRow = 0
		self.panelNow = {o[0]: self.option(o[0]) for o in self.options()}
		self.drawPanel()

	def closePanel(self):
		self.panelOpen = False
		self.drawPanel()

	def keyExit(self):
		if self.panelOpen:
			self.closePanel()
		else:
			self.close()

	def keyOk(self):
		if not self.panelOpen:
			return self.gameOk()
		self.panelOpen = False
		self.settings.update(self.panelNow)
		self.drawPanel()
		self.restart()

	def keyMove(self, dx, dy):
		if not self.panelOpen:
			return self.gameMove(dx, dy)
		options = self.options()
		if dy:
			self.panelRow = (self.panelRow + dy) % len(options)
		else:
			name, _title, values = options[self.panelRow]
			at = [v for v, _text in values].index(self.panelNow[name])
			self.panelNow[name] = values[(at + dx) % len(values)][0]
		self.drawPanel()

	def keyNumber(self, n):
		if not self.panelOpen:
			self.gameNumber(n)

	def restart(self):
		self.stepTimer.stop()
		self.thought = None
		self.game = self.newGame()
		self.begin()
		self.draw()

	def started(self):
		if getattr(self, "startSeats", None):
			self.startSeats()
		self.drawPanel()
		self.begin()

	def useSeats(self, kinds):
		self.restart()

	def drawPanel(self):
		on = self.panelOpen
		options = self.options()
		for name in ("panelEdge", "panelBack", "panelBar"):
			self.setShown(name, on)
		self.setText("panelTitle", _("New game") if on else "")
		self.setText("panelHelp", _("Arrows: change - OK: start - EXIT: back to the game") if on else "")
		self.moveBox("panelBar", self.panelAt[0], self.panelAt[1] + 44 * self.panelRow)
		for i in range(ROWS):
			title = value = ""
			if on and i < len(options):
				name, title, values = options[i]
				value = "<  %s  >" % dict(values)[self.panelNow[name]]
			self.setText("panelName%d" % i, title)
			self["panelName%d" % i].instance.setFont(gFont("Regular", self.px(fittingSize(title, self.PANEL_W // 2 - 24, 40, 23))))
			self.setText("panelValue%d" % i, value)

	# ---- a computer player thinks --------------------------------------------------
	def think(self, ideas, done, pause=0.7):
		"""ideas gives better and better moves; the last one goes to done(), not
		sooner than after `pause` seconds."""
		self.thought = [ideas, done, None, monotonic(), pause]
		self.later(20)

	def timerStep(self):
		if self.panelOpen and not self.repeating:
			self.stepTimer.start(300, True)
		elif self.thought and self.execing:
			self.goOnThinking()
		else:
			GameScreen.timerStep(self)

	def goOnThinking(self):
		ideas, done, _best, since, pause = self.thought
		start = now = monotonic()
		while ideas is not None and now - start < SLICE:
			try:
				self.thought[2] = next(ideas)
			except StopIteration:
				ideas = self.thought[0] = None
			now = monotonic()
		if now - since > self.THINK and self.thought[2] is not None:
			ideas = self.thought[0] = None
		if ideas is not None:
			self.later(15)
		elif now - since < pause:
			self.later(1000 * (pause - now + since) + 5)
		else:
			move, self.thought = self.thought[2], None
			done(move)

	# ---- cards ---------------------------------------------------------------------------
	def row(self, prefix, room, pictures, x0, x1, y, width, step, up=(), lift=18, middle=True):
		"""A row of cards from x0 to x1 in the widgets prefix0, prefix1, ...; those in
		`up` stand higher.  Gives the places of the cards."""
		n = min(len(pictures), room)
		if n > 1:
			step = min(step, (x1 - x0 - width) / float(n - 1))
		left = x0 + ((x1 - x0) - (width + step * (n - 1))) / 2.0 if middle else x0
		found = []
		for i in range(room):
			if i < n:
				found.append((int(left + i * step), y - (lift if i in up else 0)))
				self.place("%s%d" % (prefix, i), pictures[i], *found[-1])
			else:
				self.place("%s%d" % (prefix, i), None)
		return found
