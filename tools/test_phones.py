#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Last Card with phones, the way Enigma2 runs it (tools/e2sim.py): a phone joins
# with the code, plays its own cards on its turn while the computer waits, the
# hand of the TV is face down for the others, and a phone that leaves gives its
# seat back to the computer.
import importlib
import os
import random
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e2sim  # noqa: E402


def main():
	e2sim.install("hd", tempfile.mkdtemp(), "en")
	plugin = importlib.import_module("E2games.plugin")
	remote = importlib.import_module("E2games.remote")
	session = e2sim.Session()
	plugin.openGame(session, "lastcard")
	e2sim.advance(0.5)
	screen = session.top
	game = screen.game
	game.rng = random.Random(3)
	table = remote.current()
	assert table is screen.table and table.free == [1, 2, 3]
	assert screen["phoneKey"].getText() == "0: play with phones"

	# the panel of key 0
	e2sim.press(session, "0")
	assert table.code in screen["phoneText"].getText() and screen["qr"].visible
	e2sim.press(session, "0")
	assert not screen["phoneText"].getText()

	# a phone joins: seat 1 is not the computer's any more
	token, seat = table.join(table.code, "Mia")
	assert seat == 1 and screen.playerName(1) == "Mia" and "1 playing" in screen["phoneKey"].getText()
	view = table.state(token)
	assert view["seat"] == 1 and len(view["cards"]) == len(game.hands[1]) and view["table"] == ["lastcard/%s_%s" % game.top()]
	assert all(c["pic"].startswith("lastcard/") for c in view["cards"])

	# on the turn of the phone nothing happens until it plays
	for _round in range(60):
		if game.turn == 1 and game.state == game.PLAY:
			break
		if game.turn == 0 and game.state == game.PLAY:
			opts = game.options()
			if opts:
				game.play(opts[0], "r")
			else:
				game.draw()
				if game.drawn is not None:
					game.pass_turn()
			if game.state == game.COLOUR:
				game.choose_colour("r")
			elif game.state == game.SWAP:
				game.swap(2)
			screen.advance()
		elif game.state in (game.ROUND_OVER, game.MATCH_OVER):
			e2sim.press(session, "ok")
		e2sim.advance(1.0)
	assert game.turn == 1 and game.state == game.PLAY, "the phone gets a turn"
	hand = list(game.hands[1])
	e2sim.advance(3.0)
	assert game.turn == 1 and game.hands[1] == hand, "the computer does not play for the phone"
	assert all(screen.drawn.get("h%d" % i, ("back",))[0] == "back" for i in range(len(game.hands[0])) if "h%d" % i in screen.drawn), "the TV hand is face down"
	view = table.state(token)
	assert view["turn"] and view["buttons"]
	assert not table.move(token, {"do": "play", "card": 99})
	assert not table.move(token, {"do": "swap", "other": "x"})
	opts = game.options()
	if opts:
		assert table.move(token, {"do": "play", "card": opts[0]})
		if game.state == game.COLOUR:
			assert table.state(token)["buttons"][0]["action"]["do"] == "colour"
			assert table.move(token, {"do": "colour", "colour": "g"})
	else:
		assert table.move(token, {"do": "draw"})
		if game.drawn is not None:
			assert table.move(token, {"do": "keep"})
	assert game.turn != 1 or game.state != game.PLAY or game.drawn is not None
	assert not table.move(token, {"do": "draw"}) or game.turn == 1, "only on its own turn"

	# the phone leaves: the computer plays seat 1 again
	table.leave(token)
	assert screen.playerName(1) == "Computer 1" and not screen.phone(1)
	for _i in range(40):
		if game.turn == 1 and game.state == game.PLAY:
			break
		e2sim.advance(1.0)
		if game.turn == 0 and game.state == game.PLAY:
			game.draw()
			if game.drawn is not None:
				game.pass_turn()
			screen.advance()
		elif game.state in (game.ROUND_OVER, game.MATCH_OVER):
			e2sim.press(session, "ok")
	moves = len(game.log)
	e2sim.advance(2.0)
	assert len(game.log) > moves, "the computer takes the seat back"

	# the seat of the remote control for a phone too: nobody plays with the remote control
	e2sim.press(session, "1")
	assert table.free == [1, 2, 3], "1 works only in the panel of key 0"
	e2sim.press(session, "0")
	e2sim.press(session, "1")
	assert table.free == [0, 1, 2, 3] and "yes" in screen["phoneText"].getText()
	e2sim.press(session, "0")
	tv, seat = table.join(table.code, "Tom")
	assert seat == 0 and screen.phone(0) and not screen.humanTurn() and screen.playerName(0) == "Tom"
	for _i in range(60):
		if game.turn == 0 and game.state == game.PLAY:
			break
		if game.state in (game.ROUND_OVER, game.MATCH_OVER):
			assert any(b["action"]["do"] == "next" for b in table.state(tv)["buttons"])
			assert table.move(tv, {"do": "next"})
		e2sim.advance(1.0)
	assert game.turn == 0 and game.state == game.PLAY
	hand = list(game.hands[0])
	e2sim.press(session, "ok")
	e2sim.advance(2.0)
	assert game.hands[0] == hand and game.turn == 0, "the remote control does not play the seat of a phone"
	assert all(screen.drawn.get("h%d" % i, ("back",))[0] == "back" for i in range(len(hand)) if "h%d" % i in screen.drawn), "no cards on the TV"
	opts = game.options()
	assert table.move(tv, {"do": "play", "card": opts[0]} if opts else {"do": "draw"})
	e2sim.press(session, "0")
	e2sim.press(session, "1")                                       # off again: the phone leaves seat 0
	e2sim.press(session, "0")
	assert not screen.phone(0) and table.free == [1, 2, 3] and table.state(tv)["seat"] is None

	# GREEN: the seats of a new match - fewer players, a phone takes the seat of the remote control
	e2sim.press(session, "green")
	seats = session.top
	assert type(seats).__name__ == "SeatsScreen" and table.free == [0, 1, 2, 3]
	e2sim.press(session, "left")
	assert seats.kinds == ["remote", "computer", "computer"] and table.free == [0, 1, 2]
	ann, seat = table.join(table.code, "Ann")
	assert seat == 0, "a phone takes seat 1 first"
	view = table.state(ann)
	assert [b["action"]["seat"] for b in view["buttons"]] == [0, 1, 2] and "Ann" in view["buttons"][0]["label"]
	bob, seat = table.join(table.code, "Bob")
	assert seat == 1, "then the next seat without a phone"
	assert table.move(bob, {"do": "seat", "seat": 2}) and table.seat(bob) == 2
	assert not table.move(bob, {"do": "seat", "seat": 0}), "the seat of another phone"
	assert "Ann" in seats["row1"].getText() and "Bob" in seats["row3"].getText()
	e2sim.press(session, "ok")
	game = screen.game
	assert session.top is screen and game.players == 3 and screen.tvSeat and screen.phone(0) and screen.phone(2)
	assert table.free == [0, 1, 2] and screen.playerName(0) == "Ann"
	assert "cards" in table.state(ann)
	# the game closes the table
	e2sim.press(session, "exit")
	assert table.closed and remote.current() is None
	print("phones ok")


main()
