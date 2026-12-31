#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Optional HD High Elf idle installer. No executable patches or DB credentials."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'shared-tools'))
from neutral_lib.native import client_view, install, verify
from neutral_lib.util import digest, write_json
from neutral_lib.dbc import Dbc
from neutral_lib.m2 import Model
from neutral_lib.mpq import MPQArchive, write_archive
from neutral_lib.routing import TABLES, isolate_models
from neutral_lib.sql import migration_sql
from neutral_lib import install as file_install
from hd_models import transform, PROFILE
from female_arms import settle_female_arms, correct_female_right_arm
from neutral_lib.hd_appearance.appearance import blue_faces, glow
from neutral_lib.hd_appearance import npc_eyes
from neutral_lib.npc_idle import validate_tables, include_in_bundle


def load(args):
    if not 0 < args.eye_glow_factor <= 1:
        raise ValueError('Eye glow factor must be greater than zero and at most one')
    root, server = args.client_data.resolve(), args.server_dbc.resolve()
    archive = args.base_patch
    if not re.fullmatch(r'patch-[2-9A-Z]\.mpq', archive, re.I):
        raise ValueError('Select a global patch archive basename')
    path = root / archive
    if not path.is_file():
        raise ValueError('Baseline global patch is missing')
    profile = json.loads(PROFILE.read_text())
    inputs = {}
    with client_view(root, args.locale) as client:
        def read(name):
            data, source = client.find(name)
            inputs[name] = digest(data)
            return data

        originals = {n: read('DBFilesClient/' + n + '.dbc') for n in TABLES}
        server_originals = {n: (server / (n + '.dbc')).read_bytes() for n in TABLES}
        race = Dbc(originals['ChrRaces'])
        playable = {race.u(r, 0) for r in race.rows if not race.u(r, 1) & 1}
        if playable != {1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12}:
            raise ValueError('Baseline must have exactly the original ten races plus High Elf')
        create = read('Interface/GlueXML/CharacterCreate.lua')
        maximum = re.search(rb'MAX_RACES\s*=\s*(\d+)', create)
        if not maximum or int(maximum.group(1)) != len(playable):
            raise ValueError('Playable race count differs from the creation UI')
        if Path(client.find('DBFilesClient/ChrRaces.dbc')[1]) != path:
            raise ValueError('Selected global archive does not control High Elf race routing')
        pairs = read('DBFilesClient/CharBaseInfo.dbc')
        # Packed two-byte records; this extra never changes these bytes.
        magic, count, fields, size, strings = struct.unpack_from('<4sIIII', pairs)
        if magic != b'WDBC' or size != 2:
            raise ValueError('Unsupported class table')
        classes = sorted(pairs[20 + i * 2 + 1] for i in range(count) if pairs[20 + i * 2] == 12)
        if classes != [1, 2, 3, 4, 5, 6, 8, 9]:
            raise ValueError('Unexpected High Elf class list')
        assets = {}
        for gender in ('Male', 'Female'):
            base = 'Character/BloodElf/' + gender + '/BloodElf' + gender
            data = read(base + '.m2')
            donor = read('Character/NightElf/' + gender + '/NightElf' + gender + '.m2')
            expected = profile['models'][gender]
            if digest(data) != expected['target_sha256'] or digest(donor) != expected['donor_sha256']:
                raise ValueError('Unsupported HD model fingerprint: ' + gender)
            model = Model(data)
            skins = {base + '%02d.skin' % i: read(base + '%02d.skin' % i)
                     for i in range(struct.unpack_from('<I', data, 68)[0])}
            external = {}
            for i in range(model.count):
                at = model.animations + i * 64
                animation, variant = struct.unpack_from('<HH', data, at)
                flags = struct.unpack_from('<I', data, at + 12)[0]
                if not flags & 0x20 and not flags & 0x40:
                    extension = '%04d-%02d.anim' % (animation, variant)
                    external[extension] = read(base + extension)
            if args.eye_glow_factor < 1:
                glow(data, skins, args.eye_glow_factor, dict(external))
            target = 'Character/HighElf/' + gender + '/HighElf' + gender
            try:
                client.find(target + '.m2')
            except FileNotFoundError:
                pass
            else:
                raise ValueError('Independent High Elf models already exist; roll back the previous extra first')
            assets[gender] = (data, donor, skins, external)
        preserved = {}
        for name in ('CharSections', 'CharBaseInfo', 'CharStartOutfit', 'CharHairGeosets',
                     'CharHairTextures', 'CharacterFacialHairStyles', 'BarberShopStyle'):
            key = 'DBFilesClient/' + name + '.dbc'
            preserved[key] = digest(read(key))
        eye_sets = getattr(args, 'npc_eye_sets', False)
        eye_assets = None
        if args.blue_eyes or eye_sets:
            server_originals['CharSections'] = (server / 'CharSections.dbc').read_bytes()
            if digest(server_originals['CharSections']) != preserved['DBFilesClient/CharSections.dbc']:
                raise ValueError('Appearance option requires matching client/server CharSections')
            blue_faces(server_originals['CharSections'])
            if eye_sets:
                npc_eyes.check_tables(read('DBFilesClient/CharSections.dbc'), server_originals['CharSections'])
                eye_assets = npc_eyes.load_assets(read)
        for key, value in inputs.items():
            # Dependency fingerprints are resolved through the actual global-first view.
            if digest(client.find(key)[0]) != value:
                raise ValueError('Input changed during check')
    client_tables, server_tables, routing = isolate_models(originals, server_originals, args.male_id, args.female_id)
    if getattr(args,'include_npcs',False):
        validate_tables(client_tables['CreatureDisplayInfo'],server_tables['CreatureDisplayInfo'],
                        args.male_id,args.female_id,args.npc_alias_start)
    return dict(root=root, server=server, archive=path, inputs=inputs, assets=assets,
                client_tables=client_tables, server_tables=server_tables,
                server_originals=server_originals, routing=routing, preserved=preserved,
                npc_eye_assets=eye_assets)


