# Terminal Glass for Omarchy

A small Omarchy bar widget for changing your terminal background on the fly. Make it clear, give it a frosted look, or go back to solid. Save the settings you want to keep.

| Clear glass | Frosted glass |
| --- | --- |
| ![Kitty with a clear background and the Terminal Glass menu in Off mode](docs/screenshots/clear.webp) | ![Kitty with a frosted background and Strong blur selected](docs/screenshots/frosted.webp) |

## Install

Use an Omarchy session with the Hyprland Lua configuration, Python 3, and either Kitty or foot. For **Soft** and **Strong** blur, install the [Hyprglass plugin](https://github.com/hyprnux/hyprglass). **Off** and **System** also work with stock Hyprland.

```sh
git clone https://github.com/begnetoff/Transparen-omarchy.git
cd Transparen-omarchy
python3 install.py
```

If Kitty was started before dynamic background opacity was enabled, reopen it once after installation.

## Use

Click the **○** icon on the right side of the bar.

- **Clear glass** — set **Background transparency** to **100%** and **Blur** to **Off**.
- **Frosted glass** — pick **Soft** or **Strong** and adjust the transparency to taste.
- **Solid background** — set **Background transparency** to **0%**.
- **System** — use your existing Hyprland and Liquid Glass configuration.

Changes are previewed live. Click **Save** to keep them for the next login. Closing the popup without saving restores your last saved settings.

Terminal Glass changes the background opacity in Kitty and foot. Its blur rules apply to windows tagged as terminals by Omarchy, and the widget runs commands only when you use it.

## Update or remove

To update, run `git pull` and then `python3 install.py` in the cloned repository. To remove the widget and its config hooks, run:

```sh
python3 install.py --uninstall
```

Saved values stay in `${XDG_CONFIG_HOME:-$HOME/.config}/omarchy/terminal-glass/` for a future reinstall.
