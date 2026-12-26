#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Tests the QR code maker (qr.py) against the qrcode package of PyPI, when it is
# installed (pip install qrcode): the same modules for every version and mask.
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import qr  # noqa: E402

# Reed-Solomon of the example in ISO/IEC 18004 (version 1-M, "01234567")
data = [0x10, 0x20, 0x0C, 0x56, 0x61, 0x80, 0xEC, 0x11, 0xEC, 0x11, 0xEC, 0x11, 0xEC, 0x11, 0xEC, 0x11]
assert qr.errorCorrection(data, 10) == [0xA5, 0x24, 0xD4, 0xC1, 0xED, 0x36, 0xC7, 0x87, 0x2C, 0x55]
assert qr.formatBits(0) == 0b101010000010010                     # M, mask 0

texts = ["http://192.168.1.20/e2games", "http://10.0.0.5:8088/e2games", "x", "A" * 40,
	"http://192.168.100.200:8088/e2games?code=1234", "http://[fd00:1234:5678::1]:8088/e2games" + "/" * 30]
for text in texts:
	m = qr.make(text)
	assert len(m) == 17 + 4 * next(v for v in sorted(qr.VERSIONS) if qr.VERSIONS[v][0] * 8 >= 12 + 8 * len(text))
try:
	qr.make("y" * 200)
	raise AssertionError("too long")
except ValueError:
	pass
assert qr.svg("x").startswith("<svg") and "M3 3h1v1h-1z" in qr.svg("x")

try:
	import qrcode
	from qrcode.util import QRData, MODE_8BIT_BYTE
except ImportError:
	print("qr ok (the qrcode package is not installed: not compared)")
	sys.exit(0)
compared = 0
for text in texts:
	version = next(v for v in sorted(qr.VERSIONS) if qr.VERSIONS[v][0] * 8 >= 12 + 8 * len(text))
	matrix = qr.Matrix(version)
	matrix.place(qr.codewords(text, version))
	for mask in range(8):
		code = qrcode.QRCode(version=version, error_correction=qrcode.constants.ERROR_CORRECT_M, mask_pattern=mask, border=0)
		code.add_data(QRData(text.encode("utf-8"), mode=MODE_8BIT_BYTE))
		code.make(fit=False)
		matrix.format(mask)
		mine = matrix.masked(mask)
		theirs = [[bool(v) for v in row] for row in code.modules]
		assert mine == theirs, (text, version, mask)
		compared += 1
print("qr ok, %d codes the same as those of the qrcode package" % compared)
