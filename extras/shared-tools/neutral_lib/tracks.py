# SPDX-License-Identifier: GPL-2.0-only
"""Non-bone auxiliary track layouts for the supported WotLK character rigs."""
import struct


def auxiliary_tracks(data):
    """Track headers outside the bone array, for this supported character rig."""
    for header, stride, fields, sizes in (
            (72, 40, (0, 20), (12, 2)),        # color, alpha
            (88, 20, (0,), (2,)),             # texture weights
            (96, 60, (0, 20, 40), (12, 16, 12)),
            (240, 40, (20,), (1,)),           # attachment visibility
            (256, 36, (24,), (None,)),        # event timestamps only
            (264, 156, (16, 36, 56, 76, 96, 116, 136), (12, 4, 12, 4, 4, 4, 1)),
            (272, 100, (16, 48, 80), (36, 36, 4))):  # camera spline position/target, roll
        count, offset = struct.unpack_from('<II', data, header)
        for index in range(count):
            for field, size in zip(fields, sizes):
                yield offset + index * stride + field, size
    # These models have no emitters. Fail explicitly instead of silently missing tracks.
    if not (struct.unpack_from('<I', data, 288)[0] == 0):
        raise ValueError('Ribbon tracks require explicit support')
    if not (struct.unpack_from('<I', data, 296)[0] == 0):
        raise ValueError('Particle tracks require explicit support')
