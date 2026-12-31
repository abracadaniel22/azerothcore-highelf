#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Optional allowlisted NPC display routing. No player appearance edits or DB access."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'shared-tools'))
from neutral_lib import native as bundle_tools
from neutral_lib.appearance_bundle import add_sd_locale_mirror
from neutral_lib.dbc import Dbc
from neutral_lib.mpq import MPQArchive, write_archive


def alias_table(data, aliases, male, female):
    table = Dbc(data)
    rows = table.keyed()
    if set(aliases.values()) & set(rows):
        raise ValueError('NPC alias ID collision or already installed')
    for old, new in sorted(aliases.items()):
        row = bytearray(rows[old])
        model = table.u(row, 1)
        if model not in (2208, 2209):
            raise ValueError('NPC no longer uses the expected Blood Elf model')
        table.set(row, 0, new)
        table.set(row, 1, male if model == 2208 else female)
        table.rows.append(row)
        assert row[8:] == rows[old][8:]
    return table.dump()


def aliases_for_scope(scope, start):
    sources = {r['CreatureDisplayID'] for r in scope['slots']}
    order = scope.get('display_order', sorted(sources))
    if len(order) != len(sources) or set(order) != sources:
        raise ValueError('Display order must include every source once')
    if type(start) is not int or not 1 <= start <= 0xffffffff-len(order)+1:
        raise ValueError('Invalid alias ID range')
    return {source:start+i for i,source in enumerate(order)}


