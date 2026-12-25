#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Writes the text of a GitHub release: the package with its number of
# downloads, how to install it, this version's part of CHANGELOG.md and the
# commits since the last release.  Runs before the new tag is made, in a
# checkout with the whole history.
# Usage: python3 tools/release_notes.py OWNER/REPOSITORY PACKAGE.ipk > notes.md
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_ipk import ROOT, version

MAX_COMMITS = 100

PRE = """**Pre-release for testing.** The version for everyone comes as %(final)s when it is tested.

**Please tell us how it works:** your receiver, image (OpenViX, openATV, ...) and skin size (HD, FHD, WQHD), and what
went well or wrong, in an [issue](https://github.com/%(repo)s/issues/new?title=%(tag)s%%3A%%20). For a game that closes
with an error, the lines of `/tmp/enigma2_crash_*.log` or of the debug log help most.

"""
# commits of the buildbot and of merges tell nothing new
SKIP = re.compile(r"^(PEP8|PO/POT update|chmod files|dos2unix files|Merge (branch|pull request|remote-tracking) .*)$")

TEXT = """![Downloads](https://img.shields.io/github/downloads/{repo}/{tag}/total?label=Downloads&color=blue)

One package for all receivers (ARM, AArch64 and MIPS) with a Python 3 image.

| Package | Size | Downloads |
| --- | --- | --- |
| [`{ipk}`]({url}) | {size:.1f} MB | ![Downloads](https://img.shields.io/github/downloads/{repo}/{tag}/{ipk}?label=&color=blue) |

## Install

On the receiver, then restart the GUI:

```
wget -O /tmp/{ipk} {url}
opkg install /tmp/{ipk}
```

`SHA256SUMS` has the checksum of the package. High scores and settings stay when a new version is
installed; a game in progress starts again if its rules have changed.

## What is new

{news}

## {title}

{commits}
"""


def git(*args):
	return subprocess.run(("git", "-C", ROOT) + args, capture_output=True, encoding="utf-8", errors="replace", check=False).stdout.strip()


def news(number):
	"""This version's part of CHANGELOG.md."""
	with open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8") as f:
		found = re.search(r"^## %s\s*\n(.*?)(?=^## |\Z)" % re.escape(number), f.read(), re.M | re.S)
	return found.group(1).strip() if found else "See the commits below."


def commits(repo, tag):
	"""(title, list) of the commits since the last release."""
	last = git("describe", "--tags", "--abbrev=0", "--match", "v*", "--exclude", tag, "--exclude", "v*-pre*")
	lines = [line for line in git("log", "--no-merges", "--format=%s%x09%h", last + "..HEAD" if last else "HEAD").splitlines()
		if not SKIP.match(line.split("\t")[0])]
	out = ["- %s (%s)" % tuple(line.rsplit("\t", 1)) for line in lines[:MAX_COMMITS]]
	if len(lines) > MAX_COMMITS:
		out.append("- and %d more" % (len(lines) - MAX_COMMITS))
	if last:
		out.append("\nAll changes: https://github.com/%s/compare/%s...%s" % (repo, last, tag))
	return "Commits since %s" % last if last else "Commits", "\n".join(out)


def main():
	repo, path = sys.argv[1:3]
	number, ipk = version(), os.path.basename(path)
	tag = sys.argv[3] if len(sys.argv) > 3 else "v" + number            # a pre-release: v<version>-pre<n>
	title, done = commits(repo, tag)
	text = TEXT.format(repo=repo, tag=tag, ipk=ipk, size=os.path.getsize(path) / 1e6, news=news(number), title=title, commits=done,
		url="https://github.com/%s/releases/download/%s/%s" % (repo, tag, ipk))
	if tag != "v" + number:
		text = (PRE % {"final": "v" + number, "repo": repo, "tag": tag}) + text
	sys.stdout.buffer.write(text.encode("utf-8"))


if __name__ == "__main__":
	main()
