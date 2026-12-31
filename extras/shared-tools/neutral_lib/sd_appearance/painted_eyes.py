# SPDX-License-Identifier: GPL-2.0-only
"""Accepted SD green-base eye painting; no game assets are included."""
import colorsys
import math
from ..hd_appearance import npc_eyes as common
from ..hd_appearance.eye_textures import decode

def face_parts(upper,lower):
    uw,uh,up=decode(upper);lw,lh,low=decode(lower)
    if (uw,uh,lw,lh)!=(128,32,128,64):
        raise ValueError('Unsupported SD face atlas dimensions')
    return up+low


def define_iris_edge(before,out,colors):
    """A softly antialiased circular rim, clipped by the existing eye opening."""
    pigment=[c for (x,y),c in colors.items()
             if (x-22.5)**2+(y-43.5)**2<9 and c[2]-c[1]>18 and c[2]-c[0]>30]
    if not pigment:return
    rim=tuple(round(.65*sum(c[k] for c in pigment)/len(pigment)) for k in range(3))
    for y in range(40,48):
        for x in range(18,28):
            i=y*128+x
            if out[i]==before[i]:continue
            distance=math.hypot(x-22.5,y-43.5)
            alpha=.75*max(0.,1.-abs(distance-3.3)/.8)
            if alpha:
                out[i]=tuple(round(out[i][k]*(1-alpha)+rim[k]*alpha) for k in range(3))+(255,)


def female_transfer(upper,lower,donor,donor_sex):
    original=face_parts(upper,lower);out=list(original)
    dw,dh,dp=donor;dc=(23.5,37.) if donor_sex==0 else (22.5,43.)
    colors={}
    for y in range(34,53):
        for x in range(11,36):
            i=y*128+x;r,g,b,_=original[i];green=g-max(r,b)
            if green<=3:continue
            hue,sat,value=colorsys.rgb_to_hsv(r/255,g/255,b/255)
            target_hue=(220 if donor_sex==0 else 255)/360
            rgb=colorsys.hsv_to_rgb((hue+target_hue-1/3)%1,sat,value)
            alpha=min(1.,(green-3)/12)
            out[i]=tuple(round(original[i][k]*(1-alpha)+rgb[k]*255*alpha) for k in range(3))+(255,)
    for y in range(40,48):
        for x in range(11,36):
            color=common._sample(dp,dw,dh,dc[0]+x-22.5,160+dc[1]+y-43.)
            pigment=color[2]>color[0]+8 and color[2]>=140 and color[2]-color[1]>18
            if pigment or min(color[:3])>=210:colors[x,y]=color[:3]
    pigment={p:c for p,c in colors.items() if c[2]-c[1]>18 and c[2]-c[0]>30}
    for y in range(40,48):
        for x in range(18,28):
            i=y*128+x;r,g,b,_=original[i];green=g-max(r,b)
            distance=math.hypot(x-22.5,y-43.5)
            if green<=6 or distance>=3.9:continue
            color=colors.get((x,y))
            if color is None or (min(color)>=210 and distance>2.4):
                nearby=[((xx-x)**2+(yy-y)**2,xx,yy) for xx,yy in pigment
                        if (xx-x)**2+(yy-y)**2<=4]
                if not nearby:continue
                _,xx,yy=min(nearby);color=pigment[xx,yy]
            alpha=min(1.,(green-6)/12)*min(1.,(3.9-distance)/.6)
            out[i]=tuple(round(out[i][k]*(1-alpha)+color[k]*alpha) for k in range(3))+(255,)
    define_iris_edge(original,out,colors)
    return original,out


def male_transfer(upper,lower,body,donor_sex):
    original=face_parts(upper,lower);out=list(original);dw,dh,dp=body
    dc=(23.5,37.) if donor_sex==0 else (22.5,43.)
    for y in range(29,47):
        for x in range(12,35):
            i=y*128+x;r,g,b,_=original[i];green=g-max(r,b)
            if green<=3:continue
            hue,sat,value=colorsys.rgb_to_hsv(r/255,g/255,b/255)
            target=(220 if donor_sex==0 else 255)/360
            rgb=colorsys.hsv_to_rgb((hue+target-1/3)%1,sat,value)
            alpha=min(1.,(green-3)/12)
            out[i]=tuple(round(original[i][k]*(1-alpha)+rgb[k]*255*alpha) for k in range(3))+(255,)
    colors={}
    for y in range(34,43):
        for x in range(12,35):
            c=common._sample(dp,dw,dh,dc[0]+x-23.5,160+dc[1]+y-37.)
            if (c[2]>c[0]+8 and c[2]>=140 and c[2]-c[1]>18) or min(c[:3])>=210:colors[x,y]=c[:3]
    pigment={p:c for p,c in colors.items() if c[2]-c[1]>18 and c[2]-c[0]>30}
    for y in range(34,43):
        for x in range(19,29):
            i=y*128+x;r,g,b,_=original[i];green=g-max(r,b);distance=math.hypot(x-23.5,y-37.5)
            if green<=6 or distance>=3.9:continue
            c=colors.get((x,y))
            if c is None or (min(c)>=210 and distance>2.4):
                nearby=[((xx-x)**2+(yy-y)**2,xx,yy) for xx,yy in pigment if (xx-x)**2+(yy-y)**2<=4]
                if not nearby:continue
                _,xx,yy=min(nearby);c=pigment[xx,yy]
            alpha=min(1.,(green-6)/12)*min(1.,(3.9-distance)/.6)
            out[i]=tuple(round(out[i][k]*(1-alpha)+c[k]*alpha) for k in range(3))+(255,)
    pigment=[c for (x,y),c in colors.items() if (x-23.5)**2+(y-37.5)**2<9 and c[2]-c[1]>18 and c[2]-c[0]>30]
    if pigment:
        rim=tuple(round(.65*sum(c[k] for c in pigment)/len(pigment)) for k in range(3))
        for y in range(34,43):
            for x in range(19,29):
                i=y*128+x
                if out[i]==original[i]:continue
                alpha=.75*max(0.,1.-abs(math.hypot(x-23.5,y-37.5)-3.3)/.8)
                if alpha:out[i]=tuple(round(out[i][k]*(1-alpha)+rim[k]*alpha) for k in range(3))+(255,)
    return original,out


def male_subtle(pixels):
    out=list(pixels)
    for y in range(29,47):
        for x in range(12,35):
            i=y*128+x;r,g,b,_=pixels[i]
            if min(r,g,b)>=195 or b>=g-6 or g-r<-8 or g-b<=8 or max(r,g,b)<35:continue
            hue,sat,value=colorsys.rgb_to_hsv(r/255,g/255,b/255)
            out[i]=tuple(round(c*255) for c in colorsys.hsv_to_rgb((hue+15/360)%1,sat,value))+(255,)
    return out


def female_subtle(previous):
    out=list(previous)
    for y in range(34,53):
        for x in range(11,36):
            i=(y-32)*128+x;r,g,b,_=previous[i]
            # Classify the actual preceding output, not its green source face:
            # otherwise an original green pixel may now be violet iris artwork.
            if min(r,g,b)>=195 or b>=g-6 or g-r<-8 or g-b<=8 or max(r,g,b)<35:continue
            _,sat,value=colorsys.rgb_to_hsv(r/255,g/255,b/255)
            hue=colorsys.rgb_to_hsv(r/255,g/255,b/255)[0]
            shifted=colorsys.hsv_to_rgb((hue+15/360)%1,sat,value)
            out[i]=tuple(round(c*255) for c in shifted)+(255,)
    return out
