# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Darts screen: the cottage board and the darts board.
from time import monotonic

from enigma import eActionMap

from . import _
from . import darts_engine as engine
from .gamescreen import GameScreen
from .seats import COMPUTER, REMOTE, Plan, Seats
from .glide import LOST_KEY

BOARD = 660                   # the board picture, on a 1280x720 screen
BX, BY = 460 - BOARD // 2, 30
CX, CY = 460, BY + BOARD // 2
MM = BOARD / 2.0 / engine.DARTS_R
TICK_MS = 30
KEYS = {103: (0, -1), 108: (0, 1), 105: (-1, 0), 106: (1, 0)}     # up, down, left, right
NUDGE = 0.18                  # a press shorter than this moves the aim a step
COMPUTER_AIM = 0.9            # seconds the computer takes to aim
TURN_WAIT = 2.2               # seconds the darts of a turn stay on the board


def modeName(game):
	if game.kind == engine.COTTAGE:
		return _("Cottage board, %d rounds") % game.rounds
	if game.kind == engine.CLOCK:
		return _("Around the clock")
	return (_("%d, double out") if game.doubleOut else _("%d, any finish")) % game.start


class E2Darts(Seats, GameScreen):
	NAME = "darts"
	ENGINE = engine
	GAME_CLASS = engine.Game
	INFO_H = 196

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.held = {}
		self.pressed = {}
		self.phoneDown = set()
		self.keysBound = False
		self.lastTick = 0.0
		self.wait = 0.0                     # time since the turn was over
		self.aiming = None                  # the computer: (from, to, time)
		self.pix("board", BX, BY, BOARD, BOARD, 1)
		for i in range(engine.DARTS_PER_TURN):
			self.pix("dart%d" % i, 0, 0, 40, 40, 4)
		self.pix("aim", 0, 0, 44, 44, 6)
		self.messageArea = (230, 290, 460, 140)

	def newGame(self):
		s = self.settings
		kinds = self.seats()
		return engine.Game(s.get("mode", 0), s.get("rounds", 0), len(kinds), s.get("level", 1), s.get("double", True),
			[self.playerName(i, kinds) for i in range(len(kinds))], computers=[k == COMPUTER for k in kinds])

	def playerName(self, i, kinds):
		if self.phoneName(i):
			return self.phoneName(i)
		if kinds[i] == COMPUTER:
			return ""
		if len([k for k in kinds if k != COMPUTER]) <= 1:
			return _("You")
		return _("Player %d") % (i + 1)

	# ---- the players --------------------------------------------------------------------------
	def seatPlan(self):
		return Plan(1, 4, [REMOTE, COMPUTER], hold=True)

	def seats(self):
		s = self.settings
		if "seats" not in s:                          # the settings of older versions
			n = s.get("players", 1)
			s["seats"] = [REMOTE, COMPUTER] if n <= 1 else [REMOTE] * min(4, n)
		return Seats.seats(self)

	def useSeats(self, kinds):
		self.restart()

	def turnSeat(self):
		g = self.game
		if g.state == engine.OVER or g.player().computer:
			return None
		return g.turn

	def phoneAct(self, seat, action):
		"""The phone holds the arrows down like the remote control."""
		if action.get("do") != "key" or self.turnSeat() != seat or not self.execing:
			return False
		key, down = action.get("key"), action.get("down", True)
		code = {"left": 105, "right": 106, "up": 103, "down": 108}.get(key)
		if code is not None:
			self.rawKey(code, 0 if down else 1)
			if down:
				self.phoneDown.add(code)
			else:
				self.phoneDown.discard(code)
			return True
		if key == "ok" and down:
			self.keyOk()
			return True
		return False

	def finished(self):
		return self.game.state == engine.OVER

	def helpLines(self):
		return [_("Arrows (hold down): aim"), _("OK: throw"), _("EXIT: save and back to menu"), "",
			_("The hand is never still: wait a moment after aiming. Three darts a turn."),
			_("Cottage board: most points wins. 501 and 301: down to exactly 0, the last dart a double when double out is on. Around the clock: 1 to 20, then the bull.")]

	def colourKeys(self):
		return {"red": (_("game (new game)"), self.nextMode), "green": (_("players (new game)"), self.openSeats),
			"yellow": (_("computer level (new game)"), self.nextLevel), "blue": (_("rounds / double out"), self.nextOption)}

	# ---- start and end ------------------------------------------------------------------------
	def started(self):
		self.startSeats()
		eActionMap.getInstance().bindAction("", -0x7FFFFFFF, self.rawKey)
		self.keysBound = True
		self.lastTick = monotonic()
		self.repeat(TICK_MS)

	def gameStop(self):
		if self.keysBound:
			eActionMap.getInstance().unbindAction("", self.rawKey)
			self.keysBound = False
		GameScreen.gameStop(self)

	# ---- keys -----------------------------------------------------------------------------------
	def rawKey(self, key, flag):
		"""flag: 0 = down, 1 = up, 2 = repeat, 3 = long"""
		if not self.execing or key not in KEYS:
			return 0
		now = monotonic()
		if flag == 1:
			start = self.pressed.pop(key, now)
			self.held.pop(key, None)
			if now - start < NUDGE and self.humanAims():
				self.game.nudge(*KEYS[key])
				self.draw()
		else:
			if flag == 0:
				self.pressed[key] = now
			self.held[key] = now
		return 1

	def humanAims(self):
		return self.game.state == engine.AIM and not self.game.player().computer

	def keyOk(self):
		g = self.game
		if g.state == engine.OVER:
			return self.restart()
		if g.state == engine.TURN_OVER:
			return self.endTurn()
		if self.humanAims():
			g.throw()
			self.wait = 0.0
			self.draw()

	def change(self, key, values):
		self.settings[key] = values[(values.index(self.settings.get(key, values[0])) + 1) % len(values)] if self.settings.get(key, values[0]) in values else values[0]
		self.restart()

	def nextMode(self):
		self.change("mode", list(range(len(engine.MODES))))

	def nextLevel(self):
		self.change("level", [0, 1, 2])

	def nextOption(self):
		if self.game.kind == engine.COTTAGE:
			self.change("rounds", list(range(len(engine.ROUNDS))))
		else:
			self.change("double", [True, False])

	def restart(self):
		self.game = self.newGame()
		self.aiming = None
		self.wait = 0.0
		self.draw()

	def endTurn(self):
		self.game.nextTurn()
		self.aiming = None
		self.wait = 0.0
		if self.game.state == engine.OVER:
			self.gameOver()
		self.draw()

	def gameOver(self):
		g = self.game
		if len(g.players) == 2 and g.players[1].computer:
			key = "%s-%d" % (g.kind, g.start)
			wins = self.settings.setdefault("wins", {}).setdefault(key, [0, 0])
			if g.winner in (0, 1):
				wins[g.winner] += 1
		if g.kind == engine.COTTAGE and not g.players[0].computer:
			key = "best%d" % g.rounds
			self.settings[key] = max(self.settings.get(key, 0), g.players[0].score)
		self.keep()

	# ---- the course of time -----------------------------------------------------------------------
	def step(self):
		now = monotonic()
		dt, self.lastTick = max(0.0, min(now - self.lastTick, 0.1)), now
		for code in self.phoneDown:                   # a phone does not repeat a key that is held
			if code in self.held:
				self.held[code] = now
		for key in list(self.held):
			if now - self.held[key] > LOST_KEY:
				del self.held[key]
		g = self.game
		if g.state == engine.AIM:
			if g.player().computer:
				self.computerStep(dt)
			else:
				long = [k for k in self.held if now - self.pressed.get(k, now) >= NUDGE]
				dx = sum(KEYS[k][0] for k in long)
				dy = sum(KEYS[k][1] for k in long)
				g.update(dt, max(-1, min(1, dx)), max(-1, min(1, dy)))
		elif g.state == engine.TURN_OVER:
			self.wait += dt
			if self.wait >= TURN_WAIT and (g.player().computer or g.winner is None):
				self.endTurn()
				return
		self.draw()

	def computerStep(self, dt):
		g = self.game
		if self.aiming is None:
			tx, ty = g.computerAim()
			self.aiming = [g.aimX, g.aimY, tx, ty, 0.0]
		self.aiming[4] += dt
		x0, y0, tx, ty, t = self.aiming
		f = min(1.0, t / COMPUTER_AIM)
		f = f * f * (3 - 2 * f)
		g.aimX, g.aimY = x0 + (tx - x0) * f, y0 + (ty - y0) * f
		g.time += dt
		if t >= COMPUTER_AIM + 0.25:
			g.computerThrow()
			self.aiming = None
			self.wait = 0.0

	# ---- drawing --------------------------------------------------------------------------------------
	def at(self, x, y):
		return CX + x * MM, CY + y * MM

	def draw(self):
		g = self.game
		self.place("board", "board_cottage" if g.kind == engine.COTTAGE else "board_darts", BX, BY)
		colour = g.turn % 4
		for i in range(engine.DARTS_PER_TURN):
			if i < len(g.darts):
				x, y = self.at(*g.darts[i][:2])
				self.place("dart%d" % i, "dart%d" % colour, x - 13, y - 13)
			else:
				self.place("dart%d" % i, None)
		if g.state == engine.AIM:
			x, y = self.at(*g.pointer())
			self.place("aim", "aim", x - 22, y - 22)
		else:
			self.place("aim", None)
		self.message(self.messageText())
		info = []
		for i in range(len(g.players)):
			p = g.players[i]
			mark = "\u00bb " if i == g.turn and g.state != engine.OVER else "    "
			info.append("%s%s: %s" % (mark, self.name(i), self.scoreText(p)))
		info.append(_("Round %d of %d") % (g.round, g.rounds) if g.kind == engine.COTTAGE else _("Round %d") % g.round)
		way = g.checkout() if g.state == engine.AIM else ()
		if way:
			info.append(_("Finish: %s") % "  ".join(way))
		labels = "  ".join(d[3] for d in g.darts)
		status = (labels + "  =  %d" % g.turnPoints()) if g.darts else ""
		if g.bust:
			status = labels + "  -  " + _("Bust!")
		self.side(modeName(g), info, status)

	def name(self, i):
		p = self.game.players[i]
		return _("Computer") if p.computer else p.name or _("Player %d") % (i + 1)

	def scoreText(self, p):
		g = self.game
		if g.kind == engine.CLOCK:
			return _("done") if p.score > 21 else _("bull") if p.score == 21 else _("next %d") % p.score
		return "%d" % p.score

	def messageText(self):
		g = self.game
		if g.state == engine.OVER:
			if g.winner == -1:
				text = _("A draw!")
			elif len(g.players) == 2 and g.players[1].computer:
				text = _("You win!") if g.winner == 0 else _("The computer wins!")
			else:
				text = _("%s wins!") % self.name(g.winner)
			if g.kind == engine.COTTAGE and not g.players[0].computer:
				best = self.settings.get("best%d" % g.rounds, 0)
				text += "\n" + _("Your best: %d") % max(best, g.players[0].score)
			return text + "\n" + _("Press OK for a new game")
		if g.state == engine.TURN_OVER:            # the points of a turn show at the side
			if g.bust:
				return _("Bust!") + "\n" + _("%s scores nothing this turn") % self.name(g.turn)
			if g.winner is not None and g.kind != engine.COTTAGE:
				return _("%s finishes!") % self.name(g.winner)
		return ""
