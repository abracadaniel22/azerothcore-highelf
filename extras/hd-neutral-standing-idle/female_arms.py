# SPDX-License-Identifier: GPL-2.0-only
"""Standing-only inward arm relaxation, keeping the accepted shoulder placement."""
import math
import struct

from neutral_lib.m2 import Model,inverse,multiply,pack_quaternion
from neutral_lib.portrait import rotate
from neutral_lib.preservation import verify_preservation
from neutral_lib.util import digest
from rig_space import arm_chain, sub, dot
from hd_models import pose_frames, frame_point


def settle_female_arms(data,degrees):
    if not 0<=degrees<=12:
        raise ValueError('Female arm relaxation must be between zero and twelve degrees')
    if degrees==0:return data,dict(degrees=0,changed=False)
    from hd_models import pose_frames
    model=Model(data)
    if set(model.standing)!={0,1,2,3}:raise ValueError('Expected four HD standing variants')
    roots=[model.keys.index(k) for k in (0,1)]
    shoulders=[model.keys.index(k) for k in (2,3)]
    chest=model.parents[shoulders[0]]
    if model.parents[shoulders[1]]!=chest or [model.parents[b] for b in roots]!=shoulders:
        raise ValueError('Unsupported female shoulder hierarchy')
    out=bytearray(data)
    def append(payload):
        out.extend(b'\0'*(-len(out)%4));at=len(out);out.extend(payload);return at
    for side,bone in enumerate(roots):
        header=model.bones+bone*88+36
        interpolation,global_sequence=struct.unpack_from('<Hh',data,header)
        if interpolation not in (0,1) or global_sequence!=-1:
            raise ValueError('Arm relaxation requires independent linear rotation channels')
        n,timestamps=struct.unpack_from('<II',data,header+4)
        nv,values=struct.unpack_from('<II',data,header+12)
        if n!=nv or n!=model.count:raise ValueError('Unexpected arm sequence wrappers')
        entries=bytearray(data[values:values+nv*8])
        theta=math.radians(degrees)*(-1 if side==0 else 1)
        for seq in model.standing.values():
            count,at=struct.unpack_from('<II',data,timestamps+seq*8)
            nc,_=struct.unpack_from('<II',data,values+seq*8)
            if not count or count!=nc:raise ValueError('Missing arm standing samples')
            times=struct.unpack_from('<%dI'%count,data,at)
            rotations=[]
            for time in times:
                frames=pose_frames(model,seq,time,{chest,shoulders[side]})
                axis=rotate(frames[chest][0],(1.,0.,0.))
                delta=tuple(v*math.sin(theta/2) for v in axis)+(math.cos(theta/2),)
                parent=frames[shoulders[side]][0]
                local_delta=multiply(inverse(parent),multiply(delta,parent))
                rotations.append(pack_quaternion(multiply(local_delta,model.sample(bone,36,seq,time))))
            struct.pack_into('<II',entries,seq*8,count,append(b''.join(rotations)))
        struct.pack_into('<II',out,header+12,nv,append(entries))
    changed=bytes(out)
    verify_preservation(data,changed)
    return changed,dict(degrees=degrees,changed=True,roots=roots,standing_variants=4,
        shoulder_position_unchanged=True,elbow_bend_and_arm_lengths_preserved=True,
        original_prefix_changes='two upper-arm rotation wrapper pointers only',
        input_sha256=digest(data),output_sha256=digest(changed))


# These operations reproduce the approved local B reference from original assets,
# then transfer only its right upper-arm/forearm rotations onto the current pose.
# Reference collarbone positions and the opposite arm are never installed.
def _straighten_reference(data,angle):
    model=Model(data);chest=model.parents[model.keys.index(2)]
    chains=[arm_chain(model,k,i) for k,i in ((0,13),(1,8))]
    needed={chest}|{b for c in chains for b in c}
    out=bytearray(data)
    def append(payload):
        out.extend(b'\0'*(-len(out)%4));at=len(out);out.extend(payload);return at
    def vectors(frames,chain):
        a,e,w=(frame_point(frames[b],model.pivots[b]) for b in chain)
        q=inverse(frames[chest][0])
        return rotate(q,sub(e,a)),rotate(q,sub(w,e))
    def projected(v,side):return math.atan2((1 if side==0 else -1)*v[1],-v[2])
    rest=pose_frames(model,model.standing[0],0,needed)
    reference=[sum(projected(v,side) for v in vectors(rest,c))/2 for side,c in enumerate(chains)]
    plans={}
    for seq in model.standing.values():
        count,at=struct.unpack_from('<II',data,model.bones+chains[0][0]*88+40)
        nt,offset=struct.unpack_from('<II',data,at+seq*8)
        times=struct.unpack_from('<%dI'%nt,data,offset)
        plans[seq]=(times,{})
        for side,(a,e,w) in enumerate(chains):
            samples={a:[],e:[]}
            for time in times:
                frames=pose_frames(model,seq,time,needed|{model.parents[a]})
                u,l=vectors(frames,(a,e,w));old_u=projected(u,side);old_l=projected(l,side)
                target=math.radians(angle)+(old_u+old_l)/2-reference[side]
                axis=rotate(frames[chest][0],(1.,0.,0.))
                def delta(theta):
                    theta*=1 if side==0 else -1
                    return tuple(v*math.sin(theta/2) for v in axis)+(math.cos(theta/2),)
                upper=multiply(delta(target-old_u),frames[a][0])
                lower=multiply(delta(target-old_l),frames[e][0])
                samples[a].append(pack_quaternion(multiply(inverse(frames[model.parents[a]][0]),upper)))
                samples[e].append(pack_quaternion(multiply(inverse(upper),lower)))
            for bone,values in samples.items():plans[seq][1][bone]=b''.join(values)
    for bone in [b for c in chains for b in c[:2]]:
        header=model.bones+bone*88+36
        n,at=struct.unpack_from('<II',data,header+12);entries=bytearray(data[at:at+n*8])
        for seq,(times,values) in plans.items():
            nc,_=struct.unpack_from('<II',entries,seq*8)
            if nc!=len(times):raise ValueError('Arm track time grids differ')
            struct.pack_into('<II',entries,seq*8,nc,append(values[bone]))
        struct.pack_into('<II',out,header+12,n,append(entries))
    result=bytes(out);verify_preservation(data,result);return result



