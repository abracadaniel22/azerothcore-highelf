# SPDX-License-Identifier: GPL-2.0-only
"""Optional NPC-style face eye sets, built only from the recipient's pinned HD assets."""
import colorsys
import json
import math
from pathlib import Path

from .appearance import blue_faces
from .eye_textures import decode, encode
from neutral_lib.dbc import Dbc
from neutral_lib.util import digest

PROFILE = Path(__file__).with_name('npc-eye-profile.json')
FEMALE_DONOR = 'Character/BloodElf/Female/BloodElfFemaleSkin00_101.blp'
MALE_DONOR = 'Character/BloodElf/Male/BloodElfMaleSkin00_101.blp'

def _male_native(upper,lower,donor):
    uw,uh,up=decode(upper);lw,lh,low=decode(lower)
    assert (uw,uh,lw,lh)==(256,64,256,128)
    before=up+low;out=list(before)
    # Match skin tone for any pale NPC skin revealed where the DK's extra cyan
    # paint extended beyond the native male eye. Eyebrows/dark lid lines are not masked.
    anchors=[y*256+x for y in range(23,29) for x in range(112,138)]
    delta=[round(sum(before[i][c]-donor[i][c] for i in anchors)/len(anchors)) for c in range(3)]
    surround=[];iris=[]
    for y in range(192):
        for x in range(256):
            i=y*256+x;target=before[i]
            # Full face atlas eye openings straddle the Upper/Lower split.
            opening=(94<=x<=139 or 171<=x<=209) and 47<=y<=80
            if opening:
                excess=min(target[1],target[2])-target[0]
                if excess>6:
                    alpha=min(1.,(excess-6)/18)
                    color=donor[i]
                    native_cyan=min(color[1],color[2])-color[0]>8
                    rgb=tuple(color[c] if native_cyan else max(0,min(255,color[c]+delta[c])) for c in range(3))
                    new=tuple(round(target[c]*(1-alpha)+rgb[c]*alpha) for c in range(3))+(target[3],)
                    if new!=target:out[i]=new;surround.append(i)
            # Use the male NPC's own iris directly at matching atlas coordinates.
            distance=math.hypot(x-28.,y-164.)
            if distance<29:
                alpha=max(0.,min(1.,29-distance));alpha=alpha*alpha*(3-2*alpha)
                color=donor[i]
                new=tuple(round(target[c]*(1-alpha)+color[c]*alpha) for c in range(3))+(target[3],)
                if new!=target:out[i]=new;iris.append(i)
    assert surround and iris
    allowed=set(surround)|set(iris)
    assert all(before[i]==out[i] for i in range(len(before)) if i not in allowed)
    return out[:256*64],out[256*64:],dict(eye_surround_pixels=len(surround),iris_pixels=len(iris),skin_match_delta=delta)


def _sample(pixels,w,h,x,y):
    x=max(0,min(w-1,x));y=max(0,min(h-1,y));x0=int(x);y0=int(y);x1=min(w-1,x0+1);y1=min(h-1,y0+1)
    a=x-x0;b=y-y0
    return tuple(round((1-a)*(1-b)*pixels[y0*w+x0][c]+a*(1-b)*pixels[y0*w+x1][c]
                       +(1-a)*b*pixels[y1*w+x0][c]+a*b*pixels[y1*w+x1][c]) for c in range(4))


def _male_violet(upper,lower,donor):
    before=upper+lower;out=list(before);dw,dh,dp=donor
    for y in range(192):
        for x in range(256):
            i=y*256+x;old=before[i]
            if ((94<=x<=139 or 171<=x<=209) and 47<=y<=80 and min(old[1],old[2])-old[0]>6):
                # Match native male eye-surround hue to the violet iris so the
                # former cyan fringe does not return in the second face bank.
                h,s,v=colorsys.rgb_to_hsv(*(c/255 for c in old[:3]))
                rgb=colorsys.hsv_to_rgb(.68,min(s,.65)*.7,v)
                out[i]=tuple(round(c*255) for c in rgb)+(old[3],)
            radius=math.hypot(x-28.,y-164.)
            if radius<29:
                alpha=max(0.,min(1.,29-radius));alpha=alpha*alpha*(3-2*alpha)
                color=_sample(dp,dw,dh,31.5+(x-28.)*25/29,347.5+(y-164.)*25/29)
                out[i]=tuple(round(old[c]*(1-alpha)+color[c]*alpha) for c in range(3))+(old[3],)
    return out[:256*64],out[256*64:]


