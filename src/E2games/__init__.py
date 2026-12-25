# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - translations follow the receiver's system language automatically.
# PYTHON IMPORTS
from gettext import bindtextdomain, dgettext, gettext, translation
from os.path import join

# ENIGMA IMPORTS
from Components.Language import language
from Tools.Directories import resolveFilename, SCOPE_PLUGINS

PluginLanguageDomain = "E2games"
PLUGINPATH = resolveFilename(SCOPE_PLUGINS, f"Extensions/{PluginLanguageDomain}/")

# Every gettext call looks for the .mo files on disk again (several file
# checks each time), and the games ask for texts on every frame, which makes
# slower receivers stutter.  So every text is looked up once per language.
_cache = {}


def localeInit():
	_cache.clear()
	bindtextdomain(PluginLanguageDomain, join(PLUGINPATH, "locale"))


def pluginCatalog():
	# The plugin's own catalogue for the current language ({} without one); gettext caches the file.
	try:
		return getattr(translation(PluginLanguageDomain, join(PLUGINPATH, "locale"), fallback=True), "_catalog", {})
	except Exception:                 # a damaged file
		return {}


def _(txt):
	try:
		return _cache[txt]
	except KeyError:
		pass
	t = dgettext(PluginLanguageDomain, txt)
	if t == txt and txt not in pluginCatalog():
		# Only strings the plugin does not translate fall back to enigma2's catalogue: a translation
		# equal to the English text (German "Action") must not become enigma2's own one ("Aktion").
		t = gettext(txt)
	_cache[txt] = t
	return t


localeInit()
language.addCallback(localeInit)

__version__ = "0.9.001"
