# SPDX-License-Identifier: GPL-2.0-only
"""SD green-base NPC iris sets, encoded at their original 128-pixel resolution."""
from functools import lru_cache
import json
from pathlib import Path
import re
from ..hd_appearance import npc_eyes as common
from ..hd_appearance.eye_textures import decode,encode
from ..util import digest
from . import painted_eyes
from .source_assets import load_profiled

PROFILE=Path(__file__).with_name('npc-eye-profile.json')
face_parts=painted_eyes.face_parts

def check_tables(client_bytes,server_bytes):
    common.check_tables(client_bytes,server_bytes)
    return dict(faces_per_natural_skin=20,natural_skin_tones=10,genders=2)

def _aliases(assets):
    result=dict(assets)
    for name,value in assets.items():
        match=re.search(r'Face(Lower|Upper)(\d+)_(\d+)\.blp$',name)
        if match and int(match.group(2))<10:
            start,end=match.span(2)
            alias=name[:start]+'%02d'%(int(match.group(2))+10)+name[end:]
            result.setdefault(alias,value)
    return result

def load_assets(read):
    profile=json.loads(PROFILE.read_text(encoding='utf8'));assets={}
    for name,expected in profile['inputs'].items():
        value=read(name)
        if digest(value)!=expected:raise ValueError('Unsupported SD eye artwork: '+name)
        decode(value);assets[name]=value
    return _aliases(assets)

def load_from_client(client):
    assets,records=load_profiled(client,json.loads(PROFILE.read_text(encoding='utf8')))
    for value in assets.values():decode(value)
    return _aliases(assets),records

@lru_cache(maxsize=2)
def donor(data):
    result=decode(data)
    if result[:2]!=(256,256):raise ValueError('SD NPC donor must be 256 by 256')
    return result

def _green_name(name):
    match=re.search(r'Face(?:Lower|Upper)(\d+)_',name)
    if not match or not 10<=int(match.group(1))<20:raise ValueError('Unsupported source face name')
    a,b=match.span(1)
    return name[:a]+'%02d'%(int(match.group(1))-10)+name[b:]

def render(sex,originals,assets):
    upper=assets[_green_name(originals[5])];lower=assets[_green_name(originals[4])]
    male=donor(assets[common.MALE_DONOR]);female=donor(assets[common.FEMALE_DONOR]);banks=[]
    order=((0,'MaleNPC',male),(1,'FemaleNPC',female)) if sex==0 else ((1,'FemaleNPC',female),(0,'MaleNPC',male))
    for donor_sex,name,body in order:
        if sex==0:
            _,desired=painted_eyes.male_transfer(upper,lower,body,donor_sex)
            first_upper,_=encode(upper,desired[:4096]);first_lower,_=encode(lower,desired[4096:])
            final=painted_eyes.male_subtle(face_parts(first_upper,first_lower))
            up,_=encode(first_upper,final[:4096]);low,_=encode(first_lower,final[4096:])
        else:
            _,desired=painted_eyes.female_transfer(upper,lower,body,donor_sex)
            first_lower,_=encode(lower,desired[4096:])
            final=painted_eyes.female_subtle(decode(first_lower)[2])
            low,_=encode(first_lower,final)
            # The accepted female version changes only her lower face texture.
            up=assets[originals[5]]
        banks.append((name,{5:up,4:low}))
    return tuple(banks)

def _encoded(original,value,circle=None):
    if not isinstance(value,bytes) or decode(original)[:2]!=decode(value)[:2]:
        raise ValueError('Invalid pre-encoded SD eye texture')
    return value,{}

def build(client_bytes,server_bytes,assets,progress=None):
    result=common.build(client_bytes,server_bytes,assets,progress,renderer=render,profile_path=PROFILE,texture_encoder=_encoded)
    result[3].update(artwork_base='original-green-eye-faces',glow_effect='ordinary-blood-elf',
        face_order={'Male':{'1-10':'male NPC blue eyes','11-20':'female NPC violet eyes'},
                    'Female':{'1-10':'female NPC violet eyes','11-20':'male NPC blue eyes'}})
    return result
