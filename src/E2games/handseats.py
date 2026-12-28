# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - the seats of the card games with hidden hands (Ristiseiska, Musta
# Maija): seat 1 is the remote control or a phone, the others the computer or
# phones.  When phones play, the hand of the remote control is only shown on
# its own turn, and not at all when a phone has seat 1.
from . import _
from .seats import COMPUTER, PHONE, REMOTE, Plan, Seats


class HandSeats(Seats):
	LOW, HIGH, USUAL = 3, 5, 4

	def seatPlan(self):
		return Plan(self.LOW, self.HIGH, [REMOTE] + [COMPUTER] * (self.USUAL - 1), kinds=(COMPUTER,), first=(REMOTE,))

	def seatOptions(self):
		return self.options()

	def phone(self, p):
		return bool(self.table) and self.table.seated(p)

	def computer(self, p):
		return self.seatKind(p) == COMPUTER

	def tv(self, p):
		"""The remote control plays on this seat."""
		return p == 0 and not self.phone(0)

	def phonesPlaying(self):
		return any(self.phone(p) for p in range(self.game.players))

	def handHidden(self, mine):
		"""The hand of seat 1 is not shown: a phone has the seat, or phones play and it is not its turn."""
		return self.phone(0) or (self.phonesPlaying() and not mine)

	def playerName(self, p):
		if self.phone(p):
			return self.table.names[p]
		if p == 0:
			return _("You")
		return _("Computer %d") % p

	def phoneSeats(self):
		"""Seats a phone may take during the game: its own, and those of the computer."""
		kinds = self.seats()
		return [p for p in range(len(kinds)) if kinds[p] == PHONE or (p and kinds[p] == COMPUTER)]

	def phoneJoined(self, seat, name):
		self.goOn()
		self.draw()
		self.watchPhones()
