# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - minigolf screen (Enigma2 front end for minigolf_engine).
import math
from time import monotonic

from enigma import eSize, eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .aimkeys import AimKeys
from .drawing import Drawing
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import minigolf_engine as mg
from . import gamesave
from .registry import gameName
from .seats import REMOTE, Plan, Seats
from .storage import loadSettings, saveSettings

PF_X, PF_Y = 30, 40           # the course picture on a 1280x720 screen
SIDE_X, SIDE_W = 960, 300
BG = "#0e1a14"
BALL = 18
DOTS = 24
DOT_EVERY = 3                 # every third point of the aim line (4 px apart)
TICK_MS = 30
POWER_PERIOD = 1.7
POWER_X, POWER_Y, POWER_W, POWER_H = SIDE_X, 330, 300, 26
# degrees: a short press, then per second with the key held down, at first and at last (aimkeys.py)
AIM_STEP = 2.0, 15.0, 150.0
FINE_STEP = 0.5, 3.0, 20.0
PANEL_W, PANEL_H = 520, 200
CARD_X, CARD_Y, CARD_W, CARD_H = 20, 170, 860, 300
CARD_COLS = len(mg.HOLES) + 2   # name, 18 holes, total
CARD_ROWS = 2 + mg.PLAYERS      # hole numbers, par, players
NAME_W, COL_W, TOTAL_W = 110, 36, 70
SAVE_FILE = "/etc/enigma2/e2games_minigolf.json"


def millSize(L):
	return int(2 * L + 16)


