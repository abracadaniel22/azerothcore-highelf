# SPDX-License-Identifier: GPL-2.0-only
"""Carry the target Blood Elf's native Stop hair pose into its neutral idle."""
import math
import struct
from neutral_lib.m2 import Model, IDENTITY, inverse, multiply, interpolate, pack_quaternion
from neutral_lib.portrait import rotate
from rig_space import sub
from torso_surface import torso_surface


def carried_stop_frame(stop_frames,current_frames,bone,weight,head=41,chest=21):
    q,t=stop_frames[bone]
    carried=[]
    for anchor in (chest,head):
        sq,st=stop_frames[anchor]
        cq,ct=current_frames[anchor]
        relative=rotate(inverse(sq),sub(t,st))
        carried.append((multiply(cq,multiply(inverse(sq),q)),
                        tuple(a+b for a,b in zip(rotate(cq,relative),ct))))
    cq,ct=carried[0];hq,ht=carried[1]
    return interpolate(cq,hq,weight),tuple(a*(1-weight)+b*weight for a,b in zip(ct,ht))


def stop_hair(data,native,hair,skins,pose_frames,frame_point,gender='Male'):
    old,source=Model(data),Model(native)
    matches=[i for i in range(source.count)
             if struct.unpack_from('<HH',native,source.animations+i*64)==(3,0)]
    if len(matches)!=1:raise ValueError('Expected one native Stop sequence')
    stop=matches[0]
    flags=struct.unpack_from('<I',native,source.animations+stop*64+12)[0]
    if not flags&0x20 or flags&0x40:raise ValueError('Stop must have internal independent tracks')
    head=source.keys.index(6)
    if gender=='Male':
        chest=21
        roots={55,56,58,80,90,96,97}
        front_roots={56,58,80,96}
    elif gender=='Female':
        chest=16
        roots={51,56,69,73,74,77}
        front_roots={69,74}
    else:raise ValueError('Unsupported Stop hair profile')
    selected=set()
    front=set()
    for bone in hair:
        root=bone
        while source.parents[root]!=head:root=source.parents[root]
        if root in roots:selected.add(bone)
        if root in front_roots:front.add(bone)
    needed=selected|{head,chest}
    stop_frames=pose_frames(source,stop,0,needed)
    stand0=pose_frames(source,source.standing[0],0,needed)
    head_height=frame_point(stop_frames[head],source.pivots[head])[2]
    weights={}
    for b in selected:
        height=frame_point(stop_frames[b],source.pivots[b])[2]
        distance=max(0.,min(1.,(head_height-height)/.24))
        weight=1-distance*distance*(3-2*distance)
        if source.parents[b]==head:weight=1.
        weights[b]=weight
    # The carry must reproduce Stop exactly when both anchors are in Stop.
    identity_error=0.
    for b in selected:
        q,t=carried_stop_frame(stop_frames,stop_frames,b,weights[b],head,chest)
        identity_error=max(identity_error,max(abs(a-c) for a,c in zip(t,stop_frames[b][1])))
        if abs(sum(a*c for a,c in zip(q,stop_frames[b][0])))<.999999:raise ValueError('Stop frame carry rotates its source')
    if identity_error>1e-8:raise ValueError('Stop frame carry moves its source')
    # Calibrate a small, fixed placement offset only where the accepted pose
    # has room. This is a rest-only query, never an animated raycast branch.
    reference=pose_frames(old,old.standing[0],0,needed)
    axis=rotate(reference[chest][0],(1.,0.,0.))
    insets={b:0. for b in front}
    surface=None
    if gender=='Male':
        surface,_=torso_surface(data,next(iter(skins.values())),pose_frames,frame_point)
    for b in sorted(front):
        if surface is None:continue
        maximum=.025*(1-weights[b])
        q,t=carried_stop_frame(stop_frames,reference,b,weights[b],head,chest)
        point=frame_point((q,t),old.pivots[b])
        bounds=surface(point[1],min(1.78,max(1.2,point[2])))
        safe=max(0.,point[0]-bounds[1]-.035)/max(.5,axis[0])
        inset=min(maximum,safe)
        parent=old.parents[b]
        inset=min(inset,insets.get(parent,0.)+.0125)
        insets[b]=inset
    back_offsets={}
    if gender=='Female':
        for b in sorted(selected-front):
            height=frame_point(stop_frames[b],source.pivots[b])[2]
            depth=max(0.,min(1.,(head_height-height)/.14))
            offset=.040*depth*depth*(3-2*depth)
            if source.parents[b]==head:offset=0.
            back_offsets[b]=offset
    replacements={};reference_targets={}
    for variant,seq in old.standing.items():
        duration=old.duration(seq)
        times=list(range(0,duration,33))+[duration]
        samples={b:{16:[],36:[]} for b in selected}
        for time in times:
            actual=pose_frames(old,seq,time,needed)
            current=dict(actual)
            phase=time/duration
            native_time=phase*source.duration(source.standing[0])
            motion=pose_frames(source,source.standing[0],native_time,needed)
            strength=.20*math.sin(math.pi*phase)**2
            for b in sorted(selected):
                q,t=carried_stop_frame(stop_frames,actual,b,weights[b],head,chest)
                rest_position=frame_point((q,t),old.pivots[b])
                # Add only gentle, cyclic secondary motion, never the native
                # Stand's fixed slanted rest compensation or raycast fitting.
                mq,mt=motion[head];rq,rt=stand0[head]
                moving_q=multiply(inverse(mq),motion[b][0])
                resting_q=multiply(inverse(rq),stand0[b][0])
                delta=interpolate(IDENTITY,multiply(moving_q,inverse(resting_q)),strength)
                aq,at=actual[head]
                world_delta=multiply(aq,multiply(delta,inverse(aq)))
                q=multiply(world_delta,q)
                moving_p=rotate(inverse(mq),sub(frame_point(motion[b],source.pivots[b]),mt))
                resting_p=rotate(inverse(rq),sub(frame_point(stand0[b],source.pivots[b]),rt))
                shift=rotate(aq,tuple((a-c)*strength for a,c in zip(moving_p,resting_p)))
                position=tuple(a+c for a,c in zip(rest_position,shift))
                if b in front:
                    # Placement-only refinement of the accepted Stop shape.
                    # Taper to zero at the scalp and carry the inset with the
                    # chest, preserving rotations and the existing sway.
                    inset=rotate(actual[chest][0],(-insets[b],0.,0.))
                    position=tuple(a+c for a,c in zip(position,inset))
                if b in back_offsets:
                    # Female long-back clearance only: keep Stop rotations,
                    # taper out from the scalp and follow the chest frame.
                    shift=rotate(actual[chest][0],(-back_offsets[b],0.,0.))
                    position=tuple(a+c for a,c in zip(position,shift))
                parent=old.parents[b];pq,pt=current[parent]
                local=multiply(inverse(pq),q)
                translation=rotate(inverse(pq),sub(position,frame_point(current[parent],old.pivots[b])))
                current[b]=(q,sub(position,rotate(q,old.pivots[b])))
                samples[b][16].append(struct.pack('<3f',*translation))
                samples[b][36].append(pack_quaternion(local))
                if variant==0 and time==0:reference_targets[b]=position
        for b,fields in samples.items():
            for field,values in fields.items():
                replacements.setdefault(old.bones+b*88+field,{})[seq]=(times,b''.join(values))
    out=bytearray(data)
    def append(payload):
        out.extend(b'\0'*(-len(out)%4));offset=len(out);out.extend(payload);return offset
    for header,sequences in replacements.items():
        for block in (4,12):
            count,offset=struct.unpack_from('<II',data,header+block)
            if count!=old.count:raise ValueError('Unexpected standing track table')
            array=bytearray(data[offset:offset+count*8])
            for seq,(times,values) in sequences.items():
                raw=struct.pack('<%dI'%len(times),*times) if block==4 else values
                struct.pack_into('<II',array,seq*8,len(times),append(raw))
            struct.pack_into('<II',out,header+block,count,append(array))
    return bytes(out),dict(gender=gender,bones=sorted(selected),roots=sorted(roots),reference_targets=reference_targets,
        reference_animation_id=3,reference_sequence=stop,reference_time=0,
        reference_duration=source.duration(stop),stop_self_carry_error=identity_error,
        head_attachment_weights=weights,secondary_motion_strength=.20,
        front_chest_inset=max(insets.values()),front_inset_bones=sorted(front),front_chest_offsets=insets,
        back_clearance_offsets=back_offsets,
        ponytails_preserved=True,first_link_rotations_preserved=[],
        motion='native target Stop pose; smooth head-to-chest carry and cyclic subdued secondary motion')
