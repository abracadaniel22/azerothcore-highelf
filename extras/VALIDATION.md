# Validation of the optional extras

Current SD appearance uses original green-eye face shading with NPC blue/violet iris details and the ordinary Blood Elf glow at native strength. Earlier SD reduced-blue-glow results below describe superseded builds. HD appearance remains unchanged.

## SD green-base eyes and ordinary glow

Both SD installers now generate the accepted green-base blue/violet eye artwork for both genders. Their 800 textures and eight eye-glow skin files match the accepted classless client byte-for-byte. The ordinary Blood Elf eye geometry, texture and native opacity replace the alternate glow binding on isolated High Elf models; body/equipment sections and original Blood Elf assets are preserved. HD behavior is unchanged.

Original 128-pixel artwork is selected by fingerprint across local archives, including when later patches shadow it with larger textures. These source records are rechecked before file installation. No game artwork is included in the source release.

Fresh full-idle/NPC and pale-eye packages passed command-line file installation, generated SQL installation in disposable databases, verification and exact file/database rollback. An older eye package is refused until rollback; rollback followed by replacement installation passed. Layering the pale-eye package over pose-only isolated models generated no new model-routing SQL, preserved both model files and cameras exactly, and rolled back both layers exactly. Optional dimming scales only the ordinary opacity channel. HD retained-bundle artwork/model and install/rollback regression checks also passed.

The accepted live client was read only during these release checks; no live installation or realm changed and nothing was pushed. Earlier SD reduced-blue-glow sections below are historical.

## Historical validation

The cleanup was checked against compact local asset fixtures and isolated test databases. No live realm, client installation, account permissions, character data, or classless gameplay files were modified by these checks.

- Shared tools: 22 tests, including transactional SQL guards and interrupted-file recovery.
- SD: 7 tests with the supported local assets supplied, covering every standing variant, ears/jaw, body mapping, preservation checks, deterministic builds, and staged file install/rollback.
- HD: 6 tests with local assets supplied, covering default and optional eye settings, native-priority install/rollback, hair-loop continuity, portrait preservation, grounded feet and leg lengths.
- HD NPC eye sets: 8 source guard tests and 1 opt-in accepted-appearance regression. All 600 generated face textures match the accepted local in-game versions byte-for-byte; both genders have twenty selectable faces on each of the ten natural skin tones in client and server tables. The combined eye/glow bundle passed compact install, native-priority verification, later-edit rollback refusal and exact rollback. A fresh default build remains byte-identical to the preceding installer output.
- Standalone HD appearance: 5 routing/option guard tests plus a compact local integration test covering base-animation glow, glow layered over default HD idle, and eye sets alone without model isolation/SQL. Installation, effective payload checks, server-dependency refusal and exact rollback passed. Bone animation records, geometry, attachments and portrait records remained unchanged. The shared eye tests now live with this appearance module; all 15 appearance tests passed with local inputs enabled. The default idle archive/server DBCs remained byte-identical after separating the shared appearance code.
- NPC: 6 source tests plus 4 opt-in disposable-database tests. The full 50-template scope also passed a compact real-asset bundle build/install/verify/exact-rollback check and SQL tests using original local NPC metadata.
- Standalone SD appearance: 3 source guard tests plus 1 local asset test passed. The 800 native-resolution upper/lower face textures preserve original BLP headers/layout and all decoded pixels outside the painted eye openings. Both genders receive twenty faces per natural skin, with 200 added records in free selectable IDs below 30000. Existing global/locale archive payloads change only at `CharSections.dbc`; models, portraits, animations and classless gameplay data remain byte-identical. All 240 first-three-face prototype textures match the corresponding full-set outputs. Shared install/verify, changed-baseline refusal and exact rollback passed for the SD global/locale pair, alongside both HD control cases. The matching SD server tables were an offline fixture extracted from the client; compatibility with the running realm was not tested. In-game visual acceptance remains pending.
- Module layout: each entrypoint starts with only its own module and shared-tools present, from a different working directory.
- HD female shoulders: the new local regression passed every sampled key/end point across all four standing variants, checking forward placement, calibrated anatomical planes, unchanged posed clavicle/arm lengths, hand orientation, other bones, camera and glow records. Female hair/portrait and grounded-stance regressions also passed. A female-M2-only HD client update was installed and verified with every other archive payload unchanged; visual review remains pending. This is an intentional pose change after the earlier tooling-only byte-identity checks.
- HD final female arm hang: six degrees of chest-relative inward rotation passed 16 ms sampling across all four standing variants. Shoulder locations, upper/forearm lengths and elbow bend remained unchanged; the existing model prefix differs only at two rotation-wrapper pointers. Female hair/portrait/feet checks passed, the release installer reproduced the exact candidate, and a fresh reduced-glow bundle passed guarded install/verify/exact-rollback with unchanged male output. The female-only client update was installed and verified; in-game visual acceptance is pending.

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
| HD female shoulders | `HIGH_ELF_HD_FEMALE_SHOULDER_MODEL`, `HIGH_ELF_HD_FEMALE_SHOULDER_BASELINE`, `HIGH_ELF_HD_FEMALE_SHOULDER_NATIVE`, `HIGH_ELF_HD_FEMALE_SHOULDER_DONOR` |
| HD preceding female arm relaxation | `HIGH_ELF_HD_FEMALE_ARM_MODEL`, `HIGH_ELF_HD_FEMALE_ARM_BASELINE` |
| HD final right-arm accepted-model regression | `HIGH_ELF_HD_RIGHT_ARM_CASE` (JSON file with native, donor, baseline, accepted and skin file paths) |
| HD accepted eye textures | `HIGH_ELF_HD_EYE_BUNDLE` (generated bundle directory), `HIGH_ELF_HD_ACCEPTED_EYES` (locally retained accepted prototype MPQ) |
| Standalone SD/HD appearance installation | `HIGH_ELF_HD_APPEARANCE_CASES` (JSON array of objects with `bundle`, `client_data`, `server_dbc`) |
| Standalone SD appearance textures | `HIGH_ELF_SD_EYE_BUNDLE`, `HIGH_ELF_SD_CLIENT_DATA` |

