# SPDX-License-Identifier: GPL-2.0-only
"""Shared user-facing appearance defaults for the two idle installers."""


def add_options(parser,profile='HD'):
    parser.add_argument('--blue-eyes',action='store_true')
    parser.add_argument('--npc-eye-sets',dest='npc_eye_sets',action='store_true',default=True,
                        help='Include both NPC eye sets (enabled by default)')
    parser.add_argument('--no-npc-eye-sets',dest='npc_eye_sets',action='store_false',
                        help='Do not add NPC eye artwork; glow setting still applies')
    parser.add_argument('--eye-glow-factor',type=float,default=1. if profile=='SD' else .4,
                        help='Ordinary Blood Elf glow multiplier (default: 1)' if profile=='SD' else 'Blue glow multiplier (default: 0.4)')
    parser.add_argument('--keep-base-appearance',action='store_true',
                        help='Keep original face choices and glow; overrides appearance options')


def resolve(args):
    if args.keep_base_appearance:
        args.npc_eye_sets=False
        args.blue_eyes=False
        args.eye_glow_factor=1.
    if not 0<args.eye_glow_factor<=1:
        raise ValueError('Eye glow factor must be greater than zero and at most one')
    return args
