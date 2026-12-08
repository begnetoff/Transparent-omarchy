local settingsDirectory = (os.getenv("XDG_CONFIG_HOME") or (os.getenv("HOME") .. "/.config"))
  .. "/omarchy/terminal-glass"
local saved = io.open(settingsDirectory .. "/blur", "r")
local savedMode = saved and saved:read("*l") or "system"
if saved then saved:close() end

local terminal = { tag = "terminal" }
local clear = hl.window_rule({
  name = "biba-terminal-glass-clear",
  match = terminal,
  no_blur = true,
  tag = "+hyprglass_disabled",
})

local glass = hl.plugin.hyprglass
local enableGlass, soft, strong
if glass and glass.preset then
  glass.preset("biba_terminal_soft", { blur_strength = 0.85, glass_opacity = 1.0 })
  glass.preset("biba_terminal_strong", { blur_strength = 3.75, glass_opacity = 1.0 })

  enableGlass = hl.window_rule({
    name = "biba-terminal-glass-enable",
    match = terminal,
    no_blur = true,
    tag = "+hyprglass_enabled",
  })
  soft = hl.window_rule({
    name = "biba-terminal-glass-soft",
    match = terminal,
    tag = "+hyprglass_preset_biba_terminal_soft",
  })
  strong = hl.window_rule({
    name = "biba-terminal-glass-strong",
    match = terminal,
    tag = "+hyprglass_preset_biba_terminal_strong",
  })
end

-- The widget switches named rules in the running compositor for previews.
function biba_terminal_glass(mode)
  clear:set_enabled(mode == "clear")
  if enableGlass then
    enableGlass:set_enabled(mode == "soft" or mode == "strong")
    soft:set_enabled(mode == "soft")
    strong:set_enabled(mode == "strong")
  end
end

biba_terminal_glass(savedMode)
