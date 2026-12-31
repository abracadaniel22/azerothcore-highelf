#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Optional SD/HD High Elf eyes/face choices, independent of standing animations."""
import argparse
import json
import os
from pathlib import Path
import re
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
from neutral_lib import install as file_install
from neutral_lib import native
from neutral_lib.dbc import Dbc
from neutral_lib.hd_appearance.appearance import blue_faces, glow
from neutral_lib.hd_appearance import npc_eyes
from neutral_lib.m2 import Model
from neutral_lib.mpq import MPQArchive, write_archive
from neutral_lib.routing import TABLES, isolate_models
from neutral_lib.sql import migration_sql
from neutral_lib.util import digest, write_json
from neutral_lib.baseline import check_output_archive,archive_payloads,align_face_ids


def routing_mode(client_tables, server_tables, male_id, female_id):
    """Accept the original shared routing or the documented isolated HD routing."""
    expected = (male_id, female_id)
    if len(set(expected)) != 2 or any(not 0 < i <= 0xffffffff for i in expected):
        raise ValueError('Model IDs must be distinct positive uint32 values')
    modes = []
    for tables in (client_tables, server_tables):
        parsed = {n: Dbc(tables[n]) for n in TABLES}
        indexed = {n: t.keyed() for n,t in parsed.items()}
        races = parsed['ChrRaces']
        high, blood = indexed['ChrRaces'].get(12), indexed['ChrRaces'].get(10)
        if high is None or blood is None:
            raise ValueError('Install the upstream High Elf race first')
        pair = tuple(races.u(high,f) for f in (4,5))
        if tuple(races.u(blood,f) for f in (4,5)) != (15476,15475):
            raise ValueError('Unsupported Horde Blood Elf routing')
        if pair == (15476,15475):
            modes.append('base')
            continue
        if pair != expected:
            raise ValueError('Unsupported isolated High Elf IDs; select the installed --male-id/--female-id')
        for gender,identity in zip(('Male','Female'),expected):
            display = indexed['CreatureDisplayInfo'].get(identity)
            model = indexed['CreatureModelData'].get(identity)
            if display is None or model is None or parsed['CreatureDisplayInfo'].u(display,1) != identity:
                raise ValueError('Isolated High Elf display/model mapping differs')
            path = parsed['CreatureModelData'].text(parsed['CreatureModelData'].u(model,2))
            wanted = 'character/highelf/'+gender.lower()+'/highelf'+gender.lower()+'.mdx'
            if path.replace('\\','/').lower() != wanted:
                raise ValueError('Unsupported isolated High Elf model path')
        modes.append('isolated')
    if modes[0] != modes[1]:
        raise ValueError('Client/server High Elf routing differs')
    return modes[0]


def unchanged_animation_records(before, after):
    """Glow changes may alter opacity only, never the installed pose or cameras."""
    a,b = Model(before),Model(after)
    for at,count,stride in ((a.animations,a.count,64),(a.bones,a.bone_count,88)):
        if before[at:at+count*stride] != after[at:at+count*stride]:
            raise ValueError('Appearance edit changed animation or bone records')
    for header,stride in ((60,48),(240,40),(248,2),(272,100)):
        n,at = struct.unpack_from('<II',before,header)
        if before[header:header+8] != after[header:header+8] or before[at:at+n*stride] != after[at:at+n*stride]:
            raise ValueError('Appearance edit changed geometry, attachments or portrait')
    if a.parents != b.parents or a.pivots != b.pivots:
        raise ValueError('Appearance edit changed anatomy')


