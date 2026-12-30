import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared-tools"))
"""Optional real-MySQL tests; creates/drops only its own random temporary schemas.

Set NEUTRAL_IDLE_MYSQL to mysql executable and NEUTRAL_IDLE_MYSQL_DEFAULTS to a
local defaults file. No credentials or database fixtures are shipped.
"""
import os
import re
import subprocess
import unittest
import uuid

from neutral_lib.sql import migration_sql


class SqlGuardTests(unittest.TestCase):
    def test_ids_cannot_introduce_sql_or_overlap(self):
        for male, female in [('1; DROP TABLE x', 2), (2, 2), (-1, 2), (0, 2), (True, 2)]:
            with self.assertRaises(ValueError):
                migration_sql(male, female)


@unittest.skipUnless(os.environ.get('NEUTRAL_IDLE_MYSQL') and os.environ.get('NEUTRAL_IDLE_MYSQL_DEFAULTS'),
                     'Set NEUTRAL_IDLE_MYSQL and NEUTRAL_IDLE_MYSQL_DEFAULTS for isolated SQL checks')
class MysqlTests(unittest.TestCase):
    def command(self, sql, success=True):
        result = subprocess.run([os.environ['NEUTRAL_IDLE_MYSQL'],
            '--defaults-extra-file=' + os.environ['NEUTRAL_IDLE_MYSQL_DEFAULTS'],
            '--batch', '--skip-column-names'], input=sql, text=True, capture_output=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        return result.stdout

    def setUp(self):
        self.schema = 'highelf_idle_test_' + uuid.uuid4().hex
        self.assertRegex(self.schema, r'^highelf_idle_test_[0-9a-f]{32}$')
        self.command('CREATE DATABASE `' + self.schema + '`;')
        self.addCleanup(lambda: self.command('DROP DATABASE `' + self.schema + '`;'))
        self.run_sql('''CREATE TABLE creature_model_info (
          DisplayID INT UNSIGNED PRIMARY KEY, BoundingRadius FLOAT NOT NULL,
          CombatReach FLOAT NOT NULL, Gender TINYINT UNSIGNED NOT NULL,
          DisplayID_Other_Gender INT UNSIGNED NOT NULL, VerifiedBuild INT NOT NULL
        ) ENGINE=InnoDB;
        CREATE TABLE creature_template_model (CreatureID INT, CreatureDisplayID INT) ENGINE=InnoDB;
        INSERT INTO creature_model_info VALUES (15476,0.5,1.5,0,15475,12340),
          (15475,0.4,1.5,1,15476,12340),(100,0.2,1,0,0,12340);''')
        self.install, self.undo = migration_sql(40076, 40075)

    def run_sql(self, sql, success=True):
        return self.command('USE `' + self.schema + '`;\n' + sql, success)

    def snapshot(self):
        return self.run_sql('SELECT * FROM creature_model_info ORDER BY DisplayID;')

    def test_install_and_rollback_preserve_native_records_and_copy_reach(self):
        original = self.snapshot()
        self.run_sql(self.install)
        values = self.run_sql('SELECT DisplayID,BoundingRadius,CombatReach,Gender,DisplayID_Other_Gender FROM creature_model_info WHERE DisplayID>40000 ORDER BY DisplayID;')
        self.assertEqual(values.strip().splitlines(), ['40075\t0.4\t1.5\t1\t40076', '40076\t0.5\t1.5\t0\t40075'])
        self.run_sql(self.undo)
        self.assertEqual(self.snapshot(), original)
        self.assertEqual(self.run_sql('SELECT COUNT(*) FROM highelf_neutral_idle_state;').strip(), '0')
        # Full reinstall works after completed rollback.
        self.run_sql(self.install); self.run_sql(self.undo)
        self.assertEqual(self.snapshot(), original)

    def test_collision_refuses_all_metadata_changes(self):
        self.run_sql('INSERT INTO creature_model_info VALUES (40076,42,42,0,0,42);')
        original = self.snapshot()
        self.run_sql(self.install, success=False)
        self.assertEqual(self.snapshot(), original)
        self.assertEqual(self.run_sql('SELECT COUNT(*) FROM highelf_neutral_idle_state;').strip(), '0')

    def test_rollback_refuses_later_edit(self):
        self.run_sql(self.install)
        self.run_sql('UPDATE creature_model_info SET CombatReach=9 WHERE DisplayID=40075;')
        original = self.snapshot()
        self.run_sql(self.undo, success=False)
        self.assertEqual(self.snapshot(), original)

    def test_rollback_refuses_new_world_references(self):
        self.run_sql(self.install)
        self.run_sql('INSERT INTO creature_template_model VALUES (987654,40076);')
        original = self.snapshot()
        self.run_sql(self.undo, success=False)
        self.assertEqual(self.snapshot(), original)

    def test_nontransactional_metadata_is_refused(self):
        self.run_sql('ALTER TABLE creature_model_info ENGINE=MyISAM;')
        original = self.snapshot()
        self.run_sql(self.install, success=False)
        self.assertEqual(self.snapshot(), original)
