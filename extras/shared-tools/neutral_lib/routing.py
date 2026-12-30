# SPDX-License-Identifier: GPL-2.0-only
"""Additive independent High Elf model routing; no class/appearance edits."""
from .dbc import Dbc

TABLES = ('ChrRaces', 'CreatureDisplayInfo', 'CreatureModelData')
GENDERS = ('Male', 'Female')
SOURCES = {'Male': (15476, 2208), 'Female': (15475, 2209)}


def isolate_models(client_bytes, server_bytes, male_id=40076, female_id=40075):
    ids = {'Male': male_id, 'Female': female_id}
    if len(set(ids.values())) != 2 or any(not 1 <= i <= 0xffffffff for i in ids.values()):
        raise ValueError('Model IDs must be distinct positive uint32 values')
    groups = [{name: Dbc(data[name]) for name in TABLES} for data in (client_bytes, server_bytes)]
    indexed = [{name: table.keyed() for name, table in group.items()} for group in groups]
    for group, rows in zip(groups, indexed):
        race = rows['ChrRaces'].get(12)
        blood = rows['ChrRaces'].get(10)
        if race is None or blood is None:
            raise ValueError('Install the original High Elf base first (race 12 missing)')
        if tuple(group['ChrRaces'].u(race, field) for field in (4, 5)) != (15476, 15475):
            raise ValueError('Client/server routing disagree or High Elf routing is already modified')
        if tuple(group['ChrRaces'].u(blood, field) for field in (4, 5)) != (15476, 15475):
            raise ValueError('Unsupported original Blood Elf routing')
        for name in ('CreatureDisplayInfo', 'CreatureModelData'):
            if set(ids.values()).intersection(rows[name]):
                raise ValueError('Display/model ID collision; choose --male-id and --female-id')
        for gender, (display_id, model_id) in SOURCES.items():
            display = rows['CreatureDisplayInfo'].get(display_id)
            model = rows['CreatureModelData'].get(model_id)
            if display is None or model is None or group['CreatureDisplayInfo'].u(display, 1) != model_id:
                raise ValueError('Client/server original display/model references disagree')
            expected = 'character/bloodelf/' + gender.lower() + '/bloodelf' + gender.lower() + '.mdx'
            if group['CreatureModelData'].text(group['CreatureModelData'].u(model, 2)).replace('\\', '/').lower() != expected:
                raise ValueError('Unsupported original Blood Elf model path')
    # Require matching original model metadata; otherwise server geometry could differ.
    for name in TABLES:
        if groups[0][name].fields != groups[1][name].fields:
            raise ValueError('Client/server DBC layouts disagree')
    for name, identities in [('CreatureDisplayInfo', (15476, 15475)), ('CreatureModelData', (2208, 2209))]:
        for identity in identities:
            a, b = bytearray(indexed[0][name][identity]), bytearray(indexed[1][name][identity])
            fields = (2,) if name == 'CreatureModelData' else tuple(i for i in (6, 7, 8, 9) if i < groups[0][name].fields)
            for field in fields:
                if groups[0][name].text(groups[0][name].u(a, field)) != groups[1][name].text(groups[1][name].u(b, field)):
                    raise ValueError('Client/server source model strings disagree')
                groups[0][name].set(a, field, 0); groups[1][name].set(b, field, 0)
            if a != b:
                raise ValueError('Client/server source model metadata disagree')
    report = {}
    for group, rows in zip(groups, indexed):
        for gender, field in (('Male', 4), ('Female', 5)):
            display_id, model_id = SOURCES[gender]
            display = bytearray(rows['CreatureDisplayInfo'][display_id])
            model = bytearray(rows['CreatureModelData'][model_id])
            identity = ids[gender]
            group['CreatureDisplayInfo'].set(display, 0, identity)
            group['CreatureDisplayInfo'].set(display, 1, identity)
            group['CreatureModelData'].set(model, 0, identity)
            path = 'Character\\HighElf\\' + gender + '\\HighElf' + gender + '.mdx'
            group['CreatureModelData'].set(model, 2, group['CreatureModelData'].string(path))
            group['CreatureDisplayInfo'].rows.append(display)
            group['CreatureModelData'].rows.append(model)
            group['ChrRaces'].set(rows['ChrRaces'][12], field, identity)
            report[gender] = dict(source_display=display_id, source_model=model_id, display=identity, model=identity, path=path)
    return ({name: table.dump() for name, table in groups[0].items()},
            {name: table.dump() for name, table in groups[1].items()}, report)
