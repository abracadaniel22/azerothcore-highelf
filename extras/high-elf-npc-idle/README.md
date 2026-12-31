# Optional High Elf NPC idle models

**Optional NPC routing for either SD or supported HD.** Requires compatible independent High Elf idle models already installed; adds no player eye choices. Start with the [selection and installation guide](../README.md), especially the SD archive-layout note.

Routes selected High Elf NPC displays to the independent High Elf models installed by the player idle extra. Install this separately after the base race and the idle extra. The tested layout uses a merged global `patch-z.mpq`. The classless SD layout is also supported: an existing matching locale mirror is merged separately, preserving its other payloads. The installed SD/HD High Elf models provide the pose; this tool does not copy HD models into an SD client.

The expanded [scope](scope.json) contains **149 creature templates, 195 display slots, and 164 source displays**. It retains the previous 50-template roster and adds 99 identity-reviewed High Elf templates with static placements in the local WotLK database. The other 14 recommended candidates without static placements remain excluded pending usage checks. Mixed-race templates change only their eligible High Elf slots. See the [complete roster and identity references](ROSTER.md). Other NPCs sharing the original displays remain unchanged.

See [coverage and custom NPCs](COVERAGE.md) for the wider WotLK comparison, named omissions, and how to reuse the new display IDs for another NPC.

## NPC examples

| | |
|---|---|
| ![High Elf NPCs](../docs/images/npc-theine-brightsong.jpg) | ![Highvale Marksman retaining armor and weapon](../docs/images/npc-highvale-marksman.jpg) |

