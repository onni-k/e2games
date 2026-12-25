#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Builds the plugin the way the OE-Alliance recipe does (setuptools3-openplugins:
# "setup.py build", then "setup.py install --root"), in a copy of src/, and checks
# that it installs the same files as the .ipk of tools/build_ipk.py.  So a change of
# the repository that would break the build of the images shows here first.
# Needs msgfmt (gettext); without it the test is skipped, but not on GitHub.
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_ipk  # noqa: E402

PLUGINS = "usr/lib/enigma2/python/Plugins"


def run(args, cwd):
	done = subprocess.run([sys.executable] + args, cwd=cwd, capture_output=True, text=True, check=False)
	if done.returncode:
		print(done.stdout[-3000:], done.stderr[-3000:])
		raise SystemExit("setup.py %s failed" % args[1])


def main():
	if not shutil.which("msgfmt"):
		if os.environ.get("GITHUB_ACTIONS"):
			raise SystemExit("msgfmt (gettext) is missing")
		print("oe build skipped: no msgfmt")
		return
	work = tempfile.mkdtemp()
	try:
		src = os.path.join(work, "src")
		shutil.copytree(os.path.join(build_ipk.ROOT, "src"), src, ignore=shutil.ignore_patterns(
			"__pycache__", "*.pyc", "build", "*.egg-info", "*.mo", "LC_MESSAGES"))
		shutil.copy(os.path.join(build_ipk.ROOT, "LICENSE.txt"), work)      # LIC_FILES_CHKSUM: file://../LICENSE.txt
		root = os.path.join(work, "image")
		run(["setup.py", "build"], src)
		run(["setup.py", "install", "--root=" + root, "--install-data=/usr/share", "--install-lib=/" + PLUGINS], src)
		# the do_install:append of setuptools3-openplugins
		if any(os.path.isdir(os.path.join(src, "build/lib/Extensions", d, "locale")) for d in os.listdir(os.path.join(src, "build/lib/Extensions"))):
			shutil.copytree(os.path.join(src, "build/lib"), os.path.join(root, PLUGINS), dirs_exist_ok=True)
		got = set()
		for folder, _dirs, files in os.walk(os.path.join(root, PLUGINS)):
			for name in files:
				path = os.path.relpath(os.path.join(folder, name), root)
				if not (".egg-info" in path or name.endswith(".pyc")):
					got.add(path)
		want = {p for p in build_ipk.contents() if p.startswith(PLUGINS)}
		missing, extra = sorted(want - got), sorted(got - want)
		assert not missing, "the image build lacks: %s" % ", ".join(missing[:20])
		assert not extra, "the image build has more: %s" % ", ".join(extra[:20])
		mo = [p for p in got if p.endswith(".mo")]
		assert len(mo) == len([p for p in os.listdir(os.path.join(src, "E2games/locale")) if p.endswith(".po")]), mo
		print("oe build ok: %d files, %d languages" % (len(got), len(mo)))
	finally:
		shutil.rmtree(work, ignore_errors=True)


main()
