#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Tests Ristiseiska (Seven of Clubs) and Musta Maija (Black Maria): the rules of
# the engines, whole rounds of computer players, and the screens with a phone on
# a seat.
import importlib
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import mustamaija_engine as mm  # noqa: E402
import ristiseiska_engine as rs  # noqa: E402

# ---- Ristiseiska ------------------------------------------------------------------------
g = rs.Game(4, rng=random.Random(1))
assert sum(len(h) for h in g.hands) == 52 and rs.SEVEN in g.hands[g.turn]
assert g.options() == [rs.SEVEN], "the seven of clubs begins"
assert g.play(rs.SEVEN) and g.rows[rs.CLUBS] == (7, 7)
g.rows = {0: None, 1: (7, 7), 2: (6, 7), 3: (6, 8)}
assert g.fits((7, 0)) and not g.fits((6, 0)), "a row starts with its seven"
assert g.fits((6, 1)) and not g.fits((8, 1)), "the eight only after the six"
assert g.fits((8, 2)) and not g.fits((5, 2)), "the five only after the eight"
assert g.fits((5, 3)) and g.fits((9, 3)) and not g.fits((10, 3))
# a player who can not play takes a card from the player before
g = rs.Game(3, rng=random.Random(2))
g.rows = {s: (7, 7) for s in range(4)}
g.turn, g.state = 1, rs.PLAY
g.hands[1] = [(1, 0)]
g.hands[0] = [(2, 0), (6, 1)]
assert g.take() and g.state == rs.GIVE and g.turn == 0 and g.taker == 1
assert g.give((6, 1)) and (6, 1) in g.hands[1] and g.turn == 2 and g.state == rs.PLAY
# a king lets the player play once more, or stop
g = rs.Game(3, rng=random.Random(3))
g.rows = {0: (7, 12), 1: (7, 7), 2: None, 3: (7, 7)}
g.turn, g.state = 0, rs.PLAY
g.hands[0] = [(13, 0), (8, 0), (6, 1), (2, 2)]
g.rows[0] = (6, 12)
assert g.play((13, 0)) and g.state == rs.EXTRA and g.turn == 0
assert g.stop() and g.turn == 1
# whole rounds: the better computer wins more often
wins = [0, 0, 0, 0]
for seed in range(120):
	g = rs.Game(4, target=0, rng=random.Random(seed))
	for _i in range(4000):
		if g.state not in (rs.PLAY, rs.EXTRA, rs.GIVE):
			break
		g.level = 1 if g.turn == 0 else 0
		assert g.computerStep()
	assert g.state == rs.MATCH_OVER and not g.hands[g.roundWinner]
	assert sum(len(h) for h in g.hands) + sum(len(g.table(s)) for s in range(4)) == 52
	wins[g.roundWinner] += 1
assert wins[0] > 40, wins

# ---- Musta Maija ------------------------------------------------------------------------
g = mm.Game(4, rng=random.Random(4))
assert all(len(h) == 5 for h in g.hands) and len(g.stock) == 32 and g.trump != mm.SPADES
assert g.canBeat((10, 1), (9, 1)) and not g.canBeat((9, 1), (10, 1))
trump = g.trump
other = (trump + 1) % 4 or 1
assert g.canBeat((2, trump), (14, other)) and not g.canBeat((14, other), (2, trump))
assert not g.canBeat(mm.MAIJA, (2, 0)) and not g.canBeat((14, trump), mm.MAIJA), "Maija beats nothing and is not beaten"
g.hands[g.attacker] = [(3, 1), (4, 1), (9, 2), (5, 3), (6, 3)]
assert not g.lead([(3, 1), (9, 2)]), "one suit"
assert g.lead([(3, 1), (4, 1)]) and len(g.hands[g.attacker]) == 5 and g.state == mm.DEFEND
d = g.defender
g.hands[d] = [(10, 1), (2, 2), (3, 2), (5, 2), (7, 2)]
assert g.beat((10, 1)) and len(g.open()) == 1
before = len(g.hands[d])
attacker = g.attacker
assert g.done() and len(g.hands[d]) == before + 1 and g.state == mm.ATTACK
assert g.attacker != d and g.attacker == g.nextIn(d), "who took cards loses the turn to attack"
assert attacker != g.attacker
# whole rounds: the loser keeps Maija
losses = [0, 0, 0, 0]
for seed in range(150):
	g = mm.Game(4, rng=random.Random(seed))
	for _i in range(3000):
		if g.state == mm.ROUND_OVER:
			break
		g.level = 1 if g.turn() == 0 else 0
		assert g.computerStep()
	assert g.state == mm.ROUND_OVER and mm.MAIJA in g.hands[g.loser]
	losses[g.loser] += 1
assert losses[0] < 15, losses

# ---- the screens ------------------------------------------------------------------------
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2sim  # noqa: E402

e2sim.install("hd", tempfile.mkdtemp(), "en")
plugin = importlib.import_module("E2games.plugin")
for name in ("ristiseiska", "mustamaija"):
	session = e2sim.Session()
	plugin.openGame(session, name)
	e2sim.advance(0.5)
	screen = session.top
	table = screen.table
	assert table and screen.game.players == 4
	token, seat = table.join(table.code, "Pia")
	assert seat == 1, "a phone takes a seat of the computer"
	assert screen.phone(1) and not screen.computer(1)
	for _i in range(400):                         # the TV and the phone play; the computers by themselves
		g = screen.game
		state = table.state(token)
		if name == "ristiseiska":
			over = g.state in (rs.ROUND_OVER, rs.MATCH_OVER)
		else:
			over = g.state == mm.ROUND_OVER
		if over:
			break
		if screen.mine():
			if name == "mustamaija" and g.state == mm.ATTACK:
				e2sim.press(session, "green")
			elif name == "mustamaija":
				e2sim.press(session, "green")
			else:
				e2sim.press(session, "ok")
				for _k in range(30):
					if not screen.mine() or g.state not in (rs.PLAY, rs.EXTRA, rs.GIVE):
						break
					e2sim.press(session, "right")
					e2sim.press(session, "ok")
				if screen.mine() and g.state == rs.EXTRA:
					e2sim.press(session, "green")
		elif state.get("turn"):
			on = [c for c in state["cards"] if c["on"]]
			if name == "ristiseiska":
				assert table.move(token, on[0]["action"] if on else state["buttons"][0]["action"]), state
			elif g.state == mm.ATTACK:
				assert table.move(token, state["cards"][0]["action"])
				assert table.move(token, table.state(token)["buttons"][0]["action"])
			else:
				assert table.move(token, state["buttons"][0]["action"])
		e2sim.advance(1.0)
	assert over, (name, screen.game.state)
	assert table.state(token)["buttons"], "the next round from the phone"
	e2sim.press(session, "exit")
print("new card games ok")
