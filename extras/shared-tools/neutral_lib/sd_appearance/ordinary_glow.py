# SPDX-License-Identifier: GPL-2.0-only
"""Ordinary Blood Elf eye geometry/materials on isolated High Elf models only."""
import struct
from ..hd_appearance.appearance import glow

TEXTURE_SUFFIX='FEMALEEYEGLOWGREEN.BLP'

def validate_texture(data,native,read):
    def path(model):
        count,offset=struct.unpack_from('<II',model,80);found=[]
        for i in range(count):
            kind,flags,size,start=struct.unpack_from('<IIII',model,offset+i*16)
            name=model[start:start+size].rstrip(b'\0')
            if kind==0 and name.upper().endswith(TEXTURE_SUFFIX.encode('ascii')):
                found.append(name.decode('utf8').replace('\\','/'))
        if len(found)!=1:raise ValueError('Ordinary eye glow texture is ambiguous or missing')
        return found[0]
    if read(path(data))!=read(path(native)):
        raise ValueError('Isolated High Elf ordinary glow differs from the Blood Elf source')

def convert_skin(skin):
    count,offset=struct.unpack_from('<II',skin,28)
    if offset+count*48>len(skin):raise ValueError('Truncated skin sections')
    identities=[struct.unpack_from('<H',skin,offset+i*48)[0] for i in range(count)]
    if any(identities.count(identity)!=1 for identity in (1702,1703)):
        raise ValueError('Ordinary/alternate eye sections missing or ambiguous')
    sections={identity:i for i,identity in enumerate(identities)}
    if not {1702,1703}<=set(sections):raise ValueError('Ordinary/alternate eye sections missing')
    normal,alternate=sections[1702],sections[1703]
    count,batches_at=struct.unpack_from('<II',skin,36)
    if batches_at+count*24>len(skin):raise ValueError('Truncated skin batches')
    batches={}
    for i in range(count):
        batch=struct.unpack_from('<BB11H',skin,batches_at+i*24)
        if batch[3] in (normal,alternate):
            if batch[3] in batches:raise ValueError('Ambiguous eye batches')
            batches[batch[3]]=i,batch
    if set(batches)!={normal,alternate}:raise ValueError('Eye batch missing')
    out=bytearray(skin)
    out[offset+alternate*48:offset+(alternate+1)*48]=skin[offset+normal*48:offset+(normal+1)*48]
    struct.pack_into('<H',out,offset+alternate*48,1703)
    batch=list(batches[normal][1]);batch[3]=alternate
    # This full-detail section tag is stable while geometry indices vary by LOD.
    batch[4]=batches[alternate][1][4]
    struct.pack_into('<BB11H',out,batches_at+batches[alternate][0]*24,*batch)
    allowed=set(range(offset+alternate*48,offset+(alternate+1)*48))|set(range(batches_at+batches[alternate][0]*24,batches_at+(batches[alternate][0]+1)*24))
    if any(a!=b and i not in allowed for i,(a,b) in enumerate(zip(skin,out))):
        raise ValueError('Ordinary glow changed unrelated skin data')
    return bytes(out)

def compatible_skin(installed,native):
    return installed==native or installed==convert_skin(native)

def apply(data,skins,factor=1.,external=None):
    updated={name:convert_skin(value) for name,value in skins.items()}
    # The model's normal green effect, including native opacity, is reused.
    changed,report=glow(data,updated,factor,external,texture_suffix=TEXTURE_SUFFIX)
    opacity_changed=report['changed']
    report.update(changed=opacity_changed or any(updated[n]!=skins[n] for n in skins),
                  opacity_changed=opacity_changed,effect='ordinary-blood-elf',geometry='ordinary',texture='original-green',
                  skin_files=len(updated))
    return changed,updated,report
