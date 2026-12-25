#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# What the screens share: pictures in every size, settings files and the
# menu's error message.
import glob
import gzip
import importlib
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2sim


def testStorage(storage, folder):
	path = os.path.join(folder, "x.json")
	assert storage.loadSettings(path) == {}
	storage.saveSettings(path, {"level": 2})
	assert storage.loadSettings(path) == {"level": 2} and os.listdir(folder) == ["x.json"]
	for broken in ("", "{", "5", "[1]", "null"):
		storage.write(path, broken)
		assert storage.loadSettings(path) == {}, broken
		assert storage.readNumber(path, 3) == (5 if broken == "5" else 3), broken
	storage.writeNumber(path, 1200)
	assert storage.readNumber(path) == 1200
	storage.print = lambda *args: None                     # expected here
	storage.writeNumber(os.path.join(folder, "no", "such"), 1)


def testPictures(imageload):
	"""Enigma2 makes the hd and fhd pictures from the wqhd ones.  With an
	aspect ratio it can end a pixel short: every picture must cover the size
	asked for."""
	asked = []

	class Loader:
		def setPara(self, para):
			asked.append(para)

		def startDecode(self, *args):
			return 1

	real, imageload.ePicLoad = imageload.ePicLoad, Loader
	folder = os.path.join(imageload.PLUGIN_DIR, "images", "wqhd")
	count = 0
	for where, dirs, files in os.walk(folder):
		for name in files:
			path = os.path.join(where, name)
			w, h = imageload.pngSize(path)
			sizes = [(max(1, int(round(w * f))), max(1, int(round(h * f)))) for f in (0.5, 0.75)]
			if w == h:                               # shown in any size: menu icons, Memory, Sokoban
				sizes += [(n, n) for n in range(16, 321)]
			if name == "select.png":                 # the menu's frame is made as wide and high as a tile
				sizes += [(186, 166), (279, 249), (372, 332)]
			for size in sizes:
				imageload.scaled(path, *size)
				assert e2sim.fitted(w, h, *asked.pop()[:4]) == size, (path, size)
			count += 1
	imageload.ePicLoad = real
	assert count, folder


def testNotKept(imageload):
	"""Enigma2 must not hold the pictures: they would stay in memory after the game."""
	path = imageload.PLUGIN_DIR + "/images/wqhd/wanderers/level0.png"
	asked = []
	picture = e2sim.LoadPixmap(path, cached=False)
	real, imageload.LoadPixmap = imageload.LoadPixmap, lambda path, **kwargs: asked.append(kwargs) or picture
	assert imageload.loadImage(path) is picture and asked == [{"cached": False}], asked
	imageload.LoadPixmap = real
	imageload.release()
	skin, late = imageload.prepareSkin('<screen><ePixmap pixmap="%s" position="0,0" size="9,9" /></screen>' % path)
	assert "pixmap=" not in skin and late == [("e2img0", path)], (skin, late)


def testDrawings(imageload):
	"""Every picture in the SVG files can be drawn in every size, and nothing in
	them is there for nothing."""
	shared = tempfile.tempdir
	tempfile.tempdir = tempfile.mkdtemp()          # a folder of its own: check_all draws screens at the same time
	before = set(glob.glob(os.path.join(tempfile.gettempdir(), "*.svg")))
	for path in glob.glob(os.path.join(imageload.PLUGIN_DIR, "images", "*.svgz")):
		game = os.path.basename(path)[:-5]
		with gzip.open(path, "rt", encoding="utf-8") as f:
			lines = f.read().splitlines()
		things = dict(imageload.drawings(game))
		assert len(things) == len(lines) - 4, (game, len(things), len(lines))       # <svg>, <defs>, </defs>, </svg>
		used = "".join(shapes for _w, _h, shapes in things.values())
		for name, (w, h, _shapes) in things.items():
			if not w:
				assert 'href="#%s"' % name in used, (game, name)
				continue
			for size, factor in imageload.SIZES.items():
				pixmap = imageload.loadImage("%s/images/%s/%s%s.png" % (imageload.PLUGIN_DIR, size, "" if game == "pinball" else game + "/", name))
				assert pixmap.image.size == (int(round(float(w) * factor)), int(round(float(h) * factor))), (game, name, size, pixmap.image.size)
				assert pixmap.image.getbbox(), (game, name, size)
			assert not os.path.exists("%s/images/wqhd/%s/%s.png" % (imageload.PLUGIN_DIR, game, name)), (game, name)
		assert imageload.drawn("%s/images/hd/%s/no such picture.png" % (imageload.PLUGIN_DIR, game)) is None
	imageload.release()
	left = set(glob.glob(os.path.join(tempfile.gettempdir(), "*.svg"))) - before
	assert not left, left
	os.rmdir(tempfile.gettempdir())
	tempfile.tempdir = shared


