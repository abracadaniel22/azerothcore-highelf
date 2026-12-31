#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run the optional-extra suites without installing Python packages."""
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
CASES=(('shared-tools',['discover','-s','tests','-v']),
       ('high-elf-neutral-idle-pose-sd',['discover','-s','tests','-v']),
       ('high-elf-neutral-idle-pose-hd',['test_hd_idle','-v']),
       ('high-elf-pale-eyes-hd',['test_appearance','test_npc_eyes','-v']),
       ('high-elf-pale-eyes-sd',['test_sd_appearance','-v']),
       ('.',['discover','-s','tests','-v']))


def main():
    for directory,arguments in CASES:
        print('\nRunning '+directory,flush=True)
        result=subprocess.run([sys.executable,'-B','-m','unittest']+arguments,cwd=str(HERE/directory))
        if result.returncode:
            return result.returncode
    return 0


if __name__=='__main__': sys.exit(main())
