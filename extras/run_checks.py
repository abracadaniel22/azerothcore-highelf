#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run the optional-extra suites without installing Python packages."""
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
CASES=(('shared-tools',['discover','-s','tests','-v']),
       ('neutral-standing-idle',['discover','-s','tests','-v']),
       ('hd-neutral-standing-idle',['test_hd_idle','-v']),
       ('hd-high-elf-pale-eyes',['test_appearance','test_npc_eyes','-v']),
       ('sd-high-elf-pale-eyes',['test_sd_appearance','-v']),
       ('high-elf-npc-idle',['test_npc_idle','-v']),
       ('.',['discover','-s','tests','-v']))


def main():
    for directory,arguments in CASES:
        print('\nRunning '+directory,flush=True)
        result=subprocess.run([sys.executable,'-B','-m','unittest']+arguments,cwd=str(HERE/directory))
        if result.returncode:
            return result.returncode
    return 0


if __name__=='__main__': sys.exit(main())
