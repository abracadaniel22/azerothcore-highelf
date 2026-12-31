# SPDX-License-Identifier: GPL-2.0-only
"""Independent opt-in appearance controls; no shared bitmap changes."""
import struct
from neutral_lib.dbc import Dbc


def blue_faces(data):
    table = Dbc(data)
    counts = {0: 0, 1: 0}
    for row in table.rows:
        if table.u(row, 1) != 12 or table.u(row, 3) != 1:
            continue
        flags = table.u(row, 7)
        blue = bool(flags & 0x14) and not flags & 8
        table.set(row, 7, ((flags | 17) & ~4) if blue else flags & ~3)
        counts[table.u(row, 2)] += int(blue)
    if not all(counts.values()):
        raise ValueError('No blue-eye face records for one gender')
    return table.dump(), counts


def glow(data, skins, factor, external=None, texture_suffix='DEATHKNIGHTEYEGLOW.BLP'):
    if factor == 1:
        return data, dict(factor=1, changed=False)
    if not 0 < factor < 1:
        raise ValueError('Eye glow factor must be greater than 0 and at most 1')

    def array(at):
        count, offset = struct.unpack_from('<II', data, at)
        return struct.unpack_from('<%dH' % count, data, offset)

    count, start = struct.unpack_from('<II', data, 80)
    blue = set()
    for i in range(count):
        kind, flags, length, at = struct.unpack_from('<IIII', data, start + i * 16)
        if kind == 0 and length and data[at:at + length].rstrip(b'\0').upper().endswith(texture_suffix.upper().encode('ascii')):
            blue.add(i)
    if not blue:
        raise ValueError('Selected eye glow texture missing')
    textures, weights = array(128), array(144)
    _, materials = struct.unpack_from('<II', data, 112)
    selected, references = set(), []
    for name, skin in skins.items():
        if skin[:4] != b'SKIN':
            raise ValueError('Invalid skin file')
        count, at = struct.unpack_from('<II', skin, 36)
        found = False
        for i in range(count):
            batch = struct.unpack_from('<BB11H', skin, at + i * 24)
            used = set(textures[batch[9]:batch[9] + batch[8]])
            weight = weights[batch[11]]
            references.append((used, weight))
            if used & blue:
                if not used <= blue or struct.unpack_from('<HH', data, materials + batch[6] * 4)[1] not in (2, 4):
                    raise ValueError('Eye glow material is not independently alpha-scaled')
                selected.add(weight)
                found = True
        if not found:
            raise ValueError('Eye glow batch missing in ' + name)
    if any(weight in selected and (not used or not used <= blue) for used, weight in references):
        raise ValueError('Eye glow opacity is shared with other materials')
    out = bytearray(data)

    def append(payload):
        out.extend(b'\0' * (-len(out) % 4))
        at = len(out)
        out.extend(payload)
        return at

    total, base = struct.unpack_from('<II', data, 88)
    changed = 0
    external_changes = {}
    sequence_count, sequence_base = struct.unpack_from('<II', data, 28)
    for weight in sorted(selected):
        if weight >= total:
            raise ValueError('Invalid eye weight index')
        header = base + weight * 20
        n, at = struct.unpack_from('<II', data, header + 12)
        entries = bytearray(data[at:at + n * 8])
        for seq in range(n):
            count, values_at = struct.unpack_from('<II', data, at + seq * 8)
            if count:
                # External sequence offsets belong to its .anim, not the M2.
                # The client relocates these against a different allocation.
                source, suffix = data, None
                if n > 1:
                    if seq >= sequence_count:
                        raise ValueError('Opacity sequence exceeds animation table')
                    sequence = sequence_base + seq * 64
                    flags = struct.unpack_from('<I', data, sequence + 12)[0]
                    if flags & 0x40:
                        continue  # Alias resolves to its source sequence.
                    if not flags & 0x20:
                        animation, variant = struct.unpack_from('<HH', data, sequence)
                        suffix = '%04d-%02d.anim' % (animation, variant)
                        if external is None or suffix not in external:
                            raise ValueError('Eye glow requires external animation: ' + suffix)
                        source = external[suffix]
                if values_at + count * 2 > len(source):
                    raise ValueError('Eye glow values exceed their animation file')
                values = struct.unpack_from('<%dh' % count, source, values_at)
                payload = struct.pack('<%dh' % count, *(round(v * factor) for v in values))
                if suffix is None:
                    struct.pack_into('<II', entries, seq * 8, count, append(payload))
                else:
                    target = external_changes.setdefault(suffix, bytearray(source))
                    target[values_at:values_at + count * 2] = payload
                changed += count
        struct.pack_into('<II', out, header + 12, n, append(entries))
    if not changed:
        raise ValueError('No selected eye opacity values found')
    if external is not None:
        external.update({name: bytes(payload) for name, payload in external_changes.items()})
    return bytes(out), dict(factor=factor, changed=True, weights=sorted(selected), scaled_values=changed,
                            original_bitmaps_unchanged=True, external_offsets_preserved=True,
                            changed_external_animations=sorted(external_changes))
