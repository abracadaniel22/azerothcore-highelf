# Shared tooling for the optional High Elf extras

This source-only library provides WotLK MPQ/DBC/model readers, animation preservation checks, model-routing helpers, world SQL generation, and guarded file installation/rollback. It also owns the shared SD/HD appearance installation, eye generation and opacity controls. It has no dependency on the SD, HD idle, HD appearance, or NPC modules and does not apply a game patch by itself.

Keep this directory beside the selected extra:

```text
extras/
  shared-tools/
  sd-high-elf-neutral-idle-pose/  # choose SD
  hd-high-elf-neutral-idle-pose/  # or choose HD
  hd-high-elf-pale-eyes/          # optional HD eyes; works without idle
  sd-high-elf-pale-eyes/          # optional SD eyes; choose the matching profile
```

SD uses its own `sd_lib` transformations and profile. HD uses its own transformations and profile. Optional NPC routing lives in `neutral_lib/npc_idle.py` with the reviewed scope in `npc-idle/`. Both idle installers include it through `--include-npcs`; it is not a separate game patch or entrypoint.

All Python code uses the Python 3.8+ standard library. Entrypoints resolve this sibling directory relative to their own paths; no global Python package installation is needed. Missing shared files should be resolved by restoring this directory from the same source release.

## Checks

From the repository root:

```text
python -B extras/run_checks.py
```

This runs the shared (including NPC), SD idle/eyes, HD idle/eyes and module-layout test suites. Local asset/database checks are opt-in through the documented environment variables; skips are reported rather than counted as runtime validation. No live realm settings are changed by the default source checks.

## Shared file operations

The HD idle entrypoint uses `neutral_lib.native` for global-first archive priority, dependency validation, installation receipts, and effective payload checks. `neutral_lib.install` also supports the SD locale/global archive layout. Existing format-1 receipts and older HD bundle markers remain readable.

For native-priority HD bundles, the shared command is available directly:

```text
python -B bundle_tool.py verify --bundle "D:/Work/bundle" --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc"
python -B bundle_tool.py rollback --receipt "D:/Backups/receipt" --confirm-stopped
```

Close affected clients and stop worldserver before changing installed files. SQL is always a separate operator step: select the world database, inspect/apply the generated installation or rollback SQL, and retain receipts and SQL snapshots. File verification does not establish SQL completion or visual acceptance. Later file layers must be undone in reverse order before restoring older receipts.

The shared package includes [GPL-2.0-only license text](LICENSE) and [third-party attribution](THIRD_PARTY_NOTICES.md). No proprietary game assets, executable patches, database credentials, or gameplay modules are included.
