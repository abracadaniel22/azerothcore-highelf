# SPDX-License-Identifier: GPL-2.0-only
"""Eye-palette guards plus opt-in comparison with the accepted local appearance."""
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import hd_appearance  # Establish the sibling shared-tool path for module-level tests.
from neutral_lib.hd_appearance import npc_eyes
from neutral_lib.hd_appearance.eye_textures import decode,encode
from neutral_lib.dbc import Dbc
from neutral_lib.mpq import MPQArchive


def blp_fixture():
    w,h=16,8
    palette=bytearray(1024)
    for i in range(256):palette[i*4:i*4+4]=bytes((i,i,i,0))
    palette[:4]=bytes((60,80,100,0));palette[4:8]=bytes((200,220,0,0))
    offsets=[0]*16;sizes=[0]*16;payload=bytearray(palette);level=0;mw,mh=w,h
    while True:
        offsets[level]=148+len(payload);sizes[level]=mw*mh
        indices=bytearray(mw*mh)
        if level==0:
            for y in range(2,5):
                for x in range(5,9):indices[y*mw+x]=1
        payload.extend(indices)
        if mh==1:break
        mw//=2;mh//=2;level+=1
    return struct.pack('<4sI4BII',b'BLP2',1,1,0,8,1,w,h)+struct.pack('<16I',*offsets)+struct.pack('<16I',*sizes)+payload


def section_fixture():
    rows=[];strings=bytearray(b'\0')
    def string(value):
        at=len(strings);strings.extend(value.encode()+b'\0');return at
    for sex,gender in ((0,'Male'),(1,'Female')):
        for skin in range(10):
            rows.append([len(rows)+1,12,sex,0,0,0,0,17,0,skin])
            for face in range(20):
                base='Character\\BloodElf\\'+gender+'\\BloodElf'+gender+'Face'
                rows.append([len(rows)+1,12,sex,1,string(base+'Lower%02d_%02d.blp'%(face,skin)),
                             string(base+'Upper%02d_%02d.blp'%(face,skin)),0,1 if face<10 else 4,face,skin])
    return struct.pack('<4sIIII',b'WDBC',len(rows),10,40,len(strings))+b''.join(struct.pack('<10I',*r) for r in rows)+strings


class EyeSourceChecks(unittest.TestCase):
    def test_original_encoding_header_and_non_eye_pixels_are_preserved(self):
        original=blp_fixture();w,h,pixels=decode(original);wanted=list(pixels)
        changed={y*w+x for y in range(2,5) for x in range(5,9)}
        for i in changed:wanted[i]=(100,90,180,255)
        after,report=encode(original,wanted)
        self.assertEqual(after[:148],original[:148]);self.assertEqual(len(after),len(original))
        _,_,decoded=decode(after)
        for i in range(w*h):
            if i not in changed:self.assertEqual(decoded[i],pixels[i])
        self.assertNotEqual(decoded[next(iter(changed))],pixels[next(iter(changed))])
        self.assertTrue(report['unedited_pixels_exact_at_every_mip'])

    def test_bgra_format_that_failed_in_game_is_rejected(self):
        data=bytearray(blp_fixture());data[8]=3
        with self.assertRaises(ValueError):decode(bytes(data))

    def test_truncated_texture_is_rejected(self):
        with self.assertRaises(ValueError):decode(blp_fixture()[:1200])

    def test_supported_sections_pass_and_body_records_are_unchanged(self):
        source=section_fixture();result=npc_eyes.check_tables(source,source)
        self.assertEqual(result['faces_per_natural_skin'],20)
        ct,st,_=npc_eyes._tables(source,source)
        before=Dbc(source)
        for old,new in zip(before.rows,ct.rows):
            if before.u(old,3)==0:self.assertEqual(old,new)

    def test_already_installed_slots_are_rejected(self):
        table=Dbc(section_fixture());row=bytearray(table.rows[11]);table.set(row,0,99999);table.set(row,8,20);table.rows.append(row)
        with self.assertRaisesRegex(ValueError,'already exist'):npc_eyes.check_tables(table.dump(),table.dump())

    def test_incomplete_face_bank_is_rejected(self):
        table=Dbc(section_fixture());table.rows=[r for r in table.rows if not(table.u(r,2)==1 and table.u(r,3)==1 and table.u(r,8)==19 and table.u(r,9)==9)]
        with self.assertRaises(ValueError):npc_eyes.check_tables(table.dump(),table.dump())

    def test_mismatched_server_ids_are_rejected(self):
        client=section_fixture();table=Dbc(client)
        row=next(r for r in table.rows if table.u(r,2)==0 and table.u(r,3)==1 and table.u(r,8)==10)
        table.set(row,0,99999)
        with self.assertRaisesRegex(ValueError,'metadata differs'):npc_eyes.check_tables(client,table.dump())

    def test_modified_local_texture_is_rejected_by_fingerprint(self):
        with tempfile.TemporaryDirectory() as directory:
            profile=Path(directory)/'profile.json';profile.write_text(json.dumps(dict(format=1,inputs={'test.blp':'0'*64})))
            with patch.object(npc_eyes,'PROFILE',profile), self.assertRaisesRegex(ValueError,'fingerprint'):
                npc_eyes.load_assets(lambda name:blp_fixture())


@unittest.skipUnless(os.environ.get('HIGH_ELF_HD_EYE_BUNDLE') and os.environ.get('HIGH_ELF_HD_ACCEPTED_EYES'),
                     'Requires generated eye bundle and authorized accepted local archive')
class LocalAcceptedEyeChecks(unittest.TestCase):
    def test_all_six_hundred_textures_match_accepted_in_game_versions(self):
        bundle=Path(os.environ['HIGH_ELF_HD_EYE_BUNDLE'])
        manifest=json.loads((bundle/'manifest.json').read_text())
        self.assertTrue(manifest['options']['npc_eye_sets'])
        with MPQArchive(str(bundle/manifest['files'][0]['candidate'])) as candidate, MPQArchive(os.environ['HIGH_ELF_HD_ACCEPTED_EYES']) as accepted:
            ct=Dbc(candidate.read_file('DBFilesClient/CharSections.dbc'));at=Dbc(accepted.read_file('DBFilesClient/CharSections.dbc'))
            server=Dbc((bundle/'server/CharSections.dbc').read_bytes());ak={(at.u(r,2),at.u(r,8),at.u(r,9)):r for r in at.rows if at.u(r,1)==12 and at.u(r,3)==1}
            compared=0
            for sex in (0,1):
                for skin in range(10):
                    rows=[r for r in ct.rows if ct.u(r,1)==12 and ct.u(r,2)==sex and ct.u(r,3)==1 and ct.u(r,9)==skin and ct.u(r,7)&1]
                    self.assertEqual({ct.u(r,8) for r in rows},set(range(10,30)))
                    for row in rows:
                        old=ak[(sex,ct.u(row,8),skin)]
                        for field in ((4,5) if sex==0 else (5,)):
                            self.assertEqual(candidate.read_file(ct.text(ct.u(row,field))),accepted.read_file(at.text(at.u(old,field))))
                            compared+=1
            self.assertEqual(compared,600)
            for sex in (0,1):
                for skin in range(10):
                    self.assertEqual(sum(server.u(r,1)==12 and server.u(r,2)==sex and server.u(r,3)==1 and server.u(r,9)==skin and bool(server.u(r,7)&1) for r in server.rows),20)


if __name__=='__main__':unittest.main()
