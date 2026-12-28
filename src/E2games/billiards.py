# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - eight-ball pool screen (Enigma2 front end for billiards_engine).
import math
from time import monotonic

from enigma import ePoint, eSize, eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .aimkeys import AimKeys
from .drawing import Drawing
from .registry import gameName, groupName
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import billiards_engine as be
from . import gamesave
from .seats import COMPUTER, REMOTE, Plan, Seats
from .storage import loadSettings, saveSettings

RAIL = 40
TABLE_X, TABLE_Y = 20, 170    # table image (with rails) on a 1280x720 screen
PLAY_X, PLAY_Y = TABLE_X + RAIL, TABLE_Y + RAIL
BALL = 26
ICON = 22
GUIDES = 40
OBJECT_GUIDES = 8
CUE_DOTS = 6
POWER_X, POWER_Y, POWER_W, POWER_H = 1010, 260, 30, 300
RIGHT_X, RIGHT_W = 1052, 216
TICK_MS = 30
POWER_PERIOD = 1.7
# a short press, then per second with the key held down, at first and at last (aimkeys.py)
AIM_STEP = 1.0, 12.0, 150.0   # degrees
FINE_STEP = 0.2, 1.5, 12.0
PLACE_STEP = 6, 60.0, 500.0   # places on the table
COMPUTER_DELAY = 0.7
SAVE_FILE = "/etc/enigma2/e2games_billiards.json"


