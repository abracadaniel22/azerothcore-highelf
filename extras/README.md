# High Elf visual extras

Changes the High Elf standing animation to the Night Elf's to separate them from the Blood Elves, inspired by their Vanilla Night Elf-based models.
Package adds optional NPC-style eyes (available as a standalone extra as well). SD uses green-base face shading and ordinary Blood Elf glow; HD retains reduced blue glow.

Install the [base High Elf race](../README.md#installation) first, then choose the extras matching your client's **SD or supported HD models**. 
These installers use your existing assets; they do not supply an HD model pack.

| Extra | SD | HD |
|---|---|---|
| Neutral idle + eye update | [Install](high-elf-neutral-idle-pose-sd/README.md) | [Install](high-elf-neutral-idle-pose-hd/README.md) |
| Eye-only update| [Install](high-elf-pale-eyes-sd/README.md) | [Install](high-elf-pale-eyes-hd/README.md) |

| SD | HD |
|---|---|
| ![SD High Elves and Blood Elves](docs/images/sd-blood-elf-comparison.jpg) | ![HD High Elves and Blood Elves](docs/images/hd-blood-elf-comparison.jpg) |

[More screenshots](docs/SCREENSHOTS.md)

## Choose your setup

- **Full idle package:** install the matching idle extra for the pose, both NPC eye sets, and the matching SD or HD glow.
- **Players and NPCs:** include `--include-npcs` to apply the idle pose change to applicable High Elf NPCs.
- **Pale eyes only:** install the matching pale-eye skin sets extra; no change to animations.
- Choose SD or HD to match your client.

Keep [shared-tools/](shared-tools/README.md) beside your selected folders. Requirements are WoW 3.3.5a build 12340, Python 3.8+ and the supported model profiles. Blood Elves and racial gameplay remain unchanged.

## Installation essentials

Each module README has the commands. Build into a new directory, then close clients and stop worldserver before installing. Idle requires its generated world SQL; pale eyes requires SQL only when the bundle includes it. Verify before restarting, and give every connecting client compatible generated data.

Keep the installation receipt. To change options, roll back to the preceding baseline and rebuild. If replacing an eye-only installation with the full idle package, roll back the eye-only package first.

SD idle creates global and locale archives; HD idle creates or merges `patch-z.mpq`. The eye-only installer uses `--base-patch` to select a different supported global archive if needed.

[SQL](shared-tools/docs/SERVER-SQL.md) · [Recovery](shared-tools/docs/ROLLBACK.md) · [Older NPC installations](shared-tools/npc-idle/README.md#upgrading-older-installations) · [Compatibility and checks](VALIDATION.md)

## Other upstream extras

[Individual progression](mod-individual-progression/README.md) · [Arcane Torrent for warriors](arcane-torrent-warrior/README.md) · [Combined progression/Arcane Torrent](individual-progression-and-arcane-torrent/README.md)
