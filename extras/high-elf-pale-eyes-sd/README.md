# High Elf pale eyes (from NPCs) — SD

Adds the softer blue/violet eyes used by High Elf NPCs to player face choices, with optional glow reduction. Works with the base animations or the [neutral idle pose](../high-elf-neutral-idle-pose-sd/README.md).

![SD High Elf faces](../docs/images/sd-player-faces.jpg)

[More screenshots](../docs/SCREENSHOTS.md#sd) · [Choose extras](../README.md)

## Options

| Build option | Result |
|---|---|
| `--npc-eye-sets` | Two NPC eye sets across the ten existing facial features: 20 faces per gender, on each of the ten natural skin tones. Includes blue-eye filtering. |
| `--blue-eyes` | Existing blue-eyed faces only, without the new NPC eye artwork. |
| `--eye-glow-factor 0.4` | Reduces the currently installed blue glow to 40%. Omit to keep its current strength. |

| Gender | Faces 1–10 | Faces 11–20 |
|---|---|---|
| Male | Male NPC blue eyes | Female NPC violet eyes |
| Female | Female NPC violet eyes | Male NPC blue eyes |

The two sets repeat the same facial features; only the eyes differ. Existing body skins stay available. Pale/DK tones outside the ten natural skin tones are not converted. Glow strength is shared across faces, and repeated reductions multiply.

## Requirements

- Working base High Elf race on WoW 3.3.5a build 12340, with matching SD assets. Unsupported inputs are rejected against the [model](../shared-tools/neutral_lib/sd_appearance/model-profile.json) and [eye](../shared-tools/neutral_lib/sd_appearance/npc-eye-profile.json) profiles.
- Python 3.8+ and the sibling `shared-tools/` folder.
- Matching client/server `CharSections.dbc` and access to the actual client `Data` and server `dbc` folders.

If idle uses custom display IDs, pass the same `--male-id` and `--female-id`. Install idle first if wanted, then this extra. Do not also enable the same eye options through the HD idle installer. To add idle later, roll back this extra first.

## Build

Run from this folder with your own paths. This example adds both eye sets and keeps the current glow:

```text
python -B sd_appearance.py check --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --npc-eye-sets
python -B sd_appearance.py build --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --npc-eye-sets --output "D:/Work/high-elf-pale-eyes-sd"
```

Add `--eye-glow-factor 0.4` to both commands for reduced glow. Check/build do not change installed files; use a new output directory.

Default locale is enUS and the merged global archive is `patch-z.mpq`. Use `--locale` or `--base-patch` for another supported layout. After SD idle, use the generated global archive's basename with `--base-patch`.

## Install

Back up the realm, close clients and stop worldserver. Install with a new receipt:

```text
python -B sd_appearance.py install --bundle "D:/Work/high-elf-pale-eyes-sd" --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --receipt "D:/Backups/high-elf-pale-eyes-sd" --confirm-stopped
```

**Apply `install.sql` to the world database only if the bundle contains it.** Eye choices alone require no SQL. Glow reduction on a baseline that still shares Blood Elf models creates independent High Elf models and includes the required SQL; installed animations are preserved.

Give every connecting client compatible generated data, verify, then restart:

```text
python -B sd_appearance.py verify --bundle "D:/Work/high-elf-pale-eyes-sd" --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc"
```

File verification does not apply or verify SQL. Saved character appearances are not migrated.

## Rollback

First return characters using faces 11–20 to faces 1–10. Undo later layers, close clients and stop worldserver:

```text
python -B sd_appearance.py rollback --receipt "D:/Backups/high-elf-pale-eyes-sd" --confirm-stopped
```

If installation SQL was used, apply the receipt's `rollback.sql`. Restore matching files on other clients before restarting. To change options, roll back and rebuild from the preceding baseline.

[SQL instructions](../shared-tools/docs/SERVER-SQL.md) · [Recovery](../shared-tools/docs/ROLLBACK.md) · [Compatibility and checks](../VALIDATION.md)

GPL-2.0-only. Generated textures and game files are built locally, not included in the source release.
