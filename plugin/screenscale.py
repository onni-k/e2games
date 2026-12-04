# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - one place that picks the screen size: every screen is designed for
# 1280x720 and scaled up for FHD (1920x1080) and WQHD (2560x1440) skins, with
# graphics made for each size.
from enigma import getDesktop


def screenScale():
	"""(scale factor, image folder) for the current skin."""
	width = getDesktop(0).size().width()
	if width >= 2560:
		return 2.0, "wqhd"
	if width >= 1920:
		return 1.5, "fhd"
	return 1.0, "hd"
