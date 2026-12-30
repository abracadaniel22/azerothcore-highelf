import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared-tools"))
from pathlib import Path
import tempfile
import unittest

from neutral_lib.mpq import write_archive
from neutral_lib.clientfs import ClientFiles
from neutral_lib.clientfs import next_suffix


class ArchiveTests(unittest.TestCase):
    def test_corrupt_higher_archive_is_not_silently_ignored(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_archive(root / 'patch-2.MPQ', {'example.txt': b'old'})
            (root / 'patch-3.MPQ').write_bytes(b'broken archive')
            with ClientFiles(str(root), 'enUS') as client:
                with self.assertRaisesRegex(ValueError, 'archive|Archive'):
                    client.find('example.txt')

    def test_next_suffix_accounts_for_locale_and_refuses_full_stack(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); (root / 'enUS').mkdir()
            (root / 'patch-T.MPQ').write_bytes(b'')
            (root / 'enUS/patch-enUS-U.MPQ').write_bytes(b'')
            self.assertEqual(next_suffix(root, 'enUS'), 'V')
            (root / 'patch-Z.MPQ').write_bytes(b'')
            with self.assertRaisesRegex(ValueError, 'suffix'):
                next_suffix(root, 'enUS')
