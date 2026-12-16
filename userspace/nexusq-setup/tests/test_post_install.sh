#!/usr/bin/env bash
# The desktop icon the install scripts place in an existing home
# (nexusq-setup.post-install, also the .post-upgrade). Runs on the host under
# NQ_ROOT, a throwaway tree: the script never touches a real /home.
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
SCRIPT="$HERE/../nexusq-setup.post-install"
PASS=0
FAIL=0
check() { # check <name> <command...>
	local name=$1
	shift
	if "$@"; then
		PASS=$((PASS + 1))
		printf '  \033[32mPASS\033[0m  %s\n' "$name"
	else
		FAIL=$((FAIL + 1))
		printf '  \033[31mFAIL\033[0m  %s\n' "$name"
	fi
}

# The script runs on the device's busybox, whose `stat -c` BSD stat (macOS)
# does not have: it then placed nothing, and two checks below passed only
# because both sides of a comparison were empty. Give the script, and this
# test, a stat that takes -c: the host's own, else GNU's gstat (Homebrew
# coreutils) through a PATH shim. With neither, fail loudly rather than pass
# hollow.
if ! stat -c %u / >/dev/null 2>&1; then
	gstat=$(command -v gstat) || {
		echo "test_post_install: needs a stat that takes -c (macOS: brew install coreutils)" >&2
		exit 1
	}
	SHIM=$(mktemp -d)
	trap 'rm -rf "$SHIM"' EXIT
	ln -s "$gstat" "$SHIM/stat"
	PATH="$SHIM:$PATH"
fi

fresh_root() {
	R=$(mktemp -d)
	mkdir -p "$R/usr/share/applications"
	echo "[Desktop Entry]" >"$R/usr/share/applications/nexusq-setup.desktop"
}
run() { NQ_ROOT=$R sh "$SCRIPT" 2>/dev/null; }

# an image build: no home yet (/etc/skel carries the icon for it)
fresh_root
run
check "image build: no home, nothing placed, no marker" test ! -e "$R/var/lib/nexusq-setup/desktop-icon-placed"
rm -rf "$R"

# an OTA onto a Q whose user has a home
fresh_root
mkdir -p "$R/home/user"
run
check "existing home: the icon is placed" test -f "$R/home/user/Desktop/nexusq-setup.desktop"
check "existing home: executable" test -x "$R/home/user/Desktop/nexusq-setup.desktop"
check "existing home: owned like the home" test "$(stat -c %u "$R/home/user/Desktop/nexusq-setup.desktop")" = "$(stat -c %u "$R/home/user")"
rm "$R/home/user/Desktop/nexusq-setup.desktop"
run
check "upgrade after the user deleted it: not handed back" test ! -e "$R/home/user/Desktop/nexusq-setup.desktop"
rm -rf "$R"

# an icon the user already has (edited) is kept
fresh_root
mkdir -p "$R/home/user/Desktop"
echo "mine" >"$R/home/user/Desktop/nexusq-setup.desktop"
run
check "an existing icon is not overwritten" grep -q mine "$R/home/user/Desktop/nexusq-setup.desktop"
rm -rf "$R"

# a Desktop that is a symlink: root must not write through it
fresh_root
mkdir -p "$R/home/user" "$R/etc"
ln -s "$R/etc" "$R/home/user/Desktop"
run
check "a symlinked Desktop is never written through" test ! -e "$R/etc/nexusq-setup.desktop"
rm -rf "$R"

echo "  $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
