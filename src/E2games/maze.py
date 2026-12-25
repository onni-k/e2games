# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Mouse Maze screen (Enigma2 front end for maze_engine).
from time import monotonic

from enigma import ePoint, eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .registry import gameName
from .drawing import Drawing
from .registry import groupName
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import maze_engine as me
from . import gamesave
from .storage import readNumber, writeNumber

TILE = 26
SPRITE = 36                   # see tools/make_maze.py
MAZE_X, MAZE_Y = 40, 74       # maze image on a 1280x720 screen
PANEL_X, PANEL_W = 790, 450
TICK_MS = 30
SPEED_FILE = "/etc/enigma2/e2games_maze.speed"
GAME_SPEEDS = (0.4, 0.55, 0.7, 0.85, 1.0)   # share of full speed; 1.0 is the fastest
SPEED_DEFAULT = 2
LEVEL_FILE = "/etc/enigma2/e2games_maze.level"


def scoreFile(difficulty):
	"""Every difficulty has its own high score."""
	return SCORE_FILE + (".easy", "", ".hard")[difficulty]


SCORE_FILE = "/etc/enigma2/e2games_maze.score"
CRUMB_CELLS = sorted({(c, r) for layout in me.MAZES for r, row in enumerate(layout) for c, ch in enumerate(row) if ch in ".o"})


