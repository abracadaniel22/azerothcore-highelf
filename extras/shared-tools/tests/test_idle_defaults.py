# SPDX-License-Identifier: GPL-2.0-only
import argparse
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from neutral_lib.idle_appearance import add_options,resolve
from neutral_lib import native,install
from neutral_lib.clientfs import ClientFiles
from neutral_lib.dbc import Dbc
from neutral_lib.mpq import MPQArchive,write_archive
from neutral_lib.appearance_bundle import unchanged_animation_records
from neutral_lib.util import digest


class IdleDefaultOptions(unittest.TestCase):
    def options(self,*args,profile='HD'):
        parser=argparse.ArgumentParser();add_options(parser,profile=profile)
        return resolve(parser.parse_args(args))

    def test_full_eye_package_is_default(self):
        options=self.options()
        self.assertTrue(options.npc_eye_sets)
        self.assertEqual(options.eye_glow_factor,.4)

    def test_sd_uses_native_ordinary_glow_by_default(self):
        options=self.options(profile='SD')
        self.assertTrue(options.npc_eye_sets)
        self.assertEqual(options.eye_glow_factor,1.)

    def test_keep_base_appearance_restores_all_original_choices(self):
        options=self.options('--keep-base-appearance','--blue-eyes')
        self.assertFalse(options.npc_eye_sets)
        self.assertFalse(options.blue_eyes)
        self.assertEqual(options.eye_glow_factor,1)

    def test_explicit_glow_and_no_eye_artwork_options(self):
        options=self.options('--no-npc-eye-sets','--eye-glow-factor','1')
        self.assertFalse(options.npc_eye_sets)
        self.assertEqual(options.eye_glow_factor,1)
        for factor in ('0','1.1','nan'):
            with self.assertRaises(ValueError):self.options('--eye-glow-factor',factor)


@unittest.skipUnless(os.environ.get('HIGH_ELF_FULL_IDLE_CASES'),'Requires full-default SD/HD bundles and accepted eye references')
class FullIdleChecks(unittest.TestCase):
    def test_eyes_pose_and_npcs_share_one_verified_reversible_bundle(self):
        for case in json.loads(os.environ['HIGH_ELF_FULL_IDLE_CASES']):
            with self.subTest(profile=case['profile']):
                bundle=Path(case['bundle']);manifest=install.load_manifest(bundle)
                client,server=Path(case['client_data']),Path(case['server_dbc'])
                self.assertTrue(manifest['options']['npc_eye_sets'])
                self.assertTrue(manifest['options']['blue_eyes'])
                self.assertEqual(manifest['options']['eye_glow_factor'],1. if case['profile']=='SD' else .4)
                if case['profile']=='SD':self.assertEqual(manifest['options']['glow_effect'],'ordinary-blood-elf')
                self.assertEqual(manifest['npc_scope']['templates'],149)
                with MPQArchive(str(bundle/manifest['files'][0]['candidate'])) as actual,MPQArchive(case['accepted_eyes']) as eyes,MPQArchive(case['pose_reference']) as pose:
                    face_names=[n for n in manifest.get('native_payloads',manifest['client_payloads']) if '/EyeSets/' in n]
                    self.assertEqual(len(face_names),800 if case['profile']=='SD' else 600)
                    for name in face_names:self.assertEqual(actual.read_file(name),eyes.read_file(name),name)
                    sections=Dbc(actual.read_file('DBFilesClient/CharSections.dbc'))
                    server_sections=Dbc((bundle/'server/CharSections.dbc').read_bytes())
                    def selected(table):
                        return {tuple(table.u(r,f) for f in (0,1,2,3,7,8,9)) for r in table.rows
                                if table.u(r,1)==12 and table.u(r,3)==1 and table.u(r,9)<10 and table.u(r,7)&1}
                    self.assertEqual(selected(sections),selected(server_sections))
                    original_server=Dbc((server/'CharSections.dbc').read_bytes())
                    after=server_sections.keyed()
                    self.assertTrue(server_sections.strings.startswith(original_server.strings))
                    for row in original_server.rows:
                        if original_server.u(row,1)!=12:
                            self.assertEqual(row,after[original_server.u(row,0)])
                    for sex in (0,1):
                        for skin in range(10):
                            faces={sections.u(r,8) for r in sections.rows if sections.u(r,1)==12 and sections.u(r,2)==sex and sections.u(r,3)==1 and sections.u(r,9)==skin and sections.u(r,7)&1}
                            self.assertEqual(faces,set(range(10,30)))
                    for gender in ('Male','Female'):
                        name='Character/HighElf/'+gender+'/HighElf'+gender+'.m2'
                        if case['profile']=='HD':
                            # HD applies glow before appending final arm tracks,
                            # so their offsets differ from a no-glow build. The
                            # accepted full model is the stronger comparison.
                            self.assertEqual(actual.read_file(name),eyes.read_file(name))
                        else:
                            unchanged_animation_records(pose.read_file(name),actual.read_file(name))
                with tempfile.TemporaryDirectory(prefix='full-idle-') as directory:
                    root=Path(directory);data=root/'Data';dbc=root/'dbc'
                    (data/manifest['locale']).mkdir(parents=True);dbc.mkdir()
                    view=native.client_view(client,manifest['locale']) if case['profile']=='HD' else ClientFiles(str(client),manifest['locale'])
                    with view:
                        dependencies=manifest.get('dependencies',manifest['client_inputs'])
                        write_archive(data/'common.MPQ',{name:view.find(name)[0] for name in dependencies})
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
                    for row in manifest['files']:
                        if row['area']=='server':shutil.copy2(server/row['target'],dbc/row['target'])
                        elif row['before'] is not None:
                            target=data/row['target'];target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(client/row['target'],target)
                    receipt=root/'receipt'
                    if case['profile']=='HD':
                        native.install(argparse.Namespace(bundle=bundle,client_data=data,server_dbc=dbc,receipt=receipt))
                        self.assertTrue(native.verify(bundle,data,dbc)['verified'])
                    else:
                        install.install_bundle(bundle,data,dbc,receipt)
                        install.verify_bundle(bundle,data,dbc)
                    install.rollback(receipt)
                    for row in manifest['files']:
                        target=(data if row['area']=='client' else dbc)/row['target']
                        if row['before'] is None:self.assertFalse(target.exists())
                        else:self.assertEqual(digest(target.read_bytes()),row['before'])
