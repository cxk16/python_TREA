"""通用工具：大小格式化、扩展名、哈希、文本表格、文件名去重。"""

from __future__ import annotations

import hashlib
import unicodedata
from pathlib import Path

HASH_CHUNK_SIZE = 1024 * 1024
HISTORY_FILE_NAME = ".filetidy_history.json"
QUARANTINE_DIR_NAME = "_重复文件"


def human_size(num: float) -> str:
    """把字节数转成易读的单位，例如 1536 -> '1.5 KB'。"""
    value = float(num)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{int(value)} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} TB"


def extension_of(path: Path) -> str:
    """返回小写扩展名，没有扩展名时返回 '(无扩展名)'。"""
    return path.suffix.lower().lstrip(".") or "(无扩展名)"


def sha256_of(path: Path, chunk_size: int = HASH_CHUNK_SIZE) -> str:
    """分块计算文件 SHA-256，避免一次性读入大文件。"""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def unique_path(path: Path, claimed: set[Path] | None = None) -> Path:
    """目标已存在时追加序号：a.txt -> a (1).txt。

    claimed 用于"尚未落盘"的预定路径：预览阶段把已预定的目标也视为冲突。
    """
    reserved = claimed if claimed is not None else set()
    if not path.exists() and path not in reserved:
        reserved.add(path)
        return path
    stem, suffix, index = path.stem, path.suffix, 1
    while True:
        candidate = path.with_name(f"{stem} ({index}){suffix}")
        if not candidate.exists() and candidate not in reserved:
            reserved.add(candidate)
            return candidate
        index += 1


def _char_width(char: str) -> int:
    """中文字符占两格，用于终端表格对齐。"""
    return 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1


def text_width(text: str) -> int:
    return sum(_char_width(char) for char in text)


def _pad(text: str, width: int, align: str = "left") -> str:
    gap = max(0, width - text_width(text))
    return " " * gap + text if align == "right" else text + " " * gap


def render_table(headers: list[str], rows: list[tuple]) -> str:
    """渲染一个中英文混排不歪的终端表格。"""
    widths = [text_width(str(header)) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], text_width(str(cell)))

    border = "+" + "+".join("-" * (width + 2) for width in widths) + "+"
    lines = [border]
    lines.append("| " + " | ".join(_pad(str(header), widths[i]) for i, header in enumerate(headers)) + " |")
    lines.append(border)
    for row in rows:
        lines.append("| " + " | ".join(_pad(str(cell), widths[i]) for i, cell in enumerate(row)) + " |")
    lines.append(border)
    return "\n".join(lines)
