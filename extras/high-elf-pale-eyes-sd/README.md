# High Elf pale eyes (from NPCs) — SD

Adds NPC blue/violet iris details to the original green-eye face shading, with a subtle hue shift and the ordinary Blood Elf eye glow for both genders. Use this when keeping the base animations. The [neutral idle pose package](../high-elf-neutral-idle-pose-sd/README.md) already includes these eyes and glow.

![SD High Elf faces](../docs/images/sd-player-faces.jpg)

[More screenshots](../docs/SCREENSHOTS.md#sd) · [Choose extras](../README.md)

## Options

| Build option | Result |
|---|---|
| `--npc-eye-sets` | Two NPC eye sets across the ten existing facial features: 20 faces per gender, on each of the ten natural skin tones. Includes the ordinary Blood Elf glow and matching face selection filtering. |
| `--eye-glow-factor 0.5` | Optional: dims the ordinary glow to half its input strength. Omit for the accepted native strength (`1`). |

| Gender | Faces 1–10 | Faces 11–20 |
|---|---|---|
| Male | Male NPC blue eyes | Female NPC violet eyes |
| Female | Female NPC violet eyes | Male NPC blue eyes |

The two sets repeat the same facial features; only the eyes differ. The artwork covers the ten natural skin tones; other body palette entries retain their artwork. Glow strength is shared across the High Elf model family. Horde Blood Elf artwork, models and glow stay unchanged.

## Requirements

- Working base High Elf race on WoW 3.3.5a build 12340, with matching SD assets. Unsupported inputs are rejected against the [model](../shared-tools/neutral_lib/sd_appearance/model-profile.json) and [eye](../shared-tools/neutral_lib/sd_appearance/npc-eye-profile.json) profiles.
- Original SD green-eye face textures in your client archives; fingerprint-matched originals are used even if later patches contain larger copies.
- Python 3.8+ and the sibling `shared-tools/` folder.
- Access to the actual client `Data` and server `dbc` folders. Client/server High Elf face definitions must be compatible; differing source record IDs are aligned automatically.

Roll back an older eye package with its receipt before rebuilding. Do not stack this over the default idle package: the eye changes are already included. To switch from eyes-only to the full idle package, roll back this extra first.

## Installation

### 1. Open PowerShell and set paths

Open PowerShell in this folder, with `shared-tools/` beside it. Use the full repository download so the shared profiles are included. Confirm `python --version` reports Python 3.8 or newer. Replace these example paths with your own and keep this window open:

```powershell
$clientData = "C:\Games\WoW\Data"
$serverDbc = "D:\Realm\data\dbc"
$bundle = "D:\Work\high-elf-pale-eyes-sd"
$receipt = "D:\Backups\high-elf-pale-eyes-sd"
```

Use the actual client **Data** and server **dbc** folders. Bundle and receipt directories must be new and outside the installation folders.

### 2. Check and build

Run the check first and resolve any reported problem before building. These commands add both eye sets and the ordinary Blood Elf glow at native strength:

```powershell
python -B sd_appearance.py check --client-data "$clientData" --server-dbc "$serverDbc" --npc-eye-sets
python -B sd_appearance.py build --client-data "$clientData" --server-dbc "$serverDbc" --npc-eye-sets --output "$bundle"
```

The default glow multiplier is `1`; use a lower `--eye-glow-factor` only if you want a dimmer ordinary glow. Check/build do not change installed files; use a new output directory.

Default locale is enUS. The installer reads the existing archives and creates `patch-z.mpq`, or merges it if present. Use `--locale` for another language or `--base-patch` for another highest-priority global archive.

### 3. Back up, stop worldserver and install files

Back up the realm, close clients and stop worldserver. Install with a new receipt:

```powershell
python -B sd_appearance.py install --bundle "$bundle" --client-data "$clientData" --server-dbc "$serverDbc" --receipt "$receipt" --confirm-stopped
```

### 4. Apply SQL if generated

**Apply the entire `install.sql` file to the world database only if the bundle contains it.** Use script mode in a database client that supports `DELIMITER` and stored procedures. Keep worldserver stopped until verification is complete. On a fresh base race, this package creates independent High Elf models and includes the required world SQL. On a compatible installation that already has independent High Elf models, no new model-routing SQL is generated. Existing animations and portraits are preserved.

### 5. Verify and restart

Give every connecting client compatible generated data, then verify:

```powershell
python -B sd_appearance.py verify --bundle "$bundle" --client-data "$clientData" --server-dbc "$serverDbc"
```

After successful verification and any required SQL, restart worldserver and launch the client. Keep the bundle and receipt. File verification does not apply or verify SQL. Saved character appearances are not migrated.

## Rollback

If using a new PowerShell window, set `$receipt` to the saved receipt path first.

First return characters using faces 11–20 to faces 1–10. Undo later layers, close clients and stop worldserver:

```powershell
python -B sd_appearance.py rollback --receipt "$receipt" --confirm-stopped
```

If installation SQL was used, apply the receipt's `rollback.sql`. Restore matching files on other clients before restarting. To change options, roll back and rebuild from the preceding baseline.

[SQL instructions](../shared-tools/docs/SERVER-SQL.md) · [Recovery](../shared-tools/docs/ROLLBACK.md) · [Compatibility and checks](../VALIDATION.md)

GPL-2.0-only. Generated textures and game files are built locally, not included in the source release.
