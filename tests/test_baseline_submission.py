from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from create_baseline_submission import convert_model_to_model_new


class BaselineSubmissionTest(unittest.TestCase):
    def test_convert_model_class_name(self) -> None:
        source = "class Model(nn.Module):\n    def __init__(self):\n        super(Model, self).__init__()\n"
        converted = convert_model_to_model_new(source)

        self.assertIn("class ModelNew(nn.Module):", converted)
        self.assertNotIn("class Model(nn.Module):", converted)
        self.assertIn("super(ModelNew, self).__init__()", converted)
        self.assertNotIn("super(Model, self).__init__()", converted)


if __name__ == "__main__":
    unittest.main()
