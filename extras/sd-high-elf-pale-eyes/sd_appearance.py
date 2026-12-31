#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Optional SD High Elf eyes/face choices, independent of standing animations."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shared-tools'))
from neutral_lib.appearance_bundle import (build,install,load,main,native,
    routing_mode,unchanged_animation_records,verify)

if __name__=='__main__':sys.exit(main(appearance_profile='SD'))
