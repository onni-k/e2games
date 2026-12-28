# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - playing with phones (docs/MULTIPLAYER.md).
#
# A game that can be played with phones starts a Table (start()) when it starts
# and stops it (stop()) when it ends.  The phones open http://<receiver>/e2games (the page is added
# to OpenWebif, or, when OpenWebif is missing or asks for a login, served on a
# port of its own, 8088), type the code of four digits that the TV shows and a
# name, and take a free seat.  The phone page asks for the state again and again
# (long polling): an answer comes when something has changed.
#
# The game gives two functions:
#   view(seat) -> {"text": ..., "status": ..., "cards": [...], "buttons": [...]}
#                 what the phone on that seat sees (texts already translated)
#   act(seat, action) -> True when the move (a dict from the page) was made
# and calls changed() after every change.  Everything runs in the main loop of
# Enigma2 (Twisted), so the game is used directly.
import json
import random
import secrets
import socket
import time

from . import _

PORT = 8088                   # when OpenWebif can not be used
PATH = b"e2games"
WAIT = 20.0                   # seconds a phone's question may wait for an answer
GONE = 90.0                   # a phone that has not asked for this long gives its seat back
NAME_MAX = 16
TRIES = 8                     # wrong codes from one address before it has to wait
TRY_WAIT = 60.0

_tables = []                  # the open table (one at a time)
_web = {"how": None, "port": None, "listener": None}


class Table:
	"""The seats of one game for phones; no Enigma2 or Twisted in here."""

	def __init__(self, game, seats, view, act, joined=None, rng=None):
		rng = rng or random.SystemRandom()
		self.game = game
		self.free = list(seats)                 # seats a phone may take, in this order
		self.view, self.act, self.joined = view, act, joined
		self.code = "%04d" % rng.randrange(10000)
		self.players = {}                       # token: seat
		self.names = {}                         # seat: name
		self.seen = {}                          # seat: time of the last question
		self.version = 0
		self.waiting = []                       # functions to call when something changes
		self.wrong = {}                         # address: (wrong codes, since)
		self.closed = False

	# ---- seats -------------------------------------------------------------------------
	def join(self, code, name, where="", now=None):
		"""(token, seat) for a phone, or (None, reason): "code", "full", "wait", "name"."""
		now = time.time() if now is None else now
		count, since = self.wrong.get(where, (0, now))
		if count >= TRIES and now - since < TRY_WAIT:
			return None, "wait"
		if str(code).strip() != self.code:
			self.wrong[where] = (count + 1 if now - since < TRY_WAIT else 1, since if now - since < TRY_WAIT else now)
			return None, "code"
		self.wrong.pop(where, None)
		name = " ".join(str(name).split())[:NAME_MAX]
		if not name:
			return None, "name"
		self.expire(now)
		seats = [s for s in self.free if s not in self.names]
		if not seats:
			return None, "full"
		seat = seats[0]
		token = secrets.token_hex(12)
		self.players[token] = seat
		self.names[seat] = name
		self.seen[seat] = now
		if self.joined:
			self.joined(seat, name)
		self.changed()
		return token, seat

	def seat(self, token, now=None):
		"""The seat of a token, or None (unknown, or its seat was given back)."""
		seat = self.players.get(token)
		if seat is not None:
			self.seen[seat] = time.time() if now is None else now
		return seat

	def expire(self, now=None):
		"""Phones that have stopped asking give their seats back."""
		now = time.time() if now is None else now
		for token, seat in list(self.players.items()):
			if now - self.seen.get(seat, now) > GONE:
				self.leave(token)

	def leave(self, token):
		seat = self.players.pop(token, None)
		if seat is None:
			return
		self.names.pop(seat, None)
		self.seen.pop(seat, None)
		if self.joined:
			self.joined(seat, None)
		self.changed()

	def seated(self, seat):
		"""A phone plays on this seat."""
		return seat in self.names

	def moveSeat(self, seat, to):
		"""The phone on `seat` moves to the free seat `to`."""
		if seat not in self.names or to == seat or to not in self.free or to in self.names:
			return False
		for token, s in self.players.items():
			if s == seat:
				self.players[token] = to
		self.names[to] = self.names.pop(seat)
		self.seen[to] = self.seen.pop(seat, time.time())
		if self.joined:
			self.joined(seat, None)
			self.joined(to, self.names[to])
		self.changed()
		return True

	def offer(self, seats):
		"""The seats phones may take now; a phone on another seat moves to a free one, or has to go."""
		self.free = list(seats)
		for token, seat in list(self.players.items()):
			if seat not in self.free:
				room = [s for s in self.free if s not in self.names]
				if room:
					self.moveSeat(seat, room[0])
				else:
					self.leave(token)

	# ---- the state ----------------------------------------------------------------------------
	def changed(self):
		self.version += 1
		waiting, self.waiting = self.waiting, []
		for answer in waiting:
			answer()

	def state(self, token):
		seat = self.seat(token)
		if self.closed or seat is None:
			return {"version": self.version, "seat": None, "closed": self.closed}
		out = {"version": self.version, "seat": seat, "name": self.names.get(seat, ""), "game": self.game}
		out.update(self.view(seat))
		return out

	def move(self, token, action):
		seat = self.seat(token)
		if self.closed or seat is None or not isinstance(action, dict):
			return False
		done = bool(self.act(seat, action))
		self.changed()
		return done


