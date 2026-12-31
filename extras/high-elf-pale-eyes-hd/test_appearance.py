# SPDX-License-Identifier: GPL-2.0-only
"""Standalone routing guards and opt-in native/idle appearance install checks."""
import argparse
import json
import os
from pathlib import Path
import shutil
import struct
import tempfile
import unittest

import hd_appearance as tool
from neutral_lib import install as files
from neutral_lib.dbc import Dbc
from neutral_lib.mpq import MPQArchive, write_archive
from neutral_lib.routing import isolate_models
from neutral_lib.util import digest


def fixture():
    def table(rows,fields,strings=b'\0'):
        return struct.pack('<4sIIII',b'WDBC',len(rows),fields,fields*4,len(strings))+b''.join(
            struct.pack('<%dI'%fields,*r) for r in rows)+strings
    male=b'Character\\BloodElf\\Male\\BloodElfMale.mdx\0'
    female=b'Character\\BloodElf\\Female\\BloodElfFemale.mdx\0'
    return dict(ChrRaces=table([[10,0,0,0,15476,15475],[12,0,0,0,15476,15475]],6),
        CreatureDisplayInfo=table([[15476,2208],[15475,2209]],2),
        CreatureModelData=table([[2208,0,1],[2209,0,1+len(male)]],3,b'\0'+male+female))


class SourceChecks(unittest.TestCase):
    def test_base_and_isolated_routing_are_accepted(self):
        source=fixture()
        self.assertEqual(tool.routing_mode(source,source,40076,40075),'base')
        client,server,_=isolate_models(source,source)
        self.assertEqual(tool.routing_mode(client,server,40076,40075),'isolated')

    def test_mismatched_routing_is_rejected(self):
        source=fixture();client,server,_=isolate_models(source,source)
        with self.assertRaisesRegex(ValueError,'routing differs'):
            tool.routing_mode(source,server,40076,40075)

    def test_shared_horde_routing_cannot_change(self):
        source=fixture();table=Dbc(source['ChrRaces']);table.set(table.rows[0],4,40076)
        source['ChrRaces']=table.dump()
        with self.assertRaisesRegex(ValueError,'Horde'):
            tool.routing_mode(source,source,40076,40075)

    def test_wrong_isolated_model_path_is_rejected(self):
        source=fixture();client,server,_=isolate_models(source,source)
        table=Dbc(client['CreatureModelData']);table.set(table.keyed()[40076],2,1)
        client['CreatureModelData']=table.dump()
        with self.assertRaisesRegex(ValueError,'model path'):
            tool.routing_mode(client,server,40076,40075)

    def test_noop_and_invalid_glow_are_rejected_before_file_reads(self):
        for factor in (0,1.5,1):
            args=argparse.Namespace(blue_eyes=False,npc_eye_sets=False,eye_glow_factor=factor)
            with self.subTest(factor=factor),self.assertRaises(ValueError):tool.load(args)


@unittest.skipUnless(os.environ.get('HIGH_ELF_HD_APPEARANCE_CASES'),
                     'Requires compact authorized baseline(s) and standalone appearance bundles')
