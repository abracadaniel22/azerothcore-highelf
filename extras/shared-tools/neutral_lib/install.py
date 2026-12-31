# SPDX-License-Identifier: GPL-2.0-only
"""Hash-guarded file install/recovery. SQL remains an explicit operator step."""
import json
import os
from pathlib import Path
import shutil
import tempfile

from .util import json_write
from .clientfs import ClientFiles
from .util import digest


def within(root, relative):
    root = Path(root).resolve()
    if not isinstance(relative, str) or not relative or '\\' in relative or ':' in relative:
        raise ValueError('Invalid relative path')
    path = root / relative
    if Path(relative).is_absolute() or '..' in Path(relative).parts or root not in path.resolve().parents:
        raise ValueError('Relative path escapes selected directory')
    # Reject junctions/symlinks, including ancestor links; backups must address the
    # selected installation, not an unexpected redirected destination.
    cursor = path
    while cursor != root:
        if cursor.is_symlink():
            raise ValueError('Symbolic link in installation path')
        cursor = cursor.parent
    return path


def file_hash(path):
    path = Path(path)
    return digest(path.read_bytes()) if path.is_file() else None


def load_manifest(bundle):
    manifest = json.loads((Path(bundle) / 'manifest.json').read_text(encoding='utf8'))
    if manifest.get('format') != 1 or not isinstance(manifest.get('files'), list):
        raise ValueError('Unsupported bundle manifest')
    return manifest


def records(bundle, client_data, server_dbc, manifest):
    roots = {'client': Path(client_data).resolve(), 'server': Path(server_dbc).resolve()}
    if roots['client'] == roots['server']:
        raise ValueError('Client and server directories must differ')
    result, seen = [], set()
    for row in manifest['files']:
        if row.get('area') not in roots:
            raise ValueError('Unknown destination area')
        dest = within(roots[row['area']], row['target'])
        candidate = within(bundle, row['candidate'])
        key = str(dest).lower()
        if key in seen:
            raise ValueError('Duplicate destination path')
        seen.add(key)
        if file_hash(candidate) != row['after']:
            raise ValueError('Candidate changed: ' + str(candidate))
        result.append((row, dest, candidate))
    return result


def verify_inputs(manifest, client_data):
    if manifest.get('archive_source_inputs'):
        from .sd_appearance.source_assets import verify
        verify(manifest['archive_source_inputs'],client_data)
    if not manifest['client_inputs']:
        return
    with ClientFiles(str(client_data), manifest['locale']) as client:
        for name, expected in manifest['client_inputs'].items():
            try:
                data, _ = client.find(name)
            except FileNotFoundError:
                raise ValueError('Client baseline dependency disappeared: ' + name)
            if digest(data) != expected:
                raise ValueError('Client baseline changed since build: ' + name)


