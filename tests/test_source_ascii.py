from pathlib import Path
import unittest


class SourceEncodingTests(unittest.TestCase):
    def test_all_python_source_and_test_files_are_ascii(self):
        root = Path(__file__).resolve().parents[1]
        python_files = sorted(root.rglob("*.py"))
        self.assertTrue(python_files, "No Python source files found")
        for path in python_files:
            with self.subTest(path=path.relative_to(root)):
                path.read_bytes().decode("ascii")


if __name__ == "__main__":
    unittest.main()
