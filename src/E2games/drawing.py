# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - drawing for all game screens: a widget is only touched when what it
# shows has changed.
#
# The screen has self.drawn = {}, self.imgDir (the folder of its pictures) and
# px(), which turns places on a 1280x720 screen into pixels.
from enigma import ePoint, eSize

from .imageload import loadImage
from .pace import Pace


class Drawing:
	ORIGIN = (0, 0)               # place() counts from here

	def runTimer(self, timer, ms):
		"""Starts the timer that moves and draws the game, every `ms` milliseconds or
		as fast as the receiver shows the pictures."""
		if self.paced not in timer.callback:
			timer.callback.append(self.paced)            # after the game's own step
		self.pace, self.paceTimer = Pace(ms), timer
		timer.start(int(self.pace.ms), False)

	def paced(self):
		pace = self.__dict__.get("pace")                 # nothing is left of a closed screen
		if pace and self.paceTimer.isActive() and pace.measure():
			self.paceTimer.start(int(pace.ms), False)

	def pic(self, name):
		return loadImage(self.imgDir + name + ".png")

	def sizeOf(self, key):
		"""(width, height) for pictures that need another size of the widget."""
		return

	def place(self, name, key, x=None, y=None, size=None):
		"""Show picture `key` in a widget (None hides it), moved to x, y."""
		pos = None if x is None else (self.px(self.ORIGIN[0] + x), self.px(self.ORIGIN[1] + y))
		# a hidden widget has no place: it must be moved again when it is shown
		state = (key, pos if key is not None else None)
		old = self.drawn.get(name)
		if old == state:
			return
		self.drawn[name] = state
		widget = self[name]
		if key is None:
			widget.hide()
			return
		oldKey, oldPos = old or (None, None)
		if pos is not None and pos != oldPos:
			widget.instance.move(ePoint(*pos))
		if key != oldKey:
			size = size or self.sizeOf(key)
			if size is not None and self.drawn.get("size_" + name) != size:
				self.drawn["size_" + name] = size
				widget.instance.resize(eSize(self.px(size[0]), self.px(size[1])))
			widget.instance.setPixmap(self.pic(key))
		if oldKey is None:
			widget.show()

	def setText(self, name, text):
		if self.drawn.get(name) != text:
			self.drawn[name] = text
			self[name].setText(text)

	def setShown(self, name, on):
		if self.drawn.get("vis_" + name) != on:
			self.drawn["vis_" + name] = on
			if on:
				self[name].show()
			else:
				self[name].hide()

	def moveLabel(self, name, x, y):
		pos = (self.px(x), self.px(y))
		if self.drawn.get(name + "@") != pos:
			self.drawn[name + "@"] = pos
			self[name].instance.move(ePoint(*pos))
