# Shared tools

Required helpers for the High Elf idle and pale-eye installers. Keep this folder beside whichever extras you use; it is not a separate game patch.

```text
extras/
  shared-tools/
  high-elf-neutral-idle-pose-sd/  # choose SD or HD
  high-elf-neutral-idle-pose-hd/
  high-elf-pale-eyes-sd/          # optional, matching your models
  high-elf-pale-eyes-hd/
```

Python 3.8+ and the standard library are sufficient. No package installation is needed.

## Recovery

Use each extra's rollback command and retain its receipt. For older standalone NPC installations, the shared file helper is available from this folder:

```text
python -B bundle_tool.py rollback --receipt "D:/Backups/receipt" --confirm-stopped
```

Close clients and stop worldserver first. Apply the receipt's rollback SQL if installation SQL was used. Undo later layers before earlier ones.

[SQL instructions](docs/SERVER-SQL.md) · [Recovery details](docs/ROLLBACK.md)

## Development

Run `python -B extras/run_checks.py` from the repository root. Local asset/database tests are optional; see [validation](../VALIDATION.md).

[GPL-2.0-only](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md). Generated game assets, receipts and credentials are not release contents.
