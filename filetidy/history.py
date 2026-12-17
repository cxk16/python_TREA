"""操作历史：记录每次整理，支持撤销上一批。"""

from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path

from .models import MoveAction
from .utils import HISTORY_FILE_NAME, unique_path


def default_history_path(root: str | Path) -> Path:
    return Path(root) / HISTORY_FILE_NAME


def _read(history_file: Path) -> dict:
    if not history_file.exists():
        return {"batches": []}
    try:
        data = json.loads(history_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"batches": []}
    if not isinstance(data, dict):
        return {"batches": []}
    data.setdefault("batches", [])
    return data


def _write(history_file: Path, data: dict) -> None:
    history_file.parent.mkdir(parents=True, exist_ok=True)
    history_file.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def record_batch(history_file: Path, root: Path, moves: list[MoveAction]) -> None:
    """把本次移动追加成一批记录。"""
    data = _read(history_file)
    data["batches"].append(
        {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "root": str(root),
            "moves": [
                {"source": str(move.source), "target": str(move.target)} for move in moves
            ],
        }
    )
    _write(history_file, data)


def undo_last(history_file: str | Path) -> tuple[int, list[str]]:
    """撤销最近一批整理，返回 (还原数量, 找不到的目标文件列表)。"""
    path = Path(history_file)
    data = _read(path)
    batches = data.get("batches") or []
    if not batches:
        return 0, []

    batch = batches.pop()
    restored = 0
    missing: list[str] = []

    for item in reversed(batch.get("moves", [])):
        source = Path(item.get("source", ""))
        target = Path(item.get("target", ""))
        if not target.exists():
            missing.append(str(target))
            continue
        try:
            source.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(target), str(unique_path(source)))
            restored += 1
        except OSError:
            missing.append(str(target))

    _write(path, data)
    return restored, missing
