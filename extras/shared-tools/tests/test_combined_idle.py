# SPDX-License-Identifier: GPL-2.0-only
"""Opt-in SD/HD combined-bundle preservation and recovery checks."""
import argparse
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from neutral_lib import install, native
from neutral_lib.clientfs import ClientFiles
from neutral_lib.dbc import Dbc
from neutral_lib.mpq import MPQArchive, write_archive
from neutral_lib.util import digest


@unittest.skipUnless(os.environ.get('HIGH_ELF_COMBINED_IDLE_CASES'),
                     'Requires local SD/HD player-only and combined bundles')
class CombinedIdleChecks(unittest.TestCase):
    def test_only_npc_display_records_change_and_both_profiles_roll_back_exactly(self):
        for case in json.loads(os.environ['HIGH_ELF_COMBINED_IDLE_CASES']):
            with self.subTest(profile=case['profile']):
                bundle,plain=Path(case['bundle']),Path(case['plain'])
                client,server=Path(case['client_data']),Path(case['server_dbc'])
                manifest=install.load_manifest(bundle)
                baseline=install.load_manifest(plain)
                self.assertNotIn('npc_aliases',baseline)
                self.assertEqual(manifest['npc_scope'],dict(templates=149,slots=195,aliases=164))
                aliases={int(k):v for k,v in manifest['npc_aliases'].items()}
                for row in manifest['files']:
                    if row['area']=='client':
                        with MPQArchive(str(bundle/row['candidate'])) as actual,MPQArchive(str(plain/row['candidate'])) as original:
                            names=[n for n in original.read_file('(listfile)').decode().splitlines() if n and n.lower()!='(listfile)']
                            for name in names:
                                a,b=original.read_file(name),actual.read_file(name)
                                if name.replace('\\','/').lower()!='dbfilesclient/creaturedisplayinfo.dbc':
                                    self.assertEqual(a,b,name)
                                    continue
                                old,new=Dbc(a),Dbc(b)
                                old_rows,new_rows=old.keyed(),new.keyed()
                                self.assertEqual(old.strings,new.strings)
                                self.assertEqual(len(new.rows),len(old.rows)+len(aliases))
                                for key,value in old_rows.items():self.assertEqual(value,new_rows[key])
                                for source,alias in aliases.items():
                                    original_row=old_rows[source];new_row=new_rows[alias]
                                    self.assertEqual(original_row[8:],new_row[8:])
                                    self.assertEqual(new.u(new_row,1),40076 if old.u(original_row,1)==2208 else 40075)
                    elif row['target']!='CreatureDisplayInfo.dbc':
                        self.assertEqual((bundle/row['candidate']).read_bytes(),(plain/row['candidate']).read_bytes())
                with tempfile.TemporaryDirectory(prefix='combined-idle-') as directory:
                    root=Path(directory);data=root/'Data';dbc=root/'dbc'
                    (data/manifest['locale']).mkdir(parents=True);dbc.mkdir()
                    view=native.client_view(client,manifest['locale']) if case['profile']=='HD' else ClientFiles(str(client),manifest['locale'])
                    with view:
                        dependencies=manifest.get('dependencies',manifest['client_inputs'])
                        write_archive(data/'common.MPQ',{name:view.find(name)[0] for name in dependencies})
                    for row in manifest['files']:
                        if row['area']=='client' and row['before'] is not None:
                            target=data/row['target'];target.parent.mkdir(parents=True,exist_ok=True)
                            shutil.copy2(client/row['target'],target)
                        if row['area']=='server':shutil.copy2(server/row['target'],dbc/row['target'])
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
