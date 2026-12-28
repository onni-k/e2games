# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - the players of a new game: how many, and who plays on each seat -
# the remote control, the computer or a phone.  The screen of the seats shows a
# QR code; a phone that joins takes seat 1, or the next one without a phone,
# and may move to another seat on the phone.
#
# A game screen that uses this has the mixin Seats and gives
#   seatPlan()       a Plan: how many players, what each seat may be
#   useSeats(kinds)  start a new game with these seats (a list of REMOTE,
#                    COMPUTER, PHONE)
#   turnSeat()       the seat whose turn it is now, or None
# and calls startSeats() when it starts and openSeats() for a new game.  A
# phone on a seat is a remote control for its own turns (the arrows and OK),
# unless the game gives phoneView() / phoneAct() of its own.
from enigma import eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from . import qr
from . import remote
from . import theme
from .imageload import attachSkinImages, prepareSkin, svgPixmap
from .screenscale import screenScale

REMOTE, COMPUTER, PHONE = "remote", "computer", "phone"
ROWS = 10                     # rows on the screen at most: the number of players, the seats, other settings
ROW_H = 44
QR_SIZE = 300
PAD = ("up", "left", "ok", "right", "down")
WATCH_MS = 500                # how often the phones are told about changes


def kindName(kind):
	return {REMOTE: _("Remote control"), COMPUTER: _("Computer"), PHONE: _("Phone")}[kind]


class Plan:
	"""low..high players; `default` the usual seats; `kinds` what a seat may be
	(`first` for seat 1, when it differs); `phones`: a phone may take a seat."""

	def __init__(self, low, high, default, kinds=(REMOTE, COMPUTER), first=None, phones=True, hold=False, extra=()):
		self.low, self.high = low, high
		self.default = list(default)
		self.kinds = tuple(kinds)
		self.first = tuple(first) if first else None
		self.phones = phones
		self.hold = hold              # the phone sends "key down" and "key up" (keys that are held)
		self.extra = tuple(extra)     # more keys on the phone: ((key, text), ...), e.g. ("green", "Roll")

	def allowed(self, seat):
		return self.first if seat == 0 and self.first else self.kinds

	def fix(self, kinds):
		"""Stored seats, made right for this plan (PHONE stays: a phone may come back)."""
		kinds = [k for k in (kinds or []) if k in (REMOTE, COMPUTER, PHONE)] or list(self.default)
		kinds = kinds[:self.high]
		while len(kinds) < self.low:
			kinds.append(self.default[len(kinds)] if len(kinds) < len(self.default) else self.allowed(len(kinds))[-1])
		return [k if k in self.allowed(i) or (k == PHONE and self.phones) else self.allowed(i)[0] for i, k in enumerate(kinds)]