[More screenshots](../docs/SCREENSHOTS.md#npcs)

## Preserved behavior

Copies original display records into new alias IDs, changing only their ID and model reference. NPC appearance/outfit records, sound/voice settings, scales, bounding radius, combat reach, gender links, and original display records are preserved. Existing High Elf model files supply the stance and portrait changes. No meshes, textures, model animations, equipment bindings, spawn positions, AI, factions, scripts, classes, quests, player appearance records, or character data are edited. No NPC player skins or transparent face-layer experiment is included.

## Requirements

- WoW 3.3.5a build 12340 and AzerothCore's `creature_template_model` / `creature_model_info` world schema. Both world tables must be InnoDB.
- Base High Elf race and working independent SD or supported HD High Elf idle models installed on server and clients. Default model IDs are male 40076 and female 40075; use the matching custom IDs if those were changed for the player extra.
- Python 3.8+, standard library only. Keep the sibling `shared-tools` directory. The NPC installer does not import either player installer; the compatible independent High Elf models must already be installed in game.
- Free alias IDs, default 60000–60163. All previous 60000–60067 assignments remain stable; new displays append after them. DBC collisions are rejected during build; SQL collisions and changed NPC slots are rejected when the migration runs. A differently modified world may need a separately reviewed scope profile.

## Build and install

Run from this directory, replacing paths with yours. Building reads only your existing installation and creates a new output directory. No database credentials are read; SQL remains an operator step.

```text
python -B npc_idle.py build --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --output "D:/Work/high-elf-npc-idle"
```

Inspect the scope, bundle manifest, and SQL. Back up the world database. Close clients and stop worldserver, then:

```text
python -B npc_idle.py install --bundle "D:/Work/high-elf-npc-idle" --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --receipt "D:/Backups/high-elf-npc-idle" --confirm-stopped
```

Apply the bundle's `install.sql` to the selected **world database** through your usual database client. Never use `mysql --force`. The generated procedures validate the exact source display slots and free alias IDs, retain database rollback snapshots, and change only the allowlisted slot display IDs plus new alias metadata. Client and server display tables are patched separately to preserve their own string blocks and server-only rows.

```text
python -B npc_idle.py verify --bundle "D:/Work/high-elf-npc-idle" --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc"
```

File verification does not verify SQL or live rendering. Give every connecting client a compatible locally merged archive, then restart the realm and clients. Check representative male/female NPCs, outfits, voices, movement and combat. The local author's equivalent NPC mappings have been inspected in game; compatibility with other server customizations is not inferred.

## Rollback

Stop worldserver and close clients. Apply the bundle's `rollback.sql` to the same world database. It checks the saved alias metadata, expected NPC mappings, and unexpected references before restoring original display IDs and removing alias metadata. Other changes to NPC rows, such as edited scale, are preserved. Do not delete the snapshot tables while installed.

Restore files using the shared bundle helper:

```text
python -B ../shared-tools/bundle_tool.py rollback --receipt "D:/Backups/high-elf-npc-idle" --confirm-stopped
```

Restore the client archive on every client. Roll back this extra **before** removing the player idle extra. Remove any later archive layers in reverse installation order first; file rollback refuses to overwrite later edits. If SQL installation fails, keep the realm stopped, inspect the failure and restore installed files; do not restart with a partial installation. Generated procedure DDL can leave an unused procedure after failure; resolve the error and inspect/drop that procedure before retrying.

GPL-2.0-only, with the shared library's license and third-party notices. Distribute source and documentation only; generated game assets and local database snapshots are not release contents. No executable edits, classless changes, or server rebuild are required.

## Updating a previous 16- or 50-template installation

This is a full replacement scope, not an in-place second installation. Back up the realm, close clients, and stop worldserver. Undo later archive layers in reverse order, roll back the old NPC SQL and files using its original bundle/receipt, then build and install the expanded extra against that restored baseline. Reapply compatible later layers afterward. Stable original alias IDs help custom references remain consistent, but do not bypass rollback checks: temporarily remap custom templates that reference old aliases before removing the old extra, then restore those assignments after installing the expanded version. Keep the old bundle/receipt and use a new receipt for this version. Running the new build/install on top of existing aliases is deliberately rejected.

## Release validation

Earlier 50-template validation: six source tests cover original display/string preservation, invalid model/alias rejection, and stable original alias IDs after scope expansion. A compact local asset fixture passed build, file installation, verification, and exact file rollback; every unrelated archive payload remained byte-identical. Generated SQL passed installation and exact rollback in a disposable database containing the original 81 slots and 68 source metadata rows. Repeat installation was rejected without changing data, and rollback rejected an altered NPC mapping. Client/server source display fields were compared, dereferencing their separate texture string blocks. No live realm or client was modified by these release checks. The 34 newly added templates still require representative in-game inspection; no expanded-roster visual acceptance is claimed. Run source checks with `python -B -m unittest test_npc_idle -q`. Four additional disposable-database tests are enabled by `NEUTRAL_IDLE_MYSQL` and `NEUTRAL_IDLE_MYSQL_DEFAULTS`; they cover copied metadata, alias collisions, changed-slot refusal, and custom-template rollback dependencies. See the [shared validation record](../VALIDATION.md).

## Earlier 50-template Classless SD installation check

The same 50-template scope was installed on the local classless SD realm after matching all 81 original database slots and 68 compatible Blood Elf source displays. Both the global archive and existing locale mirror preserve every payload except the display table. All original display rows remain unchanged; aliases change only display ID and model reference. A temporary file installation passed verification and exact rollback, and all ten source/disposable-database tests passed.

The live guarded migration verified 81 updated slots, 68 copied metadata records and all other slot properties. NPC template/behavior rows remained byte-identical to the scoped backup. The current SD player models, appearances, outfits and NPC source sound fields were preserved. Representative SD NPC rendering still needs in-game visual acceptance. Use the actual classless `data/dbc` and world database; the HD realm's data remains separate.

## Placed-candidate expansion

Version 3 adds exactly 99 reviewed templates with static placements to the previous 50-template scope. Previous profiles remain in `profiles/initial-scope.json` and `profiles/curated-50-scope.json`. Exclusions include the 14 reviewed candidates without static placements, unverified arcanists, Gilthares, Darahir, dragon forms, additional undead/spectral entries, half-elves, placeholders and legacy/unique meshes. This does not establish a complete lore census.

The 99 additions total 362 local spawn rows; mixed templates can randomly select other race slots, so this is not a count of guaranteed High Elf appearances. The two placed Telestra entries and Hyjal units retain their encounter scripts and need representative in-game inspection. Installation changes only allowlisted model routing and copied alias metadata; no new in-game acceptance is claimed for this expanded batch.

The 149-template SD installation passed all ten source/disposable-database tests, offline file install/verification/exact rollback, and live guarded replacement of the previous 50-template installation. Database comparison verified all NPC template/behavior rows and all unselected model slots unchanged, with selected slot properties and original metadata preserved. Both global and locale archive payload comparisons found only the intended display-table additions. The classless realm restarted successfully. Expanded-batch in-game visual and encounter acceptance remains pending.