def migration(scope, aliases):
    slots = scope['slots']
    conditions = ' OR '.join('(CreatureID={CreatureID} AND Idx={Idx} AND CreatureDisplayID={CreatureDisplayID})'.format(**r) for r in slots)
    aliases_sql = ','.join(str(n) for n in aliases.values())
    sources = ','.join(str(n) for n in aliases)
    slot_state, model_state = 'highelf_npc_idle_slots', 'highelf_npc_idle_models'
    def fail(condition, message):
        return "IF " + condition + " THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='" + message + "'; END IF;\n"
    install = fail('(SELECT COUNT(*) FROM creature_template_model WHERE '+conditions+') <> '+str(len(slots)), 'NPC slots differ from supported scope')
    install += fail('EXISTS(SELECT 1 FROM '+slot_state+') OR EXISTS(SELECT 1 FROM '+model_state+')', 'NPC snapshot already populated')
    install += fail('EXISTS(SELECT 1 FROM creature_model_info WHERE DisplayID IN ('+aliases_sql+'))', 'NPC alias metadata collision')
    install += fail('EXISTS(SELECT 1 FROM creature_template_model WHERE CreatureDisplayID IN ('+aliases_sql+')) OR EXISTS(SELECT 1 FROM creature_model_info WHERE DisplayID_Other_Gender IN ('+aliases_sql+'))', 'NPC alias IDs already referenced')
    install += fail('(SELECT COUNT(*) FROM creature_model_info WHERE DisplayID IN ('+sources+')) <> '+str(len(aliases)), 'Missing original NPC metadata')
    install += 'INSERT INTO '+slot_state+' SELECT * FROM creature_template_model WHERE '+conditions+';\n'
    for old,new in aliases.items():
        other = 'CASE DisplayID_Other_Gender ' + ' '.join('WHEN %d THEN %d' % pair for pair in aliases.items())+' ELSE DisplayID_Other_Gender END'
        install += ('INSERT INTO creature_model_info (DisplayID,BoundingRadius,CombatReach,Gender,DisplayID_Other_Gender,VerifiedBuild) '
                    'SELECT %d,BoundingRadius,CombatReach,Gender,%s,VerifiedBuild FROM creature_model_info WHERE DisplayID=%d;\n' % (new,other,old))
    install += 'INSERT INTO '+model_state+' SELECT * FROM creature_model_info WHERE DisplayID IN ('+aliases_sql+');\n'
    for row in slots:
        install += 'UPDATE creature_template_model SET CreatureDisplayID=%d WHERE CreatureID=%d AND Idx=%d;\n' % (aliases[row['CreatureDisplayID']],row['CreatureID'],row['Idx'])
    rollback = fail('(SELECT COUNT(*) FROM '+slot_state+') <> '+str(len(slots))+' OR (SELECT COUNT(*) FROM '+model_state+') <> '+str(len(aliases)), 'Missing NPC rollback state')
    equal = ' AND '.join('c.'+n+' <=> s.'+n for n in ('DisplayID','BoundingRadius','CombatReach','Gender','DisplayID_Other_Gender','VerifiedBuild'))
    rollback += fail('(SELECT COUNT(*) FROM creature_model_info c JOIN '+model_state+' s ON c.DisplayID=s.DisplayID WHERE '+equal+') <> '+str(len(aliases)), 'NPC alias metadata changed')
    for row in slots:
        rollback += fail('(SELECT COUNT(*) FROM creature_template_model WHERE CreatureID=%d AND Idx=%d AND CreatureDisplayID=%d) <> 1' % (row['CreatureID'],row['Idx'],aliases[row['CreatureDisplayID']]), 'NPC slot changed after install')
    allowed = ' OR '.join('(CreatureID=%d AND Idx=%d)' % (r['CreatureID'],r['Idx']) for r in slots)
    rollback += fail('EXISTS(SELECT 1 FROM creature_template_model WHERE CreatureDisplayID IN ('+aliases_sql+') AND NOT ('+allowed+'))', 'Another NPC references aliases')
    rollback += fail('EXISTS(SELECT 1 FROM creature_model_info WHERE DisplayID NOT IN ('+aliases_sql+') AND DisplayID_Other_Gender IN ('+aliases_sql+'))', 'Another model references aliases')
    rollback += 'UPDATE creature_template_model c JOIN '+slot_state+' s ON c.CreatureID=s.CreatureID AND c.Idx=s.Idx SET c.CreatureDisplayID=s.CreatureDisplayID;\n'
    rollback += 'DELETE FROM creature_model_info WHERE DisplayID IN ('+aliases_sql+');\nDELETE FROM '+slot_state+';\nDELETE FROM '+model_state+';\n'
    def wrap(action,body):
        setup = ('CREATE TABLE IF NOT EXISTS '+slot_state+' LIKE creature_template_model;\nCREATE TABLE IF NOT EXISTS '+model_state+' LIKE creature_model_info;\n') if action=='install' else ''
        guard = fail("(SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('creature_template_model','creature_model_info','"+slot_state+"','"+model_state+"') AND ENGINE='InnoDB') <> 4", 'NPC migration requires InnoDB tables')
        return ('-- Select the WORLD database. Stop worldserver. Never use mysql --force.\n'+setup+
                'DELIMITER //\nCREATE PROCEDURE highelf_npc_idle_'+action+'()\nBEGIN\n'
                'DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;\n'+guard+
                'START TRANSACTION;\n'+body+'COMMIT;\nEND//\nDELIMITER ;\nCALL highelf_npc_idle_'+action+'();\nDROP PROCEDURE highelf_npc_idle_'+action+';\n')
    return wrap('install',install),wrap('rollback',rollback)


