#!/usr/bin/env python3
"""Install or remove the Terminal Glass widget and its configuration hooks."""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from settings import CONFIG, PREVIEW, STATE, write


SOURCE = Path(__file__).resolve().parent
PLUGIN_ID = "biba.terminal-glass"
PLUGIN = CONFIG / "omarchy" / "plugins" / PLUGIN_ID
PAYLOAD = {
    PLUGIN / "manifest.json": "manifest.json",
    PLUGIN / "BarWidget.qml": "BarWidget.qml",
    PLUGIN / "settings.py": "settings.py",
    PLUGIN / "i18n" / "en.json": "i18n/en.json",
    PLUGIN / "i18n" / "ru.json": "i18n/ru.json",
    CONFIG / "hypr" / "terminal_glass.lua": "hypr/terminal_glass.lua",
}


def hook(path, prefix, lines, legacy, remove=False):
    if remove and not path.exists():
        return
    start = f"{prefix} >>> Terminal Glass"
    end = f"{prefix} <<< Terminal Glass"
    target = path.resolve()
    current = target.read_text() if target.exists() else ""
    managed = re.compile(rf"(?ms)^\s*{re.escape(start)}\n.*?^{re.escape(end)}\n?")
    base = managed.sub("\n", current).replace(legacy, "").rstrip()
    updated = base + "\n" if base else ""
    if not remove:
        updated += ("\n" if updated else "") + "\n".join([start, *lines, end, ""])
    if updated != current:
        target.parent.mkdir(parents=True, exist_ok=True)
        write(target, updated)


def hooks(remove=False):
    kitty = CONFIG / "kitty" / "kitty.conf"
    kitty_saved = os.path.relpath(STATE / "kitty.conf", kitty.parent.resolve())
    kitty_preview = os.path.relpath(PREVIEW, kitty.parent.resolve())
    kitty_lines = [f"globinclude {kitty_saved}", f"globinclude {kitty_preview}"]
    hook(kitty, "#", ["dynamic_background_opacity yes", *kitty_lines],
         "# Managed by Terminal Glass\n" + "\n".join(kitty_lines) + "\n", remove)

    foot = CONFIG / "foot" / "foot.ini"
    foot_lines = ["[main]", f"include={STATE / 'foot.ini'}"]
    hook(foot, "#", foot_lines, "# Managed by Terminal Glass\n" + "\n".join(foot_lines) + "\n", remove)

    hypr = CONFIG / "hypr" / "hyprland.lua"
    hypr_require = 'require("hypr.terminal_glass")'
    hook(hypr, "--", [hypr_require], "-- Terminal Glass widget\n" + hypr_require + "\n", remove)


def check_config():
    subprocess.run(["hyprctl", "reload", "config-only"], check=True)
    errors = subprocess.check_output(["hyprctl", "configerrors"], text=True).strip()
    if errors:
        print(errors, file=sys.stderr)
        raise RuntimeError("Hyprland reported configuration errors")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uninstall", action="store_true", help="remove the widget and its config hooks")
    parser.add_argument("--no-reload", action="store_true", help="only update files, without a running session")
    args = parser.parse_args()
    if args.uninstall:
        if not args.no_reload and (PLUGIN / "manifest.json").exists():
            subprocess.run(["python3", str(PLUGIN / "settings.py"), "revert"], check=False)
            subprocess.run(["omarchy", "plugin", "disable", PLUGIN_ID], check=True)
        hooks(remove=True)
        for target, source in PAYLOAD.items():
            if target.exists() and target.read_bytes() == (SOURCE / source).read_bytes():
                target.unlink()
        for directory in (PLUGIN / "i18n", PLUGIN):
            if directory.is_dir() and not any(directory.iterdir()):
                directory.rmdir()
        if not args.no_reload:
            check_config()
        print("Terminal Glass removed. Saved settings are kept.")
        return

    if not (CONFIG / "hypr" / "hyprland.lua").is_file():
        raise RuntimeError("This widget requires the Omarchy Hyprland Lua configuration")
    if not args.no_reload:
        subprocess.run(["omarchy", "plugin", "validate", str(SOURCE)], check=True)
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / "foot.ini").touch(mode=0o600, exist_ok=True)
    for target, source in PAYLOAD.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.resolve() != (SOURCE / source).resolve():
            shutil.copyfile(SOURCE / source, target)
    hooks()
    if not args.no_reload:
        check_config()
        subprocess.run(["omarchy", "bar", "put", PLUGIN_ID, "--section", "right"], check=True)
    print("Terminal Glass installed.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
