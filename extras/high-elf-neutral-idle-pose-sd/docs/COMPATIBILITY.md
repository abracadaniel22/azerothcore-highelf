# Compatibility and preserved behavior

This first version supports the original SD 3.3.5a Blood Elf and Night Elf models
whose hashes appear in `profiles/wotlk-12340-sd.json`. The base High Elf project's
general HD-model compatibility does not imply HD support for this extra. Different
geometry/rigs, other expansions and altered donor/target models are rejected.

## Model separation

The base High Elf installation must already work through character selection and
world entry. Model fingerprint compatibility is not an executable/interface or
realm compatibility test. See the [validation record](VALIDATION.md) for completed model/file checks and remaining runtime limits.

The base mod routes race 12 through Blood Elf displays 15476/15475 and models
2208/2209. The extra adds two independent display/model pairs, changes only the
male/female display references of race 12, and uses `Character/HighElf/...` paths.
Race 10 and its model/animation files are never overridden.

Original Blood Elf assets remain at their native paths. Independent High Elf files carry the retargeted pose and default eye changes. Only the alternate eye section and its draw batch change in each High Elf skinning file, reusing the ordinary Blood Elf eye geometry/materials. Body and equipment sections remain unchanged. The native glow opacity is preserved by default; optional dimming affects only its dedicated opacity channel.

## Scope

Pose routing changes ChrRaces, CreatureDisplayInfo and CreatureModelData. The default eye package also updates CharSections and adds isolated face textures; `--keep-base-appearance` omits those appearance changes. Within those routing tables, only new display/model records and the two race-12 display fields change. Other routing rows remain byte-identical; existing strings/offsets remain
stable. The SQL clones original model reach/radius/gender metadata for new displays.

Hair/facial-hair/barber data, class access, start positions, starting outfits, skills, racial spells, languages and character databases are unchanged. The default eye package provides both green-base NPC eye sets and the ordinary Blood Elf glow at native strength. It changes no gameplay rules.

## Other modifications

- Install the working base mod and desired compatible base extras first.
- Whole-model/animation/portrait replacements and preexisting independent High Elf
  families conflict with this initial input profile. Do not force the fingerprint
  check or replace the profile hashes to bypass validation.
- Other race mods can occupy the default display IDs. Choose free IDs and use
  identical values for every client and the server. The builder checks both DBC
  sets; operator-applied SQL checks database collisions separately.
- A later patch can shadow the generated models/DBCs. `verify` checks effective
  archive payloads for the selected locale. Repeat verification after mod updates.
- Only the explicitly selected locale is installed by one run. Other clients can
  use different locales, but require generated archives placed in their matching
  locale path with the same resulting DBC/model mappings; that combination has not
  been acceptance-tested. Do not install one locale's archive in another folder.
- Separate per-client builds require identical IDs and compatible model inputs.
  Do not independently install another build's server files over an existing extra.

Current preparation tests ran on Windows/Python 3.8 and reconstructed upstream
input data. Linux/macOS, additional locales, upstream progression extras and full
multiplayer visual behavior need separate acceptance. The tool never requires
GitHub credentials, a game executable patch, or an online model download.