# ---- for the game screens ------------------------------------------------------------------------
def start(game, seats, view, act, joined=None):
	"""A table for the phones; the web page is made ready.  Stops an older one."""
	for old in list(_tables):
		stop(old)
	table = Table(game, seats, view, act, joined)
	_tables.append(table)
	try:
		attach()
	except Exception as err:  # pylint: disable=broad-exception-caught  # the game goes on without phones
		print("[E2games] the phone page could not be started: %s" % err)
	return table


def stop(table):
	if table in _tables:
		_tables.remove(table)
	table.closed = True
	table.changed()


def current():
	return _tables[0] if _tables else None


def address():
	"""The address of the receiver in the home network ("" when unknown)."""
	try:
		s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
		try:
			s.connect(("10.254.254.254", 1))          # no packet is sent
			ip = s.getsockname()[0]
		finally:
			s.close()
		if ip and not ip.startswith("127."):
			return ip
	except OSError:
		pass
	try:
		from Components.Network import iNetwork
		for adapter in iNetwork.getAdapterList():
			ip = iNetwork.getAdapterAttribute(adapter, "ip")
			if ip and any(ip):
				return ".".join(str(n) for n in ip)
	except Exception:  # pylint: disable=broad-exception-caught
		pass
	return ""


def url(table=None):
	table = table or current()
	host = address() or "<receiver>"
	port = "" if _web["how"] == "openwebif" or not _web["port"] else ":%d" % _web["port"]
	code = "?c=%s" % table.code if table else ""
	return "http://%s%s/e2games%s" % (host, port, code)


def shortUrl():
	return url().split("?")[0]


# ---- the web page (Twisted) ------------------------------------------------------------------------
def attach():
	"""Add the page to OpenWebif, or start a small server of its own (once)."""
	if _web["how"]:
		return _web["how"]
	resource = Page()
	try:
		from Components.config import config
		from Plugins.Extensions.OpenWebif import httpserver
		site = httpserver.site
		root = getattr(site.resource, "resource", site.resource)
		if config.OpenWebif.auth.value or not getattr(root, "putChild", None):
			raise RuntimeError("OpenWebif asks for a login")
		root.putChild(PATH, resource)
		_web["how"], _web["port"] = "openwebif", None
		return _web["how"]
	except Exception as err:  # pylint: disable=broad-exception-caught  # no OpenWebif, an old one or a login
		print("[E2games] phones: own server on port %d (%s)" % (PORT, err))
	from twisted.internet import reactor
	from twisted.web import resource as web, server
	top = web.Resource()
	top.putChild(PATH, resource)
	_web["listener"] = reactor.listenTCP(PORT, server.Site(top))
	_web["how"], _web["port"] = "own", PORT
	return _web["how"]


