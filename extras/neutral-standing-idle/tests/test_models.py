import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared-tools"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import unittest

from sd_lib.models import transform_model


class ModelGuardTests(unittest.TestCase):
    def test_unknown_models_are_rejected_before_parsing_or_modification(self):
        with self.assertRaisesRegex(ValueError, 'unsupported.*Male'):
            transform_model(b'unknown target', b'unknown donor', 'Male')

    def test_gender_must_be_explicit(self):
        with self.assertRaisesRegex(ValueError, 'gender'):
            transform_model(b'', b'', 'Other')


if __name__ == '__main__':
    unittest.main()
