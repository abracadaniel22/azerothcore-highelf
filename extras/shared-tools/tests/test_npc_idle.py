# SPDX-License-Identifier: GPL-2.0-only
import struct
import unittest
import json
import os
from pathlib import Path
import subprocess
import uuid
from neutral_lib.npc_idle import alias_table, aliases_for_scope, migration, combined_migration, SCOPE
from neutral_lib.dbc import Dbc


class DisplayPreservation(unittest.TestCase):
    def table(self, model=2208):
        rows = [[101,model,5,17,19,23,1,0,0,0,31,37,41,43,47,53],
                [999,2209,59,61,67,71,0,0,0,0,73,79,83,89,97,101]]
        strings=b'\0native-texture\0'
        return struct.pack('<4sIIII',b'WDBC',2,16,64,len(strings))+b''.join(struct.pack('<16I',*r) for r in rows)+strings

    def test_preserves_original_rows_strings_and_all_alias_fields_except_identity_model(self):
        data=self.table()
        before=Dbc(data)
        after=Dbc(alias_table(data,{101:60000},40076,40075))
        self.assertEqual(after.strings,before.strings)
        self.assertEqual(after.rows[:2],before.rows)
        self.assertEqual(after.rows[2][8:],before.rows[0][8:])
        self.assertEqual(after.u(after.rows[2],1),40076)

    def test_collision_refused(self):
        with self.assertRaises(ValueError): alias_table(self.table(),{101:999},40076,40075)

    def test_unexpected_model_refused(self):
        with self.assertRaises(ValueError): alias_table(self.table(123),{101:60000},40076,40075)


class ExpandedScope(unittest.TestCase):
    def test_initial_alias_ids_stay_stable(self):
        here=SCOPE.parent
        expanded=json.loads((here/'scope.json').read_text(encoding='utf-8-sig'))
        new=aliases_for_scope(expanded,60000)
        for name in ('initial-scope.json','curated-50-scope.json'):
            with self.subTest(previous_scope=name):
                original=json.loads((here/'profiles'/name).read_text(encoding='utf-8-sig'))
                old=aliases_for_scope(original,60000)
                self.assertEqual({k:new[k] for k in old},old)
                self.assertTrue(set(old)<set(new))

    def test_duplicate_or_missing_order_refused(self):
        for order in ([101,101],[],[102]):
            with self.assertRaises(ValueError):
                aliases_for_scope({'slots':[{'CreatureDisplayID':101}],'display_order':order},60000)

    def test_alias_range_overflow_refused(self):
        with self.assertRaises(ValueError):
            aliases_for_scope({'slots':[{'CreatureDisplayID':1},{'CreatureDisplayID':2}]},0xffffffff)


@unittest.skipUnless(os.environ.get('NEUTRAL_IDLE_MYSQL') and os.environ.get('NEUTRAL_IDLE_MYSQL_DEFAULTS'),
                     'Set NEUTRAL_IDLE_MYSQL and NEUTRAL_IDLE_MYSQL_DEFAULTS for isolated SQL checks')