try:
	from twisted.web.resource import Resource as _Resource
except ImportError:                   # the tests of Table, without Twisted
	_Resource = object


class Page(_Resource):
	"""/e2games: the page; /e2games/state, /join, /move; /e2games/pic/<game>/<name>.svg"""
	isLeaf = True

	def render_GET(self, request):
		parts = [p for p in request.path.decode("utf-8", "replace").split("/") if p]
		parts = parts[1:] if parts and parts[0] == "e2games" else parts
		if not parts:
			return self.send(request, page(), "text/html; charset=utf-8")
		if parts[0] == "state":
			return self.state(request)
		if parts[0] == "pic" and len(parts) == 3 and parts[2].endswith(".svg"):
			from .imageload import svgText
			text = svgText(parts[1], parts[2][:-4], browser=True)
			if text is None:
				request.setResponseCode(404)
				return b""
			request.setHeader(b"Cache-Control", b"max-age=86400")
			return self.send(request, text, "image/svg+xml")
		request.setResponseCode(404)
		return b""

	def render_POST(self, request):
		parts = [p for p in request.path.decode("utf-8", "replace").split("/") if p]
		what = parts[-1] if parts else ""
		try:
			data = json.loads(request.content.read(4096).decode("utf-8") or "{}")
		except ValueError:
			data = {}
		table = current()
		if not isinstance(data, dict) or table is None:
			return self.json(request, {"error": "nogame"})
		if what == "join":
			token, seat = table.join(data.get("code", ""), data.get("name", ""), clientAddress(request))
			return self.json(request, {"token": token, "seat": seat} if token else {"error": seat})
		if what == "move":
			return self.json(request, {"done": table.move(str(data.get("token", "")), data.get("action"))})
		if what == "leave":
			table.leave(str(data.get("token", "")))
			return self.json(request, {"done": True})
		request.setResponseCode(404)
		return b""

	def state(self, request):
		from twisted.internet import reactor
		from twisted.web import server
		args = request.args
		token = (args.get(b"t") or [b""])[0].decode("utf-8", "replace")
		known = int((args.get(b"v") or [b"-1"])[0] or -1)
		table = current()
		if table is None:
			return self.json(request, {"version": -1, "seat": None, "closed": True})
		if table.version != known or table.seat(token) is None:
			return self.json(request, table.state(token))
		done = []

		def answer():
			if done:
				return
			done.append(True)
			if call.active():
				call.cancel()
			try:
				now = current()
				request.write(json.dumps(now.state(token) if now else {"version": -1, "closed": True}).encode("utf-8"))
				request.finish()
			except Exception:  # pylint: disable=broad-exception-caught  # the phone went away
				pass
		request.setHeader(b"Content-Type", b"application/json")
		request.setHeader(b"Cache-Control", b"no-store")
		call = reactor.callLater(WAIT, answer)
		table.waiting.append(answer)
		request.notifyFinish().addErrback(lambda _failure: done.append(True))
		return server.NOT_DONE_YET

	@staticmethod
	def send(request, text, kind):
		request.setHeader(b"Content-Type", kind.encode("ascii"))
		return text.encode("utf-8")

	def json(self, request, data):
		request.setHeader(b"Cache-Control", b"no-store")
		return self.send(request, json.dumps(data), "application/json")


def clientAddress(request):
	try:
		return request.getClientAddress().host
	except AttributeError:            # older Twisted
		return request.getClientIP() or ""


