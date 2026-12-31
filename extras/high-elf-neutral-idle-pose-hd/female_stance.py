# SPDX-License-Identifier: GPL-2.0-only
"""Widen only female Stand legs, preserving ankle height and foot orientation."""
import math
import struct
from neutral_lib.m2 import Model, inverse, multiply, pack_quaternion
from neutral_lib.portrait import rotate
from rig_space import align, sub


def length(v):return math.sqrt(sum(x*x for x in v))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def scale(a,s):return tuple(x*s for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))


def widen_female(data,donor_data,pose_frames,frame_point):
    old,donor=Model(data),Model(donor_data)
    selected={6,8,12,13,14,15,19,20}
    if [old.parents[b] for b in (6,8,13,14,19,20)]!=[2,2,6,8,13,14]:
        raise ValueError('Unsupported female leg hierarchy')
    ratio=old.pivots[1][2]/donor.pivots[1][2]
    fore_aft_limit=.030
    reach_margin=.0005
    plans=[]
    for variant,seq in old.standing.items():
        duration=old.duration(seq);times=list(range(0,duration,33))+[duration]
        for time in times:
            actual=pose_frames(old,seq,time,selected)
            points={b:frame_point(actual[b],old.pivots[b]) for b in selected}
            dseq=donor.standing[variant]
            df=pose_frames(donor,dseq,time*donor.duration(dseq)/duration,{27,28})
            width=abs(frame_point(df[28],donor.pivots[28])[1]-frame_point(df[27],donor.pivots[27])[1])*ratio
            center=(points[19][1]+points[20][1])/2
            plans.append(dict(seq=seq,time=time,times=times,frames=actual,points=points,
                              desired={19:center-width/2,20:center+width/2},desired_width=width))
    def fits(gain):
        for plan in plans:
            p=plan['points']
            for hip,knee,foot in ((6,13,19),(8,14,20)):
                center=(p[19][1]+p[20][1])/2
                y=center+(plan['desired'][foot]-center)*gain
                maximum=length(sub(p[knee],p[hip]))+length(sub(p[foot],p[knee]))
                reach=(maximum-reach_margin)**2-(y-p[hip][1])**2-(p[foot][2]-p[hip][2])**2
                if reach<0:return False
                allowed=math.sqrt(reach)
                x=max(p[hip][0]-allowed,min(p[hip][0]+allowed,p[foot][0]))
                if abs(x-p[foot][0])>fore_aft_limit+1e-8:return False
        return True
    lo,hi=0.,1.
    for plan in plans:
        p=plan['points'];center=(p[19][1]+p[20][1])/2
        for hip,knee,foot in ((6,13,19),(8,14,20)):
            maximum=length(sub(p[knee],p[hip]))+length(sub(p[foot],p[knee]))-reach_margin
            dx=max(0.,abs(p[foot][0]-p[hip][0])-fore_aft_limit)
            side_reach=math.sqrt(max(0.,maximum*maximum-dx*dx-(p[foot][2]-p[hip][2])**2))
            coefficient=plan['desired'][foot]-center
            a=(p[hip][1]-side_reach-center)/coefficient
            b=(p[hip][1]+side_reach-center)/coefficient
            lo=max(lo,min(a,b));hi=min(hi,max(a,b))
    if hi<=lo:raise ValueError('No common reachable donor-relative stance')
    gain=lo+(hi-lo)*.95
    if not fits(gain):raise ValueError('Donor-relative stance exceeds leg reach')
    if gain<.1:raise ValueError('Insufficient female leg reach for a meaningful wider stance')
    samples={};widths=[];maximum_length_error=0.;maximum_fore_aft_shift=0.
    for plan in plans:
        seq,time=plan['seq'],plan['time'];actual,p=plan['frames'],plan['points']
        targets={};rotations={}
        center=(p[19][1]+p[20][1])/2
        for hip,knee,aux,foot in ((6,13,12,19),(8,14,15,20)):
            upper=length(sub(p[knee],p[hip]));lower=length(sub(p[foot],p[knee]))
            y=center+(plan['desired'][foot]-center)*gain
            available=math.sqrt(max(0.,(upper+lower-reach_margin)**2-(y-p[hip][1])**2-(p[foot][2]-p[hip][2])**2))
            x=max(p[hip][0]-available,min(p[hip][0]+available,p[foot][0]))
            maximum_fore_aft_shift=max(maximum_fore_aft_shift,abs(x-p[foot][0]))
            ankle=(x,y,p[foot][2])
            axis=sub(ankle,p[hip]);distance=length(axis);axis=scale(axis,1/distance)
            along=(upper*upper-lower*lower+distance*distance)/(2*distance)
            height=math.sqrt(max(0.,upper*upper-along*along))
            guide=add(p[knee],(0.,(ankle[1]-p[foot][1])*.5,0.))
            bend=sub(guide,add(p[hip],scale(axis,dot(sub(guide,p[hip]),axis))))
            if length(bend)<1e-7:bend=sub((1.,0.,0.),scale(axis,axis[0]))
            bend=scale(bend,1/length(bend))
            kn=add(add(p[hip],scale(axis,along)),scale(bend,height))
            thigh_delta=align(sub(p[knee],p[hip]),sub(kn,p[hip]))
            calf_delta=align(sub(p[foot],p[knee]),sub(ankle,kn))
            targets[hip]=p[hip];targets[knee]=kn;targets[aux]=add(kn,rotate(thigh_delta,sub(p[aux],p[knee])));targets[foot]=ankle
            rotations[hip]=multiply(thigh_delta,actual[hip][0])
            rotations[knee]=multiply(calf_delta,actual[knee][0])
            rotations[aux]=multiply(calf_delta,actual[aux][0])
            rotations[foot]=actual[foot][0]
            maximum_length_error=max(maximum_length_error,abs(length(sub(kn,p[hip]))-upper),abs(length(sub(ankle,kn))-lower))
        current=dict(actual)
        for b in sorted(selected):
            parent=old.parents[b];pq,pt=current[parent]
            q=rotations[b];position=targets[b]
            local=multiply(inverse(pq),q)
            translation=rotate(inverse(pq),sub(position,frame_point(current[parent],old.pivots[b])))
            current[b]=(q,sub(position,rotate(q,old.pivots[b])))
            samples.setdefault((b,16,seq),[]).append(struct.pack('<3f',*translation))
            samples.setdefault((b,36,seq),[]).append(pack_quaternion(local))
        widths.append(dict(sequence=seq,time=time,before=abs(p[20][1]-p[19][1]),
                           after=abs(targets[20][1]-targets[19][1]),scaled_donor=plan['desired_width']))
    replacements={}
    for (bone,field,seq),values in samples.items():
        times=list(range(0,old.duration(seq),33))+[old.duration(seq)]
        replacements.setdefault(old.bones+bone*88+field,{})[seq]=(times,b''.join(values))
    out=bytearray(data)
    def append(payload):
        out.extend(b'\0'*(-len(out)%4));offset=len(out);out.extend(payload);return offset
    for header,sequences in replacements.items():
        for block in (4,12):
            count,offset=struct.unpack_from('<II',data,header+block)
            if count!=old.count:raise ValueError('Unexpected female leg track table')
            array=bytearray(data[offset:offset+count*8])
            for seq,(times,values) in sequences.items():
                raw=struct.pack('<%dI'%len(times),*times) if block==4 else values
                struct.pack_into('<II',array,seq*8,len(times),append(raw))
            struct.pack_into('<II',out,header+block,count,append(array))
    return bytes(out),dict(bones=sorted(selected),donor_width_fraction=gain,scale_ratio=ratio,
        reference_ankle_width=widths[0],max_segment_length_error=maximum_length_error,
        max_fore_aft_shift=maximum_fore_aft_shift,fore_aft_limit=fore_aft_limit,
        ankle_heights_and_foot_rotations_preserved=True)