def replace_file(source, destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=destination.name + '.idle-', dir=str(destination.parent))
    os.close(fd)
    try:
        shutil.copyfile(str(source), temp)
        os.replace(temp, str(destination))
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def save_journal(receipt, state):
    fd, temp = tempfile.mkstemp(prefix='journal-', suffix='.json', dir=str(receipt))
    os.close(fd)
    try:
        json_write(temp, state)
        os.replace(temp, str(Path(receipt) / 'journal.json'))
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def install_bundle(bundle, client_data, server_dbc, receipt):
    bundle, receipt = Path(bundle).resolve(), Path(receipt).resolve()
    manifest = load_manifest(bundle)
    items = records(bundle, client_data, server_dbc, manifest)
    if receipt.exists():
        raise ValueError('Receipt directory already exists; use a new independent backup directory')
    for root in (Path(client_data).resolve(), Path(server_dbc).resolve(), bundle):
        if receipt == root or root in receipt.parents or receipt in root.parents:
            raise ValueError('Receipt must be separate from bundle and installation directories')
    verify_inputs(manifest, client_data)
    for row, destination, _ in items:
        if file_hash(destination) != row['before'] or destination.is_dir():
            raise ValueError('Installation baseline changed: ' + str(destination))
    receipt.mkdir(parents=True)
    (receipt / 'originals').mkdir()
    state = dict(format=1, status='backing-up', roots={'client': str(Path(client_data).resolve()),
                'server': str(Path(server_dbc).resolve())}, files=[], completed=[])
    save_journal(receipt, state)
    for index, (row, destination, _) in enumerate(items):
        entry = dict(row)
        entry['backup'] = 'originals/%d' % index if row['before'] is not None else None
        if entry['backup']:
            backup = within(receipt, entry['backup'])
            shutil.copyfile(str(destination), str(backup))
            if file_hash(backup) != row['before']:
                raise ValueError('Original backup verification failed')
        state['files'].append(entry)
        save_journal(receipt, state)
    # Preserve SQL independently of candidates, but never execute it.
    for name, expected in manifest.get('manual_sql', {}).items():
        source = within(bundle, name)
        if file_hash(source) != expected:
            raise ValueError('Generated SQL candidate changed')
        shutil.copyfile(str(source), str(within(receipt, name)))
    state['status'] = 'installing'
    save_journal(receipt, state)
    try:
        for index, (row, destination, candidate) in enumerate(items):
            if file_hash(destination) != row['before'] or file_hash(candidate) != row['after']:
                raise ValueError('File changed during installation; use receipt recovery')
            replace_file(candidate, destination)
            state['completed'].append(index)
            save_journal(receipt, state)
        verify_bundle(bundle, client_data, server_dbc)
        state['status'] = 'installed-files-sql-pending'
        save_journal(receipt, state)
    except Exception:
        state['status'] = 'interrupted'
        save_journal(receipt, state)
        raise
    return state


def verify_bundle(bundle, client_data, server_dbc):
    manifest = load_manifest(bundle)
    for row, destination, _ in records(bundle, client_data, server_dbc, manifest):
        if file_hash(destination) != row['after']:
            raise ValueError('Installed file changed or missing: ' + str(destination))
    if manifest['client_payloads']:
        with ClientFiles(str(client_data), manifest['locale']) as client:
            for name, expected in manifest['client_payloads'].items():
                try:
                    data, _ = client.find(name)
                except FileNotFoundError:
                    raise ValueError('Installed payload is not visible: ' + name)
                if digest(data) != expected:
                    raise ValueError('Installed payload is shadowed or changed: ' + name)
            for name, expected in manifest.get('preserved_client_tables', {}).items():
                data, _ = client.find(name)
                if digest(data) != expected:
                    raise ValueError('Unrelated customization/class data changed: ' + name)
    return manifest


def rollback(receipt):
    receipt = Path(receipt).resolve()
    state = json.loads((receipt / 'journal.json').read_text(encoding='utf8'))
    if state.get('format') != 1:
        raise ValueError('Unsupported recovery journal')
    items = []
    for row in state['files']:
        if row.get('area') not in ('client', 'server'):
            raise ValueError('Invalid recovery destination area')
        destination = within(state['roots'][row['area']], row['target'])
        backup = within(receipt, row['backup']) if row['backup'] else None
        if backup and file_hash(backup) != row['before']:
            raise ValueError('Original backup is missing or changed')
        actual = file_hash(destination)
        if destination.is_dir() or actual not in (row['before'], row['after']):
            raise ValueError('Recovery conflict: destination changed: ' + str(destination))
        items.append((row, destination, backup))
    state['status'] = 'restoring'
    save_journal(receipt, state)
    for row, destination, backup in items:
        if file_hash(destination) == row['before']:
            continue
        if backup:
            replace_file(backup, destination)
        else:
            destination.unlink()
        if file_hash(destination) != row['before']:
            raise ValueError('Restoration failed: ' + str(destination))
    state['status'] = 'restored-files-sql-rollback-pending'
    save_journal(receipt, state)
    return state
