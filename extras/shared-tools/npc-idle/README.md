# Optional NPC neutral idle

Give the neutral High Elf stance to [149 reviewed NPC templates](ROSTER.md), including Silver Covenant, Highvale and other confirmed High Elves. Outfits, voices and behavior stay unchanged. Mixed-race templates change only their High Elf variants; legacy and unique models are excluded.

| | |
|---|---|
| ![High Elf NPCs](../../docs/images/npc-theine-brightsong.jpg) | ![Highvale Marksman](../../docs/images/npc-highvale-marksman.jpg) |

[More screenshots](../../docs/SCREENSHOTS.md#npcs)

## Install

Add `--include-npcs` to the check/build commands in either the [SD](../../high-elf-neutral-idle-pose-sd/README.md) or [HD](../../high-elf-neutral-idle-pose-hd/README.md) idle installer. Omit it for players only.

NPC support uses the same bundle, world SQL and receipt as the player idle. Follow that installer's normal installation and rollback steps. To change the option later, undo later appearance layers, roll back idle and rebuild.

Default NPC aliases are 60000–60163. Use `--npc-alias-start` for another free range. The [custom NPC guide](COVERAGE.md) explains how to use the generated `npc_aliases` map. Remap custom NPCs using those aliases before rollback.

## Upgrading older installations

If you installed the former standalone NPC extra, undo it with its saved SQL and the [shared rollback helper](../README.md#recovery), then roll back appearance/idle layers in reverse installation order. Build the new combined idle bundle from the restored baseline. Keep the old receipts; existing installations are not migrated automatically.

[Exact scope](scope.json) · [Roster](ROSTER.md) · [SQL and recovery](../docs/ROLLBACK.md) · [Compatibility and checks](../../VALIDATION.md)
