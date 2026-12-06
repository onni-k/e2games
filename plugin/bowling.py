# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - bowling screen (Enigma2 front end for bowling_engine).
# The lane is seen from above; the view follows the ball down the lane.
import math
from time import time
try:
	from time import monotonic
except ImportError:
	monotonic = time

from enigma import ePoint, eSize, eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen
from Tools.Directories import resolveFilename, SCOPE_PLUGINS

from . import _
from .screenscale import screenScale
from .imageload import attachSkinImages, loadImage, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import bowling_engine as be

SCALE = 240                   # pixels per metre (see tools/make_bowling.py)
LANE_CX = 400                 # middle of the lane on a 1280x720 screen
LANE_W = 256
GUT_W = 29
FULL_W = LANE_W + 2 * GUT_W
FULL_X = LANE_CX - FULL_W // 2
VIEW_TOP, VIEW_BOT = 0, 720
VIEW_M = (VIEW_BOT - VIEW_TOP) / float(SCALE)
TILE_H = 340
TILE_M = TILE_H / float(SCALE)
APPROACH_H = 288
DECK_Y0, DECK_Y1 = be.HEAD_PIN - 0.4, be.PIT_END + 0.3
DECK_H = int(round((DECK_Y1 - DECK_Y0) * SCALE))
CAM_START = -1.2
CAM_MAX = DECK_Y1 - VIEW_M
PIN_BOX = 92
BALL = 60
GUIDES = 8
MINI_X, MINI_Y, MINI_W, MINI_H = 140, 40, 50, 640
POWER_X, POWER_Y, POWER_W, POWER_H = 205, 380, 30, 300
PANEL_X, PANEL_W = 620, 630
SHEET_Y, BOX_W = 112, 60
TICK_MS = 30
POWER_PERIOD = 1.7            # seconds for the power meter to go up and down
RESULT_TIME = 1.8             # how long the result of a roll is shown
SCORE_FILE = "/etc/enigma2/e2games_bowling.score"
PHASES = ("position", "aim", "spin", "power")


def readNumber(path, default=0):
	try:
		with open(path) as f:
			return int(f.read().strip())
	except Exception:
		return default


def writeNumber(path, value):
	try:
		with open(path, "w") as f:
			f.write("%d\n" % value)
	except Exception:
		pass


