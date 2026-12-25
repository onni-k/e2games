# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - what happens while an arrow key is held down.
# Pure Python, no Enigma2 imports.
#
# A remote control reports even the shortest press as a key held for about
# 0.2 seconds (measured on a receiver: 0.19 to 0.24).  So a bat sets off at
# once, slowly enough to be placed by short presses, and gets fast when the
# key stays down.
FLAT = 0.2                    # seconds at the slow speed
RISE = 0.15                   # and from there to the fast one

# For games that move cell by cell: a key that is down for longer than HELD is
# held on purpose.  The remote's own repeat messages only start after 0.62 to
# 0.69 seconds, so do not wait for them, and do not take a key for released
# before they can have come (LOST_KEY: its release message got lost).
HELD = 0.35
LOST_KEY = 0.9
SWEEP = 1.5                   # aiming: seconds from the slow to the fast speed


def glide(held, way, dt, slow, fast, flat=FLAT):
	"""held: seconds the key has been down so far, below 0 for the way back;
	way: -1, 0 or 1.  Returns the new `held` and how far to move."""
	if not way:
		return 0.0, 0.0
	if held * way < 0:
		held = 0.0
	rise = max(0.0, min(1.0, (abs(held) - flat) / RISE))
	return held + way * dt, way * (slow + (fast - slow) * rise) * dt


def sweep(seconds, slow, fast):
	"""The speed for aiming, `seconds` after the key counts as held: stays slow
	for some time, for small corrections, and needs SWEEP seconds to the fast one."""
	return slow + (fast - slow) * min(1.0, seconds / SWEEP) ** 2