def build(args):
    output = args.output.resolve()
    if output.exists():
        raise ValueError('Build output must be a new directory')
    for source in (args.client_data.resolve(), args.server_dbc.resolve()):
        if source == output or source in output.parents or output in source.parents:
            raise ValueError('Build outside client/server directories')
    state = load(args)
    original_archive = state['archive'].read_bytes()
    original_payloads = {}
    with MPQArchive(str(state['archive'])) as archive:
        for name in archive.read_file('(listfile)').decode('utf8').splitlines():
            if name and name.lower() != '(listfile)':
                original_payloads[name.replace('\\', '/')] = archive.read_file(name)
    payloads = dict(original_payloads)
    models = {}
    for gender, (native, donor, skins, external) in state['assets'].items():
        changed, report = transform(native, donor, gender, skins)
        report['idle_output_sha256'] = digest(changed)
        external = dict(external)
        changed, glow_report = glow(changed, skins, args.eye_glow_factor, external)
        if gender=='Female':
            angle=json.loads(PROFILE.read_text())['models']['Female'].get('arm_adduction_degrees',0.)
            changed,report['female_arm_settling']=settle_female_arms(changed,angle)
            changed,report['female_right_arm']=correct_female_right_arm(changed,native,donor,skins)
        report['output_sha256'] = digest(changed)
        base = 'Character/HighElf/' + gender + '/HighElf' + gender
        payloads[base + '.m2'] = changed
        for name, data in skins.items():
            suffix = name.rsplit('BloodElf' + gender, 1)[1]
            payloads[base + suffix] = data
        for suffix, data in external.items():
            payloads[base + suffix] = data
        report.update(glow=glow_report, unchanged_skins=len(skins),
                      unchanged_external_animations=len(external) - len(glow_report.get('changed_external_animations', [])))
        models[gender] = report
    for name, data in state['client_tables'].items():
        payloads['DBFilesClient/' + name + '.dbc'] = data
    eye_sets = getattr(args, 'npc_eye_sets', False)
    eye_report = None
    if eye_sets:
        sections = state['server_originals']['CharSections']
        client_sections, server_sections, textures, eye_report = npc_eyes.build(
            sections, sections, state['npc_eye_assets'],
            progress=lambda gender, face: print('Building NPC eyes: %s face %d/10' % (gender, face), file=sys.stderr, flush=True))
        payloads.update(textures)
        payloads['DBFilesClient/CharSections.dbc'] = client_sections
        state['server_tables']['CharSections'] = server_sections
        state['preserved'].pop('DBFilesClient/CharSections.dbc')
        counts = eye_report['blue_face_counts']
    elif args.blue_eyes:
        sections = state['server_originals']['CharSections']
        changed, counts = blue_faces(sections)
        payloads['DBFilesClient/CharSections.dbc'] = changed
        state['server_tables']['CharSections'] = changed
        state['preserved'].pop('DBFilesClient/CharSections.dbc')
    else:
        counts = None
    allowed = {'DBFilesClient/' + n + '.dbc' for n in state['client_tables']}
    if args.blue_eyes or eye_sets:
        allowed.add('DBFilesClient/CharSections.dbc')
    for name, data in original_payloads.items():
        if name not in allowed and payloads[name] != data:
            raise ValueError('Unrelated baseline payload changed: ' + name)
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=output.name + '.staging-', dir=str(output.parent)))
    manifest = dict(format=1, hd_format=1, profile='wotlk-12340-hd-worgoblin-current', locale=args.locale,
        archive_priority='global-first', routing=state['routing'], models=models, files=[],
        # The shared file journal handles integrity/recovery; HD verification resolves native priority below.
        client_inputs={}, client_payloads={}, dependencies=state['inputs'],
        native_payloads={n: digest(v) for n, v in payloads.items()}, preserved_client_tables=state['preserved'],
        options=dict(blue_eyes=bool(args.blue_eyes or eye_sets), eye_glow_factor=args.eye_glow_factor,
                     npc_eye_sets=eye_sets), blue_face_counts=counts, npc_eyes=eye_report)
    path = staging / 'client' / state['archive'].name
    path.parent.mkdir()
    write_archive(str(path), payloads)
    manifest['files'].append(dict(area='client', target=state['archive'].name,
        candidate='client/' + state['archive'].name, before=digest(original_archive), after=digest(path.read_bytes())))
    (staging / 'server').mkdir()
    for name, data in state['server_tables'].items():
        path = staging / 'server' / (name + '.dbc')
        path.write_bytes(data)
        manifest['files'].append(dict(area='server', target=name + '.dbc', candidate='server/' + name + '.dbc',
            before=digest(state['server_originals'][name]), after=digest(data)))
    install, rollback = migration_sql(args.male_id, args.female_id)
    for name, text in [('install.sql', install), ('rollback.sql', rollback)]:
        (staging / name).write_text(text, encoding='utf8')
    manifest['manual_sql'] = {n: digest((staging / n).read_bytes()) for n in ('install.sql', 'rollback.sql')}
    with MPQArchive(str(staging / manifest['files'][0]['candidate'])) as archive:
        for name, expected in manifest['native_payloads'].items():
            if digest(archive.read_file(name)) != expected:
                raise ValueError('Archive readback mismatch')
    if getattr(args,'include_npcs',False):
        include_in_bundle(staging,manifest,args.male_id,args.female_id,args.npc_alias_start)
    write_json(staging / 'manifest.json', manifest)
    os.replace(str(staging), str(output))
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    for name in ('check', 'build', 'install', 'verify'):
        command = actions.add_parser(name)
        command.add_argument('--client-data', type=Path, required=True)
        command.add_argument('--server-dbc', type=Path, required=True)
        if name in ('check', 'build'):
            command.add_argument('--locale', default='enUS')
            command.add_argument('--base-patch', default='patch-z.mpq')
            command.add_argument('--male-id', type=int, default=40076)
            command.add_argument('--female-id', type=int, default=40075)
            command.add_argument('--include-npcs',action='store_true',help='Also route the 149 reviewed NPC templates to the neutral idle models')
            command.add_argument('--npc-alias-start',type=int,default=60000)
            command.add_argument('--blue-eyes', action='store_true')
            command.add_argument('--npc-eye-sets', action='store_true',
                                 help='Add twenty NPC-style male/female faces on the ten natural skins; includes blue-eye filtering')
            command.add_argument('--eye-glow-factor', type=float, default=1.)
            if name == 'build':
                command.add_argument('--output', type=Path, required=True)
        else:
            command.add_argument('--bundle', type=Path, required=True)
        if name == 'install':
            command.add_argument('--receipt', type=Path, required=True)
            command.add_argument('--confirm-stopped', action='store_true', required=True)
    command = actions.add_parser('rollback')
    command.add_argument('--receipt', type=Path, required=True)
    command.add_argument('--confirm-stopped', action='store_true', required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == 'check':
            result = load(args)
            result = dict(compatible=True, profile='HD', routing=result['routing'],
                          options=dict(blue_eyes=bool(args.blue_eyes or args.npc_eye_sets),
                                       eye_glow_factor=args.eye_glow_factor, npc_eye_sets=args.npc_eye_sets,
                                       include_npcs=args.include_npcs))
        elif args.action == 'build':
            result = build(args)
            result = dict(built=str(args.output), genders=list(result['models']), options=result['options'])
        elif args.action == 'install':
            result = install(args)
        elif args.action == 'verify':
            result = verify(args.bundle, args.client_data, args.server_dbc)
        else:
            result = file_install.rollback(args.receipt)
            result = dict(status=result['status'], next_step='Apply receipt rollback.sql if installation SQL was applied')
    except (ValueError, OSError, KeyError, IndexError, struct.error) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
