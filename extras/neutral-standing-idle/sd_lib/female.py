# SPDX-License-Identifier: GPL-2.0-only
# Extracted for the optional High Elf idle extra; see THIRD_PARTY_NOTICES.md.
"""Complete female Stand variants with phase-correct native High Elf auxiliary motion.

M2 structures follow wowdev/pywowlib file_formats/m2_format.py (WotLK v264).
Original animation indices and nonstanding key arrays/payloads remain stable.
"""
import struct

from neutral_lib.m2 import (IDENTITY, Model, body_mapping, inverse, multiply,
                            pack_quaternion, retarget_idle)

from neutral_lib.tracks import auxiliary_tracks

EAR_BONES = (39, 44, 51, 57)


def retarget_complete_female(target, donor):
    old, source = Model(target), Model(donor)
    if not ((old.bone_count, source.bone_count) == (162, 147)):
        raise ValueError('Unsupported model layout')
    if not (set(old.standing) == {0, 1, 2} and set(source.standing) == {0, 1, 2, 3, 4}):
        raise ValueError('Unsupported model layout')
    base, report = retarget_idle(target, donor)
    current = Model(base)
    mapping, ratio = body_mapping(old, source)
    destination_sequences = dict(old.standing)
    for variation in (3, 4):
        destination_sequences[variation] = old.count + variation - 3
    new_count = old.count + 2
    out = bytearray(base)

    def append(data):
        out.extend(b'\0' * (-len(out) % 4))
        offset = len(out)
        out.extend(data)
        return offset

    # Keep every original index; add two records at the end of a relocated sequence table.
    sequence_data = bytearray(base[current.animations:current.animations + old.count * 64])
    template = target[old.animations + old.standing[0] * 64:old.animations + old.standing[0] * 64 + 64]
    sequence_data.extend(template * 2)
    plans = []
    for variation, seq in sorted(destination_sequences.items()):
        donor_seq = source.standing[variation]
        # Keep the gentle native auxiliary idle across the new donor body variants.
        # Compressing the old 7.5/10.7-second Blood Elf gestures into1.8 seconds
        # would produce unnaturally fast ear/facial motion even with a closed loop.
        old_seq = old.standing[0]
        src = source.animations + donor_seq * 64
        at = seq * 64
        sequence_data[at:at + 8] = donor[src:src + 8]
        sequence_data[at + 12:at + 32] = donor[src + 12:src + 32]
        if not (not struct.unpack_from('<I', donor, src + 12)[0] & 0x40):
            raise ValueError('Resolve donor aliases explicitly')
        nxt = destination_sequences.get(variation + 1, -1)
        struct.pack_into('<hH', sequence_data, at + 60, nxt, seq)
        plans.append(dict(variation=variation, target=seq, donor=donor_seq, native=old_seq,
                          duration=source.duration(donor_seq),
                          looped=not bool(struct.unpack_from('<I', donor, src + 12)[0] & 0x80)))

    # Only the two additional body clips require new retargeted samples. The original
    # three body clips remain byte-identical to the accepted body retargeting.
    extra_body = {}
    for plan in plans[3:]:
        duration = plan['duration']
        frames = list(range(0, duration, 33)) + [duration]
        samples = {bone: {16: [], 36: []} for bone in mapping}
        for time in frames:
            donor_global = source.global_rotations(plan['donor'], time)
            actual = {}
            for bone in range(old.bone_count):
                parent = old.parents[bone]
                parent_rotation = actual.get(parent, IDENTITY)
                if bone in mapping:
                    desired = donor_global[mapping[bone]]
                    local = multiply(inverse(parent_rotation), desired)
                    actual[bone] = desired
                    translation = tuple(v * ratio for v in source.sample(mapping[bone], 16, plan['donor'], time))
                    samples[bone][16].append(struct.pack('<3f', *translation))
                    samples[bone][36].append(pack_quaternion(local))
                else:
                    local = old.sample(bone, 36, plan['native'], time * old.duration(plan['native']) / duration)
                    actual[bone] = multiply(parent_rotation, local)
        for bone, tracks in samples.items():
            for field, values in tracks.items():
                extra_body[(bone, field, plan['target'])] = (frames, b''.join(values))

    def native_curve(header, sequence, size, duration, close=False):
        nt, ot = struct.unpack_from('<II', target, header + 4)
        if sequence >= nt:
            return [], b''
        n, at = struct.unpack_from('<II', target, ot + sequence * 8)
        if not n:
            return [], b''
        times = struct.unpack_from('<%dI' % n, target, at)
        old_duration = old.duration(sequence)
        if not (min(times) >= 0 and max(times) <= old_duration):
            raise ValueError('Native key outside clip')
        frames = [round(time * duration / old_duration) for time in times]
        if size is None:
            return frames, b''
        nv, ov = struct.unpack_from('<II', target, header + 12)
        if not (sequence < nv):
            raise ValueError('Unsupported model layout')
        count, start = struct.unpack_from('<II', target, ov + sequence * 8)
        if not (count == n):
            raise ValueError('Unsupported model layout')
        values = bytearray(target[start:start + count * size])
        if close and count > 1:
            if not (frames[0] == 0 and frames[-1] == duration):
                raise ValueError('Unsupported model layout')
            # Small native end/start ear offsets are blended over the last native
            # segment instead of being applied as an instantaneous loop reset.
            values[-size:] = values[:size]
        return frames, bytes(values)

    patched_headers = []

    def rewrite(header, size, replacements):
        if struct.unpack_from('<h', base, header + 2)[0] >= 0:
            return  # global-sequence tracks have their own clock
        for block in ((4,) if size is None else (4, 12)):
            n, at = struct.unpack_from('<II', base, header + block)
            if not (n <= old.count):
                raise ValueError('Unsupported model layout')
            arrays = bytearray(base[at:at + n * 8]) + bytearray((new_count - n) * 8)
            for seq, (frames, values) in replacements.items():
                if frames:
                    payload = struct.pack('<%dI' % len(frames), *frames) if block == 4 else values
                    struct.pack_into('<II', arrays, seq * 8, len(frames), append(payload))
                else:
                    struct.pack_into('<II', arrays, seq * 8, 0, 0)
            struct.pack_into('<II', out, header + block, new_count, append(arrays))
        patched_headers.append(dict(offset=header, value_size=size))

    for bone in range(old.bone_count):
        for field, size in ((16, 12), (36, 8), (56, 12)):
            header = old.bones + bone * 88 + field
            if struct.unpack_from('<h', target, header + 2)[0] >= 0:
                continue
            replacements = {}
            for plan in plans:
                if bone in mapping and field in (16, 36):
                    if plan['variation'] >= 3:
                        replacements[plan['target']] = extra_body[(bone, field, plan['target'])]
                else:
                    replacements[plan['target']] = native_curve(
                        header, plan['native'], size, plan['duration'],
                        close=bone in EAR_BONES and plan['looped'])
            rewrite(header, size, replacements)

    # Per-sequence visibility, material, camera and event arrays must also have valid
    # entries for new indices. Never change global clocks or singleton static tracks.
    for header, size in auxiliary_tracks(target):
        if struct.unpack_from('<h', target, header + 2)[0] >= 0:
            continue
        n = struct.unpack_from('<I', target, header + 4)[0]
        if n <= 1:
            continue
        replacements = {plan['target']: native_curve(header, plan['native'], size, plan['duration'])
                        for plan in plans}
        rewrite(header, size, replacements)

    struct.pack_into('<II', out, 28, new_count, append(sequence_data))
    report.update(standing_sequences=plans, standing_variant_count=5,
                  auxiliary_tracks_phase_corrected=True, native_ear_bones=list(EAR_BONES),
                  patched_track_headers=patched_headers, animation_count=new_count,
                  original_animation_count=old.count,
                  ear_motion_source='native High Elf/Blood Elf; no Night Elf ear tracks imported')
    return bytes(out), report
