# High Elf pale eyes (from NPCs) — HD

**HD eyes/glow only; idle is optional.** Use this with the supported HD assets. For SD, choose [SD pale eyes](../high-elf-pale-eyes-sd/README.md). See the [selection and installation guide](../README.md) for combinations and SQL requirements.

Custom player eye/face choices **without changing standing animations**. Works with the upstream High Elf + supported HD Blood Elf baseline, or on top of the default [HD neutral idle extra](../high-elf-neutral-idle-pose-hd/README.md). The idle installer and Night Elf animation assets are not dependencies.

The unmodified baseline keeps its existing Blood Elf-derived skins and faces. This extra does not add whole NPC skins or force a ten-skin body palette. It changes only High Elf face selection, optional eye artwork, and optional blue glow. Horde Blood Elves, anatomy, hair, outfits, portraits, classes, starting zones, racials, languages and gameplay remain unchanged.

## Appearance preview

![HD male left and female right with local blue-eye appearance settings](../docs/images/hd-player-faces.jpg)

[More screenshots](../docs/SCREENSHOTS.md#hd)

## Options

Choose at least one. Nothing is enabled implicitly except the blue-eye filtering included with NPC eye sets.

| Option | Result |
|---|---|
| `--blue-eyes` | Select existing blue-eyed faces instead of baseline green-eyed faces. Retains baseline body skin choices. |
| `--npc-eye-sets` | Includes blue-eye filtering and adds two eye choices for each of ten facial features on each of ten natural skin tones. Twenty faces per gender. |
| `--eye-glow-factor 0.4` | Scales the installed blue-eye glow overlay to 40%. Omit for unchanged glow (`1.0`). |

With NPC eye sets:

| Gender | Faces 1–10 | Faces 11–20 |
|---|---|---|
| Male | Male NPC teal iris/sclera | Female NPC violet iris/sclera adapted to the male face |
| Female | Female NPC violet iris/sclera | Male NPC teal iris/sclera adapted to the female face |

Facial features repeat between banks; only the eyes differ. Male eye surrounds receive the accepted matching correction. Female native eyelids and surrounding face artwork are retained. Hue/sclera affects perceived brightness; glow opacity is one shared setting, not a separate per-face control. Pale/DK skin indices outside the ten natural tones are not converted. Existing body palette records are preserved.

Whole-NPC fixed-face presets and the failed transparent face-layer experiment are excluded. NPC posing is selected through `--include-npcs` in the [idle installer](../high-elf-neutral-idle-pose-hd/README.md).

## Requirements and model isolation

- WoW 3.3.5a build 12340 with upstream Alliance High Elves (race 12) already installed.
- Supported converted HD Blood Elf models, pinned in the shared [HD model profile](../shared-tools/neutral_lib/hd_appearance/model-profile.json). Other HD revisions and SD models are unsupported. No executable changes are made.
- NPC eye sets require the 302 original HD donor/face textures pinned in the shared [eye profile](../shared-tools/neutral_lib/hd_appearance/npc-eye-profile.json). These are read locally, not downloaded or included with the source.
- Python 3.8+, standard library only. Keep `high-elf-pale-eyes-hd/` beside `shared-tools/` from the same source release. Neither idle installer's source is required.
- Actual client `Data` and server `dbc` directories. Face options require matching client/server `CharSections.dbc` before building.
- A global archive, normally `patch-z.mpq`, controlling High Elf routing. Its contents are merged, preserving unrelated files. Use `--locale` / `--base-patch` for another supported layout.

Reduced glow needs a High Elf-only model to protect Horde Blood Elves. On the base shared-model setup, the installer copies the HD Blood Elf M2, skins and external animations into independent High Elf paths and adds matching client/server display routing. **All installed bone animations and portrait records are preserved**. No neutral idle, arm, neck, hair or stance changes are applied. Generated world SQL copies the original display metadata for the new IDs: male 40076, female 40075 by default. Choose unused `--male-id` / `--female-id` if needed.

On an already-isolated HD idle setup, glow edits use those installed High Elf files and preserve their current animations and portrait fix. Supply matching display IDs if custom IDs were used. No new routing SQL is needed.

Face filtering/NPC eye sets alone require no model isolation or world SQL: only the client archive and server `CharSections.dbc` change. Glow reduction is relative to the installed opacity; rebuild from the pre-appearance baseline instead of stacking reductions.

## Check and build

Run from this directory, replacing the example paths. For both eye sets and reduced glow:

```text
python -B hd_appearance.py check --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --npc-eye-sets --eye-glow-factor 0.4
python -B hd_appearance.py build --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --npc-eye-sets --eye-glow-factor 0.4 --output "D:/Work/high-elf-hd-pale-eyes"
```

Omit `--eye-glow-factor` for unchanged glow. Use `--blue-eyes` instead of `--npc-eye-sets` for only the original blue-eyed faces.

Check/build leave installed files and databases untouched. Build into a new directory outside client/server directories. NPC eye generation produces 600 High Elf BLP face textures and adds 200 face records across both genders to both appearance tables. Original opaque palettized BLP2 headers, dimensions, mip layout and unedited colors are preserved. Game assets remain local output.

## Install

1. Close affected clients and stop worldserver. Back up the realm and inspect `manifest.json`; `manual_sql` indicates whether display-isolation SQL is required.
2. Install with a new receipt outside the bundle and installation directories:

```text
python -B hd_appearance.py install --bundle "D:/Work/high-elf-hd-pale-eyes" --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --receipt "D:/Backups/high-elf-hd-pale-eyes" --confirm-stopped
```

3. **Only if the bundle contains `install.sql`:** keep the realm stopped and apply it to the correct world database. This is needed for reduced glow on the original shared-model baseline. See the shared [SQL instructions](../shared-tools/docs/SERVER-SQL.md).
4. Verify files, then restart the realm and client:

```text
python -B hd_appearance.py verify --bundle "D:/Work/high-elf-hd-pale-eyes" --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc"
```

Every connecting client needs matching appearance data. Build separately against differently modified archives instead of overwriting unrelated files. Check both genders, all face banks, creation/barber selection, and Horde Blood Elves in game. File verification does not prove SQL completion or visual acceptance. Saved character appearances are not migrated.

## Combining extras

Recommended order: **base High Elf + HD pack → HD idle with optional `--include-npcs` → HD pale eyes**. Omit idle to retain the original Blood Elf animations. This appearance installer never applies idle/portrait changes.

Keep separate receipts and undo layers in reverse order. If eye options were already installed through the older HD idle installer, roll back that bundle and SQL, rebuild/install idle with default appearance settings, then install this extra. The integrated flags remain available for compatibility, but do not apply both routes to the same baseline. Existing face slots 20–29 are rejected instead of duplicating eye sets.

An appearance-only glow installation isolates models and must be rolled back before adding the full idle extra. Rebuild in the recommended order. A bundle is specific to its exact baseline; a base-animation bundle cannot be reused on an idle installation.

## Rollback

First return characters using faces 11–20 (stored indices 20–29) to faces 1–10 while the extra is installed. Otherwise the saved face refers to a removed record. Close clients and stop worldserver:

```text
python -B hd_appearance.py rollback --receipt "D:/Backups/high-elf-hd-pale-eyes" --confirm-stopped
```

If installation SQL was applied, apply that receipt's `rollback.sql` before restarting. No SQL step is needed when the bundle had none. Restore matching archives on all clients. Hash-guarded rollback restores preceding appearance/animations exactly and refuses later edits; undo later extras first. Keep receipts for interrupted-install recovery. See [recovery notes](../shared-tools/docs/ROLLBACK.md).

## Source and checks

GPL-2.0-only source and fingerprints with the shared [third-party notices](../shared-tools/THIRD_PARTY_NOTICES.md). Do not distribute generated BLP, M2/SKIN/ANIM, DBC or MPQ game assets as source.

Run `python -B -m unittest test_appearance test_npc_eyes -v`. Optional `HIGH_ELF_HD_APPEARANCE_CASES` is a JSON list of objects with `bundle`, `client_data`, and `server_dbc` paths for compact base/idle checks. Accepted texture comparisons use `HIGH_ELF_HD_EYE_BUNDLE` and `HIGH_ELF_HD_ACCEPTED_EYES`. Missing local assets produce explicit skips.
