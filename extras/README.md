# High Elf visual extras

Give High Elves a distinct silhouette with Night Elf standing animations, inspired by their Night Elf-based Vanilla models. Add pale NPC-style eyes separately if wanted.

Install the [base High Elf race](../README.md#installation) first, then choose the extras matching your client's **SD or supported HD models**. These installers use your existing assets; they do not supply an HD model pack.

| Extra | SD | HD |
|---|---|---|
| Neutral idle pose, both genders | [Install](high-elf-neutral-idle-pose-sd/README.md) | [Install](high-elf-neutral-idle-pose-hd/README.md) |
| High Elf pale eyes from NPCs | [Install](high-elf-pale-eyes-sd/README.md) | [Install](high-elf-pale-eyes-hd/README.md) |

| SD | HD |
|---|---|
| ![SD High Elves and Blood Elves](docs/images/sd-blood-elf-comparison.jpg) | ![HD High Elves and Blood Elves](docs/images/hd-blood-elf-comparison.jpg) |

[More screenshots](docs/SCREENSHOTS.md)

## Choose your setup

- **Idle only:** install the matching neutral-idle extra. Eye choices and glow stay unchanged.
- **Players and NPCs:** add `--include-npcs` to the idle check/build commands. This includes the [149 reviewed High Elf NPC templates](shared-tools/npc-idle/README.md), retaining outfits, voices and behavior.
- **Pale eyes only:** install the matching pale-eye extra; it keeps your current animations.
- **Both:** install idle first, then pale eyes. Choose SD or HD for each, not both versions.

Keep [shared-tools/](shared-tools/README.md) beside your selected folders. Requirements are WoW 3.3.5a build 12340, Python 3.8+ and the supported model profiles. No classless module is required. Blood Elves and racial gameplay remain unchanged.

## Installation essentials

Each module README has the commands. Build into a new directory, then close clients and stop worldserver before installing. Idle requires its generated world SQL; pale eyes requires SQL only when the bundle includes it. Verify before restarting, and give every connecting client compatible generated data.

Keep a separate receipt for each extra. Roll back in reverse order: pale eyes, then idle. To change options or add idle after a pale-eye installation, roll back to the preceding baseline and rebuild.

SD idle creates global and locale archives; HD idle normally merges `patch-z.mpq`. When adding pale eyes after SD idle, select its generated global archive with `--base-patch`.

[SQL](shared-tools/docs/SERVER-SQL.md) · [Recovery](shared-tools/docs/ROLLBACK.md) · [Older NPC installations](shared-tools/npc-idle/README.md#upgrading-older-installations) · [Compatibility and checks](VALIDATION.md)

## Other upstream extras

[Individual progression](mod-individual-progression/README.md) · [Arcane Torrent for warriors](arcane-torrent-warrior/README.md) · [Combined progression/Arcane Torrent](individual-progression-and-arcane-torrent/README.md)
