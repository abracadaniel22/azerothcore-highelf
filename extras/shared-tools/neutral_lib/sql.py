# SPDX-License-Identifier: GPL-2.0-only
"""Generate operator-applied world SQL; no credentials or DB connection code."""


def migration_sql(male_id, female_id):
    if any(type(n) is not int or not 1 <= n <= 0xffffffff for n in (male_id, female_id)) or male_id == female_id:
        raise ValueError('Invalid distinct SQL display IDs')
    identities = '%d,%d' % (male_id, female_id)
    tag = '%d_%d' % (male_id, female_id)
    state = 'highelf_neutral_idle_state'
    common = """-- Generated for the AC world database; choose the database before running.
-- Stop worldserver first. Never run with mysql --force.
-- This migration changes model metadata only, never race/class/start/character rows.
"""
    create_state = """CREATE TABLE IF NOT EXISTS highelf_neutral_idle_state (
  DisplayID INT UNSIGNED NOT NULL PRIMARY KEY,
  SourceDisplayID INT UNSIGNED NOT NULL,
  BoundingRadius FLOAT NOT NULL,
  CombatReach FLOAT NOT NULL,
  Gender TINYINT UNSIGNED NOT NULL,
  DisplayID_Other_Gender INT UNSIGNED NOT NULL
) ENGINE=InnoDB;
"""
    install_body = """  IF (SELECT COUNT(*) FROM creature_model_info WHERE DisplayID IN (15475,15476)) <> 2 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Missing native Blood Elf model metadata';
  END IF;
  IF EXISTS (SELECT 1 FROM creature_model_info WHERE DisplayID IN ({ids}))
     OR EXISTS (SELECT 1 FROM {state} WHERE DisplayID IN ({ids})) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='High Elf idle display ID collision or already installed';
  END IF;
  INSERT INTO {state} (DisplayID,SourceDisplayID,BoundingRadius,CombatReach,Gender,DisplayID_Other_Gender)
  SELECT IF(DisplayID=15476,{male},{female}),DisplayID,BoundingRadius,CombatReach,Gender,
    CASE DisplayID_Other_Gender WHEN 15476 THEN {male} WHEN 15475 THEN {female}
         WHEN 0 THEN 0 ELSE DisplayID_Other_Gender END
  FROM creature_model_info WHERE DisplayID IN (15475,15476);
  INSERT INTO creature_model_info (DisplayID,BoundingRadius,CombatReach,Gender,DisplayID_Other_Gender,VerifiedBuild)
  SELECT DisplayID,BoundingRadius,CombatReach,Gender,DisplayID_Other_Gender,0
  FROM {state} WHERE DisplayID IN ({ids});
""".format(ids=identities, state=state, male=male_id, female=female_id)
    rollback_body = """  IF (SELECT COUNT(*) FROM {state} WHERE DisplayID IN ({ids})) <> 2 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Missing High Elf idle rollback snapshot';
  END IF;
  IF (SELECT COUNT(*) FROM creature_model_info c JOIN {state} s USING (DisplayID)
      WHERE c.DisplayID IN ({ids}) AND c.BoundingRadius=s.BoundingRadius
      AND c.CombatReach=s.CombatReach AND c.Gender=s.Gender
      AND c.DisplayID_Other_Gender=s.DisplayID_Other_Gender AND c.VerifiedBuild=0) <> 2 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='High Elf idle model metadata changed; rollback refused';
  END IF;
  IF EXISTS (SELECT 1 FROM creature_template_model WHERE CreatureDisplayID IN ({ids}))
     OR EXISTS (SELECT 1 FROM creature_model_info WHERE DisplayID NOT IN ({ids})
                AND DisplayID_Other_Gender IN ({ids})) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Another world record references High Elf idle displays';
  END IF;
  DELETE FROM creature_model_info WHERE DisplayID IN ({ids});
  DELETE FROM {state} WHERE DisplayID IN ({ids});
""".format(ids=identities, state=state)

    def procedure(action, body):
        name = 'highelf_idle_' + action + '_' + tag
        return (common + (create_state if action == 'install' else '')
                + 'DELIMITER //\nCREATE PROCEDURE ' + name + '()\nBEGIN\n'
                + '  DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;\n'
                + "  IF (SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE()\n"
                + "      AND TABLE_NAME IN ('creature_model_info','highelf_neutral_idle_state')\n"
                + "      AND ENGINE='InnoDB') <> 2 THEN\n"
                + "    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='High Elf idle requires InnoDB metadata and snapshot tables';\n"
                + '  END IF;\n'
                + '  START TRANSACTION;\n' + body + '  COMMIT;\nEND//\nDELIMITER ;\n'
                + 'CALL ' + name + '();\nDROP PROCEDURE ' + name + ';\n')
    return procedure('install', install_body), procedure('rollback', rollback_body)
