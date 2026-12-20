local M = {}

M.STICKER_PREFIX = "cstr-speed-sticker-"
M.MIN_MULTIPLIER = 0.1
M.MAX_MULTIPLIER = 20.0
M.EPSILON = 0.001

local function make_name(kind, scaled_int)
  return M.STICKER_PREFIX .. kind .. "-" .. tostring(scaled_int)
end

-- Build deterministic coarse & fine sticker tables shared between data.lua and control.lua.
-- Coarse values cover:
--   * 0.10 .. 0.20 in 0.02 steps (so adjacent ratio <= 1.20)
--   * 0.20 .. 1.00 in 0.05 steps (excluding 1.00, which uses 0 stickers)
--   * 1.00 .. 10.00 in 0.10 steps (exact single-sticker match for all 0.1 increments!)
--   * 11.00 .. 20.00 in 1.00 steps
-- Every adjacent pair in coarse has ratio <= 1.20.
-- Fine values cover 1.005 .. 1.200 in 0.005 steps (max relative error <= 0.25%).
local function build_tables()
  local coarse_set = {}
  local coarse = {}

  local function add_coarse(scaled_100)
    if scaled_100 == 100 then return end
    if not coarse_set[scaled_100] then
      coarse_set[scaled_100] = true
      coarse[#coarse + 1] = {
        scaled = scaled_100,
        value = scaled_100 / 100,
        name = make_name("c", scaled_100)
      }
    end
  end

  -- 0.10 .. 0.20 step 0.02
  for s = 10, 20, 2 do add_coarse(s) end
  -- 0.20 .. 1.00 step 0.05
  for s = 20, 95, 5 do add_coarse(s) end
  -- 1.10 .. 10.00 step 0.10
  for s = 110, 1000, 10 do add_coarse(s) end
  -- 11.00 .. 20.00 step 1.00
  for s = 1100, 2000, 100 do add_coarse(s) end

  table.sort(coarse, function(a, b) return a.scaled < b.scaled end)

  local fine = {}
  -- 1.005 .. 1.200 step 0.005 (scaled by 1000)
  for s = 1005, 1200, 5 do
    fine[#fine + 1] = {
      scaled = s,
      value = s / 1000,
      name = make_name("f", s)
    }
  end

  return coarse, fine
end

local COARSE, FINE = build_tables()

function M.get_all_sticker_defs()
  local defs = {}
  for _, entry in ipairs(COARSE) do
    defs[#defs + 1] = entry
  end
  for _, entry in ipairs(FINE) do
    defs[#defs + 1] = entry
  end
  return defs
end

function M.clamp_multiplier(value)
  if type(value) ~= "number" or value ~= value then
    return 1.0
  end
  if value < M.MIN_MULTIPLIER then return M.MIN_MULTIPLIER end
  if value > M.MAX_MULTIPLIER then return M.MAX_MULTIPLIER end
  return value
end

--- Decompose a speed multiplier into 0, 1, or 2 sticker prototype names.
--- Returns: sticker_names (array of strings), effective_multiplier (number)
function M.decompose(multiplier)
  local target = M.clamp_multiplier(multiplier)

  -- 1.0x requires no stickers at all
  if math.abs(target - 1.0) < M.EPSILON then
    return {}, 1.0
  end

  -- Check if any single coarse sticker matches within EPSILON (relative)
  local best_single = nil
  local best_single_err = math.huge
  for _, entry in ipairs(COARSE) do
    local rel_err = math.abs(entry.value - target) / target
    if rel_err < best_single_err then
      best_single_err = rel_err
      best_single = entry
    end
  end

  if best_single and best_single_err < 0.0015 then
    return { best_single.name }, best_single.value
  end

  -- Find the largest coarse entry <= target (or smallest coarse if target < COARSE[1])
  local chosen_coarse = COARSE[1]
  for _, entry in ipairs(COARSE) do
    if entry.value <= target then
      chosen_coarse = entry
    else
      break
    end
  end

  -- Special case: target in (1.0, 1.1) -> use a single fine sticker directly!
  if target > 1.0 and target <= FINE[#FINE].value then
    local best_fine = nil
    local best_fine_err = math.huge
    for _, f in ipairs(FINE) do
      local rel_err = math.abs(f.value - target) / target
      if rel_err < best_fine_err then
        best_fine_err = rel_err
        best_fine = f
      end
    end
    if best_fine and best_fine_err < best_single_err then
      return { best_fine.name }, best_fine.value
    end
  end

  -- Otherwise combine chosen_coarse * fine_factor
  local ratio = target / chosen_coarse.value
  local best_fine = nil
  local best_combo_err = math.abs(chosen_coarse.value - target) / target

  for _, f in ipairs(FINE) do
    local prod = chosen_coarse.value * f.value
    local rel_err = math.abs(prod - target) / target
    if rel_err < best_combo_err then
      best_combo_err = rel_err
      best_fine = f
    end
  end

  -- Compare against the single closest coarse sticker in case rounding up was closer
  if best_single and best_single_err <= best_combo_err then
    return { best_single.name }, best_single.value
  end

  if best_fine then
    return { chosen_coarse.name, best_fine.name }, chosen_coarse.value * best_fine.value
  end

  return { chosen_coarse.name }, chosen_coarse.value
end

return M
