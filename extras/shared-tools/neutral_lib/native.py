# SPDX-License-Identifier: GPL-2.0-only
"""Global-priority bundle operations shared by HD and NPC extras."""
from pathlib import Path
from .clientfs import ClientFiles
from .util import digest, write_json
from . import install as file_install


def client_view(data, locale):
    root = Path(data).resolve()
    client = ClientFiles(str(root), locale)
    client.chain.sort(key=lambda p: Path(p).parent != root)
    return client


def verify(bundle, client_data, server_dbc):
    manifest = file_install.verify_bundle(bundle, client_data, server_dbc)
    with client_view(client_data, manifest['locale']) as client:
        for group in ('native_payloads', 'preserved_client_tables'):
            for name, expected in manifest[group].items():
                if digest(client.find(name)[0]) != expected:
                    raise ValueError('Effective global payload changed/shadowed: ' + name)
    return dict(verified=True, manual_sql='Operator must verify SQL separately',
                in_game_acceptance='Required for both genders before release')


def install(args):
    manifest = file_install.load_manifest(args.bundle)
    if manifest.get('native_format', manifest.get('hd_format')) != 1:
        raise ValueError('Not a native-priority idle bundle')
    with client_view(args.client_data, manifest['locale']) as client:
        for name, expected in manifest['dependencies'].items():
            if digest(client.find(name)[0]) != expected:
                raise ValueError('Baseline changed since build: ' + name)
    state = file_install.install_bundle(args.bundle, args.client_data, args.server_dbc, args.receipt)
    try:
        verify(args.bundle, args.client_data, args.server_dbc)
    except Exception:
        state['status'] = 'interrupted'
        file_install.save_journal(args.receipt, state)
        raise
    return dict(status=state['status'], receipt=str(args.receipt),
                next_step='Keep worldserver stopped; apply install.sql before restarting')
