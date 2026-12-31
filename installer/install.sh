#!/bin/sh
# Installs, updates or uninstalls Dr.Thimble (Spine, Thalamus and Colliculus) on macOS (and,
# without a shortcut, on Linux) from the unpacked zip: Spine's wheel next to this script goes into
# its own environment with uv, and a small ~/Applications/DrThimble.app starts Spine's app. The
# wheels of Thalamus and Colliculus next to it go into environments of their own as well, without a
# shortcut. Run it in the Terminal: sh install.sh
set -eu

me="install.sh"
# The build of this zip (its local time, e.g. 26k26p07); build_zip.py fills it in. Dr.Thimble has
# no version of its own: each part has its releases, the zip is one build of all three.
drthimble_build='{build}'
# A missing uv is fetched in this version, so that every first install gets the same uv; an uv
# that is already there is used as it is, if it is new enough (check_uv). install.ps1 names the
# same version.
uv_installer="https://astral.sh/uv/0.14.0/install.sh"
# The oldest uv that works is 0.13.0. One before splits the value of -c at a space, so it cannot
# install from a folder with a space in its name; a much older one knows only pre-releases of
# Python 3.14, with which the install ends well but Thalamus and Colliculus do not run.
uv_min_minor=13
full_name="Dr. Thaddeus C. Thimble's Marvellous Remembering Engine"
app_bundle="$HOME/Applications/DrThimble.app"
# The icon the shortcut gets: day or night, from --icon; empty keeps the one it has (choose_icon).
icon=""

usage() {
    cat <<EOF
Dr.Thimble build $drthimble_build: installs Spine, Thalamus and Colliculus.

usage: sh install.sh [--icon day|night | --uninstall | --help]

Without an argument, installs Spine, Thalamus and Colliculus from the wheels next to this
script, or updates them: quits those that run, installs the wheels with uv (fetching uv first if
it is missing), makes the shortcut ~/Applications/DrThimble.app (macOS; it opens Spine) and
starts Spine once. Thalamus and Colliculus run when they are switched on in Spine's settings, or
by hand with thal app --include <spine.toml> and colli app --include <spine.toml>; after that
(or once the switch has been on), thal app and colli app are enough.

  --icon day|night  the icon of the shortcut (macOS): day is the light icon, night the painted
               logo. An app icon does not change with the system's mode, so pick one; an
               update keeps the one chosen last, without --icon a first install takes day
  --uninstall  quits Spine, Thalamus and Colliculus and removes them and the shortcut
               DrThimble.app; the instance folders with your data and uv itself stay
  --help       shows this text
EOF
}

say() {
    printf '%s: %s\n' "$me" "$*"
}

die() {
    printf '%s: %s\n' "$me" "$*" >&2
    exit 1
}

is_darwin() {
    [ "$(uname -s)" = Darwin ]
}

# The instance folder of the part $1 (spine, thalamus or colliculus): all put it in the same place.
instance_dir() {
    if is_darwin; then
        printf '%s\n' "$HOME/Library/Application Support/$1"
    else
        printf '%s\n' "${XDG_DATA_HOME:-$HOME/.local/share}/$1"
    fi
}