def _female_upper(original,donor,donor_sex):
    w,h,pixels=decode(original);assert (w,h)==(256,64)
    dw,dh,dp=donor;out=list(pixels)
    cx,cy,scale=(31.5,347.5,1.) if donor_sex=='Female' else (28.,484.,29/25)
    for y in range(h):
        for x in range(w):
            radius=math.hypot(x-31.5,y-27.5)
            if radius>=25:continue
            alpha=max(0.,min(1.,25-radius));alpha=alpha*alpha*(3-2*alpha)
            color=_sample(dp,dw,dh,cx+(x-31.5)*scale,cy+(y-27.5)*scale)
            before=pixels[y*w+x]
            out[y*w+x]=tuple(round(before[c]*(1-alpha)+color[c]*alpha) for c in range(3))+(before[3],)
    assert all(out[i]==pixels[i] for i in range(w*h) if math.hypot(i%w-31.5,i//w-27.5)>=25)
    return out


def load_assets(read):
    """Validate every locally supplied donor/face texture before building."""
    profile=json.loads(PROFILE.read_text(encoding='utf8'))
    if profile.get('format')!=1:
        raise ValueError('Unsupported NPC-eye profile')
    result={}
    for name,expected in sorted(profile['inputs'].items()):
        data=read(name)
        if digest(data)!=expected:
            raise ValueError('Unsupported NPC-eye texture fingerprint: '+name)
        decode(data)
        result[name]=data
    return result


def _tables(client_bytes,server_bytes):
    client,counts=blue_faces(client_bytes)
    server,_=blue_faces(server_bytes)
    ct,st=Dbc(client),Dbc(server)
    ck,sk=ct.keyed(),st.keyed()
    for table in (ct,st):
        for sex in (0,1):
            if any(table.u(r,1)==12 and table.u(r,2)==sex and table.u(r,3)==1
                   and 20<=table.u(r,8)<30 for r in table.rows):
                raise ValueError('NPC-eye face slots already exist; roll back the previous appearance extra first')
            for skin in range(10):
                rows=[r for r in table.rows if table.u(r,1)==12 and table.u(r,2)==sex
                      and table.u(r,3)==1 and table.u(r,9)==skin and table.u(r,7)&1]
                if len(rows)!=10 or {table.u(r,8) for r in rows}!=set(range(10,20)):
                    raise ValueError('NPC eyes require the supported ten natural-skin face styles')
    for identity,row in ck.items():
        if ct.u(row,1)==12 and ct.u(row,3)==1 and ct.u(row,9)<10 and ct.u(row,7)&1:
            if identity not in sk or any(ct.u(row,f)!=st.u(sk[identity],f) for f in (0,1,2,3,7,8,9)):
                raise ValueError('NPC-eye client/server face metadata differs')
    return ct,st,counts


def check_tables(client_bytes,server_bytes):
    _tables(client_bytes,server_bytes)
    return dict(faces_per_natural_skin=20,natural_skin_tones=10,genders=2)


def build(client_bytes,server_bytes,assets,progress=None,renderer=None,profile_path=None,texture_encoder=None):
    """Add twenty calibrated face choices per gender; leave body palettes alone."""
    profile=json.loads((profile_path or PROFILE).read_text(encoding='utf8'))
    faces=profile.get('source_face_indices',list(range(10,20)))
    expected_added=2*10*len(faces)
    expected_choices=set(range(10,20))|{f+10 for f in faces}
    ct,st,blue_counts=_tables(client_bytes,server_bytes)
    cbefore=[bytes(r) for r in ct.rows]
    sbefore=[bytes(r) for r in st.rows]
    sk=st.keyed()
    next_id=max(max(ct.keyed()),max(sk))+1
    id_range=profile.get('new_face_id_range')
    available=None
    if id_range:
        used=set(ct.keyed())|set(sk)
        free=[i for i in range(*id_range) if i not in used]
        if len(free)<expected_added:
            raise ValueError('Not enough free selectable face record IDs')
        available=iter(free)
    if renderer is None:
        native_male=decode(assets[MALE_DONOR])
        mw,mh,mp=native_male
        male_donor=[mp[y*mw+x] for y in range(320,512) for x in range(256)]
        female_donor=decode(assets[FEMALE_DONOR])
    payloads={}
    changed=set()
    added_c=[]
    added_s=[]

    def set_paths(table,row,paths):
        for field,path in paths.items():
            table.set(row,field,table.string(path.replace('/','\\')))

    for sex,gender in ((0,'Male'),(1,'Female')):
        for face in faces:
            selected=[r for r in ct.rows if ct.u(r,1)==12 and ct.u(r,2)==sex and ct.u(r,3)==1
                      and ct.u(r,8)==face and ct.u(r,9)<10 and ct.u(r,7)&1]
            for row in sorted(selected,key=lambda r:ct.u(r,9)):
                skin=ct.u(row,9)
                identity=ct.u(row,0)
                sr=sk[identity]
                parts=('Lower','Upper') if sex==0 else tuple(profile.get('female_face_parts',['Upper']))
                originals={4 if part=='Lower' else 5:
                    'Character/BloodElf/'+gender+'/BloodElf'+gender+'Face'+part+'%02d_%02d.blp'%(face,skin)
                    for part in parts}
                for field,name in originals.items():
                    route=ct.text(ct.u(row,field)).replace('\\','/')
                    aliases=[name]
                    if profile.get('allow_high_elf_source_paths'):
                        aliases.append(name.replace('BloodElf','HighElf'))
                    if route not in aliases:
                        raise ValueError('NPC-eye source face routing has been customized: '+name)
                if renderer is not None:
                    banks=renderer(sex,originals,assets)
                elif sex==0:
                    up,low,_=_male_native(assets[originals[5]],assets[originals[4]],male_donor)
                    alt_up,alt_low=_male_violet(up,low,female_donor)
                    banks=(('MaleNPC',{4:low,5:up}),('FemaleNPC',{4:alt_low,5:alt_up}))
                else:
                    up=_female_upper(assets[originals[5]],female_donor,'Female')
                    alt_up=_female_upper(assets[originals[5]],native_male,'Male')
                    banks=(('FemaleNPC',{5:up}),('MaleNPC',{5:alt_up}))
                targets=[]
                for bank,images in banks:
                    paths={}
                    for field,pixels in images.items():
                        circle=(31.5,27.5,25.) if (renderer is None and sex==1 and bank=='FemaleNPC'
                            and face in profile['female_native_circle_palette_faces']) else None
                        data,_=(texture_encoder or encode)(assets[originals[field]],pixels,circle=circle)
                        target='Character/HighElf/'+gender+'/EyeSets/'+bank+'/'+Path(originals[field]).name
                        if target in payloads:
                            raise ValueError('Duplicate NPC-eye output texture')
                        payloads[target]=data
                        paths[field]=target
                    targets.append(paths)
                extra=bytearray(row)
                server_extra=bytearray(sr)
                if available is not None:
                    next_id=next(available)
                set_paths(ct,row,targets[0])
                set_paths(st,sr,targets[0])
                for table,new in ((ct,extra),(st,server_extra)):
                    table.set(new,0,next_id)
                    table.set(new,8,face+10)
                    set_paths(table,new,targets[1])
                added_c.append(extra)
                added_s.append(server_extra)
                changed.add(identity)
                next_id+=1
            if progress:
                progress(gender,face-9)
    ct.rows.extend(added_c)
    st.rows.extend(added_s)
    for table,before in ((ct,cbefore),(st,sbefore)):
        for old,new in zip(before,table.rows):
            if table.u(old,0) in changed:
                fields=(4,5) if table.u(old,2)==0 else tuple(4 if p=='Lower' else 5 for p in profile.get('female_face_parts',['Upper']))
                if any(old[i]!=new[i] for i in range(len(old)) if i//4 not in fields):
                    raise ValueError('NPC-eye edit changed unrelated face metadata')
            elif old!=new:
                raise ValueError('NPC-eye edit changed another race/section')
        table.keyed()
        for sex in (0,1):
            for skin in range(10):
                rows=[r for r in table.rows if table.u(r,1)==12 and table.u(r,2)==sex
                      and table.u(r,3)==1 and table.u(r,9)==skin and table.u(r,7)&1]
                if len(rows)!=len(expected_choices) or {table.u(r,8) for r in rows}!=expected_choices:
                    raise ValueError('Incorrect NPC-eye face selection count')
    if len(payloads)!=profile.get('generated_texture_count',600) or len(added_c)!=expected_added:
        raise ValueError('Incorrect NPC-eye payload count')
    return ct.dump(),st.dump(),payloads,dict(faces_per_gender_per_natural_skin=len(expected_choices),natural_skin_tones=10,
        face_order={'Male':{'1-10':'male NPC teal','11-20':'female NPC violet'},
                    'Female':{'1-10':'female NPC violet','11-20':'male NPC teal'}},
        generated_textures=len(payloads),added_face_rows_per_table=expected_added,blue_face_counts=blue_counts,
        body_palette_records_unchanged=True,glow_opacity_is_separate=True)
