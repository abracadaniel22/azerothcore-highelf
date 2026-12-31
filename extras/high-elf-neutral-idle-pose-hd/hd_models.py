# SPDX-License-Identifier: GPL-2.0-only
"""Pinned WotLK-converted HD elf rigs: body-only Stand retarget and portrait fit."""
import json
import math
from pathlib import Path
import struct

from neutral_lib.m2 import Model, IDENTITY, inverse, multiply, pack_quaternion, interpolate
from neutral_lib.tracks import auxiliary_tracks
from neutral_lib.util import digest
from neutral_lib.preservation import verify_preservation
from neutral_lib.portrait import portrait_camera, head_point
from neutral_lib.portrait import rotate
from rig_space import calibrate_arms, dedicated_hair_bones
from stop_hair import stop_hair
from female_stance import widen_female

PROFILE = Path(__file__).with_name('profile.json')


def mapping(target, donor, profile):
    result = {int(a): b for a, b in profile['body_map'].items()}
    source_keys = {key: i for i, key in enumerate(donor.keys) if key >= 0}
    for i, key in enumerate(target.keys):
        if key in {0, 1, 2, 3, 4, 6, 26} or 8 <= key <= 17:
            result[i] = source_keys[key]
    ratio = target.pivots[1][2] / donor.pivots[1][2]
    for i, parent in enumerate(target.parents):
        ancestor = parent
        while ancestor >= 0 and not 8 <= target.keys[ancestor] <= 17:
            ancestor = target.parents[ancestor]
        if ancestor < 0 or i in result or parent not in result:
            continue
        children = [j for j, p in enumerate(donor.parents) if p == result[parent]]
        if children:
            result[i] = min(children, key=lambda j: sum((a / ratio - b) ** 2
                for a, b in zip(target.pivots[i], donor.pivots[j])))
    if target.keys.index(7) in result:
        raise ValueError('Facial jaw must remain native')
    return result, ratio


def globals_for(model, sequence, time, needed):
    rotations = {}

    def visit(bone):
        if bone not in rotations:
            local = model.sample(bone, 36, sequence, time)
            parent = model.parents[bone]
            rotations[bone] = multiply(visit(parent), local) if parent >= 0 else local
        return rotations[bone]

    for bone in needed:
        visit(bone)
    return rotations


def pose_frames(model, sequence, time, needed):
    """World rotation and affine translation, retaining bone pivot offsets."""
    frames = {}

    def visit(bone):
        if bone not in frames:
            q = model.sample(bone, 36, sequence, time)
            t = model.sample(bone, 16, sequence, time)
            if any(abs(v - 1) > 1e-5 for v in model.sample(bone, 56, sequence, time)):
                raise ValueError('Neck fitting requires unit-scale ancestors')
            p = model.pivots[bone]
            t = tuple(a+b-c for a,b,c in zip(p, t, rotate(q, p)))
            parent = model.parents[bone]
            if parent >= 0:
                pq, pt = visit(parent)
                t = tuple(a+b for a,b in zip(pt, rotate(pq, t)))
                q = multiply(pq, q)
            frames[bone] = q, t
        return frames[bone]

    for bone in needed:
        visit(bone)
    return frames


def frame_point(frame, point):
    q, t = frame
    return tuple(a+b for a,b in zip(rotate(q, point), t))