# Sets found (absolute path) and found_version (its release) to the one wheel of the part $1
# (spine, thalamus or colliculus) next to this script (find_wheel sets here), drthimble_$1-*.whl, as its
# project is drthimble-$1: exactly one must lie there, so that an update never installs a stale
# one by accident. Sets found_constraints to $1-constraints.txt next to it: the
# versions the project locked (uv.lock), which build_zip.py exports into the zip; uv installs
# exactly those (-c), so that every install of one zip gets the same packages.
find_one_wheel() {
    count=0
    for candidate in "$here/drthimble_$1"-*-py3-none-any.whl; do
        [ -e "$candidate" ] || continue
        count=$((count + 1))
        found=$candidate
    done
    [ "$count" -eq 1 ] ||
        die "found $count wheels (drthimble_$1-*-py3-none-any.whl) in $here, expected exactly one"
    found_version=${found##*/}
    found_version=${found_version#drthimble_"$1"-}
    found_version=${found_version%-py3-none-any.whl}
    # The release only: the wheel carries the build as a local version (+26k26p07), which the
    # greeting names already.
    found_version=${found_version%%+*}
    found_constraints="$here/$1-constraints.txt"
    [ -f "$found_constraints" ] ||
        die "$1-constraints.txt is missing in $here (extract the whole zip)"
}

# Sets here, wheel, version and constraints: Spine's wheel and its constraints.
find_wheel() {
    # CDPATH= keeps cd from searching CDPATH for a relative folder (and printing where it went).
    here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
    find_one_wheel spine
    wheel=$found
    version=$found_version
    constraints=$found_constraints
}

# Sets thalamus_wheel, thalamus_version and thalamus_constraints: the wheel of Thalamus and its
# constraints, after find_wheel.
find_thalamus_wheel() {
    find_one_wheel thalamus
    thalamus_wheel=$found
    thalamus_version=$found_version
    thalamus_constraints=$found_constraints
}

# On macOS /usr/bin/git is a placeholder until the Command Line Tools are installed: running it
# opens a dialog instead. It counts only when xcode-select knows a developer folder.
need_git() {
    git_path=$(command -v git) || git_path=""
    if [ -n "$git_path" ] && is_darwin && [ "$git_path" = /usr/bin/git ]; then
        xcode-select -p >/dev/null 2>&1 || git_path=""
    fi
    if [ -z "$git_path" ]; then
        if is_darwin; then
            printf '%s: git is missing. Install it with: xcode-select --install\n' "$me" >&2
        else
            printf "%s: git is missing. Install it with the system's package manager, e.g. sudo apt install git\n" "$me" >&2
        fi
        printf '%s: then run this script again.\n' "$me" >&2
        exit 1
    fi
}

# Sets uv to the uv where its official installer puts it, as install.ps1 looks for it:
# $UV_INSTALL_DIR (or its bin), else $XDG_BIN_HOME, else $XDG_DATA_HOME/../bin, else
# ~/.local/bin; older installers used ~/.cargo/bin. Only set variables count. Sets it empty when
# there is none.
find_installed_uv() {
    for dir in ${UV_INSTALL_DIR:+"$UV_INSTALL_DIR" "$UV_INSTALL_DIR/bin"} \
        ${XDG_BIN_HOME:+"$XDG_BIN_HOME"} ${XDG_DATA_HOME:+"$XDG_DATA_HOME/../bin"} \
        "$HOME/.local/bin" "$HOME/.cargo/bin"; do
        if [ -x "$dir/uv" ]; then
            uv="$dir/uv"
            return 0
        fi
    done
    uv=""
}

# Sets uv to the uv on PATH or, failing that, the one find_installed_uv finds; sets it empty
# when there is none.
find_uv() {
    uv=$(command -v uv) || uv=""
    [ -n "$uv" ] || find_installed_uv
}

# Stops when the uv that was found is older than 0.$uv_min_minor.0. A version that cannot be read
# (or numbers the shell cannot compare) does not hold the install up.
check_uv() {
    # The first line like "uv 0.14.0 (Homebrew 2026-12-17 aarch64-apple-darwin)", without the rest.
    uv_version=$("$uv" --version | LC_ALL=C sed -n 's/^uv[^0-9]*\([0-9][0-9]*\.[0-9][^ ]*\).*/\1/p' | head -n 1) ||
        uv_version=""
    uv_minor=${uv_version#*.}
    uv_minor=${uv_minor%%[!0-9]*}
    if [ "${uv_version%%.*}" = 0 ] && [ "$uv_minor" -lt "$uv_min_minor" ] 2>/dev/null; then
        die "your uv is too old: $uv is version $uv_version, and 0.$uv_min_minor.0 or newer is needed. Nothing was changed. Update it with \"$uv\" self update, or with the package manager it came from (e.g. brew upgrade uv), then run this script again"
    fi
}

# Like find_uv, but fetches uv with its official installer when there is none, and checks the
# version of one that is there (check_uv). That installer adds its folder to the shell profiles,
# for later terminals, not to this process: hence the lookup in its folders afterwards.
need_uv() {
    find_uv
    if [ -n "$uv" ]; then
        check_uv
        return 0
    fi
    say "uv is missing; fetching it with its official installer ($uv_installer)"
    # A failed download or install shows in the check below, with a clearer message.
    curl -LsSf "$uv_installer" | sh || true
    find_installed_uv
    [ -n "$uv" ] ||
        die "uv could not be installed. Check the network or ask about a proxy, then run this script again."
}

# Stops a running Spine before anything changes: an update must not swap the files of a running
# app, and a Spine that does not stop leaves everything as it was. rc 2 is spine-app's own
# answer (it did not stop, or the instance could not be read); any other rc means spine-app
# itself did not run, e.g. an installation whose environment is broken.
quit_app() {
    [ -x "$bin/spine-app" ] || return 0
    quit_rc=0
    "$bin/spine-app" --quit || quit_rc=$?
    case $quit_rc in
        0) ;;
        2) die "Spine did not stop, or its instance folder could not be read (spine-app --quit: rc 2); quit it with Quit (Beenden) and run this script again" ;;
        *) die "could not run spine-app --quit (rc $quit_rc). If Spine is not running, remove the broken installation with \"$uv\" tool uninstall drthimble-spine and run this script again" ;;
    esac
}

