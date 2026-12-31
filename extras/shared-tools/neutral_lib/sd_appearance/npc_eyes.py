# SPDX-License-Identifier: GPL-2.0-only
"""SD NPC eye transfers at native 128-pixel face resolution; no game assets."""
from functools import lru_cache
import json
from pathlib import Path

from ..hd_appearance import npc_eyes as common
from ..hd_appearance.eye_textures import decode
from ..util import digest

PROFILE=Path(__file__).with_name('npc-eye-profile.json')
def check_tables(client_bytes,server_bytes):
    common.check_tables(client_bytes,server_bytes)
    return dict(faces_per_natural_skin=20,natural_skin_tones=10,genders=2)


def load_assets(read):
    profile=json.loads(PROFILE.read_text(encoding='utf8'))
    result={}
    for name,expected in sorted(profile['inputs'].items()):
        data=read(name)
        if digest(data)!=expected:
            raise ValueError('Unsupported SD NPC-eye texture fingerprint: '+name)
        decode(data)
        result[name]=data
        # The classless client's independent SD High Elf paths are byte copies.
        # Reject edited copies rather than silently replacing their custom artwork.
        if 'Face' in name:
            alias=name.replace('BloodElf','HighElf')
            try:copy=read(alias)
            except FileNotFoundError:continue
            if copy!=data:
                raise ValueError('SD High Elf source face has custom artwork: '+alias)
    return result


@lru_cache(maxsize=2)
def donor(data):
    result=decode(data)
    if result[:2]!=(256,256):
        raise ValueError('SD NPC donor must be 256 by 256')
    return result


def face_parts(upper,lower):
    uw,uh,up=decode(upper);lw,lh,low=decode(lower)
    if (uw,uh,lw,lh)!=(128,32,128,64):
        raise ValueError('Unsupported SD face atlas dimensions')
    return up+low


def transfer(upper,lower,target_sex,body,donor_sex):
    """SD eyes are painted into the face: replace cyan eye paint, not an iris island."""
    before=face_parts(upper,lower);out=list(before)
    width,height,pixels=body
    target_center=(23.5,37.) if target_sex==0 else (22.5,43.)
    donor_center=(23.5,37.) if donor_sex==0 else (22.5,43.)
    anchors=[y*128+x for y in range(10,19) for x in range(12,35)]
    reference=[pixels[(y+160)*width+x] for y in range(96) for x in range(128)]
    delta=[round(sum(before[i][c]-reference[i][c] for i in anchors)/len(anchors)) for c in range(3)]
    bounds=(12,35,29,47) if target_sex==0 else (11,36,34,53)
    for y in range(bounds[2],bounds[3]):
        for x in range(bounds[0],bounds[1]):
            i=y*128+x;old=before[i];excess=min(old[1],old[2])-old[0]
            if excess<=6 or max(old[:3])<65:continue
            sx=donor_center[0]+x-target_center[0]
            sy=160+donor_center[1]+y-target_center[1]
            color=common._sample(pixels,width,height,sx,sy)
            blue=color[2]>color[0]+8 and color[2]>color[1]-30
            rgb=color[:3] if blue else tuple(max(0,min(255,color[c]+delta[c])) for c in range(3))
            alpha=min(1.,(excess-6)/14);alpha=alpha*alpha*(3-2*alpha)
            out[i]=tuple(round(old[c]*(1-alpha)+rgb[c]*alpha) for c in range(3))+(255,)
    return out


def render(sex,originals,assets):
    male=donor(assets[common.MALE_DONOR]);female=donor(assets[common.FEMALE_DONOR])
    teal=transfer(assets[originals[5]],assets[originals[4]],sex,male,0)
    violet=transfer(assets[originals[5]],assets[originals[4]],sex,female,1)
    banks=(('MaleNPC',teal),('FemaleNPC',violet)) if sex==0 else (('FemaleNPC',violet),('MaleNPC',teal))
    return tuple((name,{5:pixels[:128*32],4:pixels[128*32:]}) for name,pixels in banks)


def build(client_bytes,server_bytes,assets,progress=None):
    result=common.build(client_bytes,server_bytes,assets,progress,renderer=render,profile_path=PROFILE)
    result[3]['sd_painted_eye_transfer']=True
    result[3]['face_order']={'Male':{'1-10':'male NPC blue eyes','11-20':'female NPC violet eyes'},'Female':{'1-10':'female NPC violet eyes','11-20':'male NPC blue eyes'}}
    return result
