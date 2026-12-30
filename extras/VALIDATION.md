# Validation of the optional extras

The cleanup was checked against compact local asset fixtures and isolated test databases. No live realm, client installation, account permissions, character data, or classless gameplay files were modified by these checks.

- Shared tools: 22 tests, including transactional SQL guards and interrupted-file recovery.
- SD: 7 tests with the supported local assets supplied, covering every standing variant, ears/jaw, body mapping, preservation checks, deterministic builds, and staged file install/rollback.
- HD: 6 tests with local assets supplied, covering default and optional eye settings, native-priority install/rollback, hair-loop continuity, portrait preservation, grounded feet and leg lengths.
- NPC: 6 source tests plus 4 opt-in disposable-database tests. The full 50-template scope also passed a compact real-asset bundle build/install/verify/exact-rollback check and SQL tests using original local NPC metadata.
- Module layout: each entrypoint starts with only its own module and shared-tools present, from a different working directory.

The SD and HD MPQ/server-DBC outputs before and after the shared-tooling refactor were byte-for-byte identical. Unrelated archive payloads, non-standing animation sequences, geometry/skinning and equipment attachment bindings were preserved. Optional HD blue-eye filtering and reduced glow were checked separately. The original 27 NPC aliases retain their IDs in the expanded scope.

## Repeating checks

Run `python -B extras/run_checks.py` from the repository root. Source checks need no assets or database. Missing optional inputs produce explicit skips; skipped checks are not runtime acceptance.

Optional environment variables:

| Suite | Inputs |
|---|---|
| Shared and NPC SQL | `NEUTRAL_IDLE_MYSQL`, `NEUTRAL_IDLE_MYSQL_DEFAULTS` (operator-owned client defaults file) |
| SD model/bundle checks | `NEUTRAL_IDLE_CLIENT_DATA`, `NEUTRAL_IDLE_SERVER_DBC` |
| HD bundle checks | `HIGH_ELF_HD_CLIENT_DATA`, `HIGH_ELF_HD_SERVER_DBC`, `HIGH_ELF_HD_BUNDLES` (JSON array of built bundle paths) |
| HD male hair | `HIGH_ELF_HD_MALE_MODEL` |
| HD female hair | `HIGH_ELF_HD_FEMALE_MODEL`, `HIGH_ELF_HD_FEMALE_BASELINE` |
| HD stance | `HIGH_ELF_HD_STANCE_MODEL`, `HIGH_ELF_HD_STANCE_BASELINE` |

Use compact, compatible fixtures for integration tests; the SD integration test copies supplied fixture directories. Never distribute generated fixtures or credentials. SQL tests create and drop only their own randomly named test schemas; the test user needs permission for that. Hair/stance baselines must match the documented pinned rig and the preceding accepted correction.

## Runtime limits

The author previously accepted the HD player appearance in game. The refactor produces the same game payload bytes and does not change approved poses or appearance defaults. Structural checks support preservation of combat/casting/movement and equipment bindings; they do not simulate every rendered armor combination or scripted encounter.

The newly expanded NPC roster has not received live in-game visual acceptance. Representative checks remain appropriate for outfits, voices, mounted characters, and Arelas's Trial of the Champion transformation. Legacy/unique meshes and unconfirmed identities are excluded. SD NPC integration is not yet validated. A fresh standalone SD realm/client visual acceptance pass was not performed during this cleanup.

The previously reported HD texture allocation crash remains unresolved; no stability fix is claimed. The extras do not change the executable, interface-integrity checks, classes, starting zones, racials or gameplay. The Common-language compatibility correction and the author's local ten-skin configuration remain separate from these installers.