# Sets colliculus_wheel, colliculus_version and colliculus_constraints, like find_thalamus_wheel.
find_colliculus_wheel() {
    find_one_wheel colliculus
    colliculus_wheel=$found
    colliculus_version=$found_version
    colliculus_constraints=$found_constraints
}

# Stops the running companion app $1 (Thalamus or Colliculus) with its command $2 before its files
# are swapped; an install from before it came along has none. Unlike Spine, one that does not stop
# holds nothing up (its own message says why): it runs on its own, for the agents, and the install
# replaces its files all the same.
quit_companion() {
    [ -x "$bin/$2" ] || return 0
    companion_rc=0
    "$bin/$2" app --quit || companion_rc=$?
    [ "$companion_rc" -eq 0 ] ||
        say "$1 did not stop ($2 app --quit: rc $companion_rc); going on"
}

# Sets icon (day or night) and icon_name, the name of its .icns without .icns: --icon decides;
# without it, an existing bundle keeps its icon (its Info.plist names drthimble-night for the
# night one), else day.
choose_icon() {
    if [ -z "$icon" ]; then
        icon=day
        if grep -q '<string>drthimble-night</string>' "$app_bundle/Contents/Info.plist" 2>/dev/null; then
            icon=night
        fi
    fi
    case $icon in
        night) icon_name=drthimble-night ;;
        *) icon_name=drthimble ;;
    esac
}

