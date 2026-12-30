#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Shared native-priority bundle install, verification and file rollback."""
import argparse
import json
from pathlib import Path
import sys

from neutral_lib.native import install, verify
from neutral_lib.install import rollback


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='action',required=True)
    for action in ('install','verify'):
        command=commands.add_parser(action)
        command.add_argument('--bundle',type=Path,required=True)
        command.add_argument('--client-data',type=Path,required=True)
        command.add_argument('--server-dbc',type=Path,required=True)
        if action=='install':
            command.add_argument('--receipt',type=Path,required=True)
            command.add_argument('--confirm-stopped',action='store_true',required=True)
    command=commands.add_parser('rollback')
    command.add_argument('--receipt',type=Path,required=True)
    command.add_argument('--confirm-stopped',action='store_true',required=True)
    args=parser.parse_args(argv)
    try:
        if args.action=='install':
            result=install(args)
        elif args.action=='verify':
            result=verify(args.bundle,args.client_data,args.server_dbc)
        else:
            result=rollback(args.receipt)
    except (ValueError,OSError,KeyError,IndexError) as exc:
        print('ERROR: '+str(exc),file=sys.stderr)
        return 1
    print(json.dumps(result,indent=2))
    print('SQL installation or rollback, when applicable, must be completed separately before restarting the realm.')
    return 0


if __name__=='__main__': sys.exit(main())
