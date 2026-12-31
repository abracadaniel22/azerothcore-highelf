#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Standalone optional High Elf standing idle builder. No database connections."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "shared-tools"))

from sd_lib.builder import build_bundle, prepare
from neutral_lib.install import install_bundle, verify_bundle, rollback
from neutral_lib.npc_idle import validate_tables


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    for action in ('check', 'build', 'install', 'verify'):
        command = commands.add_parser(action)
        command.add_argument('--client-data', required=True, type=Path)
        command.add_argument('--server-dbc', required=True, type=Path)
        if action in ('check', 'build'):
            command.add_argument('--locale', required=True)
            command.add_argument('--male-id', type=int, default=40076)
            command.add_argument('--female-id', type=int, default=40075)
            command.add_argument('--include-npcs',action='store_true',help='Also route the 149 reviewed NPC templates to the neutral idle models')
            command.add_argument('--npc-alias-start',type=int,default=60000)
            if action == 'build':
                command.add_argument('--output', required=True, type=Path)
        else:
            command.add_argument('--bundle', required=True, type=Path)
        if action == 'install':
            command.add_argument('--receipt', required=True, type=Path)
            command.add_argument('--confirm-stopped', action='store_true', required=True,
                                 help='Confirm affected clients and worldserver are stopped')
    command = commands.add_parser('rollback')
    command.add_argument('--receipt', required=True, type=Path)
    command.add_argument('--confirm-stopped', action='store_true', required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == 'check':
            result,payloads,tables,_ = prepare(args.client_data, args.server_dbc, args.locale, args.male_id, args.female_id)
            if args.include_npcs:
                scope,aliases=validate_tables(payloads['DBFilesClient/CreatureDisplayInfo.dbc'],tables['CreatureDisplayInfo'],
                                             args.male_id,args.female_id,args.npc_alias_start)
                result['npc_scope']=dict(templates=len(scope['templates']),slots=len(scope['slots']),aliases=len(aliases))
        elif args.action == 'build':
            result = build_bundle(args.client_data, args.server_dbc, args.locale, args.output, args.male_id, args.female_id,args.include_npcs,args.npc_alias_start)
        elif args.action == 'install':
            result = install_bundle(args.bundle, args.client_data, args.server_dbc, args.receipt)
        elif args.action == 'verify':
            result = verify_bundle(args.bundle, args.client_data, args.server_dbc)
        else:
            result = rollback(args.receipt)
    except (ValueError, OSError, KeyError, IndexError) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        return 1
    print(json.dumps(dict(action=args.action, result=result), indent=2, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