class E2Bowling(Screen, HelpableScreen):
	def __init__(self, session):
		self.colorKeys = {"red": _("RED: back to the previous step"), "yellow": _("YELLOW: new game")}
		scale, res = screenScale()
		self.laneScale = scale
		self.imgDir = resolveFilename(SCOPE_PLUGINS, "Extensions/E2games/images/%s/bowling/" % res)
		v = self.px
		bg = "#0e1220"
		parts = ['<screen name="E2Bowling" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), bg)]

		def pix(name, w, h, z):
			parts.append('<widget name="%s" position="0,0" size="%d,%d" zPosition="%d" alphatest="blend" />' % (name, v(w), v(h), z))

		def label(name, x, y, w, h, size, color, align="left", valign="center", extra="", z=8, transparent=True, back=bg):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" %szPosition="%d" %s/>' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, back, 'transparent="1" ' if transparent else "", z, extra))

		for i in range(3):
			pix("tile%d" % i, FULL_W, TILE_H, 1)
		pix("approach", FULL_W, APPROACH_H, 2)
		pix("arrows", LANE_W, 60, 2)
		pix("deck", FULL_W, DECK_H, 2)
		for i in range(GUIDES):
			pix("guide%d" % i, 10, 10, 3)
		for i in range(10):
			pix("pin%d" % i, PIN_BOX, PIN_BOX, 4)
		pix("ball", BALL, BALL, 5)
		# overview of the whole lane
		parts.append('<ePixmap pixmap="%smini.png" position="%d,%d" size="%d,%d" zPosition="1" alphatest="blend" />' % (self.imgDir, v(MINI_X), v(MINI_Y), v(MINI_W), v(MINI_H)))
		for i in range(10):
			pix("mpin%d" % i, 7, 7, 3)
		pix("mball", 10, 10, 4)
		# power meter
		parts.append('<widget name="powerFill" position="%d,%d" size="%d,%d" backgroundColor="#e0c030" zPosition="2" />' % (v(POWER_X + 3), v(POWER_Y), v(POWER_W - 6), v(POWER_H)))
		pix("powerFrame", POWER_W, POWER_H, 3)
		label("powerCaption", POWER_X - 40, POWER_Y - 30, POWER_W + 80, 26, 18, "#c8cce0", "center")
		# score sheet
		label("title", PANEL_X, 18, 300, 50, 38, "#ffffff")
		label("game", PANEL_X + 300, 26, 330, 40, 26, "#96d7ff", "right")
		for f in range(10):
			x = PANEL_X + f * (BOX_W + 3)
			label("fn%d" % f, x, SHEET_Y - 26, BOX_W, 24, 16, "#8088b0", "center")
			label("fm%d" % f, x, SHEET_Y, BOX_W, 30, 20, "#ffffff", "center", z=8, transparent=False, back="#1c2540")
			label("ft%d" % f, x, SHEET_Y + 32, BOX_W, 34, 22, "#ffd23c", "center", z=8, transparent=False, back="#1c2540")
		# pins left (seen from the bowler: back row on top)
		for i, (x, y) in enumerate(be.PIN_SPOTS):
			dx = PANEL_X + 70 + x * 140
			dy = SHEET_Y + 200 - (y - be.HEAD_PIN) * 140
			parts.append('<widget name="d%d" position="%d,%d" size="%d,%d" zPosition="3" alphatest="blend" />' % (i, v(dx - 12), v(dy - 12), v(24), v(24)))
		label("info", PANEL_X + 170, SHEET_Y + 84, 220, 120, 20, "#c8cce0", valign="top")
		label("result", PANEL_X + 380, SHEET_Y + 84, 250, 120, 34, "#ffd23c", "center", "center")
		label("phase", PANEL_X, SHEET_Y + 226, PANEL_W, 66, 22, "#ffffff", valign="top")
		label("helpCaption", PANEL_X, SHEET_Y + 296, PANEL_W, 32, 22, "#96d7ff")
		label("help", PANEL_X, SHEET_Y + 330, PANEL_W, 700 - SHEET_Y - 330 - keyHeight(self.colorKeys, PANEL_W, 17), 17, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, PANEL_X, 700, PANEL_W, 17, v, bg))
		label("message", FULL_X - 20, 230, FULL_W + 40, 200, 30, "#ffffff", "center", "center", 'borderWidth="2" borderColor="#000000" ', z=9)
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Bowling"))

		self.pixNames = ["tile0", "tile1", "tile2", "approach", "arrows", "deck", "ball", "mball", "powerFrame"]
		self.pixNames += ["guide%d" % i for i in range(GUIDES)] + ["pin%d" % i for i in range(10)]
		self.pixNames += ["mpin%d" % i for i in range(10)] + ["d%d" % i for i in range(10)]
		for name in self.pixNames:
			self[name] = Pixmap()
		self["powerFill"] = Label("")
		self["powerCaption"] = Label(_("Power"))
		self["title"] = Label("E2games")
		self["game"] = Label(_("Bowling"))
		for f in range(10):
			self["fn%d" % f] = Label(str(f + 1))
			self["fm%d" % f] = Label("")
			self["ft%d" % f] = Label("")
		self["info"] = Label("")
		self["result"] = Label("")
		self["phase"] = Label("")
		self["helpCaption"] = Label(_("Controls"))
		self["help"] = Label("\n".join((
			_("A throw has four steps, each ended with OK: 1. LEFT / RIGHT: where you stand  2. LEFT / RIGHT: direction  3. LEFT / RIGHT: spin (the ball curves near the pins)  4. power: press OK when the meter is where you want it."),
			_("EXIT: back to menu    HELP: remote control help"),
			"",
			_("Tip: hit the pins just to one side of the front pin, and curve the ball in with a little spin."))))
		keyLabels(self, self.colorKeys)
		self["message"] = Label("")

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Next step / throw")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keyAdjust(-1), _("Move / turn left")),
			"right": (lambda: self.keyAdjust(1), _("Move / turn right")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyBack, _("Back to the previous step")),
			"yellow": (self.keyNewGame, _("New game")),
		}, -1)

		self.game = be.Game(highscore=readNumber(SCORE_FILE))
		self.savedHigh = self.game.highscore
		self.phase = 0
		self.standX = 0.0           # where the bowler stands (m from the middle)
		self.angle = 0.0            # degrees
		self.spin = 0
		self.power = 0.0
		self.powerClock = 0.0
		self.cam = CAM_START
		self.resultLeft = 0.0
		self.doneLane = None
		self.pixmaps = {}
		self.drawn = {}
		self.lastTick = monotonic()
		self.gameTimer = eTimer()
		self.gameTimer.callback.append(self.tick)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.laneScale))

	def pic(self, name):
		if name not in self.pixmaps:
			self.pixmaps[name] = loadImage(self.imgDir + name + ".png")
		return self.pixmaps[name]

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in self.pixNames:
			self[name].hide()
		self.place("powerFrame", "power", POWER_X, POWER_Y)
		self.draw()
		self.lastTick = monotonic()
		self.gameTimer.start(TICK_MS, False)

	def gameStop(self):
		self.gameTimer.stop()
		self.storeHighscore()

	def storeHighscore(self):
		if self.game.highscore > self.savedHigh:
			self.savedHigh = self.game.highscore
			writeNumber(SCORE_FILE, self.savedHigh)

	# ---- keys -----------------------------------------------------------
	def aiming(self):
		return self.game.state == self.game.AIM and self.resultLeft <= 0

	def keyAdjust(self, step):
		if not self.aiming():
			return
		name = PHASES[self.phase]
		if name == "position":
			self.standX = max(-0.42, min(0.42, round(self.standX + step * 0.02, 2)))
		elif name == "aim":
			self.angle = max(-be.MAX_ANGLE, min(be.MAX_ANGLE, round(self.angle + step * 0.2, 1)))
		elif name == "spin":
			self.spin = max(-be.SPIN_STEPS, min(be.SPIN_STEPS, self.spin + step))
		self.draw()

	def keyOk(self):
		game = self.game
		if game.state == game.OVER:
			self.keyNewGame()
			return
		if not self.aiming():
			return
		if PHASES[self.phase] == "power":
			game.throw(self.standX, self.angle, self.spin, self.power)
			self.phase = 0
		else:
			self.phase += 1
			self.powerClock = 0.0
		self.draw()

	def keyBack(self):
		if self.aiming() and self.phase > 0:
			self.phase -= 1
			self.draw()

	def keyNewGame(self):
		self.storeHighscore()
		self.game.new_game()
		self.phase = 0
		self.cam = CAM_START
		self.resultLeft = 0.0
		self.draw()

	# ---- main loop ------------------------------------------------------
	def tick(self):
		try:
			now = monotonic()
			dt = min(now - self.lastTick, 0.1)
			self.lastTick = now
			if not self.execing:
				return
			game = self.game
			if self.resultLeft > 0:
				self.resultLeft -= dt
				if self.resultLeft <= 0:
					self.cam = CAM_START
			elif game.state == game.ROLL:
				lane = game.lane
				if game.update(dt):
					self.doneLane = lane       # keep showing this roll while its result is shown
					self.resultLeft = RESULT_TIME
					self.storeHighscore()
				ball = self.game.lane.ball if game.state == game.ROLL else None
				if ball:
					self.cam = max(CAM_START, min(CAM_MAX, ball["y"] - 1.2))
			elif game.state == game.AIM and PHASES[self.phase] == "power":
				self.powerClock += dt
				self.power = (1 - math.cos(self.powerClock * 2 * math.pi / POWER_PERIOD)) / 2.0
			self.draw()
		except Exception:
			# never let a game error take the whole GUI down: stop and leave
			import traceback
			traceback.print_exc()
			self.gameStop()
			self.close()

	# ---- drawing --------------------------------------------------------
	def sy(self, wy):
		"""Screen y of world distance wy down the lane."""
		return VIEW_BOT - (wy - self.cam) * SCALE

	def sx(self, wx):
		return LANE_CX + wx * SCALE

	def place(self, name, key, x=None, y=None):
		pos = None if x is None else (self.px(x), self.px(y))
		state = (key, pos)
		old = self.drawn.get(name)
		if old == state:
			return
		self.drawn[name] = state
		widget = self[name]
		if key is None:
			widget.hide()
			return
		if pos is not None and (old is None or old[1] != pos):
			widget.instance.move(ePoint(*pos))
		if old is None or old[0] != key:
			widget.instance.setPixmap(self.pic(key))
		if old is None or old[0] is None:
			widget.show()

	def visible(self, top, height):
		return top < VIEW_BOT and top + height > VIEW_TOP

	def setText(self, name, text):
		if self.drawn.get(name) != text:
			self.drawn[name] = text
			self[name].setText(text)

	def draw(self):
		game = self.game
		lane = self.doneLane if self.resultLeft > 0 and self.doneLane else game.lane
		cam = self.cam
		# the lane: repeating boards, the approach, arrows and the pin deck
		k0 = int(math.floor(cam / TILE_M))
		for i in range(3):
			k = k0 + i
			top = self.sy((k + 1) * TILE_M)
			self.place("tile%d" % i, "tile" if self.visible(top, TILE_H) else None, FULL_X, top)
		top = self.sy(0)
		self.place("approach", "approach" if self.visible(top, APPROACH_H) else None, FULL_X, top)
		top = self.sy(4.6) - 30
		self.place("arrows", "arrows" if self.visible(top, 60) else None, LANE_CX - LANE_W // 2, top)
		top = self.sy(DECK_Y1)
		self.place("deck", "deck" if self.visible(top, DECK_H) else None, FULL_X, top)
		# pins
		for p in lane.pins:
			name = "pin%d" % p.index
			if p.gone:
				self.place(name, None)
				self.place("mpin%d" % p.index, None)
				continue
			x, y = self.sx(p.x) - PIN_BOX / 2.0, self.sy(p.y) - PIN_BOX / 2.0
			if p.standing:
				key = "pin"
			else:
				key = "lying%d" % (int(round(math.degrees(p.angle) / 22.5)) % 16)
			self.place(name, key if self.visible(y, PIN_BOX) else None, int(x), int(y))
			mx = MINI_X + MINI_W / 2.0 + p.x / (2 * be.LANE_HALF) * (MINI_W - 12) - 3.5
			my = MINI_Y + MINI_H * (1 - p.y / be.PIT_END) - 3.5
			self.place("mpin%d" % p.index, "mini_pin" if p.standing else None, int(mx), int(my))
		# ball: rolling, or waiting where the bowler stands
		ball = lane.ball
		if (game.state == game.ROLL or self.resultLeft > 0) and ball:
			bx, by, roll = ball["x"], ball["y"], ball["roll"]
		elif game.state == game.AIM and self.resultLeft <= 0:
			bx, by, roll = self.standX, -0.25, 0.0
		else:
			bx = by = None
		if bx is not None and by < be.PIT_END:
			frame = int(roll / 0.17) % 4
			y = self.sy(by) - BALL / 2.0
			self.place("ball", "ball%d" % frame if self.visible(y, BALL) else None, int(self.sx(bx) - BALL / 2.0), int(y))
			mx = MINI_X + MINI_W / 2.0 + max(-1.0, min(1.0, bx / (2 * be.LANE_HALF))) * (MINI_W - 12) - 5
			my = MINI_Y + MINI_H * (1 - max(0.0, by) / be.PIT_END) - 5
			self.place("mball", "mini_ball", int(mx), int(my))
		else:
			self.place("ball", None)
			self.place("mball", None)
		# where the ball will go
		aiming = self.aiming()
		a = math.radians(self.angle)
		for i in range(GUIDES):
			if aiming and PHASES[self.phase] in ("aim", "spin", "power"):
				d = 0.5 + i * 0.32
				gx, gy = self.standX + math.sin(a) * d, -0.25 + math.cos(a) * d
				self.place("guide%d" % i, "guide", int(self.sx(gx) - 5), int(self.sy(gy) - 5))
			else:
				self.place("guide%d" % i, None)
		# power meter
		level = int(round(POWER_H * (self.power if aiming and PHASES[self.phase] == "power" else 0)))
		if self.drawn.get("powerLevel") != level:
			self.drawn["powerLevel"] = level
			fill = self["powerFill"]
			if level <= 0:
				fill.hide()
			else:
				fill.instance.resize(eSize(self.px(POWER_W - 6), self.px(level)))
				fill.instance.move(ePoint(self.px(POWER_X + 3), self.px(POWER_Y + POWER_H - level)))
				fill.show()
		self.drawPanel()

	def drawPanel(self):
		game = self.game
		marks = be.marks(game.rolls)
		totals = be.scores(game.rolls)
		for f in range(10):
			self.setText("fm%d" % f, " ".join(m for m in marks[f] if m) if f < len(marks) else "")
			self.setText("ft%d" % f, str(totals[f]) if f < len(totals) and totals[f] is not None else "")
		if self.resultLeft > 0 and self.doneLane:
			standing = set(self.doneLane.standing())
		elif game.state == game.AIM:
			standing = set(game.standing)
		else:
			standing = set(game.lane.standing())
		for i in range(10):
			key = "diagram_up" if i in standing else "diagram_down"
			if self.drawn.get("d%d" % i) != key:
				self.drawn["d%d" % i] = key
				self["d%d" % i].instance.setPixmap(self.pic(key))
				self["d%d" % i].show()
		frame = min(game.frame + 1, 10)
		self.setText("info", _("Frame %d, ball %d") % (frame, game.ball_in_frame + 1) + "\n" + _("Score: %d") % game.total() + "\n" + _("High score: %d") % game.highscore)
		# result of the last roll
		if self.resultLeft > 0 or game.state == game.OVER:
			last = game.last
			if last == "strike":
				text = _("STRIKE!")
			elif last == "spare":
				text = _("SPARE!")
			elif last == "gutter":
				text = _("Gutter ball")
			elif last == 1:
				text = _("1 pin")
			else:
				text = _("%d pins") % last
		else:
			text = ""
		self.setText("result", text)
		if game.state == game.OVER:
			msg = _("GAME OVER") + "\n" + _("Score: %d") % game.total()
			if game.new_highscore:
				msg += "\n" + _("New high score!")
			msg += "\n" + _("Press OK for a new game")
			self.setText("message", msg)
		else:
			self.setText("message", "")
		phase = PHASES[self.phase]
		if not self.aiming():
			text = ""
		elif phase == "position":
			text = _("1/4 Where you stand: LEFT / RIGHT, then OK")
		elif phase == "aim":
			text = _("2/4 Direction: LEFT / RIGHT, then OK") + "  (%+.1f°)" % self.angle
		elif phase == "spin":
			names = {0: _("none")}
			spin = names.get(self.spin, (_("left") if self.spin < 0 else _("right")) + " " + str(abs(self.spin)))
			text = _("3/4 Spin: LEFT / RIGHT, then OK") + "  (%s)" % spin
		else:
			text = _("4/4 Power: press OK to throw")
		self.setText("phase", text)
