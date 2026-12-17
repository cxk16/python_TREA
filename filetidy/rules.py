"""分类规则：扩展名 -> 类别目录。"""

from __future__ import annotations

import json
from pathlib import Path

DEFAULT_RULES: dict[str, list[str]] = {
    "图片": ["jpg", "jpeg", "png", "gif", "bmp", "webp", "svg", "heic", "tiff"],
    "文档": ["pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "txt", "md", "csv", "rtf"],
    "视频": ["mp4", "mov", "avi", "mkv", "flv", "wmv", "webm"],
    "音频": ["mp3", "wav", "flac", "aac", "m4a", "ogg"],
    "压缩包": ["zip", "rar", "7z", "tar", "gz", "bz2", "xz"],
    "代码": ["py", "js", "ts", "java", "c", "cpp", "h", "html", "css", "json", "xml", "yml", "yaml", "sh", "sql"],
    "安装包": ["dmg", "pkg", "exe", "msi", "apk", "iso"],
    "其他": [],
}


def load_rules(config_path: str | Path | None = None) -> dict[str, list[str]]:
    """读取自定义规则；未覆盖的类别沿用默认值。"""
    rules = {category: list(exts) for category, exts in DEFAULT_RULES.items()}
    if not config_path:
        return rules

    path = Path(config_path).expanduser()
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"规则文件格式错误，应为 JSON 对象: {path}")

    for category, extensions in data.items():
        if not isinstance(extensions, list):
            raise ValueError(f"类别 '{category}' 的扩展名必须是列表")
        rules[str(category)] = [str(ext).lower().lstrip(".") for ext in extensions]

    rules.setdefault("其他", [])
    return rules


def classify(path: Path, rules: dict[str, list[str]] | None = None) -> str:
    """根据扩展名判断文件属于哪个类别。"""
    rule_set = rules or DEFAULT_RULES
    extension = path.suffix.lower().lstrip(".")
    for category, extensions in rule_set.items():
        if extension in extensions:
            return category
    return "其他"
