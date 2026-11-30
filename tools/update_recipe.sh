#!/bin/sh
# Points the bitbake recipe at a release: SRCREV = the release tag's commit,
# PV = the version.  Usage: tools/update_recipe.sh VERSION COMMIT
# Prints "changed" or "unchanged".
set -e
cd "$(dirname "$0")/.."
VERSION="$1"
COMMIT="$2"
RECIPE=bitbake/enigma2-plugin-extensions-e2games.bb
case "$VERSION" in *[!0-9.]*|"") echo "bad version: $VERSION" >&2; exit 1 ;; esac
case "$COMMIT" in *[!0-9a-f]*|"") echo "bad commit: $COMMIT" >&2; exit 1 ;; esac
[ ${#COMMIT} -eq 40 ] || { echo "commit must be a full 40 character hash" >&2; exit 1; }
before=$(cat "$RECIPE")
sed -i \
	-e "s/^SRCREV = \".*\"/SRCREV = \"$COMMIT\"/" \
	-e "s/^PV = \".*\"/PV = \"$VERSION+git\"/" \
	-e "s/^# Pinned to a release tag commit (v[0-9.]*)/# Pinned to a release tag commit (v$VERSION)/" \
	"$RECIPE"
grep -q "^SRCREV = \"$COMMIT\"$" "$RECIPE" && grep -q "^PV = \"$VERSION+git\"$" "$RECIPE" || { echo "recipe lines not found" >&2; exit 1; }
if [ "$before" = "$(cat "$RECIPE")" ]; then echo unchanged; else echo changed; fi