class E2Billiards(Seats, AimKeys, Drawing, Screen, HelpableScreen):
	NAME = "billiards"

	def __init__(self, session):
		self.colorKeys = {"red": _("RED: back to aiming"), "green": _("GREEN: spin (none / follow / draw)"),
			"yellow": _("YELLOW: new game"), "blue": _("BLUE: computer level (new game)")}
		scale, res = screenScale()
		self.tableScale = scale
		self.imgDir = imageFolder("billiards")
		v = self.px
		bg = "#0f1418"
		parts = ['<screen name="E2Billiards" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), bg),
			'<ePixmap pixmap="%stable.png" position="%d,%d" size="%d,%d" zPosition="1" alphatest="blend" />' % (self.imgDir, v(TABLE_X), v(TABLE_Y), v(be.W + 2 * RAIL), v(be.H + 2 * RAIL))]

		def pix(name, w, h, z):
			parts.append('<widget name="%s" position="0,0" size="%d,%d" zPosition="%d" alphatest="blend" />' % (name, v(w), v(h), z))

		def label(name, x, y, w, h, size, color, align="left", valign="center", extra="", z=8):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" %s/>' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, bg, z, extra))

		for i in range(GUIDES):
			pix("g%d" % i, 6, 6, 2)
		for i in range(OBJECT_GUIDES):
			pix("o%d" % i, 6, 6, 2)
		for i in range(CUE_DOTS):
			pix("cue%d" % i, 7, 7, 4)
		pix("ghost", BALL, BALL, 3)
		pix("hand", 38, 38, 3)
		for n in range(16):
			pix("b%d" % n, BALL, BALL, 3)
		# top: the two players and the balls they have potted
		label("title", 20, 8, 260, 50, 38, "#ffffff")
		label("game", 20, 58, 260, 34, 24, "#96d7ff")
		for p in range(2):
			x = 300 + p * 360
			label("name%d" % p, x, 10, 340, 32, 24, "#ffffff")
			label("group%d" % p, x, 42, 340, 26, 19, "#c8cce0")
			for i in range(7):
				parts.append('<widget name="pot%d_%d" position="%d,%d" size="%d,%d" zPosition="3" alphatest="blend" />' % (p, i, v(x + i * (ICON + 4)), v(72), v(ICON), v(ICON)))
		label("status", 300, 104, 700, 56, 22, "#ffd23c", valign="top")
		label("spin", 20, 104, 270, 56, 19, "#c8cce0", valign="top")
		# power meter
		parts.append('<widget name="powerFill" position="%d,%d" size="%d,%d" backgroundColor="#e0c030" zPosition="2" />' % (v(POWER_X + 3), v(POWER_Y), v(POWER_W - 6), v(POWER_H)))
		pix("powerFrame", POWER_W, POWER_H, 3)
		label("powerCaption", POWER_X - 20, POWER_Y - 30, POWER_W + 40, 26, 17, "#c8cce0", "center")
		label("helpCaption", RIGHT_X, 170, RIGHT_W, 30, 22, "#96d7ff")
		label("help", RIGHT_X, 204, RIGHT_W, 700 - 204 - keyHeight(self.colorKeys, RIGHT_W, 15), 15, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, RIGHT_X, 700, RIGHT_W, 15, v, bg))
		label("message", PLAY_X + 200, PLAY_Y + 150, be.W - 400, 150, 30, "#ffffff", "center", "center", 'borderWidth="2" borderColor="#000000" ', z=9)
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Billiards"))

		self.pixNames = ["g%d" % i for i in range(GUIDES)] + ["o%d" % i for i in range(OBJECT_GUIDES)] + ["cue%d" % i for i in range(CUE_DOTS)]
		self.pixNames += ["ghost", "hand", "powerFrame"] + ["b%d" % n for n in range(16)]
		self.pixNames += ["pot%d_%d" % (p, i) for p in range(2) for i in range(7)]
		for name in self.pixNames:
			self[name] = Pixmap()
		for p in range(2):
			self["name%d" % p] = Label("")
			self["group%d" % p] = Label("")
		self["powerFill"] = Label("")
		self["powerCaption"] = Label(_("Power"))
		self["title"] = Label(_("Billiards"))
		self["game"] = Label(groupName("billiards"))
		self["status"] = Label("")
		self["spin"] = Label("")
		self["helpCaption"] = Label(_("Controls"))
		self["help"] = Label("\n".join((
			_("LEFT / RIGHT: aim"),
			_("UP / DOWN: aim finely"),
			_("OK: then the power meter, OK again to shoot"),
			_("Ball in hand: arrows move the white ball, OK puts it down"),
			_("EXIT: back to menu"),
			"",
			_("Eight-ball: pot all your own balls (solids 1-7 or stripes 9-15), then the black 8."))))
		keyLabels(self, self.colorKeys)
		self["message"] = Label("")

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Power meter / shoot / put the ball down")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.arrow(-1, 0), _("Aim left / move the ball")),
			"right": (lambda: self.arrow(1, 0), _("Aim right / move the ball")),
			"up": (lambda: self.arrow(0, -1), _("Aim finely / move the ball")),
			"down": (lambda: self.arrow(0, 1), _("Aim finely / move the ball")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyBack, _("Back to aiming")),
			"green": (self.keySpin, _("Spin (none / follow / draw)")),
			"yellow": (self.openSeats, _("New game")),
			"blue": (self.keyOpponent, _("Computer level (new game)")),
		}, -1)

		data = loadSettings(SAVE_FILE)
		self.settings = data
		if "seats" not in data:                       # the settings of older versions
			data["seats"] = [REMOTE, REMOTE if data.get("two") else COMPUTER]
		saved, extra = gamesave.restore("billiards", be, be.Game)
		if saved is not None and saved.state in (saved.PLACE, saved.AIM):
			self.game = saved            # the game you left last time
		else:
			self.game = be.Game(level=int(data.get("level", 1)) % len(be.LEVELS), two_players=self.seats()[1] != COMPUTER)
		wins = data.get("wins", [0, 0])
		if isinstance(wins, list) and len(wins) == 2:
			self.game.wins = [int(wins[0]), int(wins[1])]
		self.angle = 0.0
		self.spin = 0
		self.powerMode = False
		self.power = 0.0
		self.powerClock = 0.0
		self.handX, self.handY = be.HEAD_X, be.H / 2
		self.computer = None        # the computer's shot while it is shown: [angle now, target angle, power, time]
		self.computerWait = 0.0
		self.drawn = {}
		self.lastTick = monotonic()
		self.gameTimer = eTimer()
		self.gameTimer.callback.append(self.tick)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.tableScale))

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in self.pixNames:
			self[name].hide()
		self.place("powerFrame", "power", POWER_X, POWER_Y)
		self.startSeats()
		self.bindArrows()
		self.startTurn()
		self.lastTick = monotonic()
		self.runTimer(self.gameTimer, TICK_MS)

	def gameStop(self):
		self.gameTimer.stop()
		self.unbindArrows()
		game = self.game
		# balls still rolling stop first, and the shot counts
		for i in range(6000):
			if game.state != game.MOVING:
				break
			game.update(0.01)
		self.store()
		if game.state in (game.PLACE, game.AIM) and game.after_break:
			gamesave.store("billiards", game, be)
		else:
			gamesave.forget("billiards")

	def store(self):
		game = self.game
		saveSettings(SAVE_FILE, {"level": game.level, "two": game.two_players, "wins": game.wins, "seats": self.settings.get("seats")})

	def startTurn(self):
		"""A new shot begins: aim at something sensible, reset the meter."""
		game = self.game
		self.arrows.clear()
		self.powerMode = False
		self.power = 0.0
		self.computer = None
		self.computerWait = COMPUTER_DELAY
		if game.state == game.PLACE:
			c = game.table.cue()
			if c.potted or not game.place_ok(c.x, c.y):
				self.handX, self.handY = (be.HEAD_X - 40 if game.place_head else be.W / 4), be.H / 2
				while not game.place_ok(self.handX, self.handY) and self.handY > be.R + 10:
					self.handY -= 20
			else:
				self.handX, self.handY = c.x, c.y
		if game.state == game.AIM:
			self.aimAtTarget()
		self.draw()

	def aimAtTarget(self):
		game = self.game
		t = game.table
		c = t.cue()
		targets = [t.ball(n) for n in game.targets(game.turn)]
		if targets:
			b = min(targets, key=lambda b: (b.x - c.x) ** 2 + (b.y - c.y) ** 2)
			self.angle = math.degrees(math.atan2(b.y - c.y, b.x - c.x))

	# ---- keys -----------------------------------------------------------
	def humanTurn(self):
		game = self.game
		return game.state in (game.PLACE, game.AIM) and not game.computer_turn()

	def arrow(self, dx, dy, far=lambda speed: speed[0]):
		if not self.humanTurn():
			return
		game = self.game
		if game.state == game.PLACE:
			x = self.handX + dx * far(PLACE_STEP)
			y = self.handY + dy * far(PLACE_STEP)
			x = max(be.R, min((be.HEAD_X if game.place_head else be.W - be.R), x))
			y = max(be.R, min(be.H - be.R, y))
			self.handX, self.handY = x, y
		elif not self.powerMode:
			if dx:
				self.angle = (self.angle + dx * far(AIM_STEP)) % 360
			else:
				self.angle = (self.angle + dy * far(FINE_STEP)) % 360
		self.draw()

	def keyOk(self):
		game = self.game
		if game.state == game.OVER:
			self.keyNewGame()
			return
		if not self.humanTurn():
			return
		if game.state == game.PLACE:
			if game.place_cue(self.handX, self.handY):
				self.aimAtTarget()
			self.draw()
		elif not self.powerMode:
			self.powerMode = True
			self.powerClock = 0.0
			self.draw()
		else:
			self.shoot(self.angle, self.power)

	def shoot(self, angle, power):
		self.powerMode = False
		self.game.shoot(angle, power, self.spin)
		self.draw()

	def keyBack(self):
		if self.humanTurn() and self.powerMode:
			self.powerMode = False
			self.draw()

	def keySpin(self):
		self.spin = {0: 1, 1: -1, -1: 0}[self.spin]
		self.draw()

	def keyNewGame(self):
		self.game.new_game()
		self.store()
		self.startTurn()

	def keyOpponent(self):
		game = self.game
		game.level = (game.level + 1) % len(be.LEVELS)
		game.wins = [0, 0]
		self.keyNewGame()

	# ---- the players ----------------------------------------------------
	def seatPlan(self):
		return Plan(2, 2, [REMOTE, COMPUTER], first=(REMOTE,), extra=[("green", _("Spin"))])

	def gameTitle(self):
		return gameName("billiards")

	def useSeats(self, kinds):
		game = self.game
		if game.two_players != (kinds[1] != COMPUTER):
			game.wins = [0, 0]
		game.two_players = kinds[1] != COMPUTER
		self.keyNewGame()

	def turnSeat(self):
		return self.game.turn if self.humanTurn() else None

	def playerName(self, p):
		return self.phoneName(p) or _("Player %d") % (p + 1)

	# ---- main loop ------------------------------------------------------
	def tick(self):
		try:
			now = monotonic()
			dt = min(now - self.lastTick, 0.1)
			self.lastTick = now
			if not self.execing:
				return
			game = self.game
			if game.state == game.MOVING:
				if game.update(dt):
					self.store()
					self.startTurn()
					return
			elif game.computer_turn():
				self.computerStep(dt)
			elif self.powerMode:
				self.powerClock += dt
				self.power = (1 - math.cos(self.powerClock * 2 * math.pi / POWER_PERIOD)) / 2.0
			else:
				self.holdArrows(dt)
				return
			self.draw()
		except Exception:
			# never let a game error take the whole GUI down: stop and leave
			import traceback
			traceback.print_exc()
			self.gameStop()
			self.close()

	def computerStep(self, dt):
		"""The computer: put the ball down, turn the cue to its aim, then fill the meter and shoot."""
		game = self.game
		self.computerWait -= dt
		if self.computerWait > 0:
			return
		if game.state == game.PLACE:
			x, y = game.computer_place()
			game.place_cue(x, y)
			self.computerWait = COMPUTER_DELAY
			self.aimAtTarget()
			return
		if self.computer is None:
			angle, power, value = game.plan_shot()
			diff = (angle - self.angle + 180) % 360 - 180
			self.computer = [self.angle, self.angle + diff, power, 0.0]
			return
		start, target, power, clock = self.computer
		clock += dt
		self.computer[3] = clock
		turn = min(1.0, clock / 0.9)
		self.angle = (start + (target - start) * turn) % 360
		if clock > 1.0:
			self.powerMode = True
			self.power = min(power, (clock - 1.0) / 0.8)
			if self.power >= power:
				self.computer = None
				self.angle = target % 360
				self.shoot(self.angle, power)

	# ---- drawing --------------------------------------------------------
	def draw(self):
		game = self.game
		t = game.table
		placing = game.state == game.PLACE
		for b in t.balls:
			if b.n == 0 and placing:
				self.place("b0", "ball0", PLAY_X + self.handX - BALL / 2.0, PLAY_Y + self.handY - BALL / 2.0)
			elif b.potted:
				self.place("b%d" % b.n, None)
			else:
				self.place("b%d" % b.n, "ball%d" % b.n, PLAY_X + b.x - BALL / 2.0, PLAY_Y + b.y - BALL / 2.0)
		if placing:
			ok = game.place_ok(self.handX, self.handY)
			self.place("hand", "hand" if ok or int(monotonic() * 4) % 2 else None, PLAY_X + self.handX - 19, PLAY_Y + self.handY - 19)
		else:
			self.place("hand", None)
		self.drawAim()
		# power meter
		level = int(round(POWER_H * (self.power if self.powerMode else 0)))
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

	def drawAim(self):
		game = self.game
		t = game.table
		aiming = game.state == game.AIM
		c = t.cue()
		if aiming:
			ex, ey, hit = t.trace(self.angle)
			length = math.hypot(ex - c.x, ey - c.y)
			a = math.radians(self.angle)
			step = 18.0
			n = min(GUIDES, int(length / step))
		else:
			n = 0
			hit = None
		for i in range(GUIDES):
			if i < n:
				d = (i + 1) * step
				self.place("g%d" % i, "guide", PLAY_X + c.x + math.cos(a) * d - 3, PLAY_Y + c.y + math.sin(a) * d - 3)
			else:
				self.place("g%d" % i, None)
		if aiming:
			self.place("ghost", "ghost", PLAY_X + ex - BALL / 2.0, PLAY_Y + ey - BALL / 2.0)
		else:
			self.place("ghost", None)
		# the way the ball that is hit will go
		for i in range(OBJECT_GUIDES):
			gx = gy = None
			if hit is not None:
				ox, oy = hit.x - ex, hit.y - ey
				d0 = math.hypot(ox, oy) or 1.0
				d = be.R + 6 + i * 14
				gx, gy = hit.x + ox / d0 * d, hit.y + oy / d0 * d
			if gx is not None and 0 <= gx <= be.W and 0 <= gy <= be.H:
				self.place("o%d" % i, "aimline", PLAY_X + gx - 3, PLAY_Y + gy - 3)
			else:
				self.place("o%d" % i, None)
		# the cue behind the ball, pulled back with the power
		for i in range(CUE_DOTS):
			if aiming:
				back = be.R + 8 + (self.power * 60 if self.powerMode else 0) + i * 9
				self.place("cue%d" % i, "cue", PLAY_X + c.x - math.cos(a) * back - 3.5, PLAY_Y + c.y - math.sin(a) * back - 3.5)
			else:
				self.place("cue%d" % i, None)

	def drawPanel(self):
		game = self.game
		for p in range(2):
			if game.two_players:
				name = self.playerName(p)
			else:
				name = _("You") if p == 0 else _("Computer")
			mark = "▶ " if game.turn == p and game.state != game.OVER else ""
			self.setText("name%d" % p, "%s%s   (%s %d)" % (mark, name, _("wins"), game.wins[p]))
			group = game.groups[p]
			if group is None:
				text = _("Open table")
			else:
				text = _("Solids 1-7") if group == be.SOLIDS else _("Stripes 9-15")
			self.setText("group%d" % p, text)
			potted = sorted(game.potted_by[p])
			for i in range(7):
				self.place("pot%d_%d" % (p, i), "icon%d" % potted[i] if i < len(potted) else None)
		spins = {0: _("none"), 1: _("follow"), -1: _("draw")}
		self.setText("spin", _("Spin: %s") % spins[self.spin] + "\n" + _("Aim: %.1f°") % self.angle)
		who = self.playerName(game.turn) if game.two_players else (_("You") if game.turn == 0 else _("Computer"))
		messages = {"break": _("Break!"), "again": _("Potted - shoot again"), "miss": _("No ball potted - turn changes"),
			"foul_cue": _("Foul: the white ball went in. Ball in hand."), "foul_miss": _("Foul: no ball was hit. Ball in hand."),
			"foul_wrong": _("Foul: wrong ball hit first. Ball in hand.")}
		if game.state == game.OVER:
			self.setText("status", "")
			reasons = {"eight": _("The black went in"), "eight_early": _("The black went in too early"), "eight_foul": _("The black went in with a foul")}
			if game.two_players:
				won = _("%s wins!") % self.playerName(game.winner)
			else:
				won = _("You win!") if game.winner == 0 else _("The computer wins")
			self.setText("message", won + "\n" + reasons.get(game.message, "") + "\n" + _("Press OK for a new game"))
			return
		self.setText("message", "")
		if game.state == game.MOVING:
			status = ""
		elif game.state == game.PLACE:
			status = messages.get(game.message, "") + "\n" + _("%s: ball in hand") % who
		elif game.computer_turn():
			status = messages.get(game.message, "") + "\n" + _("The computer is aiming...")
		elif self.powerMode:
			status = _("%s: press OK to shoot") % who
		else:
			status = messages.get(game.message, "") + "\n" + _("%s: aim and press OK") % who
		self.setText("status", status)
