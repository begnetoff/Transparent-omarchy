#!/usr/bin/env python3
"""Apply a terminal preview or save settings from the Omarchy widget."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
from tempfile import NamedTemporaryFile


CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
STATE = CONFIG / "omarchy" / "terminal-glass"
RUNTIME = Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}") / "biba-terminal-glass"
PREVIEW = RUNTIME / "kitty.conf"
MODES = ("clear", "soft", "strong", "system")


def run(*args):
    return subprocess.check_output(args, text=True, timeout=3).strip()


def read(path):
    return path.read_text() if path.exists() else ""


def write(path, contents):
    path = path.resolve()
    with NamedTemporaryFile("w", dir=path.parent, delete=False) as temporary:
        try:
            temporary.write(contents)
            temporary.flush()
            if path.exists():
                os.fchmod(temporary.fileno(), path.stat().st_mode & 0o777)
            os.replace(temporary.name, path)
        finally:
            Path(temporary.name).unlink(missing_ok=True)


def saved_settings():
    saved = read(STATE / "blur").splitlines()
    if len(saved) == 2 and saved[0] in MODES and saved[1].isdigit():
        return saved[0], min(100, int(saved[1]))
    if run("omarchy", "default", "terminal") == "foot":
        return "system", foot_default_opacity()
    return "system", opacity_from(read(CONFIG / "kitty" / "kitty.conf"), r"background_opacity[ \t]+")


def opacity_from(config, key):
    values = re.findall(rf"(?m)^{key}(\d*\.?\d+)", config)
    return min(100, round(float(values[-1]) * 100)) if values else 100


def set_blur(mode):
    result = run("hyprctl", "eval", f'biba_terminal_glass("{mode}")')
    if result != "ok":
        raise RuntimeError(result or "Hyprland did not confirm the blur change")


def pids(name):
    result = subprocess.run(
        ["pgrep", "-x", "-u", str(os.getuid()), name],
        capture_output=True, text=True, timeout=3,
    )
    return [int(pid) for pid in result.stdout.split()]


def reload_kitty():
    for pid in pids("kitty"):
        try:
            os.kill(pid, signal.SIGUSR1)
        except ProcessLookupError:
            pass


def foot_colors():
    theme = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")
    theme = theme / "omarchy" / "current" / "theme" / "foot.ini"
    return read(theme) + "\n" + read(CONFIG / "foot" / "foot.ini")


def foot_default_opacity():
    return opacity_from(foot_colors(), r"[ \t]*alpha[ \t]*=[ \t]*")


def set_foot_opacity(opacity):
    terminals = pids("foot")
    if not terminals:
        return
    colors = foot_colors()
    background = re.findall(r"(?mi)^\s*background\s*=\s*([0-9a-f]{6})\s*(?:#.*)?$", colors)
    rgb = background[-1] if background else "000000"
    sequence = f"\033]11;[{opacity}]#{rgb}\033\\".encode()
    children = subprocess.run(
        ["ps", "-o", "tty=", "--ppid", ",".join(map(str, terminals))],
        capture_output=True, text=True, timeout=3,
    )
    for tty in set(children.stdout.split()):
        if re.fullmatch(r"pts/\d+", tty):
            try:
                with open("/dev/" + tty, "wb", buffering=0) as terminal:
                    terminal.write(sequence)
            except OSError:
                pass


def kitty_config(opacity):
    return f"background_opacity {opacity / 100:.2f}\n"


def foot_config(opacity):
    alpha = f"alpha={opacity / 100:.2f}\n"
    return f"[colors-dark]\n{alpha}[colors-light]\n{alpha}"


def preview(mode, opacity):
    set_blur(mode)
    if read(PREVIEW) != kitty_config(opacity):
        write(PREVIEW, kitty_config(opacity))
        reload_kitty()
    set_foot_opacity(opacity)


def restore():
    mode, opacity = saved_settings()
    was_previewing = PREVIEW.exists()
    PREVIEW.unlink(missing_ok=True)
    if was_previewing:
        reload_kitty()
    set_foot_opacity(opacity if (STATE / "blur").exists() else foot_default_opacity())
    set_blur(mode)


def save(mode, opacity):
    changes = {
        STATE / "kitty.conf": kitty_config(opacity),
        STATE / "foot.ini": foot_config(opacity),
        STATE / "blur": f"{mode}\n{opacity}\n",
    }
    previous = {path: read(path) if path.exists() else None for path in changes}
    written = []
    try:
        for path, contents in changes.items():
            write(path, contents)
            written.append(path)
    except OSError:
        for path in reversed(written):
            if previous[path] is None:
                path.unlink(missing_ok=True)
            else:
                write(path, previous[path])
        raise
    PREVIEW.unlink(missing_ok=True)
    reload_kitty()
    set_foot_opacity(opacity)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("read", "preview", "save", "revert"))
    parser.add_argument("mode", nargs="?", choices=MODES)
    parser.add_argument("opacity", nargs="?", type=int, choices=range(101), metavar="0–100")
    args = parser.parse_args()
    if args.action in ("preview", "save") and (args.mode is None or args.opacity is None):
        parser.error("mode and opacity are required")

    RUNTIME.mkdir(mode=0o700, exist_ok=True)
    with (RUNTIME / "lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if args.action == "read":
            if PREVIEW.exists():
                restore()
            mode, opacity = saved_settings()
            has_glass = run("hyprctl", "repl", "return type(hl.plugin.hyprglass and hl.plugin.hyprglass.preset)") == "function"
            print(json.dumps({"mode": mode, "opacity": opacity, "hasGlass": has_glass}))
        elif args.action == "preview":
            preview(args.mode, args.opacity)
        elif args.action == "save":
            set_blur(args.mode)
            save(args.mode, args.opacity)
        else:
            restore()


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
