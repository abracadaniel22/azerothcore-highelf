# Choose your optional High Elf extras

Install and test the [base High Elf race](../README.md#installation) first: character creation, world entry and normal play must work before adding extras. The base retains Blood Elf-derived models/animations and the module's classes, Human starting zone and racial functionality. These extras require no classless gameplay module.

**SD and HD refer to the models already installed in your client.** These source installers do not upgrade SD models to HD. Choose the matching profile, not both. HD support is limited to the fingerprinted converted pack, not every HD pack.

## Pick the parts you want

| I want… | SD client | Supported HD client | Dependency |
|---|---|---|---|
| Neutral standing motion for both genders and unit-frame portrait framing | [SD idle](neutral-standing-idle/README.md) | [HD idle](hd-neutral-standing-idle/README.md) | Working base race and matching models |
| Blue-eye filtering, two NPC-inspired eye sets and/or reduced glow, keeping my current animations | [SD pale eyes](sd-high-elf-pale-eyes/README.md) | [HD pale eyes](hd-high-elf-pale-eyes/README.md) | Idle is not required |
| Selected High Elf NPCs to use my installed High Elf stance, retaining outfits, voices and behavior | [NPC routing](high-elf-npc-idle/README.md) | [NPC routing](high-elf-npc-idle/README.md) | Compatible independent idle models already installed |
| No visual changes | Keep the base mod | Keep the base mod | No extras |

Idle and portrait framing are one package. Player eyes/glow are a separate package. NPC routing is another package and adds no player customization choices. Each covers both genders. Horde Blood Elf models and appearances remain unchanged.

### SD and HD previews

| Original SD assets | Supported HD assets |
|---|---|
| ![SD Blood Elves left and modified High Elves right](docs/images/sd-blood-elf-comparison.jpg) | ![HD Blood Elves left and modified High Elves right](docs/images/hd-blood-elf-comparison.jpg) |

[More screenshots](docs/SCREENSHOTS.md)

Keep [shared-tools/](shared-tools/README.md) beside each selected module, from the same source revision. It is a source dependency, not a game patch. HD does not require the SD installer source, or vice versa.

## Player appearance choices

Neither default idle installer enables eye filtering or reduced glow. Without an appearance extra, the base installation's skin/face choices and glow stay as they are.

| Appearance build option | Result |
|---|---|
| `--blue-eyes` | Selects existing blue-eyed face records; retains the body-skin palette. |
| `--npc-eye-sets` | Includes blue-eye filtering. Gives each gender two banks of the same ten facial features: 20 faces on each of the ten natural skin tones. |
| `--eye-glow-factor 0.4` | Multiplies the currently installed blue glow opacity by 0.4. Omit to keep the current glow. |

With NPC eye sets, male faces 1–10 use male NPC eyes and 11–20 use adapted female NPC eyes. Female faces 1–10 use female NPC eyes and 11–20 use adapted male NPC eyes. The banks differ in painted iris/sclera artwork, not independently selectable glow strength. Pale/DK skin indices outside the ten natural tones are not converted. These are eye-region conversions, not whole NPC face/body skins.

Choose at least one appearance option. For example, `--npc-eye-sets` keeps the installed glow; add `--eye-glow-factor 0.4` only if a further reduction is wanted. Reductions compound if applied again. Saved character appearances are not migrated.

For new installations, prefer standalone appearance after default idle. Older integrated HD idle appearance flags remain supported, but do not apply the same eye options through both routes.

## Installation order

1. Install the working base race and intended SD or supported HD assets.
2. Install the matching **default idle**, if wanted. Leave its appearance flags off when using a separate appearance package.
3. Install matching **appearance**, if wanted. Skip step 2 to keep base animations.
4. Install **NPC routing**, if wanted, after the compatible independent idle models and any appearance layer. Its current scope is 149 templates; only eligible High Elf slots change in mixed-race templates.

Follow each linked module's check/build/install/verify commands. Build against the preceding installed layer, not an earlier baseline. Use separate output directories and receipts. To add idle later to an appearance-only model-isolation installation, roll back appearance first, then rebuild in the order above.

### Archive layout matters

The SD idle builder creates new global and locale archives above its input stack and refuses a full `Z` stack. Appearance installers merge a selected global archive (default `patch-z.mpq`); `--base-patch` can select another supported archive owning the required routing data. NPC routing currently requires merged global `patch-z.mpq` containing the effective display table and preserves an existing matching SD locale mirror.

**A fresh SD idle build is not automatically ready for the NPC installer.** The tested SD NPC layout was already merged into global `patch-z.mpq` and its matching locale mirror. Other layouts need archive-ownership and merge review; this package provides no automatic SD consolidation step. Do not rename or overwrite unrelated archives as a shortcut. Read the module requirements before building.

## Client, server and SQL

These are realm-admin installations. Generated client data and the server's actual `dbc` directory must agree. Python check/build reads local assets and does not apply database changes.

| Extra | Client changes | Server DBC changes | World SQL |
|---|---|---|---|
| SD/HD idle | Independent High Elf models, routing and portrait framing | Matching race/display/model tables | Required |
| Appearance: eye choices only | Face artwork/selection | Matching appearance table | Not required |
| Appearance: reduced glow | High Elf-only opacity; isolates models if still shared | Routing tables only when new isolation is needed | Only if the bundle contains `install.sql` |
| NPC routing | Alias display records using installed idle models | Matching display table | Required |

Close clients and stop worldserver for installation. Back up the world database, inspect the manifest/SQL, install files, apply required `install.sql` to the **world database**, and verify before restarting. File verification does not prove SQL completion. Every connecting client needs compatible data; rebuild for differently modified archives instead of overwriting unrelated changes.

Keep receipts. Roll back layers in reverse order: NPC → appearance → idle, with corresponding rollback SQL when installation SQL was used. Before removing eye sets, return characters using faces 11–20 to faces 1–10 while those records exist. Full steps are in each module README and the [recovery notes](shared-tools/docs/ROLLBACK.md).

## Compatibility and testing status

WoW 3.3.5a build 12340 only, Python 3.8+, local assets and matching pinned model profiles. No core rebuild is needed for these visual extras after the base race is installed. Unsupported model inputs are rejected.

The 149-template NPC expansion is installed and structurally/database-checked on the local **SD classless** realm. The HD realm retains its earlier NPC installation; the 149-template scope has not been installed there. Expanded-roster visual/encounter acceptance remains pending. See [validation](VALIDATION.md) for completed checks and limits.

Run `python -B extras/run_checks.py` from the repository root for source checks. Generated MPQ/DBC/model/texture assets, receipts and database backups stay out of the source release.

## Other upstream extras

[Individual progression](mod-individual-progression/README.md), [Arcane Torrent for warriors](arcane-torrent-warrior/README.md), and [combined progression/Arcane Torrent](individual-progression-and-arcane-torrent/README.md) remain separate choices with their own instructions.
