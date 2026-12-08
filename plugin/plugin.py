# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - a small collection of games for Enigma2 receivers.
import os
import time

from enigma import ePoint, eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Plugins.Plugin import PluginDescriptor
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, loadImage, prepareSkin

VERSION = "0.6.009"


def openPinball(session, table=None):
	from .pinball import E2Pinball, lastTable

	def closed(result=None):
		# the pinball screen returns a table number when the player changes table
		if isinstance(result, int):
			openPinball(session, result)

	session.openWithCallback(closed, E2Pinball, lastTable() if table is None else table)


def gameList():
	# (title, function that opens the game) - add new games here
	from .backgammon import E2Backgammon
	from .billiards import E2Billiards
	from .blocks import E2Blocks
	from .bowling import E2Bowling
	from .chess import E2Chess
	from .four import E2Four
	from .invaders import E2Invaders
	from .lastcard import E2LastCard
	from .maze import E2Maze
	from .seabattle import E2SeaBattle
	from .balloon import E2Balloon
	from .minigolf import E2Minigolf
	from .mahjong import openMahjong
	from .dots import openDots
	from .slide import E2Slide
	from .hockey import E2Hockey
	from .snake import E2Snake
	from .bubble import E2Bubble
	from .g2048 import E2Game2048
	from .mine import E2Mine
	from .runner import E2Runner
	from .solitaire import E2Solitaire
	from .sudoku import E2Sudoku
	return [
		(_("Pinball"), openPinball),
		(_("Solitaire"), lambda session: session.open(E2Solitaire)),
		(_("Bubble Shooter"), lambda session: session.open(E2Bubble)),
		(_("Sudoku"), lambda session: session.open(E2Sudoku)),
		(_("Blocks"), lambda session: session.open(E2Blocks)),
		("2048", lambda session: session.open(E2Game2048)),
		(_("Diamond Mine"), lambda session: session.open(E2Mine)),
		(_("LCD Runner"), lambda session: session.open(E2Runner)),
		(_("Snake"), lambda session: session.open(E2Snake)),
		(_("Four in a Row"), lambda session: session.open(E2Four)),
		(_("Mouse Maze"), lambda session: session.open(E2Maze)),
		(_("Star Defense"), lambda session: session.open(E2Invaders)),
		(_("Chess"), lambda session: session.open(E2Chess)),
		(_("Backgammon"), lambda session: session.open(E2Backgammon)),
		(_("Bowling"), lambda session: session.open(E2Bowling)),
		(_("Billiards"), lambda session: session.open(E2Billiards)),
		(_("Last Card"), lambda session: session.open(E2LastCard)),
		(_("Sea Battle"), lambda session: session.open(E2SeaBattle)),
		(_("Balloon Flight"), lambda session: session.open(E2Balloon)),
		(_("Minigolf"), lambda session: session.open(E2Minigolf)),
		(_("Mahjong"), openMahjong),
		(_("Connect Dots"), openDots),
		(_("Sliding Puzzle"), lambda session: session.open(E2Slide)),
		(_("Air Hockey"), lambda session: session.open(E2Hockey)),
	]


# menu icon for each game in gameList(), same order
OWN_ICONS = ("pinball", "solitaire", "bubble", "sudoku", "blocks", "2048", "mine", "runner", "snake", "four", "maze", "invaders", "chess", "backgammon", "bowling", "billiards", "lastcard", "seabattle", "balloon", "minigolf", "mahjong", "dots", "slide", "hockey")


# folders of other game plugins that the menu offers when they are installed
OTHER_GAMES = ("Backgammon", "Battleship", "Bowling", "Chess", "ConnectFour", "Dame", "Halma", "Lemmings",
	"Ludo", "Mastermind", "Minesweeper", "Muehle", "Pacman", "Schiffe", "Snake", "Sokoban", "Solitaire",
	"SpaceInvaders", "Sudoku", "TankWars", "Tetris", "Uno", "Yahtzee")
COLS, ROWS = 4, 2
TILE_W, TILE_H, GAP_X, GAP_Y, TOP = 250, 220, 30, 25, 120
ICON = 150


def otherGames():
	"""(title, open function) for game plugins installed separately."""
	found = []
	try:
		from Components.PluginComponent import plugins
		seen = set()
		for p in plugins.getPlugins(PluginDescriptor.WHERE_PLUGINMENU):
			folder = os.path.basename((p.path or "").rstrip("/"))
			if folder in OTHER_GAMES and folder not in seen:
				seen.add(folder)
				name = p.name if p.name and p.name != "movex" else folder
				found.append((name, lambda session, p=p: p(session=session)))
	except Exception:
		pass
	return sorted(found, key=lambda g: g[0].lower())


