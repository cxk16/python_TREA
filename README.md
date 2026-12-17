# FileTidy 学习手册

一个用**纯标准库**写成的本地文件整理与重复文件检测工具，同时作为 Python 课程设计的学习范本。全文按"项目结构 → 逐模块讲解 → 知识点索引 → 方法速查"的顺序组织，可以当教程通读，也可以当字典查。

---

## 目录

1. [项目概览](#1-项目概览)
2. [快速开始](#2-快速开始)
3. [目录结构与职责](#3-目录结构与职责)
4. [运行效果示例](#4-运行效果示例)
5. [逐模块讲解](#5-逐模块讲解)
   - [5.1 utils.py：工具函数](#51-utilspy工具函数)
   - [5.2 models.py：数据类](#52-modelspy数据类)
   - [5.3 rules.py：分类规则](#53-rulespy分类规则)
   - [5.4 scanner.py：遍历与统计](#54-scannerpy遍历与统计)
   - [5.5 deduper.py：重复文件检测](#55-deduperpy重复文件检测)
   - [5.6 organizer.py：计划与执行](#56-organizerpy计划与执行)
   - [5.7 history.py：历史与撤销](#57-historypy历史与撤销)
   - [5.8 reporter.py：报告生成](#58-reporterpy报告生成)
   - [5.9 main.py：命令行入口](#59-mainpy命令行入口)
   - [5.10 ui/app.py：图形界面](#510-uiapppy图形界面)
6. [三个核心设计](#6-三个核心设计)
7. [标准库清单](#7-标准库清单)
8. [常用方法速查](#8-常用方法速查)
9. [课本知识点索引](#9-课本知识点索引)
10. [测试](#10-测试)
11. [常见错误与排查](#11-常见错误与排查)
12. [二次开发练习](#12-二次开发练习)
13. [术语表](#13-术语表)

---

## 1. 项目概览

| 子命令      | 作用                         | 是否修改文件           |
| ----------- | ---------------------------- | ---------------------- |
| `scan`      | 按类别统计文件数量与占用空间 | 否                     |
| `dedupe`    | 找出内容完全相同的文件，可选把副本移入隔离区 | 否（`--apply` 会移动副本） |
| `organize`  | 按扩展名把文件移动到分类目录 | 会（可先 `--dry-run`） |
| `undo`      | 撤销上一次整理               | 会（移回原位）         |
| `ui/app.py` | 图形界面，覆盖以上全部功能   | 视操作而定             |

**设计目标**

- 只用标准库，不装第三方包，换台电脑就能跑
- 危险操作默认要确认，且可撤销
- 业务逻辑与界面分离，删掉 `ui/` 命令行照常工作
- 每个模块只负责一件事，便于单独测试

**运行环境**

- Python 3.10 及以上（代码用到了 `str | Path` 这种联合类型注解）
- 无第三方依赖，`requirements.txt` 都不需要
- macOS / Windows / Linux 均可

---

## 2. 快速开始

```bash
cd /Users/macbookair/python/filetidy

# 1. 看帮助
python3 main.py --help
python3 main.py organize --help

# 2. 统计目录
python3 main.py scan ~/Downloads

# 3. 查找重复文件，并输出 Markdown 报告
python3 main.py dedupe ~/Downloads --report reports/duplicates.md

# 3.1 预览去重：每组保留谁、哪个副本会被移走（不动文件）
python3 main.py dedupe ~/Downloads --dry-run

# 3.2 真正的去重：每组保留最新一份，其余移入 _重复文件
python3 main.py dedupe ~/Downloads --apply --keep newest

# 4. 只看整理计划（不动文件；默认只处理当前层）
python3 main.py organize ~/Downloads --dry-run

# 4.1 连子目录一起整理
python3 main.py organize ~/Downloads --recursive --dry-run

# 5. 真正执行，--yes 跳过交互确认
python3 main.py organize ~/Downloads --yes

# 6. 后悔了，撤销
python3 main.py undo ~/Downloads

# 7. 图形界面
python3 ui/app.py

# 8. 跑测试
python3 -m unittest discover -s tests -v
```

**参数一览**

| 命令       | 参数               | 说明                              |
| ---------- | ------------------ | --------------------------------- |
| 全局       | `-V / --version`   | 显示版本号                        |
| `scan`     | `directory`        | 要扫描的目录（必填）              |
|            | `--report PATH`    | 输出 Markdown 报告                |
|            | `--include-hidden` | 包含隐藏文件                      |
| `dedupe`   | `directory`        | 要检测的目录（必填）              |
|            | `--min-size N`     | 只检查不小于 N 字节的文件，默认 1 |
|            | `--report PATH`    | 输出重复清单报告                  |
|            | `--apply`          | 每组保留一份，其余移入隔离区      |
|            | `--dry-run`        | 只预览会移动哪些副本，不动文件    |
|            | `--keep 策略`      | `newest`/`oldest`/`shortest`/`first`，默认 `newest` |
|            | `--quarantine DIR` | 隔离区目录，默认 `<目录>/_重复文件` |
|            | `--yes`            | 跳过交互确认                      |
|            | `--include-hidden` | 包含隐藏文件                      |
| `organize` | `directory`        | 要整理的目录（必填）              |
|            | `--dry-run`        | 只打印计划，不移动                |
|            | `--recursive`      | 连子目录一起整理（默认只处理当前层） |
|            | `--yes`            | 跳过交互确认                      |
|            | `--config PATH`    | 自定义分类规则 JSON               |
|            | `--report PATH`    | 输出整理计划报告                  |
|            | `--include-hidden` | 包含隐藏文件                      |
| `undo`     | `directory`        | 整理时用的目录，默认当前目录      |
|            | `--history PATH`   | 指定历史文件路径                  |

---

## 3. 目录结构与职责

```text
filetidy/
├── main.py                 # 命令行入口：参数解析 + 子命令分发
├── filetidy/               # 业务逻辑包
│   ├── __init__.py         # 包标识 + 版本号
│   ├── models.py           # 数据类：统计结果、重复组、移动动作、整理计划
│   ├── scanner.py          # 目录遍历（生成器）与分类统计
│   ├── rules.py            # 扩展名 -> 类别的映射与加载
│   ├── deduper.py          # 两阶段重复文件检测 + 隔离区去重
│   ├── organizer.py        # 生成整理计划、执行移动
│   ├── history.py          # 操作历史 JSON 与撤销
│   ├── reporter.py         # 生成 Markdown 报告
│   └── utils.py            # 大小格式化、哈希、终端表格、文件名去重
├── ui/
│   └── app.py              # Tkinter 界面（可选）
├── tests/
│   ├── __init__.py
│   ├── test_scanner.py     # 5 个用例
│   ├── test_deduper.py     # 9 个用例
│   └── test_organizer.py   # 7 个用例
├── config.example.json     # 自定义规则示例
└── README.md               # 本手册
```

**依赖方向（谁调用谁）**

```text
main.py  ──> scanner / deduper / organizer / rules / reporter / history
organizer ──> rules, scanner, history, utils
deduper   ──> scanner, utils
history   ──> utils
ui/app.py ──> scanner / deduper / organizer / history
```

依赖是单向的：`utils` 和 `models` 在最底层，谁都可以用；`main.py` 在最上层，只做分发。**没有循环导入**，这是分层的基本要求。

---

## 4. 运行效果示例

```text
$ python3 main.py scan ./demo
扫描目录: /Users/you/demo
+------+------+----------+
| 类别 | 数量 | 占用空间 |
+------+------+----------+
| 文档 | 4    | 15 B     |
| 图片 | 2    | 5 B      |
| 合计 | 6    | 20 B     |
+------+------+----------+

$ python3 main.py dedupe ./demo
[1] 4 B × 2 份，可回收 4 B
    /Users/you/demo/a.txt
    /Users/you/demo/sub/b.txt

共 1 组，全部去重后可回收 4 B。

$ python3 main.py organize ./demo --dry-run
+----------------+--------------------+
| 原位置         | 目标位置           |
+----------------+--------------------+
| photo.jpg      | 图片/photo (1).jpg |
| a.txt          | 文档/a.txt         |
+----------------+--------------------+
演练模式：未移动任何文件。去掉 --dry-run 可执行。
```

注意表格的边框是**对齐的**，因为 `render_table` 把中文按 2 个字符宽度计算，普通 `len()` 做不到这一点。

---

## 5. 逐模块讲解

### 5.1 utils.py：工具函数

**职责**：不依赖任何其他模块的纯函数，是整个项目的地基。

| 函数                          | 作用             | 关键点             |
| ----------------------------- | ---------------- | ------------------ |
| `human_size(num)`             | 字节转 `1.5 MB`  | 循环除以 1024      |
| `extension_of(path)`          | 取小写扩展名     | `Path.suffix`      |
| `sha256_of(path)`             | 分块算文件指纹   | 避免大文件占满内存 |
| `unique_path(path)`           | 重名时追加 `(1)` | 循环探测直到不冲突 |
| `render_table(headers, rows)` | 终端表格         | 处理中文宽度       |

**知识点 1：分块读取 + `iter(callable, sentinel)`**

```python
digest = hashlib.sha256()
with path.open("rb") as handle:
    for chunk in iter(lambda: handle.read(chunk_size), b""):
        digest.update(chunk)
return digest.hexdigest()
```

`iter(lambda: handle.read(chunk_size), b"")` 是 `iter` 的第二种用法：反复调用前面的可调用对象，直到返回值等于哨兵值 `b""` 为止。等价于：

```python
while True:
    chunk = handle.read(chunk_size)
    if chunk == b"":
        break
    digest.update(chunk)
```

用 `with open(...)` 保证文件句柄一定关闭，这是**上下文管理器**（`__enter__` / `__exit__`）的典型应用。

**知识点 2：中文字符宽度**

```python
def _char_width(char: str) -> int:
    return 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
```

`unicodedata.east_asian_width()` 返回字符的东亚宽度属性：`W`（Wide，中文、全角符号）、`F`（Fullwidth）算 2 格，`Na`/`H`/`A` 算 1 格。终端里一个汉字实际占两列，所以 `len("中文")` 返回 2 但显示占 4 列，表格就会错位。

**知识点 3：`f"{value:.1f}"` 格式化**

`f"{1.5:.1f} MB"` 表示保留 1 位小数；`f"{int(value)} B"` 在字节级别不显示小数，更符合直觉。

**知识点 4：`HISTORY_FILE_NAME` 放这里的原因**

```python
HISTORY_FILE_NAME = ".filetidy_history.json"
```

`history.py` 和 `scanner.py` 都要用到这个文件名（一个写、一个跳过），放在底层模块避免互相导入。

---

### 5.2 models.py：数据类

**职责**：只描述数据结构，不含业务逻辑。

| 类               | 字段                                                        | 用途           |
| ---------------- | ----------------------------------------------------------- | -------------- |
| `CategoryStat`   | `category`, `count`, `total_size`                           | 单个类别的统计 |
| `ScanResult`     | `root`, `total_files`, `total_size`, `categories`, `errors` | 一次扫描的汇总 |
| `DuplicateGroup` | `size`, `digest`, `files`                                   | 一组重复文件   |
| `MoveAction`     | `source`, `target`                                          | 一次移动       |
| `OrganizePlan`   | `root`, `actions`, `skipped`                                | 整理计划       |

**知识点 1：`@dataclass`**

```python
@dataclass
class CategoryStat:
    category: str
    count: int = 0
    total_size: int = 0
```

`@dataclass` 自动生成 `__init__`、`__repr__`、`__eq__`。不写它的话，下面这段要手写十几行：

```python
def __init__(self, category, count=0, total_size=0):
    self.category = category
    self.count = count
    self.total_size = total_size
```

**知识点 2：可变默认值要用 `field(default_factory=...)`**

```python
categories: dict[str, CategoryStat] = field(default_factory=dict)
errors: list[str] = field(default_factory=list)
```

如果直接写 `= {}` 或 `= []`，所有实例会**共享同一个对象**——这是 Python 最经典的坑之一。`default_factory` 每次创建实例时调用一次工厂函数，得到新对象。

**知识点 3：`@property` 计算属性**

```python
@property
def reclaimable(self) -> int:
    return self.size * (len(self.files) - 1)
```

调用时写 `group.reclaimable` 而不是 `group.reclaimable()`。好处是不存冗余字段，改了 `files` 结果自动更新。

**知识点 4：类型注解**

`dict[str, CategoryStat]`、`list[Path]` 是 Python 3.9+ 的泛型写法，比 `typing.Dict` 更简洁。注解不影响运行，但能帮 IDE 报错，也方便别人读懂。

---

### 5.3 rules.py：分类规则

**职责**：维护"扩展名 → 类别"的映射，支持用 JSON 覆盖。

**知识点 1：模块级常量**

```python
DEFAULT_RULES: dict[str, list[str]] = {
    "图片": ["jpg", "jpeg", "png", ...],
    "文档": ["pdf", "docx", ...],
    ...
    "其他": [],
}
```

字典的**插入顺序**就是匹配优先级，Python 3.7+ 保证字典有序。`"其他"` 放在最后且为空列表，表示兜底类别。

**知识点 2：深拷贝一份再改**

```python
rules = {category: list(exts) for category, exts in DEFAULT_RULES.items()}
```

`list(exts)` 是关键：如果直接 `dict(DEFAULT_RULES)`，值仍然是**同一个列表对象**，修改自定义规则会污染全局默认值。

**知识点 3：读取 JSON 并做类型校验**

```python
data = json.loads(path.read_text(encoding="utf-8"))
if not isinstance(data, dict):
    raise ValueError(f"规则文件格式错误，应为 JSON 对象: {path}")
for category, extensions in data.items():
    if not isinstance(extensions, list):
        raise ValueError(f"类别 '{category}' 的扩展名必须是列表")
```

`json.loads` 把字符串转成 Python 对象；`Path.read_text(encoding="utf-8")` 一步完成打开、读取、关闭。`isinstance` 校验是防御式编程：用户手改 JSON 很容易写错格式。

**知识点 4：`setdefault`**

```python
rules.setdefault("其他", [])
```

类别存在就返回原值，不存在才插入默认值，一行替代 `if key not in dict`。

**知识点 5：`classify` 的默认参数陷阱**

```python
def classify(path: Path, rules: dict[str, list[str]] | None = None) -> str:
    rule_set = rules or DEFAULT_RULES
```

用 `None` 作默认值、函数内再赋值，避免把可变对象直接写在参数默认值里（同 5.2 的坑）。

---

### 5.4 scanner.py：遍历与统计

**职责**：把目录递归走一遍，产出文件路径，并按类别汇总。

**知识点 1：生成器函数（`yield`）**

```python
def _walk(root: Path, include_hidden: bool, errors: list[str]) -> Iterator[Path]:
    ...
    for dirpath, dirnames, filenames in os.walk(root, onerror=on_error):
        ...
        yield path
```

`yield` 让函数变成**生成器**：调用时不执行函数体，每 `next()` 一次才走到下一个 `yield`。所以遍历十万个文件时，内存里始终只有一个路径，而不是十万个 `Path` 对象的列表。

对比两种写法：

```python
# 列表：一次性占用大量内存
def collect_files(root):
    result = []
    ...
    result.append(path)
    return result

# 生成器：边算边给，占用恒定
def iter_files(root):
    ...
    yield path
```

**知识点 2：`os.walk` 的三个返回值**

| 变量        | 含义                                   |
| ----------- | -------------------------------------- |
| `dirpath`   | 当前目录的字符串路径                   |
| `dirnames`  | 当前目录下**子目录名**的列表（可修改） |
| `filenames` | 当前目录下**文件名**的列表             |

`os.walk` 默认 `topdown=True`，父目录先访问。**原地修改 `dirnames` 可以剪枝**：

```python
dirnames[:] = kept
```

这里必须用切片赋值 `dirnames[:] = ...`，不能写 `dirnames = kept`。后者只是让局部变量指向新列表，`os.walk` 内部持有的还是原列表，剪枝不会生效——这是很容易犯的错。

**知识点 3：`onerror` 回调与异常处理**

```python
def on_error(exc: OSError) -> None:
    errors.append(str(exc))

os.walk(root, onerror=on_error)
```

遇到无权限目录时，`os.walk` 调用 `on_error` 而不是抛异常。我们把错误收集到 `errors` 列表，扫描继续，最后一起报告。这叫**降级处理**：局部失败不拖垮整体任务。

**知识点 4：`path.stat().st_size`**

`stat()` 返回文件元信息，`st_size` 是字节数。它可能因为文件被删除或权限不足抛 `OSError`，所以包在 `try/except` 里：

```python
try:
    size = file_path.stat().st_size
except OSError:
    continue
```

**知识点 5：`dict.setdefault` 累加**

```python
stat = result.categories.setdefault(category, CategoryStat(category))
stat.count += 1
stat.total_size += size
```

等价于"取不到就新建再返回"，省掉 `if category not in ...` 的分支。

**知识点 6：符号链接与隐藏文件的处理**

```python
if path.is_symlink():
    continue
```

跳过软链接，防止遍历进入循环目录或跑到目录树之外。隐藏文件用 `name.startswith(".")` 判断（macOS/Linux 规则）。

**知识点 7：两个入口的分工**

```python
def iter_files(root, include_hidden=False):
    path = validate_root(root)       # 先校验，错误立刻抛出
    return _walk(path, include_hidden, [])

def scan(root, include_hidden=False):
    ...
```

`validate_root` 放在普通函数里而不是生成器里，保证"目录不存在"这个错误在**调用时**就抛出，而不是等到第一次 `for` 循环才发现——测试里 `assertRaises` 能直接捕获。

**知识点 8：用 `max_depth` 控制遍历深度**

```python
depth = len(current.relative_to(root).parts)
if max_depth is not None and depth >= max_depth:
    kept = []
dirnames[:] = kept
```

- `max_depth=None`：无限递归（`scan`、`dedupe` 用这个）
- `max_depth=0`：只看当前目录，子目录全部剪掉（`organize` 默认用这个）
- `max_depth=1`：当前目录 + 一层子目录

`current.relative_to(root).parts` 返回从根到当前目录的层级元组，根目录是 `()`（长度 0），所以 `depth >= max_depth` 时把 `dirnames` 清空，`os.walk` 就不会再往下走。**这是把"深度限制"翻译成"剪枝"的写法。**

---

### 5.5 deduper.py：重复文件检测

**职责**：找出内容完全相同的文件，按可回收空间排序。

**核心思路：两阶段剪枝**

```text
第 1 阶段：按文件大小分组
    大小不同的文件，内容必然不同 → 直接排除（不读内容，很快）

第 2 阶段：只对"大小完全相同"的文件算 SHA-256
    哈希相同 → 内容相同
```

为什么不能直接对所有文件算哈希？假设 10 万个文件共 200 GB，全量哈希要把 200 GB 全读一遍。而按大小分组后，可能只剩几百个候选文件，读取量降到几 GB。**先用便宜的条件过滤，再用昂贵的条件确认**，这就是剪枝。

**知识点 1：`collections.defaultdict`**

```python
buckets: dict[int, list[Path]] = defaultdict(list)
for path in files:
    buckets[path.stat().st_size].append(path)
```

普通字典访问不存在的键会 `KeyError`，`defaultdict(list)` 会自动创建空列表。等价写法是 `buckets.setdefault(size, []).append(path)`。

**知识点 2：字典推导式过滤**

```python
return {size: paths for size, paths in buckets.items() if len(paths) > 1}
```

只保留出现 2 次以上的大小分组，单份文件没有去重价值。

**知识点 3：`sorted(key=...)` 与 `lambda`**

```python
groups.sort(key=lambda group: group.reclaimable, reverse=True)
```

`key` 指定"按什么排序"，`reverse=True` 表示降序。用 `lambda` 是因为这里只需要一个临时的小函数，不值得单独 `def`。

**知识点 4：哈希碰撞**

理论上两个不同文件可能有相同 SHA-256，概率低到可以忽略。课程设计这样处理足够；如果要严谨，可以再加一步"逐字节比对"。答辩时可以主动提这一点，说明你知道哈希不是绝对等价。

**知识点 5：空文件与 `--min-size`**

`min_size` 默认 1，把 0 字节文件排除掉。否则所有空文件哈希都一样，会被误判成一大组"重复文件"。

**知识点 6：真正的去重（保留策略 + 隔离区）**

只报告不处理，等于"告诉你哪里重复"；要真去重，就必须回答两个问题：**保留哪一份**、**多余的放哪**。

```python
def choose_keeper(files, strategy="newest"):
    if strategy == "shortest":
        return min(files, key=lambda path: len(str(path)))
    if strategy == "newest":
        return max(files, key=_mtime)
    ...
```

四种策略：

| 策略 | 含义 | 适合场景 |
|-|-|-|
| `newest` | 保留修改时间最新的 | 照片、文档（最新版通常最完整） |
| `oldest` | 保留最旧的 | 原始素材 |
| `shortest` | 保留路径最短的 | 想把文件留在浅层目录 |
| `first` | 保留列表第一个 | 可预测但不智能 |

为什么不直接删？`apply_duplicates` 把多余副本 `shutil.move` 到 `_重复文件/组N/`，并写进同一份历史：

```python
shutil.move(str(path), str(unique_path(group_dir / path.name)))
...
record_batch(history_path, root_path, moved)
```

这样有三个好处：

1. 用户可以先翻隔离区确认，再手动删
2. `undo` 能整体还原，和整理共用一套历史机制
3. `_重复文件` 被加入 `SKIP_DIR_NAMES`，下次扫描和去重不会把隔离区里的文件再算一遍

执行前还能先预览，`plan_duplicates` 只返回"保留谁、移走谁、移到哪"，一行文件都不碰：

```python
planned = deduper.plan_duplicates(root, groups, keep="newest")
for keeper, actions in planned:
    for action in actions:
        print(keeper, "保留；", action.source, "->", action.target)
```

预览时同样用 `unique_path(..., claimed)` 模拟重名占位，所以预览结果和真正执行基本一致。

**知识点 7：`min` / `max` 的 `key` 参数**

```python
return max(files, key=_mtime)
```

`key` 接收一个函数，`max` 比较的是函数返回值。`_mtime` 里包了 `try/except OSError`，因为文件可能在中途被删除，`stat()` 会抛异常。

---

### 5.6 organizer.py：计划与执行

**职责**：先算出移动方案，再按方案执行。**这是整个项目最重要的设计。**

**为什么分成两步**

| 阶段 | 函数             | 是否碰文件 |
| ---- | ---------------- | ---------- |
| 计划 | `build_plan()`   | 只读       |
| 执行 | `execute_plan()` | 会移动     |

好处：

1. `--dry-run` 免费实现，不需要另写一套逻辑
2. 图形界面能先展示计划让用户确认
3. 重名冲突可以在计划阶段就解决，不会执行到一半发现冲突
4. 计划可以写进 Markdown 报告，作为操作凭证

**默认只整理当前层**

```python
for file_path in iter_files(path, include_hidden=include_hidden, max_depth=max_depth):
```

`build_plan(..., max_depth=0)` 是默认值：只处理目录第一层的文件，子文件夹原封不动。需要深入时加 `--recursive`（内部传 `max_depth=None`）。

这是对"整理完文件全乱了"的直接回应：递归打平会把 `项目A/main.py` 和 `项目B/main.py` 一起塞进 `代码/`，丢失原有结构。**默认保守，危险能力显式开启**，比事后补救更可靠。

另外 `scanner.SKIP_DIR_NAMES` 里有 `.git`、`node_modules`、`__pycache__`、`_重复文件`，这些目录无论是否递归都不会被碰。

**知识点 1：`_reserve` 占位去重**

```python
def _reserve(path: Path, claimed: set[Path]) -> Path:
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
```

如果只判断 `path.exists()`，同一批计划里的两个 `a.jpg`（来自不同子目录）都会以为自己不冲突，执行时第二个会覆盖第一个。`claimed` 集合记录"本批次已经预定的目标路径"，把未来冲突也算进去。

`path.with_name()` 只替换文件名部分，保留父目录；`path.stem` 是不含扩展名的主名，`path.suffix` 是扩展名。

**知识点 2：`Path` 的 `/` 运算符**

```python
target_dir = path / category
```

`/` 被重载成路径拼接，比 `os.path.join` 更直观，且自动处理斜杠差异。

**知识点 3：`mkdir(parents=True, exist_ok=True)`**

```python
action.target.parent.mkdir(parents=True, exist_ok=True)
```

- `parents=True`：父目录不存在就一起创建（类似 `mkdir -p`）
- `exist_ok=True`：目录已存在时不报错

没有 `exist_ok` 的话，第二次运行会抛 `FileExistsError`。

**知识点 4：`shutil.move`**

```python
shutil.move(str(action.source), str(final_target))
```

`shutil.move` 支持跨磁盘移动（底层会退化成"复制 + 删除"），比 `os.rename` 通用。注意它接受字符串路径，所以做了 `str()` 转换。

**知识点 5：失败不中断**

```python
for action in plan.actions:
    try:
        ...
    except (OSError, shutil.Error) as exc:
        failed.append((action, str(exc)))
```

单个文件失败（比如正在被占用）只记录，继续处理后面的。最后统一返回 `failed` 列表，由 `main.py` 决定退出码。

**知识点 6：幂等性**

```python
if file_path.parent == target_dir:
    plan.skipped.append(str(file_path))
    continue
```

已经在分类目录里的文件直接跳过，所以重复执行 `organize` 不会把 `图片/a.jpg` 移到 `图片/图片/a.jpg`。这种"执行多次结果相同"的性质叫**幂等**。

---

### 5.7 history.py：历史与撤销

**职责**：记录每次整理，支持撤销最近一批。

**历史文件长这样**

```json
{
  "batches": [
    {
      "timestamp": "2026-12-17T10:30:00",
      "root": "/Users/you/Downloads",
      "moves": [
        {
          "source": "/Users/you/Downloads/a.jpg",
          "target": "/Users/you/Downloads/图片/a.jpg"
        }
      ]
    }
  ]
}
```

**知识点 1：`json.loads` / `json.dumps`**

```python
data = json.loads(history_file.read_text(encoding="utf-8"))
...
history_file.write_text(
    json.dumps(data, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
```

- `ensure_ascii=False`：中文原样输出，否则会变成 `\u56fe\u7247`
- `indent=2`：格式化缩进，方便人打开查看

**知识点 2：`datetime.now().isoformat()`**

```python
"timestamp": datetime.now().isoformat(timespec="seconds")
```

输出 `2026-12-17T10:30:00`，可读且能直接排序。`timespec="seconds"` 去掉微秒。

**知识点 3：`pop()` 取最后一批**

```python
batch = batches.pop()
```

`list.pop()` 默认弹出最后一个元素（后进先出，栈结构）。撤销的是"最近一次"整理，所以用 pop 而不是 `[0]`。

**知识点 4：倒序还原**

```python
for item in reversed(batch.get("moves", [])):
    ...
```

为什么倒序？假设先移动 `A → 图片/A`，再移动 `图片/A → 文档/A`（理论上不会发生，但嵌套场景类似）。正序还原时第一步的源路径可能已被占用。**逆操作必须按相反顺序执行**。

**知识点 5：分批处理异常**

```python
try:
    source.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(target), str(unique_path(source)))
    restored += 1
except OSError:
    missing.append(str(target))
```

目标文件被用户手动删掉时，`target.exists()` 为假，记为 `missing` 而不是抛异常中断。撤销是"尽力而为"的操作。

**知识点 6：`dict.get` 带默认值**

```python
batch.get("moves", [])
```

历史文件可能被手动改坏，`get` 保证取不到时返回空列表而不是 `KeyError`。

---

### 5.8 reporter.py：报告生成

**职责**：把结果渲染成 Markdown 文件。

**知识点 1：Markdown 表格拼接**

```python
lines = [
    "| 类别 | 数量 | 占用空间 |",
    "| --- | ---: | ---: |",
]
for stat in stats:
    lines.append(f"| {stat.category} | {stat.count} | {human_size(stat.total_size)} |")
return "\n".join(lines) + "\n"
```

`---:` 表示右对齐。`"\n".join(lines)` 比循环 `+=` 拼接更高效，因为字符串不可变，每次 `+=` 都会创建新对象。

**知识点 2：`relative_to` 与 `ValueError`**

```python
try:
    source = action.source.relative_to(plan.root)
except ValueError:
    source = action.source
```

`relative_to` 要求两个路径有包含关系，否则抛 `ValueError`。这里做了兜底：不在根目录下的文件就显示绝对路径。

**知识点 3：`write_report` 自动建目录**

```python
target.parent.mkdir(parents=True, exist_ok=True)
```

用户写 `--report reports/scan.md` 时，`reports/` 可能不存在，这里顺手创建。

---

### 5.9 main.py：命令行入口

**职责**：只做参数解析和分发，不写业务逻辑。

**知识点 1：`add_subparsers`**

```python
subparsers = parser.add_subparsers(
    dest="command",
    required=True,
    metavar="{scan,dedupe,organize,undo}",
)
```

- `dest="command"`：把选中的子命令名存到 `args.command`
- `required=True`：不带子命令时报错（Python 3.7+ 支持）
- `metavar`：自定义帮助里显示的占位符

**知识点 2：`set_defaults(handler=...)` 分发**

```python
scan_parser.set_defaults(handler=cmd_scan)
...
args = parser.parse_args(argv)
return args.handler(args)
```

每个子命令把自己的处理函数"打包"进 `args`，主函数只负责调用。新增命令时只需 `add_parser` + `set_defaults`，不用改分发逻辑——这就是**开闭原则**：对扩展开放，对修改关闭。

对比一下不好的写法：

```python
if args.command == "scan":
    cmd_scan(args)
elif args.command == "dedupe":
    cmd_dedupe(args)
elif ...   # 每加一个命令都要改这里
```

**知识点 3：`action="store_true"` 与 `type=int`**

```python
scan_parser.add_argument("--include-hidden", action="store_true")
dedupe_parser.add_argument("--min-size", type=int, default=1)
```

- `store_true`：出现该参数就是 `True`，默认 `False`
- `type=int`：自动把字符串转成整数，转换失败给出友好报错

**知识点 4：`nargs="?"` 可选位置参数**

```python
undo_parser.add_argument("directory", nargs="?", default=".")
```

`?` 表示这个位置参数可省略，省略时用 `default`。

**知识点 5：退出码**

```python
if __name__ == "__main__":
    sys.exit(main())
```

处理函数返回 `int`，`sys.exit()` 把它变成进程退出码：0 成功，1 失败。这样 `python3 main.py scan /nope && echo ok` 里的 `echo ok` 不会执行。

**知识点 6：交互确认与 `isatty`**

```python
if not sys.stdin.isatty():
    print("非交互环境，请加 --yes 确认执行。")
    return 1
answer = input("确认执行整理？[y/N] ").strip().lower()
```

`isatty()` 判断标准输入是不是终端。在脚本、CI、管道里没有人工输入，直接 `input()` 会卡死，所以先判断再用。

**知识点 7：`argv=None` 便于测试**

```python
def main(argv: list[str] | None = None) -> int:
    args = parser.parse_args(argv)
```

`parse_args(None)` 时读 `sys.argv`，传入列表时读列表。测试里可以 `main(["scan", "/tmp"])` 而不用改全局状态。

---

### 5.10 ui/app.py：图形界面

**职责**：把目录选择、按钮点击事件转发给 `filetidy` 包里的函数。

**知识点 1：`sys.path` 注入**

```python
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
```

直接 `python3 ui/app.py` 时，Python 只把 `ui/` 加进模块搜索路径，找不到 `filetidy` 包。手动把项目根目录插到最前面，是**脚本方式启动**的常见做法。另一种更规范的方式是 `python3 -m ui.app`。

**知识点 2：`tkinter` 基本结构**

```python
root = tk.Tk()
root.title("FileTidy")
root.geometry("980x660")
FileTidyApp(root)
root.mainloop()
```

`mainloop()` 是事件循环，窗口关闭前一直阻塞。

**知识点 3：变量绑定 `StringVar` / `BooleanVar`**

```python
self.directory = tk.StringVar(value=str(Path.home() / "Downloads"))
self.include_hidden = tk.BooleanVar(value=False)

ttk.Entry(toolbar, textvariable=self.directory)
ttk.Checkbutton(toolbar, text="包含隐藏文件", variable=self.include_hidden)
```

控件不直接存值，而是绑定一个变量对象；读取用 `.get()`，程序里改值界面自动更新。这是 Tkinter 的**数据驱动**方式。

**知识点 4：`grid` 布局与 `columnconfigure`**

```python
ttk.Entry(toolbar).grid(row=0, column=1, sticky="ew")
toolbar.columnconfigure(1, weight=1)
```

`sticky="ew"` 让输入框在水平方向拉伸填满；`weight=1` 让第 2 列占据多余空间。两者配合才能做出"输入框跟着窗口变宽"的效果。

**知识点 5：`Treeview` 表格**

```python
self.tree = ttk.Treeview(frame, columns=("first", "second", "third"), show="headings")
self.tree.heading("first", text="名称")
self.tree.column("first", width=420, anchor="w")
self.tree.insert("", "end", values=(stat.category, stat.count, human_size(stat.total_size)))
```

- `show="headings"`：隐藏默认的第一列树形图标列
- `insert("", "end", ...)`：插入到根节点的末尾
- 清空表格要遍历 `get_children()` 再 `delete`

**知识点 6：对话框**

```python
filedialog.askdirectory(...)          # 选目录，取消返回空字符串
messagebox.askyesno("确认", "…")      # 返回 True/False
messagebox.showinfo("完成", "…")
messagebox.showerror("失败", str(exc))
```

**知识点 7：`Text` 组件的只读技巧**

```python
self.log_text.configure(state="normal")
self.log_text.insert("end", message + "\n")
self.log_text.configure(state="disabled")
```

`state="disabled"` 时用户不能编辑，但程序可以临时切回 `normal` 写入。写入后调用 `see("end")` 自动滚到底部。

**知识点 8：界面不写业务**

界面里没有任何"怎么分类、怎么算哈希"的代码，全部调用 `scanner` / `deduper` / `organizer`。这就是**关注点分离**：界面只管交互，逻辑只管计算。答辩时被问"如何测试界面逻辑"，答案就是"界面没有逻辑，逻辑都有测试"。

---

## 6. 三个核心设计

### 6.1 生成器：让内存与目录大小无关

```python
for file_path in _walk(path, include_hidden, errors):
    ...
```

无论目录有 100 个还是 100 万个文件，任意时刻内存里只有一个 `Path`。这是"流式处理"的基本功。

### 6.2 剪枝：先用便宜条件过滤

```text
大小不同 → 不可能重复 → 不算哈希
大小相同 → 才算哈希 → 确认是否真重复
```

类似的剪枝还有：`_walk` 提前剪掉 `.git` / `node_modules`；`build_plan` 跳过已在分类目录里的文件。

### 6.3 计划 / 执行 / 历史：让危险操作可控

```text
build_plan()   → 只读，产出计划
    ↓ 用户确认 / dry-run 查看
execute_plan() → 移动，写历史
    ↓
undo_last()    → 读历史，反向移动
```

任何"会破坏数据"的功能都值得这样拆：**先算清楚，再确认，最后才动手，且留退路**。这个思路比代码本身更值得写进报告。

---

## 7. 标准库清单

| 库                | 用在哪             | 作用               |
| ----------------- | ------------------ | ------------------ |
| `os`              | scanner            | `os.walk` 遍历目录 |
| `pathlib`         | 全部模块           | 面向对象的路径操作 |
| `shutil`          | organizer, history | 移动文件           |
| `hashlib`         | utils              | SHA-256 指纹       |
| `json`            | rules, history     | 读写配置与历史     |
| `argparse`        | main               | 命令行参数解析     |
| `dataclasses`     | models             | 自动生成数据类方法 |
| `collections`     | deduper            | `defaultdict` 分组 |
| `unicodedata`     | utils              | 中文宽度计算       |
| `datetime`        | history            | 时间戳             |
| `tempfile`        | tests              | 临时目录           |
| `unittest`        | tests              | 单元测试           |
| `tkinter` / `ttk` | ui                 | 图形界面           |
| `sys`             | main, ui           | 退出码、模块路径   |

**没有用到任何第三方包**，`pip install` 一次都不需要。

---

## 8. 常用方法速查

### 8.1 `pathlib.Path`

| 成员                                         | 返回              | 示例                          |
| -------------------------------------------- | ----------------- | ----------------------------- |
| `Path("a/b.txt").name`                       | `"b.txt"`         | 文件名                        |
| `.stem`                                      | `"b"`             | 不含扩展名                    |
| `.suffix`                                    | `".txt"`          | 扩展名                        |
| `.parent`                                    | `Path("a")`       | 父目录                        |
| `.with_name("c.txt")`                        | `Path("a/c.txt")` | 替换文件名                    |
| `.exists()`                                  | `bool`            | 是否存在                      |
| `.is_file()` / `.is_dir()` / `.is_symlink()` | `bool`            | 类型判断                      |
| `.stat().st_size`                            | `int`             | 字节数                        |
| `.resolve()`                                 | `Path`            | 绝对路径                      |
| `.expanduser()`                              | `Path`            | 展开 `~`                      |
| `.relative_to(root)`                         | `Path`            | 相对路径（可能 `ValueError`） |
| `.mkdir(parents=True, exist_ok=True)`        | `None`            | 建目录                        |
| `.read_text(encoding="utf-8")`               | `str`             | 读文本                        |
| `.write_text(s, encoding="utf-8")`           | `int`             | 写文本                        |
| `/` 运算符                                   | `Path`            | 路径拼接                      |

### 8.2 `os.walk`

```python
for dirpath, dirnames, filenames in os.walk(root, topdown=True, onerror=callback):
    ...
```

- `dirnames[:] = [...]` 原地修改实现剪枝
- `onerror(exc)` 处理无法访问的目录
- `topdown=False` 时子目录先访问（本项目未使用）

### 8.3 `hashlib`

```python
digest = hashlib.sha256()          # 创建哈希对象
digest.update(chunk)               # 喂数据，可多次
digest.hexdigest()                 # 十六进制字符串
```

### 8.4 `json`

```python
json.loads(text)                              # 字符串 -> 对象
json.dumps(obj, ensure_ascii=False, indent=2) # 对象 -> 字符串
```

### 8.5 `argparse`

| API                                                           | 作用                   |
| ------------------------------------------------------------- | ---------------------- |
| `ArgumentParser(prog=, description=)`                         | 创建解析器             |
| `add_argument(name, help=, type=, default=, action=, nargs=)` | 添加参数               |
| `add_subparsers(dest=, required=, metavar=)`                  | 子命令容器             |
| `add_parser(name, help=)`                                     | 添加一个子命令         |
| `set_defaults(handler=func)`                                  | 给参数空间绑定函数     |
| `parse_args(argv)`                                            | 解析，返回 `Namespace` |

### 8.6 `dataclasses`

```python
@dataclass
class Point:
    x: int
    y: int = 0
    tags: list[str] = field(default_factory=list)   # 可变默认值必须用 factory
```

### 8.7 `unittest`

| 方法                                    | 作用               |
| --------------------------------------- | ------------------ |
| `setUp()` / `tearDown()`                | 每个用例前后执行   |
| `assertEqual(a, b)`                     | 相等               |
| `assertTrue(x)` / `assertFalse(x)`      | 真假               |
| `assertRaises(Error)`                   | 断言抛异常         |
| `unittest.main()`                       | 直接运行本文件     |
| `python3 -m unittest discover -s tests` | 发现并运行整个目录 |

### 8.8 `tkinter` / `ttk`

| 控件 / 方法                              | 作用         |
| ---------------------------------------- | ------------ |
| `tk.Tk()`                                | 主窗口       |
| `mainloop()`                             | 事件循环     |
| `ttk.Frame`                              | 容器         |
| `ttk.Entry` + `StringVar`                | 输入框       |
| `ttk.Checkbutton` + `BooleanVar`         | 复选框       |
| `ttk.Button(command=...)`                | 按钮与回调   |
| `ttk.Treeview`                           | 表格         |
| `ttk.Scrollbar`                          | 滚动条       |
| `filedialog.askdirectory()`              | 选目录       |
| `messagebox.askyesno/showinfo/showerror` | 对话框       |
| `.pack()` / `.grid()`                    | 两种布局方式 |
| `.configure(state=...)`                  | 修改控件状态 |

---

## 9. 课本知识点索引

按常见教材章节整理，方便对照写实验报告。

| 章节                   | 知识点                               | 项目中的位置                             |
| ---------------------- | ------------------------------------ | ---------------------------------------- |
| 第 2 章 变量与数据类型 | int / float / str / bool             | `utils.human_size`                       |
|                        | 类型转换                             | `int(value)`、`str(path)`                |
|                        | 运算符                               | `//`、`%`、`/`、`**` 无，`/` 路径重载    |
| 第 3 章 流程控制       | if / elif / else                     | 全项目                                   |
|                        | for 循环                             | 全项目                                   |
|                        | while 循环                           | `utils.unique_path`                      |
|                        | break / continue                     | `scanner._walk`                          |
| 第 4 章 序列           | list                                 | `plan.actions`、`lines`                  |
|                        | tuple                                | `failed.append((action, str(exc)))`      |
|                        | 切片赋值                             | `dirnames[:] = kept`                     |
|                        | 列表推导式                           | `kept = [name for name in dirnames ...]` |
|                        | `sorted(key=, reverse=)`             | `deduper.find_duplicates`                |
| 第 5 章 字典与集合     | dict                                 | `DEFAULT_RULES`、`categories`            |
|                        | `items()` / `get()` / `setdefault()` | `rules.py`、`history.py`                 |
|                        | 字典推导式                           | `group_by_size` 的返回值                 |
|                        | set                                  | `claimed` 占位集合                       |
| 第 6 章 函数           | 参数默认值                           | `include_hidden=False`                   |
|                        | 关键字参数                           | 大量调用处                               |
|                        | 多返回值                             | `return restored, missing`               |
|                        | 作用域                               | 模块级常量                               |
| 第 7 章 模块与包       | import                               | 全项目                                   |
|                        | `__init__.py`                        | `filetidy/__init__.py`                   |
|                        | `if __name__ == "__main__"`          | `main.py`、`ui/app.py`                   |
| 第 8 章 文件与异常     | 文本读写                             | `history.py`、`reporter.py`              |
|                        | 编码 `encoding="utf-8"`              | 所有读写                                 |
|                        | `try/except/else`                    | `scanner.py`、`organizer.py`             |
|                        | 捕获多个异常                         | `except (OSError, json.JSONDecodeError)` |
|                        | 自定义异常信息                       | `raise ValueError(...)`                  |
|                        | 上下文管理器                         | `with path.open("rb")`                   |
| 第 9 章 面向对象       | 类的定义                             | `models.py`                              |
|                        | `__init__`                           | `@dataclass` 自动生成                    |
|                        | 属性与方法                           | `OrganizePlan.total_size`                |
|                        | `@property`                          | `DuplicateGroup.reclaimable`             |
|                        | 封装                                 | 私有函数 `_walk`、`_read`                |
|                        | 组合                                 | `ScanResult` 持有 `CategoryStat`         |
| 第 10 章 常用标准库    | `os` / `pathlib`                     | `scanner.py`                             |
|                        | `json`                               | `rules.py`、`history.py`                 |
|                        | `hashlib`                            | `utils.sha256_of`                        |
|                        | `datetime`                           | `history.record_batch`                   |
|                        | `argparse`                           | `main.py`                                |
|                        | `dataclasses`                        | `models.py`                              |
|                        | `collections`                        | `deduper.py`                             |
| 第 11 章 图形界面      | 窗口与控件                           | `ui/app.py`                              |
|                        | 事件与回调                           | 按钮 `command=`                          |
|                        | 变量绑定                             | `StringVar` / `BooleanVar`               |
|                        | 布局管理                             | `grid` / `pack`                          |
| 第 12 章 测试与工程    | 单元测试                             | `tests/`                                 |
|                        | 断言                                 | `assertEqual` 等                         |
|                        | 模块化设计                           | 8 个业务模块                             |
|                        | 生成器（进阶）                       | `scanner._walk`                          |
|                        | 类型注解（进阶）                     | 全项目函数签名                           |

---

## 10. 测试

```bash
python3 -m unittest discover -s tests -v
```

预期结果：

```text
Ran 21 tests in 0.04s

OK
```

**测试覆盖了哪些情况**

| 用例                                                | 验证点                            |
| --------------------------------------------------- | --------------------------------- |
| `test_counts_visible_files_only`                    | 隐藏文件默认不计入                |
| `test_categories_are_grouped`                       | 图片/文档分类正确                 |
| `test_include_hidden`                               | `--include-hidden` 生效           |
| `test_missing_directory_raises`                     | 目录不存在抛 `FileNotFoundError`  |
| `test_file_path_is_not_a_directory`                 | 传文件路径抛 `NotADirectoryError` |
| `test_finds_same_content_files`                     | 三份相同内容合成一组              |
| `test_same_size_different_content_is_not_duplicate` | 同大小不同内容不误判              |
| `test_min_size_filters_small_files`                 | `min_size` 过滤生效               |
| `test_groups_sorted_by_reclaimable`                 | 按可回收空间降序                  |
| `test_choose_keeper_shortest`                       | 保留策略能选出正确文件            |
| `test_apply_keeps_newest_and_moves_others`          | 去重保留最新、其余进隔离区        |
| `test_apply_can_be_undone`                          | 去重操作可整体撤销                |
| `test_plan_duplicates_does_not_move_files`          | 预览阶段不动文件、目标正确        |
| `test_quarantine_is_ignored_by_next_scan`           | 隔离区不会被二次扫描              |
| `test_build_plan_does_not_touch_files`              | 计划阶段不动文件                  |
| `test_default_plan_ignores_subdirectories`          | 默认只整理当前层                  |
| `test_recursive_plan_includes_subdirectories`       | `--recursive` 才深入子目录        |
| `test_execute_moves_files_into_category_folders`    | 执行后落到正确目录                |
| `test_name_conflict_gets_suffix`                    | 重名追加 `(1)`                    |
| `test_undo_restores_original_locations`             | 撤销还原到原路径                  |
| `test_second_run_skips_organized_files`             | 重复执行幂等                      |

**测试的三条原则**

1. 用 `tempfile.TemporaryDirectory()` 造临时目录，跑完自动清理，不污染真实文件
2. 每个用例自己准备数据（`setUp`），用例之间互不依赖
3. 断言要具体：断言"文件在 `图片/photo.jpg`"，而不是"文件存在"

---

## 11. 常见错误与排查

| 现象                                              | 原因                                     | 解决                                                    |
| ------------------------------------------------- | ---------------------------------------- | ------------------------------------------------------- |
| `ModuleNotFoundError: No module named 'filetidy'` | 不在项目根目录运行                       | `cd` 到项目根目录再执行                                 |
| `python3 ui/app.py` 报找不到包                    | 脚本方式启动路径不对                     | 已用 `sys.path.insert` 处理；或改用 `python3 -m ui.app` |
| 整理后文件名多了 `(1)`                            | 目标目录已有同名文件                     | 正常保护行为，不会覆盖                                  |
| `undo` 提示"没有可撤销的整理记录"                 | 目录下没有 `.filetidy_history.json`      | 确认在整理时用的同一目录执行 undo                       |
| 扫描结果比系统里少                                | 默认跳过隐藏文件、`.git`、`node_modules` | 加 `--include-hidden`                                   |
| 整理后子目录里的文件没变                          | 默认只整理当前层（`max_depth=0`）        | 加 `--recursive` 才会进入子目录                         |
| 去重后文件"消失"了                                | `--apply` 把副本移到了 `_重复文件/组N/`  | 去 `_重复文件` 里找，或执行 `undo` 整体还原             |
| 去重后又扫出同样的重复                            | 隔离区可能被自定义了别的名字             | 隔离区默认 `_重复文件`，会被自动跳过                    |
| 中文表格错位                                      | 用了 `len()` 算宽度                      | 用 `utils.text_width`                                   |
| 去重把空文件算成重复                              | 空文件哈希相同                           | 保持 `--min-size 1` 默认值                              |
| `SyntaxError: unsupported operand type(s) for \|` | Python < 3.10                            | 升级 Python，或把 `str \| Path` 改成 `Union[str, Path]` |

---

## 12. 二次开发练习

由易到难，适合写进"项目改进"部分。

**入门**

1. 在 `scan` 输出里增加"平均文件大小"一列
2. 让 `dedupe` 显示每组占用的绝对路径长度（最短路径优先保留）
3. 给 `rules.py` 增加"课程资料 / 实验报告"两个类别

**进阶**

4. `scan --top 10`：只显示占用最大的 10 个文件
5. `scan --report` 支持导出 CSV，方便用 Excel 打开
6. `organize` 支持按修改日期分目录（`2026-12/`），需要 `datetime.fromtimestamp`
7. 把 `print` 换成 `logging`，同时输出到文件

**挑战**

8. `organize` 支持"移动到回收站"而不是直接分类（`send2trash` 是第三方库，或用 `~/.Trash`）
9. 给 `history` 增加 `undo --steps 2`，连续撤销多批
10. 用 `concurrent.futures.ThreadPoolExecutor` 并行计算哈希（IO 密集，线程有效）
11. 给 `ui/app.py` 加进度条 `ttk.Progressbar`，把耗时操作放到子线程，用 `root.after` 更新界面

---

## 13. 术语表

| 术语                | 含义                                  |
| ------------------- | ------------------------------------- |
| 生成器（generator） | 用 `yield` 逐个产出值的函数，惰性求值 |
| 剪枝（pruning）     | 用便宜条件提前排除不可能的分支        |
| 幂等（idempotent）  | 执行多次与执行一次结果相同            |
| 哈希（hash）        | 把任意内容映射成固定长度指纹          |
| 数据类（dataclass） | 主要用来装数据、自动生成样板方法的类  |
| 关注点分离          | 界面、业务、数据各管一件事            |
| 计划-执行分离       | 先算方案，再动数据                    |
| 退出码（exit code） | 进程结束时返回的数字，0 表示成功      |
| dry-run             | 只演练不实际执行                      |
| 原子操作            | 要么全部成功，要么全部不生效          |

---
