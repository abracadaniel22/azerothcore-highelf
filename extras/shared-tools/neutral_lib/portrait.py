# SPDX-License-Identifier: GPL-2.0-only
# Extracted for the optional High Elf idle extra; see THIRD_PARTY_NOTICES.md.
"""Fit only the High Elf unit-portrait camera to the new resting head frame.

The type0camera is the portrait; type1is character creation. Pose transforms
use existing M2bone channels/pivots without modifying any animation or asset.
"""
import math
import struct

from .m2 import Model


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def subtract(a, b):
    return tuple(x - y for x, y in zip(a, b))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def rotate(q, vector):
    first = cross(q[:3], vector)
    second = cross(q[:3], first)
    return tuple(vector[i] + 2 * (q[3] * first[i] + second[i]) for i in range(3))


def head_chain(model):
    heads = [i for i, key in enumerate(model.keys) if key == 6]
    if not (len(heads) == 1):
        raise ValueError('Unsupported model layout')
    bone, chain = heads[0], []
    while bone >= 0:
        if not (bone not in chain):
            raise ValueError('Cyclic bone hierarchy')
        flags = struct.unpack_from('<I', model.data, model.bones + bone * 88 + 4)[0]
        if not (not flags & 0x3f):
            raise ValueError('Nonstandard inheritance/billboard needs separate handling')
        chain.append(bone)
        bone = model.parents[bone]
    return chain


def head_point(model, point, inverse=False):
    """Map an absolute rest-mesh point through/invert the primary Stand head pose."""
    sequence = model.standing[0]
    chain = head_chain(model)
    for bone in (reversed(chain) if inverse else chain):
        pivot = model.pivots[bone]
        translation = model.sample(bone, 16, sequence, 0)
        rotation = model.sample(bone, 36, sequence, 0)
        scale = model.sample(bone, 56, sequence, 0)
        if not (all(abs(value) > 1e-6 for value in scale)):
            raise ValueError('Singular bone scale')
        if inverse:
            conjugate = (-rotation[0], -rotation[1], -rotation[2], rotation[3])
            local = rotate(conjugate, subtract(subtract(point, pivot), translation))
            point = add(pivot, tuple(value / factor for value, factor in zip(local, scale)))
        else:
            local = tuple(value * factor for value, factor in zip(subtract(point, pivot), scale))
            point = add(add(pivot, translation), rotate(rotation, local))
    return point


def portrait_camera(data):
    count, offset = struct.unpack_from('<II', data, 272)
    matching = [offset + i * 100 for i in range(count)
                if struct.unpack_from('<i', data, offset + i * 100)[0] == 0]
    if not (len(matching) == 1):
        raise ValueError('Unsupported model layout')
    index = (matching[0] - offset) // 100
    n, lookup = struct.unpack_from('<II', data, 280)
    if not (n and struct.unpack_from('<h', data, lookup)[0] == index):
        raise ValueError('Unsupported model layout')
    return matching[0]


def assert_static_offsets(data, camera):
    for field in (16, 48):
        interpolation, global_sequence, nt, ot, nv, ov = struct.unpack_from('<HhIIII', data, camera + field)
        if not (interpolation in (0, 1) and global_sequence == -1):
            raise ValueError('Unsupported model layout')
        if not (nt == nv):
            raise ValueError('Unsupported model layout')
        for sequence in range(nv):
            count, at = struct.unpack_from('<II', data, ov + sequence * 8)
            # Camera position/target values are 3-vectors with two spline tangents.
            if not (all(abs(value) < 1e-7 for value in
                       struct.unpack_from('<%df' % (count * 9), data, at))):
                raise ValueError('Animated portrait offsets need a separate fit')


def reframe_portrait_camera(current, native):
    model, reference = Model(current), Model(native)
    if not (model.bone_count == reference.bone_count and model.bone_count in (151, 162)):
        raise ValueError('Unsupported model layout')
    if not (model.parents == reference.parents and model.keys == reference.keys):
        raise ValueError('Unsupported model layout')
    if not (model.pivots == reference.pivots):
        raise ValueError('Framing reference rig changed')
    camera, original_camera = portrait_camera(current), portrait_camera(native)
    assert_static_offsets(current, camera)
    assert_static_offsets(native, original_camera)
    before, after, original = {}, {}, {}
    out = bytearray(current)
    for field, label in ((36, 'position'), (68, 'target')):
        old_point = struct.unpack_from('<3f', native, original_camera + field)
        new_point = head_point(model, head_point(reference, old_point, inverse=True))
        existing = struct.unpack_from('<3f', current, camera + field)
        if not (any(max(abs(a - b) for a, b in zip(existing, candidate)) < 1e-6
                   for candidate in (old_point, new_point))):
            raise ValueError('Unexpected prior camera adjustment')
        before[label], after[label], original[label] = existing, new_point, old_point
        struct.pack_into('<3f', out, camera + field, *new_point)
    distance = lambda points: math.sqrt(sum((a - b) ** 2 for a, b in zip(points['position'], points['target'])))
    if not (abs(distance(original) - distance(after)) < 1e-5):
        raise ValueError('Portrait zoom changed')
    return bytes(out), dict(camera_type=0, camera_offset=camera, head_bone=head_chain(model)[0],
                            head_chain=head_chain(model), before=before, after=after,
                            original_head_framing=original, field_offsets=[camera + 36, camera + 68],
                            portrait_distance=distance(after), character_creation_camera_unchanged=True,
                            all_animation_and_appearance_data_unchanged=True)
