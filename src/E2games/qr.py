# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - a small QR code maker for the address of the phone page (remote.py):
# byte mode, error correction level M, versions 1 to 6 (up to 106 characters),
# the mask with the lowest penalty.  Written after ISO/IEC 18004.
GF_EXP = [0] * 512
GF_LOG = [0] * 256
_x = 1
for _i in range(255):
	GF_EXP[_i] = _x
	GF_LOG[_x] = _i
	_x <<= 1
	if _x & 0x100:
		_x ^= 0x11D
for _i in range(255, 512):
	GF_EXP[_i] = GF_EXP[_i - 255]

# version: (data codewords, error correction codewords per block, blocks), level M
VERSIONS = {1: (16, 10, 1), 2: (28, 16, 1), 3: (44, 26, 1), 4: (64, 18, 2), 5: (86, 24, 2), 6: (108, 16, 4)}
ALIGN = {2: 18, 3: 22, 4: 26, 5: 30, 6: 34}
MASKS = (
	lambda x, y: (x + y) % 2 == 0,
	lambda x, y: y % 2 == 0,
	lambda x, y: x % 3 == 0,
	lambda x, y: (x + y) % 3 == 0,
	lambda x, y: (x // 3 + y // 2) % 2 == 0,
	lambda x, y: x * y % 2 + x * y % 3 == 0,
	lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
	lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0,
)


def gfMul(a, b):
	return 0 if a == 0 or b == 0 else GF_EXP[GF_LOG[a] + GF_LOG[b]]


def generator(n):
	g = [1]
	for i in range(n):
		g = [a ^ gfMul(b, GF_EXP[i]) for a, b in zip(g + [0], [0] + g)]
	return g


def errorCorrection(data, n):
	"""The n Reed-Solomon codewords of data."""
	gen = generator(n)
	rest = list(data) + [0] * n
	for i in range(len(data)):
		c = rest[i]
		if c:
			for j in range(1, len(gen)):
				rest[i + j] ^= gfMul(gen[j], c)
	return rest[len(data):]


def codewords(text, version):
	data, ecc, blocks = VERSIONS[version]
	raw = text.encode("utf-8")
	bits = [0, 1, 0, 0] + [(len(raw) >> i) & 1 for i in range(7, -1, -1)]
	for byte in raw:
		bits += [(byte >> i) & 1 for i in range(7, -1, -1)]
	bits += [0] * min(4, data * 8 - len(bits))
	bits += [0] * (-len(bits) % 8)
	out = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
	pad = 0
	while len(out) < data:
		out.append((0xEC, 0x11)[pad % 2])
		pad += 1
	size = data // blocks
	parts = [out[i * size:(i + 1) * size] for i in range(blocks)]
	checks = [errorCorrection(part, ecc) for part in parts]
	return [part[i] for i in range(size) for part in parts] + [c[i] for i in range(ecc) for c in checks]


def formatBits(mask):
	data = mask                    # level M is 00
	rest = data
	for _i in range(10):
		rest = (rest << 1) ^ ((rest >> 9) * 0x537)
	return (data << 10 | rest) ^ 0x5412


class Matrix:
	def __init__(self, version):
		self.version = version
		self.size = 17 + 4 * version
		self.dark = [[False] * self.size for _i in range(self.size)]
		self.fixed = [[False] * self.size for _i in range(self.size)]
		self.patterns()

	def set(self, x, y, dark):
		self.dark[y][x] = dark
		self.fixed[y][x] = True

	def patterns(self):
		n = self.size
		for i in range(n):
			self.set(6, i, i % 2 == 0)
			self.set(i, 6, i % 2 == 0)
		for cx, cy in ((3, 3), (n - 4, 3), (3, n - 4)):
			for dy in range(-4, 5):
				for dx in range(-4, 5):
					x, y = cx + dx, cy + dy
					if 0 <= x < n and 0 <= y < n:
						d = max(abs(dx), abs(dy))
						self.set(x, y, d not in (2, 4))
		if self.version in ALIGN:
			c = ALIGN[self.version]
			for dy in range(-2, 3):
				for dx in range(-2, 3):
					self.set(c + dx, c + dy, max(abs(dx), abs(dy)) != 1)
		self.format(0)                 # reserves the places; drawn again with the mask

	def format(self, mask):
		n = self.size
		bits = formatBits(mask)

		def bit(i):
			return (bits >> i) & 1 == 1
		for i in range(6):
			self.set(8, i, bit(i))
		self.set(8, 7, bit(6))
		self.set(8, 8, bit(7))
		self.set(7, 8, bit(8))
		for i in range(9, 15):
			self.set(14 - i, 8, bit(i))
		for i in range(8):
			self.set(n - 1 - i, 8, bit(i))
		for i in range(8, 15):
			self.set(8, n - 15 + i, bit(i))
		self.set(8, n - 8, True)

	def place(self, words):
		n = self.size
		i, total = 0, len(words) * 8
		right = n - 1
		while right >= 1:
			if right == 6:
				right = 5
			for vert in range(n):
				for j in range(2):
					x = right - j
					upward = (right + 1) & 2 == 0
					y = n - 1 - vert if upward else vert
					if not self.fixed[y][x] and i < total:
						self.dark[y][x] = (words[i >> 3] >> (7 - (i & 7))) & 1 == 1
						i += 1
			right -= 2

	def masked(self, mask):
		test = MASKS[mask]
		out = [row[:] for row in self.dark]
		for y in range(self.size):
			for x in range(self.size):
				if not self.fixed[y][x] and test(x, y):
					out[y][x] = not out[y][x]
		return out


def penalty(m):
	n = len(m)
	score = 0
	for lines in (m, [list(col) for col in zip(*m)]):
		for line in lines:
			run, last = 0, None
			for v in line:
				if v == last:
					run += 1
				else:
					if run >= 5:
						score += run - 2
					run, last = 1, v
			if run >= 5:
				score += run - 2
			text = "".join("1" if v else "0" for v in line)
			score += 40 * (text.count("10111010000") + text.count("00001011101"))
	for y in range(n - 1):
		for x in range(n - 1):
			if m[y][x] == m[y][x + 1] == m[y + 1][x] == m[y + 1][x + 1]:
				score += 3
	dark = sum(map(sum, m))
	score += 10 * (abs(dark * 20 - n * n * 10) // (n * n))
	return score


def make(text):
	"""The modules of a QR code for text: a list of rows of True (dark) and False."""
	length = len(text.encode("utf-8"))
	version = next((v for v in sorted(VERSIONS) if VERSIONS[v][0] * 8 >= 12 + 8 * length), None)
	if version is None:
		raise ValueError("too long for a QR code here: %d bytes" % length)
	matrix = Matrix(version)
	matrix.place(codewords(text, version))
	best = None
	for mask in range(8):
		matrix.format(mask)
		modules = matrix.masked(mask)
		score = penalty(modules)
		if best is None or score < best[0]:
			best = (score, mask)
	matrix.format(best[1])
	return matrix.masked(best[1])


def svg(text, border=3):
	"""The QR code as an SVG document of one path (dark squares on white)."""
	modules = make(text)
	n = len(modules) + 2 * border
	d = "".join("M%d %dh1v1h-1z" % (x + border, y + border) for y, row in enumerate(modules) for x, v in enumerate(row) if v)
	return '<svg width="%d" height="%d"><rect width="%d" height="%d" fill="#ffffff"/><path d="%s" fill="#000000"/></svg>' % (n, n, n, n, d)
