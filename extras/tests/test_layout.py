# SPDX-License-Identifier: GPL-2.0-only
"""Each module must start with only its own source and the shared tools present."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

EXTRAS=Path(__file__).resolve().parents[1]


class ModuleLayoutTests(unittest.TestCase):
    def test_entrypoints_do_not_require_another_player_installer(self):
        for module,entry in (('neutral-standing-idle','neutral_idle.py'),
                             ('hd-neutral-standing-idle','hd_idle.py'),
                             ('hd-high-elf-pale-eyes','hd_appearance.py'),
                             ('sd-high-elf-pale-eyes','sd_appearance.py'),
                             ('high-elf-npc-idle','npc_idle.py')):
            with self.subTest(module=module), tempfile.TemporaryDirectory() as directory:
                root=Path(directory)
                for name in ('shared-tools',module):
                    shutil.copytree(EXTRAS/name,root/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
                result=subprocess.run([sys.executable,'-B',str(root/module/entry),'--help'],cwd=str(root),capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)


if __name__=='__main__': unittest.main()
