# Coverage and creating custom High Elf NPCs

The scope covers **149 creature templates, 195 model slots, and 164 display aliases**. It retains the previous 50 templates and adds 99 confirmed compatible candidates with static placements in the local WotLK database. The 14 recommended candidates with no static placements remain outside this version. See the [roster with identity references](ROSTER.md) and [scope.json](scope.json). Prior scopes remain in `profiles/initial-scope.json` and `profiles/curated-50-scope.json`. This is not a conversion of every lore High Elf in WotLK.

A read-only audit of the author's 3.3.5 world/client found 268 templates using modern reserved High Elf NPC palettes (including the selected 16), 18 using legacy fixed High Elf meshes, and two additional Silver Covenant name matches using other models (hippogryphs). The resulting 288 appearance/name candidates are not 288 confirmed High Elves: the same looks are used by dragons in humanoid form, undead, half-elves, test creatures, and others. Database creature templates have no definitive biological-race flag. A complete lore census requires individual review.

The named omissions identified in the initial audit are now included: Vereesa Windrunner (30115), Captain Auric Sunchaser (18745 and 37765), Narasi Snowdawn (34880), Hira Snowdawn (31238), and Highvale units (2691–2694). The reviewed expansion also includes Ranger Lord Hawkspear, Quel'Lithien Protectors, Jalinde Summerdrake, the living Arelas herald appearances, and selected confirmed civilians, trainers, vendors and quest givers. Only the compatible High Elf source displays are routed; scripts and transformation spells remain unchanged. Unconfirmed identities are not selected merely because they share a palette. No converted NPC selection is made for dragons in disguise, half-elves, unrelated Blood Elves, or additional undead/test appearances.

Legacy fixed meshes include Quel'dorei Ghost/Wraith/Magewraith and several cultist/school/test appearances. Those lack the same modular player appearance setup; a simple model substitution would not preserve their baked clothing. No bulk conversion of this broader inventory is included.

## Spawn an included NPC

After installing the optional NPC extra and its SQL, a GM can spawn an existing converted creature template normally:

```text
.npc add 29254
```

This adds a Silver Covenant Guardian Mage spawn, retaining that template's existing behavior, clothing and available model variants. It does not create a new creature template.

## Reuse a display on a new NPC

The generated bundle's `manifest.json` contains `npc_aliases`, mapping original display IDs to the installed aliases. With the default alias range, Guardian Mage examples are:

| Display alias | Gender | Source display |
|---|---|---|
| 60009 | Male | 26067 |
| 60010 | Male | 26068 |
| 60011 | Female | 26069 |
| 60012 | Female | 26070 |

These are **display IDs**, which include NPC appearance/outfit details. Model IDs 40075/40076 alone do not specify those details. Custom alias ranges change these numbers: use your manifest rather than assuming the defaults.

For a visual preview on a selected NPC:

```text
.npc set model 60009
```

The command changes the selected creature's current model. Although the handler calls SaveToDB, the audited core/schema does not write its custom display ID to the spawn row; do not rely on this command for persistence across a restart.

For a persistent custom character, create/clone a separate creature template through the normal AzerothCore database workflow and assign the chosen alias in that template's `creature_template_model.CreatureDisplayID`. Give it its own name, faction, equipment and AI as needed; do not edit the original Silver Covenant template to create an unrelated character. Then use `.npc add NEW_ENTRY` after loading the new template normally. Creating templates is outside this extra's installer.

Reusing an alias also reuses its NPC appearance and baked clothing. A genuinely new skin/face/hair/outfit combination needs a new client display/appearance record (and any required baked NPC texture), matching server data and model metadata, distributed to connecting clients. This extra does not provide an in-game NPC character creator or additional player skin presets.

Custom templates referencing aliases become a dependency on this extra: remove or remap them before rollback. Generated rollback SQL rejects unexpected template references rather than leave those NPCs pointing at removed displays.
