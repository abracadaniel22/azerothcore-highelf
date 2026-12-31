# SPDX-License-Identifier: GPL-2.0-only
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import sd_appearance
from neutral_lib.dbc import Dbc
from neutral_lib.hd_appearance import npc_eyes as common
from neutral_lib.mpq import MPQArchive
from neutral_lib.sd_appearance import npc_eyes


def sections():
    rows=[];strings=bytearray(b'\0');assets={}
    def string(value):
        at=len(strings);strings.extend(value.encode()+b'\0');return at
    for sex,gender in ((0,'Male'),(1,'Female')):
        for skin in range(10):
            for face in range(20):
                paths=[]
                for part in ('Lower','Upper'):
                    path='Character/HighElf/'+gender+'/HighElf'+gender+'Face'+part+'%02d_%02d.blp'%(face,skin)
                    paths.append(string(path.replace('/','\\')))
                    assets[path.replace('HighElf','BloodElf')]=b'local-source'
                rows.append([len(rows)+1,12,sex,1,*paths,0,4 if face>=10 else 1,face,skin])
    rows.append([31000,1,0,0,0,0,0,1,0,0])
    data=struct.pack('<4sIIII',b'WDBC',len(rows),10,40,len(strings))+b''.join(struct.pack('<10I',*r) for r in rows)+strings
    return data,assets


class SourceChecks(unittest.TestCase):
    def test_new_faces_use_free_selectable_ids_below_fallback_range(self):
        data,assets=sections()
        def renderer(sex,originals,assets):
            images={f:[(0,0,0,255)] for f in originals}
            return (('MaleNPC',images),('FemaleNPC',images))
        with patch.object(common,'encode',return_value=(b'encoded-eye',{})):
            client,server,textures,report=common.build(data,data,assets,renderer=renderer,profile_path=npc_eyes.PROFILE)
        before=Dbc(data);after=Dbc(client);existing=set(before.keyed())
        added=set(after.keyed())-existing
        self.assertEqual(len(added),200)
        self.assertTrue(all(26000<=identity<30000 for identity in added))
        self.assertEqual(client,server)
        self.assertEqual(len(textures),800)
        self.assertEqual(report['faces_per_gender_per_natural_skin'],20)
        self.assertEqual(after.keyed()[31000],before.keyed()[31000])

    def test_exhausted_face_id_range_is_rejected(self):
        data,assets=sections()
        with tempfile.TemporaryDirectory() as directory:
            profile=Path(directory)/'profile.json'
            profile.write_text(json.dumps(dict(new_face_id_range=[1,100],allow_high_elf_source_paths=True)))
            with self.assertRaisesRegex(ValueError,'free selectable'):
                common.build(data,data,assets,renderer=lambda *args:None,profile_path=profile)

    def test_hd_dimensions_are_rejected_by_sd_renderer(self):
        with patch.object(npc_eyes,'decode',return_value=(256,64,[])):
            with self.assertRaisesRegex(ValueError,'SD face atlas'):npc_eyes.face_parts(b'',b'')


@unittest.skipUnless(os.environ.get('HIGH_ELF_SD_EYE_BUNDLE') and os.environ.get('HIGH_ELF_SD_CLIENT_DATA'),
                     'Requires authorized SD client and generated eye bundle')
class LocalEyeChecks(unittest.TestCase):
    def test_native_formats_models_and_all_unrelated_archive_payloads_are_preserved(self):
        bundle=Path(os.environ['HIGH_ELF_SD_EYE_BUNDLE']);client=Path(os.environ['HIGH_ELF_SD_CLIENT_DATA'])
        manifest=json.loads((bundle/'manifest.json').read_text())
        self.assertFalse(manifest['manual_sql'])
        with MPQArchive(str(bundle/manifest['files'][0]['candidate'])) as output, MPQArchive(str(client/manifest['files'][0]['target'])) as original:
            changed=[]
            for name in original.read_file('(listfile)').decode('utf8').splitlines():
                if name and name.lower()!='(listfile)' and original.read_file(name)!=output.read_file(name):changed.append(name.replace('\\','/'))
            self.assertEqual(changed,['DBFilesClient/CharSections.dbc'])
            count=0
            with sd_appearance.native.client_view(client,'enUS') as source:
                for name in manifest['native_payloads']:
                    if '/EyeSets/' not in name:continue
                    gender='Male' if '/Male/' in name else 'Female'
                    filename=Path(name).name
                    native=source.find('Character/BloodElf/'+gender+'/'+filename)[0]
                    generated=output.read_file(name)
                    self.assertEqual(generated[:148],native[:148])
                    self.assertEqual(len(generated),len(native));count+=1
                    # SD has painted eyes, not an HD iris island: protect the
                    # forehead, mouth, cheeks, neck and the rest of the atlas.
                    w,h,old_pixels=npc_eyes.decode(native)
                    _,_,new_pixels=npc_eyes.decode(generated)
                    offset=32 if 'Lower' in filename else 0
                    bounds=(12,35,29,47) if gender=='Male' else (11,36,34,53)
                    for i,(old,new) in enumerate(zip(old_pixels,new_pixels)):
                        x,y=i%w,i//w+offset
                        if not(bounds[0]<=x<bounds[1] and bounds[2]<=y<bounds[3]):
                            self.assertEqual(old,new)
            self.assertEqual(count,800)
            table=Dbc(output.read_file('DBFilesClient/CharSections.dbc'));before=Dbc(original.read_file('DBFilesClient/CharSections.dbc'))
            added=set(table.keyed())-set(before.keyed())
            self.assertTrue(all(26000<=i<30000 for i in added));self.assertEqual(len(added),200)
            for sex in (0,1):
                for skin in range(10):
                    choices={table.u(r,8) for r in table.rows if table.u(r,1)==12 and table.u(r,2)==sex and table.u(r,3)==1 and table.u(r,9)==skin and table.u(r,7)&1}
                    self.assertEqual(choices,set(range(10,30)))
        for row in manifest['files'][1:]:
            if row['area']!='client':continue
            with MPQArchive(str(bundle/row['candidate'])) as after, MPQArchive(str(client/row['target'])) as before:
                changed=[n.replace('\\','/') for n in before.read_file('(listfile)').decode('utf8').splitlines()
                         if n and n.lower()!='(listfile)' and before.read_file(n)!=after.read_file(n)]
                self.assertEqual(changed,['DBFilesClient/CharSections.dbc'])


if __name__=='__main__':unittest.main()
