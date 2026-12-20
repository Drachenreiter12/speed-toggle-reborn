# Speed Toggle Reborn

A **Factorio 2.1** remake and architectural rewrite of **Speed Toggle** / **Casper's Speed Toggle** (`CaspersPlayerSpeedMod` by `59thCasper`).

Cycle between 3 configurable running speed multipliers on the fly using a hotkey (default `Ctrl + Shift + S`) or the shortcut bar button.

## Why This Remake?

1. **Factorio 2.1 Compatibility:** Built for Factorio 2.1 (`base >= 2.1`), compatible with Space Age, Pyanodons, and other 2.1 modpacks.
2. **Never Resets When Walking Speed Updates:**
   - The original mod wrote directly to `player.character_running_speed_modifier = speed - 1`. That overwrote bonuses from other mods (such as *DoingThingsByHand*, *QoL-combo*, etc.) and got wiped out/reset every time another mod updated `character_running_speed_modifier`.
   - **This mod never touches `character_running_speed_modifier`.** Instead, it applies invisible, non-damaging movement `sticker` entities (`target_movement_modifier`) to your character.
   - Your toggled speed multiplier stacks cleanly and multiplicatively with exoskeletons, tiles, concrete, research, `DoingThingsByHand`, and enemy slowdowns—and stays active across respawns, surface/planet travel, remote view/editor transitions, and live setting changes.
3. **Zero UPS Overhead:** Completely event-driven with no `on_tick` loop.
4. **Quality-of-Life Improvements:**
   - Shortcut bar button (highlights when speed != 1.0x).
   - Optional "Reset to Level 1" hotkey.
   - Configurable feedback style (chat, flying text, or silent).
   - Live `runtime-per-user` settings (0.1x to 20.0x) with full multiplayer support.

## Default Controls & Settings

- **Cycle Speed Hotkey:** `Ctrl + Shift + S` (customizable in Settings -> Controls)
- **Reset to Level 1 Hotkey:** Unassigned by default (customizable in Settings -> Controls)
- **Speed Levels (Per-Player Mod Settings):**
  - Level 1: `1.0x` (no stickers attached)
  - Level 2: `2.0x`
  - Level 3: `5.0x`
  - Range: `0.1x` – `20.0x`

> **Migrating from the original `CaspersPlayerSpeedMod`:** If you removed the original mod while a speed boost was active, your vanilla `character_running_speed_modifier` may still hold its old value. You can reset it in-game with `/c game.player.character_running_speed_modifier = 0`.

## Building & Publishing

Package a Mod Portal-ready `.zip`:

```powershell
python tools/build.py
```

This creates `dist/speed-toggle-reborn_<version>.zip` and can also install it to your local Factorio mods folder with `--install`.

To publish to the [Factorio Mod Portal](https://mods.factorio.com/) manually, upload the `.zip` from `dist/`.
To publish or release via the Mod Portal API v2:

```powershell
$env:FACTORIO_API_KEY = "your-mod-portal-api-key"
# First-time publish:
python tools/upload.py --publish --source-url "https://github.com/Drachenreiter12/speed-toggle-reborn"
# Subsequent release updates:
python tools/upload.py --release
```

## Testing

Run the automated Factorio 2.1 headless test suite (requires Factorio 2.1 installed):

```powershell
python tests/run_factorio_tests.py
```

## Credits & License

- Remake of **Speed Toggle** / **Casper's Run Speed Toggle** (`CaspersPlayerSpeedMod`) originally by **59thCasper**.
- Licensed under the **GNU General Public License v3.0 (GPL-3.0)** — see [LICENSE](LICENSE).
