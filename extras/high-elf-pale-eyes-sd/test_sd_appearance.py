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
from neutral_lib.sd_appearance import npc_eyes,painted_eyes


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
    def test_iris_rim_is_round_and_preserves_highlight_sclera_and_skin(self):
        before=[(160,125,100,255)]*(128*96);after=list(before)
        colors={}
        for y in range(40,48):
            for x in range(18,28):
                after[y*128+x]=(130,150,220,255);colors[x,y]=(130,150,220)
        after[42*128+19]=before[42*128+19]
        after[43*128+22]=(250,250,250,255)
        untouched=list(after)
        painted_eyes.define_iris_edge(before,after,colors)
        self.assertEqual(after[43*128+19],after[43*128+26])
        self.assertLess(after[43*128+26][2],untouched[43*128+26][2])
        self.assertEqual(after[43*128+22],untouched[43*128+22])
        self.assertEqual(after[42*128+19],before[42*128+19])
        for i,(a,b) in enumerate(zip(untouched,after)):
            if not 40<=i//128<=47:self.assertEqual(a,b)

    def test_subtle_shift_preserves_blue_violet_and_white_pixels(self):
        pixels=[(160,125,100,255)]*(128*64)
        pixels[6*128+18]=(80,120,60,255)
        pixels[10*128+23]=(120,140,220,255)
        pixels[11*128+23]=(250,250,250,255)
        after=painted_eyes.female_subtle(pixels)
        self.assertNotEqual(after[6*128+18],pixels[6*128+18])
        self.assertEqual(after[10*128+23],pixels[10*128+23])
        self.assertEqual(after[11*128+23],pixels[11*128+23])
        self.assertEqual(max(after[6*128+18][:3]),max(pixels[6*128+18][:3]))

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
        with patch.object(painted_eyes,'decode',return_value=(256,64,[])):
            with self.assertRaisesRegex(ValueError,'SD face atlas'):npc_eyes.face_parts(b'',b'')


@unittest.skipUnless(os.environ.get('HIGH_ELF_SD_EYE_BUNDLE') and os.environ.get('HIGH_ELF_SD_ACCEPTED_DATA'),
                     'Requires a generated SD bundle and accepted local client')
class LocalEyeChecks(unittest.TestCase):
    def test_all_eight_hundred_textures_and_ordinary_glow_match_accepted_client(self):
        from neutral_lib import native
        bundle=Path(os.environ['HIGH_ELF_SD_EYE_BUNDLE']);accepted=Path(os.environ['HIGH_ELF_SD_ACCEPTED_DATA'])
        manifest=json.loads((bundle/'manifest.json').read_text(encoding='utf8'))
        payloads=manifest.get('native_payloads',manifest['client_payloads']);count=0
        with MPQArchive(str(bundle/manifest['files'][0]['candidate'])) as output,native.client_view(accepted,'enUS') as live:
            for name in payloads:
                if '/EyeSets/' in name:
                    self.assertEqual(output.read_file(name),live.find(name)[0],name);count+=1
            self.assertEqual(count,800)
            for gender in ('Male','Female'):
                for lod in range(4):
                    name='Character/HighElf/'+gender+'/HighElf'+gender+'%02d.skin'%lod
                    self.assertEqual(output.read_file(name),live.find(name)[0],name)
        self.assertEqual(manifest['options']['glow_effect'],'ordinary-blood-elf')

if __name__=='__main__':unittest.main()
