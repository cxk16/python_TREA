import tempfile
import unittest
from pathlib import Path

from filetidy import scanner


class ScannerTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

        (self.root / "a.jpg").write_bytes(b"x" * 10)
        (self.root / "b.pdf").write_bytes(b"y" * 20)
        (self.root / ".hidden.txt").write_text("h", encoding="utf-8")

        sub = self.root / "sub"
        sub.mkdir()
        (sub / "c.png").write_bytes(b"z" * 30)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_counts_visible_files_only(self) -> None:
        result = scanner.scan(self.root)
        self.assertEqual(result.total_files, 3)
        self.assertEqual(result.total_size, 60)

    def test_categories_are_grouped(self) -> None:
        result = scanner.scan(self.root)
        self.assertEqual(result.categories["图片"].count, 2)
        self.assertEqual(result.categories["文档"].count, 1)

    def test_include_hidden(self) -> None:
        result = scanner.scan(self.root, include_hidden=True)
        self.assertEqual(result.total_files, 4)

    def test_missing_directory_raises(self) -> None:
        with self.assertRaises(FileNotFoundError):
            scanner.scan(self.root / "not-exists")

    def test_file_path_is_not_a_directory(self) -> None:
        with self.assertRaises(NotADirectoryError):
            scanner.scan(self.root / "a.jpg")


if __name__ == "__main__":
    unittest.main()
