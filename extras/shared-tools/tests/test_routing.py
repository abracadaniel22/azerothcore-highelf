import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared-tools"))
import struct
import unittest

from neutral_lib.dbc import Dbc
from neutral_lib.routing import isolate_models


def table(rows, fields, strings=b'\0'):
    return (struct.pack('<4sIIII', b'WDBC', len(rows), fields, fields * 4, len(strings))
            + b''.join(struct.pack('<%dI' % fields, *row) for row in rows) + strings)


def fixture():
    races = []
    for race in (1, 10, 12):
        row = [race, 99, 7, 123, 15476, 15475, 0, 111]
        races.append(row)
    return {
        'ChrRaces': table(races, 8),
        'CreatureDisplayInfo': table([[15476, 2208, 8, 9], [15475, 2209, 4, 7]], 4),
        'CreatureModelData': table([[2208, 3, 1, 777], [2209, 4, 1 + len(b'Character\\BloodElf\\Male\\BloodElfMale.mdx\0'), 888]], 4,
            b'\0Character\\BloodElf\\Male\\BloodElfMale.mdx\0Character\\BloodElf\\Female\\BloodElfFemale.mdx\0'),
    }


class RoutingTests(unittest.TestCase):
    def test_changes_only_high_elf_display_fields_and_clones_native_models(self):
        original = fixture()
        # Build the second offset from the literal path, independent of production.
        model = Dbc(original['CreatureModelData'])
        model.set(model.rows[1], 2, 1 + len(b'Character\\BloodElf\\Male\\BloodElfMale.mdx\0'))
        original['CreatureModelData'] = model.dump()
        client, server, report = isolate_models(original, original)
        self.assertEqual(client, server)
        races = Dbc(client['ChrRaces'])
        self.assertEqual(races.u(races.rows[2], 4), 40076)
        self.assertEqual(races.u(races.rows[2], 5), 40075)
        for name in original:
            before, after = Dbc(original[name]), Dbc(client[name])
            for index, row in enumerate(before.rows):
                changed = bytearray(after.rows[index])
                if name == 'ChrRaces' and before.u(row, 0) == 12:
                    changed[16:24] = row[16:24]
                self.assertEqual(changed, row, (name, index))
        models = Dbc(client['CreatureModelData'])
        self.assertEqual(models.text(models.u(models.rows[-2], 2)), 'Character\\HighElf\\Male\\HighElfMale.mdx')
        self.assertEqual(report['Male']['source_display'], 15476)

    def test_rejects_id_collision_without_overwriting_it(self):
        data = fixture()
        d = Dbc(data['CreatureDisplayInfo'])
        row = bytearray(d.rows[0]); d.set(row, 0, 40076); d.rows.append(row)
        data['CreatureDisplayInfo'] = d.dump()
        with self.assertRaisesRegex(ValueError, 'collision'):
            isolate_models(data, data)

    def test_rejects_client_server_routing_disagreement(self):
        a, b = fixture(), fixture()
        d = Dbc(b['ChrRaces']); d.set(d.rows[2], 4, 12345); b['ChrRaces'] = d.dump()
        with self.assertRaisesRegex(ValueError, 'disagree'):
            isolate_models(a, b)

    def test_rejects_already_modified_race_and_duplicate_ids(self):
        a = fixture(); d = Dbc(a['ChrRaces']); d.rows.append(bytearray(d.rows[-1])); a['ChrRaces'] = d.dump()
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            isolate_models(a, a)

    def test_rejects_truncated_dbc(self):
        with self.assertRaises(ValueError):
            Dbc(b'WDBC' + b'\0' * 5)


if __name__ == '__main__':
    unittest.main()
