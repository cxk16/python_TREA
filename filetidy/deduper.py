"""重复文件检测：先按大小分组，再对候选文件算哈希。"""

from __future__ import annotations

import shutil
from collections import defaultdict
from pathlib import Path

from .history import default_history_path, record_batch
from .models import DuplicateGroup, MoveAction
from .scanner import iter_files
from .utils import QUARANTINE_DIR_NAME, sha256_of, unique_path

KEEP_STRATEGIES = ("newest", "oldest", "shortest", "first")


def group_by_size(files: list[Path]) -> dict[int, list[Path]]:
    """按文件大小分组，只保留数量大于 1 的组。"""
    buckets: dict[int, list[Path]] = defaultdict(list)
    for path in files:
        try:
            buckets[path.stat().st_size].append(path)
        except OSError:
            continue
    return {size: paths for size, paths in buckets.items() if len(paths) > 1}


def find_duplicates(
    root: str | Path,
    min_size: int = 1,
    include_hidden: bool = False,
) -> list[DuplicateGroup]:
    """查找内容完全相同的文件，按可回收空间从大到小排序。"""
    candidates: list[Path] = []
    for path in iter_files(root, include_hidden=include_hidden):
        try:
            if path.stat().st_size >= min_size:
                candidates.append(path)
        except OSError:
            continue

    groups: list[DuplicateGroup] = []
    for size, paths in group_by_size(candidates).items():
        by_digest: dict[str, list[Path]] = defaultdict(list)
        for path in paths:
            try:
                by_digest[sha256_of(path)].append(path)
            except OSError:
                continue
        for digest, same_files in by_digest.items():
            if len(same_files) > 1:
                groups.append(
                    DuplicateGroup(size=size, digest=digest, files=sorted(same_files))
                )

    groups.sort(key=lambda group: group.reclaimable, reverse=True)
    return groups


def _mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def choose_keeper(files: list[Path], strategy: str = "newest") -> Path:
    """在重复组里挑出要保留的那一份。"""
    if not files:
        raise ValueError("重复组为空")

    if strategy == "first":
        return files[0]
    if strategy == "shortest":
        return min(files, key=lambda path: len(str(path)))
    if strategy == "newest":
        return max(files, key=_mtime)
    if strategy == "oldest":
        return min(files, key=_mtime)
    raise ValueError(f"未知的保留策略: {strategy}")


def plan_duplicates(
    root: str | Path,
    groups: list[DuplicateGroup],
    keep: str = "newest",
    quarantine_dir: str | Path | None = None,
) -> list[tuple[Path, list[MoveAction]]]:
    """预览去重计划：返回 (保留的文件, 将要移动的副本)，不改动磁盘。"""
    root_path = Path(root).expanduser().resolve()
    quarantine = (
        Path(quarantine_dir).expanduser()
        if quarantine_dir
        else root_path / QUARANTINE_DIR_NAME
    )

    claimed: set[Path] = set()
    planned: list[tuple[Path, list[MoveAction]]] = []

    for index, group in enumerate(groups, 1):
        keeper = choose_keeper(group.files, keep)
        group_dir = quarantine / f"组{index}"
        actions: list[MoveAction] = []
        for path in group.files:
            if path == keeper:
                continue
            target = unique_path(group_dir / path.name, claimed)
            actions.append(MoveAction(source=path, target=target))
        planned.append((keeper, actions))

    return planned


def apply_duplicates(
    root: str | Path,
    groups: list[DuplicateGroup],
    keep: str = "newest",
    quarantine_dir: str | Path | None = None,
    history_file: str | Path | None = None,
) -> tuple[list[Path], list[MoveAction], list[tuple[Path, str]]]:
    """每组保留一份，其余移动到隔离区，并写入历史以便撤销。

    返回 (保留下来的文件, 已移动的动作, 失败列表)。
    """
    root_path = Path(root).expanduser().resolve()
    quarantine = (
        Path(quarantine_dir).expanduser()
        if quarantine_dir
        else root_path / QUARANTINE_DIR_NAME
    )

    kept: list[Path] = []
    moved: list[MoveAction] = []
    failed: list[tuple[Path, str]] = []

    for index, group in enumerate(groups, 1):
        keeper = choose_keeper(group.files, keep)
        kept.append(keeper)
        group_dir = quarantine / f"组{index}"

        for path in group.files:
            if path == keeper:
                continue
            try:
                group_dir.mkdir(parents=True, exist_ok=True)
                target = unique_path(group_dir / path.name)
                shutil.move(str(path), str(target))
                moved.append(MoveAction(source=path, target=target))
            except (OSError, shutil.Error) as exc:
                failed.append((path, str(exc)))

    if moved:
        history_path = Path(history_file) if history_file else default_history_path(root_path)
        record_batch(history_path, root_path, moved)

    return kept, moved, failed
