# High Elf pale eyes (from NPCs) — SD

**SD eyes/glow only; idle is optional.** For supported HD assets, choose [HD pale eyes](../high-elf-pale-eyes-hd/README.md). See the [selection and installation guide](../README.md) for combinations and SQL requirements.

Adds NPC-style blue/violet eyes to the original SD High Elf player faces. This is independent of the [SD neutral idle](../high-elf-neutral-idle-pose-sd/README.md): original Blood Elf animations or an existing High Elf idle/portrait correction are preserved. No HD assets or classless gameplay module is required.

**Status:** installed on the local classless SD client/realm with the existing idle, portrait fix and reduced glow retained. Structural checks passed; a complete in-game face/skin/animation acceptance matrix remains pending. The installer does not require classless gameplay.

## Appearance preview

![SD male left and female right with local blue-eye appearance settings](../docs/images/sd-player-faces.jpg)

[More screenshots](../docs/SCREENSHOTS.md#sd)

## Options and face order

| Option | Result |
|---|---|
| `--blue-eyes` | Select the baseline blue-eyed faces; preserves body skin choices. |
| `--npc-eye-sets` | Includes blue-eye filtering and provides twenty faces per gender on each of the ten natural skin tones. |
| `--eye-glow-factor 0.4` | Optional additional scaling of the installed blue glow. Omit to preserve existing glow. |

| Gender | Faces 1–10 | Faces 11–20 |
|---|---|---|
| Male | SD male NPC blue eyes | SD female NPC violet eyes |
| Female | SD female NPC violet eyes | SD male NPC blue eyes |

The two banks use the same ten player facial features. Only the painted eye region changes. SD eyes are painted directly into the face, unlike the HD iris layout; this module uses its own eye-opening masks and native-resolution SD NPC artwork. NPC skin revealed at the mask boundary is matched to the player's skin tone. These are eye conversions, not whole NPC face or body-skin presets. Pale/DK skin indices outside the ten natural tones remain unconverted, and existing body palettes are preserved.

The standalone glow overlay still affects the final in-game color and brightness. Texture previews do not show that overlay. The classless SD setup already has reduced glow: leave `--eye-glow-factor` omitted to retain it. A supplied factor multiplies the installed opacity, so applying another 0.4 reduction to an already reduced model dims it further.

## Requirements and compatibility

- WoW 3.3.5a build 12340, the upstream Alliance High Elf race, and original SD Blood Elf models matching the shared [model profile](../shared-tools/neutral_lib/sd_appearance/model-profile.json). HD models are rejected.
- The 402 original SD donor/face textures pinned in the [eye profile](../shared-tools/neutral_lib/sd_appearance/npc-eye-profile.json), available from your own client. No game assets are downloaded or redistributed.
- Python 3.8+ and the sibling `shared-tools/` directory. The HD appearance/idle source directories are not dependencies.
- Access to the actual client `Data` and server `dbc` directories. Client/server `CharSections.dbc` must match before building; mismatches are rejected.
- Supported High Elf routing: either the upstream shared Blood Elf displays, or independent `Character/HighElf/{gender}/HighElf{gender}` models with matching client/server IDs. Default isolated IDs are male 40076/female 40075; supply matching `--male-id` / `--female-id` for custom IDs.

Independent SD High Elf face paths are supported when they are unchanged copies of the original Blood Elf artwork. Edited face copies are rejected to avoid overwriting another appearance mod. Added face IDs use unused slots 26000–29999, compatible with the classless face selector's reserved fallback range. This is an appearance-data choice, not a gameplay or executable modification.

The tool merges the global archive (normally `patch-z.mpq`). If a matching locale mirror such as `enUS/patch-enUS-Z.MPQ` already exists, it merges the same changes into that archive separately, preserving each archive's unrelated payloads. Conflicting appearance data in the mirror is rejected. Other races, classes, languages, gameplay tables, existing models and animation files remain unchanged when installing eye sets alone.

## Check and build

Run from this directory with your actual paths. For both eye sets while keeping the installed glow:

```text
python -B sd_appearance.py check --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --npc-eye-sets
python -B sd_appearance.py build --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --npc-eye-sets --output "D:/Work/high-elf-sd-eyes"
```

Default locale is enUS; use `--locale` / `--base-patch` for another supported layout. Build into a new directory outside client/server folders. Check/build do not change installed files or databases.

The eye-set build creates 800 isolated High Elf BLP files (upper/lower layers for both genders and banks) and adds 200 face records to both client and server appearance tables. Many upper layers remain exact copies because the painted eye lies in the lower face. Original palettized BLP2 headers, dimensions, mip layout and unedited colors remain intact.

Eye choices alone require no SQL or new model routing. Optional glow reduction on the upstream shared-model baseline needs model isolation and generated display-metadata SQL, with installed bone animations/portrait records preserved; follow the shared [HD appearance installation explanation](../high-elf-pale-eyes-hd/README.md#requirements-and-model-isolation). Fresh-baseline SD glow isolation has not received in-game acceptance during this eye-texture pass. Prefer retaining the installed glow for the first test.

## Install, verify and rollback

Close affected clients and stop worldserver. Inspect the bundle and back up the realm. Use a new receipt outside the bundle and installation directories:

```text
python -B sd_appearance.py install --bundle "D:/Work/high-elf-sd-eyes" --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --receipt "D:/Backups/high-elf-sd-eyes" --confirm-stopped
python -B sd_appearance.py verify --bundle "D:/Work/high-elf-sd-eyes" --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc"
```

Only apply world SQL if the generated bundle contains `install.sql`; a normal eye-set build does not. Every connecting client needs matching appearance data, including any locale mirror. Restart and test both genders, all face/skin combinations, blinking/expressions and the glow overlay. Compare Horde Blood Elves. Source/structural checks do not replace this visual test.

Before rollback, return characters using faces 11–20 (stored indices 20–29) to faces 1–10. Saved character appearances are not migrated automatically. Close clients and stop worldserver:

```text
python -B sd_appearance.py rollback --receipt "D:/Backups/high-elf-sd-eyes" --confirm-stopped
```

Apply that receipt's `rollback.sql` only if installation SQL was applied. Roll back later extras first; file hashes protect unrelated later edits. Receipts restore the exact preceding archive(s), appearance table, models and animations. See shared [recovery notes](../shared-tools/docs/ROLLBACK.md).

Recommended layering: base High Elf + SD assets → SD idle with optional `--include-npcs` → SD pale eyes. Do not install both SD and HD appearance profiles on the same client. NPC conversion is selected within the idle installer; the classless SD installation has passed structural/database checks, with representative visual acceptance pending.

## Source and checks

GPL-2.0-only source, metadata and documentation with the shared [notices](../shared-tools/THIRD_PARTY_NOTICES.md). Keep generated MPQ/BLP/DBC/model assets out of source releases.

Run `python -B -m unittest test_sd_appearance -v`. Local checks use `HIGH_ELF_SD_EYE_BUNDLE` and `HIGH_ELF_SD_CLIENT_DATA`. Shared install/rollback checks accept SD cases through `HIGH_ELF_HD_APPEARANCE_CASES` (legacy variable name; see [validation](../VALIDATION.md)).
