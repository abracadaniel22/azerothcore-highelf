# AzerothCore High Elf custom race - extra files

All subdirectories here are optional files from the base mod.

The base mod must be installed first, then install the optional extras on top of the base installation.

Each directory should have at least a README.md with basic information.

- [Neutral standing idle](neutral-standing-idle/README.md): optional male/female
  Night Elf standing motion on independent High Elf models; preserves Blood Elves,
  customization, classes and starting locations. Original SD model profile.
- [HD neutral standing idle](hd-neutral-standing-idle/README.md): separate profile
  for the supported converted HD model pack, with both genders, Stop-based hair,
  portrait framing, and optional blue eyes and reduced glow. Source-only release
  candidate; requires the sibling shared-tools directory.
- [High Elf NPC idle models](high-elf-npc-idle/README.md): separate optional
  display routing for selected Silver Covenant and explicitly named High Elf
  NPCs, preserving outfits, voices, and behavior. Requires the player idle extra;
  no player skin presets are included.

[Shared tools](shared-tools/README.md) are a source dependency, not a game patch.
Keep them beside whichever extras you choose. HD does not require the SD source,
and the NPC installer imports shared tools directly. Choose one player model
profile per installation; NPC routing is currently validated with HD only.

Run `python -B extras/run_checks.py` from the repository root for source checks.
See [validation](VALIDATION.md) for local-asset/database checks and their limits.