# The bundle's program names $bin in double quotes: a folder that holds a quote, $, ` or \
# would break it. The bundle's icon, drthimble.icns or drthimble-night.icns, lies next to this
# script (find_wheel sets here). Both are checked before anything changes.
check_bundle() {
    case "$bin" in
        *[\"\$\`\\]*) die "cannot make the shortcut: the folder $bin holds a quote, \$, \` or \\" ;;
    esac
    choose_icon
    [ -f "$here/$icon_name.icns" ] ||
        die "cannot make the shortcut: $icon_name.icns is missing in $here (extract the whole zip)"
}

# After a failed install of the wheel $1 of the part $2 (spine, thalamus or colliculus): the apps
# have been quit and the parts before it are installed, so it says how to go on.
die_install() {
    die "uv could not install $1; its reason is above. Run this script again once that is solved: it installs all three anew, your data stay. If it keeps failing, remove the installation with \"$uv\" tool uninstall drthimble-$2 and run this script again"
}

install_app() {
    say "installing Spine $version with uv"
    # --force also takes a rebuilt wheel of the version that is already installed. uv uses a
    # Python of its own (only-managed, fetched from GitHub once): otherwise it would take
    # whatever Python it finds first, on a fresh Mac /usr/bin/python3 3.9, which the wheel's
    # requires-python refuses. The variable applies to this one call, not to the app.
    # Everyone gets the one minor version the suite is tested on (uv takes its newest patch):
    # requires-python is only a floor, and a range would let uv pick the newest Python on a
    # fresh machine, for which a dependency may have no wheel yet. -c: the versions Spine locked
    # (see find_one_wheel).
    UV_PYTHON_PREFERENCE=only-managed "$uv" tool install --force --python '3.14' -c "$constraints" "${wheel}[app]" ||
        die_install "$wheel" spine
}

# The companion app $1 (Thalamus or Colliculus), the part $2 (thalamus or colliculus), of the
# version $3 goes into an environment of its own, from the wheel $4, with the same Python as Spine
# and the versions it locked ($5; see install_app).
# No shortcut and no start: it runs when it is switched on in Spine's settings, or by hand
# (<command> app --include <spine.toml> once, then <command> app).
install_companion() {
    say "installing $1 $3 with uv"
    UV_PYTHON_PREFERENCE=only-managed "$uv" tool install --force --python '3.14' -c "$5" "$4" ||
        die_install "$4" "$2"
}

# The program of the bundle, Dr.Thimble's shortcut, starts spine-app in the background and ends
# at once. Were the server itself the bundle's program, LaunchServices would hand a second
# double-click to the running bundle, and a closed tab could not be opened again. LSUIElement
# keeps a short-lived Dock icon away. A program that is a script names no architecture: without
# LSArchitecturePriority, a Mac with Apple Silicon and no Rosetta may ask to install Rosetta
# first. The bundle is made here, so it carries no quarantine flag. Its icon is
# Contents/Resources/$icon_name.icns (CFBundleIconFile, see choose_icon); touching the bundle
# afterwards tells Finder and the Dock to read it again. Finder's Get Info shows the build as the
# version and the full name (CFBundleGetInfoString, NSHumanReadableCopyright).
make_bundle() {
    rm -rf "$app_bundle"
    mkdir -p "$app_bundle/Contents/MacOS" "$app_bundle/Contents/Resources"
    cp "$here/$icon_name.icns" "$app_bundle/Contents/Resources/$icon_name.icns" ||
        die "could not copy $icon_name.icns into $app_bundle"
    # Dr.Thimble cannot be the file name (no dot there), and macOS shows a display name only when
    # it is localized and its unlocalized value equals the file name; en is the fallback for all.
    mkdir -p "$app_bundle/Contents/Resources/en.lproj"
    printf 'CFBundleDisplayName = "Dr.Thimble";\n' >"$app_bundle/Contents/Resources/en.lproj/InfoPlist.strings"
    cat >"$app_bundle/Contents/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>DrThimble</string>
    <key>CFBundleIdentifier</key>
    <string>local.drthimble.app</string>
    <key>CFBundleName</key>
    <string>DrThimble</string>
    <key>CFBundleDisplayName</key>
    <string>DrThimble</string>
    <key>LSHasLocalizedDisplayName</key>
    <true/>
    <key>CFBundleDevelopmentRegion</key>
    <string>en</string>
    <key>CFBundleIconFile</key>
    <string>$icon_name</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleShortVersionString</key>
    <string>$drthimble_build</string>
    <key>CFBundleVersion</key>
    <string>$drthimble_build</string>
    <key>CFBundleGetInfoString</key>
    <string>$full_name, build $drthimble_build</string>
    <key>NSHumanReadableCopyright</key>
    <string>$full_name</string>
    <key>LSUIElement</key>
    <true/>
    <key>LSArchitecturePriority</key>
    <array>
        <string>arm64</string>
        <string>x86_64</string>
    </array>
</dict>
</plist>
EOF
    cat >"$app_bundle/Contents/MacOS/DrThimble" <<EOF
#!/bin/sh
# Made by install.sh. Starts Spine in the background and ends at once, so that every
# double-click reaches spine-app (which opens the running app's tab or starts the app).
"$bin/spine-app" </dev/null >/dev/null 2>&1 &
EOF
    chmod 755 "$app_bundle/Contents/MacOS/DrThimble"
    touch "$app_bundle"
}

# Where the installer that ran last is kept, in Spine's instance: an update from within Spine that
# fails runs it to bring the former version back.
kept_dir() {
    printf '%s\n' "$(instance_dir spine)/updates/installer"
}

# Writes path.txt into the folder $1: the PATH of this run, with uv's folder before it when it is
# not on it. An app started from the shortcut has only the system's short PATH; with it alone, the
# kept installer would miss an uv from Homebrew and fetch a second one.
write_path_file() {
    uv_dir=$(CDPATH= cd -- "$(dirname -- "$uv")" && pwd) || return 1
    case ":$PATH:" in
        *":$uv_dir:"* | *":$uv_dir/:"*) uv_path=$PATH ;;
        *) uv_path=$uv_dir:$PATH ;;
    esac
    printf '%s\n' "$uv_path" >"$1/path.txt.new" && mv -f "$1/path.txt.new" "$1/path.txt"
}

# Copies the files this script installed from to $kept, with build.txt and path.txt: only those by
# name, as the zip may have been unpacked right into Downloads. The copy is made beside the former
# one and takes its place once it is whole. Every step ends it by itself: set -e does not apply in
# a function whose result is asked for.
store_installer() {
    umask 077
    updates=${kept%/*}
    mkdir -p "$updates" && chmod 700 "$updates" || return 1
    # -ef: the same folder, however either path is spelled.
    if [ "$here" -ef "$kept" ]; then
        write_path_file "$kept"
        return
    fi
    # A former run that was cut off between the two moves below left only installer.old.
    if [ ! -e "$kept" ] && [ -e "$kept.old" ]; then
        mv "$kept.old" "$kept" || return 1
    fi
    rm -rf "$kept.new" "$kept.old" && mkdir "$kept.new" || return 1
    for file in "$wheel" "$thalamus_wheel" "$colliculus_wheel" \
        "$constraints" "$thalamus_constraints" "$colliculus_constraints"; do
        cp "$file" "$kept.new/" || return 1
    done
    for name in install.sh install.ps1 install.cmd README.txt drthimble.icns drthimble-night.icns \
        drthimble.ico drthimble-night.ico; do
        [ -f "$here/$name" ] || continue
        cp "$here/$name" "$kept.new/" || return 1
    done
    printf '%s\n' "$drthimble_build" >"$kept.new/build.txt" || return 1
    write_path_file "$kept.new" || return 1
    if [ -e "$kept" ]; then
        mv "$kept" "$kept.old" || return 1
    fi
    if ! mv "$kept.new" "$kept"; then
        [ ! -e "$kept.old" ] || mv "$kept.old" "$kept"
        return 1
    fi
    # What cannot be removed goes with the next install.
    rm -rf "$kept.old" 2>/dev/null || true
}

# Keeps this installer (store_installer). The install has worked by now, so a failure is one line
# with the reason, no more.
keep_installer() {
    kept=$(kept_dir)
    if reason=$(store_installer 2>&1); then
        return 0
    fi
    rm -rf "$kept.new" 2>/dev/null || true
    say "could not keep this installer in $kept: $(printf '%s\n' "$reason" | head -n 1)"
}

# Removes the kept installer, and nothing else of updates/: a backup there is the user's data.
remove_kept_installer() {
    kept=$(kept_dir)
    [ -e "$kept" ] || [ -e "$kept.new" ] || [ -e "$kept.old" ] || return 0
    if rm -rf "$kept" "$kept.new" "$kept.old"; then
        say "removed the kept installer $kept"
    else
        say "could not remove the kept installer $kept; going on"
    fi
}

# On macOS through the shortcut, with open: the first start is then a LaunchServices start like
# every later one, not a child of the Terminal (closing its window would offer to end the app,
# and the Terminal's environment would hide what a start from the shortcut lacks, e.g. PATH).
# HOME is passed on, so that a run with another HOME never starts the instance of the real one.
# Where open fails (open --env needs macOS 13), the bundle's program runs directly.
start_app() {
    say "starting Spine"
    if is_darwin; then
        open --env HOME="$HOME" "$app_bundle" || {
            say "open could not start $app_bundle; starting its program directly"
            "$app_bundle/Contents/MacOS/DrThimble"
        }
    else
        "$bin/spine-app" </dev/null >/dev/null 2>&1 &
    fi
}

# The first line of every install and uninstall: what this is, and which build.
greet() {
    say "$full_name (Dr.Thimble build $drthimble_build)"
}

run_install() {
    greet
    find_wheel
    find_thalamus_wheel
    find_colliculus_wheel
    need_git
    need_uv
    bin=$("$uv" tool dir --bin) || die "uv tool dir --bin failed"
    if is_darwin; then
        check_bundle
    fi
    quit_app
    quit_companion Thalamus thalamus
    quit_companion Colliculus colli
    install_app
    install_companion Thalamus thalamus "$thalamus_version" "$thalamus_wheel" "$thalamus_constraints"
    install_companion Colliculus colliculus "$colliculus_version" "$colliculus_wheel" "$colliculus_constraints"
    if is_darwin; then
        make_bundle
    fi
    keep_installer
    start_app
    say "Spine $version, Thalamus $thalamus_version and Colliculus $colliculus_version are installed: the commands spine, spine-app, thal and colli are in $bin"
    if is_darwin; then
        say "shortcut: $app_bundle (start Dr.Thimble from there, Launchpad or Spotlight; it opens Spine)"
        if [ "$icon" = night ]; then
            say "icon: night (the painted logo); sh install.sh --icon day switches to the light one"
        else
            say "icon: day; sh install.sh --icon night switches to the painted night logo"
        fi
    else
        say "no shortcut on this system: start it with spine-app"
    fi
    say "your data stay in the instance folder $(instance_dir spine)"
    case ":$PATH:" in
        *":$bin:"*) ;;
        *) say "$bin is not on your PATH: to use spine, spine-app, thal and colli in the Terminal, run \"$uv\" tool update-shell and open a new Terminal window" ;;
    esac
}

# Never installs uv: without uv there is no uv environment to remove.
run_uninstall() {
    greet
    find_uv
    if [ -n "$uv" ]; then
        bin=$("$uv" tool dir --bin) || die "uv tool dir --bin failed"
        quit_app
        quit_companion Thalamus thalamus
        quit_companion Colliculus colli
        tools=$("$uv" tool list) || die "uv tool list failed"
        if printf '%s\n' "$tools" | grep -q '^drthimble-spine '; then
            "$uv" tool uninstall drthimble-spine || die "uv could not uninstall drthimble-spine"
            say "removed Spine"
        fi
        if printf '%s\n' "$tools" | grep -q '^drthimble-thalamus '; then
            "$uv" tool uninstall drthimble-thalamus || die "uv could not uninstall drthimble-thalamus"
            say "removed Thalamus"
        fi
        if printf '%s\n' "$tools" | grep -q '^drthimble-colliculus '; then
            "$uv" tool uninstall drthimble-colliculus || die "uv could not uninstall drthimble-colliculus"
            say "removed Colliculus"
        fi
    fi
    if [ -e "$app_bundle" ]; then
        rm -rf "$app_bundle"
        say "removed the shortcut $app_bundle"
    fi
    remove_kept_installer
    say "the instance folders $(instance_dir spine), $(instance_dir thalamus) and $(instance_dir colliculus) stay; delete them yourself if you no longer need your data"
}

case $# in
    0) run_install ;;
    1)
        case $1 in
            --uninstall) run_uninstall ;;
            --help | -h) usage ;;
            --icon) printf '%s: --icon needs day or night\n' "$me" >&2; usage >&2; exit 2 ;;
            *) printf '%s: unknown argument: %s\n' "$me" "$1" >&2; usage >&2; exit 2 ;;
        esac
        ;;
    2)
        case $1:$2 in
            --icon:day | --icon:night) icon=$2; run_install ;;
            --icon:*) printf '%s: --icon takes day or night, not: %s\n' "$me" "$2" >&2; usage >&2; exit 2 ;;
            *) printf '%s: expected at most one argument, got: %s\n' "$me" "$*" >&2; usage >&2; exit 2 ;;
        esac
        ;;
    *) printf '%s: expected at most one argument, got: %s\n' "$me" "$*" >&2; usage >&2; exit 2 ;;
esac
