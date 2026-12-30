import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared-tools"))
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from neutral_lib.install import install_bundle, rollback, verify_bundle
from neutral_lib.util import digest
import neutral_lib.install as installer


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.bundle = self.root / 'bundle'; self.bundle.mkdir()
        self.client = self.root / 'client'; self.client.mkdir()
        self.server = self.root / 'server'; self.server.mkdir()
        self.receipt = self.root / 'receipt'
        (self.server / 'ChrRaces.dbc').write_bytes(b'original server')
        (self.bundle / 'client').mkdir(); (self.bundle / 'server').mkdir()
        (self.bundle / 'client/patch-U.MPQ').write_bytes(b'new archive')
        (self.bundle / 'server/ChrRaces.dbc').write_bytes(b'new server')
        self.manifest = dict(format=1, locale='enUS', client_inputs={}, client_payloads={}, files=[
            dict(area='client', target='patch-U.MPQ', candidate='client/patch-U.MPQ', before=None, after=digest(b'new archive')),
            dict(area='server', target='ChrRaces.dbc', candidate='server/ChrRaces.dbc', before=digest(b'original server'), after=digest(b'new server'))])
        self.save()

    def save(self):
        (self.bundle / 'manifest.json').write_text(json.dumps(self.manifest), encoding='utf8')

    def install(self):
        return install_bundle(self.bundle, self.client, self.server, self.receipt)

    def test_install_verify_and_rollback_restores_only_affected_files(self):
        (self.client / 'unrelated.txt').write_bytes(b'keep')
        self.install(); verify_bundle(self.bundle, self.client, self.server)
        # Recovery is independent of generated candidates.
        (self.bundle / 'client/patch-U.MPQ').unlink()
        rollback(self.receipt)
        self.assertEqual((self.server / 'ChrRaces.dbc').read_bytes(), b'original server')
        self.assertFalse((self.client / 'patch-U.MPQ').exists())
        self.assertEqual((self.client / 'unrelated.txt').read_bytes(), b'keep')

    def test_refuses_changed_baseline_before_mutating_any_file(self):
        (self.server / 'ChrRaces.dbc').write_bytes(b'new unrelated server')
        with self.assertRaisesRegex(ValueError, 'changed|baseline'):
            self.install()
        self.assertFalse((self.client / 'patch-U.MPQ').exists())

    def test_refuses_tampered_candidate_before_mutating_any_file(self):
        (self.bundle / 'server/ChrRaces.dbc').write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError, 'candidate|Candidate'):
            self.install()
        self.assertFalse((self.client / 'patch-U.MPQ').exists())

    def test_rollback_refuses_later_edits_before_restoring_any_file(self):
        self.install(); (self.server / 'ChrRaces.dbc').write_bytes(b'later mod')
        with self.assertRaisesRegex(ValueError, 'changed|conflict'):
            rollback(self.receipt)
        self.assertTrue((self.client / 'patch-U.MPQ').exists())

    def test_partial_install_is_recoverable(self):
        self.install()
        # One target already restored, as after an interrupted recovery.
        (self.server / 'ChrRaces.dbc').write_bytes(b'original server')
        state = json.loads((self.receipt / 'journal.json').read_text())
        state['status'] = 'installing'
        (self.receipt / 'journal.json').write_text(json.dumps(state))
        rollback(self.receipt)
        self.assertFalse((self.client / 'patch-U.MPQ').exists())
        self.assertEqual((self.server / 'ChrRaces.dbc').read_bytes(), b'original server')

    def test_manifest_paths_cannot_escape_selected_directories(self):
        self.manifest['files'][0]['target'] = '../outside.MPQ'; self.save()
        with self.assertRaisesRegex(ValueError, 'path|escape'):
            self.install()
        self.assertFalse((self.root / 'outside.MPQ').exists())

    def test_recovery_refuses_damaged_original_backup(self):
        self.install()
        for path in (self.receipt / 'originals').iterdir():
            path.write_bytes(b'damaged backup')
        with self.assertRaisesRegex(ValueError, 'backup|Backup'):
            rollback(self.receipt)
        self.assertTrue((self.client / 'patch-U.MPQ').exists())

    def test_receipt_recovers_when_second_file_replacement_fails(self):
        replace = installer.replace_file

        def fail_server(source, destination):
            if Path(destination).name == 'ChrRaces.dbc':
                raise OSError('injected replacement failure')
            replace(source, destination)

        with patch.object(installer, 'replace_file', side_effect=fail_server):
            with self.assertRaisesRegex(OSError, 'injected'):
                self.install()
        self.assertTrue((self.client / 'patch-U.MPQ').exists())
        self.assertEqual((self.server / 'ChrRaces.dbc').read_bytes(), b'original server')
        rollback(self.receipt)
        self.assertFalse((self.client / 'patch-U.MPQ').exists())
        self.assertEqual((self.server / 'ChrRaces.dbc').read_bytes(), b'original server')

    def test_receipt_recovers_when_journal_write_fails_after_replacement(self):
        save = installer.save_journal
        failed = []

        def fail_after_replace(receipt, state):
            if state['status'] == 'installing' and state['completed'] == [0] and not failed:
                failed.append(True)
                raise OSError('injected journal failure')
            save(receipt, state)

        with patch.object(installer, 'save_journal', side_effect=fail_after_replace):
            with self.assertRaisesRegex(OSError, 'injected'):
                self.install()
        self.assertTrue((self.client / 'patch-U.MPQ').exists())
        rollback(self.receipt)
        self.assertFalse((self.client / 'patch-U.MPQ').exists())
        self.assertEqual((self.server / 'ChrRaces.dbc').read_bytes(), b'original server')


if __name__ == '__main__':
    unittest.main()
