# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from neutral_lib.baseline import align_face_ids,check_output_archive,archive_payloads
from neutral_lib.dbc import Dbc


def table(ids,extra_id=50):
    rows=[[identity,12,sex,1,0,0,0,5,10,0] for sex,identity in enumerate(ids)]
    rows.append([extra_id,1,0,0,0,0,0,1,0,0])
    strings=b'\0server-only-string\0'
    return struct.pack('<4sIIII',b'WDBC',3,10,40,len(strings))+b''.join(struct.pack('<10I',*r) for r in rows)+strings


class UpstreamBaselineChecks(unittest.TestCase):
    def test_equivalent_faces_align_without_losing_server_rows_or_strings(self):
        client,server=table([100,101]),table([500,501],88)
        after=Dbc(align_face_ids(client,server));before=Dbc(server)
        self.assertEqual(after.strings,before.strings)
        self.assertEqual(after.keyed()[88],before.keyed()[88])
        for old,new in [(500,100),(501,101)]:
            self.assertEqual(before.keyed()[old][4:],after.keyed()[new][4:])
        self.assertEqual(align_face_ids(client,client),client)

    def test_other_race_id_collision_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'collides'):
            align_face_ids(table([100,101]),table([500,501],100))

    def test_different_face_definitions_are_rejected(self):
        server=Dbc(table([500,501]));server.set(server.rows[0],8,11)
        with self.assertRaisesRegex(ValueError,'definitions differ'):
            align_face_ids(table([100,101]),server.dump())

    def test_new_highest_archive_is_allowed_and_shadowed_output_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);view=SimpleNamespace(chain=[root/'patch-T.mpq'])
            check_output_archive(root/'patch-z.mpq',view)
            self.assertEqual(archive_payloads(root/'patch-z.mpq'),(None,{}))
            with self.assertRaisesRegex(ValueError,'shadowed'):
                check_output_archive(root/'patch-A.mpq',view)
