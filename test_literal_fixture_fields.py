import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from build_benchmark import checked_inputs


class LiteralFixtureTest(unittest.TestCase):
    def test_duplicate_literal_fields_rejected_before_python_discards_them(self):
        source = "CASES = [{'name': 'first', 'name': 'second'}]"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "Task1").write_text(json.dumps({"cells": [
                {"cell_type": "code", "source": [source]}
            ]}))
            with patch("build_benchmark.ROOT", root):
                with self.assertRaisesRegex(ValueError, "Duplicate Task1 CASES field: name"):
                    checked_inputs()
