# High Elf neutral idle pose — SD

**Choose this for original SD models.** Includes both genders and portrait framing; eye/glow changes are a [SD High Elf pale eyes extra](../sd-high-elf-pale-eyes/README.md). See the [selection and installation guide](../README.md) before combining modules.

Retargets the same-gender Night Elf **neutral Stand** motion onto independent
male and female High Elf models. The original Blood Elf mesh, proportions,
skeleton, skinning and attachment bindings are retained. Horde Blood Elf models
and animations remain untouched.

Includes all five female and three male standing variants, native ear timing,
native male resting jaw and portrait-camera alignment. Weapon-ready, movement,
combat, casting, mounted and emote animations remain original.

**This extra preserves the base mod's classes, starting zone, racial abilities,
languages, skills and customization options.** It requires no classless module.
It does not impose particular skins, face options or eye-glow intensity.

## SD preview

![Original SD Blood Elves left and neutral-standing High Elves right](../docs/images/sd-blood-elf-comparison.jpg)

| | |
|---|---|
| ![SD male character creation](../docs/images/sd-character-male.png) | ![SD female character creation](../docs/images/sd-character-female.png) |

[More screenshots](../docs/SCREENSHOTS.md#sd)

## Status and requirements

- Local preparation / testing candidate. See [validation](docs/VALIDATION.md) for
  completed checks and outstanding in-game visual acceptance.
- Install the [original High Elf base](../../README.md) first. Tested data baseline:
  `b32772ec58c57a0d1d4f4ad3c894ede9027cc029`.
- WoW 3.3.5a build 12340, M2 v264 **original SD models** matching the supplied
  [profile](profiles/wotlk-12340-sd.json). HD/re-rigged models and other client
  versions are unsupported; fingerprints reject them before patching.
- Python 3.8 or newer, standard library only. Keep the sibling `../shared-tools/` directory with this module. No online asset downloads or game
  assets are included. Generate the patch from your own existing client.
- Access to matching client and server DBC files, and a world database administrator
  for the small generated SQL migration. No new C++ changes or core rebuild.
- The base mod's existing client/interface requirements still apply. This tool
  never reads, patches or replaces the client executable.

Read [compatibility](docs/COMPATIBILITY.md) before installing with other mods.

## Check and build

Run commands from this directory. Substitute your own absolute paths; quote paths
containing spaces. `--client-data` is the client's **Data** directory, not its root.
`--server-dbc` is the server's actual **dbc** directory.

```text
python -B neutral_idle.py check --client-data "/game/Data" --server-dbc "/realm/data/dbc" --locale enUS
python -B neutral_idle.py build --client-data "/game/Data" --server-dbc "/realm/data/dbc" --locale enUS --output "/work/high-elf-idle-build"
```

Checking and building are read-only toward the installation. The output directory
must not already exist and must be separate from client/server input directories.
The builder rejects existing independent High Elf overrides: this initial version
targets the original base mod's shared Blood Elf model routing.

The output contains two identical-payload patch archives (global and selected
locale), three server DBCs, `manifest.json`, `install.sql` and `rollback.sql`.
Archive names use the next higher available numeric/letter suffix. A full `Z`
stack requires manual integration; the tool refuses to overwrite existing patches.

Display/model IDs default to male 40076 and female 40075. Both client and server
DBC tables must have those IDs free. To resolve a collision, repeat check/build
with explicitly chosen `--male-id` and `--female-id`. The generated SQL separately
checks database collisions when the operator applies it.

Do not distribute generated files: the contribution consists of source and docs.

## Optional NPCs

Add `--include-npcs` to both check and build to give the same neutral pose to the **149 reviewed NPC templates** as well as players. Leave it out for players only. The 195 selected NPC slots retain their original appearance, outfits, voices and behavior; mixed-race templates keep their other model slots.

NPC records are merged into this idle bundle's client archives and server display table. The generated SQL installs and rolls back player and NPC metadata together in one transaction. Use the normal install/verify/rollback commands below; no separate NPC installer is needed. Default NPC aliases are 60000–60163; `--npc-alias-start` selects another free range if required. Both DBC and world-SQL collision checks still apply.

[Scope, NPC screenshots, upgrades and custom NPCs](../shared-tools/npc-idle/README.md).

## Install

1. Back up the realm normally, including its world database. Inspect the generated
   manifest, chosen IDs and SQL. This extra changes only model metadata/routing.
2. Stop worldserver and close affected clients. `--confirm-stopped` records your
   confirmation; it does not detect or stop processes on your behalf.
3. Install the generated files with a fresh receipt directory outside the bundle
   and installation directories:

```text
python -B neutral_idle.py install --bundle "/work/high-elf-idle-build" --client-data "/game/Data" --server-dbc "/realm/data/dbc" --receipt "/backups/high-elf-idle" --confirm-stopped
```

4. **Before restarting**, apply the generated `install.sql` to the correct world
   database using your usual database client. Python never connects to MySQL or
   handles credentials. See [server SQL](docs/SERVER-SQL.md). If this step fails,
   keep the realm stopped and follow recovery instructions.
5. Distribute the two generated client archives to the matching Data/locale paths
   on every client using the realm. Their model IDs must match the installed server
   data. Follow the base mod's cache-clearing instructions after DBC changes.
6. Verify the installed files/effective archive payloads, then restart worldserver:

```text
python -B neutral_idle.py verify --bundle "/work/high-elf-idle-build" --client-data "/game/Data" --server-dbc "/realm/data/dbc"
```

`verify` checks files, archive precedence and preserved customization/class tables;
it does **not** verify SQL execution, connected clients or runtime behavior. The
receipt status deliberately says `installed-files-sql-pending`: completing the SQL
and runtime steps is the operator's responsibility.

Run the [in-game acceptance matrix](docs/VALIDATION.md). Existing characters are not
converted or rewritten. The base High Elf race stays installed throughout.

## Rollback

Keep the receipt even if build output is deleted. It contains original DBCs, hashes
and copies of the generated SQL. Recovery refuses unrelated later edits.

```text
python -B neutral_idle.py rollback --receipt "/backups/high-elf-idle" --confirm-stopped
```

Stop worldserver and close affected clients first. Restore client/server files,
apply the receipt's `rollback.sql` if SQL installation succeeded, remove the same
extra archives from other clients, and verify normal loading before restarting.
See [rollback and interrupted installs](docs/ROLLBACK.md).

## Tests and source

```text
python -B ../run_checks.py
```

Tests without game assets run by default. Set `NEUTRAL_IDLE_CLIENT_DATA` and
`NEUTRAL_IDLE_SERVER_DBC` to compatible local input directories to also run model
and full staged build/install/rollback checks. These copy supplied inputs into a
temporary directory; do not point the variables at an unnecessarily large client
if you only need unit checks. No game asset fixtures are committed.

Code is supplied under [GPL-2.0-only](LICENSE), with helper origins and format
references in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The game and its
assets remain the property of their respective owners.
