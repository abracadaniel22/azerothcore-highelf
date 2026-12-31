import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared-tools"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
"""Optional integration tests. Supply your own local assets; none are bundled."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from sd_lib.builder import build_bundle
from neutral_lib.install import install_bundle, rollback, verify_bundle
from neutral_lib.mpq import MPQArchive
from sd_lib.models import Model
from neutral_lib.clientfs import ClientFiles
from sd_lib.models import transform_model, verify_preservation
from neutral_lib.m2 import body_mapping
import math
import struct


@unittest.skipUnless(os.environ.get('NEUTRAL_IDLE_CLIENT_DATA') and os.environ.get('NEUTRAL_IDLE_SERVER_DBC'),
                     'Set NEUTRAL_IDLE_CLIENT_DATA and NEUTRAL_IDLE_SERVER_DBC for local-asset checks')
class LocalAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = {}
        with ClientFiles(os.environ['NEUTRAL_IDLE_CLIENT_DATA'], 'enUS') as client:
            for gender in ('Male', 'Female'):
                native = client.find('Character/BloodElf/' + gender + '/BloodElf' + gender + '.m2')[0]
                donor = client.find('Character/NightElf/' + gender + '/NightElf' + gender + '.m2')[0]
                changed, report = transform_model(native, donor, gender)
                cls.cases[gender] = native, donor, changed, report

    def test_every_variant_chain_weight_and_duration_matches_donor(self):
        for gender, (native, donor, changed, _) in self.cases.items():
            model, source = Model(changed), Model(donor)
            seq, visited, weights = model.standing[0], [], []
            while seq >= 0:
                self.assertNotIn(seq, visited); visited.append(seq)
                at = model.animations + seq * 64
                weights.append(struct.unpack_from('<h', changed, at + 16)[0])
                seq = struct.unpack_from('<h', changed, at + 60)[0]
            self.assertEqual(set(visited), set(model.standing.values()))
            self.assertEqual(sum(weights), 32767)
            for variation, seq in model.standing.items():
                expected = source.standing[variation]
                self.assertEqual(model.duration(seq), source.duration(expected))
                self.assertEqual(changed[model.animations + seq * 64 + 12:model.animations + seq * 64 + 32],
                                 donor[source.animations + expected * 64 + 12:source.animations + expected * 64 + 32])

    def test_native_ears_are_smooth_and_male_jaw_retains_native_rest(self):
        def angle(a, b):
            return math.degrees(2 * math.acos(min(1, abs(sum(x*y for x, y in zip(a, b))))))
        for gender, (native, donor, changed, _) in self.cases.items():
            model, reference = Model(changed), Model(native)
            ears = (46,49,50,51) if gender == 'Male' else (39,44,51,57)
            for seq in model.standing.values():
                duration = model.duration(seq)
                for bone in ears:
                    values = [model.sample(bone, 36, seq, t) for t in list(range(0, duration, 16)) + [duration]]
                    self.assertLess(max(angle(a,b) for a,b in zip(values, values[1:])), 1)
                    flags = struct.unpack_from('<I', changed, model.animations + seq * 64 + 12)[0]
                    if not flags & 0x80:
                        self.assertLess(angle(values[0], values[-1]), .03)
                if gender == 'Male':
                    for t in (0, duration // 2, duration):
                        self.assertLess(angle(model.sample(44,36,seq,t), reference.sample(44,36,reference.standing[0],0)), .03)

    def test_preservation_guard_catches_a_changed_attack_and_attachment(self):
        for gender, (native, _, changed, _) in self.cases.items():
            model = Model(changed)
            sequence = next(i for i in range(model.count) if i not in model.standing.values())
            damaged = bytearray(changed); damaged[model.animations + sequence * 64 + 4] ^= 1
            with self.assertRaisesRegex(ValueError, 'Nonstanding'):
                verify_preservation(native, damaged)
            damaged = bytearray(changed)
            _, at = struct.unpack_from('<II', changed, 240); damaged[at + 4] ^= 1
            with self.assertRaisesRegex(ValueError, 'Attachment'):
                verify_preservation(native, damaged)

    def test_mapped_body_pose_matches_donor_except_native_male_jaw(self):
        def angle(a, b):
            return math.degrees(2 * math.acos(min(1, abs(sum(x*y for x,y in zip(a,b))))))
        for gender, (native, donor, changed, _) in self.cases.items():
            model, source = Model(changed), Model(donor)
            mapping, _ = body_mapping(Model(native), source)
            for var, seq in model.standing.items():
                for t in (0, 330, 990, model.duration(seq)):
                    actual = model.global_rotations(seq, t)
                    expected = source.global_rotations(source.standing[var], t)
                    for bone, donor_bone in mapping.items():
                        if gender == 'Male' and bone == 44:
                            continue
                        self.assertLess(angle(actual[bone], expected[donor_bone]), .05)

    def test_deterministic_upstream_build_preserves_gameplay_and_recovers(self):
        import shutil
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            client, server = root / 'Data', root / 'dbc'
            shutil.copytree(os.environ['NEUTRAL_IDLE_CLIENT_DATA'], client)
            shutil.copytree(os.environ['NEUTRAL_IDLE_SERVER_DBC'], server)
            before_client = {str(p.relative_to(client)): p.read_bytes() for p in client.rglob('*') if p.is_file()}
            before_server = {str(p.relative_to(server)): p.read_bytes() for p in server.rglob('*') if p.is_file()}
            a, b = root / 'a', root / 'b'
            first = build_bundle(client, server, 'enUS', a)
            build_bundle(client, server, 'enUS', b)
            self.assertEqual({str(p.relative_to(a)): p.read_bytes() for p in a.rglob('*') if p.is_file()},
                             {str(p.relative_to(b)): p.read_bytes() for p in b.rglob('*') if p.is_file()})
            allowed_tables = {'DBFilesClient/' + n + '.dbc' for n in ('ChrRaces', 'CreatureDisplayInfo', 'CreatureModelData')}
            archives = [f for f in first['files'] if f['area'] == 'client']
            with MPQArchive(a / archives[0]['candidate']) as archive:
                names = [n.replace('\\', '/') for n in archive.read_file('(listfile)').decode().splitlines()]
                self.assertTrue(all(n == '(listfile)' or n in allowed_tables or n.startswith('Character/HighElf/') for n in names))
                for gender, variants in (('Male', 3), ('Female', 5)):
                    model = Model(archive.read_file('Character/HighElf/' + gender + '/HighElf' + gender + '.m2'))
                    self.assertEqual(len(model.standing), variants)
                with ClientFiles(str(client), 'enUS') as original:
                    for name in names:
                        if name.endswith(('.skin', '.anim')):
                            self.assertEqual(archive.read_file(name), original.find(name.replace('HighElf', 'BloodElf'))[0])
            receipt = root / 'receipt'
            install_bundle(a, client, server, receipt)
            verify_bundle(a, client, server)
            rollback(receipt)
            self.assertEqual(before_client, {str(p.relative_to(client)): p.read_bytes() for p in client.rglob('*') if p.is_file()})
            self.assertEqual(before_server, {str(p.relative_to(server)): p.read_bytes() for p in server.rglob('*') if p.is_file()})


if __name__ == '__main__':
    unittest.main()
