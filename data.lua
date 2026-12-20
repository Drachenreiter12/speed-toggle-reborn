local sticker_math = require("scripts.sticker_math")

local prototypes = {
  {
    type = "custom-input",
    name = "cstr-cycle-speed",
    key_sequence = "CONTROL + SHIFT + S",
    consuming = "none",
    order = "a"
  },
  {
    type = "custom-input",
    name = "cstr-reset-speed",
    key_sequence = "",
    consuming = "none",
    order = "b"
  },
  {
    type = "shortcut",
    name = "cstr-cycle-speed-shortcut",
    order = "c[toggles]-c[caspers-speed-toggle]",
    action = "lua",
    associated_control_input = "cstr-cycle-speed",
    toggleable = true,
    icon = "__base__/graphics/icons/shortcut-toolbar/mip/toggle-exoskeleton-x56.png",
    icon_size = 56,
    small_icon = "__base__/graphics/icons/shortcut-toolbar/mip/toggle-exoskeleton-x24.png",
    small_icon_size = 24
  }
}

-- Generate invisible movement-multiplier stickers.
-- Duration is set to 2^31 - 1 ticks (~414 real-time days at 60 UPS) so they never expire
-- during normal gameplay and need zero per-tick polling.
local STICKER_DURATION = 2147483647

for _, def in ipairs(sticker_math.get_all_sticker_defs()) do
  prototypes[#prototypes + 1] = {
    type = "sticker",
    name = def.name,
    flags = {"not-on-map"},
    hidden = true,
    duration_in_ticks = STICKER_DURATION,
    stickers_per_square_meter = 1000,
    target_movement_modifier = def.value
  }
end

data:extend(prototypes)
