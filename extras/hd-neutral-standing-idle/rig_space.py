# SPDX-License-Identifier: GPL-2.0-only
"""Mesh-rest-space limb calibration and dedicated hair influence discovery."""
import math
import struct
from neutral_lib.m2 import multiply, normalized
from neutral_lib.portrait import rotate


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def unit(v):
    length = math.sqrt(dot(v, v))
    if length < 1e-7:
        raise ValueError('Degenerate rig direction')
    return tuple(x / length for x in v)


def align(a, b):
    a, b = unit(a), unit(b)
    value = dot(a, b)
    if value < -0.99999:
        raise ValueError('Unsupported reversed rest axis')
    return normalized((*cross(a, b), 1 + value))


def align_plane(primary, secondary, source_primary, source_secondary):
    """Align both the bone direction and its anatomical plane about that axis."""
    rotation=align(primary,source_primary)
    axis=unit(source_primary)
    side=rotate(rotation,secondary)
    side=unit(sub(side,tuple(dot(side,axis)*x for x in axis)))
    desired=unit(sub(source_secondary,tuple(dot(source_secondary,axis)*x for x in axis)))
    roll=math.atan2(dot(axis,cross(side,desired)),dot(side,desired))
    twist=tuple(x*math.sin(roll/2) for x in axis)+(math.cos(roll/2),)
    return multiply(twist,rotation),math.degrees(roll)


def descendant(model, bone, ancestor):
    while bone >= 0:
        if bone == ancestor:
            return True
        bone = model.parents[bone]
    return False


def arm_chain(model, arm_key, finger_key):
    arm = model.keys.index(arm_key)
    wrist = model.parents[model.keys.index(finger_key)]
    elbow = model.parents[wrist]
    if model.parents[elbow] != arm:
        raise ValueError('Unsupported HD arm hierarchy')
    return arm, elbow, wrist


