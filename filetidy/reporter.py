"""报告生成：把扫描、去重、整理结果写成 Markdown。"""

from __future__ import annotations

from pathlib import Path

from .models import DuplicateGroup, OrganizePlan, ScanResult
from .utils import human_size


def write_report(path: str | Path, content: str) -> Path:
    """写入 Markdown 报告，自动创建父目录。"""
    target = Path(path).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return target


def build_scan_markdown(result: ScanResult) -> str:
    lines = [
        "# FileTidy 扫描报告",
        "",
        f"- 扫描目录：`{result.root}`",
        f"- 文件总数：{result.total_files}",
        f"- 总占用空间：{human_size(result.total_size)}",
        "",
        "## 分类统计",
        "",
        "| 类别 | 数量 | 占用空间 |",
        "| --- | ---: | ---: |",
    ]

    stats = sorted(result.categories.values(), key=lambda stat: stat.total_size, reverse=True)
    for stat in stats:
        if stat.count:
            lines.append(f"| {stat.category} | {stat.count} | {human_size(stat.total_size)} |")

    if result.errors:
        lines += ["", "## 无法读取的目录", ""]
        lines += [f"- `{error}`" for error in result.errors]

    return "\n".join(lines) + "\n"


def build_duplicates_markdown(groups: list[DuplicateGroup], root: Path) -> str:
    total = sum(group.reclaimable for group in groups)
    lines = [
        "# FileTidy 重复文件报告",
        "",
        f"- 扫描目录：`{root}`",
        f"- 重复组数：{len(groups)}",
        f"- 去重后可回收：{human_size(total)}",
        "",
    ]

    for index, group in enumerate(groups, 1):
        lines += [
            f"## 第 {index} 组（每份 {human_size(group.size)}）",
            "",
        ]
        lines += [f"- `{path}`" for path in group.files]
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def build_plan_markdown(plan: OrganizePlan) -> str:
    lines = [
        "# FileTidy 整理计划",
        "",
        f"- 整理目录：`{plan.root}`",
        f"- 待移动文件：{len(plan.actions)}",
        f"- 涉及大小：{human_size(plan.total_size)}",
        "",
        "| 原位置 | 目标位置 |",
        "| --- | --- |",
    ]

    for action in plan.actions:
        try:
            source = action.source.relative_to(plan.root)
        except ValueError:
            source = action.source
        try:
            target = action.target.relative_to(plan.root)
        except ValueError:
            target = action.target
        lines.append(f"| `{source}` | `{target}` |")

    if plan.skipped:
        lines += ["", "## 已跳过", ""]
        lines += [f"- `{item}`" for item in plan.skipped]

    return "\n".join(lines) + "\n"