def load(args):
    if not 0 < args.eye_glow_factor <= 1:
        raise ValueError('Eye glow factor must be greater than zero and at most one')
    if not (args.blue_eyes or args.npc_eye_sets or args.eye_glow_factor < 1):
        raise ValueError('Choose --blue-eyes, --npc-eye-sets and/or a reduced --eye-glow-factor')
    root,server = args.client_data.resolve(),args.server_dbc.resolve()
    if not re.fullmatch(r'patch-[2-9A-Z]\.mpq',args.base_patch,re.I):
        raise ValueError('Select a global patch archive basename')
    archive = root/args.base_patch
    inputs,assets,preserved = {},{},{}
    variant = getattr(args,'appearance_profile','HD')
    eye_engine = npc_eyes
    if variant == 'SD':
        from neutral_lib.sd_appearance import npc_eyes as eye_engine
    ordinary=variant=='SD'
    model_changes=ordinary or args.eye_glow_factor<1
    archive_inputs=[]
    profile = json.loads((HERE/(variant.lower()+'_appearance')/'model-profile.json').read_text())
    with native.client_view(root,args.locale) as client:
        check_output_archive(archive,client)
        def read(name):
            data,_ = client.find(name)
            inputs[name] = digest(data)
            return data
        originals = {n:read('DBFilesClient/'+n+'.dbc') for n in TABLES}
        server_originals = {n:(server/(n+'.dbc')).read_bytes() for n in TABLES}
        mode = routing_mode(originals,server_originals,args.male_id,args.female_id)
        for name in ('CharSections','CharBaseInfo','CharStartOutfit','CharHairGeosets',
                     'CharHairTextures','CharacterFacialHairStyles','BarberShopStyle'):
            key = 'DBFilesClient/'+name+'.dbc'
            preserved[key] = digest(read(key))
        sections = read('DBFilesClient/CharSections.dbc')
        server_sections=None
        if args.blue_eyes or args.npc_eye_sets:
            server_originals['CharSections'] = (server/'CharSections.dbc').read_bytes()
            server_sections=align_face_ids(sections,server_originals['CharSections']) if args.npc_eye_sets else server_originals['CharSections']
            blue_faces(sections)
        eyes = None
        if args.npc_eye_sets:
            eye_engine.check_tables(sections,server_sections)
            if ordinary:eyes,archive_inputs=eye_engine.load_from_client(client)
            else:eyes=eye_engine.load_assets(read)
        if ordinary:
            from neutral_lib.sd_appearance.ordinary_glow import compatible_skin,validate_texture
        for gender in ('Male','Female'):
            base = 'Character/BloodElf/'+gender+'/BloodElf'+gender
            native_model = read(base+'.m2')
            if digest(native_model) != profile['models'][gender]:
                raise ValueError('Unsupported Blood Elf model fingerprint: '+gender)
            if not model_changes:
                continue
            source = base if mode == 'base' else 'Character/HighElf/'+gender+'/HighElf'+gender
            if mode == 'base':
                try:
                    client.find('Character/HighElf/'+gender+'/HighElf'+gender+'.m2')
                except FileNotFoundError:
                    pass
                else:
                    raise ValueError('Unrouted independent High Elf models already exist; restore a clean baseline first')
            data = read(source+'.m2')
            model = Model(data)
            original = Model(native_model)
            # Isolation may change standing tracks/camera, but not the HD mesh or rig.
            n,at = struct.unpack_from('<II',native_model,60)
            nn,aa = struct.unpack_from('<II',data,60)
            if (n != nn or native_model[at:at+n*48] != data[aa:aa+nn*48]
                    or model.parents != original.parents or model.pivots != original.pivots):
                raise ValueError('Isolated High Elf anatomy differs from the supported model')
            skins = {source+'%02d.skin'%i:read(source+'%02d.skin'%i)
                     for i in range(struct.unpack_from('<I',data,68)[0])}
            for i,skin in enumerate(skins.values()):
                expected=read(base+'%02d.skin'%i)
                if not (compatible_skin(skin,expected) if ordinary else skin==expected):
                    raise ValueError('Isolated High Elf equipment/skinning differs')
            external = {}
            for i in range(model.count):
                at = model.animations+i*64
                animation,subvariation = struct.unpack_from('<HH',data,at)
                flags = struct.unpack_from('<I',data,at+12)[0]
                if not flags&0x20 and not flags&0x40:
                    suffix = '%04d-%02d.anim'%(animation,subvariation)
                    external[suffix] = read(source+suffix)
            if ordinary:
                from neutral_lib.sd_appearance.ordinary_glow import apply
                validate_texture(data,native_model,read)
                apply(data,skins,args.eye_glow_factor,dict(external))
            else:glow(data,skins,args.eye_glow_factor,dict(external))
            assets[gender] = (source,data,skins,external)
        for name,expected in inputs.items():
            if digest(client.find(name)[0]) != expected:
                raise ValueError('Input changed during check: '+name)
    client_changes,server_changes,routing = {},{},{}
    sql = None
    if model_changes and mode == 'base':
        client_changes,server_changes,routing = isolate_models(originals,server_originals,args.male_id,args.female_id)
        sql = migration_sql(args.male_id,args.female_id)
    return dict(archive=archive,inputs=inputs,assets=assets,preserved=preserved,
                sections=sections,server_sections=server_sections,eyes=eyes,eye_engine=eye_engine,variant=variant,ordinary_glow=ordinary,archive_source_inputs=archive_inputs,mode=mode,sql=sql,routing=routing,
                client_changes=client_changes,server_changes=server_changes,server_originals=server_originals)