def calibrate_arms(target, donor, body, anatomical_planes=False):
    calibrations, report = {}, []
    for arm_key, shoulder_key, index_key, middle_key, pinky_key in (
            (0, 2, 13, 14, 15), (1, 3, 8, 9, 10)):
        arm, elbow, wrist = arm_chain(target, arm_key, index_key)
        source_arm, source_elbow, source_wrist = arm_chain(donor, arm_key, index_key)
        shoulder, source_shoulder = target.keys.index(shoulder_key), donor.keys.index(shoulder_key)
        upper = align(sub(target.pivots[elbow], target.pivots[arm]),
                      sub(donor.pivots[source_elbow], donor.pivots[source_arm]))
        lower = align(sub(target.pivots[wrist], target.pivots[elbow]),
                      sub(donor.pivots[source_wrist], donor.pivots[source_elbow]))
        forward = sub(target.pivots[target.keys.index(middle_key)], target.pivots[wrist])
        source_forward = unit(sub(donor.pivots[donor.keys.index(middle_key)], donor.pivots[source_wrist]))
        hand = align(forward, source_forward)
        side = rotate(hand, sub(target.pivots[target.keys.index(index_key)], target.pivots[target.keys.index(pinky_key)]))
        source_side = sub(donor.pivots[donor.keys.index(index_key)], donor.pivots[donor.keys.index(pinky_key)])
        side = unit(sub(side, tuple(dot(side, source_forward)*x for x in source_forward)))
        source_side = unit(sub(source_side, tuple(dot(source_side, source_forward)*x for x in source_forward)))
        roll = math.atan2(dot(source_forward, cross(side, source_side)), dot(side, source_side))
        hand = multiply(tuple(x*math.sin(roll/2) for x in source_forward)+(math.cos(roll/2),), hand)
        calibrations[shoulder] = align(sub(target.pivots[arm], target.pivots[shoulder]),
            sub(donor.pivots[source_arm], donor.pivots[source_shoulder]))
        shoulder_roll=upper_roll=forearm_roll=0.
        if anatomical_planes:
            # Match the collarbone's down-arm plane as well as its direction.
            # A direction-only shortest arc leaves female shoulders rolled back.
            calibrations[shoulder],shoulder_roll=align_plane(
                sub(target.pivots[arm],target.pivots[shoulder]),
                sub(target.pivots[elbow],target.pivots[arm]),
                sub(donor.pivots[source_arm],donor.pivots[source_shoulder]),
                sub(donor.pivots[source_elbow],donor.pivots[source_arm]))
            upper,upper_roll=align_plane(
                sub(target.pivots[elbow],target.pivots[arm]),
                sub(target.pivots[wrist],target.pivots[elbow]),
                sub(donor.pivots[source_elbow],donor.pivots[source_arm]),
                sub(donor.pivots[source_wrist],donor.pivots[source_elbow]))
            lower,forearm_roll=align_plane(
                sub(target.pivots[wrist],target.pivots[elbow]),
                sub(target.pivots[target.keys.index(index_key)],target.pivots[target.keys.index(pinky_key)]),
                sub(donor.pivots[source_wrist],donor.pivots[source_elbow]),
                sub(donor.pivots[donor.keys.index(index_key)],donor.pivots[donor.keys.index(pinky_key)]))
        for bone in body:
            if not descendant(target, bone, arm):
                continue
            if descendant(target, bone, wrist):
                calibrations[bone] = hand
            elif descendant(target, bone, elbow) or sum(x*x for x in sub(target.pivots[bone], target.pivots[elbow])) < 1e-8:
                calibrations[bone] = lower
            else:
                calibrations[bone] = upper
        report.append(dict(arm_key=arm_key, upper=arm, elbow=elbow, wrist=wrist,
                           donor_upper=source_arm, donor_elbow=source_elbow, donor_wrist=source_wrist,
                           anatomical_planes=anatomical_planes,shoulder_roll_correction_degrees=shoulder_roll,
                           upper_roll_correction_degrees=upper_roll,forearm_roll_correction_degrees=forearm_roll,
                           upper_correction_degrees=math.degrees(2*math.acos(min(1, abs(upper[3])))),
                           forearm_correction_degrees=math.degrees(2*math.acos(min(1, abs(lower[3]))))))
    return calibrations, report


def dedicated_hair_bones(data, skins, model):
    """Resolve SKIN palette indices, excluding every bone used by other geosets.

    WotLK hair variants use geoset IDs 1..99. M2 vertex bone bytes and SKIN
    palette bytes differ: use each submesh's bone-combination offset explicitly.
    """
    if not skins:
        raise ValueError('HD hair correction requires the original LOD skins')
    _, vertices = struct.unpack_from('<II', data, 60)
    count, at = struct.unpack_from('<II', data, 120)
    lookup = struct.unpack_from('<%dH' % count, data, at)
    hair, other = set(), set()
    for skin in skins.values():
        if skin[:4] != b'SKIN':
            raise ValueError('Unsupported LOD skin')
        count, at = struct.unpack_from('<II', skin, 4)
        indices = struct.unpack_from('<%dH' % count, skin, at)
        _, bone_indices = struct.unpack_from('<II', skin, 20)
        count, sections = struct.unpack_from('<II', skin, 28)
        for i in range(count):
            sid, level, start, length, ts, tc, bc, palette, inf, center = struct.unpack_from('<10H', skin, sections + i*48)
            destination = hair if 0 < sid < 100 else other
            for vertex in range(start, start + length):
                weights = struct.unpack_from('<4B', data, vertices + indices[vertex]*48 + 12)
                bones = struct.unpack_from('<4B', skin, bone_indices + vertex*4)
                for weight, bone in zip(weights, bones):
                    if weight:
                        destination.add(lookup[palette + bone])
    result = hair - other
    head = model.keys.index(6)
    if not result or any(not descendant(model, b, head) for b in result):
        raise ValueError('Hair influences do not match supported HD head hierarchy')
    if model.keys.index(7) in result:
        raise ValueError('Jaw cannot be classified as dedicated hair')
    return result
