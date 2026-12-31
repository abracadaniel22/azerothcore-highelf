# High Elf neutral standing idle â€” initial source release candidate

Optional standing animations for male and female High Elves, installed after the original AzerothCore High Elf base. Separate SD and HD profiles build from the user's locally installed assets; generated game assets are not distributed.

## HD features

- All four same-gender Night Elf neutral standing variants on independent High Elf models.
- Calibrated arms, native ear and facial motion, and a blended upright male neck.
- Same-model Blood Elf Stop-based front/back hair posing, subdued loop motion, and hairstyle clearance corrections. Accepted ponytail/pigtail motion is retained.
- Wider, grounded female stance and adjusted unit-frame portrait framing.
- Female shoulder/arm anatomical-plane calibration and chest-relative forward collarbone rotation, with animated reach preserved. Four-variant structural, hair, stance and portrait checks passed; the installed refinement awaits the author's in-game visual review.
- Final female anatomical-right-arm correction from the accepted B pose, retaining the existing shoulders and opposite arm. The preceding six-degree whole-arm relaxation remains the baseline for the left arm.
- Both NPC eye sets and 40% blue glow are included by default. `--keep-base-appearance` retains the original faces and glow.
- Optional `--npc-eye-sets`: twenty faces per gender on the ten natural skin tones, with both male NPC teal and female NPC violet iris/sclera choices. This includes blue-eye filtering; glow opacity remains a separate option. Textures are generated locally from fingerprinted HD inputs.

Horde Blood Elf models remain unchanged. High Elf anatomy, attachment bindings, non-standing animation sequences, classes, starting zones, racials, and gameplay are preserved. The installer preserves the existing skin palette; the author's separate ten-skin configuration is not imposed on other installations.

The eye/face options are also available as a [HD High Elf pale eyes extra](../high-elf-pale-eyes-hd/README.md), independent of idle animations. Both entrypoints use the same shared appearance generator.

## Compatibility and installation

WoW 3.3.5a build 12340 only. HD model fingerprints must match `profile.json`; other HD packs and game versions are unsupported. The SD profile has its own independent fingerprints. Install the base race first. Choose exactly one idle profile for a particular client. Each module requires the sibling `shared-tools` directory. HD does not require the SD source or patch; the NPC installer also uses shared tools directly.

Follow the [HD installation and rollback instructions](README.md) or the [SD instructions](../high-elf-neutral-idle-pose-sd/README.md). Build locally with Python 3.8+ and the standard library, close clients and stop the realm for installation, apply the generated world SQL, and retain the installation receipt and SQL rollback. No core rebuild or executable changes are performed. All connecting clients need matching appearance data.

## Validation and limits

The author has tested and accepted the final HD appearance in game on the local non-classless realm. Automated preservation checks and earlier local installation/rollback checks are documented in the README. Source-only tests can skip local-asset tests when their inputs are absent; a passing source suite alone does not demonstrate live compatibility.

Individual hair/armor combinations may still clip; this is a calibrated retarget, not cloth simulation. Other HD revisions are not supported by inference. A recent client crash report showed a failed 4 MB texture allocation in `blp.cpp`; its cause and relationship to this extra are unconfirmed. No stability fix is claimed.

The Common-language compatibility correction, NPC model substitutions, whole-NPC player skin experiments, account permissions, and classless gameplay changes are outside the player idle installer. The accepted eye-only conversions are optional; the failed whole-face presets and transparent face-layer experiment are excluded.

[Optional NPC routing](../shared-tools/npc-idle/README.md) is included in either idle installer with `--include-npcs`. Its current source scope contains 149 templates / 195 model slots / 164 aliases: the previous 50 plus 99 identity-reviewed templates with local static placements. All previous 68 alias assignments remain stable. Fourteen recommended candidates without static placements remain excluded. Mixed-race templates change only eligible High Elf slots; legacy/unique meshes and excluded identities remain unchanged.

The latest scope passed source, disposable-database, archive preservation and live installation checks on the classless SD realm. It has not been installed on the HD realm; that realm retains the earlier NPC installation. Expanded-roster in-game visual/encounter acceptance remains pending. Previous separate NPC and idle installations must be rolled back before building the combined bundle. See the [selection guide](../README.md) for archive-layout limitations and layering order.

### Final female right arm

The installer now generates the accepted B arm reference from the original local HD models and transfers only its anatomical right upper-arm/forearm standing rotations onto the current pose. Existing shoulders, left arm, hair, portraits, glow and non-standing animations are preserved. Both the correction alone and a fresh full eye/glow build reproduce the accepted local female model byte-for-byte. No prepared game model is included in the source.

## Distribution

GPL-2.0-only source and documentation, with the existing shared-library notices. Preserve the shared-tools directory with the selected extra directories in source packages. Generated MPQs, DBCs, M2/SKIN/ANIM/BLP assets, local credentials, installation receipts, and local database contents must remain outside the release archive. Earlier source revisions have been pushed; the current local changes are not yet pushed. The new screenshots and final right-arm correction are prepared locally; nothing has been pushed for this update.