class E2gamesMenu(Screen, HelpableScreen):
	def __init__(self, session):
		scale, res = screenScale()
		v = lambda x: int(round(x * scale))
		self.iconDir = imageFolder("menu")
		self.games = [(t, f, icon) for (t, f), icon in zip(gameList(), OWN_ICONS)] + [(t, f, "other") for t, f in otherGames()]
		self.tilePos = []
		x0 = (1280 - COLS * TILE_W - (COLS - 1) * GAP_X) // 2
		for i in range(COLS * ROWS):
			self.tilePos.append((x0 + (i % COLS) * (TILE_W + GAP_X), TOP + (i // COLS) * (TILE_H + GAP_Y)))
		bg = "#0c1633"
		parts = ['<screen name="E2gamesMenu" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), bg),
			'<widget name="title" position="%d,%d" size="%d,%d" font="Regular;%d" halign="left" valign="center" foregroundColor="#ffffff" backgroundColor="%s" transparent="1" />' % (v(70), v(30), v(600), v(60), v(44), bg),
			'<widget name="clock" position="%d,%d" size="%d,%d" font="Regular;%d" halign="right" valign="center" foregroundColor="#ffffff" backgroundColor="%s" transparent="1" />' % (v(910), v(30), v(300), v(60), v(36), bg),
			'<widget name="select" position="%d,%d" size="%d,%d" zPosition="1" alphatest="blend" />' % (v(self.tilePos[0][0]), v(self.tilePos[0][1]), v(TILE_W), v(TILE_H))]
		for i, (x, y) in enumerate(self.tilePos):
			parts.append('<widget name="icon%d" position="%d,%d" size="%d,%d" zPosition="2" alphatest="blend" />' % (i, v(x + (TILE_W - ICON) // 2), v(y + 14), v(ICON), v(ICON)))
			parts.append('<widget name="name%d" position="%d,%d" size="%d,%d" font="Regular;%d" halign="center" valign="center" foregroundColor="#e8eeff" backgroundColor="%s" transparent="1" zPosition="2" />' % (i, v(x + 6), v(y + 168), v(TILE_W - 12), v(46), v(24), bg))
		parts.append('<widget name="hint" position="%d,%d" size="%d,%d" font="Regular;%d" halign="left" valign="center" foregroundColor="#8796c4" backgroundColor="%s" transparent="1" />' % (v(70), v(640), v(900), v(40), v(21), bg))
		parts.append('<widget name="page" position="%d,%d" size="%d,%d" font="Regular;%d" halign="right" valign="center" foregroundColor="#8796c4" backgroundColor="%s" transparent="1" />' % (v(990), v(640), v(220), v(40), v(21), bg))
		parts.append('</screen>')
		self.skin = "\n".join(parts)
		self.toPx = v
		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games")
		self.index = 0
		self.pageShown = -1
		self["title"] = Label("E2games")
		self["clock"] = Label("")
		self["select"] = Pixmap()
		for i in range(COLS * ROWS):
			self["icon%d" % i] = Pixmap()
			self["name%d" % i] = Label("")
		self["hint"] = Label(_("OK: play    EXIT: close") + "    v" + VERSION)
		self["page"] = Label("")
		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Play the selected game")),
			"cancel": (self.close, _("Close")),
		}, -1)
		self["directions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (self.keyLeft, _("Previous game")),
			"right": (self.keyRight, _("Next game")),
			"up": (self.keyUp, _("Game above")),
			"down": (self.keyDown, _("Game below")),
		}, -1)
		self.clockTimer = eTimer()
		self.clockTimer.callback.append(self.updateClock)
		self.icons = {}
		self.onLayoutFinish.append(self.layoutDone)
		self.onClose.append(self.clockTimer.stop)

	def layoutDone(self):
		self["select"].instance.setPixmap(loadImage(self.iconDir + "select.png"))
		self.updateClock()
		self.clockTimer.start(10000)
		self.refresh()

	def updateClock(self):
		self["clock"].setText(time.strftime("%H:%M"))

	def icon(self, name):
		if name not in self.icons:
			self.icons[name] = loadImage(self.iconDir + name + ".png")
		return self.icons[name]

	def refresh(self):
		per = COLS * ROWS
		page = self.index // per
		if page != self.pageShown:
			self.pageShown = page
			for i in range(per):
				n = page * per + i
				if n < len(self.games):
					self["icon%d" % i].instance.setPixmap(self.icon(self.games[n][2]))
					self["icon%d" % i].show()
					self["name%d" % i].setText(self.games[n][0])
				else:
					self["icon%d" % i].hide()
					self["name%d" % i].setText("")
			pages = (len(self.games) + per - 1) // per
			self["page"].setText("%d / %d" % (page + 1, pages) if pages > 1 else "")
		x, y = self.tilePos[self.index % per]
		self["select"].instance.move(ePoint(self.toPx(x), self.toPx(y)))

	def keyLeft(self):
		self.index = (self.index - 1) % len(self.games)
		self.refresh()

	def keyRight(self):
		self.index = (self.index + 1) % len(self.games)
		self.refresh()

	def keyUp(self):
		if self.index >= COLS:
			self.index -= COLS
		else:
			# wrap to the same column in the last row that has a game there
			last = len(self.games) - 1
			n = self.index + (last - self.index) // COLS * COLS
			self.index = n
		self.refresh()

	def keyDown(self):
		if self.index + COLS < len(self.games):
			self.index += COLS
		elif self.index // COLS < (len(self.games) - 1) // COLS:
			self.index = len(self.games) - 1      # last row is short: go to its last game
		else:
			self.index %= COLS                    # wrap to the top
		self.refresh()

	def keyOk(self):
		if 0 <= self.index < len(self.games):
			self.games[self.index][1](self.session)


def main(session, **kwargs):
	session.open(E2gamesMenu)


def Plugins(**kwargs):
	where = [PluginDescriptor.WHERE_PLUGINMENU, PluginDescriptor.WHERE_EXTENSIONSMENU]
	return [PluginDescriptor(name="E2games", description=_("Games for your receiver"),
		where=where, icon="plugin.png", fnc=main)]
