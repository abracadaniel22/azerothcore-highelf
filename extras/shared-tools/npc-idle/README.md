# Optional NPC neutral idle

NPC support is included in both [SD neutral idle](../../high-elf-neutral-idle-pose-sd/README.md) and [HD neutral idle](../../high-elf-neutral-idle-pose-hd/README.md). Add `--include-npcs` to check/build. Omit it for players only. There is no standalone NPC installer.

| | |
|---|---|
| ![High Elf NPCs](../../docs/images/npc-theine-brightsong.jpg) | ![Highvale Marksman](../../docs/images/npc-highvale-marksman.jpg) |

[More screenshots](../../docs/SCREENSHOTS.md#npcs)

## Scope

The [scope](scope.json) contains **149 templates, 195 model slots and 164 source displays**. It retains the previous 50 templates and adds 99 identity-reviewed templates with static placements. The 14 reviewed candidates without static placements remain excluded. Only eligible High Elf slots change in mixed-race templates. See the [roster](ROSTER.md) and [custom NPC guide](COVERAGE.md).

Original display records are copied to aliases, changing only display ID and model reference. Source appearance/outfit records, voices, scale, bounding radius, combat reach, equipment and other model properties stay intact. Gender links are mapped to corresponding aliases when available. Templates, factions, AI, spells, quests, spawns and player customization are unchanged. Legacy/unique meshes and excluded identities are left alone.

## Installation

Install the base race first, then build either idle profile with `--include-npcs`. The NPC aliases are merged into that build's own global/locale archives and server display table. SD needs no additional archive consolidation. Install the resulting idle bundle normally, apply its one `install.sql` to the world database while worldserver is stopped, verify, then restart. Both world model tables must use InnoDB.

Default aliases are 60000–60163; all assignments from the earlier 16- and 50-template scopes remain stable. Use `--npc-alias-start` with a free range if necessary. DBC collisions are rejected during check/build. SQL validates source slots, free metadata IDs and InnoDB snapshot tables. Player and NPC updates share one transaction, so a failed NPC guard cannot leave player metadata partly installed.

## Rollback and option changes

Keep the idle receipt and database backups. Undo later pale-eye/appearance layers first, then roll back the idle files and its generated SQL using the idle README. The same receipt covers players and selected NPCs. SQL restores NPC slots before removing player metadata; failure rolls back the whole transaction. Custom NPCs referencing aliases must be remapped first or rollback is refused.

To turn NPC support on or off later, roll back to the pre-idle baseline and rebuild with or without `--include-npcs`. Do not apply an NPC-enabled bundle over an existing player-only installation.

## Upgrading older separate installations

Old bundles and receipts remain the recovery source for installations made with the former standalone NPC extra. Close clients and stop worldserver. Roll back later archive layers in reverse order: old NPC SQL/files, appearance if installed before NPCs, then the previous idle SQL/files. The shared bundle rollback helper still reads those receipts. Build and install the new combined idle bundle from the restored baseline, then reapply the pale-eye option if wanted. Preserve custom NPC alias references as described in the custom NPC guide.

No live installation is migrated automatically. The existing classless SD NPC installation remains on its previous bundle/receipt until deliberately upgraded.

## Validation

The scope retains its previous local SD file/database checks and original alias assignments. The combined installers add source, archive, file rollback and atomic SQL tests. Expanded-roster in-game visual and encounter acceptance remains separate; screenshots do not cover every NPC. The latest 149-template scope has not been installed on the HD realm. See [validation](../../VALIDATION.md).
