#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Builds the installable package dist/enigma2-plugin-extensions-e2games_<version>_all.ipk
# (needs msgfmt).  Usage: python3 tools/build_ipk.py [version]   "version" only prints it
import glob
import io
import os
import re
import subprocess
import sys
import tarfile
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PLUGIN = os.path.join(ROOT, "src", "E2games")
DEST = "usr/lib/enigma2/python/Plugins/Extensions/E2games"
NAME = "enigma2-plugin-extensions-e2games"
FILES = ("*.py", "*.png", "*.txt", "*.dat", "images/*.svgz", "images/wqhd/*/*.png")       # as in src/setup.py

CONTROL = """Package: %s
Version: %s
Section: extra
Priority: optional
Architecture: all
Maintainer: E2games
License: GPL-3.0-or-later
Homepage: https://github.com/onni-k/e2games
Depends: enigma2
Description: E2games - a collection of games for the remote control
"""
POSTRM = "#!/bin/sh\n[ \"$1\" = upgrade ] || rm -rf /%s\nexit 0\n" % DEST


def version():
	with open(os.path.join(PLUGIN, "__init__.py"), encoding="utf-8") as f:
		return re.search(r'__version__ = "([^"]+)"', f.read()).group(1)


def contents():
	"""{path in the package: bytes} of the plugin."""
	found = {}
	for pattern in FILES:
		for path in glob.glob(os.path.join(PLUGIN, pattern)):
			with open(path, "rb") as f:
				found["%s/%s" % (DEST, os.path.relpath(path, PLUGIN).replace(os.sep, "/"))] = f.read()
	with tempfile.TemporaryDirectory() as folder:
		for po in glob.glob(os.path.join(PLUGIN, "locale", "*.po")):
			mo = os.path.join(folder, "E2games.mo")
			subprocess.run(["msgfmt", "-o", mo, po], check=True)
			with open(mo, "rb") as f:
				found["%s/locale/%s/LC_MESSAGES/E2games.mo" % (DEST, os.path.basename(po)[:-3])] = f.read()
	return found


def tar(files):
	"""A .tar.gz with the folders of the files, all owned by root."""
	out = io.BytesIO()
	folders = set()
	for path in files:
		parts = path.split("/")[:-1]
		folders.update("/".join(parts[:i + 1]) for i in range(len(parts)))
	with tarfile.open(fileobj=out, mode="w:gz", format=tarfile.GNU_FORMAT) as archive:
		for path in sorted(folders | set(files)):
			info = tarfile.TarInfo("./" + path)
			if path in folders:
				info.type, info.mode = tarfile.DIRTYPE, 0o755
				archive.addfile(info)
				continue
			info.size, info.mode = len(files[path]), 0o755 if path == "postrm" else 0o644
			archive.addfile(info, io.BytesIO(files[path]))
	return out.getvalue()


def ar(members):
	out = b"!<arch>\n"
	for name, data in members:
		out += ("%-16s%-12d%-6d%-6d%-8s%-10d`\n" % (name, 0, 0, 0, "100644", len(data))).encode("ascii")
		out += data + b"\n" * (len(data) % 2)
	return out


def main():
	number = version()
	if sys.argv[1:] == ["version"]:
		print(number)
		return
	control = {"control": (CONTROL % (NAME, number)).encode("utf-8"), "postrm": POSTRM.encode("utf-8")}
	files = contents()
	target = os.path.join(ROOT, "dist", "%s_%s_all.ipk" % (NAME, number))
	os.makedirs(os.path.dirname(target), exist_ok=True)
	with open(target, "wb") as f:
		f.write(ar((("debian-binary", b"2.0\n"), ("control.tar.gz", tar(control)), ("data.tar.gz", tar(files)))))
	print("built %s, %d files, %d KB" % (os.path.basename(target), len(files), os.path.getsize(target) // 1024))


if __name__ == "__main__":
	main()
