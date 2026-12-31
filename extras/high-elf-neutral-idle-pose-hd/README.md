# High Elf neutral idle pose — HD

**Choose this for the supported HD model pack.** Includes both genders and portrait framing. For new installs, use default idle here and the [HD High Elf pale eyes extra](../high-elf-pale-eyes-hd/README.md) only if eyes/glow changes are wanted. See the [selection and installation guide](../README.md).

Source release candidate for the **upstream High Elf + converted HD Blood Elf** baseline. Both genders are included. The accepted female right-arm refinement is included. See [release notes](RELEASE-NOTES.md) for scope, validation and known issues.

![HD Blood Elves left and neutral-standing High Elves right](../docs/images/hd-blood-elf-comparison.jpg)

| | |
|---|---|
| ![HD male character creation](../docs/images/hd-character-male.png) | ![HD female character creation](../docs/images/hd-character-female.png) |

[More screenshots](../docs/SCREENSHOTS.md#hd)

The extra copies the installed HD models into independent High Elf paths, retargets all four same-gender HD Night Elf Stand variants, retains native Blood Elf face/jaw/ear motion, and reframes the type-0 unit-portrait camera for the new posture. The creation camera remains native. Meshes, proportions, skinning, equipment attachment bindings, and non-standing animations are preserved. Horde Blood Elves continue using their original files and display IDs.

<details>
<summary>Animation details and legacy integrated appearance switches</summary>

The HD profile calibrates collarbone, upper-arm, forearm and palm rest directions between the different meshes. The male neck gradually blends toward upright Blood Elf alignment (20% lower neck, 35% upper neck, 50% head) while preserving the neutral stance's joint translations. Hair-only bones are identified from all four LOD skins, excluding any bone used by other geosets. Native hairstyle bends and secondary movement are retained in the corrected head frame, including ponytail rest rotations; small tapered strand offsets provide clearance around the new body stance. Shared ear/face bones remain native. Bulky armor and individual hairstyles still require in-game review.

The defaults preserve all baseline appearance choices and glow. Appearance switches are described below.

The female shoulder refinement aligns the collarbone, upper-arm and forearm anatomical planes between the HD rigs, then rotates the collarbones forward by 18 degrees in the chest frame. Animated shoulder offsets follow that rotation, preserving clavicle and arm lengths across all four standing variants. This corrects the rearward shoulder cap while preserving head, hair, portrait, grounded feet, materials and non-standing animations. Male posing is unchanged. The local regression uses `HIGH_ELF_HD_FEMALE_SHOULDER_MODEL`, `HIGH_ELF_HD_FEMALE_SHOULDER_BASELINE`, `HIGH_ELF_HD_FEMALE_SHOULDER_NATIVE` and `HIGH_ELF_HD_FEMALE_SHOULDER_DONOR`.

The baseline female arm pass rotates each whole arm inward by six degrees in the chest frame, after glow processing. Only the two upper-arm standing rotation tracks are replaced; shoulder locations, limb lengths, elbow bend, finger pose, and all other existing model bytes are preserved. This brings the arms closer to the Blood Elf torso while retaining the donor's motion. Local final-arm regression uses `HIGH_ELF_HD_FEMALE_ARM_MODEL` and `HIGH_ELF_HD_FEMALE_ARM_BASELINE`; the shoulder regression above compares the preceding shoulder-stage models.

The final pass then replaces only the anatomical right upper-arm and forearm standing rotations using the accepted B reference. That reference is generated locally with a 14-degree shoulder sweep, 25% shoulder-plane correction and six-degree projected arm slant, then transferred onto the existing shoulders. The left arm, all shoulder positions and other visuals remain unchanged. All four standing variants are checked for segment-length preservation and reference alignment. The optional `HIGH_ELF_HD_RIGHT_ARM_CASE` regression verifies byte-for-byte equality with the locally retained accepted model.

Male front/back hair uses the original target Blood Elf's neutral **Stop** pose (animation ID 3), smoothly carried between the current head and chest frames. Only subdued head-relative native secondary deltas are added, fading to zero at the loop endpoints. Ponytail groups retain their existing accepted animation. The optional local motion regression accepts a generated male M2 through `HIGH_ELF_HD_MALE_MODEL` and checks every sampled key and loop endpoint across all four variants. Some body/armor contact remains; visual matching of individual hairstyles is required.

The native Stop reference uses the same mesh and anatomy as the High Elf target. It is adapted to the approved neutral idle's head/chest relationship, so it is not a promise of pixel-identical model-viewer matching or armor collision simulation.

A small front-only, chest-relative placement inset is calibrated once against rest clearance. It tapers to zero at scalp roots and preserves all Stop-based rotations, secondary motion and back-hair placement. It adds no animated surface queries. Some body/armor contact remains and may increase where the strands sit closer to clothing.

The female profile also uses her own native Blood Elf Stop hair pose, carried with her current head/chest frames. Her idle/body and portrait fix are preserved. Existing female ponytail/pigtail groups remain unchanged, and the male-specific chest inset is not copied to her. Optional local regression uses `HIGH_ELF_HD_FEMALE_MODEL` and `HIGH_ELF_HD_FEMALE_BASELINE` to check motion against her existing gestures and verify identical portrait records.

Female long back strands receive a small tapered rearward placement offset, carried with the chest and fading to zero at scalp roots. This improves back clearance without altering Stop rotations or front hair. Some body/armor clipping remains possible and requires in-game review.

The female idle legs use a reach-limited wider stance guided by the size-adjusted Night Elf ankle separation. Hip positions, leg lengths, ankle heights and foot orientation are preserved. Only standing leg channels change; upper body, hair/portrait and movement/combat sequences remain unchanged. Local stance regression uses HIGH_ELF_HD_STANCE_MODEL and HIGH_ELF_HD_STANCE_BASELINE to verify width, segment lengths and grounded feet.

The stance permits a small bounded fore/aft ankle adjustment to achieve a width closer to the Night Elf reference while maintaining leg reach and grounded soles. The current pinned profile reaches about 93% of the size-adjusted donor width; fore/aft adjustment is capped at 0.030 model units.

- `--blue-eyes`: limits selectable High Elf face records to existing blue-eye entries. Skin choices and stored character appearances are not rewritten. Existing characters can retain their previous face until customized normally.
- `--npc-eye-sets`: adds both accepted NPC iris/sclera choices to both genders, as described below. This includes `--blue-eyes` filtering.
- `--eye-glow-factor 0.4`: scales only dedicated blue-eye opacity values to 40%, in the isolated High Elf models. Original bitmaps and green-eye materials remain unchanged. Omit it for native glow.

Classes, starting zones, racial spells, languages, stats, and gameplay settings are unchanged.

</details>

The final female correction reproduces the accepted right-arm-only pose while retaining the existing shoulders and left arm. It is generated from the original local models; no prepared model file is required.

## Requirements and dependencies

- Install the upstream High Elf base first (tested revision b32772ec58c57a0d1d4f4ad3c894ede9027cc029) and the supported HD pack. No classless module is required.
- WoW 3.3.5a build 12340, converted M2 v264 models matching `profile.json`. Other HD model revisions and SD models are rejected. Both Blood Elf and Night Elf model pairs must match.
- Eleven playable races and the upstream eleven-race UI. A still-playable Goblin/Worgen combination is rejected instead of producing `Too many races`.
- High Elves still share native Blood Elf displays 15476/15475 before this extra. An already isolated/retargeted High Elf profile must be rolled back first.
- Python 3.8+, standard library only. Keep the sibling `../shared-tools/` directory for the GPL model/DBC/archive/journal helpers. Neither the SD source module nor its game patch is required.
- A matching server DBC directory and an administrator able to apply generated world SQL while the realm is stopped. No C++ rebuild is needed. No credentials are read or stored by this installer.
- The base mod's existing interface requirements still apply. This installer never reads or changes an executable or integrity checks.

## Check and build

Run from this directory. Select the client **Data** directory and the server's actual **dbc** directory. Commands below use example paths; quote paths containing spaces.

```text
python -B hd_idle.py check --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc"
python -B hd_idle.py build --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --output "D:/Work/hd-high-elf-idle"
```

Default locale is enUS and default global archive is `patch-z.mpq`. Use `--locale` and `--base-patch` if necessary. The selected archive must control High Elf routing in the native global-first archive stack. **The installer merges its contents**, preserving existing UI, class-unlock data, customization, and other archive payloads. It does not add a locale override or replace an HD asset archive wholesale.

To opt into appearance changes, add either or both switches to check/build:

```text
--blue-eyes --eye-glow-factor 0.4
```

### Optional NPC eye choices (HD only)

For appearance choices independent of animations, use the [HD High Elf pale eyes extra](../high-elf-pale-eyes-hd/README.md). It works with the base animations or on top of default HD idle. The integrated flags below remain available; use one installation route, not both.

Use `--npc-eye-sets` to give each gender twenty faces on each of the ten natural skin tones: the same ten facial features with two eye choices. The UI order is:

| Gender | Faces 1–10 | Faces 11–20 |
|---|---|---|
| Male | Male NPC teal eyes | Female NPC violet eyes, adapted to the male face |
| Female | Female NPC violet eyes | Male NPC teal eyes, adapted to the female face |

The accepted iris/sclera artwork is applied to the player face layers; whole NPC faces are not pasted onto player skins. Existing body palettes remain available. Pale/DK skin indices outside the ten natural tones are not converted. Original Horde Blood Elf textures, including their DK appearances, remain unchanged.

The eye textures affect the perceived hue, sclera and softness. The separate glow overlay still uses one opacity setting for all faces; the twenty choices do not have independently adjustable glow intensity. `--npc-eye-sets` implies blue-eye face filtering but leaves glow at its native value unless `--eye-glow-factor` is also supplied. For both eye sets with the accepted reduced glow:

```text
python -B hd_idle.py check --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --npc-eye-sets --eye-glow-factor 0.4
python -B hd_idle.py build --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --npc-eye-sets --eye-glow-factor 0.4 --output "D:/Work/hd-high-elf-idle-eyes"
```

These commands build the full HD idle extra. To change its integrated appearance settings, roll back the preceding bundle and SQL before rebuilding from the restored baseline. Alternatively, leave its appearance settings at defaults and install the standalone appearance extra afterward. Matching client and server `CharSections.dbc` files are required, and every connecting client needs the generated archive. No additional SQL is introduced by the eye option itself. The optional `--include-npcs` pose setting is independent of the eye options.

Generation reads 302 fingerprinted textures from the supported, locally installed HD pack ([shared eye profile](../shared-tools/neutral_lib/hd_appearance/npc-eye-profile.json)). It produces 600 isolated High Elf face textures and adds 200 face records across the two genders to both client and server tables. The encoder preserves the original opaque palettized BLP2 format, dimensions, mip layout and non-eye colors; unsupported or modified inputs are rejected. No NPC or player game textures are bundled with the source.

The default display/model IDs are male 40076 and female 40075. Both client and server tables must have these IDs free. Use `--male-id` / `--female-id` to choose verified unused IDs if needed. SQL checks database collisions separately when applied.

Build output must be a new directory separate from input installations. Check/build do not write to the client, server, or databases. Output contains a merged global archive, three server DBCs (four with blue-eye filtering or NPC eye sets), a hash manifest with model-preservation reports, and install/rollback SQL.

## Optional NPCs

Add `--include-npcs` to both check and build to give the same neutral pose to the **149 reviewed NPC templates** as well as players. Leave it out for players only. The 195 selected NPC slots retain their original appearance, outfits, voices and behavior; mixed-race templates keep their other model slots.

NPC records are merged into this idle bundle's client archives and server display table. The generated SQL installs and rolls back player and NPC metadata together in one transaction. Use the normal install/verify/rollback commands below; no separate NPC installer is needed. Default NPC aliases are 60000–60163; `--npc-alias-start` selects another free range if required. Both DBC and world-SQL collision checks still apply.

[Scope, NPC screenshots, upgrades and custom NPCs](../shared-tools/npc-idle/README.md).

## Install

1. Inspect the bundle and back up the realm. Close affected clients and stop worldserver. The confirmation flag below records the operator's confirmation; the script does not stop processes itself.
2. Install with a new receipt directory outside the bundle and input directories:

```text
python -B hd_idle.py install --bundle "D:/Work/hd-high-elf-idle" --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc" --receipt "D:/Backups/hd-high-elf-idle" --confirm-stopped
```

3. **Keep the realm stopped.** Apply the bundle's `install.sql` to the correct world database using the normal database client. It copies the original two Blood Elf `creature_model_info` records into the isolated High Elf IDs, preserving bounding radius, combat reach, gender and opposite-gender linkage. It changes no character rows, race/class permissions, starting locations, racial grants, quests, or items. See the shared [SQL notes](../shared-tools/docs/SERVER-SQL.md).
4. Give every connecting client the same merged global archive, after checking that its baseline is compatible. Do not copy one merged archive over a differently modified client's unrelated files; build against that client instead, using the same display IDs/server routing.
5. Verify installed files, then restart the realm and clients:

```text
python -B hd_idle.py verify --bundle "D:/Work/hd-high-elf-idle" --client-data "C:/Games/WoW/Data" --server-dbc "D:/Realm/data/dbc"
```

Existing High Elf characters obtain the new display routing from the race data on login; no stored-character appearance conversion is performed. File verification does not prove that SQL was applied or that rendering is correct. The receipt deliberately records `installed-files-sql-pending`; the operator records SQL and gameplay completion separately.

## Rollback and recovery

Stop worldserver and close affected clients. Keep the receipt: it includes exact file backups, hashes, a journal and SQL copies.

If characters use the added eye-set faces 11–20 (stored face indices 20–29), first return them to faces 1–10 while the extra is still installed. Rollback does not migrate saved character appearances; removing those added records otherwise leaves an unsupported face selection.

```text
python -B hd_idle.py rollback --receipt "D:/Backups/hd-high-elf-idle" --confirm-stopped
```

If installation SQL was applied, apply the receipt's `rollback.sql` before restarting. Restore/remove the extra on all clients. Rollback restores the preceding global archive, including its baseline High Elf support and class unlocks. It refuses later unrelated file edits and changed database metadata instead of overwriting them. For an interrupted file install, use the same receipt recovery; for interrupted SQL, inspect its state with the realm stopped. Do not run SQL with `--force`. See the shared [recovery notes](../shared-tools/docs/ROLLBACK.md).

To change appearance options or update the retarget profile after installing, roll back this extra and its SQL first, then build a new bundle from the restored baseline with the selected options. Keep each receipt separate. A separately prepared, validated client-only correction can instead use its own layered receipt when routing and SQL remain identical.

## Validation and acceptance

Local checks passed for both default and combined appearance presets:

- Four standing variants per gender, connected variation chains and donor frequencies.
- All 222 male and 217 female non-standing sequences preserved, with original geometry/skinning and 39/37 attachment bindings.
- Native facial/ear/jaw channels retained and retimed from the primary native resting idle; looping auxiliary curves close at the cycle boundary.
- Arm/forearm directions match the donor at sampled keyframes after rest-space calibration; dedicated hair bones start at neutral offsets instead of the old Blood Elf idle compensation.
- Portrait framing preserves distance/zoom and leaves creation-camera records/tracks untouched.
- All LOD skins are copied unchanged. External animations are copied unchanged by default; reduced glow scales only dedicated blue-eye opacity values inside their owning High Elf animation files, preserving offsets and every other byte. Original Blood Elf assets remain unchanged.
- The global archive preserves unrelated payloads and the eleven-race creation UI.
- Compact local fixtures passed file install, native-priority verification, later-edit rollback refusal, and exact rollback for both presets. No live realm/client installation or SQL application was performed for these checks.

Before release, test both genders in-game: all standing variants and loop transitions, ears and mouth, unit/party portraits, helmets/shoulders/back items, sheathed and drawn 1H/2H weapons, movement, attacks, casts, mounts, and emotes. Check Horde Blood Elves alongside them. Optional appearance controls need creation/barber and glow checks as well. Mathematical framing and byte preservation do not substitute for visual acceptance.

## Source and distribution

Source-only GPL-2.0-only, using the shared helper library and its [third-party notices](../shared-tools/THIRD_PARTY_NOTICES.md). The distribution contains code, fingerprints and documentation. Generated MPQs, M2/SKIN/ANIM files and DBCs contain game assets and are local build artifacts; do not put them into a source contribution or push them. No asset downloads, provider substitutions, executable edits, or source pushes are performed.

Run source checks with `python -B -m unittest test_hd_idle -v`. Local integration checks additionally use `HIGH_ELF_HD_CLIENT_DATA`, `HIGH_ELF_HD_SERVER_DBC`, and `HIGH_ELF_HD_BUNDLES` (a JSON array of built bundle paths). Only a compact dependency fixture is created; no full client copy is needed. The [standalone appearance suite](../high-elf-pale-eyes-hd/README.md) owns the shared eye tests. Its opt-in accepted-eye regression uses `HIGH_ELF_HD_EYE_BUNDLE` and `HIGH_ELF_HD_ACCEPTED_EYES` to compare all 600 generated textures with a locally retained, accepted prototype archive; these reference assets are not distributed.