class LocalBundleChecks(unittest.TestCase):
    def test_standalone_and_layered_bundles_preserve_animation_and_rollback(self):
        for case in json.loads(os.environ['HIGH_ELF_HD_APPEARANCE_CASES']):
            bundle=Path(case['bundle']);client=Path(case['client_data']);server=Path(case['server_dbc'])
            with self.subTest(bundle=bundle):
                manifest=files.load_manifest(bundle)
                self.assertFalse(manifest['idle_animations_modified'])
                self.assertFalse(any(n.startswith('Character/NightElf/') for n in manifest['dependencies']))
                ordinary=manifest['options'].get('glow_effect')=='ordinary-blood-elf'
                expected_sql=manifest['baseline_mode']=='base' and (manifest['options']['eye_glow_factor']<1 or ordinary)
                self.assertEqual(bool(manifest['manual_sql']),expected_sql)
                with tool.native.client_view(client,manifest['locale']) as view:
                    originals={n:view.find(n)[0] for n in manifest['dependencies']}
                with MPQArchive(str(bundle/manifest['files'][0]['candidate'])) as candidate:
                    for gender in ('Male','Female'):
                        if manifest['options']['eye_glow_factor']<1 or ordinary:
                            source=('Character/BloodElf/' if manifest['baseline_mode']=='base' else 'Character/HighElf/')
                            source+=gender+'/'+('BloodElf' if manifest['baseline_mode']=='base' else 'HighElf')+gender+'.m2'
                            target='Character/HighElf/'+gender+'/HighElf'+gender+'.m2'
                            tool.unchanged_animation_records(originals[source],candidate.read_file(target))
                            if ordinary and manifest['options']['eye_glow_factor']==1:
                                self.assertEqual(originals[source],candidate.read_file(target))
                    if manifest['options']['eye_glow_factor']==1 and not ordinary:
                        self.assertEqual([r['target'] for r in manifest['files'] if r['area']=='server'],['CharSections.dbc'])
                        self.assertFalse(manifest['routing'])
                with tempfile.TemporaryDirectory(prefix='hd-appearance-') as directory:
                    root=Path(directory);data=root/'client/Data';dbc=root/'server/dbc'
                    (data/manifest['locale']).mkdir(parents=True);dbc.mkdir(parents=True)
                    write_archive(data/'patch-A.MPQ',originals)
                    from neutral_lib.baseline import archive_payloads
                    grouped={}
                    for source in manifest.get('archive_source_inputs',[]):
                        grouped.setdefault(source['archive'],[]).append(source)
                    for relative,sources in grouped.items():
                        _,contents=archive_payloads(data/relative)
                        with MPQArchive(str(client/relative)) as archive:
                            contents.update({r['name']:archive.read_file(r['name']) for r in sources})
                        (data/relative).parent.mkdir(parents=True,exist_ok=True)
                        write_archive(data/relative,contents)
                    archive=manifest['files'][0]['target']
                    for row in manifest['files']:
                        if row['area']=='client' and row['before'] is not None:
                            (data/row['target']).parent.mkdir(parents=True,exist_ok=True)
                            shutil.copy2(client/row['target'],data/row['target'])
                    for row in manifest['files']:
                        if row['area']=='server':shutil.copy2(server/row['target'],dbc/row['target'])
                    for name in manifest['server_dependencies']:
                        if not (dbc/name).exists():shutil.copy2(server/name,dbc/name)
                    args=argparse.Namespace(bundle=bundle,client_data=data,server_dbc=dbc,receipt=root/'receipt')
                    # Even server tables that this layer does not replace are dependencies.
                    protected=dbc/'ChrRaces.dbc';original_routing=protected.read_bytes()
                    protected.write_bytes(original_routing+b'operator-edit')
                    with self.assertRaisesRegex(ValueError,'Server baseline changed'):tool.install(args)
                    self.assertFalse(args.receipt.exists())
                    protected.write_bytes(original_routing)
                    result=tool.install(args)
                    self.assertEqual(result['status'],'installed-files-sql-pending' if expected_sql else 'installed-files-no-sql')
                    self.assertTrue(tool.verify(bundle,data,dbc)['verified'])
                    if not any(r['area']=='server' and r['target']=='ChrRaces.dbc' for r in manifest['files']):
                        protected.write_bytes(original_routing+b'operator-edit')
                        with self.assertRaisesRegex(ValueError,'Preserved server routing'):tool.verify(bundle,data,dbc)
                        protected.write_bytes(original_routing)
                    with tool.native.client_view(data,manifest['locale']) as installed:
                        for name,original in originals.items():
                            if name.startswith('Character/BloodElf/'):
                                self.assertEqual(installed.find(name)[0],original)
                    first=manifest['files'][0];destination=data/first['target'];installed_bytes=destination.read_bytes()
                    destination.write_bytes(installed_bytes+b'operator-edit')
                    with self.assertRaises(ValueError):files.rollback(args.receipt)
                    destination.write_bytes(installed_bytes)
                    files.rollback(args.receipt)
                    if first['before'] is None:self.assertFalse(destination.exists())
                    else:self.assertEqual(digest(destination.read_bytes()),first['before'])
                    for row in manifest['files']:
                        if row['area']=='server':self.assertEqual(digest((dbc/row['target']).read_bytes()),row['before'])
                        elif row['before'] is None:self.assertFalse((data/row['target']).exists())
                        else:self.assertEqual(digest((data/row['target']).read_bytes()),row['before'])


if __name__=='__main__':unittest.main()
