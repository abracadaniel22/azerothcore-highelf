# SPDX-License-Identifier: GPL-2.0-only
"""Fingerprint-gated SD model transformation; unchanged eye materials/textures."""
import json
from pathlib import Path
import struct

from neutral_lib.m2 import Model
from .female import retarget_complete_female
from neutral_lib.preservation import verify_preservation
from neutral_lib.util import digest
from .male import correct_male_idle
from neutral_lib.portrait import reframe_portrait_camera

PROFILE = Path(__file__).resolve().parents[1] / 'profiles/wotlk-12340-sd.json'


def native_jaw(current, native):
    model, original = Model(current), Model(native)
    jaw = model.keys.index(7)
    if jaw != 44 or original.keys[jaw] != 7 or any(parent == jaw for parent in model.parents):
        raise ValueError('Unsupported male jaw layout')
    out = bytearray(current)
    sequence = original.standing[0]

    def append(payload):
        out.extend(b'\0' * (-len(out) % 4))
        start = len(out)
        out.extend(payload)
        return start

    for field, size in ((16, 12), (36, 8)):
        header = model.bones + jaw * 88 + field
        for block in (4, 12):
            count, at = struct.unpack_from('<II', current, header + block)
            entries = bytearray(current[at:at + count * 8])
            nn, old_at = struct.unpack_from('<II', native, header + block)
            for seq in model.standing.values():
                n, old = struct.unpack_from('<II', native, old_at + sequence * 8) if sequence < nn else (0, 0)
                if n:
                    if block == 4:
                        times = struct.unpack_from('<%dI' % n, native, old)
                        payload = struct.pack('<%dI' % n, *(round(t * model.duration(seq) / original.duration(sequence)) for t in times))
                    else:
                        payload = native[old:old + n * size]
                    struct.pack_into('<II', entries, seq * 8, n, append(payload))
                else:
                    struct.pack_into('<II', entries, seq * 8, 0, 0)
            struct.pack_into('<II', out, header + block, count, append(entries))
    return bytes(out)


def transform_model(target, donor, gender):
    if gender not in ('Male', 'Female'):
        raise ValueError('Specify Male or Female gender')
    profile = json.loads(PROFILE.read_text(encoding='utf8'))['models'][gender]
    if digest(target) != profile['target_sha256'] or digest(donor) != profile['donor_sha256']:
        raise ValueError('unsupported ' + gender + ' target/donor model; requires the documented SD profile')
    changed, report = (correct_male_idle(target, donor) if gender == 'Male' else retarget_complete_female(target, donor))
    if gender == 'Male':
        changed = native_jaw(changed, target)
    changed, camera = reframe_portrait_camera(changed, target)
    preservation = verify_preservation(target, changed)
    # Internal model name is cosmetic; keep texture references at original paths.
    out = bytearray(changed)
    count, at = struct.unpack_from('<II', target, 8)
    name = target[at:at + count].replace(b'BloodElf', b'HighElf').replace(b'Bloodelf', b'HighElf')
    if name != target[at:at + count]:
        struct.pack_into('<II', out, 8, len(name), len(out)); out.extend(name)
    return bytes(out), dict(gender=gender, input_sha256=digest(target), donor_sha256=digest(donor),
                            output_sha256=digest(bytes(out)), standing=report['standing_sequences'],
                            preservation=preservation, portrait=camera, native_male_jaw=gender == 'Male',
                            eye_glow_and_texture_paths_unchanged=True)