def build(args):
    output = args.output.resolve()
    if output.exists():
        raise ValueError('Build output must be a new directory')
    for source in (args.client_data.resolve(),args.server_dbc.resolve()):
        if source == output or source in output.parents or output in source.parents:
            raise ValueError('Build outside client/server directories')
    state = load(args)
    original_archive,original=archive_payloads(state['archive'])
    payloads = dict(original)
    changes,server_changes = state['client_changes'],state['server_changes']
    reports = {}
    allowed = {'DBFilesClient/'+n+'.dbc' for n in changes}
    for gender,(source,data,skins,external) in state['assets'].items():
        external = dict(external)
        if state['ordinary_glow']:
            from neutral_lib.sd_appearance.ordinary_glow import apply
            changed,skins,report=apply(data,skins,args.eye_glow_factor,external)
        else:changed,report=glow(data,skins,args.eye_glow_factor,external)
        unchanged_animation_records(data,changed)
        target = 'Character/HighElf/'+gender+'/HighElf'+gender
        copied = {target+'.m2':changed}
        for name,skin in skins.items():
            copied[target+name[len(source):]] = skin
        for suffix,animation in external.items():
            copied[target+suffix] = animation
        payloads.update(copied)
        allowed.update(copied)
        reports[gender] = dict(glow=report,all_bone_animation_records_unchanged=True,
                               portrait_unchanged=True,attachments_unchanged=True)
    eye_report = None
    if args.npc_eye_sets:
        sections,server_sections,textures,eye_report = state['eye_engine'].build(state['sections'],state['server_sections'],state['eyes'],
            progress=lambda g,f:print('Building NPC eyes: %s face %d'%(g,f),file=sys.stderr,flush=True))
        payloads.update(textures)
        allowed.update(textures)
        changes['CharSections'] = sections
        server_changes['CharSections'] = server_sections
    elif args.blue_eyes:
        sections,_ = blue_faces(state['sections'])
        changes['CharSections'] = sections
        server_changes['CharSections'] = blue_faces(state['server_originals']['CharSections'])[0]
    for name,data in changes.items():
        key = 'DBFilesClient/'+name+'.dbc'
        payloads[key] = data
        allowed.add(key)
        state['preserved'].pop(key,None)
    for name,data in original.items():
        if name not in allowed and payloads[name] != data:
            raise ValueError('Unrelated archive payload changed: '+name)
    output.parent.mkdir(parents=True,exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=output.name+'.staging-',dir=str(output.parent)))
    manifest = dict(format=1,native_format=1,profile=state['variant'].lower()+'-appearance',locale=args.locale,
        archive_priority='global-first',client_inputs={},client_payloads={},files=[],manual_sql={},
        dependencies=state['inputs'],archive_source_inputs=state['archive_source_inputs'],preserved_client_tables=state['preserved'],
        native_payloads={n:digest(v) for n,v in payloads.items()},baseline_mode=state['mode'],
        routing=state['routing'],models=reports,npc_eyes=eye_report,
        server_dependencies={n+'.dbc':digest(v) for n,v in state['server_originals'].items()},
        options=dict(blue_eyes=bool(args.blue_eyes or args.npc_eye_sets),npc_eye_sets=args.npc_eye_sets,
                     eye_glow_factor=args.eye_glow_factor,glow_effect='ordinary-blood-elf' if state['ordinary_glow'] else 'blue'),idle_animations_modified=False)
    (staging/'client').mkdir()
    path = staging/'client'/state['archive'].name
    write_archive(str(path),payloads)
    manifest['files'].append(dict(area='client',target=path.name,candidate='client/'+path.name,
        before=digest(original_archive) if original_archive is not None else None,after=digest(path.read_bytes())))
    (staging/'server').mkdir()
    for name,data in server_changes.items():
        path = staging/'server'/(name+'.dbc')
        path.write_bytes(data)
        manifest['files'].append(dict(area='server',target=path.name,candidate='server/'+path.name,
            before=digest(state['server_originals'][name]),after=digest(data)))
    if state['sql']:
        for name,text in zip(('install.sql','rollback.sql'),state['sql']):
            (staging/name).write_text(text,encoding='utf8')
            manifest['manual_sql'][name] = digest((staging/name).read_bytes())
    with MPQArchive(str(staging/manifest['files'][0]['candidate'])) as archive:
        for name,expected in manifest['native_payloads'].items():
            if digest(archive.read_file(name)) != expected:
                raise ValueError('Archive readback mismatch: '+name)
    if state['variant']=='SD':
        add_sd_locale_mirror(staging,manifest,args.client_data)
    write_json(staging/'manifest.json',manifest)
    os.replace(str(staging),str(output))
    return manifest


