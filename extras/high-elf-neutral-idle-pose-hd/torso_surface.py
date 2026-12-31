# SPDX-License-Identifier: GPL-2.0-only
"""Sample the pinned target torso's skinned surface; standard library only."""
import struct
from neutral_lib.m2 import Model
from neutral_lib.portrait import rotate


def torso_surface(data, skin, pose_frames, frame_point):
    model=Model(data)
    _,vo=struct.unpack_from('<II',data,60)
    n,at=struct.unpack_from('<II',skin,4)
    indices=struct.unpack_from('<%dH'%n,skin,at)
    _,bo=struct.unpack_from('<II',skin,20)
    nt,to=struct.unpack_from('<II',skin,12)
    triangles=struct.unpack_from('<%dH'%nt,skin,to)
    nl,lo=struct.unpack_from('<II',data,120)
    lookup=struct.unpack_from('<%dH'%nl,data,lo)
    ns,so=struct.unpack_from('<II',skin,28)
    raw={}
    faces=[]
    for section in range(ns):
        sid,level,start,length,ts,tc,bc,palette,inf,center=struct.unpack_from('<10H',skin,so+section*48)
        if sid!=0:continue
        for vertex in range(start,start+length):
            offset=vo+indices[vertex]*48
            point=struct.unpack_from('<3f',data,offset)
            if not 1.15<point[2]<1.83:continue
            weights=struct.unpack_from('<4B',data,offset+12)
            local=struct.unpack_from('<4B',skin,bo+vertex*4)
            raw[vertex]=(point,[(lookup[palette+b],w/255.) for b,w in zip(local,weights) if w])
        for i in range(ts,ts+tc,3):
            face=triangles[i:i+3]
            if all(v in raw for v in face):faces.append(face)
    needed={bone for point,weights in raw.values() for bone,weight in weights}
    frames=pose_frames(model,model.standing[0],0,needed)
    vertices={}
    for index,(point,weights) in raw.items():
        p=[0.,0.,0.]
        for bone,weight in weights:
            transformed=frame_point(frames[bone],point)
            for j in range(3):p[j]+=weight*transformed[j]
        vertices[index]=p
    projected=[]
    for face in faces:
        a,b,c=[vertices[v] for v in face]
        u=[x-y for x,y in zip(b,a)];v=[x-y for x,y in zip(c,a)]
        den=u[1]*v[2]-u[2]*v[1]
        if abs(den)>1e-9:projected.append((a,u,v,den))
    def raw_sample(y,z):
        xs=[]
        for a,u,v,den in projected:
            dy,dz=y-a[1],z-a[2]
            s=(dy*v[2]-dz*v[1])/den;t=(u[1]*dz-u[2]*dy)/den
            if s>=0 and t>=0 and s+t<=1:xs.append(a[0]+s*u[0]+t*v[0])
        result=(min(xs),max(xs)) if len(xs)>=2 else None
        return result
    if not projected:raise ValueError('No target torso surface available')
    # Rays outside the torso can hit a single shoulder/arm surface or miss.
    # Never switch directly from that result to the centre ray during motion.
    # Build a continuous central-torso grid, with lateral clamping and bilinear
    # interpolation. Incomplete side samples inherit the central envelope.
    ys=(-.10,0.,.10)
    zs=[1.20+i*.01 for i in range(59)]
    grid=[]
    centres=[raw_sample(0.,z) for z in zs]
    valid=[i for i,c in enumerate(centres) if c is not None]
    if not valid:raise ValueError('Target central torso surface is incomplete')
    for iz,z in enumerate(zs):
        centre=centres[iz]
        if centre is None:
            before=max((i for i in valid if i<iz),default=valid[0])
            after=min((i for i in valid if i>iz),default=valid[-1])
            f=(iz-before)/(after-before) if after!=before else 0.
            centre=tuple(a*(1-f)+b*f for a,b in zip(centres[before],centres[after]))
        row=[]
        for y in ys:
            bounds=raw_sample(y,z)
            # Guard against an arm/single-side silhouette being mistaken for
            # the central front/back surface near the edge of the torso.
            if bounds is None or bounds[0]>=centre[1] or bounds[1]<=centre[0]:bounds=centre
            row.append(bounds)
        grid.append(row)
    def sample(y,z):
        y=max(ys[0],min(ys[-1],y));z=max(zs[0],min(zs[-1],z))
        iy=0 if y<=0 else 1
        iz=min(len(zs)-2,max(0,int((z-zs[0])/.01)))
        fy=(y-ys[iy])/.10;fz=(z-zs[iz])/.01
        result=[]
        for axis in (0,1):
            a=grid[iz][iy][axis]*(1-fy)+grid[iz][iy+1][axis]*fy
            b=grid[iz+1][iy][axis]*(1-fy)+grid[iz+1][iy+1][axis]*fy
            result.append(a*(1-fz)+b*fz)
        return tuple(result)
    return sample,len(projected)
