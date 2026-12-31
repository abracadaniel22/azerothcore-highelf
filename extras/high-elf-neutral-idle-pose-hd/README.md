# High Elf neutral idle pose — HD

Adapts Night Elf standing animations to the High Elf race, giving both genders a distinct silhouette from Blood Elves. Inspired by Vanilla High Elves, which used modified Night Elf models and animations.

Includes both pale NPC-derived eye sets and 40% blue glow by default. High Elf anatomy, other animations and gameplay stay intact; Horde Blood Elves are unaffected.

![HD High Elves and Blood Elves](../docs/images/hd-blood-elf-comparison.jpg)

| | |
|---|---|
| ![HD male character creation](../docs/images/hd-character-male.png) | ![HD female character creation](../docs/images/hd-character-female.png) |

[More screenshots](../docs/SCREENSHOTS.md#hd) · [Choose extras](../README.md)

## Requirements

- Working [base High Elf race](../../README.md), WoW 3.3.5a build 12340 and the supported [HD model pack](https://github.com/heyitsbench/mod-worgoblin/releases/tag/hd-patch) matching the [profile](profile.json).
- The upstream eleven-race setup, including High Elves. Additional playable-race mods are unsupported.
- Python 3.8+ and the sibling `shared-tools/` folder.
- Access to the client `Data` folder, server `dbc` folder and world database. No core rebuild is needed after the base race is installed.

Start from the base High Elf installation. Roll back an existing idle/model-isolation installation before rebuilding. The separate [pale-eye extra](../high-elf-pale-eyes-hd/README.md) is for users who want eyes without the idle.

## Installation

### 1. Prepare the base race

Install the base High Elf race and matching HD assets first. Confirm that a High Elf can enter the world. If upgrading an existing idle installation, follow the [upgrade instructions](../shared-tools/npc-idle/README.md#upgrading-older-installations) before continuing.

### 2. Open PowerShell and set paths

Keep `shared-tools/` beside this folder. Use the full repository download so the shared profiles are included. Confirm `python --version` reports Python 3.8 or newer. Open PowerShell in `high-elf-neutral-idle-pose-hd`. Replace the following example paths with your own, then run:

```powershell
$clientData = "C:\Games\WoW\Data"
$serverDbc = "D:\Realm\data\dbc"
$bundle = "D:\Work\high-elf-idle-hd"
$receipt = "D:\Backups\high-elf-idle-hd"
```

`$clientData` is the client's **Data** folder; `$serverDbc` is the server's actual **dbc** folder. Choose new bundle and receipt directories outside the client/server folders. Keep this PowerShell window open for the remaining commands.

### 3. Check compatibility

```powershell
python -B hd_idle.py check --client-data "$clientData" --server-dbc "$serverDbc" --include-npcs
```

If the check fails, resolve the reported problem before continuing.

### 4. Build the package

```powershell
python -B hd_idle.py build --client-data "$clientData" --server-dbc "$serverDbc" --output "$bundle" --include-npcs
```

Check/build leave the installation unchanged. The package includes both genders' neutral idle, both NPC eye sets, 40% glow and the [149 reviewed NPC templates](../shared-tools/npc-idle/README.md).

Remove `--include-npcs` from both commands for players only. Add `--keep-base-appearance` to both for original eyes and glow. Use `--eye-glow-factor` to choose another glow strength.

The installer reads the existing archive stack and creates `patch-z.mpq`, or merges it if present. A pre-merged client is not required.

### 5. Back up and stop the game

Back up the realm's world database, close affected clients and stop worldserver. Keep worldserver stopped until the SQL and verification steps are complete.

### 6. Install the files

```powershell
python -B hd_idle.py install --bundle "$bundle" --client-data "$clientData" --server-dbc "$serverDbc" --receipt "$receipt" --confirm-stopped
```

This installs client/server files and saves their backups in `$receipt`. It does not execute database changes.

### 7. Apply the world SQL

Open `install.sql` inside `$bundle` in your database client and execute the **entire file** (not a selected statement) against this realm's **world database**. Use script mode in a client that supports `DELIMITER` and stored procedures. This covers players and NPCs together when selected. Do not use the auth or character database. If SQL fails, keep worldserver stopped and follow the [recovery instructions](../shared-tools/docs/ROLLBACK.md).

### 8. Verify and restart

```powershell
python -B hd_idle.py verify --bundle "$bundle" --client-data "$clientData" --server-dbc "$serverDbc"
```

After successful SQL installation and file verification, give every connecting client compatible generated archives, then restart worldserver and launch the client. Build separately for differently modified clients. File verification does not verify SQL completion.

Keep `$bundle` and `$receipt` for rollback.

## Rollback or change options

If using a new PowerShell window, set `$receipt` to the saved receipt path first. Undo any later layers first. If characters use added faces 11–20, return them to faces 1–10 before removing the eye choices. Close clients and stop worldserver, then:

```powershell
python -B hd_idle.py rollback --receipt "$receipt" --confirm-stopped
```

Apply that receipt's `rollback.sql` if installation SQL was used, and restore the matching files on other clients before restarting. Keep receipts for recovery. To change options, rebuild from the restored baseline.

[Older separate NPC installations](../shared-tools/npc-idle/README.md#upgrading-older-installations) · [Recovery](../shared-tools/docs/ROLLBACK.md) · [Compatibility and checks](../VALIDATION.md)

GPL-2.0-only. Build from your own client assets; generated game files are not included in the source release.

The idle package already includes the pale-eye changes. Do not install the separate eye package on top of the default idle build.
