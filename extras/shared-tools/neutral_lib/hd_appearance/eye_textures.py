# SPDX-License-Identifier: GPL-2.0-only
"""Palette-preserving edits of opaque WotLK face textures; no game assets bundled."""
from collections import Counter
import struct


def decode(data):
    if len(data) < 1172:
        raise ValueError('Truncated BLP2 face texture')
    magic,kind,encoding,alpha,preferred,mips,w,h=struct.unpack_from('<4sI4BII',data)
    if (magic,kind,encoding,alpha,preferred,mips)!=(b'BLP2',1,1,0,8,1):
        raise ValueError('Eye sets require the supported opaque palettized BLP2 format')
    if not w or not h or w & (w-1) or h & (h-1):
        raise ValueError('Invalid face texture dimensions')
    offset=struct.unpack_from('<I',data,20)[0]
    if offset < 1172 or offset+w*h > len(data):
        raise ValueError('Face pixels exceed their BLP file')
    palette=palette_colors(data)
    return w,h,[palette[i]+(255,) for i in data[offset:offset+w*h]]


def palette_colors(data):
    return [tuple(data[148+i*4+2-c] for c in range(3)) for i in range(256)]


def representatives(histogram,count):
    boxes=[list(histogram.items())]
    while len(boxes)<count:
        splittable=[i for i,b in enumerate(boxes) if len(b)>1]
        if not splittable:
            break
        def ranges(box):
            return [max(p[c] for p,n in box)-min(p[c] for p,n in box) for c in range(3)]
        at=max(splittable,key=lambda i:max(ranges(boxes[i]))*sum(n for p,n in boxes[i]))
        box=boxes.pop(at)
        axis=max(range(3),key=lambda c:ranges(box)[c])
        box.sort(key=lambda item:item[0][axis])
        half=sum(n for p,n in box)/2
        running=0
        split=1
        for i,(color,n) in enumerate(box[:-1]):
            running+=n
            if running>=half:
                split=i+1
                break
        boxes.extend((box[:split],box[split:]))
    return [tuple(round(sum(p[c]*n for p,n in box)/sum(n for p,n in box)) for c in range(3)) for box in boxes]


def encode(original,desired,circle=None):
    """Keep original BLP headers/layout and every unedited decoded mip pixel.

    circle selects the calibrated palette domain for the first three female
    native faces. Otherwise the domain follows the actual changed pixels.
    Only eye pixels are quantized; skin palette entries are reserved first.
    """
    w,h,original_pixels=decode(original)
    if len(desired)!=w*h or any(len(p)!=4 or p[3]!=255 for p in desired):
        raise ValueError('Eye edit must preserve the opaque face dimensions')
    palette=palette_colors(original)
    offsets=struct.unpack_from('<16I',original,20)
    sizes=struct.unpack_from('<16I',original,84)
    pixels=[p[:3] for p in desired]
    mask=[a[:3]!=b for a,b in zip(original_pixels,pixels)]
    if not any(mask):
        return original,dict(changed=False)
    changed_top=list(mask)
    levels=[]
    outside=set()
    hist=Counter()
    mw,mh=w,h
    level=0
    previous_end=1172
    while level < 16 and offsets[level]:
        n=mw*mh
        if sizes[level]!=n or offsets[level]<previous_end or offsets[level]+n>len(original):
            raise ValueError('Unsupported BLP mip layout')
        previous_end=offsets[level]+n
        old=original[offsets[level]:offsets[level]+n]
        if circle:
            cx,cy,radius=circle
            scale=w/mw
            mask=[((i%mw+.5)*scale-.5-cx)**2+((i//mw+.5)*(h/mh)-.5-cy)**2
                  < (radius+max(0,scale-1)*.7072)**2 for i in range(n)]
        for i,touched in enumerate(mask):
            if touched:
                hist[pixels[i]]+=4 if level==0 else 1
            else:
                outside.add(palette[old[i]])
        levels.append((old,pixels,mask))
        nw,nh=max(1,mw//2),max(1,mh//2)
        small=[]
        smask=[]
        for y in range(nh):
            for x in range(nw):
                taps=[min(mh-1,2*y+dy)*mw+min(mw-1,2*x+dx) for dy in (0,1) for dx in (0,1)]
                small.append(tuple(round(sum(pixels[p][c] for p in taps)/4) for c in range(3)))
                smask.append(any(mask[p] for p in taps))
        pixels,mask,mw,mh,level=small,smask,nw,nh,level+1
    if not levels or any(offsets[level:]) or any(sizes[level:]):
        raise ValueError('Invalid trailing BLP mip entries')
    canonical={color:palette.index(color) for color in outside}
    used=set(canonical.values())
    free=[i for i in range(256) if i not in used]
    replacement=list(palette)
    if free:
        for i,color in zip(free,representatives(hist,len(free))):
            replacement[i]=color
    out=bytearray(original)
    for i in free:
        r,g,b=replacement[i]
        out[148+i*4:151+i*4]=bytes((b,g,r))
    cache={}
    for level,(old,colors,mask) in enumerate(levels):
        result=bytearray(len(old))
        for i,touched in enumerate(mask):
            if not touched:
                result[i]=canonical[palette[old[i]]]
            else:
                color=colors[i]
                if color not in cache:
                    cache[color]=min(range(256),key=lambda k:sum((replacement[k][c]-color[c])**2 for c in range(3)))
                result[i]=cache[color]
        if any(replacement[result[i]]!=palette[old[i]] for i,touched in enumerate(mask) if not touched):
            raise ValueError('Eye encoder changed a protected skin pixel')
        out[offsets[level]:offsets[level]+len(result)]=result
    if out[:148]!=original[:148] or len(out)!=len(original):
        raise ValueError('Eye encoder changed BLP format or mip layout')
    return bytes(out),dict(changed=True,changed_pixels=sum(changed_top),eye_palette_slots=len(free),
                          unedited_pixels_exact_at_every_mip=True,original_header_and_layout=True)
