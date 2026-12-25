# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - as many pictures a second as the receiver can show.
#
# Enigma2 draws in a thread of its own, from a queue with room for about a
# hundred pictures of a game.  A game that draws faster than the pictures come
# out fills it, and the player sees everything late, up to some seconds.  So
# the timer of the game gets faster until pictures have to wait, and then stays
# a little below that.  The games go by the clock: they do not get slower.
from time import monotonic

START, MOST = 36.0, 80.0      # milliseconds from picture to picture: at first, the longest
UNKNOWN = 33.0                # for an Enigma2 that can not be asked
LATE = 4.0                    # so many milliseconds of waiting are a jam
EVERY, SOON = 0.3, 0.1        # seconds between two looks, after a jam
AGAIN = 20.0                  # seconds until it tries to be faster than at the last jam
_last = [START]               # what the last game has found out


def shown():
	"""Waits until everything drawn so far is on the screen; False if Enigma2 has no
	way to do that.  resumeGraphics() goes through the queue of the drawing thread and
	does nothing else unless the graphics are suspended."""
	try:
		from enigma import gMainDC
		dc = gMainDC.getInstance()
		return not dc.isGraphicsSuspended() and bool(dc.resumeGraphics())
	except Exception:
		return False


class Pace:
	def __init__(self, ms):
		self.least = float(ms)
		self.ms = max(self.least, _last[0])
		self.next = monotonic() + SOON
		self.late = False                                # the last look has found a jam
		self.floor, self.until = 0.0, 0.0                # not faster than this, up to that time

	def measure(self):
		"""Called after each step of the game: True when the time between two has
		changed.  What the step has drawn is not in the queue yet, so there is only
		something to wait for if the pictures before it are late."""
		start = monotonic()
		if start < self.next:
			return False
		before = int(self.ms)
		if shown():
			end = monotonic()
			if (end - start) * 1000.0 > LATE:
				if self.late:                    # once is a big picture, like the one at the start
					self.ms = min(MOST, self.ms * 1.08 + 1)
					self.floor, self.until = self.ms, end + AGAIN
				self.late = True
				self.next = end + SOON
			else:
				least = max(self.least, self.floor if end < self.until else 0.0)
				self.ms = max(least, self.ms * 0.94)
				self.late = False
				self.next = end + EVERY
		else:
			self.ms, self.next = max(self.least, UNKNOWN), start + 3600
		_last[0] = self.ms
		return int(self.ms) != before