def add_sd_locale_mirror(bundle,manifest,client_data):
    """Keep an existing SD classless locale mirror in sync, preserving its payloads."""
    relative=manifest['files'][0]['target']
    suffix=Path(relative).stem.rsplit('-',1)[1]
    locale=manifest['locale']
    target=locale+'/patch-'+locale+'-'+suffix+'.MPQ'
    path=Path(client_data)/target
    if not path.is_file():return
    if any(r['target'].lower()==target.lower() for r in manifest['files']):
        raise ValueError('Locale mirror already added')
    _,previous=archive_payloads(Path(client_data)/relative)
    with MPQArchive(str(Path(bundle)/manifest['files'][0]['candidate'])) as new:
        updates={n:new.read_file(n) for n in manifest['native_payloads']
                 if n not in previous or digest(previous[n])!=manifest['native_payloads'][n]}
    with MPQArchive(str(path)) as mirror:
        contents={n.replace('\\','/'):mirror.read_file(n) for n in mirror.read_file('(listfile)').decode('utf8').splitlines() if n and n.lower()!='(listfile)'}
    for name in updates:
        if name in contents and name in previous and contents[name]!=previous[name]:
            raise ValueError('SD locale mirror has different appearance/model data: '+name)
        if name in contents and name not in previous and name in manifest['dependencies'] and digest(contents[name])!=manifest['dependencies'][name]:
            raise ValueError('SD locale mirror conflicts with source data: '+name)
    contents.update(updates)
    candidate='client/'+target
    output=Path(bundle)/candidate
    output.parent.mkdir(parents=True,exist_ok=True)
    write_archive(str(output),contents)
    with MPQArchive(str(output)) as mirror:
        for name,data in contents.items():
            if mirror.read_file(name)!=data:raise ValueError('Locale mirror readback mismatch: '+name)
    manifest['files'].append(dict(area='client',target=target,candidate=candidate,
        before=digest(path.read_bytes()),after=digest(output.read_bytes())))
    manifest['locale_mirror_preserved']=True


