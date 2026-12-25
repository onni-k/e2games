#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Runs every check at once: the tests (tools/test_*.py), the names and the
# translations (check_names.py, check_po.py) and every screen in hd, fhd and
# wqhd in every language (tools/preview.py, needs Pillow and resvg_py).  The
# screens are measured with Open Sans, the font of OpenViX (Debian/Ubuntu:
# fonts-open-sans), so that a translation too long for its place shows here.
# Usage: python3 tools/check_all.py [OUTDIR for the pictures]
import glob
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def run(job):
	name, args = job
	start = time.time()
	done = subprocess.run([sys.executable] + args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
	return name, done.returncode, done.stdout.decode("utf-8", "replace"), time.time() - start


def main():
	import re
	out = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
	with open(os.path.join(HERE, "..", "src", "E2games", "registry.py"), encoding="utf-8") as f:
		games = re.findall(r'^\t"(\w+)": \([A-Z]+,', f.read(), re.M)
	jobs = [(os.path.basename(p), [p]) for p in sorted(glob.glob(os.path.join(HERE, "test_*.py")))]
	screens = [p for p in sorted(glob.glob(os.path.join(HERE, "..", "src", "E2games", "*.py"))) if not p.endswith("_engine.py")]
	jobs.append(("check_names.py", [os.path.join(HERE, "check_names.py")] + screens))
	jobs.append(("check_po.py", [os.path.join(HERE, "check_po.py")]))
	locale = os.path.join(HERE, "..", "src", "E2games", "locale")
	languages = ["en"] + sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(locale, "*.po")))
	import e2sim
	if not os.path.exists(e2sim.FONTS[0]):
		print("warning: %s is missing, the screens are measured with another font" % e2sim.FONTS[0])
	for lang in languages:
		for size in ("hd", "fhd", "wqhd"):
			jobs.append(("preview %s %s" % (size, lang), [os.path.join(HERE, "preview.py"), out, size, lang, "menu:shot,right,down,w1,shot,green,shot"] + games))
	slow = ("test_balloon", "test_bubble", "test_four", "test_engine", "test_minigolf", "test_solitaire", "test_chess", "test_screens")
	jobs.sort(key=lambda job: job[0][:-3] not in slow)          # the long ones first: done sooner
	failed = 0
	with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
		for name, code, text, took in pool.map(run, jobs):
			if took > 15:
				print("%s: %d s" % (name, took))
			if code:
				failed += 1
				print("== %s failed\n%s" % (name, text[-1500:].encode("ascii", "replace").decode("ascii")))
	print("%d checks, %d failed; pictures in %s" % (len(jobs), failed, out))
	sys.exit(1 if failed else 0)


if __name__ == "__main__":
	main()
