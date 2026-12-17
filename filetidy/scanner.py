"""目录遍历与统计。"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterator

from . import rules
from .models import CategoryStat, ScanResult
from .utils import HISTORY_FILE_NAME, QUARANTINE_DIR_NAME

# 这些目录永远跳过，避免扫描依赖和版本库
SKIP_DIR_NAMES = {"__pycache__", "node_modules", ".git", ".venv", "venv", QUARANTINE_DIR_NAME}
SKIP_FILE_NAMES = {HISTORY_FILE_NAME, ".DS_Store"}


def validate_root(root: str | Path) -> Path:
    """检查目录是否存在并返回绝对路径。"""
    path = Path(root).expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(f"目录不存在: {path}")
    if not path.is_dir():
        raise NotADirectoryError(f"不是目录: {path}")
    return path


def _walk(
    root: Path,
    include_hidden: bool,
    errors: list[str],
    max_depth: int | None = None,
) -> Iterator[Path]:
    """逐个产出文件路径；无法读取的目录记录到 errors 后跳过。

    max_depth 为 None 表示无限深入；0 表示只看当前目录；1 表示再看一层。
    """

    def on_error(exc: OSError) -> None:
        errors.append(str(exc))

    for dirpath, dirnames, filenames in os.walk(root, onerror=on_error):
        current = Path(dirpath)
        depth = len(current.relative_to(root).parts)

        kept = [name for name in dirnames if name not in SKIP_DIR_NAMES]
        if not include_hidden:
            kept = [name for name in kept if not name.startswith(".")]
        if max_depth is not None and depth >= max_depth:
            kept = []
        dirnames[:] = kept

        for name in filenames:
            if name in SKIP_FILE_NAMES:
                continue
            if not include_hidden and name.startswith("."):
                continue
            path = current / name
            if path.is_symlink():
                continue
            try:
                if not path.is_file():
                    continue
            except OSError:
                continue
            yield path


def iter_files(
    root: str | Path,
    include_hidden: bool = False,
    max_depth: int | None = None,
) -> Iterator[Path]:
    """对外暴露的遍历接口：先校验目录，再返回生成器。"""
    path = validate_root(root)
    return _walk(path, include_hidden, [], max_depth)


def scan(root: str | Path, include_hidden: bool = False) -> ScanResult:
    """扫描目录，按类别汇总数量与占用空间。"""
    path = validate_root(root)
    errors: list[str] = []
    result = ScanResult(root=path)

    for file_path in _walk(path, include_hidden, errors):
        try:
            size = file_path.stat().st_size
        except OSError:
            continue

        category = rules.classify(file_path)
        stat = result.categories.setdefault(category, CategoryStat(category))
        stat.count += 1
        stat.total_size += size
        result.total_files += 1
        result.total_size += size

    result.errors = errors
    return result
