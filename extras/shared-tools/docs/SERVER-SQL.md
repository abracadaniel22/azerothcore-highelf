# Server metadata SQL

The generated SQL is **not executed by Python**. Select your realm's world
database in your normal SQL client and apply the generated file with worldserver
stopped. Do not apply it to auth/characters/playerbots databases, and do not use
`mysql --force` or a GUI option that continues after errors.

Run the entire file in script mode, using a client that understands `DELIMITER`
and stored procedures. Executing only the selected statement is insufficient.

Requirements: MySQL/MariaDB support for stored procedures, SIGNAL and RESIGNAL;
InnoDB tables; permission to create/drop a temporary migration procedure and the
small persistent snapshot table. The supported AzerothCore schema has
`creature_model_info` columns DisplayID, BoundingRadius, CombatReach, Gender,
DisplayID_Other_Gender and VerifiedBuild, plus `creature_template_model` with
CreatureDisplayID for rollback reference checks. Other schemas require review.
Both migrations explicitly reject non-InnoDB metadata/snapshot tables before DML.

## Installation

`install.sql` creates `highelf_neutral_idle_state` if absent, snapshots the two new
model metadata rows and adds them to `creature_model_info` in a transaction.
Values are copied from native Blood Elf displays 15476/15475. Native records are
never modified. Opposite-gender links, when present, are remapped to the new pair;
other link values are preserved.

The script refuses occupied new IDs or an existing snapshot for those IDs. Its
exception handler rolls back the DML and reports the error. The new snapshot
table can remain empty after failure; its creation is DDL and is not rolled back.
No starting-zone, class, spell, racial, reputation, skill or character rows change.

After a successful application, inspect the two new `creature_model_info` rows
against `manifest.json` routing IDs and confirm their radius/reach/gender match
the native models. Keep the snapshot table for rollback.

## Recovery

`rollback.sql` requires the snapshot and exact unchanged new metadata. It refuses
new creature-template or other model-gender references to these IDs. It deletes
only the two extra metadata rows and their snapshot records; native models and
the base race remain. An empty snapshot table is deliberately retained.

The rollback file cannot inspect server/client DBC files or references in other
databases/external mods. Restore original DBC routing and extra archives on all
clients with worldserver stopped, and check other consumers before removing the
new model IDs. Never restart with mismatched client/server data.

If a migration CALL fails, stop and inspect the error; do not continue with the
installation. Its uniquely named `highelf_idle_install_<male>_<female>` or
`highelf_idle_rollback_<male>_<female>` procedure may remain because subsequent
statements were not executed. After confirming the transaction was rolled back,
remove only that generated procedure before retrying. A repeated successful
installation intentionally fails rather than overwriting another installation.

File recovery is independent: if SQL installation never succeeded, restore the
files with the receipt and skip SQL rollback. If SQL installation succeeded but
file recovery is interrupted, keep the realm stopped and finish file recovery
before applying SQL rollback. The Python receipt does not infer SQL status.