class E2Maze(Drawing, Screen, HelpableScreen):
	def __init__(self, session):
		self.colorKeys = {"red": _("RED: difficulty (new game)"), "green": _("GREEN: game speed"), "yellow": _("YELLOW: new game"), "blue": _("BLUE: pause")}
		scale, res = screenScale()
		self.mazeScale = scale
		self.imgDir = imageFolder("maze")
		v = self.px
		mw, mh = me.COLS * TILE, me.ROWS * TILE
		parts = ['<screen name="E2Maze" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="#000000">' % (v(1280), v(720)),
			'<widget name="maze" position="%d,%d" size="%d,%d" zPosition="1" />' % (v(MAZE_X), v(MAZE_Y), v(mw), v(mh))]
		self.crumbNames = {}
		for i, (c, r) in enumerate(CRUMB_CELLS):
			name = "k%d" % i
			self.crumbNames[(c, r)] = name
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" zPosition="2" alphatest="blend" />' % (
				name, v(MAZE_X + c * TILE), v(MAZE_Y + r * TILE), v(TILE), v(TILE)))
		for name in ("bonus", "cat0", "cat1", "cat2", "cat3", "mouse"):
			parts.append('<widget name="%s" position="0,0" size="%d,%d" zPosition="%d" alphatest="blend" />' % (
				name, v(SPRITE), v(SPRITE), 4 if name == "mouse" else 3))

		def label(name, x, y, w, h, size, color, align="left", valign="center", extra="", z=5):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="#000000" transparent="1" zPosition="%d" %s/>' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, z, extra))

		label("popup", 0, 0, 90, 30, 20, "#80e8ff", "center", z=6)
		label("title", PANEL_X, 30, PANEL_W, 50, 38, "#ffffff")
		label("game", PANEL_X, 80, PANEL_W, 36, 26, "#96d7ff")
		label("scoreCaption", PANEL_X, 136, 200, 30, 22, "#8088b0")
		label("score", PANEL_X, 164, 200, 52, 42, "#ffd23c")
		label("highCaption", PANEL_X + 220, 136, 220, 30, 22, "#8088b0")
		label("high", PANEL_X + 220, 164, 220, 52, 42, "#ffffff")
		label("levelCaption", PANEL_X, 230, 200, 30, 22, "#8088b0")
		label("level", PANEL_X, 258, 200, 44, 34, "#ffffff")
		label("livesCaption", PANEL_X + 220, 230, 220, 30, 22, "#8088b0")
		label("lives", PANEL_X + 220, 258, 220, 44, 34, "#ffffff")
		label("speed", PANEL_X, 300, PANEL_W, 28, 20, "#c8cce0")
		label("helpCaption", PANEL_X, 330, PANEL_W, 34, 24, "#96d7ff")
		label("help", PANEL_X, 368, PANEL_W, 700 - 368 - keyHeight(self.colorKeys, PANEL_W, 18), 18, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, PANEL_X, 700, PANEL_W, 18, v))
		label("message", MAZE_X + 150, MAZE_Y + 11 * TILE, mw - 300, 2 * TILE, 26, "#ffe060", "center", "center", 'borderWidth="2" borderColor="#000000" ', z=6)
		label("bigMessage", MAZE_X + 100, MAZE_Y + 5 * TILE, mw - 200, 6 * TILE, 30, "#ffffff", "center", "center", 'borderWidth="2" borderColor="#000000" ', z=6)
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + gameName("maze"))

		self["maze"] = Pixmap()
		for name in self.crumbNames.values():
			self[name] = Pixmap()
		for name in ("bonus", "cat0", "cat1", "cat2", "cat3", "mouse"):
			self[name] = Pixmap()
		self["popup"] = Label("")
		self["title"] = Label(gameName("maze"))
		self["game"] = Label(groupName("maze"))
		self["scoreCaption"] = Label(_("Score"))
		self["score"] = Label("0")
		self["highCaption"] = Label(_("High score"))
		self["high"] = Label("0")
		self["levelCaption"] = Label(_("Level"))
		self["level"] = Label("1")
		self["livesCaption"] = Label(_("Lives"))
		self["lives"] = Label("")
		self["speed"] = Label("")
		self["helpCaption"] = Label(_("Controls"))
		self["help"] = Label("\n".join((
			_("Arrows: run (the mouse turns at the next corner)"),
			_("OK: new game when the game is over"),
			_("EXIT: back to menu"),
			_("HELP: remote control help"),
			"",
			_("Eat all the cheese crumbs and keep away from the cats. After a big piece of cheese the cats are scared for a while and you can catch them. A cake slice now and then gives extra points."))))
		keyLabels(self, self.colorKeys)
		self["message"] = Label("")
		self["bigMessage"] = Label("")

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("New game when the game is over")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keySteer("left"), _("Run left")),
			"right": (lambda: self.keySteer("right"), _("Run right")),
			"up": (lambda: self.keySteer("up"), _("Run up")),
			"down": (lambda: self.keySteer("down"), _("Run down")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyLevel, _("Difficulty (new game)")),
			"green": (self.keySpeed, _("Game speed")),
			"yellow": (self.keyNewGame, _("New game")),
			"blue": (self.keyPause, _("Pause")),
		}, -1)

		level = readNumber(LEVEL_FILE, 1)
		level = level if level in (0, 1, 2) else 1
		self.game = me.Maze(highscore=readNumber(scoreFile(level)), difficulty=level)
		self.savedHigh = self.game.highscore
		saved, extra = gamesave.restore("maze", me, me.Maze)
		if saved is not None and saved.state == saved.PAUSE and saved.difficulty == level:
			saved.highscore = max(saved.highscore, self.savedHigh)
			self.game = saved            # the game you left last time, waiting paused
		self.speedIndex = readNumber(SPEED_FILE, SPEED_DEFAULT)
		if not 0 <= self.speedIndex < len(GAME_SPEEDS):
			self.speedIndex = SPEED_DEFAULT
		self.drawn = {}
		self.facing = "left"
		self.lastTick = monotonic()
		self.gameTimer = eTimer()
		self.gameTimer.callback.append(self.tick)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.mazeScale))

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in list(self.crumbNames.values()) + ["bonus", "cat0", "cat1", "cat2", "cat3", "mouse"]:
			self[name].hide()
		self.draw()
		self.lastTick = monotonic()
		self.runTimer(self.gameTimer, TICK_MS)

	def gameStop(self):
		self.gameTimer.stop()
		game = self.game
		# a mouse being caught or a cleared maze plays out first
		for i in range(1000):
			if game.state not in (game.DYING, game.CLEAR):
				break
			game.update(0.02)
		self.storeHighscore()
		if game.state == game.PLAY or game.state == game.PAUSE or (game.state == game.READY and (game.score or game.level > 1)):
			if game.state != game.PAUSE:
				game.toggle_pause()
			gamesave.store("maze", game, me)
		else:
			gamesave.forget("maze")

	def storeHighscore(self):
		if self.game.highscore > self.savedHigh:
			self.savedHigh = self.game.highscore
			writeNumber(scoreFile(self.game.difficulty), self.savedHigh)

	# ---- keys -----------------------------------------------------------
	def keySteer(self, direction):
		if self.game.state != self.game.PAUSE:
			self.game.steer(direction)

	def keyOk(self):
		if self.game.state == self.game.OVER:
			self.keyNewGame()
		elif self.game.state == self.game.PAUSE:
			self.keyPause()

	def keyNewGame(self):
		self.storeHighscore()
		self.game.new_game()
		self.draw()

	def keyLevel(self):
		self.storeHighscore()
		level = (self.game.difficulty + 1) % len(me.DIFFICULTY)
		writeNumber(LEVEL_FILE, level)
		self.savedHigh = readNumber(scoreFile(level))
		self.game = me.Maze(highscore=self.savedHigh, difficulty=level)
		self.facing = "left"
		self.draw()

	def keySpeed(self):
		self.speedIndex = (self.speedIndex + 1) % len(GAME_SPEEDS)
		writeNumber(SPEED_FILE, self.speedIndex)
		self.draw()

	def keyPause(self):
		self.game.toggle_pause()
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
			game.update(dt * GAME_SPEEDS[self.speedIndex])
			if game.state == game.OVER:
				self.storeHighscore()
			self.draw()
		except Exception:
			# never let a game error take the whole GUI down: stop and leave
			import traceback
			traceback.print_exc()
			self.gameStop()
			self.close()

	# ---- drawing --------------------------------------------------------
	def sprite(self, name, key, pos=None):
		"""Show picture `key` centred on tile position pos, or hide (key None)."""
		# a hidden widget has no place: it must be moved again when it is shown
		state = (key, pos if key is not None else None)
		old = self.drawn.get(name)
		if old == state:
			return
		self.drawn[name] = state
		widget = self[name]
		if key is None:
			widget.hide()
			return
		if old is None or old[1] != pos:
			x = MAZE_X + pos[0] * TILE + (TILE - SPRITE) / 2.0
			y = MAZE_Y + pos[1] * TILE + (TILE - SPRITE) / 2.0
			widget.instance.move(ePoint(self.px(x), self.px(y)))
		if old is None or old[0] != key:
			widget.instance.setPixmap(self.pic(key))
		if old is None or old[0] is None:
			widget.show()

	def draw(self):
		game = self.game
		mazeName = "maze%d" % ((game.level - 1) % len(me.MAZES))
		if self.drawn.get("maze") != mazeName:
			self.drawn["maze"] = mazeName
			self["maze"].instance.setPixmap(self.pic(mazeName))
		# crumbs
		for cell, name in self.crumbNames.items():
			value = game.crumbs.get(cell)
			key = None if not value else ("big" if value == me.BIG else "crumb")
			if key == "big" and game.state == game.PLAY and int(game.clock * 4) % 2:
				key = None                       # big cheese blinks
			if self.drawn.get(name) != key:
				self.drawn[name] = key
				if key:
					self[name].instance.setPixmap(self.pic(key))
					self[name].show()
				else:
					self[name].hide()
		# mouse
		m = game.mouse
		if m.dir:
			self.facing = m.dir
		mx, my = m.pos
		if game.state == game.DYING:
			self.sprite("mouse", "hurt", (round(mx, 2), round(my, 2)))
		elif game.state == game.OVER:
			self.sprite("mouse", None)
		else:
			frame = int(game.mouth * 8) % 2 if m.dir and game.state == game.PLAY else 0
			self.sprite("mouse", "mouse_%s%d" % (self.facing, frame), (round(mx, 2), round(my, 2)))
		# cats
		showCats = game.state in (game.READY, game.PLAY, game.PAUSE)
		frame = int(game.clock * 6) % 2
		for cat in game.cats:
			name = "cat%d" % cat.index
			if not showCats:
				self.sprite(name, None)
				continue
			look = game.cat_look(cat)
			direction = cat.dir or "left"
			if look == "eyes":
				key = "eyes_" + direction
			elif look in ("fright", "flash"):
				key = "%s%d" % (look, frame)
			else:
				key = "%s_%s%d" % (look, direction, frame)
			x, y = game.cat_pos(cat)
			self.sprite(name, key, (round(x, 2), round(y, 2)))
		if game.bonus and showCats:
			self.sprite("bonus", "bonus", game.bonus[0])
		else:
			self.sprite("bonus", None)
		# score popup
		popup = game.popup
		if popup and game.state != game.OVER:
			x, y, points, left = popup
			pos = (self.px(MAZE_X + x * TILE + TILE / 2.0 - 45), self.px(MAZE_Y + y * TILE - 30))
			if self.drawn.get("popupPos") != pos:
				self.drawn["popupPos"] = pos
				self["popup"].instance.move(ePoint(*pos))
			self.setText("popup", str(points))
		else:
			self.setText("popup", "")
		# panel
		self.setText("speed", _("Speed: %d %%") % int(round(GAME_SPEEDS[self.speedIndex] * 100)) + "   " + (_("easy"), _("normal"), _("hard"))[game.difficulty])
		self.setText("score", str(game.score))
		self.setText("high", str(game.highscore))
		self.setText("level", str(game.level))
		self.setText("lives", str(max(0, game.lives)))
		if game.state == game.READY:
			msg = _("Ready!")
		elif game.state == game.CLEAR:
			msg = _("Well done!")
		else:
			msg = ""
		self.setText("message", msg)
		if game.state == game.OVER:
			big = _("GAME OVER")
			if game.new_highscore:
				big += "\n" + _("New high score!")
			big += "\n" + _("Press OK for a new game")
		elif game.state == game.PAUSE:
			big = _("Paused") + "\n" + _("Press BLUE to continue")
		else:
			big = ""
		self.setText("bigMessage", big)
