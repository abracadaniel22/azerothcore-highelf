# SPDX-License-Identifier: GPL-2.0-only
# Extracted for the optional High Elf idle extra; see THIRD_PARTY_NOTICES.md.
"""Night Elf standing motion retargeted onto the isolated High Elf rig.

Uses the documented WotLK M2 layout (wowdev/pywowlib, WoWee M2 loader). Existing
geometry, pivots, other sequences and their track payloads remain at their original offsets.
"""
import bisect
import math
import struct


IDENTITY = (0.0, 0.0, 0.0, 1.0)


def normalized(q):
    length = math.sqrt(sum(x * x for x in q))
    return tuple(x / length for x in q) if length > 1e-8 else IDENTITY


def multiply(a, b):
    x, y, z, w = a
    xx, yy, zz, ww = b
    return normalized((w * xx + x * ww + y * zz - z * yy,
                       w * yy - x * zz + y * ww + z * xx,
                       w * zz + x * yy - y * xx + z * ww,
                       w * ww - x * xx - y * yy - z * zz))


def inverse(q):
    return (-q[0], -q[1], -q[2], q[3])


def interpolate(a, b, fraction):
    dot = sum(x * y for x, y in zip(a, b))
    if dot < 0:
        b = tuple(-v for v in b)
        dot = -dot
    if dot > 0.9995:
        return normalized(tuple(x + fraction * (y - x) for x, y in zip(a, b)))
    angle = math.acos(max(-1.0, min(1.0, dot)))
    divisor = math.sin(angle)
    aa, bb = math.sin((1 - fraction) * angle) / divisor, math.sin(fraction * angle) / divisor
    return normalized(tuple(aa * x + bb * y for x, y in zip(a, b)))


def unpack_quaternion(data, offset):
    values = struct.unpack_from('<4h', data, offset)
    return normalized(tuple((v + 32768) / 32767.0 if v < 0 else (v - 32767) / 32767.0 for v in values))


def pack_quaternion(q):
    values = [round(v * 32767 + 32767) if v < 0 else round(v * 32767 - 32768) for v in normalized(q)]
    return struct.pack('<4h', *(max(-32768, min(32767, value)) for value in values))


class Model:
    def __init__(self, data):
        if not (data[:4] == b'MD20' and struct.unpack_from('<I', data, 4)[0] == 264):
            raise ValueError('Unsupported model layout')
        self.data = data
        self.count, self.animations = struct.unpack_from('<II', data, 28)
        self.bone_count, self.bones = struct.unpack_from('<II', data, 44)
        self.parents = [struct.unpack_from('<h', data, self.bones + i * 88 + 8)[0]
                        for i in range(self.bone_count)]
        self.keys = [struct.unpack_from('<i', data, self.bones + i * 88)[0] for i in range(self.bone_count)]
        self.pivots = [struct.unpack_from('<3f', data, self.bones + i * 88 + 76)
                       for i in range(self.bone_count)]
        self.standing = {struct.unpack_from('<H', data, self.animations + i * 64 + 2)[0]: i
                         for i in range(self.count)
                         if struct.unpack_from('<H', data, self.animations + i * 64)[0] == 0}
        self.cache = {}

    def duration(self, sequence):
        return struct.unpack_from('<I', self.data, self.animations + sequence * 64 + 4)[0]

    def curve(self, bone, field, sequence):
        identity = (bone, field, sequence)
        if identity in self.cache:
            return self.cache[identity]
        at = self.bones + bone * 88 + field
        interpolation, global_sequence, nt, ot, nv, ov = struct.unpack_from('<HhIIII', self.data, at)
        if not (interpolation in (0, 1)):
            raise ValueError('Spline interpolation needs a separate retargeter')
        if global_sequence >= 0:
            sequence = 0
        times, values = [], []
        if nt > sequence and nv > sequence:
            count, offset = struct.unpack_from('<II', self.data, ot + sequence * 8)
            nvalues, voffset = struct.unpack_from('<II', self.data, ov + sequence * 8)
            if not (count == nvalues):
                raise ValueError('Unsupported model layout')
            if count:
                times = struct.unpack_from('<%dI' % count, self.data, offset)
                size = 8 if field == 36 else 12
                for i in range(count):
                    values.append(unpack_quaternion(self.data, voffset + i * size) if field == 36 else
                                  struct.unpack_from('<3f', self.data, voffset + i * size))
        result = (interpolation, times, values)
        self.cache[identity] = result
        return result

    def sample(self, bone, field, sequence, time):
        interpolation, times, values = self.curve(bone, field, sequence)
        if not values:
            return IDENTITY if field == 36 else ((1.0, 1.0, 1.0) if field == 56 else (0.0, 0.0, 0.0))
        index = bisect.bisect_right(times, time) - 1
        if index < 0:
            return values[0]
        if interpolation == 0 or index >= len(values) - 1:
            return values[index]
        span = times[index + 1] - times[index]
        fraction = (time - times[index]) / span if span else 0
        if field == 36:
            return interpolate(values[index], values[index + 1], fraction)
        return tuple(a + fraction * (b - a) for a, b in zip(values[index], values[index + 1]))

    def global_rotations(self, sequence, time):
        result = {}

        def visit(bone):
            if bone not in result:
                local = self.sample(bone, 36, sequence, time)
                parent = self.parents[bone]
                result[bone] = multiply(visit(parent), local) if parent >= 0 else local
            return result[bone]

        for bone in range(self.bone_count):
            visit(bone)
        return result


