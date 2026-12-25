# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Roulette screen.
import math
from time import monotonic

from . import _
from . import roulette_engine as engine
from . import theme
from .boardscreen import nearest
from .gamescreen import GameScreen

CELL_W, CELL_H = 60, 62       # tools/make_more.py
TABLE_X, TABLE_Y = 40, 372    # the corner of the table's picture
FIRST_X, FIRST_Y = TABLE_X + CELL_W + CELL_W // 2, TABLE_Y + CELL_H // 2      # the middle of number 3
WHEEL, WHEEL_X, WHEEL_Y = 330, 60, 20
BALL_R = 122                  # the ball in its pocket
SPIN_S = 4.0
CHIPS_SHOWN = 40
PLACES = [(FIRST_X + x * CELL_W, FIRST_Y + y * CELL_H) for x, y, _numbers, _line in engine.SPOTS]


class E2Roulette(GameScreen):
	NAME = "roulette"
	ENGINE = engine
	GAME_CLASS = engine.Game
	BG = theme.TABLE
	NUMBERS = True

	def build(self):
		self.game = self.savedGame() or engine.Game()
		self.cursor = [s[2] for s in engine.SPOTS].index((17,))
		self.lines = False
		self.chip = self.settings.get("chip", 1) % len(engine.CHIPS)
		self.since = 0.0
		self.pix("wheel", WHEEL_X, WHEEL_Y, WHEEL, WHEEL, 1)
		self.pix("ball", 0, 0, 18, 18, 4)
		self.pix("table", TABLE_X, TABLE_Y, 14 * CELL_W, 5 * CELL_H, 1)
		self.pix("win", 0, 0, 40, 40, 5)
		for i in range(CHIPS_SHOWN):
			self.pix("chip%d" % i, 0, 0, 40, 40, 6)
			self.label("stake%d" % i, 0, 0, 40, 40, 13, theme.TEXT, "center", z=7)
		self.pix("cursor", 0, 0, 48, 48, 9)
		self.box("numberBack", 440, 30, 110, 110, theme.PANEL, 1)
		self.label("number", 440, 30, 110, 110, 58, theme.TEXT, "center")
		self.label("result", 570, 30, 320, 110, 24, theme.TEXT)
		self.label("past", 440, 150, 450, 34, 21, theme.SOFT)
		self.label("spotText", 440, 200, 450, 64, 23, theme.GOLD, valign="top")
		self.pix("chipNow", 440, 290, 40, 40, 6)
		self.label("chipText", 496, 290, 390, 40, 23, theme.TEXT)
		self.messageArea = (190, 270, 540, 150)

	def finished(self):
		return False

	def gameStop(self):
		self.game.finish()               # the ball was still rolling
		GameScreen.gameStop(self)

	def helpLines(self):
		return [_("OK: put a chip down"), _("1-5: size of the chip"), _("0: fields / the lines between them"), _("EXIT: save and back to menu"), "",
			_("On a line a chip counts for all numbers it touches. One number pays 35 to 1, two 17, three 11, four 8, six 5, a dozen or column 2 to 1. The chips are play money.")]

	def colourKeys(self):
		return {"red": (_("take the chips back"), self.keyBack), "green": (_("spin the wheel"), self.keySpin),
			"yellow": (_("the same bets again"), self.keyAgain), "blue": (_("size of the chip"), self.nextChip)}

	# ---- keys ----------------------------------------------------------------------
	def spinning(self):
		return self.game.state == engine.SPIN

	def keyOk(self):
		if not self.spinning():
			self.game.bet(self.cursor, engine.CHIPS[self.chip])
			self.draw()

	def keyBack(self):
		if not self.spinning():
			self.game.newRound()
			self.game.takeBack(self.cursor if self.cursor in self.game.bets else None)
			self.draw()

	def keyAgain(self):
		if self.game.again():
			self.draw()

	def nextChip(self):
		self.chip = self.settings["chip"] = (self.chip + 1) % len(engine.CHIPS)
		self.draw()

	def keyNumber(self, n):
		if 1 <= n <= len(engine.CHIPS):
			self.chip = self.settings["chip"] = n - 1
		elif n == 0:
			self.lines = not self.lines
			if not self.lines and engine.SPOTS[self.cursor][3]:
				here = PLACES[self.cursor]
				self.cursor = min((i for i, s in enumerate(engine.SPOTS) if not s[3]), key=lambda i: math.hypot(PLACES[i][0] - here[0], PLACES[i][1] - here[1]))
		self.draw()

	def keyMove(self, dx, dy):
		if self.spinning():
			return
		open_ = [i for i, s in enumerate(engine.SPOTS) if self.lines or not s[3]]
		points = [PLACES[i] for i in open_]
		self.cursor = open_[nearest(points, open_.index(self.cursor), dx, dy)]
		self.draw()

	def keySpin(self):
		if self.game.spin():
			self.since = monotonic()
			self.repeat(40)
			self.draw()

	def started(self):
		if self.spinning():                # cannot happen: gameStop() ends the round
			self.game.finish()

	def step(self):
		if not self.spinning():
			self.stepTimer.stop()
		elif monotonic() - self.since >= SPIN_S:
			self.stepTimer.stop()
			self.game.finish()
			self.draw()
		else:
			self.drawBall()

	# ---- drawing ----------------------------------------------------------------------
	def drawBall(self):
		g = self.game
		if g.result is None:
			return self.place("ball", None)
		angle, r = 2 * math.pi * engine.WHEEL.index(g.result) / 37, BALL_R
		if self.spinning():
			left = max(0.0, 1 - (monotonic() - self.since) / SPIN_S)
			angle -= 2 * math.pi * 7 * left * left          # seven times round, slower and slower
			r += 26 * min(1.0, left * 2.2)
		self.place("ball", "ball", WHEEL_X + WHEEL / 2.0 + math.sin(angle) * r - 9, WHEEL_Y + WHEEL / 2.0 - math.cos(angle) * r - 9)
		return None

	def spotName(self):
		numbers = engine.SPOTS[self.cursor][2]
		names = {"low": "1 - 18", "even": _("Even"), "red": _("Red"), "black": _("Black"), "odd": _("Odd"), "high": "19 - 36"}
		for name, group in engine.OUTSIDE.items():
			if tuple(group) == numbers:
				return names[name]
		if len(numbers) == 12:
			return "%d - %d" % (numbers[0], numbers[-1]) if numbers[1] == numbers[0] + 1 else _("Column") + " %d, %d ... %d" % (numbers[0], numbers[1], numbers[-1])
		return ", ".join(str(n) for n in numbers)

	def draw(self):
		g = self.game
		self.place("wheel", "wheel")
		self.place("table", "table")
		self.drawBall()
		on = sorted(g.bets, key=lambda s: PLACES[s])[:CHIPS_SHOWN]
		for i in range(CHIPS_SHOWN):
			if i < len(on):
				x, y = PLACES[on[i]]
				stake = g.bets[on[i]]
				size = max([k for k, c in enumerate(engine.CHIPS) if c <= stake] or [0])
				self.place("chip%d" % i, "chip%d" % size, x - 20, y - 20)
				self.moveBox("stake%d" % i, x - 20, y - 20)
				self.setText("stake%d" % i, str(stake) if stake < 10000 else "%dk" % (stake // 1000))
			else:
				self.place("chip%d" % i, None)
				self.setText("stake%d" % i, "")
		x, y = PLACES[self.cursor]
		self.place("cursor", None if self.spinning() else "table/chipcursor", x - 24, y - 24)
		done = g.state == engine.DONE
		if done:
			spot = [s[2] for s in engine.SPOTS].index((g.result,))
			self.place("win", "win", PLACES[spot][0] - 20, PLACES[spot][1] - 20)
		else:
			self.place("win", None)
		self.setShown("numberBack", done)
		self.setText("number", str(g.result) if done else "")
		text = ""
		if done:
			gain = g.won - g.staked
			text = (_("Red") if g.result in engine.RED else _("Black") if g.result else _("Zero")) + "\n"
			text += _("You win %d chips") % gain if gain > 0 else _("You lose %d chips") % -gain if gain < 0 else _("Nobody wins")
		elif self.spinning():
			text = _("The ball is rolling...")
		self.setText("result", text)
		self.setText("past", _("Last numbers:") + " " + "  ".join(str(n) for n in g.past[:7]) if g.past else "")
		pays = 36 // len(engine.SPOTS[self.cursor][2]) - 1
		self.setText("spotText", "" if self.spinning() else self.spotName() + "\n" + _("pays %d to 1") % pays)
		self.place("chipNow", "chip%d" % self.chip)
		self.setText("chipText", _("Chip: %d") % engine.CHIPS[self.chip])
		status = ""
		if done and g.chips < engine.CHIPS[0]:
			status = _("No chips left - OK brings you new ones")
		elif not self.spinning():
			status = _("GREEN: spin the wheel") if g.bets and not done else _("Place your bets")
		self.side(_("Bet: %d") % sum(g.bets.values()), [_("Chips: %d") % g.chips, _("Rounds: %d") % g.rounds], status)
