# SPDX-License-Identifier: GPL-2.0-only
import struct
import tempfile
from pathlib import Path
import unittest
from neutral_lib.sd_appearance.ordinary_glow import convert_skin,compatible_skin,apply,validate_texture
from neutral_lib.sd_appearance.source_assets import load_profiled,verify
from neutral_lib.clientfs import ClientFiles
from neutral_lib.mpq import write_archive
from neutral_lib.util import digest

def skin():
    out=bytearray(48+3*48+3*24);out[:4]=b'SKIN'
    struct.pack_into('<II',out,28,3,48);struct.pack_into('<II',out,36,3,192)
    for i,identity in enumerate((1702,101,1703)):
        struct.pack_into('<24H',out,48+i*48,identity,*([10+i]*23))
    for i,(section,tag,material,texture,weight) in enumerate(((0,59,2,3,1),(1,12,0,0,0),(2,63,3,4,2))):
        struct.pack_into('<BB11H',out,192+i*24,16,0,0,section,tag,65535,material,0,1,texture,0,weight,0)
    return bytes(out)

class OrdinaryGlowTests(unittest.TestCase):
    def test_native_strength_changes_skin_binding_without_editing_the_model(self):
        data,skins,report=apply(b'unchanged model',{'skin':skin()})
        self.assertEqual(data,b'unchanged model')
        self.assertEqual(skins['skin'],convert_skin(skin()))
        self.assertTrue(report['changed']);self.assertFalse(report['opacity_changed'])
        self.assertEqual(report['effect'],'ordinary-blood-elf')
        self.assertFalse(apply(data,skins)[2]['changed'])

    def test_isolated_glow_texture_must_match_native_blood_elf_texture(self):
        def model(path):
            text=path.encode()+b'\0';out=bytearray(112)+text
            struct.pack_into('<II',out,80,1,96)
            struct.pack_into('<IIII',out,96,0,0,len(text),112)
            return bytes(out)
        native='Character/BloodElf/Male/BloodElfFemaleEyeGlowGreen.blp'
        isolated='Character/HighElf/Male/HighElfFemaleEyeGlowGreen.blp'
        assets={native:b'original',isolated:b'original'}
        validate_texture(model(isolated),model(native),assets.__getitem__)
        assets[isolated]=b'custom'
        with self.assertRaisesRegex(ValueError,'differs'):
            validate_texture(model(isolated),model(native),assets.__getitem__)

    def test_only_alternate_eye_section_and_batch_change_with_stable_lod_tag(self):
        original=skin();after=convert_skin(original)
        self.assertEqual(after[48:144],original[48:144])
        self.assertEqual(after[146:192],original[50:96])
        self.assertEqual(struct.unpack_from('<H',after,144)[0],1703)
        expected=list(struct.unpack_from('<BB11H',original,192));expected[3]=2;expected[4]=63
        self.assertEqual(struct.unpack_from('<BB11H',after,240),tuple(expected))
        self.assertEqual(after[192:240],original[192:240])
        self.assertEqual(convert_skin(after),after)
        self.assertTrue(compatible_skin(after,original))
        changed=bytearray(after);changed[110]^=1
        self.assertFalse(compatible_skin(bytes(changed),original))

    def test_missing_or_ambiguous_eye_sections_are_rejected(self):
        original=bytearray(skin());struct.pack_into('<H',original,48,1701)
        with self.assertRaises(ValueError):convert_skin(bytes(original))
        original=bytearray(skin());struct.pack_into('<H',original,216+4,0)
        with self.assertRaises(ValueError):convert_skin(bytes(original))

class OriginalArtTests(unittest.TestCase):
    def test_shadowed_original_is_fingerprinted_and_rechecked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);write_archive(root/'common.MPQ',{'face.blp':b'original'})
            write_archive(root/'patch-A.MPQ',{'face.blp':b'larger-copy'})
            profile={'inputs':{'face.blp':digest(b'original')}}
            with ClientFiles(str(root),'enUS') as client:
                self.assertEqual(client.find('face.blp')[0],b'larger-copy')
                assets,records=load_profiled(client,profile)
            self.assertEqual(assets['face.blp'],b'original')
            self.assertEqual(records[0]['archive'],'common.MPQ');verify(records,root)
            write_archive(root/'common.MPQ',{'face.blp':b'edited'})
            with self.assertRaises(ValueError):verify(records,root)
            with ClientFiles(str(root),'enUS') as client:
                with self.assertRaises(ValueError):load_profiled(client,profile)
