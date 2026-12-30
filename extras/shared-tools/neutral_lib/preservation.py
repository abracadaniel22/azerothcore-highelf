# SPDX-License-Identifier: GPL-2.0-only
"""Preservation checks for geometry, non-standing animation and attachments."""
import struct
from .m2 import Model
from .tracks import auxiliary_tracks


def verify_preservation(native, changed):
    """Verify definitions, references, geometry and the unchanged original payload bytes.

    Track references for external sequences address separate files and must never
    be dereferenced as offsets into an M2. The builder preserves those files whole.
    """
    old, new = Model(native), Model(changed)
    if old.parents != new.parents or old.keys != new.keys or old.pivots != new.pivots:
        raise ValueError('Anatomy changed')
    for seq in range(old.count):
        if seq not in old.standing.values():
            a, b = old.animations + seq * 64, new.animations + seq * 64
            if native[a:a + 64] != changed[b:b + 64]:
                raise ValueError('Nonstanding sequence changed: ' + str(seq))
    vertices, at = struct.unpack_from('<II', native, 60)
    if native[60:68] != changed[60:68] or native[at:at + vertices * 48] != changed[at:at + vertices * 48]:
        raise ValueError('Geometry or skinning changed')
    for bone in range(old.bone_count):
        at = old.bones + bone * 88
        if native[at:at + 16] != changed[at:at + 16] or native[at + 76:at + 88] != changed[at + 76:at + 88]:
            raise ValueError('Bone identity/pivot changed')
    headers = [(old.bones + bone * 88 + field, size)
               for bone in range(old.bone_count) for field, size in ((16, 12), (36, 8), (56, 12))]
    headers.extend(auxiliary_tracks(native))
    references = 0
    for header, size in headers:
        global_seq = struct.unpack_from('<h', native, header + 2)[0]
        for block in ((4,) if size is None else (4, 12)):
            n, at = struct.unpack_from('<II', native, header + block)
            nn, after = struct.unpack_from('<II', changed, header + block)
            if nn < n:
                raise ValueError('Track array shrank')
            for seq in range(n):
                if n > 1 and seq in old.standing.values():
                    continue
                reference = native[at + seq * 8:at + seq * 8 + 8]
                if reference != changed[after + seq * 8:after + seq * 8 + 8]:
                    raise ValueError('Nonstanding/global track reference changed')
                references += 1
                flags = struct.unpack_from('<I', native, old.animations + seq * 64 + 12)[0]
                if n > 1 and global_seq < 0 and (not flags & 0x20 or flags & 0x40):
                    continue
                count, offset = struct.unpack('<II', reference)
                stride = 4 if block == 4 else size
                if native[offset:offset + count * stride] != changed[offset:offset + count * stride]:
                    raise ValueError('Nonstanding/global payload changed')
    attachments, at = struct.unpack_from('<II', native, 240)
    nn, after = struct.unpack_from('<II', changed, 240)
    if nn != attachments or any(native[at + i * 40:at + i * 40 + 20] != changed[after + i * 40:after + i * 40 + 20]
                                for i in range(attachments)):
        raise ValueError('Attachment identity/binding changed')
    count, at = struct.unpack_from('<II', native, 248)
    if native[248:256] != changed[248:256] or native[at:at + count * 2] != changed[at:at + count * 2]:
        raise ValueError('Attachment lookup changed')
    return dict(nonstanding_sequences=old.count - len(old.standing), unchanged_track_references=references,
                vertices=vertices, attachments=attachments)