class NpcMysqlTests(unittest.TestCase):
    """Exercise generated NPC SQL on synthetic metadata in a random private schema."""
    def sql(self, text, success=True):
        result=subprocess.run([os.environ['NEUTRAL_IDLE_MYSQL'],
            '--defaults-extra-file='+os.environ['NEUTRAL_IDLE_MYSQL_DEFAULTS'],
            '--batch','--skip-column-names'],input=text,text=True,capture_output=True)
        if success: self.assertEqual(result.returncode,0,result.stderr)
        else: self.assertNotEqual(result.returncode,0,result.stdout)
        return result.stdout

    def run_sql(self,text,success=True):
        return self.sql('USE `'+self.schema+'`;\n'+text,success)

    def setUp(self):
        self.schema='highelf_npc_test_'+uuid.uuid4().hex
        self.sql('CREATE DATABASE `'+self.schema+'`;')
        self.addCleanup(lambda:self.sql('DROP DATABASE `'+self.schema+'`;'))
        self.scope=json.loads(SCOPE.read_text(encoding='utf-8-sig'))
        self.aliases=aliases_for_scope(self.scope,60000)
        self.install,self.undo=migration(self.scope,self.aliases)
        self.run_sql('''CREATE TABLE creature_template_model (
            CreatureID INT UNSIGNED NOT NULL, Idx TINYINT UNSIGNED NOT NULL,
            CreatureDisplayID INT UNSIGNED NOT NULL, DisplayScale FLOAT NOT NULL,
            Probability FLOAT NOT NULL, VerifiedBuild INT, PRIMARY KEY(CreatureID,Idx)
        ) ENGINE=InnoDB;
        CREATE TABLE creature_model_info (
            DisplayID INT UNSIGNED PRIMARY KEY, BoundingRadius FLOAT NOT NULL,
            CombatReach FLOAT NOT NULL, Gender TINYINT UNSIGNED NOT NULL,
            DisplayID_Other_Gender INT UNSIGNED NOT NULL, VerifiedBuild INT
        ) ENGINE=InnoDB;''')
        self.run_sql('INSERT INTO creature_template_model VALUES '+','.join(
            '(%d,%d,%d,1.1,0.8,12340)'%(r['CreatureID'],r['Idx'],r['CreatureDisplayID'])
            for r in self.scope['slots'])+';')
        sources=list(self.aliases)
        self.run_sql('INSERT INTO creature_model_info VALUES '+','.join(
            '(%d,0.3,1.7,%d,%d,12340)'%(source,i%2,sources[i^1] if i^1<len(sources) else 0)
            for i,source in enumerate(sources))+';')

    def test_combined_install_and_rollback_are_atomic(self):
        self.run_sql('INSERT INTO creature_model_info VALUES (15475,.3,1.7,1,15476,12340),(15476,.3,1.7,0,15475,12340);')
        install,undo=combined_migration(40076,40075,self.scope,self.aliases)
        self.run_sql('INSERT INTO creature_model_info VALUES (60000,1,1,0,0,0);')
        collision=self.snapshot()
        self.run_sql(install,False)
        self.assertEqual(self.snapshot(),collision)
        self.assertEqual(self.run_sql('SELECT COUNT(*) FROM highelf_neutral_idle_state;').strip(),'0')
        self.run_sql('DROP PROCEDURE highelf_idle_install_40076_40075; DELETE FROM creature_model_info WHERE DisplayID=60000;')
        before=self.snapshot()
        self.run_sql(install)
        self.assertEqual(self.run_sql('SELECT COUNT(*) FROM creature_model_info WHERE DisplayID IN (40075,40076);').strip(),'2')
        self.run_sql('UPDATE creature_model_info SET CombatReach=2 WHERE DisplayID=40075;')
        changed=self.snapshot()
        self.run_sql(undo,False)
        self.assertEqual(self.snapshot(),changed)
        self.run_sql('DROP PROCEDURE highelf_idle_rollback_40076_40075; UPDATE creature_model_info SET CombatReach=1.7 WHERE DisplayID=40075;')
        self.run_sql(undo)
        self.assertEqual(self.snapshot(),before)

    def snapshot(self):
        return self.run_sql('SELECT * FROM creature_template_model ORDER BY CreatureID,Idx; SELECT * FROM creature_model_info ORDER BY DisplayID;')

    def test_install_preserves_metadata_and_rollback_is_exact(self):
        before=self.snapshot()
        self.run_sql(self.install)
        for old,new in self.aliases.items():
            expected=self.run_sql('SELECT BoundingRadius,CombatReach,Gender,DisplayID_Other_Gender,VerifiedBuild FROM creature_model_info WHERE DisplayID=%d;' % old).strip().split('\t')
            expected[3]=str(self.aliases.get(int(expected[3]),int(expected[3])))
            actual=self.run_sql('SELECT BoundingRadius,CombatReach,Gender,DisplayID_Other_Gender,VerifiedBuild FROM creature_model_info WHERE DisplayID=%d;' % new).strip().split('\t')
            self.assertEqual(actual,expected)
        self.run_sql(self.undo)
        self.assertEqual(self.snapshot(),before)

    def test_alias_collision_refuses_changes(self):
        self.run_sql('INSERT INTO creature_model_info VALUES (60000,1,1,0,0,0);')
        before=self.snapshot()
        self.run_sql(self.install,False)
        self.assertEqual(self.snapshot(),before)

    def test_changed_slot_blocks_rollback(self):
        self.run_sql(self.install)
        row=self.scope['slots'][0]
        self.run_sql('UPDATE creature_template_model SET CreatureDisplayID=123 WHERE CreatureID=%d AND Idx=%d;' %
                     (row['CreatureID'],row['Idx']))
        before=self.snapshot()
        self.run_sql(self.undo,False)
        self.assertEqual(self.snapshot(),before)

    def test_custom_template_reference_blocks_rollback(self):
        self.run_sql(self.install)
        self.run_sql('INSERT INTO creature_template_model VALUES (9999999,0,60000,1,1,0);')
        before=self.snapshot()
        self.run_sql(self.undo,False)
        self.assertEqual(self.snapshot(),before)


if __name__=='__main__': unittest.main()