Use compact, compatible fixtures for integration tests; the SD integration test copies supplied fixture directories. Never distribute generated fixtures or credentials. SQL tests create and drop only their own randomly named test schemas; the test user needs permission for that. Hair/stance baselines must match the documented pinned rig and the preceding accepted correction.

## Runtime limits

The author previously accepted the HD player appearance in game. The refactor produces the same game payload bytes and does not change approved poses or appearance defaults. Structural checks support preservation of combat/casting/movement and equipment bindings; they do not simulate every rendered armor combination or scripted encounter.

The newly expanded NPC roster has not received live in-game visual acceptance. Representative checks remain appropriate for outfits, voices, mounted characters, and Arelas's Trial of the Champion transformation. Legacy/unique meshes and unconfirmed identities are excluded. The earlier classless SD NPC installation passed the 50-template/81-slot scope checks, display preservation, global/locale file install/verify/exact rollback and guarded database checks; the installed realm restarted successfully. SD NPC visual acceptance remains pending. A fresh standalone SD realm/client visual acceptance pass was not performed during this cleanup.

The previously reported HD texture allocation crash remains unresolved; no stability fix is claimed. The extras do not change the executable, interface-integrity checks, classes, starting zones, racials or gameplay. The Common-language compatibility correction and the author's local ten-skin configuration remain separate from these installers.

The classless SD live NPC installation additionally confirmed all 68 alias metadata copies, all 81 unchanged non-display slot properties and byte-identical original NPC template/behavior exports. The running worldserver uses the dedicated SD data directory. PARTY's existing level-3 Administrator access was verified without changing account permissions. No changes were pushed.

## Latest placed-NPC scope and release parity

The current NPC source scope is 149 templates, 195 selected model slots and 164 display aliases. It adds exactly 99 statically placed candidates to the previous 50 and excludes the 14 recommended candidates without static placements. All ten source/disposable-database checks passed; offline file installation, effective payload verification and exact rollback passed. Live classless SD installation verified all NPC template/behavior rows, all unselected slots, other selected-slot properties and original model metadata unchanged. The classless realm restarted successfully. This expansion has not been installed on the HD realm and has no new full in-game visual/encounter acceptance.

The accepted local HD right-arm-only B correction is now generated by the source installer. Both the correction and a fresh combined eye/glow build reproduce the accepted female model byte-for-byte (SHA-256 `07c526ca65d1308421ff7c4ab87ecff678a849c5412e5dcae8d41885bc91019e`). Its reference uses original local assets rather than a redistributed prepared model. Only the right upper-arm/forearm standing rotations replace the preceding pose; shoulders and the opposite arm remain unchanged.

