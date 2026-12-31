# SPDX-License-Identifier: GPL-2.0-only
# Extracted for the optional High Elf idle extra; see THIRD_PARTY_NOTICES.md.
"""Phase-correct native male High Elf auxiliary idle; retain all donor body keys."""
import struct

from neutral_lib.m2 import Model, retarget_idle
from neutral_lib.tracks import auxiliary_tracks

EAR_BONES = (46, 49, 50, 51)


def correct_male_idle(target, donor):
    old, source = Model(target), Model(donor)
    if not ((old.bone_count, source.bone_count) == (151, 134)):
        raise ValueError('Unsupported model layout')
    if not (set(old.standing) == set(source.standing) == {0, 1, 2}):
        raise ValueError('Unsupported model layout')
    base, report = retarget_idle(target, donor)
    mapping = report['body_map']
    if not (not set(EAR_BONES).intersection(mapping)):
        raise ValueError('Unsupported model layout')
    out = bytearray(base)
    native = old.standing[0]
    native_duration = old.duration(native)
    plans = []
    for var, seq in sorted(old.standing.items()):
        donor_seq = source.standing[var]
        src = source.animations + donor_seq * 64
        dst = old.animations + seq * 64
        # Durations, flags and replay/blend already match the accepted body retarget.
        # Import the donor frequencies too, including the more common third variant.
        out[dst + 16:dst + 20] = donor[src + 16:src + 20]
        plans.append(dict(variation=var, target=seq, donor=donor_seq, native=native,
                          duration=source.duration(donor_seq)))

    def append(data):
        out.extend(b'\0' * (-len(out) % 4))
        offset = len(out)
        out.extend(data)
        return offset

    def native_curve(header, size, duration):
        nt, ot = struct.unpack_from('<II', target, header + 4)
        if native >= nt:
            return [], b''
        n, at = struct.unpack_from('<II', target, ot + native * 8)
        if not n:
            return [], b''
        times = struct.unpack_from('<%dI' % n, target, at)
        if not (max(times) <= native_duration):
            raise ValueError('Native key outside primary idle')
        frames = [round(t * duration / native_duration) for t in times]
        if size is None:
            return frames, b''
        nv, ov = struct.unpack_from('<II', target, header + 12)
        if not (native < nv):
            raise ValueError('Unsupported model layout')
        count, start = struct.unpack_from('<II', target, ov + native * 8)
        if not (count == n):
            raise ValueError('Unsupported model layout')
        return frames, target[start:start + count * size]

    patched = []

    def rewrite(header, size, replacements):
        if struct.unpack_from('<h', base, header + 2)[0] >= 0:
            return
        for block in ((4,) if size is None else (4, 12)):
            n, at = struct.unpack_from('<II', base, header + block)
            if not (n <= old.count):
                raise ValueError('Unsupported model layout')
            arrays = bytearray(base[at:at + n * 8]) + bytearray((old.count - n) * 8)
            for seq, (frames, values) in replacements.items():
                if frames:
                    payload = struct.pack('<%dI' % len(frames), *frames) if block == 4 else values
                    struct.pack_into('<II', arrays, seq * 8, len(frames), append(payload))
                else:
                    struct.pack_into('<II', arrays, seq * 8, 0, 0)
            struct.pack_into('<II', out, header + block, old.count, append(arrays))
        patched.append(dict(offset=header, value_size=size))

    for bone in range(old.bone_count):
        for field, size in ((16, 12), (36, 8), (56, 12)):
            header = old.bones + bone * 88 + field
            replacements = {}
            if bone not in mapping or field == 56:
                replacements = {plan['target']: native_curve(header, size, plan['duration']) for plan in plans}
            rewrite(header, size, replacements)

    for header, size in auxiliary_tracks(target):
        if struct.unpack_from('<h', target, header + 2)[0] >= 0:
            continue
        if struct.unpack_from('<I', target, header + 4)[0] <= 1:
            continue
        replacements = {plan['target']: native_curve(header, size, plan['duration']) for plan in plans}
        rewrite(header, size, replacements)

    report.update(standing_sequences=plans, standing_variant_count=3,
                  auxiliary_tracks_phase_corrected=True, native_ear_bones=list(EAR_BONES),
                  patched_track_headers=patched, animation_count=old.count,
                  original_animation_count=old.count,
                  ear_motion_source='native High Elf/Blood Elf primary resting idle; no Night Elf ear tracks imported')
    return bytes(out), report