class Seats:
	"""A mixin for game screens."""
	table = None

	def seatPlan(self):
		raise NotImplementedError

	def useSeats(self, kinds):
		self.restart()

	def turnSeat(self):
		return None

	def seatOptions(self):
		"""Other settings of a new game, shown under the seats: [(name, title, [(value, text), ...]), ...]"""
		options = getattr(self, "options", None)
		return options() if options else []

	# ---- the seats -------------------------------------------------------------------------
	def seats(self):
		"""The seats of the game now."""
		return self.seatPlan().fix(self.settings.get("seats"))

	def seatKind(self, seat):
		if self.table and self.table.seated(seat):
			return PHONE
		kinds = self.seats()
		kind = kinds[seat] if seat < len(kinds) else COMPUTER
		return REMOTE if kind == PHONE else kind      # the phone has gone: the remote control plays for it

	def phoneName(self, seat):
		return self.table.names.get(seat, "") if self.table else ""

	def seatName(self, seat):
		"""The name of the player: the name of a phone, else "Player 2" or "Computer"."""
		name = self.phoneName(seat)
		if name:
			return name
		if self.seatKind(seat) == COMPUTER:
			return _("Computer")
		return _("Player %d") % (seat + 1)

	# ---- the table of the phones ---------------------------------------------------------
	def startSeats(self):
		if self.__dict__.get("seatsStarted"):
			return
		self.seatsStarted = True
		plan = self.seatPlan()
		self.seatWatch = None
		if not plan.phones:
			return
		self.table = remote.start(self.NAME, self.phoneSeats(), self.phoneView, self.phoneAct, self.phoneJoined)
		self.seenView = {}
		self.seatWatch = eTimer()
		self.seatWatch.callback.append(self.watchPhones)
		self.seatWatch.start(WATCH_MS, False)
		self.onClose.append(self.stopSeats)

	def stopSeats(self):
		if self.seatWatch:
			self.seatWatch.stop()
		if self.table:
			remote.stop(self.table)
			self.table = None

	def phoneSeats(self):
		"""During the game a phone may only come back to a seat of a phone."""
		return [i for i, k in enumerate(self.seats()) if k == PHONE]

	def phoneJoined(self, seat, name):
		self.watchPhones()

	def watchPhones(self):
		"""The phones are told when what they show has changed."""
		table = self.table
		if not table or not table.names:
			return
		views = {}
		for seat in list(table.names):
			try:
				views[seat] = repr(table.view(seat))
			except Exception as err:  # pylint: disable=broad-exception-caught  # the game goes on
				print("[E2games] phone view: %s" % err)
		if views != self.seenView:
			self.seenView = views
			table.changed()

	# ---- a phone as the remote control of its seat -----------------------------------------
	def phoneView(self, seat):
		turn = self.turnSeat()
		mine = turn == seat
		texts = []
		for name in ("message", "status"):
			if name in self:
				text = self[name].getText().strip()
				if text:
					texts.append(text)
		if mine:
			status = _("Your turn")
		elif turn is None:
			status = ""
		else:
			status = _("Turn: %s") % self.seatName(turn)
		plan = self.seatPlan()
		return {"title": self.gameTitle() if hasattr(self, "gameTitle") else "E2games", "text": "\n".join(texts),
			"status": status, "pad": {"on": mine, "hold": plan.hold, "extra": [{"key": k, "label": t} for k, t in plan.extra]}}

	def phoneAct(self, seat, action):
		if action.get("do") != "key" or not self.execing or self.turnSeat() != seat:
			return False
		key = action.get("key")
		if (key not in PAD and key not in [k for k, _t in self.seatPlan().extra]) or not action.get("down", True):
			return False
		return self.pressKey(key)

	def pressKey(self, key):
		"""Do what the key does on the remote control."""
		for item in list(self.values()):
			actions = getattr(item, "actions", None)
			if isinstance(actions, dict) and key in actions and getattr(item, "enabled", True) is not False:
				actions[key]()
				return True
		return False

	# ---- a new game -------------------------------------------------------------------------
	def openSeats(self):
		self.session.openWithCallback(self.seatsChosen, SeatsScreen, self)

	def seatsChosen(self, kinds):
		if self.table:
			self.table.view, self.table.act, self.table.joined = self.phoneView, self.phoneAct, self.phoneJoined
		if kinds is not None:
			self.settings["seats"] = list(kinds)
			self.useSeats(self.seats())
			if self.table:
				self.table.offer(self.phoneSeats())
		self.watchPhones()


