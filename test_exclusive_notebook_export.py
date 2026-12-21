import tempfile
import unittest
from pathlib import Path
from build_benchmark import write_notebook


class ExclusiveNotebookExportTest(unittest.TestCase):
    def test_prevalidation_preserves_existing_notebooks_and_rejects_invalid_payload(self):
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/'output.ipynb'
            with self.assertRaises(ValueError):
                write_notebook(target,{'invalid':float('nan')})
            self.assertFalse(target.exists())
            write_notebook(target,{'cells':[]})
            original=target.read_bytes()
            with self.assertRaises(FileExistsError):
                write_notebook(target,{'cells':[1]})
            self.assertEqual(target.read_bytes(),original)
