import os
import tempfile
import unittest
from pathlib import Path

from filetidy import deduper, history


class DeduperTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_finds_same_content_files(self) -> None:
        for name in ("a.txt", "b.txt", "copy/c.txt"):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("same content", encoding="utf-8")
        (self.root / "unique.txt").write_text("different", encoding="utf-8")

        groups = deduper.find_duplicates(self.root)

        self.assertEqual(len(groups), 1)
        self.assertEqual(len(groups[0].files), 3)
        self.assertEqual(groups[0].reclaimable, len("same content") * 2)

    def test_same_size_different_content_is_not_duplicate(self) -> None:
        (self.root / "a.txt").write_text("aaaa", encoding="utf-8")
        (self.root / "b.txt").write_text("bbbb", encoding="utf-8")

        self.assertEqual(deduper.find_duplicates(self.root), [])

    def test_min_size_filters_small_files(self) -> None:
        (self.root / "a.txt").write_text("x", encoding="utf-8")
        (self.root / "b.txt").write_text("x", encoding="utf-8")

        self.assertEqual(deduper.find_duplicates(self.root, min_size=2), [])

    def test_groups_sorted_by_reclaimable(self) -> None:
        (self.root / "big1.bin").write_bytes(b"a" * 100)
        (self.root / "big2.bin").write_bytes(b"a" * 100)
        (self.root / "small1.bin").write_bytes(b"b" * 10)
        (self.root / "small2.bin").write_bytes(b"b" * 10)

        groups = deduper.find_duplicates(self.root)

        self.assertEqual([group.size for group in groups], [100, 10])

    def test_choose_keeper_shortest(self) -> None:
        deep = self.root / "very" / "deep" / "dup.txt"
        shallow = self.root / "dup.txt"
        for path in (deep, shallow):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("same", encoding="utf-8")

        files = sorted([deep, shallow])
        self.assertEqual(deduper.choose_keeper(files, "shortest"), shallow)

    def test_apply_keeps_newest_and_moves_others(self) -> None:
        older = self.root / "a.txt"
        newer = self.root / "b.txt"
        older.write_text("same", encoding="utf-8")
        newer.write_text("same", encoding="utf-8")
        os.utime(older, (1_000_000, 1_000_000))
        os.utime(newer, (2_000_000, 2_000_000))
        history_file = self.root / ".filetidy_history.json"

        groups = deduper.find_duplicates(self.root)
        kept, moved, failed = deduper.apply_duplicates(
            self.root, groups, keep="newest", history_file=history_file
        )

        self.assertEqual(failed, [])
        self.assertEqual([path.name for path in kept], ["b.txt"])
        self.assertEqual(len(moved), 1)
        self.assertTrue(newer.exists())
        self.assertFalse(older.exists())
        self.assertTrue((self.root / "_重复文件" / "组1" / "a.txt").exists())

    def test_apply_can_be_undone(self) -> None:
        for name in ("a.txt", "b.txt"):
            (self.root / name).write_text("same", encoding="utf-8")
        history_file = self.root / ".filetidy_history.json"

        groups = deduper.find_duplicates(self.root)
        deduper.apply_duplicates(self.root, groups, history_file=history_file)
        restored, missing = history.undo_last(history_file)

        self.assertEqual(missing, [])
        self.assertEqual(restored, 1)
        self.assertTrue((self.root / "a.txt").exists())
        self.assertTrue((self.root / "b.txt").exists())

    def test_plan_duplicates_does_not_move_files(self) -> None:
        paths = []
        for name in ("a.txt", "b.txt"):
            path = self.root / name
            path.write_text("same", encoding="utf-8")
            paths.append(path)

        groups = deduper.find_duplicates(self.root)
        planned = deduper.plan_duplicates(self.root, groups, keep="shortest")

        self.assertEqual(len(planned), 1)
        keeper, actions = planned[0]
        self.assertTrue(keeper.exists())
        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0].target.parent.name, "组1")
        for path in paths:
            self.assertTrue(path.exists())

    def test_quarantine_is_ignored_by_next_scan(self) -> None:
        for name in ("a.txt", "b.txt"):
            (self.root / name).write_text("same", encoding="utf-8")
        history_file = self.root / ".filetidy_history.json"

        groups = deduper.find_duplicates(self.root)
        deduper.apply_duplicates(self.root, groups, history_file=history_file)

        self.assertEqual(deduper.find_duplicates(self.root), [])


if __name__ == "__main__":
    unittest.main()