def _transfer_right_arm(current,reference):
    old,source=Model(current),Model(reference)
    if old.parents!=source.parents or old.pivots!=source.pivots:raise ValueError('Rig mismatch')
    arm,elbow,wrist=arm_chain(old,1,8)  # key 1: anatomical right, viewer's left
    parent=old.parents[arm]
    out=bytearray(current)
    def append(data):
        out.extend(b'\0'*(-len(out)%4));at=len(out);out.extend(data);return at
    for bone in (arm,elbow):
        header=old.bones+bone*88+36
        n,at=struct.unpack_from('<II',current,header+12);entries=bytearray(current[at:at+n*8])
        _,times_at=struct.unpack_from('<II',current,header+4)
        for variant,seq in old.standing.items():
            source_seq=source.standing[variant]
            if old.duration(seq)!=source.duration(source_seq):raise ValueError('Clip timing mismatch')
            count,offset=struct.unpack_from('<II',current,times_at+seq*8)
            times=struct.unpack_from('<%dI'%count,current,offset)
            values=[]
            for time in times:
                reference_frames=pose_frames(source,source_seq,time,{arm,elbow})
                parent_q=pose_frames(old,seq,time,{parent})[parent][0] if bone==arm else reference_frames[arm][0]
                values.append(pack_quaternion(multiply(inverse(parent_q),reference_frames[bone][0])))
            struct.pack_into('<II',entries,seq*8,count,append(b''.join(values)))
        struct.pack_into('<II',out,header+12,n,append(entries))
    result=bytes(out);verify_preservation(current,result)
    allowed={i for bone in (arm,elbow) for i in range(old.bones+bone*88+48,old.bones+bone*88+56)}
    if any(a!=b and i not in allowed for i,(a,b) in enumerate(zip(current,result))):
        raise ValueError('A model byte outside the two rotation-wrapper pointers changed')
    new=Model(result)
    needed={arm,elbow,wrist,old.keys.index(2),old.keys.index(3)}
    longest=0.
    length=lambda v:math.sqrt(dot(v,v))
    for variant,seq in old.standing.items():
        for time in list(range(0,old.duration(seq),33))+[old.duration(seq)]:
            a=pose_frames(old,seq,time,needed);b=pose_frames(new,seq,time,needed)
            r=pose_frames(source,source.standing[variant],time,{arm,elbow,wrist})
            p={i:frame_point(a[i],old.pivots[i]) for i in needed};q={i:frame_point(b[i],new.pivots[i]) for i in needed}
            s={i:frame_point(r[i],source.pivots[i]) for i in (arm,elbow,wrist)}
            for fixed in (arm,old.keys.index(2),old.keys.index(3)):
                if length(sub(p[fixed],q[fixed]))>.00001:raise ValueError('Shoulder position changed')
            for first,last in ((arm,elbow),(elbow,wrist)):
                longest=max(longest,abs(length(sub(p[last],p[first]))-length(sub(q[last],q[first]))))
                if length(sub(sub(q[last],q[first]),sub(s[last],s[first])))>.0001:
                    raise ValueError('Right arm does not reproduce B relative to its current shoulder')
    return result,dict(side='anatomical right / image left',upper_arm_bone=arm,forearm_bone=elbow,
        wrist_bone=wrist,maximum_limb_length_change=longest,standing_variants_checked=4,
        current_shoulders_and_left_arm_preserved=True,rest_mesh_vertices_and_weights_unchanged=True,
        nonstanding_animations_preserved=True)



def correct_female_right_arm(current,native,donor,skins):
    import json
    from hd_models import transform, PROFILE
    settings=json.loads(PROFILE.read_text())['models']['Female']
    reference_settings=dict(settings)
    reference=settings['right_arm_reference']
    reference_settings.update({key:reference[key] for key in
        ('shoulder_protraction_degrees','shoulder_plane_fraction')})
    angle=reference['arm_slant_degrees']
    if not 0<=angle<=12:
        raise ValueError('Reference arm slant must be between zero and twelve degrees')
    base,_=transform(native,donor,'Female',skins,profile=reference_settings)
    reference_model=_straighten_reference(base,angle)
    changed,report=_transfer_right_arm(current,reference_model)
    report.update(reference=dict(reference),input_sha256=digest(current),output_sha256=digest(changed))
    return changed,report
