#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Tests the screen of the seats of a new game (src/E2games/seats.py): the number
# of players, the remote control or the computer on each seat, phones that join
# and choose their seat, a phone as the remote control of its own turns, and the
# settings of older versions.
import importlib
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2sim  # noqa: E402

folder = tempfile.mkdtemp()
e2sim.install("hd", folder, "en")
plugin = importlib.import_module("E2games.plugin")
seats = importlib.import_module("E2games.seats")
remote = importlib.import_module("E2games.remote")


def openGame(name):
	session = e2sim.Session()
	plugin.openGame(session, name)
	e2sim.advance(0.5)
	return session, session.top


# the plan of the seats
plan = seats.Plan(1, 4, ["remote", "computer"])
assert plan.fix(None) == ["remote", "computer"]
assert plan.fix(["phone", "x", "remote", "computer", "computer", "remote"]) == ["phone", "remote", "computer", "computer"]
assert seats.Plan(2, 2, ["remote", "computer"], first=("remote",)).fix(["computer"]) == ["remote", "computer"]

# Checkers: YELLOW opens the seats; two players, then a phone on seat 2 plays black with the arrows and OK
session, screen = openGame("checkers")
game = screen.game
assert screen.seats() == ["remote", "computer"] and screen.computersTurn() is False
table = screen.table
assert table and table.free == [], "during the game a phone may only come back"
e2sim.press(session, "yellow")
setup = session.top
assert type(setup).__name__ == "SeatsScreen" and table.free == [0, 1]
assert setup["row0"].getText() == "Players" and "Remote control" in setup["row1"].getText() and "Computer" in setup["row2"].getText()
token, seat = table.join(table.code, "Eve")
assert seat == 0
assert table.move(token, {"do": "seat", "seat": 1}) and table.seat(token) == 1
assert "Eve" in setup["row2"].getText()
e2sim.press(session, "down")
e2sim.press(session, "down")
e2sim.press(session, "right")                                       # a phone's seat: the phone decides
assert setup.kinds[1] == "computer"
e2sim.press(session, "ok")
assert session.top is screen and screen.settings["seats"] == ["remote", "phone"] and table.free == [1]
assert screen.seatKind(1) == "phone" and not screen.computersTurn() and screen.turnSeat() == screen.seatOf(screen.game.side)
assert "Eve" in screen.playerOf(screen.ENGINE.BLACK)
# each side moves with its own keys: the remote control for white, the phone for black
def oneMove(press):
	before = len(screen.game.past)
	path = screen.game.moves()[0][0]
	screen.cursor = path[0]
	press("ok")
	screen.cursor = path[-1]
	press("ok")
	return len(screen.game.past) > before


for _turn in range(4):
	phone = screen.game.side == screen.ENGINE.BLACK
	screen.watchPhones()
	state = table.state(token)
	assert state["pad"]["on"] is phone and (state["status"] == "Your turn") is phone, state
	if phone:
		assert oneMove(lambda key: table.move(token, {"do": "key", "key": key})), "the phone moved for black"
	else:
		assert not table.move(token, {"do": "key", "key": "ok"}), "not the turn of the phone"
		assert oneMove(lambda key: e2sim.press(session, key))
assert not table.move(token, {"do": "key", "key": "red"}), "only the arrows and OK"
# the phone goes: the remote control may play for its seat
table.leave(token)
assert screen.seatKind(1) == "remote"
e2sim.press(session, "exit")
assert table.closed

# Five Dice: more players, the computer on seat 1, other settings under the seats
session, screen = openGame("dice")
e2sim.press(session, "yellow")
setup = session.top
e2sim.press(session, "right")
e2sim.press(session, "right")
assert setup.kinds == ["remote", "computer", "computer", "computer"]
e2sim.press(session, "down")
e2sim.press(session, "right")
assert setup.kinds[0] == "computer"
e2sim.press(session, "right")
e2sim.press(session, "left")
e2sim.press(session, "left")
assert setup.kinds[0] == "remote"
e2sim.press(session, "exit")
assert session.top is screen and len(screen.game.players if isinstance(screen.game.players, list) else range(screen.game.players)) == 2, "EXIT keeps the game"
e2sim.press(session, "yellow")
setup = session.top
e2sim.press(session, "right")
e2sim.press(session, "down")
e2sim.press(session, "right")
e2sim.press(session, "ok")
g = screen.game
assert g.players == 3 and g.isComputer(0) and g.isComputer(1) and g.isComputer(2) and screen.turnSeat() is None
e2sim.press(session, "exit")

# Barricade: the settings of the panel are on the screen of the seats
session, screen = openGame("barricade")
e2sim.press(session, "yellow")
setup = session.top
assert [o[0] for o in setup.options] == ["level", "fast"] and setup.rows() == 1 + 3 + 2
for _i in range(4):
	e2sim.press(session, "down")
e2sim.press(session, "right")
e2sim.press(session, "ok")
assert screen.settings["level"] == 0 and screen.game.level == 0
e2sim.press(session, "exit")

# Mau-Mau: the remote control and computer players, no phones
session, screen = openGame("maumau")
e2sim.press(session, "yellow")
setup = session.top
assert setup.table is None and setup.kinds == ["remote", "computer", "computer"]
e2sim.press(session, "left")
e2sim.press(session, "down")
e2sim.press(session, "right")
assert setup.kinds == ["remote", "computer"], "the remote control stays on seat 1"
e2sim.press(session, "ok")
assert screen.settings["players"] == 1 and screen.game.players == 2
e2sim.press(session, "exit")

# the settings of older versions become seats
with open(os.path.join(folder, "e2games_chess.json"), "w") as f:
	json.dump({"level": 1, "two": False, "black": True}, f)
with open(os.path.join(folder, "e2games_four.json"), "w") as f:
	json.dump({"level": 1, "two": True}, f)
session, screen = openGame("chess")
assert screen.seats() == ["computer", "remote"] and screen.playBlack and not screen.twoPlayers and screen.flipped()
e2sim.press(session, "exit")
session, screen = openGame("four")
assert screen.seats() == ["remote", "remote"] and screen.game.two_players
e2sim.press(session, "exit")
assert remote.current() is None
print("seats ok")
