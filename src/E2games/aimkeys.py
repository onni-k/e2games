# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - arrow keys for aiming: a short press is one exact step, a key held
# down goes on by itself, slowly at first and then faster and faster.
from time import monotonic

from enigma import eActionMap

from .glide import HELD, LOST_KEY, sweep

ARROWS = {105: (-1, 0), 106: (1, 0), 103: (0, -1), 108: (0, 1)}


class AimKeys:
	"""The screen has arrow(dx, dy, far): far((step, slow, fast)) says how far to go,
	`step` for a short press, `slow` to `fast` per second for a key held down."""
	keysBound = False

	def bindArrows(self):
		self.arrows = {}                                 # key -> [down since, time of its last event]
		eActionMap.getInstance().bindAction("", -0x7FFFFFFF, self.rawKey)
		self.keysBound = True

	def unbindArrows(self):
		if self.keysBound:
			eActionMap.getInstance().unbindAction("", self.rawKey)
			self.keysBound = False

	def rawKey(self, key, flag):
		"""flag: 0 = down, 1 = up, 2 = repeat, 3 = long"""
		if not self.execing or key not in ARROWS:
			return 0
		now = monotonic()
		if flag == 1:
			self.arrows.pop(key, None)
		elif flag and key in self.arrows:
			self.arrows[key][1] = now
		else:
			self.arrows[key] = [now, now]
			if not flag:
				self.arrow(*ARROWS[key], far=lambda speed: speed[0])
		return 1

	def holdArrows(self, dt):
		"""Called in each step of the game."""
		now = monotonic()
		for key, (since, last) in list(self.arrows.items()):
			if now - last > LOST_KEY:
				del self.arrows[key]
			elif now - since > HELD:
				self.arrow(*ARROWS[key], far=lambda speed, t=now - since - HELD: sweep(t, *speed[1:]) * dt)