class E2Minigolf(Seats, AimKeys, Drawing, Screen, HelpableScreen):
	ORIGIN = (PF_X, PF_Y)         # place() uses places in the playfield
	NAME = "minigolf"

	def __init__(self, session):
		self.colorKeys = {"red": _("RED: back to aiming"), "green": _("GREEN: number of players (new game)"),
			"yellow": _("YELLOW: new game"), "blue": _("BLUE: scorecard")}
		scale, res = screenScale()
		self.golfScale = scale
		self.imgDir = imageFolder("minigolf")
		v = self.px
		parts = ['<screen name="E2Minigolf" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), BG)]

		def pix(name, x, y, w, h, z):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" zPosition="%d" alphatest="blend" />' % (name, v(x), v(y), v(w), v(h), z))

		def label(name, x, y, w, h, size, color, align="left", valign="center", z=8):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" />' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, BG, z))

		self.pixNames = []
		pix("course", PF_X, PF_Y, mg.W, mg.H, 1)
		self.mills = sorted({m[2] for h in mg.HOLES for m in h.get("mills", [])})
		maxMills = max(len(h.get("mills", [])) for h in mg.HOLES)
		maxSliders = max(len(h.get("sliders", [])) for h in mg.HOLES)
		big = max(self.mills or [10])
		for i in range(maxMills):
			pix("mill%d" % i, PF_X, PF_Y, millSize(big), millSize(big), 4)
			self.pixNames.append("mill%d" % i)
		for i in range(maxSliders):
			pix("slider%d" % i, PF_X, PF_Y, 30, 60, 3)
			self.pixNames.append("slider%d" % i)
		for i in range(DOTS):
			pix("d%d" % i, PF_X, PF_Y, 6, 6, 2)
			self.pixNames.append("d%d" % i)
		pix("ball", PF_X, PF_Y, BALL, BALL, 3)
		pix("panel", PF_X + (mg.W - PANEL_W) // 2, PF_Y + (mg.H - PANEL_H) // 2, PANEL_W, PANEL_H, 9)
		pix("card", PF_X + CARD_X, PF_Y + CARD_Y, CARD_W, CARD_H, 9)
		self.pixNames += ["course", "ball", "panel", "card"]
		label("message", PF_X + (mg.W - PANEL_W) // 2 + 20, PF_Y + (mg.H - PANEL_H) // 2 + 14, PANEL_W - 40, PANEL_H - 28, 26, "#ffffff", "center", z=10)
		# the scorecard
		self.cardNames = []
		label("cardTitle", PF_X + CARD_X + 20, PF_Y + CARD_Y + 12, CARD_W - 40, 34, 24, "#96f0b4", "center", z=10)
		top = PF_Y + CARD_Y + 56
		for r in range(CARD_ROWS):
			x = PF_X + CARD_X + 16
			for c in range(CARD_COLS):
				w = NAME_W if c == 0 else (TOTAL_W if c == CARD_COLS - 1 else COL_W)
				color = "#96d7ff" if r == 0 else ("#8088b0" if r == 1 else "#ffffff")
				label("sc%d_%d" % (r, c), x, top + r * 38, w, 34, 18, color, "left" if c == 0 else "center", z=10)
				self.cardNames.append("sc%d_%d" % (r, c))
				x += w
		# side panel
		x = SIDE_X
		label("title", x, 30, SIDE_W, 46, 34, "#ffffff")
		label("hole", x, 80, SIDE_W, 32, 22, "#96d7ff")
		label("holeName", x, 112, SIDE_W, 28, 19, "#c8cce0")
		for p in range(mg.PLAYERS):
			label("p%d" % p, x, 150 + p * 30, SIDE_W, 30, 20, "#ffffff")
		label("status", x, 272, SIDE_W, 52, 19, "#ffd23c", valign="top")
		parts.append('<widget name="powerFill" position="%d,%d" size="%d,%d" backgroundColor="#e0c030" zPosition="7" />' % (v(POWER_X + 3), v(POWER_Y + 3), v(4), v(POWER_H - 6)))
		pix("powerFrame", POWER_X, POWER_Y, POWER_W, POWER_H, 8)
		self.pixNames.append("powerFrame")
		label("helpCaption", x, 372, SIDE_W, 30, 22, "#96d7ff")
		label("help", x, 404, SIDE_W, 700 - 404 - keyHeight(self.colorKeys, SIDE_W, 16), 16, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, x, 700, SIDE_W, 16, v, BG))
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Minigolf"))

		for name in self.pixNames:
			self[name] = Pixmap()
		for name in self.cardNames + ["cardTitle", "message", "hole", "holeName", "status", "powerFill"]:
			self[name] = Label("")
		for p in range(mg.PLAYERS):
			self["p%d" % p] = Label("")
		self["title"] = Label(_("Minigolf"))
		self["helpCaption"] = Label(_("Controls"))
		self["help"] = Label("\n".join((
			_("LEFT / RIGHT: aim"),
			_("UP / DOWN: aim finely"),
			_("OK: power meter, OK again: putt"),
			_("EXIT: back to menu"),
			"",
			_("18 holes. Water costs a stroke; a hole ends at 7 strokes."))))
		keyLabels(self, self.colorKeys)

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Power meter / putt / continue")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.arrow(-1, 0), _("Aim left")),
			"right": (lambda: self.arrow(1, 0), _("Aim right")),
			"up": (lambda: self.arrow(0, -1), _("Aim finely left")),
			"down": (lambda: self.arrow(0, 1), _("Aim finely right")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyBack, _("Back to aiming")),
			"green": (self.openSeats, _("Number of players (new game)")),
			"yellow": (self.openSeats, _("New game")),
			"blue": (self.keyCard, _("Scorecard")),
		}, -1)

		data = loadSettings(SAVE_FILE)
		self.settings = data
		if "seats" not in data:                       # the settings of older versions
			data["seats"] = [REMOTE] * max(1, min(mg.PLAYERS, int(data.get("players", 1))))
		self.best = int(data.get("best", 0))
		saved, extra = gamesave.restore("minigolf", mg, mg.Game)
		if saved is not None and saved.state != saved.OVER:
			self.game = saved            # the round you left last time
			if saved.state == saved.MOVING:
				# left while the ball rolled: it stops where it was
				saved.ball.vx = saved.ball.vy = 0.0
				saved.state = saved.AIM
		else:
			self.game = mg.Game(len(self.seats()))
		self.newBest = False
		self.angle = 0.0
		self.powerMode = False
		self.power = 0.0
		self.powerClock = 0.0
		self.showCard = False
		self.drawn = {}
		self.lastTick = monotonic()
		self.gameTimer = eTimer()
		self.gameTimer.callback.append(self.tick)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.golfScale))

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in self.pixNames:
			self[name].hide()
		for name in self.cardNames + ["cardTitle", "powerFill"]:
			self[name].hide()
		self.place("powerFrame", "power", POWER_X - PF_X, POWER_Y - PF_Y)
		self.startSeats()
		self.bindArrows()
		self.startShot()
		self.lastTick = monotonic()
		self.runTimer(self.gameTimer, TICK_MS)

	def gameStop(self):
		self.gameTimer.stop()
		self.unbindArrows()
		self.store()

	def store(self):
		saveSettings(SAVE_FILE, {"players": self.game.players, "best": self.best, "seats": self.settings.get("seats")})
		game = self.game
		started = game.hole > 0 or game.turn > 0 or game.strokes > 0
		if game.state != game.OVER and started:
			gamesave.store("minigolf", game, mg)
		else:
			gamesave.forget("minigolf")

	def startShot(self):
		"""Aim at the cup for a new shot."""
		game = self.game
		self.arrows.clear()
		self.powerMode = False
		self.power = 0.0
		if game.state == game.AIM:
			cx, cy = game.course.cup
			self.angle = math.degrees(math.atan2(cy - game.ball.y, cx - game.ball.x)) % 360
		self.draw()

	# ---- keys -----------------------------------------------------------
	def arrow(self, dx, dy, far=lambda speed: speed[0]):
		if self.game.state == self.game.AIM and not self.powerMode and not self.showCard:
			self.angle = (self.angle + (dx * far(AIM_STEP) if dx else dy * far(FINE_STEP))) % 360
			self.draw()

	def keyOk(self):
		game = self.game
		if self.showCard and game.state not in (game.HOLED, game.OVER):
			self.showCard = False
			self.draw()
			return
		if game.state == game.OVER:
			self.keyNewGame()
		elif game.state == game.HOLED:
			if self.lastOnHole() and not self.showCard:
				self.showCard = True          # the scorecard after everyone has played the hole
				self.draw()
				return
			self.showCard = False
			game.next()
			if game.state == game.OVER:
				self.finished()
			self.startShot()
		elif game.state == game.AIM:
			if not self.powerMode:
				self.powerMode = True
				self.powerClock = 0.0
			else:
				self.powerMode = False
				game.shoot(self.angle, self.power)
			self.draw()

	def keyBack(self):
		if self.powerMode:
			self.powerMode = False
			self.power = 0.0
			self.draw()

	# ---- the players ----------------------------------------------------
	def seatPlan(self):
		return Plan(1, mg.PLAYERS, [REMOTE], kinds=(REMOTE,), extra=[("red", _("Back to aiming"))])

	def gameTitle(self):
		return gameName("minigolf")

	def useSeats(self, kinds):
		self.game.players = len(kinds)
		self.keyNewGame()

	def turnSeat(self):
		game = self.game
		return game.turn if game.state == game.AIM else None

	def keyNewGame(self):
		self.game.new_game()
		self.showCard = False
		self.newBest = False
		self.store()
		self.startShot()

	def keyCard(self):
		if self.game.state not in (self.game.HOLED, self.game.OVER):
			self.showCard = not self.showCard
			self.draw()

	def finished(self):
		game = self.game
		if game.players == 1:
			total = game.total(0)
			if self.best == 0 or total < self.best:
				self.best = total
				self.newBest = True
		self.store()

	# ---- main loop ------------------------------------------------------
	def tick(self):
		try:
			now = monotonic()
			dt = min(now - self.lastTick, 0.1)
			self.lastTick = now
			if not self.execing:
				return
			game = self.game
			if game.update(dt):
				if game.state == game.AIM:
					self.startShot()
					return
			self.holdArrows(dt)
			if self.powerMode:
				self.powerClock += dt
				self.power = (1 - math.cos(self.powerClock * 2 * math.pi / POWER_PERIOD)) / 2.0
			self.draw()
		except Exception:
			# never let a game error take the whole GUI down: stop and leave
			import traceback
			traceback.print_exc()
			self.gameStop()
			self.close()

	def lastOnHole(self):
		return self.game.turn == self.game.players - 1

	# ---- drawing --------------------------------------------------------
	def setVisible(self, name, on):
		if self.drawn.get("vis_" + name) != on:
			self.drawn["vis_" + name] = on
			if on:
				self[name].show()
			else:
				self[name].hide()

	def playerName(self, p):
		return self.phoneName(p) or _("Player %d") % (p + 1)

	def holeName(self, n):
		names = (_("Straight"), _("Corner"), _("Bumpers"), _("Sand trap"), _("Pond"), _("Uphill"), _("Windmill"),
			_("Zigzag"), _("Funnel"), _("Hairpin"), _("Sand ring"), _("Gate"), _("Pocket"), _("Bowl"), _("Bridge"),
			_("Pinball"), _("Maze"), _("Finale"))
		return names[n] if n < len(names) else mg.HOLES[n]["name"]

	def draw(self):
		game = self.game
		course = game.course
		self.place("course", "hole%d" % (game.hole + 1), 0, 0)
		# moving obstacles
		for i in range(len([n for n in self.pixNames if n.startswith("mill")])):
			if i < len(course.mills):
				mill = course.mills[i]
				x, y, L, w = mill
				k = int(round(math.degrees(course.mill_angle(mill, game.clock)) / 5.0)) % 18
				s = millSize(L)
				self.place("mill%d" % i, "mill%d_%d" % (L, k), x - s / 2.0, y - s / 2.0, (s, s))
			else:
				self.place("mill%d" % i, None)
		for i in range(len([n for n in self.pixNames if n.startswith("slider")])):
			if i < len(course.sliders):
				sl = course.sliders[i]
				bx, by, bw, bh, vx, vy = course.slider_box(sl, game.clock)
				self.place("slider%d" % i, "slider%dx%d" % (sl[4], sl[5]), bx, by, (sl[4], sl[5]))
			else:
				self.place("slider%d" % i, None)
		# the ball and the aim line
		inCup = game.state in (game.HOLED, game.OVER)
		if inCup:
			self.place("ball", None)
		else:
			self.place("ball", "ball", game.ball.x - BALL / 2.0, game.ball.y - BALL / 2.0)
		aiming = game.state == game.AIM and not self.showCard
		pts = game.trace(self.angle)[DOT_EVERY - 1::DOT_EVERY] if aiming else []
		for i in range(DOTS):
			if i < len(pts):
				self.place("d%d" % i, "dot", pts[i][0] - 3, pts[i][1] - 3)
			else:
				self.place("d%d" % i, None)
		# power meter
		level = int(round((POWER_W - 6) * (self.power if self.powerMode else 0)))
		if self.drawn.get("powerLevel") != level:
			self.drawn["powerLevel"] = level
			if level <= 0:
				self["powerFill"].hide()
			else:
				self["powerFill"].instance.resize(eSize(self.px(level), self.px(POWER_H - 6)))
				self["powerFill"].show()
		self.drawPanel()

	def drawPanel(self):
		game = self.game
		n = game.hole
		self.setText("hole", _("Hole %d / %d") % (n + 1, len(mg.HOLES)) + "   " + _("Par %d") % mg.HOLES[n]["par"])
		self.setText("holeName", self.holeName(n))
		for p in range(mg.PLAYERS):
			if p < game.players:
				mark = "▶ " if p == game.turn and game.state != game.OVER else "   "
				diff = game.to_par(p)
				rel = "E" if diff == 0 else "%+d" % diff
				self.setText("p%d" % p, "%s%s:  %d  (%s)" % (mark, self.playerName(p), game.total(p), rel))
			else:
				self.setText("p%d" % p, "")
		who = self.playerName(game.turn)
		if game.state == game.MOVING:
			status = _("%s: stroke %d") % (who, game.strokes)
		elif game.state == game.AIM:
			status = _("%s: stroke %d") % (who, game.strokes + 1)
			if game.message == "water":
				status = _("Water! One penalty stroke.") + "\n" + status
			elif self.powerMode:
				status += "\n" + _("Press OK to putt")
		elif game.state == game.OVER and game.players == 1:
			status = _("Best total: %d") % self.best
		else:
			status = ""
		self.setText("status", status)
		# message
		msg = ""
		if game.state == game.HOLED and not self.showCard:
			strokes = game.scores[game.turn][n]
			if game.message == "max":
				msg = _("%d strokes - the hole is over") % mg.MAX_STROKES
			elif strokes == 1:
				msg = _("Hole in one!")
			else:
				names = {-3: _("Albatross!"), -2: _("Eagle!"), -1: _("Birdie!"), 0: _("Par"), 1: _("Bogey")}
				msg = _("In with %d strokes") % strokes + "\n" + names.get(strokes - mg.HOLES[n]["par"], "")
			msg = who + "\n" + msg + "\n" + _("Press OK")
		self.setText("message", msg)
		self.place("panel", "panel" if msg else None, (mg.W - PANEL_W) // 2, (mg.H - PANEL_H) // 2)
		self.setVisible("message", bool(msg))
		self.drawCard()

	def drawCard(self):
		game = self.game
		on = self.showCard or game.state == game.OVER
		self.place("card", "scorepanel" if on else None, CARD_X, CARD_Y)
		self.setVisible("cardTitle", on)
		for name in self.cardNames:
			self.setVisible(name, on)
		if not on:
			return
		if game.state == game.OVER:
			if game.players == 1:
				title = _("Total %d (par %d)") % (game.total(0), game.par_played(0))
				if self.newBest:
					title += "  -  " + _("New best!")
			else:
				win = game.winners()
				title = (_("%s wins!") % self.playerName(win[0])) if len(win) == 1 else _("A tie!")
			title += "   " + _("OK: new game")
		elif game.state == game.HOLED:
			title = _("Scorecard") + "   " + _("OK: next hole")
		else:
			title = _("Scorecard") + "   " + _("OK: back to the game")
		self.setText("cardTitle", title)
		last = CARD_COLS - 1
		for c in range(CARD_COLS):
			if c == 0:
				head, par = _("Hole"), _("Par")
			elif c == last:
				head, par = _("Total"), str(sum(h["par"] for h in mg.HOLES))
			else:
				head, par = str(c), str(mg.HOLES[c - 1]["par"])
			self.setText("sc0_%d" % c, head)
			self.setText("sc1_%d" % c, par)
			for p in range(mg.PLAYERS):
				name = "sc%d_%d" % (p + 2, c)
				if p >= game.players:
					text = ""
				elif c == 0:
					text = self.playerName(p)
				elif c == last:
					text = str(game.total(p))
				else:
					s = game.scores[p][c - 1]
					text = "" if s is None else str(s)
				self.setText(name, text)
