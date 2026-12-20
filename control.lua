local sticker_math = require("scripts.sticker_math")

local STICKER_PREFIX = sticker_math.STICKER_PREFIX
local SHORTCUT_NAME = "cstr-cycle-speed-shortcut"
local NUM_LEVELS = 3

local function ensure_storage()
  storage.player_data = storage.player_data or {}
end

local function get_player_state(player_index)
  ensure_storage()
  local state = storage.player_data[player_index]
  if not state then
    state = { speed_index = 1 }
    storage.player_data[player_index] = state
  end
  if type(state.speed_index) ~= "number" or state.speed_index < 1 or state.speed_index > NUM_LEVELS then
    state.speed_index = 1
  end
  return state
end

local function get_speed_levels(player_index)
  local player_settings = settings.get_player_settings(player_index)
  return {
    player_settings["cstr-speed-level-1"].value,
    player_settings["cstr-speed-level-2"].value,
    player_settings["cstr-speed-level-3"].value
  }
end

local function is_our_sticker(entity)
  return entity and entity.valid and string.sub(entity.name, 1, #STICKER_PREFIX) == STICKER_PREFIX
end

local function clear_mod_stickers(character)
  if not (character and character.valid) then return end
  local stickers = character.stickers
  if not stickers then return end
  for _, sticker in ipairs(stickers) do
    if is_our_sticker(sticker) then
      sticker.destroy()
    end
  end
end

local function get_active_character(player)
  if not (player and player.valid) then return nil end
  if player.character and player.character.valid then
    return player.character
  end
  if player.cutscene_character and player.cutscene_character.valid then
    return player.cutscene_character
  end
  return nil
end

local function format_multiplier(value)
  local formatted = string.format("%.2f", value)
  formatted = formatted:gsub("0+$", ""):gsub("%.$", "")
  return formatted
end

local function notify_player(player, level, multiplier)
  local style = settings.get_player_settings(player.index)["cstr-notification-style"].value
  if style == "none" then return end

  local text = {"cstr.speed-set", level, format_multiplier(multiplier)}
  if style == "flying-text" then
    local character = get_active_character(player)
    local pos = character and character.position or player.position
    player.create_local_flying_text({
      text = text,
      position = pos,
      color = {r = 0.7, g = 0.95, b = 1.0}
    })
  else
    player.print(text)
  end
end

local function apply_player_speed(player)
  if not (player and player.valid) then return false, 1.0 end

  local state = get_player_state(player.index)
  local speed_levels = get_speed_levels(player.index)
  local target_multiplier = sticker_math.clamp_multiplier(speed_levels[state.speed_index])

  -- Keep shortcut button highlight synced with whether a non-1x multiplier is active
  local is_boosted = math.abs(target_multiplier - 1.0) >= sticker_math.EPSILON
  player.set_shortcut_toggled(SHORTCUT_NAME, is_boosted)

  local character = get_active_character(player)
  if not character then
    return false, target_multiplier
  end

  clear_mod_stickers(character)

  local sticker_names, effective_multiplier = sticker_math.decompose(target_multiplier)
  local surface = character.surface
  local position = character.position

  for _, sticker_name in ipairs(sticker_names) do
    surface.create_entity({
      name = sticker_name,
      position = position,
      target = character
    })
  end

  return true, effective_multiplier
end

local function apply_all_players()
  ensure_storage()
  for _, player in pairs(game.players) do
    apply_player_speed(player)
  end
end

local function set_player_speed_level(player, level, notify)
  if not (player and player.valid) then return false end
  if level < 1 or level > NUM_LEVELS then return false end

  local state = get_player_state(player.index)
  state.speed_index = level

  local applied, _ = apply_player_speed(player)
  local target_multiplier = get_speed_levels(player.index)[level]

  if notify then
    if applied then
      notify_player(player, level, target_multiplier)
    else
      local style = settings.get_player_settings(player.index)["cstr-notification-style"].value
      if style ~= "none" then
        player.print({"cstr.speed-queued-no-character", level, format_multiplier(target_multiplier)})
      end
    end
  end

  return applied
end

local function cycle_player_speed(player, notify)
  if not (player and player.valid) then return false end
  local state = get_player_state(player.index)
  local next_level = (state.speed_index % NUM_LEVELS) + 1
  return set_player_speed_level(player, next_level, notify)
end

-- Lifecycle events
script.on_init(function()
  ensure_storage()
  apply_all_players()
end)

script.on_configuration_changed(function()
  ensure_storage()
  apply_all_players()
end)

-- Player lifecycle & character transition events
script.on_event(defines.events.on_player_created, function(event)
  local player = game.get_player(event.player_index)
  if player then
    get_player_state(player.index)
    apply_player_speed(player)
  end
end)

script.on_event(defines.events.on_player_joined_game, function(event)
  local player = game.get_player(event.player_index)
  if player then
    apply_player_speed(player)
  end
end)

script.on_event(defines.events.on_player_removed, function(event)
  if storage.player_data then
    storage.player_data[event.player_index] = nil
  end
end)

script.on_event(defines.events.on_player_respawned, function(event)
  local player = game.get_player(event.player_index)
  if player then
    apply_player_speed(player)
  end
end)

script.on_event(defines.events.on_player_changed_surface, function(event)
  local player = game.get_player(event.player_index)
  if player then
    apply_player_speed(player)
  end
end)

script.on_event(defines.events.on_player_controller_changed, function(event)
  local player = game.get_player(event.player_index)
  if player then
    apply_player_speed(player)
  end
end)

-- Runtime settings change (guarded against nil player_index for map/global settings)
script.on_event(defines.events.on_runtime_mod_setting_changed, function(event)
  if not event or not event.player_index then return end
  if event.setting == "cstr-speed-level-1"
    or event.setting == "cstr-speed-level-2"
    or event.setting == "cstr-speed-level-3"
  then
    local player = game.get_player(event.player_index)
    if player then
      apply_player_speed(player)
    end
  end
end)

-- Hotkeys & shortcut bar button
script.on_event("cstr-cycle-speed", function(event)
  local player = game.get_player(event.player_index)
  if player then
    cycle_player_speed(player, true)
  end
end)

script.on_event("cstr-reset-speed", function(event)
  local player = game.get_player(event.player_index)
  if player then
    set_player_speed_level(player, 1, true)
  end
end)

script.on_event(defines.events.on_lua_shortcut, function(event)
  if event.prototype_name ~= SHORTCUT_NAME then return end
  local player = game.get_player(event.player_index)
  if player then
    cycle_player_speed(player, true)
  end
end)

-- Remote interface for integration and automated testing
remote.add_interface("speed-toggle-reborn", {
  get_speed_level = function(player_index)
    return get_player_state(player_index).speed_index
  end,
  get_target_multiplier = function(player_index)
    local state = get_player_state(player_index)
    return get_speed_levels(player_index)[state.speed_index]
  end,
  set_speed_level = function(player_index, level, notify)
    local player = game.get_player(player_index)
    if not player then return false end
    return set_player_speed_level(player, level, notify == true)
  end,
  cycle_speed = function(player_index, notify)
    local player = game.get_player(player_index)
    if not player then return false end
    return cycle_player_speed(player, notify == true)
  end,
  set_level_multiplier = function(player_index, level, value)
    if level < 1 or level > NUM_LEVELS then return false end
    local player = game.get_player(player_index)
    if not player then return false end
    local key = "cstr-speed-level-" .. tostring(level)
    local clamped = sticker_math.clamp_multiplier(value)
    settings.get_player_settings(player_index)[key] = { value = clamped }
    return true
  end,
  reapply = function(player_index)
    local player = game.get_player(player_index)
    if not player then return false end
    local ok = apply_player_speed(player)
    return ok
  end
})
