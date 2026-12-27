# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - the rules of a game on a page of their own: the INFO key in every
# game, and in the start menu for the chosen game.  The texts are in
# rules_<language>.txt ([game] and the text below it; rules_en.txt is made from
# GAMES.md by tools/make_rules.py).  A game that a language has no text for
# shows the help of the game itself when it has one, else the English text.
import os

from Components.ActionMap import ActionMap, HelpableActionMap
from Components.Label import Label
from Components.ScrollLabel import ScrollLabel
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from . import registry, theme
from .screenscale import screenScale

HERE = os.path.dirname(os.path.abspath(__file__))
_texts = {}


def load(lang):
	"""{game: text} of a language ({} when it has no file)."""
	if lang not in _texts:
		out, game, lines = {}, None, []
		try:
			with open(os.path.join(HERE, "rules_%s.txt" % lang), encoding="utf-8") as f:
				for line in f:
					line = line.rstrip("\n")
					if line.startswith("#") and game is None:
						continue
					if line.startswith("[") and line.endswith("]"):
						if game:
							out[game] = "\n".join(lines).strip()
						game, lines = line[1:-1], []
					else:
						lines.append(line)
			if game:
				out[game] = "\n".join(lines).strip()
		except OSError:
			pass
		_texts[lang] = out
	return _texts[lang]


def text(game, lang, helpLines=None):
	"""The rules of a game in a language."""
	own = load(lang).get(game)
	if own:
		return own
	if lang != "en" and helpLines:
		return "\n".join(helpLines).strip()
	return load("en").get(game, "")


def gameOf(screen):
	"""The id of the game a screen belongs to, or None."""
	cls = type(screen)
	module = cls.__module__.rpartition(".")[2]
	for game, (_group, mod, name) in registry.GAMES.items():
		if name == cls.__name__ or mod == module:
			return game
	return None


def attach(screen):
	"""The INFO key of a game's screen opens the rules (from attachSkinImages)."""
	game = gameOf(screen)
	if not game or "e2gamesRules" in screen:
		return

	def show():
		lines = None
		try:
			lines = screen.helpLines() if hasattr(screen, "helpLines") else None
		except Exception:  # pylint: disable=broad-exception-caught  # the English rules then
			lines = None
		screen.session.open(E2gamesRules, game, lines)
	# a plain ActionMap: the screen is not a HelpableScreen yet when this runs
	screen["e2gamesRules"] = ActionMap(["InfoActions"], {"info": show}, -2)


class E2gamesRules(Screen, HelpableScreen):
	def __init__(self, session, game, helpLines=None):
		self.pageScale = screenScale()[0]
		v = self.toPx
		x, w = 80, 1120
		parts = ['<screen name="E2gamesRules" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), theme.BG)]
		parts.append('<widget name="title" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="%s" backgroundColor="%s" transparent="1" valign="center" />' % (
			v(x), v(24), v(w), v(56), v(38), theme.TEXT, theme.BG))
		parts.append('<widget name="text" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="%s" backgroundColor="%s" transparent="1" />' % (
			v(x), v(96), v(w), v(560), v(24), theme.TEXT, theme.BG))
		parts.append('<widget name="keys" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="%s" backgroundColor="%s" transparent="1" valign="center" />' % (
			v(x), v(666), v(w), v(36), v(20), theme.SOFT, theme.BG))
		parts.append("</screen>")
		self.skin = "\n".join(parts)
		Screen.__init__(self, session)
		HelpableScreen.__init__(self)
		from Components.Language import language
		lang = (language.getLanguage() or "en")[:2]
		self["title"] = Label(_("Rules: %s") % registry.gameName(game))
		self["text"] = ScrollLabel(text(game, lang, helpLines))
		self["keys"] = Label(_("UP / DOWN: scroll    OK / EXIT / INFO: back"))
		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.close, _("Back to the game")),
			"cancel": (self.close, _("Back to the game")),
		}, -1)
		self["direction"] = HelpableActionMap(self, "DirectionActions", {
			"up": (self["text"].pageUp, _("Scroll up")),
			"down": (self["text"].pageDown, _("Scroll down")),
			"left": (self["text"].pageUp, _("Scroll up")),
			"right": (self["text"].pageDown, _("Scroll down")),
		}, -1)
		self["info"] = ActionMap(["InfoActions"], {"info": self.close}, -1)

	def toPx(self, value):
		return int(round(value * self.pageScale))
