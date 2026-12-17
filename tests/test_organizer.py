import tempfile
import unittest
from pathlib import Path

from filetidy import history, organizer


class OrganizerTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.history_file = self.root / ".filetidy_history.json"

        (self.root / "photo.jpg").write_bytes(b"img")
        (self.root / "report.pdf").write_bytes(b"doc")
        (self.root / "notes").mkdir()
        (self.root / "notes" / "extra.png").write_bytes(b"img2")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_build_plan_does_not_touch_files(self) -> None:
        plan = organizer.build_plan(self.root)

        self.assertEqual(len(plan.actions), 2)
        self.assertTrue((self.root / "photo.jpg").exists())
        self.assertFalse((self.root / "图片").exists())

    def test_default_plan_ignores_subdirectories(self) -> None:
        plan = organizer.build_plan(self.root)
        sources = {action.source.name for action in plan.actions}

        self.assertEqual(sources, {"photo.jpg", "report.pdf"})

    def test_recursive_plan_includes_subdirectories(self) -> None:
        plan = organizer.build_plan(self.root, max_depth=None)

        self.assertEqual(len(plan.actions), 3)

    def test_execute_moves_files_into_category_folders(self) -> None:
        plan = organizer.build_plan(self.root)
        moved, failed = organizer.execute_plan(plan, history_file=self.history_file)

        self.assertEqual(failed, [])
        self.assertEqual(len(moved), 2)
        self.assertTrue((self.root / "图片" / "photo.jpg").exists())
        self.assertTrue((self.root / "文档" / "report.pdf").exists())
        self.assertFalse((self.root / "photo.jpg").exists())
        # 子目录里的文件保持原样
        self.assertTrue((self.root / "notes" / "extra.png").exists())

    def test_name_conflict_gets_suffix(self) -> None:
        (self.root / "图片").mkdir()
        (self.root / "图片" / "photo.jpg").write_bytes(b"existing")

        plan = organizer.build_plan(self.root)
        organizer.execute_plan(plan, history_file=self.history_file)

        names = sorted(path.name for path in (self.root / "图片").iterdir())
        self.assertEqual(names, ["photo (1).jpg", "photo.jpg"])

    def test_undo_restores_original_locations(self) -> None:
        plan = organizer.build_plan(self.root)
        organizer.execute_plan(plan, history_file=self.history_file)

        restored, missing = history.undo_last(self.history_file)

        self.assertEqual(missing, [])
        self.assertEqual(restored, 2)
        self.assertTrue((self.root / "photo.jpg").exists())
        self.assertTrue((self.root / "notes" / "extra.png").exists())

    def test_second_run_skips_organized_files(self) -> None:
        plan = organizer.build_plan(self.root, max_depth=None)
        organizer.execute_plan(plan, history_file=self.history_file)

        second_plan = organizer.build_plan(self.root, max_depth=None)

        self.assertEqual(second_plan.actions, [])
        self.assertEqual(len(second_plan.skipped), 3)


if __name__ == "__main__":
    unittest.main()