## Final right-arm release checks

Fresh default and combined NPC-eye/reduced-glow HD bundles build successfully. The combined build's male and female M2s are byte-identical to the current installed HD models, including the accepted right-arm-only female refinement. The accepted-model regression additionally checks that only the two right-arm rotation wrapper pointers change in the preceding model prefix, with unchanged shoulders/opposite arm and preserved segment lengths across all four standing variants.

Fresh-bundle installation, effective payload checks, later-edit rollback refusal and exact rollback passed in compact fixtures. Current generated male/female hair loop and portrait checks and grounded stance/length checks passed; the preceding shoulder and six-degree baseline-arm stages also passed their retained regressions. These checks do not add new live encounter or expanded-NPC visual acceptance. No live installation was changed by this release preparation.

The final local matrix completed all 70 distinct checks: shared 22, SD idle 7, HD idle/right arm 11, HD appearance 15, SD appearance 4, NPC 10 and module layout 1. Five retained HD motion checks ran separately with their stage-specific fixtures. All passed, including original 16- and 50-template alias stability and isolated SQL install/rollback. All 600 HD eye textures match the accepted artwork; the SD 800-texture preservation check passed. The repository contains no generated game/test assets beyond the documentation screenshots.

## Combined optional NPC routing

The SD/HD idle source folders are now `high-elf-neutral-idle-pose-sd` and `high-elf-neutral-idle-pose-hd`. NPC routing is selected with `--include-npcs` in either installer and stored under shared tooling rather than a separate extra. Player-only remains the default. The combined bundle comparison verifies unchanged models/textures and original display rows, 164 NPC aliases, matching output archives and exact file rollback for both profiles. NPC SQL tests additionally verify that a failed install or rollback restores the entire player/NPC transaction. The previous runtime scope and live-installation limits remain unchanged; no live client or realm was upgraded by this restructuring.

Set `HIGH_ELF_COMBINED_IDLE_CASES` to a JSON array of local cases with `profile` (`SD`/`HD`), `bundle`, `plain` (player-only comparison bundle), `client_data` and `server_dbc` to repeat the combined file checks. NPC SQL tests are now part of the shared suite and retain the existing MySQL opt-in variables.

## Full idle appearance defaults

Both idle command-line entrypoints now default to both NPC eye sets with 40% blue glow. `--keep-base-appearance` restores the original face choices and glow. NPC posing remains optional, but the recommended commands include `--include-npcs`. The separate pale-eye installers serve users retaining the original idle.

Fresh full SD and HD bundles passed accepted-eye comparison (800 SD / 600 HD textures), twenty-face checks for each gender and natural skin tone, matched client/server appearance tables, compact file install/verify and exact rollback with NPC support included. The HD model files remain byte-identical to the accepted models; SD's appearance pass preserves the preceding pose/camera/bone records. World SQL remains the same tested combined player/NPC migration. No live installation was changed for this release preparation.

## Upstream installation review

Reconstructed SD/HD baseline fixtures use the unmodified upstream `Patch-7.mpq`, `Patch-a.mpq`, `patch-t.mpq` and server DBCs, with supported local game/model dependencies underneath. Neither starts with `patch-z.mpq`. All four packages built successfully: full idle with NPCs/eyes/40% glow, and standalone eyes/40% glow, for SD and HD. Each passed command-line file installation, generated SQL installation in an isolated database, verification and exact file/database rollback. Receipt SQL matches the tested scripts.

The installers now create the output archive when absent and reconcile equivalent selectable High Elf face IDs without replacing unrelated server appearance rows or their string block. Conflicting definitions, occupied IDs and shadowed output archives are rejected. The standalone appearance profile remains intact when external animation subvariation IDs are read.

Full idle checks compare all 800 SD / 600 HD eye textures with the accepted artwork, preserve the accepted HD models and preceding SD pose records, and verify unrelated server appearance rows. Standalone checks preserve native animations, attachment records and Horde Blood Elf dependencies, reject later operator edits during rollback and restore newly created archives correctly. The source suite and isolated SQL guard tests passed. All local Markdown links resolved and README PowerShell blocks parsed successfully.

This is offline installation validation, not a new live rendering or encounter test. No live client/realm was changed and nothing was pushed.
