# High Elf neutral idle pose — SD

Adapts Night Elf standing animations to the High Elf race, giving both genders a distinct silhouette from Blood Elves. Inspired by Vanilla High Elves, which used modified Night Elf models and animations.

Includes both NPC-derived eye sets and 40% blue glow by default. High Elf anatomy, other animations and gameplay stay intact; Horde Blood Elves are unaffected.

![SD High Elves and Blood Elves](../docs/images/sd-blood-elf-comparison.jpg)

| | |
|---|---|
| ![SD male character creation](../docs/images/sd-character-male.png) | ![SD female character creation](../docs/images/sd-character-female.png) |

[More screenshots](../docs/SCREENSHOTS.md#sd) · [Choose extras](../README.md)

## Requirements

- Working [base High Elf race](../../README.md), WoW 3.3.5a build 12340 and original SD models matching the [profile](profiles/wotlk-12340-sd.json).
- Python 3.8+ and the sibling `shared-tools/` folder.
- Access to the client `Data` folder, server `dbc` folder and world database. No core rebuild is needed after the base race is installed.

Start from the base High Elf installation. Roll back an existing idle/model-isolation installation before rebuilding. The separate [pale-eye extra](../high-elf-pale-eyes-sd/README.md) is for users who want eyes without the idle.

## Build

Run from this folder, replacing the example paths. Check/build do not change the installation. Use a new output directory.

```text
python -B neutral_idle.py check --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --locale enUS --include-npcs
python -B neutral_idle.py build --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --locale enUS --output "D:/Work/high-elf-idle-sd" --include-npcs
```

These commands include the [149 reviewed High Elf NPC templates](../shared-tools/npc-idle/README.md). Remove `--include-npcs` for players only. Add `--keep-base-appearance` to both commands for the neutral pose with original eyes and glow, or use `--eye-glow-factor` to choose another glow strength.

The build creates matching global and locale archives. It needs a free archive suffix and will refuse a full `Z` stack.

## Install

1. Back up the realm, close clients and stop worldserver.
2. Install files with a new receipt directory:

```text
python -B neutral_idle.py install --bundle "D:/Work/high-elf-idle-sd" --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --receipt "D:/Backups/high-elf-idle-sd" --confirm-stopped
```

3. Apply the bundle's `install.sql` to the **world database**, keeping worldserver stopped. It covers players and NPCs when selected. See [SQL instructions](../shared-tools/docs/SERVER-SQL.md).
4. Give every connecting client compatible generated archives. Verify, then restart:

```text
python -B neutral_idle.py verify --bundle "D:/Work/high-elf-idle-sd" --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc"
```

Build separately for differently modified clients. File verification does not apply or verify SQL.

## Rollback or change options

Undo any later layers first. If characters use added faces 11–20, return them to faces 1–10 before removing the eye choices. Close clients and stop worldserver, then:

```text
python -B neutral_idle.py rollback --receipt "D:/Backups/high-elf-idle-sd" --confirm-stopped
```

Apply that receipt's `rollback.sql` if installation SQL was used, and restore the matching files on other clients before restarting. Keep receipts for recovery. To change options, rebuild from the restored baseline.

[Older separate NPC installations](../shared-tools/npc-idle/README.md#upgrading-older-installations) · [Recovery](../shared-tools/docs/ROLLBACK.md) · [Compatibility and checks](../VALIDATION.md)

GPL-2.0-only. Build from your own client assets; generated game files are not included in the source release.
