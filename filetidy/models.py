"""实体类：扫描结果、重复分组、整理动作。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class CategoryStat:
    """某个类别（图片/文档/视频…）的统计结果。"""

    category: str
    count: int = 0
    total_size: int = 0


@dataclass
class ScanResult:
    """一次目录扫描的汇总。"""

    root: Path
    total_files: int = 0
    total_size: int = 0
    categories: dict[str, CategoryStat] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)


@dataclass
class DuplicateGroup:
    """一组内容完全相同的文件。"""

    size: int
    digest: str
    files: list[Path]

    @property
    def reclaimable(self) -> int:
        """只保留一份时可回收的字节数。"""
        return self.size * (len(self.files) - 1)


@dataclass
class MoveAction:
    """一个待执行的移动动作。"""

    source: Path
    target: Path


@dataclass
class OrganizePlan:
    """整理计划：先算清楚要做什么，再决定是否执行。"""

    root: Path
    actions: list[MoveAction] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)

    @property
    def total_size(self) -> int:
        total = 0
        for action in self.actions:
            try:
                total += action.source.stat().st_size
            except OSError:
                continue
        return total