def transform(native, donor_data, gender, skins=None, profile=None):
    profile = json.loads(PROFILE.read_text())['models'][gender] if profile is None else profile
    if digest(native) != profile['target_sha256'] or digest(donor_data) != profile['donor_sha256']:
        raise ValueError('Unsupported HD ' + gender + ' model pair; profile fingerprints differ')
    old, source = Model(native), Model(donor_data)
    if set(old.standing) != {0, 1, 2, 3} or set(source.standing) != {0, 1, 2, 3}:
        raise ValueError('Expected all four HD Stand variants')
    for seq in range(old.count):
        at = old.animations + seq * 64
        if seq not in old.standing.values() and struct.unpack_from('<I', native, at + 12)[0] & 0x40:
            if struct.unpack_from('<H', native, at + 62)[0] in old.standing.values():
                raise ValueError('Non-standing alias depends on a replaced Stand clip')
    body, ratio = mapping(old, source, profile)
    calibrations, arm_report = calibrate_arms(old, source, body,anatomical_planes=gender=='Female')
    baseline_arm_calibrations=calibrate_arms(old,source,body)[0] if gender=='Female' else calibrations
    shoulder_fraction=profile.get('shoulder_plane_fraction',1.)
    if not 0<=shoulder_fraction<=1:
        raise ValueError('Shoulder plane fraction must be between zero and one')
    if gender=='Female' and shoulder_fraction!=1:
        for key in (2,3):
            bone=old.keys.index(key)
            calibrations[bone]=interpolate(baseline_arm_calibrations[bone],calibrations[bone],shoulder_fraction)
    shoulder_sweep=profile.get('shoulder_protraction_degrees',0.) if gender=='Female' else 0.
    if not 0<=shoulder_sweep<=30:
        raise ValueError('Female shoulder protraction must be between zero and thirty degrees')
    hair = dedicated_hair_bones(native, skins, old)
    # The male's three neck/head joints sit above the shoulder-bearing chest.
    # Gradually blend the donor neck toward native alignment. Do not force
    # native world positions across a chest that retains the donor stance.
    neck = {27, 33, 41} if gender == 'Male' else set()
    neck_blend = {27: .20, 33: .35, 41: .50} if neck else {}
    if neck and (old.keys[41] != 6 or [old.parents[b] for b in (27,33,41)] != [21,27,33]):
        raise ValueError('Unsupported male neck hierarchy')
    clearance = {}
    if hair:
        rest_frames = pose_frames(old, old.standing[0], 0, hair)
        for bone in hair:
            root = bone
            while old.parents[root] != old.keys.index(6):
                root = old.parents[root]
            front = {56,58,80,96} if gender == 'Male' else {69,74}
            back = {55,90,97} if gender == 'Male' else {51,56,73,77,80,85}
            direction = 1 if root in front else -1 if root in back else 0
            height = frame_point(rest_frames[bone], old.pivots[bone])[2]
            threshold = 1.86 if gender == 'Male' else 1.70
            clearance[bone] = direction * .045 * max(0., min(1., (threshold-height)/.20))
    for bone in body:
        for field in (16, 36):
            interpolation, global_seq = struct.unpack_from('<Hh', native, old.bones + bone * 88 + field)
            if interpolation not in (0, 1) or global_seq != -1:
                raise ValueError('Mapped body channel is not an independent linear/step track')
    required = set(body) | hair
    for bone in list(required):
        parent = old.parents[bone]
        while parent >= 0:
            required.add(parent)
            parent = old.parents[parent]
    out = bytearray(native)

    def append(data):
        out.extend(b'\0' * (-len(out) % 4))
        at = len(out)
        out.extend(data)
        return at

    plans, changes = [], {}
    primary = old.standing[0]
    for variant, seq in sorted(old.standing.items()):
        donor_seq = source.standing[variant]
        length = source.duration(donor_seq)
        frames = list(range(0, length, 33)) + [length]
        sampled = {bone: {16: [], 36: []} for bone in body}
        sampled.update({bone: {16: [], 36: []} for bone in hair})
        for time in frames:
            desired = globals_for(source, donor_seq, time, body.values())
            native_time = time * old.duration(primary) / length
            if time == length and variant == 0:
                native_time = 0
            native_frames = pose_frames(old, primary, native_time, neck | hair | {21}) if neck else {}
            actual = {}
            actual_frames = {}
            for bone in sorted(required):
                parent = old.parents[bone]
                parent_rotation = actual.get(parent, IDENTITY)
                if bone in neck:
                    rotation = interpolate(desired[body[bone]], native_frames[bone][0], neck_blend[bone])
                    local = multiply(inverse(parent_rotation), rotation)
                    # Retain donor translation so the neck follows the body's
                    # pivot chain rather than pulling joints to another pose.
                    translation = tuple(v * ratio for v in source.sample(body[bone],16,donor_seq,time))
                    actual[bone] = rotation
                    sampled[bone][16].append(struct.pack('<3f', *translation))
                    sampled[bone][36].append(pack_quaternion(local))
                elif bone in body:
                    rotation = desired[body[bone]]
                    if bone in calibrations:
                        rotation = multiply(rotation, calibrations[bone])
                    if shoulder_sweep and old.keys[bone] in (2,3):
                        # Swing the collarbone forward in the chest frame. The
                        # arm's absolute directions remain calibrated below,
                        # so lengths and elbow bends are not stretched.
                        angle=math.radians(shoulder_sweep)*(-1 if old.keys[bone]==2 else 1)
                        axis=rotate(parent_rotation,(0.,0.,1.))
                        swing=tuple(x*math.sin(angle/2) for x in axis)+(math.cos(angle/2),)
                        rotation=multiply(swing,rotation)
                    actual[bone] = rotation
                    local = multiply(inverse(parent_rotation), rotation)
                    translation = tuple(v * ratio for v in source.sample(body[bone], 16, donor_seq, time))
                    if bone in calibrations:
                        source_parent = source.parents[body[bone]]
                        world_translation = rotate(desired.get(source_parent, IDENTITY), translation)
                        if gender=='Female' and parent in body and old.keys[parent] in (2,3):
                            # Carry the upper-arm's animated shoulder offset
                            # with the changed collarbone frame as one vector;
                            # otherwise protraction changes clavicle reach.
                            original_parent=multiply(desired[body[parent]],baseline_arm_calibrations[parent])
                            delta=multiply(parent_rotation,inverse(original_parent))
                            world_translation=rotate(delta,world_translation)
                        translation = rotate(inverse(parent_rotation), world_translation)
                    sampled[bone][16].append(struct.pack('<3f', *translation))
                    sampled[bone][36].append(pack_quaternion(local))
                elif bone in hair:
                    # Fixed native rotations are part of each hairstyle's pose,
                    # especially the ponytail chains. They are not a rig offset.
                    local = old.sample(bone, 36, primary, native_time)
                    actual[bone] = multiply(parent_rotation, local)
                    translation = old.sample(bone, 16, primary, native_time)
                    if neck:
                        # Taper a small front/back clearance down the long
                        # strands. Keep roots attached and preserve native bend.
                        head = old.keys.index(6)
                        native_point = frame_point(native_frames[bone], old.pivots[bone])
                        native_head_q,native_head_t = native_frames[head]
                        head_local = rotate(inverse(native_head_q), tuple(a-b for a,b in zip(native_point,native_head_t)))
                        target = frame_point(actual_frames[head],head_local)
                        target = (target[0]+clearance[bone],target[1],target[2])
                        parent_point = frame_point(actual_frames[parent], old.pivots[bone])
                        translation = rotate(inverse(parent_rotation), tuple(a-b for a,b in zip(target,parent_point)))
                    else:
                        delta = clearance[bone]-clearance.get(parent,0.)
                        movement = rotate(inverse(parent_rotation),(delta,0.,0.))
                        translation = tuple(a+b for a,b in zip(translation,movement))
                    sampled[bone][16].append(struct.pack('<3f', *translation))
                    sampled[bone][36].append(pack_quaternion(local))
                else:
                    local = old.sample(bone, 36, primary, time * old.duration(primary) / length)
                    actual[bone] = multiply(parent_rotation, local)
                    translation = old.sample(bone, 16, primary, time * old.duration(primary) / length)
                p = old.pivots[bone]
                shift = tuple(a+b-c for a,b,c in zip(p, translation, rotate(local, p)))
                parent_shift = actual_frames[parent][1] if parent >= 0 else (0.,0.,0.)
                actual_frames[bone] = (actual[bone], tuple(a+b for a,b in zip(parent_shift, rotate(parent_rotation, shift))))
        for bone, fields in sampled.items():
            for field, values in fields.items():
                changes.setdefault(old.bones + bone * 88 + field, {})[seq] = (frames, b''.join(values))
        at, src = old.animations + seq * 64, source.animations + donor_seq * 64
        struct.pack_into('<I', out, at + 4, length)
        out[at + 12:at + 32] = donor_data[src + 12:src + 32]
        following = old.standing.get(variant + 1, -1)
        struct.pack_into('<h', out, at + 60, following)
        plans.append(dict(variant=variant, sequence=seq, donor_sequence=donor_seq, duration=length,
                          looped=not bool(struct.unpack_from('<I', donor_data, src + 12)[0] & 0x80)))

    def native_curve(header, size, duration, close):
        n, at = struct.unpack_from('<II', native, header + 4)
        if primary >= n:
            return [], b''
        count, offset = struct.unpack_from('<II', native, at + primary * 8)
        if not count:
            return [], b''
        times = struct.unpack_from('<%dI' % count, native, offset)
        if max(times) > old.duration(primary):
            raise ValueError('Native primary keys exceed clip duration')
        frames = [round(t * duration / old.duration(primary)) for t in times]
        if size is None:
            return frames, b''
        nv, ov = struct.unpack_from('<II', native, header + 12)
        if primary >= nv:
            raise ValueError('Native values missing')
        nn, values_at = struct.unpack_from('<II', native, ov + primary * 8)
        if nn != count:
            raise ValueError('Native key counts differ')
        values = bytearray(native[values_at:values_at + count * size])
        if close and count > 1:
            if frames[0] > 0:
                frames.insert(0, 0)
                values[:0] = values[:size]
            if frames[-1] < duration:
                frames.append(duration)
                values.extend(values[:size])
            else:
                values[-size:] = values[:size]
        return frames, bytes(values)

    headers = [(old.bones + i * 88 + field, size) for i in range(old.bone_count)
               for field, size in ((16, 12), (36, 8), (56, 12))]
    # The creation camera remains entirely native, including its Stand tracks.
    cameras, camera_at = struct.unpack_from('<II', native, 272)
    creation_headers = {camera_at + i * 100 + f for i in range(cameras)
                        if struct.unpack_from('<i', native, camera_at + i * 100)[0] != 0
                        for f in (16, 48, 80)}
    headers.extend((h, size) for h, size in auxiliary_tracks(native) if h not in creation_headers)
    for header, size in headers:
        if struct.unpack_from('<h', native, header + 2)[0] >= 0:
            continue
        if old.bones <= header < old.bones + old.bone_count * 88 and struct.unpack_from('<H', native, header)[0] not in (0, 1):
            raise ValueError('Unsupported spline bone channel')
        count = struct.unpack_from('<I', native, header + 4)[0]
        if header not in changes and count <= 1:
            continue
        replacements = changes.get(header)
        if replacements is None:
            replacements = {plan['sequence']: native_curve(header, size, plan['duration'], plan['looped'])
                            for plan in plans}
        for block in ((4,) if size is None else (4, 12)):
            n, at = struct.unpack_from('<II', native, header + block)
            if n > old.count:
                raise ValueError('Unexpected track wrapper count')
            array = bytearray(native[at:at + n * 8]) + bytearray((old.count - n) * 8)
            for seq, (frames, values) in replacements.items():
                data = struct.pack('<%dI' % len(frames), *frames) if block == 4 else values
                struct.pack_into('<II', array, seq * 8, len(frames), append(data) if data else 0)
            struct.pack_into('<II', out, header + block, old.count, append(array))

    shaped = bytes(out)
    drape = None
    shaped, drape = stop_hair(shaped, native, hair, skins, pose_frames, frame_point,gender)
    stance = None
    if gender=='Female':
        shaped, stance = widen_female(shaped,donor_data,pose_frames,frame_point)
    changed, portrait = fit_portrait(shaped, native)
    preservation = verify_preservation(native, changed)
    return changed, dict(gender=gender, body_map=body, standing=plans,
                         arm_rest_calibration=arm_report, dedicated_hair_bones=sorted(hair),
                         female_shoulder_protraction_degrees=shoulder_sweep,
                         hair_motion='complete native hairstyle rest rotations and secondary motion',
                         native_male_neck_bones=sorted(neck),
                         male_neck_native_blend=neck_blend,
                         hair_clearance_world_x=clearance,
                         long_hair_drape=drape,
                         female_stance=stance,
                         native_face_ears_jaw=True, portrait=portrait, preservation=preservation,
                         input_sha256=digest(native), donor_sha256=digest(donor_data),
                         output_sha256=digest(changed))