def build(args):
    if args.output.exists():
        raise ValueError('Output already exists')
    scope = json.loads((HERE/'scope.json').read_text(encoding='utf-8-sig'))
    if args.male_model == args.female_model:
        raise ValueError('Invalid model IDs')
    aliases = aliases_for_scope(scope, args.alias_start)
    source = args.client_data/'patch-z.mpq'
    with MPQArchive(str(source)) as archive:
        payloads = {n.replace('\\','/'):archive.read_file(n) for n in archive.read_file('(listfile)').decode().splitlines() if n and n.lower()!='(listfile)'}
    name = 'DBFilesClient/CreatureDisplayInfo.dbc'
    with bundle_tools.client_view(args.client_data,args.locale) as view:
        client = view.find(name)[0]
        if payloads.get(name) != client:
            raise ValueError('Owned global patch-z does not contain the effective display table')
        models = Dbc(view.find('DBFilesClient/CreatureModelData.dbc')[0])
        keyed = models.keyed()
        for identity,gender in ((args.male_model,'Male'),(args.female_model,'Female')):
            path = models.text(models.u(keyed[identity],2)).replace('\\','/').lower()
            if not path.startswith('character/highelf/'+gender.lower()+'/'):
                raise ValueError('Install independent High Elf idle models first')
        dependencies = {name:bundle_tools.digest(client),'DBFilesClient/CreatureModelData.dbc':bundle_tools.digest(models.dump())}
    server_source = args.server_dbc/'CreatureDisplayInfo.dbc'
    server_models = Dbc((args.server_dbc/'CreatureModelData.dbc').read_bytes())
    for identity in (args.male_model,args.female_model):
        client_path=models.text(models.u(keyed[identity],2)).lower()
        server_path=server_models.text(server_models.u(server_models.keyed()[identity],2)).lower()
        if client_path != server_path:
            raise ValueError('Server and client independent High Elf model paths differ')
    server = server_source.read_bytes()
    # Patch each string block independently; never copy client DBC over server-only rows.
    payloads[name] = alias_table(client,aliases,args.male_model,args.female_model)
    server_new = alias_table(server,aliases,args.male_model,args.female_model)
    (args.output/'client').mkdir(parents=True)
    (args.output/'server').mkdir()
    write_archive(str(args.output/'client/patch-z.mpq'),payloads)
    (args.output/'server/CreatureDisplayInfo.dbc').write_bytes(server_new)
    install,rollback = migration(scope,aliases)
    for n,text in (('install.sql',install),('rollback.sql',rollback)):
        (args.output/n).write_text(text,encoding='utf8')
    files = [dict(area=area,target=target,candidate=candidate,before=bundle_tools.digest(old),after=bundle_tools.digest((args.output/candidate).read_bytes())) for area,target,candidate,old in (
        ('client','patch-z.mpq','client/patch-z.mpq',source.read_bytes()),
        ('server','CreatureDisplayInfo.dbc','server/CreatureDisplayInfo.dbc',server))]
    manifest = dict(format=1,native_format=1,locale=args.locale,files=files,dependencies=dependencies,
                    native_payloads={n:bundle_tools.digest(v) for n,v in payloads.items()},preserved_client_tables={},
                    client_inputs={},client_payloads={},manual_sql={n:bundle_tools.digest((args.output/n).read_bytes()) for n in ('install.sql','rollback.sql')},
                    npc_aliases=aliases,player_customization_changes=False)
    add_sd_locale_mirror(args.output,manifest,args.client_data)
    bundle_tools.write_json(args.output/'manifest.json',manifest)
    print('Built NPC-only bundle: %d slots, %d aliases; no player customization changes.' % (len(scope['slots']),len(aliases)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action',required=True)
    command = actions.add_parser('build')
    command.add_argument('--output',type=Path,required=True)
    command.add_argument('--locale',default='enUS')
    command.add_argument('--alias-start',type=int,default=60000)
    command.add_argument('--male-model',type=int,default=40076)
    command.add_argument('--female-model',type=int,default=40075)
    for action in ('install','verify'):
        cmd = actions.add_parser(action)
        cmd.add_argument('--bundle',type=Path,required=True)
        if action=='install':
            cmd.add_argument('--receipt',type=Path,required=True)
            cmd.add_argument('--confirm-stopped',action='store_true',required=True)
    for cmd in actions.choices.values():
        cmd.add_argument('--client-data',type=Path,required=True)
        cmd.add_argument('--server-dbc',type=Path,required=True)
    args=parser.parse_args()
    if args.action=='build': build(args)
    elif args.action=='install':
        bundle_tools.install(args)
        print('Files installed. Apply bundle/install.sql to WORLD database before restarting; retain receipt.')
    else:
        bundle_tools.verify(args.bundle,args.client_data,args.server_dbc)
        print('File hashes verified. SQL and in-game acceptance require separate operator checks.')


if __name__=='__main__':
    main()