class SeatsScreen(Screen, HelpableScreen):
	"""The players of a new game; closes with the seats, or None."""

	def __init__(self, session, game):
		self.game = game
		self.plan = game.seatPlan()
		self.kinds = [REMOTE if k == PHONE else k for k in game.seats()]
		self.options = game.seatOptions()
		self.optionValues = {}
		for name, _title, values in self.options:
			now = game.settings.get(name)
			self.optionValues[name] = now if now in [v for v, _text in values] else values[0][0]
		self.row = 0
		self.table = game.table
		scale = screenScale()[0]

		def v(x):
			return int(round(x * scale))
		parts = ['<screen name="E2gamesSeats" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), theme.BG)]

		def label(name, x, y, w, h, size, colour, align="left", valign="center", z=2):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" />' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, colour, theme.BG, z))
		label("title", 60, 30, 760, 50, 34, theme.TEXT)
		label("sub", 60, 80, 760, 32, 22, theme.CAPTION)
		parts.append('<widget name="bar" position="%d,%d" size="%d,%d" font="Regular;10" backgroundColor="%s" zPosition="1" />' % (v(50), v(130), v(720), v(ROW_H), theme.LINE))
		for i in range(ROWS + 1):
			label("row%d" % i, 70, 130 + i * ROW_H, 400, ROW_H, 24, theme.GOLD if i == 0 else theme.TEXT)
			label("value%d" % i, 470, 130 + i * ROW_H, 290, ROW_H, 24, theme.GOLD, "right")
		label("help", 60, 640, 760, 70, 19, theme.SOFT, valign="top")
		if self.table:
			parts.append('<widget name="qr" position="%d,%d" size="%d,%d" zPosition="2" alphatest="blend" />' % (v(900), v(60), v(QR_SIZE), v(QR_SIZE)))
		label("phones", 860, 380, 380, 300, 20, theme.SOFT, "center", "top")
		parts.append("</screen>")
		self.skin, late = prepareSkin("\n".join(parts))
		Screen.__init__(self, session)
		attachSkinImages(self, late)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("New game"))
		for name in ["title", "sub", "bar", "help", "phones"] + ["row%d" % i for i in range(ROWS + 1)] + ["value%d" % i for i in range(ROWS + 1)]:
			self[name] = Label("")
		if self.table:
			self["qr"] = Pixmap()
		self.seatScale = scale
		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Start the game")),
			"cancel": (self.keyCancel, _("Back to the game")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.change(-1), _("Change")),
			"right": (lambda: self.change(1), _("Change")),
			"up": (lambda: self.moveRow(-1), _("Up")),
			"down": (lambda: self.moveRow(1), _("Down")),
		}, -1)
		if self.table:
			self.table.view, self.table.act, self.table.joined = self.phoneView, self.phoneAct, self.phoneJoined
			self.offer()
		self.onLayoutFinish.append(self.start)

	def start(self):
		self["title"].setText(_("New game: %s") % self.game.gameTitle())
		self["sub"].setText(_("Players and seats"))
		if self.table:
			try:
				self["qr"].instance.setPixmap(svgPixmap(qr.svg(remote.url(self.table)), int(QR_SIZE * self.seatScale), int(QR_SIZE * self.seatScale)))
			except Exception as err:  # pylint: disable=broad-exception-caught  # the address is shown anyway
				print("[E2games] no QR code: %s" % err)
		self.draw()

	# ---- keys --------------------------------------------------------------------------------
	def rows(self):
		return 1 + len(self.kinds) + len(self.options)

	def moveRow(self, d):
		self.row = (self.row + d) % self.rows()
		self.draw()

	def change(self, d):
		if self.row > len(self.kinds):
			name, _title, values = self.options[self.row - len(self.kinds) - 1]
			at = [v for v, _text in values].index(self.optionValues[name])
			self.optionValues[name] = values[(at + d) % len(values)][0]
		elif self.row == 0:
			n = max(self.plan.low, min(self.plan.high, len(self.kinds) + d))
			while len(self.kinds) < n:
				i = len(self.kinds)
				self.kinds.append(self.plan.default[i] if i < len(self.plan.default) else self.plan.allowed(i)[-1])
			del self.kinds[n:]
			self.offer()
		else:
			seat = self.row - 1
			if self.table and self.table.seated(seat):
				return                                      # the phone on it decides
			kinds = [k for k in self.plan.allowed(seat) if k != PHONE]
			now = self.kinds[seat]
			self.kinds[seat] = kinds[(kinds.index(now) + d) % len(kinds)] if now in kinds else kinds[0]
		self.draw()

	def keyOk(self):
		kinds = [PHONE if self.table and self.table.seated(i) else k for i, k in enumerate(self.kinds)]
		self.game.settings.update(self.optionValues)
		self.close(kinds)

	def keyCancel(self):
		self.close(None)

	# ---- phones ---------------------------------------------------------------------------------
	def offer(self):
		if self.table:
			self.table.offer(list(range(len(self.kinds))))
			self.table.changed()

	def kindOf(self, seat):
		if self.table and self.table.seated(seat):
			return _("Phone: %s") % self.table.names[seat]
		return kindName(self.kinds[seat])

	def phoneJoined(self, seat, name):
		self.draw()

	def phoneView(self, seat):
		buttons = []
		for i in range(len(self.kinds)):
			label = _("Seat %d: %s") % (i + 1, self.kindOf(i))
			buttons.append({"label": label, "action": {"do": "seat", "seat": i}, "colour": "#2f9e57" if i == seat else ""})
		return {"title": self.game.gameTitle(), "text": _("New game: choose your seat."), "status": _("The game starts when OK is pressed on the TV."), "buttons": buttons}

	def phoneAct(self, seat, action):
		if action.get("do") == "seat":
			try:
				to = int(action.get("seat"))
			except (TypeError, ValueError):
				return False
			done = self.table.moveSeat(seat, to)
			self.draw()
			return done
		return False

	# ---- drawing ---------------------------------------------------------------------------------
	def draw(self):
		n = len(self.kinds)
		rows = [(_("Players"), "<  %d  >" % n if self.plan.low < self.plan.high else str(n))]
		rows += [("%d   %s" % (i + 1, self.kindOf(i)), "") for i in range(n)]
		rows += [(title, "<  %s  >" % dict(values)[self.optionValues[name]]) for name, title, values in self.options]
		self.row = min(self.row, len(rows) - 1)
		for i in range(ROWS + 1):
			left, right = rows[i] if i < len(rows) else ("", "")
			self["row%d" % i].setText(left)
			self["value%d" % i].setText(right)
		from enigma import ePoint
		self["bar"].instance.move(ePoint(int(50 * self.seatScale), int((130 + self.row * ROW_H) * self.seatScale)))
		self["help"].setText(_("UP / DOWN: choose a row - LEFT / RIGHT: change\nOK: start the game - EXIT: back to the game"))
		if self.table:
			names = [_("%d: %s") % (s + 1, self.table.names[s]) for s in sorted(self.table.names)]
			lines = [_("Play with phones:"), remote.shortUrl(), _("Code: %s") % self.table.code, ""] + (names or [_("No phone has joined yet.")])
		else:
			lines = []
		self["phones"].setText("\n".join(lines))


class ComputerSeats(Seats):
	"""For the card games with one player at the remote control and computer
	players: the option SEAT_OPTION of the panel is the number of computers."""
	SEAT_OPTION = "players"

	def seatPlan(self):
		values = sorted(v for v, _text in dict((o[0], o[2]) for o in self.options())[self.SEAT_OPTION])
		usual = self.options()[[o[0] for o in self.options()].index(self.SEAT_OPTION)][2][0][0]
		return Plan(1 + values[0], 1 + values[-1], [REMOTE] + [COMPUTER] * usual, kinds=(COMPUTER,), first=(REMOTE,), phones=False)

	def seatOptions(self):
		return [o for o in self.options() if o[0] != self.SEAT_OPTION]

	def seats(self):
		if "seats" not in self.settings:
			self.settings["seats"] = [REMOTE] + [COMPUTER] * self.option(self.SEAT_OPTION)
		return Seats.seats(self)

	def useSeats(self, kinds):
		self.settings[self.SEAT_OPTION] = len(kinds) - 1
		self.restart()