def body_mapping(target, donor):
    # Anatomical correspondences account for the extra Blood Elf chest/twist joints.
    mapping = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 7, 6: 8, 7: 5, 8: 6, 9: 5, 10: 4,
               11: 16, 12: 24, 13: 17, 14: 26, 15: 14, 16: 15, 17: 14, 18: 11,
               20: 9, 21: 10, 23: 23, 24: 25, 25: 22, 26: 14, 30: 41, 31: 42,
               46: 39, 47: 44, 48: 40, 49: 46, 61: 45, 62: 45, 63: 47, 64: 47}
    male = (target.bone_count, donor.bone_count) == (151, 134)
    if male:
        # Male Blood Elves have an extra chest joint and label their upper arms as
        # shoulder keys 2/3. Map those by anatomy instead of matching those key IDs.
        mapping = {0: 1, 1: 2, 2: 3, 3: 4, 4: 8, 5: 6, 6: 5, 7: 7, 8: 5, 9: 4,
                   10: 17, 11: 17, 12: 15, 13: 14, 14: 16, 15: 16, 16: 14,
                   19: 11, 20: 12, 21: 13, 23: 24, 24: 21, 25: 22, 26: 14,
                   28: 18, 29: 19, 30: 20, 31: 34, 32: 33, 44: 29,
                   47: 31, 48: 32, 52: 45, 53: 47, 54: 46, 55: 48}
    source_keys = {key: i for i, key in enumerate(donor.keys) if key >= 0}
    for i, key in enumerate(target.keys):
        if key in source_keys and ((4 if male else 0) <= key <= 17 or key in (19, 20, 26)):
            mapping[i] = source_keys[key]

    def finger(bone):
        while bone >= 0:
            if 8 <= target.keys[bone] <= 17:
                return True
            bone = target.parents[bone]
        return False

    ratio = target.pivots[0 if male else 1][2] / donor.pivots[1][2]
    for bone in range(target.bone_count):
        parent = target.parents[bone]
        if bone in mapping or parent not in mapping or not finger(bone):
            continue
        source_parent = mapping[parent]
        children = [i for i, p in enumerate(donor.parents) if p == source_parent]
        mapping[bone] = min(children, key=lambda i: sum((a / ratio - b) ** 2
                              for a, b in zip(target.pivots[bone], donor.pivots[i]))) if children else source_parent
    if not (all(0 <= bone < donor.bone_count for bone in mapping.values())):
        raise ValueError('Unsupported model layout')
    return mapping, ratio


def retarget_idle(target, donor):
    destination, source = Model(target), Model(donor)
    if not ((destination.bone_count, source.bone_count) in ((162, 147), (151, 134))):
        raise ValueError('Unexpected elf rig')
    mapping, ratio = body_mapping(destination, source)
    out = bytearray(target)
    changes = {}
    sequences = []
    for variation, sequence in sorted(destination.standing.items()):
        donor_sequence = source.standing.get(variation, source.standing[0])
        duration = source.duration(donor_sequence)
        old_duration = destination.duration(sequence)
        frames = list(range(0, duration, 33)) + [duration]
        samples = {bone: {16: [], 36: []} for bone in mapping}
        for time in frames:
            donor_global = source.global_rotations(donor_sequence, time)
            actual = {}
            for bone in range(destination.bone_count):
                parent = destination.parents[bone]
                parent_rotation = actual.get(parent, IDENTITY)
                if bone in mapping:
                    desired = donor_global[mapping[bone]]
                    local = multiply(inverse(parent_rotation), desired)
                    actual[bone] = desired
                    translation = tuple(v * ratio for v in source.sample(mapping[bone], 16, donor_sequence, time))
                    samples[bone][16].append(struct.pack('<3f', *translation))
                    samples[bone][36].append(pack_quaternion(local))
                else:
                    local = destination.sample(bone, 36, sequence, time * old_duration / duration)
                    actual[bone] = multiply(parent_rotation, local)
        for bone, tracks in samples.items():
            for field, values in tracks.items():
                changes.setdefault((bone, field), {})[sequence] = (frames, b''.join(values))
        # Preserve weights, bounds, variant links and all non-standing sequence definitions.
        at = destination.animations + sequence * 64
        donor_at = source.animations + donor_sequence * 64
        struct.pack_into('<I', out, at + 4, duration)
        out[at + 12:at + 16] = donor[donor_at + 12:donor_at + 16]
        out[at + 20:at + 32] = donor[donor_at + 20:donor_at + 32]
        sequences.append(dict(target=sequence, donor=donor_sequence, duration=duration))

    def append(data):
        out.extend(b'\0' * (-len(out) % 4))
        offset = len(out)
        out.extend(data)
        return offset

    for (bone, field), replacements in sorted(changes.items()):
        header = destination.bones + bone * 88 + field
        interpolation, global_sequence = struct.unpack_from('<Hh', target, header)
        if not (interpolation in (0, 1) and global_sequence == -1):
            raise ValueError('Unsupported model layout')
        for block in (4, 12):
            count, offset = struct.unpack_from('<II', target, header + block)
            if not (count <= destination.count):
                raise ValueError('Unsupported model layout')
            arrays = bytearray(target[offset:offset + count * 8]) + bytearray((destination.count - count) * 8)
            for sequence, (frames, values) in replacements.items():
                data = struct.pack('<%dI' % len(frames), *frames) if block == 4 else values
                struct.pack_into('<II', arrays, sequence * 8, len(frames), append(data))
            struct.pack_into('<II', out, header + block, destination.count, append(arrays))
    report = dict(mapped_bones=len(mapping), standing_sequences=sequences, height_ratio=ratio,
                  frames_per_second=30, body_map=mapping, geometry_preserved=True, other_animations_preserved=True)
    return bytes(out), report
