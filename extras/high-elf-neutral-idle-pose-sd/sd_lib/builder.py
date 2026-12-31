# SPDX-License-Identifier: GPL-2.0-only
"""Read local inputs and build a removable patch; never edit the installation."""
import json
from pathlib import Path
import re
import struct
import tempfile
import os

from neutral_lib.clientfs import ClientFiles, next_suffix
from neutral_lib.util import json_write
from .models import digest, transform_model, Model
from neutral_lib.mpq import write_archive
from neutral_lib.routing import TABLES, GENDERS, isolate_models
from neutral_lib.sql import migration_sql


def prepare(client_data, server_dbc, locale, male_id=40076, female_id=40075):
    client_data, server_dbc = Path(client_data).resolve(), Path(server_dbc).resolve()
    if not re.fullmatch(r'[a-z]{2}[A-Z]{2}', locale) or not (client_data / locale).is_dir():
        raise ValueError('Select an installed client locale directory, for example enUS')
    inputs, source_archives, payloads, reports = {}, {}, {}, {}
    suffix = next_suffix(client_data, locale)
    with ClientFiles(str(client_data), locale) as client:
        def read(name):
            try:
                data, source = client.find(name)
            except FileNotFoundError:
                raise ValueError('Missing required local client dependency: ' + name)
            inputs[name] = digest(data)
            source_archives[name] = str(Path(source).relative_to(client_data)).replace('\\', '/')
            return data

        original = {name: read('DBFilesClient/' + name + '.dbc') for name in TABLES}
        server = {name: (server_dbc / (name + '.dbc')).read_bytes() for name in TABLES}
        client_tables, server_tables, routing = isolate_models(original, server, male_id, female_id)
        for name, data in client_tables.items():
            payloads['DBFilesClient/' + name + '.dbc'] = data
        for gender in GENDERS:
            base = 'Character/BloodElf/' + gender + '/BloodElf' + gender
            native = read(base + '.m2')
            donor = read('Character/NightElf/' + gender + '/NightElf' + gender + '.m2')
            changed, report = transform_model(native, donor, gender)
            target = 'Character/HighElf/' + gender + '/HighElf' + gender
            payloads[target + '.m2'] = changed
            model = Model(native)
            for index in range(struct.unpack_from('<I', native, 68)[0]):
                payloads[target + '%02d.skin' % index] = read(base + '%02d.skin' % index)
            animations = set()
            for seq in range(model.count):
                at = model.animations + seq * 64
                animation, variation = struct.unpack_from('<HH', native, at)
                flags = struct.unpack_from('<I', native, at + 12)[0]
                if not flags & 0x20 and not flags & 0x40:
                    extension = '%04d-%02d.anim' % (animation, variation)
                    payloads[target + extension] = read(base + extension)
                    animations.add(extension)
            report['unchanged_external_animations'] = len(animations)
            report['unchanged_skins'] = struct.unpack_from('<I', native, 68)[0]
            reports[gender] = report
        # Existing HighElf-family overrides could shadow this extra or represent
        # another mod. This first release accepts only upstream shared-model input.
        for name in payloads:
            if not name.startswith('Character/HighElf/'):
                continue
            try:
                client.find(name)
            except FileNotFoundError:
                continue
            raise ValueError('Independent High Elf asset already exists: ' + name)
        # These hashes demonstrate that customization/class/outfit records are
        # inputs only; they are never emitted in the patch or changed on server.
        preserved = {}
        for name in ('CharSections', 'CharBaseInfo', 'CharStartOutfit', 'CharHairGeosets',
                     'CharHairTextures', 'CharacterFacialHairStyles', 'BarberShopStyle'):
            path = 'DBFilesClient/' + name + '.dbc'
            try:
                data, _ = client.find(path)
            except FileNotFoundError:
                continue
            preserved[path] = digest(data)
            inputs[path] = digest(data)
    manifest = dict(format=1, profile='wotlk-12340-sd', locale=locale, patch_suffix=suffix,
                    routing=routing, models=reports, client_inputs=inputs,
                    source_archives=source_archives, preserved_client_tables=preserved,
                    client_payloads={name: digest(data) for name, data in sorted(payloads.items())}, files=[])
    return manifest, payloads, server_tables, server


def build_bundle(client_data, server_dbc, locale, output, male_id=40076, female_id=40075, include_npcs=False, npc_alias_start=60000, blue_eyes=False, npc_eye_sets=False, eye_glow_factor=1.):
    output = Path(output).resolve()
    if output.exists():
        raise ValueError('Build output must not already exist')
    for source in (Path(client_data).resolve(), Path(server_dbc).resolve()):
        if output == source or source in output.parents or output in source.parents:
            raise ValueError('Build output must be separate from input installation paths')
    manifest, payloads, server_tables, original_server = prepare(client_data, server_dbc, locale, male_id, female_id)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Staging remains separate if interrupted; a complete output appears atomically.
    staging = Path(tempfile.mkdtemp(prefix=output.name + '.staging-', dir=str(output.parent)))
    suffix = manifest['patch_suffix']
    for target in ('patch-' + suffix + '.MPQ', locale + '/patch-' + locale + '-' + suffix + '.MPQ'):
        path = staging / 'client' / target
        path.parent.mkdir(parents=True, exist_ok=True)
        write_archive(str(path), payloads)
        manifest['files'].append(dict(area='client', target=target, candidate='client/' + target,
                                      before=None, after=digest(path.read_bytes())))
    for name, data in server_tables.items():
        path = staging / 'server' / (name + '.dbc'); path.parent.mkdir(exist_ok=True)
        path.write_bytes(data)
        manifest['files'].append(dict(area='server', target=name + '.dbc', candidate='server/' + name + '.dbc',
                                      before=digest(original_server[name]), after=digest(data)))
    install, undo = migration_sql(male_id, female_id)
    for name, text in [('install.sql', install), ('rollback.sql', undo)]:
        with (staging / name).open('w', encoding='utf8', newline='\n') as handle:
            handle.write(text)
    manifest['manual_sql'] = {name: digest((staging / name).read_bytes()) for name in ('install.sql', 'rollback.sql')}
    manifest['options']=dict(blue_eyes=bool(blue_eyes or npc_eye_sets),npc_eye_sets=npc_eye_sets,eye_glow_factor=eye_glow_factor,glow_effect='ordinary-blood-elf' if (blue_eyes or npc_eye_sets or eye_glow_factor<1) else 'unchanged')
    if blue_eyes or npc_eye_sets or eye_glow_factor<1:
        from neutral_lib.sd_idle_appearance import include_in_bundle
        include_in_bundle(staging,manifest,client_data,server_dbc,blue_eyes,npc_eye_sets,eye_glow_factor)
    if include_npcs:
        from neutral_lib.npc_idle import include_in_bundle
        include_in_bundle(staging,manifest,male_id,female_id,npc_alias_start)
    json_write(staging / 'manifest.json', manifest)
    os.replace(str(staging), str(output))
    return manifest