def install(args):
    manifest = file_install.load_manifest(args.bundle)
    for name,expected in manifest['server_dependencies'].items():
        if digest((args.server_dbc/name).read_bytes()) != expected:
            raise ValueError('Server baseline changed since build: '+name)
    result = native.install(args)
    verify(args.bundle,args.client_data,args.server_dbc)
    if not manifest.get('manual_sql'):
        path = args.receipt/'journal.json'
        state = json.loads(path.read_text(encoding='utf8'))
        state['status'] = 'installed-files-no-sql'
        file_install.save_journal(args.receipt,state)
        result.update(status=state['status'],next_step='No SQL required; restart and visually check both genders')
    return result


def verify(bundle,client_data,server_dbc):
    result = native.verify(bundle,client_data,server_dbc)
    manifest = file_install.load_manifest(bundle)
    written = {r['target'] for r in manifest['files'] if r['area']=='server'}
    for name,expected in manifest['server_dependencies'].items():
        if name not in written and digest((Path(server_dbc)/name).read_bytes()) != expected:
            raise ValueError('Preserved server routing changed: '+name)
    result['manual_sql'] = 'Required' if manifest.get('manual_sql') else 'Not required'
    return result


def main(argv=None,appearance_profile='HD'):
    if appearance_profile not in ('SD','HD'):
        raise ValueError('Unknown appearance profile')
    parser = argparse.ArgumentParser(description=appearance_profile+' High Elf eye/face appearance; installed animations are preserved')
    parser.set_defaults(appearance_profile=appearance_profile)
    actions = parser.add_subparsers(dest='action',required=True)
    for name in ('check','build','install','verify'):
        command = actions.add_parser(name)
        command.add_argument('--client-data',type=Path,required=True)
        command.add_argument('--server-dbc',type=Path,required=True)
        if name in ('check','build'):
            command.add_argument('--locale',default='enUS')
            command.add_argument('--base-patch',default='patch-z.mpq')
            command.add_argument('--male-id',type=int,default=40076)
            command.add_argument('--female-id',type=int,default=40075)
            command.add_argument('--blue-eyes',action='store_true')
            command.add_argument('--npc-eye-sets',action='store_true')
            command.add_argument('--eye-glow-factor',type=float,default=1.)
            if name == 'build':command.add_argument('--output',type=Path,required=True)
        else:command.add_argument('--bundle',type=Path,required=True)
        if name == 'install':
            command.add_argument('--receipt',type=Path,required=True)
            command.add_argument('--confirm-stopped',action='store_true',required=True)
    command = actions.add_parser('rollback')
    command.add_argument('--receipt',type=Path,required=True)
    command.add_argument('--confirm-stopped',action='store_true',required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == 'check':
            state = load(args)
            result = dict(compatible=True,baseline=state['mode'],sql_required=bool(state['sql']),
                          idle_animations_modified=False)
        elif args.action == 'build':
            state = build(args)
            result = dict(built=str(args.output),options=state['options'],sql_required=bool(state['manual_sql']))
        elif args.action == 'install':result = install(args)
        elif args.action == 'verify':
            result = verify(args.bundle,args.client_data,args.server_dbc)
        else:
            result = file_install.rollback(args.receipt)
            result = dict(status=result['status'],next_step='Apply receipt rollback.sql if present and previously installed')
    except (ValueError,OSError,KeyError,IndexError,struct.error) as exc:
        print('ERROR: '+str(exc),file=sys.stderr)
        return 1
    print(json.dumps(result,indent=2))
    return 0


if __name__ == '__main__':sys.exit(main())
