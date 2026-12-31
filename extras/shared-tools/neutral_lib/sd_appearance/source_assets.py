# SPDX-License-Identifier: GPL-2.0-only
"""Fingerprint-matched SD source art, including originals shadowed by later patches."""
from pathlib import Path
from ..mpq import MPQArchive
from ..util import digest

def load_profiled(client,profile):
    remaining=dict(profile['inputs']);assets={};records=[]
    for source in client.chain:
        if not remaining:break
        with MPQArchive(str(source)) as archive:
            for name,expected in list(remaining.items()):
                if not archive.has_file(name):continue
                value=archive.read_file(name)
                if digest(value)!=expected:continue
                assets[name]=value;del remaining[name]
                records.append(dict(archive=Path(source).relative_to(Path(client.data_dir)).as_posix(),
                                    name=name,sha256=expected))
    if remaining:raise ValueError('Supported original SD eye artwork missing: '+next(iter(remaining)))
    return assets,records

def verify(records,client_data):
    from ..install import within
    grouped={}
    for record in records:
        relative=record['archive']
        if Path(relative).is_absolute() or '..' in Path(relative).parts:raise ValueError('Invalid source archive path')
        grouped.setdefault(relative,[]).append(record)
    for relative,items in grouped.items():
        with MPQArchive(str(within(client_data,relative))) as archive:
            for item in items:
                if digest(archive.read_file(item['name']))!=item['sha256']:
                    raise ValueError('Original SD eye source changed: '+item['name'])
