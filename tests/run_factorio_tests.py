#!/usr/bin/env python3
"""Automated end-to-end test suite running inside Factorio 2.1 headless (--test-scenario)."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402

DEFAULT_FACTORIO_EXE = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\Factorio.exe")

SCENARIO_CONTROL_LUA = r'''
local MOD_IFACE = "speed-toggle-reborn"
local EPS = 0.015 -- 1.5% tolerance for floating point + fine-step decomposition

local function assert_near(actual, expected, label)
  local rel = math.abs(actual - expected) / math.max(math.abs(expected), 1e-9)
  if rel > EPS then
    error(string.format("[FAIL] %s: expected %.5f, got %.5f (rel err %.4f)", label, expected, actual, rel))
  end
  log(string.format("[PASS] %s (actual=%.5f, expected=%.5f)", label, actual, expected))
end

local function assert_eq(actual, expected, label)
  if actual ~= expected then
    error(string.format("[FAIL] %s: expected %s, got %s", label, tostring(expected), tostring(actual)))
  end
  log(string.format("[PASS] %s (%s)", label, tostring(actual)))
end

local function count_our_stickers(character)
  local n = 0
  for _, s in ipairs(character.stickers or {}) do
    if s.valid and string.sub(s.name, 1, 19) == "cstr-speed-sticker-" then
      n = n + 1
    end
  end
  return n
end

local function has_sticker(character, name)
  for _, s in ipairs(character.stickers or {}) do
    if s.valid and s.name == name then
      return true
    end
  end
  return false
end

local ran = false
local state = {}

script.on_event(defines.events.on_tick, function(event)
  if event.tick == 2 and not ran then
    ran = true
    local ok, err = pcall(function()
      local player = game.get_player(1)
      assert(player and player.valid, "Player 1 must exist")
      assert(player.character and player.character.valid, "Player 1 must have a character")

      local base_speed = player.character_running_speed
      state.base_speed = base_speed
      log(string.format("Measured baseline character_running_speed = %.5f", base_speed))

      -- Test 1: Initial state (Level 1 = 1.0x, 0 stickers)
      assert_eq(remote.call(MOD_IFACE, "get_speed_level", 1), 1, "Initial level")
      assert_eq(count_our_stickers(player.character), 0, "Initial sticker count at 1.0x")
      assert_eq(player.is_shortcut_toggled("cstr-cycle-speed-shortcut"), false, "Shortcut off at 1.0x")

      -- Test 2: Cycle to Level 2 (2.0x)
      remote.call(MOD_IFACE, "cycle_speed", 1, true)
      assert_eq(remote.call(MOD_IFACE, "get_speed_level", 1), 2, "Cycled to level 2")
      assert_eq(count_our_stickers(player.character), 1, "Single sticker at 2.0x")
      assert_eq(player.is_shortcut_toggled("cstr-cycle-speed-shortcut"), true, "Shortcut on at 2.0x")
      assert_eq(player.character_running_speed_modifier, 0, "character_running_speed_modifier untouched")
      assert_near(player.character_running_speed, base_speed * 2.0, "Speed at 2.0x")

      -- Test 3: Immunity when another mod updates character_running_speed_modifier
      player.character_running_speed_modifier = 0.5
      assert_near(player.character_running_speed, base_speed * 1.5 * 2.0, "Stacks with +50% modifier -> 3.0x")
      player.character_running_speed_modifier = 0.0
      assert_near(player.character_running_speed, base_speed * 2.0, "Still 2.0x after modifier reset to 0")

      -- Test 4: Cycle to Level 3 (5.0x)
      remote.call(MOD_IFACE, "cycle_speed", 1, false)
      assert_eq(remote.call(MOD_IFACE, "get_speed_level", 1), 3, "Cycled to level 3")
      assert_eq(count_our_stickers(player.character), 1, "Single sticker at 5.0x")
      assert_near(player.character_running_speed, base_speed * 5.0, "Speed at 5.0x")

      -- Test 5: Live runtime-per-user setting change & 2-sticker fractional stacking
      remote.call(MOD_IFACE, "set_level_multiplier", 1, 3, 3.33)
      assert_near(player.character_running_speed, base_speed * 3.33, "Live setting update to 3.33x (2-sticker)")
      remote.call(MOD_IFACE, "set_level_multiplier", 1, 2, 1.25)
      remote.call(MOD_IFACE, "set_speed_level", 1, 2, false)
      assert_near(player.character_running_speed, base_speed * 1.25, "Fractional speed 1.25x")
      remote.call(MOD_IFACE, "set_level_multiplier", 1, 1, 0.33)
      remote.call(MOD_IFACE, "set_speed_level", 1, 1, false)
      assert_near(player.character_running_speed, base_speed * 0.33, "Slow fractional speed 0.33x")

      -- Restore default settings
      remote.call(MOD_IFACE, "set_level_multiplier", 1, 1, 1.0)
      remote.call(MOD_IFACE, "set_level_multiplier", 1, 2, 2.0)
      remote.call(MOD_IFACE, "set_level_multiplier", 1, 3, 5.0)
      assert_near(player.character_running_speed, base_speed * 1.0, "Restored 1.0x via setting")
      assert_eq(count_our_stickers(player.character), 0, "0 stickers after restoring 1.0x")

      -- Test 6: Coexistence with vanilla slowdown sticker (electric-mini-stun = 0.2x)
      remote.call(MOD_IFACE, "set_speed_level", 1, 3, false) -- 5.0x
      player.surface.create_entity({
        name = "electric-mini-stun",
        position = player.character.position,
        target = player.character
      })
      assert_near(player.character_running_speed, base_speed * 5.0 * 0.2, "5.0x stacks multiplicatively with 0.2x stun")
      remote.call(MOD_IFACE, "set_speed_level", 1, 1, false) -- back to 1.0x
      assert_eq(has_sticker(player.character, "electric-mini-stun"), true, "Non-mod sticker preserved on toggle")
      assert_eq(count_our_stickers(player.character), 0, "Mod stickers cleared")
      -- Clear stun before next tests
      for _, s in ipairs(player.character.stickers or {}) do
        if s.valid then s.destroy() end
      end

      -- Test 7: Surface change persistence (check both immediately and next tick)
      remote.call(MOD_IFACE, "set_speed_level", 1, 3, false) -- 5.0x
      local surf2 = game.create_surface("cstr-test-surface-2")
      surf2.request_to_generate_chunks({0, 0}, 1)
      surf2.force_generate_chunk_requests()
      player.teleport({0, 0}, surf2)
      log(string.format("Immediately after teleport: surface=%s, stickers=%d, speed=%.5f",
        player.character.surface.name, count_our_stickers(player.character), player.character_running_speed))
      state.check_surface_next_tick = true
    end)

    if not ok then
      log("TEST ERROR: " .. tostring(err))
      script.finish_test(false)
    end
  elseif state.check_surface_next_tick and event.tick == 3 then
    state.check_surface_next_tick = false
    local ok, err = pcall(function()
      local player = game.get_player(1)
      log(string.format("Next tick after teleport: surface=%s, stickers=%d, speed=%.5f",
        player.character.surface.name, count_our_stickers(player.character), player.character_running_speed))
      assert_near(player.character_running_speed, state.base_speed * 5.0, "5.0x preserved across surface change")

      -- Test 8: Controller change (god mode on tick 3 -> cycle -> return to character on tick 4 -> assert on tick 5)
      state.saved_char = player.character
      player.set_controller({ type = defines.controllers.god })
      remote.call(MOD_IFACE, "set_speed_level", 1, 2, true) -- queued 2.0x in god mode
      assert_eq(remote.call(MOD_IFACE, "get_speed_level", 1), 2, "Level updated while in god mode")
      state.restore_char_tick = 4
    end)
    if not ok then
      log("TEST ERROR (surface): " .. tostring(err))
      script.finish_test(false)
    end
  elseif state.restore_char_tick and event.tick == state.restore_char_tick then
    state.restore_char_tick = nil
    local player = game.get_player(1)
    player.set_controller({ type = defines.controllers.character, character = state.saved_char })
    state.check_controller_tick = 5
  elseif state.check_controller_tick and event.tick == state.check_controller_tick then
    state.check_controller_tick = nil
    local ok, err = pcall(function()
      local player = game.get_player(1)
      assert_near(player.character_running_speed, state.base_speed * 2.0, "2.0x applied upon returning to character")

      -- Test 9: Respawn persistence (kill character, respawn checked on later tick)
      remote.call(MOD_IFACE, "set_speed_level", 1, 3, false) -- 5.0x
      player.character.die()
      state.waiting_respawn = true
    end)
    if not ok then
      log("TEST ERROR (controller): " .. tostring(err))
      script.finish_test(false)
    end
  elseif state.waiting_respawn and event.tick >= 10 then
    local player = game.get_player(1)
    if player and player.character and player.character.valid then
      state.waiting_respawn = false
      local ok, err = pcall(function()
        assert_near(player.character_running_speed, state.base_speed * 5.0, "5.0x preserved after respawn")
      end)
      if not ok then
        log("TEST ERROR (respawn): " .. tostring(err))
        script.finish_test(false)
      else
        log("=== ALL CSTR TESTS PASSED ===")
        script.finish_test(true)
      end
    elseif event.tick == 20 and player then
      -- Trigger immediate respawn in case respawn timer is longer
      player.ticks_to_respawn = 1
    end
  end
end)
'''


def main() -> None:
    factorio_exe = Path(os.environ.get("FACTORIO_EXE", str(DEFAULT_FACTORIO_EXE)))
    if not factorio_exe.exists():
        print(f"Factorio executable not found at: {factorio_exe}", file=sys.stderr)
        sys.exit(1)

    tmp_dir = ROOT / ".test_tmp"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    mods_dir = tmp_dir / "mods"
    write_dir = tmp_dir / "write_data"
    scenario_dir = write_dir / "scenarios" / "cstr_test"
    mods_dir.mkdir(parents=True)
    scenario_dir.mkdir(parents=True)

    # Build mod zip directly into test mods directory
    zip_path = build.build_zip(mods_dir)
    info = build.load_info()

    mod_list = {
        "mods": [
            {"name": "base", "enabled": True},
            {"name": info["name"], "enabled": True},
        ]
    }
    (mods_dir / "mod-list.json").write_text(json.dumps(mod_list, indent=2), encoding="utf-8")

    # Write isolated config.ini so we never collide with a running Factorio instance
    config_ini = tmp_dir / "config.ini"
    read_data = factorio_exe.parent.parent.parent / "data"
    config_ini.write_text(
        "[path]\n"
        f"read-data={read_data.as_posix()}\n"
        f"write-data={write_dir.as_posix()}\n",
        encoding="utf-8",
    )

    (scenario_dir / "control.lua").write_text(SCENARIO_CONTROL_LUA, encoding="utf-8")

    cmd = [
        str(factorio_exe),
        "--config", str(config_ini),
        "--mod-directory", str(mods_dir),
        "--check-unused-prototype-data",
        "--test-scenario", "cstr_test",
        "--test-ticks", "120",
    ]
    print("Running Factorio 2.1 headless test suite...")
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

    log_file = write_dir / "factorio-current.log"
    log_text = log_file.read_text(encoding="utf-8", errors="replace") if log_file.exists() else ""

    for line in (proc.stdout + "\n" + proc.stderr + "\n" + log_text).splitlines():
        if any(tag in line for tag in ("[PASS]", "[FAIL]", "TEST ERROR", "ALL CSTR TESTS", "Error ", "Warning", "unused")):
            print(line)

    if proc.returncode != 0 or "ALL CSTR TESTS PASSED" not in (proc.stdout + log_text):
        print("\n--- Full Factorio Output ---")
        print(proc.stdout[-4000:])
        print(proc.stderr[-2000:])
        sys.exit(proc.returncode or 1)

    print("\nFactorio 2.1 end-to-end test suite PASSED!")


if __name__ == "__main__":
    main()
