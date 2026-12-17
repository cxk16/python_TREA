"""整理计划：生成移动方案并执行。"""

from __future__ import annotations

import shutil
from pathlib import Path

from . import rules
from .history import default_history_path, record_batch
from .models import MoveAction, OrganizePlan
from .scanner import iter_files, validate_root
from .utils import unique_path


def _reserve(path: Path, claimed: set[Path]) -> Path:
    """在计划阶段就解决重名，避免两个文件争抢同一个目标。"""
    if not path.exists() and path not in claimed:
        claimed.add(path)
        return path

    stem, suffix, index = path.stem, path.suffix, 1
    while True:
        candidate = path.with_name(f"{stem} ({index}){suffix}")
        if not candidate.exists() and candidate not in claimed:
            claimed.add(candidate)
            return candidate
        index += 1


def build_plan(
    root: str | Path,
    rule_set: dict[str, list[str]] | None = None,
    include_hidden: bool = False,
    max_depth: int | None = 0,
) -> OrganizePlan:
    """只读扫描，生成"哪个文件移到哪里"的计划，不动任何文件。

    max_depth 默认 0：只整理当前层的文件，子目录原封不动。
    传 None 才递归整理全部层级。
    """
    path = validate_root(root)
    rule_set = rule_set or rules.DEFAULT_RULES
    plan = OrganizePlan(root=path)
    claimed: set[Path] = set()

    for file_path in iter_files(path, include_hidden=include_hidden, max_depth=max_depth):
        category = rules.classify(file_path, rule_set)
        target_dir = path / category

        # 已经在分类目录里的文件不再重复整理
        if file_path.parent == target_dir:
            plan.skipped.append(str(file_path))
            continue

        target = _reserve(target_dir / file_path.name, claimed)
        plan.actions.append(MoveAction(source=file_path, target=target))

    return plan


def execute_plan(
    plan: OrganizePlan,
    history_file: str | Path | None = None,
) -> tuple[list[MoveAction], list[tuple[MoveAction, str]]]:
    """执行计划：移动成功的写入历史，失败的收集错误继续处理后面的文件。"""
    moved: list[MoveAction] = []
    failed: list[tuple[MoveAction, str]] = []

    for action in plan.actions:
        try:
            action.target.parent.mkdir(parents=True, exist_ok=True)
            final_target = unique_path(action.target)
            shutil.move(str(action.source), str(final_target))
            moved.append(MoveAction(source=action.source, target=final_target))
        except (OSError, shutil.Error) as exc:
            failed.append((action, str(exc)))

    if moved:
        history_path = Path(history_file) if history_file else default_history_path(plan.root)
        record_batch(history_path, plan.root, moved)

    return moved, failed