def fit_portrait(changed, native):
    """Rigidly carry native portrait framing to the new resting head pose.

    HD cameras have nonzero spline offsets. Fit their actual primary points,
    while retaining every spline payload and the complete creation-camera record.
    """
    original, current = Model(native), Model(changed)
    camera = portrait_camera(native)
    out = bytearray(changed)
    points, fitted = {}, {}
    for track, base, name in ((16, 36, 'position'), (48, 68, 'target')):
        n, at = struct.unpack_from('<II', native, camera + track + 12)
        seq = original.standing[0] if n > 1 else 0
        offset = (0., 0., 0.)
        if seq < n:
            count, start = struct.unpack_from('<II', native, at + seq * 8)
            if count:
                offset = struct.unpack_from('<3f', native, start)
        position = struct.unpack_from('<3f', native, camera + base)
        point = tuple(a + b for a, b in zip(position, offset))
        transformed = head_point(current, head_point(original, point, inverse=True))
        struct.pack_into('<3f', out, camera + base, *(a - b for a, b in zip(transformed, offset)))
        points[name], fitted[name] = point, transformed
    distance = lambda p: math.sqrt(sum((a - b) ** 2 for a, b in zip(p['position'], p['target'])))
    if abs(distance(points) - distance(fitted)) > 1e-4:
        raise ValueError('Portrait correction changed zoom')
    count, at = struct.unpack_from('<II', native, 272)
    for i in range(count):
        record = at + i * 100
        if struct.unpack_from('<i', native, record)[0] != 0 and native[record:record + 100] != out[record:record + 100]:
            raise ValueError('Creation camera changed')
    return bytes(out), dict(camera_type=0, original=points, fitted=fitted,
                            zoom_preserved=True, creation_camera_unchanged=True)