def page():
	"""The page of the phones: plain HTML and JavaScript, the texts translated."""
	texts = {
		"title": "E2games", "join": _("Join the game"), "code": _("Code on the TV"), "name": _("Your name"),
		"go": _("Join"), "wrongcode": _("The code is not right."), "full": _("All seats are taken."),
		"wait": _("Too many tries - wait a minute."), "noname": _("Type a name."), "nogame": _("No game is open for phones."),
		"closed": _("The game on the TV was closed."), "lost": _("No connection to the receiver - trying again..."),
		"leave": _("Leave the game"), "you": _("You: %s"),
	}
	return PAGE.replace("/*TEXTS*/{}", json.dumps(texts))


PAGE = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>E2games</title>
<style>
body{margin:0;font-family:sans-serif;background:#0b2a4a;color:#fff;-webkit-user-select:none;user-select:none}
header{background:#102040;padding:10px 14px;font-size:20px;display:flex;justify-content:space-between;align-items:center}
main{padding:12px}
input{font-size:22px;padding:8px;margin:6px 0 14px;width:100%;box-sizing:border-box;border-radius:6px;border:0}
button{font-size:20px;padding:12px 16px;margin:6px 6px 0 0;border:0;border-radius:8px;background:#2a7de1;color:#fff}
button.small{font-size:14px;padding:6px 10px;background:#33476e}
#text{font-size:17px;white-space:pre-line;margin-bottom:8px}
#status{font-size:22px;color:#ffd23c;min-height:28px;white-space:pre-line}
#cards{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0}
#cards img{width:21vw;max-width:110px;border-radius:6px;transition:transform .1s}
#cards img.on{box-shadow:0 0 0 3px #ffd23c;transform:translateY(-6px)}
#cards img.off{opacity:.55}
#table img{height:110px;margin-right:8px;vertical-align:middle}
.err{color:#ff8080;min-height:24px}
#buttons button{display:block;width:100%;text-align:left}
#pad{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;max-width:420px;margin:16px auto;touch-action:none}
#pad button{font-size:30px;padding:22px 0;margin:0;width:100%}
#pad.off button{opacity:.35}
</style></head><body>
<header><span id="title">E2games</span><button class="small" id="leave" style="display:none"></button></header>
<main>
<div id="joinBox">
<h2 id="joinTitle"></h2>
<label id="codeLabel"></label><input id="code" inputmode="numeric" maxlength="4" autocomplete="off">
<label id="nameLabel"></label><input id="name" maxlength="16" autocomplete="nickname">
<button id="go"></button><p class="err" id="err"></p>
</div>
<div id="gameBox" style="display:none">
<div id="me"></div><div id="text"></div><div id="table"></div><div id="status"></div><div id="cards"></div><div id="buttons"></div><div id="pad" style="display:none"></div>
<p class="err" id="err2"></p>
</div>
</main>
<script>
var T=/*TEXTS*/{};
var base=location.pathname.replace(/\\/+$/,"");
var token=null,version=-1,busy=false;
function $(id){return document.getElementById(id)}
function store(k,v){try{if(v===null)localStorage.removeItem(k);else localStorage.setItem(k,v)}catch(e){}}
function load(k){try{return localStorage.getItem(k)}catch(e){return null}}
$("joinTitle").textContent=T.join;$("codeLabel").textContent=T.code;$("nameLabel").textContent=T.name;
$("go").textContent=T.go;$("leave").textContent=T.leave;
var q=location.search.match(/[?&]c=(\\d{4})/);if(q)$("code").value=q[1];
$("name").value=load("e2games_name")||"";
function post(what,data){return fetch(base+"/"+what,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)}).then(function(r){return r.json()})}
$("go").onclick=function(){
  var name=$("name").value.trim();if(!name){$("err").textContent=T.noname;return}
  store("e2games_name",name);
  post("join",{code:$("code").value,name:name}).then(function(r){
    if(r.token){token=r.token;store("e2games_token",token);version=-1;show(true);poll()}
    else $("err").textContent={code:T.wrongcode,full:T.full,wait:T.wait,name:T.noname,nogame:T.nogame}[r.error]||r.error;
  }).catch(function(){$("err").textContent=T.lost});
};
$("leave").onclick=function(){post("leave",{token:token});token=null;store("e2games_token",null);show(false)};
function show(playing){$("joinBox").style.display=playing?"none":"";$("gameBox").style.display=playing?"":"none";$("leave").style.display=playing?"":"none"}
function pic(name){var i=document.createElement("img");var p=name.split("/");i.src=base+"/pic/"+p[0]+"/"+encodeURIComponent(p[1])+".svg";return i}
function move(action){if(busy)return;busy=true;post("move",{token:token,action:action}).then(function(){busy=false}).catch(function(){busy=false})}
function render(s){
  if(s.closed||s.seat===null||s.seat===undefined){token=null;store("e2games_token",null);show(false);$("err").textContent=s.closed?T.closed:"";return false}
  $("title").textContent=s.title||"E2games";$("me").textContent=T.you.replace("%s",s.name);
  $("text").textContent=s.text||"";$("status").textContent=s.status||"";
  var t=$("table");t.textContent="";(s.table||[]).forEach(function(n){t.appendChild(pic(n))});
  var c=$("cards");c.textContent="";
  (s.cards||[]).forEach(function(card){var i=pic(card.pic);i.className=card.on?"on":(s.turn?"off":"");if(card.on)i.onclick=function(){move(card.action)};c.appendChild(i)});
  var b=$("buttons");b.textContent="";
  (s.buttons||[]).forEach(function(x){var e=document.createElement("button");e.textContent=x.label;if(x.colour)e.style.background=x.colour;if(x.off)e.disabled=true;e.onclick=function(){move(x.action)};b.appendChild(e)});
  var p=$("pad");
  if(s.pad){p.style.display="";p.className=s.pad.on?"":"off";var sig=String(!!s.pad.hold)+JSON.stringify(s.pad.extra||[]);if(p.dataset.sig!==sig||!p.firstChild){makePad(!!s.pad.hold,s.pad.extra||[]);p.dataset.sig=sig}}else{p.style.display="none"}
  return true;
}
var PADKEYS=[["",""],["up","\u25b2"],["",""],["left","\u25c0"],["ok","OK"],["right","\u25b6"],["",""],["down","\u25bc"],["",""]];
function key(k,down){post("move",{token:token,action:{"do":"key",key:k,down:down}}).catch(function(){})}
function makePad(hold,extra){
  var p=$("pad");p.textContent="";
  PADKEYS.forEach(function(x){var e=document.createElement(x[0]?"button":"div");if(x[0]){e.textContent=x[1];
    if(hold){e.onpointerdown=function(ev){ev.preventDefault();key(x[0],true)};e.onpointerup=e.onpointercancel=e.onpointerleave=function(){key(x[0],false)}}
    else e.onclick=function(){key(x[0],true)}}
    p.appendChild(e)});
  extra.forEach(function(x){var e=document.createElement("button");e.textContent=x.label;e.style.gridColumn="span 3";
    e.style.background={red:"#c8323c",green:"#2f9e57",yellow:"#c8a000",blue:"#2a62c8"}[x.key]||"";e.onclick=function(){key(x.key,true)};p.appendChild(e)});
}
function poll(){
  if(!token)return;
  fetch(base+"/state?t="+encodeURIComponent(token)+"&v="+version,{cache:"no-store"}).then(function(r){return r.json()}).then(function(s){
    $("err2").textContent="";version=s.version;if(render(s))poll();
  }).catch(function(){$("err2").textContent=T.lost;setTimeout(poll,2000)});
}
token=load("e2games_token");if(token){show(true);poll()}else show(false);
</script></body></html>
"""
