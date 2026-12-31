# SPDX-License-Identifier: GPL-2.0-only
"""Add optional eyes/glow to an SD idle bundle without another installation layer."""
from pathlib import Path
import struct
import sys

from .clientfs import ClientFiles
from .mpq import MPQArchive,write_archive
from .m2 import Model
from .util import digest
from .hd_appearance.appearance import blue_faces
from .appearance_bundle import unchanged_animation_records
from .sd_appearance import npc_eyes,ordinary_glow
from .baseline import align_face_ids


def check(client_data,server_dbc,locale,blue_eyes,npc_eye_sets,factor):
    if not 0<factor<=1:raise ValueError('Invalid eye glow factor')
    inputs={}
    sections=server_sections=assets=None
    archive_inputs=[]
    with ClientFiles(str(client_data),locale) as view:
        def read(name):
            data=view.find(name)[0];inputs[name]=digest(data);return data
        if blue_eyes or npc_eye_sets:
            sections=read('DBFilesClient/CharSections.dbc')
            server_sections=(Path(server_dbc)/'CharSections.dbc').read_bytes()
            blue_faces(sections)
            if npc_eye_sets:
                npc_eyes.check_tables(sections,align_face_ids(sections,server_sections))
                assets,archive_inputs=npc_eyes.load_from_client(view)
        if blue_eyes or npc_eye_sets or factor<1:
            for gender in ('Male','Female'):
                base='Character/BloodElf/'+gender+'/BloodElf'+gender
                data=read(base+'.m2');model=Model(data)
                ordinary_glow.validate_texture(data,data,read)
                skins={base+'%02d.skin'%i:read(base+'%02d.skin'%i) for i in range(struct.unpack_from('<I',data,68)[0])}
                external={}
                for i in range(model.count):
                    at=model.animations+i*64;flags=struct.unpack_from('<I',data,at+12)[0]
                    if not flags&0x20 and not flags&0x40:
                        animation,variant=struct.unpack_from('<HH',data,at)
                        suffix='%04d-%02d.anim'%(animation,variant)
                        external[suffix]=read(base+suffix)
                ordinary_glow.apply(data,skins,factor,external)
    return dict(inputs=inputs,sections=sections,server_sections=server_sections,assets=assets,archive_source_inputs=archive_inputs)


def include_in_bundle(bundle,manifest,client_data,server_dbc,blue_eyes,npc_eye_sets,factor):
    state=check(client_data,server_dbc,manifest['locale'],blue_eyes,npc_eye_sets,factor)
    bundle=Path(bundle)
    archive_rows=[r for r in manifest['files'] if r['area']=='client']
    with MPQArchive(str(bundle/archive_rows[0]['candidate'])) as archive:
        payloads={n.replace('\\','/'):archive.read_file(n) for n in archive.read_file('(listfile)').decode().splitlines() if n and n.lower()!='(listfile)'}
    if blue_eyes or npc_eye_sets or factor<1:
        for gender in ('Male','Female'):
            base='Character/HighElf/'+gender+'/HighElf'+gender
            data=payloads[base+'.m2']
            skins={n:v for n,v in payloads.items() if n.startswith(base) and n.endswith('.skin')}
            external={n[len(base):]:v for n,v in payloads.items() if n.startswith(base) and n.endswith('.anim')}
            original_external=dict(external)
            changed,skins,report=ordinary_glow.apply(data,skins,factor,external)
            unchanged_animation_records(data,changed)
            payloads[base+'.m2']=changed
            payloads.update(skins)
            payloads.update({base+suffix:value for suffix,value in external.items()})
            manifest['models'][gender]['glow']=report
            manifest['models'][gender]['unchanged_external_animations']=sum(original_external[n]==v for n,v in external.items())
            manifest['models'][gender]['output_sha256']=digest(changed)
    sections=None
    if npc_eye_sets:
        sections,server_sections,textures,report=npc_eyes.build(state['sections'],align_face_ids(state['sections'],state['server_sections']),state['assets'],
            progress=lambda gender,face:print('Building NPC eyes: %s face %d/10'%(gender,face),file=sys.stderr,flush=True))
        payloads.update(textures);manifest['npc_eyes']=report
    elif blue_eyes:
        sections,_=blue_faces(state['sections']);server_sections=blue_faces(state['server_sections'])[0]
    if sections is not None:
        key='DBFilesClient/CharSections.dbc';payloads[key]=sections
        manifest['preserved_client_tables'].pop(key,None)
        path=bundle/'server/CharSections.dbc';path.write_bytes(server_sections)
        manifest['files'].append(dict(area='server',target='CharSections.dbc',candidate='server/CharSections.dbc',
            before=digest(state['server_sections']),after=digest(server_sections)))
    for row in archive_rows:
        path=bundle/row['candidate'];write_archive(str(path),payloads)
        with MPQArchive(str(path)) as archive:
            for name,data in payloads.items():
                if archive.read_file(name)!=data:raise ValueError('SD eye archive readback mismatch: '+name)
        row['after']=digest(path.read_bytes())
    manifest['archive_source_inputs']=state['archive_source_inputs']
    manifest['options']['glow_effect']='ordinary-blood-elf'
    manifest['client_inputs'].update(state['inputs'])
    manifest['client_payloads']={name:digest(data) for name,data in payloads.items()}
