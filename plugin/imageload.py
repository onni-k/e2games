# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - loading pictures for any screen size from one set of files.
#
# The pictures are made for 1280x720 (hd), 1920x1080 (fhd) and 2560x1440
# (wqhd) skins. Only the wqhd ones need to be installed: a picture that is
# missing from the folder of the current size is taken from the wqhd folder
# and made smaller by Enigma2's own picture loader (once, then kept).
# A picture can still be given its own hd or fhd version where the smaller
# copy should look different: such a file is always used first.
import os
import re
import struct

from enigma import ePicLoad

from Tools.LoadPixmap import LoadPixmap

from .screenscale import screenScale

MASTER = ("wqhd", 2.0)
SIZES = {"hd": 1.0, "fhd": 1.5, "wqhd": 2.0}
_cache = {}                   # path -> pixmap, shared by all screens
_folder = re.compile(r"/images/(hd|fhd|wqhd)/")


def pngSize(path):
	"""Width and height of a PNG file, read from its header."""
	with open(path, "rb") as f:
		head = f.read(24)
	return struct.unpack(">II", head[16:24])


def masterPath(path):
	"""The wqhd file for a picture path of any size, and the size factor to use."""
	m = _folder.search(path)
	if not m:
		return None, 1.0
	return path[:m.start()] + "/images/%s/" % MASTER[0] + path[m.end():], SIZES[m.group(1)] / MASTER[1]


def scaled(path, width, height):
	"""Load a picture made smaller (or larger) to width x height, keeping transparency."""
	loader = ePicLoad()
	para = (width, height, 1, 1, False, 1, "#00000000")
	try:
		loader.setPara(para)
	except TypeError:
		loader.setPara(para[:6])
	if loader.startDecode(path, 0, 0, False) == 0:
		return loader.getData()
	return None


def loadImage(path):
	"""Drop-in for LoadPixmap(): the file itself if it is there, else a resized wqhd copy."""
	pixmap = _cache.get(path)
	if pixmap is not None:
		return pixmap
	if os.path.exists(path):
		pixmap = LoadPixmap(path)
	else:
		master, factor = masterPath(path)
		if not master or not os.path.exists(master):
			print("[E2games] missing picture %s" % path)
			return None
		try:
			w, h = pngSize(master)
			pixmap = scaled(master, max(1, int(round(w * factor))), max(1, int(round(h * factor))))
		except Exception as err:
			print("[E2games] could not resize %s: %s" % (master, err))
			pixmap = None
		if pixmap is None:
			pixmap = LoadPixmap(master)        # better too big than nothing
	_cache[path] = pixmap
	return pixmap


PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))


def imageFolder(sub=""):
	"""Folder of the pictures for the current screen size, always ending in "/".
	(Not resolveFilename(): Enigma2 only adds the final "/" to folders that exist,
	and the hd and fhd folders usually do not.)"""
	path = os.path.join(PLUGIN_DIR, "images", screenScale()[1], sub)
	return path.rstrip("/") + "/"


# ---- pictures named in a skin ----------------------------------------------------
_pixmapAttr = re.compile(r'<(ePixmap|widget)\b([^>]*?)\spixmap="([^"]+)"([^>]*)>')


def prepareSkin(skin):
	"""Skin pictures whose file is not there for this size are loaded in code instead.
	Returns the changed skin and a list of (widget name, picture path)."""
	late = []

	def change(m):
		tag, before, path, after = m.groups()
		if os.path.exists(path):
			return m.group(0)
		attrs = before + after
		if tag == "ePixmap":
			name = "e2img%d" % len(late)
			late.append((name, path))
			return '<widget name="%s"%s>' % (name, attrs)
		name = re.search(r'name="([^"]+)"', attrs).group(1)
		late.append((name, path))
		return "<%s%s>" % (tag, attrs)

	return _pixmapAttr.sub(change, skin), late


class _SkinImages(object):
	"""Sets the pictures of a screen's skin widgets once the screen is laid out."""

	def __init__(self, screen, late):
		self.screen = screen
		self.late = late

	def apply(self):
		for name, path in self.late:
			pixmap = loadImage(path)
			if pixmap is not None and self.screen[name].instance:
				self.screen[name].instance.setPixmap(pixmap)


def attachSkinImages(screen, late):
	"""Call after Screen.__init__: makes the widgets and sets their pictures when shown."""
	from Components.Pixmap import Pixmap
	for name, path in late:
		if name not in screen:
			screen[name] = Pixmap()
	if late:
		# Enigma2 runs anything in onLayoutFinish that is not a bound method with
		# exec(), as code text: so this must be a method, not a plain function
		screen.onLayoutFinish.insert(0, _SkinImages(screen, late).apply)
