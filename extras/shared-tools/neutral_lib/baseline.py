# SPDX-License-Identifier: GPL-2.0-only
"""Preserve split upstream archives and reconcile equivalent face record IDs."""
from pathlib import Path
import re
from .dbc import Dbc
from .mpq import MPQArchive
from .hd_appearance.appearance import blue_faces


def check_output_archive(path,client):
    path=Path(path)
    pattern=r'patch-([2-9A-Z])\.mpq'
    match=re.fullmatch(pattern,path.name,re.I)
    if not match:raise ValueError('Select a global patch archive basename')
    suffix=match.group(1).upper()
    for archive in client.chain:
        archive=Path(archive)
        other=re.fullmatch(pattern,archive.name,re.I)
        if archive.parent==path.parent and other and other.group(1).upper()>suffix:
            raise ValueError('Selected output archive would be shadowed; use patch-z.mpq or a higher free suffix')


def archive_payloads(path):
    path=Path(path)
    if not path.exists():return None,{}
    with MPQArchive(str(path)) as archive:
        payloads={n.replace('\\','/'):archive.read_file(n) for n in archive.read_file('(listfile)').decode('utf8').splitlines() if n and n.lower()!='(listfile)'}
    return path.read_bytes(),payloads


def align_face_ids(client_bytes,server_bytes):
    """Align only equivalent selectable High Elf source faces; preserve other rows."""
    client=Dbc(blue_faces(client_bytes)[0])
    server=Dbc(blue_faces(server_bytes)[0])
    original=Dbc(server_bytes)
    def faces(table):
        result={}
        for row in table.rows:
            if table.u(row,1)==12 and table.u(row,3)==1 and table.u(row,9)<10 and table.u(row,7)&1:
                key=tuple(table.u(row,f) for f in (1,2,3,7,8,9))
                if key in result:raise ValueError('Duplicate High Elf face metadata')
                result[key]=table.u(row,0)
        return result
    left,right=faces(client),faces(server)
    if set(left)!=set(right):raise ValueError('Client/server High Elf face definitions differ; restore a compatible baseline')
    selected=set(right.values());occupied=set(original.keyed())-selected
    if occupied&set(left.values()):raise ValueError('High Elf face ID alignment collides with another server record')
    remap={right[key]:identity for key,identity in left.items()}
    for row in original.rows:
        identity=original.u(row,0)
        if identity in remap:original.set(row,0,remap[identity])
    return original.dump()
