# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - a collection of games for Enigma2 receivers: the start menu.
import os
import time

from enigma import ePoint, eTimer, gFont

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Plugins.Plugin import PluginDescriptor
from Screens.HelpMenu import HelpableScreen
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen

from . import _, __version__
from . import guard
from . import registry
from . import theme
from .screenscale import screenScale
from .imageload import PLUGIN_DIR, fittingSize, loadScaled, release
from .settings import LAST, MENU_FILE, E2gamesSettings, setting
from .storage import loadSettings, saveSettings

RECENT_MAX = 12

COLS, ROWS = 6, 3
TILE_W, TILE_H, GAP = 186, 166, 8
GRID_X, GRID_Y = (1280 - COLS * TILE_W - (COLS - 1) * GAP) // 2, 122
ICON = 104
STAR = 28
NAME_H, NAME_SIZE = 40, 20


def inMainMenu():
	"""Is E2games shown in the receiver's main menu too?"""
	return setting(loadSettings(MENU_FILE), "mainmenu")


def openGame(session, game):
	"""Start a game by its id; False when it could not be opened."""
	def opener(session):
		start = registry.starter(game)
		if isinstance(start, type):
			session.open(start)
		else:
			start(session)
	return guard.startGame(session, opener, game)


class E2gamesMenu(Screen, HelpableScreen):
	def __init__(self, session):
		self.menuScale, res = screenScale()
		v = self.toPx
		self.data = loadSettings(MENU_FILE)
		for key in (registry.FAVOURITES, registry.RECENT):
			# a file that was changed by hand may hold anything
			games = self.data.get(key)
			self.data[key] = [g for g in games if isinstance(g, str)] if isinstance(games, list) else []
		self.names = {g: registry.gameName(g) for g in registry.GAMES}
		bg = theme.BG
		parts = ['<screen name="E2gamesMenu" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), bg)]

		def label(name, x, y, w, h, size, color, align="left", z=3, back=None):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="center" foregroundColor="%s" backgroundColor="%s" %szPosition="%d" />' % (
				name, v(x), v(y), v(w), v(h), v(size), align, color, back or bg, "" if back else 'transparent="1" ', z))

		label("title", GRID_X, 14, 170, 50, 36, theme.TEXT)
		label("version", GRID_X + 174, 19, 300, 45, 22, theme.SOFT)
		label("clock", 1280 - GRID_X - 300, 14, 300, 50, 30, theme.TEXT, "right")
		self.tabW = (1280 - 2 * GRID_X) // len(registry.CATEGORIES)
		label("tabMark", GRID_X, 70, self.tabW, 38, 20, theme.TEXT, back=theme.LINE, z=1)
		for i, category in enumerate(registry.CATEGORIES):
			label("tab%d" % i, GRID_X + i * self.tabW, 70, self.tabW, 38, 20, theme.SOFT, "center")
		label("tabLine", GRID_X, 108, 1280 - 2 * GRID_X, 2, 10, theme.TEXT, back=theme.LINE, z=1)
		parts.append('<widget name="select" position="%d,%d" size="%d,%d" zPosition="1" alphatest="blend" />' % (v(GRID_X), v(GRID_Y), v(TILE_W), v(TILE_H)))
		for i in range(COLS * ROWS):
			x, y = self.tileXY(i)
			parts.append('<widget name="icon%d" position="%d,%d" size="%d,%d" zPosition="2" alphatest="blend" />' % (i, v(x + (TILE_W - ICON) // 2), v(y + 12), v(ICON), v(ICON)))
			label("name%d" % i, x + 4, y + 120, TILE_W - 8, NAME_H, NAME_SIZE, theme.TEXT, "center")
			parts.append('<widget name="star%d" position="%d,%d" size="%d,%d" zPosition="3" alphatest="blend" />' % (i, v(x + TILE_W - 36), v(y + 6), v(STAR), v(STAR)))
		label("empty", 240, 300, 800, 80, 26, theme.MUTED, "center")
		label("hint", GRID_X, 654, 960, 26, 18, theme.MUTED)
		label("page", 1280 - GRID_X - 200, 654, 200, 26, 18, theme.MUTED, "right")
		for i, colour in enumerate(("#ff5a5a", "#4cd964", "#ffd23c", "#4a9dff")):
			label("key%d" % i, GRID_X + i * 290, 682, 280, 28, 18, colour)
		parts.append('</screen>')
		self.skin = "\n".join(parts)
		Screen.__init__(self, session)
		HelpableScreen.__init__(self)
		self.setTitle("E2games")
		self["title"] = Label("E2games")
		self["version"] = Label("v" + __version__)
		self["select"] = Pixmap()
		for name in ["clock", "tabMark", "tabLine", "empty", "hint", "page"] + ["key%d" % i for i in range(4)]:
			self[name] = Label("")
		for i, category in enumerate(registry.CATEGORIES):
			self["tab%d" % i] = Label(registry.categoryName(category))
		for i in range(COLS * ROWS):
			self["icon%d" % i] = Pixmap()
			self["name%d" % i] = Label("")
			self["star%d" % i] = Pixmap()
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
		self["channelActions"] = HelpableActionMap(self, "ChannelSelectBaseActions", {
			"nextBouquet": (lambda: self.changeCategory(1), _("Next group")),
			"prevBouquet": (lambda: self.changeCategory(-1), _("Previous group")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (lambda: self.changeCategory(-1), _("Previous group")),
			"green": (lambda: self.changeCategory(1), _("Next group")),
			"yellow": (self.keyFavourite, _("Add to or remove from the favourites")),
			"blue": (self.keySettings, _("Settings & info")),
		}, -1)
		self["menuActions"] = HelpableActionMap(self, "MenuActions", {
			"menu": (self.keySettings, _("Settings & info")),
		}, -1)
		self["infoActions"] = HelpableActionMap(self, "InfoActions", {
			"info": (self.keyRules, _("Rules of the selected game")),
		}, -1)
		start = setting(self.data, "start")
		self.category = self.data.get("category", registry.ALL) if start == LAST else start
		if self.category not in registry.CATEGORIES:
			self.category = registry.ALL
		self.games = []
		self.index = 0
		self.shownPage = None
		self.clockTimer = eTimer()
		self.clockTimer.callback.append(self.updateClock)
		self.errorTimer = eTimer()
		self.errorTimer.callback.append(self.showError)
		self.onLayoutFinish.append(self.layoutDone)
		self.onShown.append(self.backAgain)
		self.onClose.append(self.menuClosed)

	def toPx(self, x):
		return int(round(x * self.menuScale))

	def tileXY(self, i):
		return GRID_X + (i % COLS) * (TILE_W + GAP), GRID_Y + (i // COLS) * (TILE_H + GAP)

	def picture(self, name, width, height):
		return loadScaled(os.path.join(PLUGIN_DIR, "images", "wqhd", "menu", name + ".png"), self.toPx(width), self.toPx(height), True)

	def layoutDone(self):
		frame, star = self.picture("select", TILE_W, TILE_H), self.picture("star", STAR, STAR)
		if frame is not None:
			self["select"].instance.setPixmap(frame)
		for i in range(COLS * ROWS):
			if star is not None:
				self["star%d" % i].instance.setPixmap(star)
			self["star%d" % i].hide()
		guard.listeners.append(self.gameFailed)
		self.updateClock()
		self.clockTimer.start(10000)
		self.fill(self.data.get("game"))

	def menuClosed(self):
		if self.gameFailed in guard.listeners:
			guard.listeners.remove(self.gameFailed)
		release(True)
		self.clockTimer.stop()
		self.errorTimer.stop()
		self.remember()

	def backAgain(self):
		"""The menu is shown again after a game."""
		if guard.lastError:
			self.errorTimer.start(100, True)

	def gameFailed(self):
		"""A game could not be opened (guard.py)."""
		self.errorTimer.start(100, True)

	def showError(self):
		if not self.execing:
			return                        # another screen is open: told when the menu is back
		error = guard.takeError()
		if error:
			self.session.open(MessageBox, _("The game had to be closed because of an error:") + "\n\n" + error, MessageBox.TYPE_ERROR)

	def remember(self):
		self.data["category"] = self.category
		self.data["game"] = self.current()
		saveSettings(MENU_FILE, self.data)

	def updateClock(self):
		self["clock"].setText(time.strftime("%H:%M"))

	# ---- the list ---------------------------------------------------------
	def current(self):
		return self.games[self.index] if self.index < len(self.games) else None

	def gamesOf(self, category):
		if category == registry.FAVOURITES or category == registry.RECENT:
			games = [g for g in self.data.get(category, []) if g in self.names]
			if category == registry.RECENT:
				return games
		elif category == registry.ALL:
			games = list(self.names)
		else:
			games = [g for g in registry.GAMES if registry.GAMES[g][0] == category]
		return sorted(games, key=lambda g: self.names[g].lower())

	def fill(self, select=None):
		self.games = self.gamesOf(self.category)
		self.index = self.games.index(select) if select in self.games else 0
		self.shownPage = None
		i = registry.CATEGORIES.index(self.category)
		self["tabMark"].instance.move(ePoint(self.toPx(GRID_X + i * self.tabW), self.toPx(70)))
		if self.games:
			self["empty"].setText("")
		elif self.category == registry.FAVOURITES:
			self["empty"].setText(_("No favourites yet - YELLOW adds the selected game."))
		else:
			self["empty"].setText(_("No games played yet."))
		self["hint"].setText(_("OK: play    INFO: rules    EXIT: close    CH- / CH+: group"))
		self["key0"].setText(_("Previous group"))
		self["key1"].setText(_("Next group"))
		self["key3"].setText(_("Settings & info"))
		self.refresh()

	def refresh(self):
		per = COLS * ROWS
		page = self.index // per
		favourites = self.data.get(registry.FAVOURITES, [])
		if page != self.shownPage:
			self.shownPage = page
			for i in range(per):
				n = page * per + i
				game = self.games[n] if n < len(self.games) else None
				picture = self.picture(game, ICON, ICON) if game else None
				if picture is not None:
					self["icon%d" % i].instance.setPixmap(picture)
					self["icon%d" % i].show()
				else:
					self["icon%d" % i].hide()
				name = self.names[game] if game else ""
				self["name%d" % i].setText(name)
				self["name%d" % i].instance.setFont(gFont("Regular", self.toPx(fittingSize(name, TILE_W - 8, NAME_H, NAME_SIZE))))
				if game in favourites:
					self["star%d" % i].show()
				else:
					self["star%d" % i].hide()
			pages = max(1, (len(self.games) + per - 1) // per)
			text = _("%d games") % len(self.games)
			self["page"].setText("%s    %d / %d" % (text, page + 1, pages) if pages > 1 else text)
		if self.games:
			x, y = self.tileXY(self.index % per)
			self["select"].instance.move(ePoint(self.toPx(x), self.toPx(y)))
			self["select"].show()
			self["key2"].setText(_("Remove favourite") if self.current() in favourites else _("Add favourite"))
		else:
			self["select"].hide()
			self["key2"].setText("")

	# ---- keys ---------------------------------------------------------------
	def changeCategory(self, step):
		n = len(registry.CATEGORIES)
		self.category = registry.CATEGORIES[(registry.CATEGORIES.index(self.category) + step) % n]
		self.fill()

	def step(self, delta):
		if self.games:
			self.index = (self.index + delta) % len(self.games)
			self.refresh()

	def keyLeft(self):
		self.step(-1)

	def keyRight(self):
		self.step(1)

	def keyUp(self):
		if not self.games:
			return
		if self.index >= COLS:
			self.index -= COLS
		else:
			# wrap to the same column in the last row that has a game there
			self.index += (len(self.games) - 1 - self.index) // COLS * COLS
		self.refresh()

	def keyDown(self):
		if not self.games:
			return
		if self.index + COLS < len(self.games):
			self.index += COLS
		elif self.index // COLS < (len(self.games) - 1) // COLS:
			self.index = len(self.games) - 1      # last row is short: go to its last game
		else:
			self.index %= COLS                    # wrap to the top
		self.refresh()

	def keyFavourite(self):
		game = self.current()
		if game is None:
			return
		favourites = self.data.setdefault(registry.FAVOURITES, [])
		if game in favourites:
			favourites.remove(game)
		else:
			favourites.append(game)
		self.remember()
		keep = self.index
		if self.category == registry.FAVOURITES:
			self.fill()
			self.index = max(0, min(keep, len(self.games) - 1))
		self.shownPage = None
		self.refresh()

	def keySettings(self):
		self.session.open(E2gamesSettings, self.data, self.settingChanged)

	def settingChanged(self, key):
		# (the main menu asks mainMenuEntry() each time it opens)
		if key == "extensions":
			showInExtensions(setting(self.data, key))
		elif key == "names":
			self.names = {g: registry.gameName(g) for g in registry.GAMES}
			self.fill(self.current())

	def keyRules(self):
		game = self.current()
		if game is not None:
			from .rules import E2gamesRules
			self.session.open(E2gamesRules, game)

	def keyOk(self):
		game = self.current()
		if game is None:
			return
		recent = [g for g in self.data.get(registry.RECENT, []) if g != game]
		self.data[registry.RECENT] = ([game] + recent)[:RECENT_MAX]
		self.remember()
		if self.category == registry.RECENT:
			self.fill(game)
		openGame(self.session, game)


def main(session, **kwargs):
	session.open(E2gamesMenu)


def mainFromExtensions(session, **kwargs):
	# a function of its own: Enigma2 tells plugin entries apart by their function
	main(session)


extensionsEntry = PluginDescriptor(name="E2games", description=_("Games for your receiver"),
	where=PluginDescriptor.WHERE_EXTENSIONSMENU, icon="plugin.png", fnc=mainFromExtensions)


def showInExtensions(on):
	"""Add or remove the entry in the extensions menu, without restarting the GUI."""
	try:
		from Components.PluginComponent import plugins
		there = extensionsEntry in plugins.getPlugins(PluginDescriptor.WHERE_EXTENSIONSMENU)
		if on and not there:
			extensionsEntry.updateIcon(PLUGIN_DIR)
			plugins.addPlugin(extensionsEntry)
		elif there and not on:
			plugins.removePlugin(extensionsEntry)
	except Exception as err:
		print("[E2games] extensions menu: %s" % err)      # it is right after the next start


def mainMenuEntry(menuid, **kwargs):
	"""An entry in the receiver's main menu, when chosen in the E2games menu."""
	if menuid == "mainmenu" and inMainMenu():
		return [("E2games", main, "e2games", 45)]
	return []


def Plugins(**kwargs):
	entries = [PluginDescriptor(name="E2games", description=_("Games for your receiver"),
			where=PluginDescriptor.WHERE_PLUGINMENU, icon="plugin.png", fnc=main),
		PluginDescriptor(name="E2games", description=_("Games for your receiver"),
			where=PluginDescriptor.WHERE_MENU, fnc=mainMenuEntry)]
	if setting(loadSettings(MENU_FILE), "extensions"):
		entries.append(extensionsEntry)
	return entries