def testLimit(imageload):
	"""A game keeps no more than LIMIT bytes of pictures: those unused for the longest
	time go, never the menu's and never the one that was just loaded."""
	class Picture:
		def __init__(self, w, h):
			self.size = lambda: e2sim.eSize(w, h)

	real, imageload.scaled = imageload.scaled, lambda path, w, h: Picture(w, h)
	imageload.release(True)
	menu = imageload.loadScaled("menu", 100, 100, True)
	boards = [imageload.loadScaled("board%d" % i, 1800, 1280) for i in range(3)]      # 9.2 MB each
	assert imageload.loadScaled("board0", 1800, 1280) is boards[0]                    # used again
	imageload.loadScaled("board3", 1800, 1280)
	keys = [key[0] for key in imageload._cache]
	assert keys == ["menu", "board2", "board0", "board3"], keys
	assert imageload.loadScaled("board1", 1800, 1280) is not boards[1]
	imageload.loadScaled("huge", 3000, 3000)                                          # more than the limit
	keys = [key[0] for key in imageload._cache]
	assert keys == ["menu", "huge"], keys
	imageload.release()
	assert imageload.loadScaled("menu", 100, 100, True) is menu and len(imageload._cache) == 1
	imageload.release(True)
	assert not imageload._cache
	imageload.scaled = real


def testOpenedAgain(imageload):
	"""A game that opens again at once (a new layout) keeps its pictures; after
	any other game they are gone a moment later."""
	class Closing:
		def __init__(self):
			self.onLayoutFinish, self.onClose = [], []

	imageload.release(True)
	path = imageload.PLUGIN_DIR + "/images/hd/dots/%s.png" % sorted(n for n, v in imageload.drawings("dots").items() if v[0])[0]
	screen = Closing()
	imageload.attachSkinImages(screen, [])
	first = imageload.loadImage(path)
	for func in list(screen.onClose):
		func()
	assert imageload._releaseTimer.isActive()
	screen = Closing()
	imageload.attachSkinImages(screen, [])
	assert not imageload._releaseTimer.isActive()
	assert imageload.loadImage(path) is first and imageload._drawings
	for func in list(screen.onClose):
		func()
	for func in imageload._releaseTimer.callback:             # the time is up
		func()
	assert not imageload._cache and not imageload._drawings and not imageload._releaseTimer.isActive()


def testErrorMessage(plugin, guard):
	"""The message waits while another screen is open over the menu."""
	session = e2sim.Session()
	plugin.main(session)
	menu = session.top
	guard.lastError = "a test"
	plugin.openGame(session, "slide")
	game = session.top
	menu.showError()
	assert session.top is game and guard.lastError
	game.close()
	e2sim.advance(1)
	assert session.top is not menu and not guard.lastError
	while session.stack:
		session.top.close()


def main():
	e2sim.install("hd", None, "en")
	plugin = importlib.import_module("E2games.plugin")
	testPictures(importlib.import_module("E2games.imageload"))
	testNotKept(importlib.import_module("E2games.imageload"))
	testLimit(importlib.import_module("E2games.imageload"))
	testOpenedAgain(importlib.import_module("E2games.imageload"))
	testDrawings(importlib.import_module("E2games.imageload"))
	with tempfile.TemporaryDirectory() as folder:
		testStorage(importlib.import_module("E2games.storage"), folder)
	folder = tempfile.mkdtemp()
	e2sim.redirect(folder)
	testErrorMessage(plugin, importlib.import_module("E2games.guard"))
	assert "e2games_menu.json" in os.listdir(folder), os.listdir(folder)
	print("screens ok")


if __name__ == "__main__":
	main()
