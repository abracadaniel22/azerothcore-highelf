# Source and attribution

- **AzerothCore High Elf base**, abracadaniel22 and contributors:
  <https://github.com/abracadaniel22/azerothcore-highelf>, baseline
  `b32772ec58c57a0d1d4f4ad3c894ede9027cc029`. This extra targets the base race;
  it does not copy its bundled game assets or replace its installer.
- **MPQ reader/writer, PKWARE decompressor and client archive resolution**:
  adapted from `client-patch/lib/{mpq,pkware,clientfs}.py` in
  [Dustin Hendrickson's mod-classless-wildcard](https://github.com/DustinHendrickson/mod-classless-wildcard),
  revision `c43eebc0829a629a12c6d098b0fe1abc39c1da8a`, GPL version 2.
  The standalone reader fails on unreadable higher-priority archives rather than
  silently selecting an older file. No classless gameplay code is included or
  required. These source files and modifications are covered by the accompanying
  GPL-2.0-only LICENSE.
- The decompressor's original comments credit Mark Adler's `blast.c` as a format
  reference; those comments are retained.
- **Retarget, native ear/jaw correction, camera fitting and WDBC integration**:
  extracted/adapted from the locally developed High Elf standing-animation work
  for this contribution, distributed here under GPL-2.0-only. The chronological
  realm-specific installers, databases and generated assets are not included.
- **Format references** used by the model implementation:
  [WoWDev M2 documentation](https://wowdev.wiki/M2), pywowlib's M2 structures and
  the WoWee M2 loader. References document the binary layout; this package ships
  neither their game assets nor a third-party renderer.

No WoW M2, SKIN, ANIM, BLP, DBC, MPQ, executable, or music assets are distributed
in this extra. Model hashes in the profile identify supported local inputs.
