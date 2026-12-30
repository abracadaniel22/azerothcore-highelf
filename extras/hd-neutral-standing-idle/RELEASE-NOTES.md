# High Elf neutral standing idle â€” initial source release candidate

Optional standing animations for male and female High Elves, installed after the original AzerothCore High Elf base. Separate SD and HD profiles build from the user's locally installed assets; generated game assets are not distributed.

## HD features

- All four same-gender Night Elf neutral standing variants on independent High Elf models.
- Calibrated arms, native ear and facial motion, and a blended upright male neck.
- Same-model Blood Elf Stop-based front/back hair posing, subdued loop motion, and hairstyle clearance corrections. Accepted ponytail/pigtail motion is retained.
- Wider, grounded female stance and adjusted unit-frame portrait framing.
- Optional blue-eye face filtering and optional blue glow opacity adjustment; both are disabled by default.

Horde Blood Elf models remain unchanged. High Elf anatomy, attachment bindings, non-standing animation sequences, classes, starting zones, racials, and gameplay are preserved. The installer preserves the existing skin palette; the author's separate ten-skin configuration is not imposed on other installations.

## Compatibility and installation

WoW 3.3.5a build 12340 only. HD model fingerprints must match `profile.json`; other HD packs and game versions are unsupported. The SD profile has its own independent fingerprints. Install the base race first. Choose exactly one idle profile for a particular client. Each module requires the sibling `shared-tools` directory. HD does not require the SD source or patch; the NPC installer also uses shared tools directly.

Follow the [HD installation and rollback instructions](README.md) or the [SD instructions](../neutral-standing-idle/README.md). Build locally with Python 3.8+ and the standard library, close clients and stop the realm for installation, apply the generated world SQL, and retain the installation receipt and SQL rollback. No core rebuild or executable changes are performed. All connecting clients need matching appearance data.

## Validation and limits

The author has tested and accepted the final HD appearance in game on the local non-classless realm. Automated preservation checks and earlier local installation/rollback checks are documented in the README. Source-only tests can skip local-asset tests when their inputs are absent; a passing source suite alone does not demonstrate live compatibility.

Individual hair/armor combinations may still clip; this is a calibrated retarget, not cloth simulation. Other HD revisions are not supported by inference. A recent client crash report showed a failed 4 MB texture allocation in `blp.cpp`; its cause and relationship to this extra are unconfirmed. No stability fix is claimed.

The Common-language compatibility correction, NPC model substitutions, NPC player skin experiments, account permissions, and classless gameplay changes are outside the player idle installer. The failed NPC player presets and transparent face-layer experiment are excluded.

The package additionally includes the separately installed [optional NPC model extra](../high-elf-npc-idle/README.md). It routes only selected Silver Covenant and explicitly named High Elf NPCs to the installed High Elf models. It does not add player skin presets. Its initial validated profile targets the HD global patch-z layout; SD NPC integration is not yet validated. See its own installation, SQL, and rollback instructions.

The expanded NPC scope now covers 50 confirmed compatible creature templates (81 display slots, 68 aliases), including named Dalaran, Allerian, Highvale and Quel'Lithien High Elves. The original 27 alias assignments remain stable. Legacy/unique models and unconfirmed identities remain unchanged. Expanded-scope file and disposable-database checks passed; newly added NPCs have not yet received in-game visual acceptance. Existing 16-template installations must be rolled back before installing this replacement scope.

## Distribution

GPL-2.0-only source and documentation, with the existing shared-library notices. Preserve the shared-tools directory with the selected extra directories in source packages. Generated MPQs, DBCs, M2/SKIN/ANIM/BLP assets, local credentials, installation receipts, and local database contents must remain outside the release archive. This candidate has not been published or pushed.
