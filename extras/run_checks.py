#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run the optional-extra suites without installing Python packages."""
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
CASES=(('shared-tools',['discover','-s','tests','-v']),
       ('sd-high-elf-neutral-idle-pose',['discover','-s','tests','-v']),
       ('hd-high-elf-neutral-idle-pose',['test_hd_idle','-v']),
       ('hd-high-elf-pale-eyes',['test_appearance','test_npc_eyes','-v']),
       ('sd-high-elf-pale-eyes',['test_sd_appearance','-v']),
       ('.',['discover','-s','tests','-v']))


def main():
    for directory,arguments in CASES:
        print('\nRunning '+directory,flush=True)
        result=subprocess.run([sys.executable,'-B','-m','unittest']+arguments,cwd=str(HERE/directory))
        if result.returncode:
            return result.returncode
    return 0


if __name__=='__main__': sys.exit(main())
