"""FileTidy 命令行入口：解析参数并分发到各个子命令。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from filetidy import deduper, history, organizer, reporter, rules, scanner
from filetidy.utils import human_size, render_table

VERSION = "0.1.0"


def _relative(path: Path, root: Path) -> str:
    """能相对就相对显示，避免终端里一长串绝对路径。"""
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def cmd_scan(args: argparse.Namespace) -> int:
    try:
        result = scanner.scan(args.directory, include_hidden=args.include_hidden)
    except (FileNotFoundError, NotADirectoryError) as exc:
        print(f"错误: {exc}")
        return 1

    rows = [
        (stat.category, stat.count, human_size(stat.total_size))
        for stat in sorted(result.categories.values(), key=lambda item: item.total_size, reverse=True)
        if stat.count
    ]
    rows.append(("合计", result.total_files, human_size(result.total_size)))

    print(f"扫描目录: {result.root}")
    print(render_table(["类别", "数量", "占用空间"], rows))
    if result.errors:
        print(f"\n有 {len(result.errors)} 个目录无法读取，已跳过。")

    if args.report:
        path = reporter.write_report(args.report, reporter.build_scan_markdown(result))
        print(f"报告已写入: {path}")
    return 0


def cmd_dedupe(args: argparse.Namespace) -> int:
    try:
        groups = deduper.find_duplicates(
            args.directory,
            min_size=args.min_size,
            include_hidden=args.include_hidden,
        )
    except (FileNotFoundError, NotADirectoryError) as exc:
        print(f"错误: {exc}")
        return 1

    if not groups:
        print("没有发现重复文件。")
        return 0

    total = sum(group.reclaimable for group in groups)
    for index, group in enumerate(groups, 1):
        print(
            f"[{index}] {human_size(group.size)} × {len(group.files)} 份，"
            f"可回收 {human_size(group.reclaimable)}"
        )
        for path in group.files:
            print(f"    {path}")

    print(f"\n共 {len(groups)} 组，全部去重后可回收 {human_size(total)}。")

    if args.report:
        content = reporter.build_duplicates_markdown(groups, Path(args.directory).expanduser())
        path = reporter.write_report(args.report, content)
        print(f"报告已写入: {path}")

    if args.dry_run:
        planned = deduper.plan_duplicates(
            args.directory,
            groups,
            keep=args.keep,
            quarantine_dir=args.quarantine,
        )
        root = Path(args.directory).expanduser().resolve()
        rows = [
            (_relative(keeper, root), _relative(action.source, root), _relative(action.target, root))
            for keeper, actions in planned
            for action in actions
        ]
        print(render_table(["保留", "将移动", "移动到"], rows))
        print("演练模式：未移动任何文件。去掉 --dry-run 并加 --apply 才会执行。")
        return 0

    if not args.apply:
        print("以上仅为报告，未移动任何文件。加 --apply 可把多余副本移入隔离区。")
        return 0

    if not args.yes:
        if not sys.stdin.isatty():
            print("非交互环境，请加 --yes 确认执行。")
            return 1
        answer = input("每组保留 1 份，其余移入隔离区，确认？[y/N] ").strip().lower()
        if answer not in ("y", "yes"):
            print("已取消。")
            return 1

    kept, moved, failed = deduper.apply_duplicates(
        args.directory,
        groups,
        keep=args.keep,
        quarantine_dir=args.quarantine,
    )
    print(f"已保留 {len(kept)} 个文件，移动 {len(moved)} 个副本到隔离区。")
    for path, reason in failed:
        print(f"  失败 {path}: {reason}")
    if moved:
        print(f"如需还原，执行: python main.py undo {Path(args.directory).expanduser()}")
    return 1 if failed else 0


def cmd_organize(args: argparse.Namespace) -> int:
    try:
        rule_set = rules.load_rules(args.config)
        plan = organizer.build_plan(
            args.directory,
            rule_set=rule_set,
            include_hidden=args.include_hidden,
            max_depth=None if args.recursive else 0,
        )
    except (FileNotFoundError, NotADirectoryError, ValueError, OSError) as exc:
        print(f"错误: {exc}")
        return 1

    if not plan.actions:
        print("没有需要整理的文件。")
        if plan.skipped:
            print(f"（已有 {len(plan.skipped)} 个文件在分类目录中，已跳过）")
        return 0

    rows = [
        (_relative(action.source, plan.root), _relative(action.target, plan.root))
        for action in plan.actions
    ]
    print(f"整理目录: {plan.root}")
    print(render_table(["原位置", "目标位置"], rows))
    print(f"\n共 {len(plan.actions)} 个文件，{human_size(plan.total_size)}。")

    if args.dry_run:
        print("演练模式：未移动任何文件。去掉 --dry-run 可执行。")
        return 0

    if not args.yes:
        if not sys.stdin.isatty():
            print("非交互环境，请加 --yes 确认执行。")
            return 1
        answer = input("确认执行整理？[y/N] ").strip().lower()
        if answer not in ("y", "yes"):
            print("已取消。")
            return 1

    moved, failed = organizer.execute_plan(plan)
    print(f"已移动 {len(moved)} 个文件。")
    if failed:
        print(f"有 {len(failed)} 个文件移动失败：")
        for action, reason in failed:
            print(f"  {action.source}: {reason}")

    if args.report:
        path = reporter.write_report(args.report, reporter.build_plan_markdown(plan))
        print(f"计划报告已写入: {path}")

    if moved:
        print(f"如需还原，执行: python main.py undo {plan.root}")
    return 1 if failed else 0


def cmd_undo(args: argparse.Namespace) -> int:
    history_file = (
        Path(args.history).expanduser()
        if args.history
        else history.default_history_path(Path(args.directory).expanduser())
    )

    restored, missing = history.undo_last(history_file)
    if restored == 0 and not missing:
        print("没有可撤销的整理记录。")
        return 1

    print(f"已还原 {restored} 个文件。")
    for item in missing:
        print(f"  已跳过（目标已不存在）: {item}")
    return 0 if restored else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="filetidy",
        description="本地文件整理与重复文件检测工具",
    )
    parser.add_argument("-V", "--version", action="version", version=f"filetidy {VERSION}")

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
        metavar="{scan,dedupe,organize,undo}",
    )

    scan_parser = subparsers.add_parser("scan", help="扫描目录并统计文件类型与占用空间")
    scan_parser.add_argument("directory", help="要扫描的目录路径")
    scan_parser.add_argument("--report", help="把统计结果写成 Markdown 报告的路径")
    scan_parser.add_argument("--include-hidden", action="store_true", help="包含隐藏文件")
    scan_parser.set_defaults(handler=cmd_scan)

    dedupe_parser = subparsers.add_parser("dedupe", help="检测目录中的重复文件")
    dedupe_parser.add_argument("directory", help="要检测的目录路径")
    dedupe_parser.add_argument("--min-size", type=int, default=1, help="只检查不小于该字节数的文件（默认 1）")
    dedupe_parser.add_argument("--report", help="把重复文件清单写成 Markdown 报告的路径")
    dedupe_parser.add_argument("--include-hidden", action="store_true", help="包含隐藏文件")
    dedupe_parser.add_argument("--apply", action="store_true", help="每组保留一份，其余移入隔离区（默认只报告）")
    dedupe_parser.add_argument("--dry-run", action="store_true", help="只预览会移动哪些副本，不移动文件")
    dedupe_parser.add_argument(
        "--keep",
        choices=list(deduper.KEEP_STRATEGIES),
        default="newest",
        help="每组保留哪一份：newest / oldest / shortest / first（默认 newest）",
    )
    dedupe_parser.add_argument("--quarantine", help="隔离区目录，默认 <目录>/_重复文件")
    dedupe_parser.add_argument("--yes", action="store_true", help="跳过交互确认")
    dedupe_parser.set_defaults(handler=cmd_dedupe)

    organize_parser = subparsers.add_parser("organize", help="按规则整理目录中的文件（默认只整理当前层）")
    organize_parser.add_argument("directory", help="要整理的目录路径")
    organize_parser.add_argument("--dry-run", action="store_true", help="只输出整理计划，不真正移动文件")
    organize_parser.add_argument("--recursive", action="store_true", help="连子目录一起整理（默认只处理当前层）")
    organize_parser.add_argument("--yes", action="store_true", help="跳过交互确认，直接执行")
    organize_parser.add_argument("--config", help="自定义分类规则 JSON 文件")
    organize_parser.add_argument("--report", help="把整理计划写成 Markdown 报告的路径")
    organize_parser.add_argument("--include-hidden", action="store_true", help="包含隐藏文件")
    organize_parser.set_defaults(handler=cmd_organize)

    undo_parser = subparsers.add_parser("undo", help="撤销上一次整理操作")
    undo_parser.add_argument("directory", nargs="?", default=".", help="整理时使用的目录（默认当前目录）")
    undo_parser.add_argument("--history", help="指定历史记录文件路径")
    undo_parser.set_defaults(handler=cmd_undo)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    sys.exit(main())
