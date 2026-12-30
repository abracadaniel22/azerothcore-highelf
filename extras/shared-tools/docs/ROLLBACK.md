# Rollback and interrupted file installation

Keep a normal realm backup in addition to the generated receipt. This tool's
receipt covers only affected client archives and server DBC files. It is
not a whole-realm database or character backup.

The installer validates all candidates, effective source payloads and original
destination hashes before changing files. It saves originals and a JSON journal
before installation. Each replacement and journal update uses a temporary file
and an atomic rename. Depending on the module, new archives are separate files or an existing global archive is merged. Unrelated archives are
never overwritten. Complete installation still requires operator-applied SQL.

## Normal recovery

1. Stop worldserver and close affected clients.
2. Run `neutral_idle.py rollback --receipt <receipt> --confirm-stopped`.
3. If the SQL migration succeeded, apply the receipt's `rollback.sql` to the same
   world database. If it never succeeded, skip that SQL step.
4. Remove the same dedicated archives from every other client, or run its own
   matching file recovery. Restore any independently changed routing data there.
5. Check model references, clear caches as directed by the base mod, restart and
   verify that High Elves and Blood Elves use their original standing animations.

Original backups are independent of build output. Recovery restores originals,
removes only newly created matching archive files and never deletes characters,
the High Elf base race, or unrelated files. The receipt remains for inspection.

## Interruption/conflicts

Recovery accepts each destination in its original state or its expected installed
state. This permits retry after a partial install or interrupted recovery. An
unexpected hash, missing original backup, changed backup or later modification
stops recovery **before** any restoration in that run. Preserve the receipt and
resolve the reported conflict manually; never edit journal hashes to force it.

If installation stopped while backing up, no game files were changed yet. If it
stopped while installing, the journal and originals cover the affected files.
The `completed` list is informational; recovery checks actual bytes rather than
assuming the last journal write completed before a crash.

The `--confirm-stopped` option is operator confirmation, not a process detector.
No client/server processes are killed. Do not install or restore while another
installer is editing the same files. Guarded hashes detect conflicts but cannot
provide filesystem-wide locking across unrelated tools.
