#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Tests playing with phones (remote.py): codes, seats, names, the state and the
# moves of a table, and the web page with its long polling (needs Twisted:
# pip install twisted; without it only the table is tested).
import importlib
import io
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e2sim  # noqa: E402

e2sim.install("hd", None, "en")
remote = importlib.import_module("E2games.remote")

moves = []
seats = []


def view(seat):
	return {"text": "seat %d" % seat, "cards": [{"pic": "lastcard/r_5", "on": True, "action": {"do": "play", "card": 0}}]}


def act(seat, action):
	moves.append((seat, action))
	return action.get("do") == "play"


table = remote.Table("lastcard", [1, 2], view, act, lambda seat, name: seats.append((seat, name)), random.Random(4))
assert len(table.code) == 4 and table.code.isdigit()

# a wrong code, too many wrong codes, no name, and two phones that fit
assert table.join("0000" if table.code != "0000" else "1111", "Anna", "a", now=0) == (None, "code")
for i in range(remote.TRIES):
	table.join("x", "Anna", "b", now=i)
assert table.join(table.code, "Anna", "b", now=10) == (None, "wait")
assert table.join(table.code, "   ", "a", now=10) == (None, "name")
anna, seat = table.join(table.code, "  Anna   Maria  ", "a", now=10)
assert anna and seat == 1 and table.names == {1: "Anna Maria"} and seats == [(1, "Anna Maria")]
assert table.join(table.code, "B" * 40, "b", now=100)[1] == 2 and table.names[2] == "B" * remote.NAME_MAX
assert table.join(table.code, "Carl", "c", now=100) == (None, "full")
assert table.seated(1) and table.seated(2) and not table.seated(0)

# the state and the moves
v = table.version
state = table.state(anna)
assert state["seat"] == 1 and state["text"] == "seat 1" and state["name"] == "Anna Maria" and state["version"] == v
assert table.state("nobody")["seat"] is None
assert table.move(anna, {"do": "play", "card": 0}) and moves == [(1, {"do": "play", "card": 0})] and table.version == v + 1
assert not table.move(anna, "not a dict") and not table.move("nobody", {"do": "play"})
woken = []
table.waiting.append(lambda: woken.append(1))
table.changed()
assert woken == [1] and table.waiting == []

# a phone that stops asking gives its seat back; a seat that is free again
table.seen[1] = 0
table.expire(now=remote.GONE + 1)
assert not table.seated(1) and (1, None) in seats and table.seat(anna) is None
dora, seat = table.join(table.code, "Dora", "d", now=200)
assert seat == 1
table.leave(dora)
assert not table.seated(1)

try:
	from twisted.web import server
	from twisted.web.test.requesthelper import DummyRequest
except ImportError:
	print("remote ok (Twisted is not installed: the page is not tested)")
	sys.exit(0)

# ---- the web page -------------------------------------------------------------------------------
remote._tables[:] = [table]                     # as start() does, without a web server


def request(path, args=None, body=None):
	r = DummyRequest([p.encode() for p in path.split("/")[2:]])
	r.path = path.encode()
	r.args = {k.encode(): [str(v).encode()] for k, v in (args or {}).items()}
	r.content = io.BytesIO(json.dumps(body).encode() if body is not None else b"")
	return r


page = remote.Page()
html = page.render_GET(request("/e2games")).decode()
assert "<script>" in html and "Join the game" in html and "/*TEXTS*/" not in html
answer = json.loads(page.render_POST(request("/e2games/join", body={"code": table.code, "name": "Eve"})))
eve = answer["token"]
assert answer["seat"] == 1
assert json.loads(page.render_POST(request("/e2games/join", body={"code": table.code, "name": "Fay"})))["seat"] == 2   # seat 2 was given back
assert json.loads(page.render_POST(request("/e2games/join", body={"code": table.code, "name": "Gus"})))["error"] == "full"
# the first question is answered at once, the next one waits for a change
r = request("/e2games/state", {"t": eve, "v": -1})
state = json.loads(page.render_GET(r))
assert state["seat"] == 1 and state["text"] == "seat 1"
r = request("/e2games/state", {"t": eve, "v": state["version"]})
assert page.render_GET(r) == server.NOT_DONE_YET and not r.written
assert json.loads(page.render_POST(request("/e2games/move", body={"token": eve, "action": {"do": "play", "card": 0}})))["done"]
assert r.finished and json.loads(b"".join(r.written))["version"] > state["version"]
assert not json.loads(page.render_POST(request("/e2games/move", body={"token": eve, "action": {"do": "draw"}})))["done"]
# the pictures of the cards
svg = page.render_GET(request("/e2games/pic/lastcard/r_5.svg")).decode()
assert svg.startswith('<svg xmlns="http://www.w3.org/2000/svg"') and "viewBox" in svg
r = request("/e2games/pic/lastcard/nothing.svg")
page.render_GET(r)
assert r.responseCode == 404
# the game ends: waiting phones hear it
r = request("/e2games/state", {"t": eve, "v": table.version})
page.render_GET(r)
remote.stop(table)
assert json.loads(b"".join(r.written))["closed"]
assert json.loads(page.render_GET(request("/e2games/state", {"t": eve, "v": 1})))["closed"]
print("remote ok")
