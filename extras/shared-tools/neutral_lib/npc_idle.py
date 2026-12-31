# SPDX-License-Identifier: GPL-2.0-only
"""Optional reviewed NPC routing shared by the SD and HD idle installers."""
import json
from pathlib import Path
from .dbc import Dbc
from .mpq import MPQArchive, write_archive
from .util import digest

SCOPE = Path(__file__).resolve().parents[1]/'npc-idle/scope.json'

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


def migration(scope, aliases, parts=False):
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
    setup = 'CREATE TABLE IF NOT EXISTS '+slot_state+' LIKE creature_template_model;\nCREATE TABLE IF NOT EXISTS '+model_state+' LIKE creature_model_info;\n'
    guard = fail("(SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('creature_template_model','creature_model_info','"+slot_state+"','"+model_state+"') AND ENGINE='InnoDB') <> 4", 'NPC migration requires InnoDB tables')
    if parts:
        return setup,guard,install,rollback
    def wrap(action,body):
        return ('-- Select the WORLD database. Stop worldserver. Never use mysql --force.\n'+(setup if action=='install' else '')+
                'DELIMITER //\nCREATE PROCEDURE highelf_npc_idle_'+action+'()\nBEGIN\n'
                'DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;\n'+guard+
                'START TRANSACTION;\n'+body+'COMMIT;\nEND//\nDELIMITER ;\nCALL highelf_npc_idle_'+action+'();\nDROP PROCEDURE highelf_npc_idle_'+action+';\n')
    return wrap('install',install),wrap('rollback',rollback)


def combined_migration(male,female,scope,aliases):
    """One transaction per action, covering both player and NPC metadata."""
    from .sql import migration_sql
    install,rollback=migration_sql(male,female)
    setup,guard,add,undo=migration(scope,aliases,parts=True)
    marker='  COMMIT;\n'
    if install.count(marker)!=1 or rollback.count('  START TRANSACTION;\n')!=1:
        raise ValueError('Unsupported player SQL structure')
    install=setup+install.replace(marker,guard+add+marker)
    rollback=rollback.replace('  START TRANSACTION;\n','  START TRANSACTION;\n'+guard+undo)
    return install,rollback


def validate_tables(client,server,male,female,start=60000):
    scope=json.loads(SCOPE.read_text(encoding='utf-8-sig'))
    aliases=aliases_for_scope(scope,start)
    if {male,female}&set(aliases.values()):
        raise ValueError('NPC aliases overlap player display IDs')
    alias_table(client,aliases,male,female)
    alias_table(server,aliases,male,female)
    return scope,aliases


def include_in_bundle(bundle,manifest,male,female,start=60000):
    """Merge optional NPC records into this idle build's own archives and SQL."""
    bundle=Path(bundle)
    server_record=next(r for r in manifest['files'] if r['area']=='server' and r['target']=='CreatureDisplayInfo.dbc')
    server=(bundle/server_record['candidate']).read_bytes()
    archive_rows=[r for r in manifest['files'] if r['area']=='client']
    name='DBFilesClient/CreatureDisplayInfo.dbc'
    scope=aliases=None
    patched=None
    for row in archive_rows:
        path=bundle/row['candidate']
        with MPQArchive(str(path)) as archive:
            payloads={n.replace('\\','/'):archive.read_file(n) for n in archive.read_file('(listfile)').decode().splitlines() if n and n.lower()!='(listfile)'}
        scope,aliases=validate_tables(payloads[name],server,male,female,start)
        payloads[name]=alias_table(payloads[name],aliases,male,female)
        if patched is not None and payloads[name]!=patched:
            raise ValueError('Idle archive display tables disagree')
        patched=payloads[name]
        write_archive(str(path),payloads)
        with MPQArchive(str(path)) as check:
            for key,data in payloads.items():
                if check.read_file(key)!=data:raise ValueError('NPC archive readback mismatch: '+key)
        row['after']=digest(path.read_bytes())
    server_path=bundle/server_record['candidate']
    server_path.write_bytes(alias_table(server,aliases,male,female))
    server_record['after']=digest(server_path.read_bytes())
    group='native_payloads' if 'native_payloads' in manifest else 'client_payloads'
    manifest[group][name]=digest(patched)
    install,undo=combined_migration(male,female,scope,aliases)
    for filename,text in [('install.sql',install),('rollback.sql',undo)]:
        (bundle/filename).write_text(text,encoding='utf8')
        manifest['manual_sql'][filename]=digest((bundle/filename).read_bytes())
    manifest['npc_aliases']=aliases
    manifest['npc_scope']=dict(templates=len(scope['templates']),slots=len(scope['slots']),aliases=len(aliases))
    manifest.setdefault('options',{})['include_npcs']=True
