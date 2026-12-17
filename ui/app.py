"""FileTidy 的 Tkinter 图形界面（可选，业务逻辑全部复用 filetidy 包）。"""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from filetidy import deduper, history, organizer, scanner
from filetidy.utils import human_size


class FileTidyApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("FileTidy — 文件整理助手")
        self.root.geometry("980x660")
        self.root.minsize(820, 560)

        self.directory = tk.StringVar(value=str(Path.home() / "Downloads"))
        self.include_hidden = tk.BooleanVar(value=False)
        self.recursive = tk.BooleanVar(value=False)
        self.pending_plan: organizer.OrganizePlan | None = None

        self._build_toolbar()
        self._build_table()
        self._build_log()

    # ---------- 界面构建 ----------

    def _build_toolbar(self) -> None:
        toolbar = ttk.Frame(self.root, padding=(16, 14, 16, 8))
        toolbar.pack(fill="x")

        ttk.Label(toolbar, text="工作目录").grid(row=0, column=0, padx=(0, 8))
        ttk.Entry(toolbar, textvariable=self.directory).grid(row=0, column=1, sticky="ew")
        ttk.Button(toolbar, text="选择…", command=self.choose_directory).grid(row=0, column=2, padx=8)
        ttk.Checkbutton(
            toolbar,
            text="包含隐藏文件",
            variable=self.include_hidden,
        ).grid(row=0, column=3, padx=(0, 8))
        ttk.Checkbutton(
            toolbar,
            text="递归子目录",
            variable=self.recursive,
        ).grid(row=0, column=4)

        toolbar.columnconfigure(1, weight=1)

        actions = ttk.Frame(self.root, padding=(16, 0, 16, 8))
        actions.pack(fill="x")
        buttons = [
            ("扫描统计", self.do_scan),
            ("查找重复", self.do_dedupe),
            ("去重隔离", self.do_dedupe_apply),
            ("预览整理", self.do_preview),
            ("执行整理", self.do_execute),
            ("撤销上次", self.do_undo),
        ]
        for index, (label, command) in enumerate(buttons):
            ttk.Button(actions, text=label, command=command).grid(row=0, column=index, padx=(0, 8))

    def _build_table(self) -> None:
        frame = ttk.Frame(self.root, padding=(16, 0, 16, 8))
        frame.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(frame, columns=("first", "second", "third"), show="headings")
        self.tree.heading("first", text="名称")
        self.tree.heading("second", text="数量")
        self.tree.heading("third", text="大小")
        self.tree.column("first", width=420, anchor="w")
        self.tree.column("second", width=100, anchor="center")
        self.tree.column("third", width=140, anchor="e")

        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _build_log(self) -> None:
        frame = ttk.Frame(self.root, padding=(16, 0, 16, 16))
        frame.pack(fill="both")

        self.log_text = tk.Text(frame, height=9, wrap="word", state="disabled")
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.log("选择目录后，先「预览整理」查看计划，确认无误再「执行整理」。")

    # ---------- 辅助方法 ----------

    def _log(self, message: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _set_headings(self, first: str, second: str, third: str) -> None:
        self.tree.heading("first", text=first)
        self.tree.heading("second", text=second)
        self.tree.heading("third", text=third)

    def _clear(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)

    def choose_directory(self) -> None:
        selected = filedialog.askdirectory(initialdir=self.directory.get() or str(Path.home()))
        if selected:
            self.directory.set(selected)
            self.pending_plan = None

    def _run(self, title: str, func) -> None:
        try:
            func()
        except (FileNotFoundError, NotADirectoryError, ValueError, OSError) as exc:
            messagebox.showerror(title, str(exc))
            self._log(f"[错误] {exc}")

    # ---------- 功能 ----------

    def do_scan(self) -> None:
        self._run("扫描失败", self._scan)

    def _scan(self) -> None:
        result = scanner.scan(self.directory.get(), include_hidden=self.include_hidden.get())
        self._clear()
        self._set_headings("类别", "数量", "占用空间")
        for stat in sorted(result.categories.values(), key=lambda item: item.total_size, reverse=True):
            if stat.count:
                self.tree.insert("", "end", values=(stat.category, stat.count, human_size(stat.total_size)))
        self._log(f"扫描完成：{result.total_files} 个文件，共 {human_size(result.total_size)}。")

    def do_dedupe(self) -> None:
        self._run("检测失败", self._dedupe)

    def _dedupe(self) -> None:
        groups = deduper.find_duplicates(
            self.directory.get(),
            include_hidden=self.include_hidden.get(),
        )
        self._clear()
        self._set_headings("重复组", "份数", "可回收")
        for index, group in enumerate(groups, 1):
            self.tree.insert(
                "",
                "end",
                values=(f"第 {index} 组：{group.files[0].name}", len(group.files), human_size(group.reclaimable)),
            )
        total = sum(group.reclaimable for group in groups)
        self._log(f"发现 {len(groups)} 组重复文件，可回收 {human_size(total)}。")

    def do_dedupe_apply(self) -> None:
        self._run("去重失败", self._dedupe_apply)

    def _dedupe_apply(self) -> None:
        groups = deduper.find_duplicates(
            self.directory.get(),
            include_hidden=self.include_hidden.get(),
        )
        if not groups:
            messagebox.showinfo("提示", "没有发现重复文件。")
            return
        if not messagebox.askyesno(
            "确认",
            f"共 {len(groups)} 组重复，每组保留最新的一份，其余移到 _重复文件。确认执行？",
        ):
            return

        kept, moved, failed = deduper.apply_duplicates(self.directory.get(), groups)
        self._log(f"已保留 {len(kept)} 个文件，移动 {len(moved)} 个副本到 _重复文件。")
        for path, reason in failed:
            self._log(f"[失败] {path}: {reason}")
        if moved:
            self._log("可以点「撤销上次」整体还原。")
        messagebox.showinfo("完成", f"已移动 {len(moved)} 个副本。")

    def do_preview(self) -> None:
        self._run("生成计划失败", self._preview)

    def _preview(self) -> None:
        plan = organizer.build_plan(
            self.directory.get(),
            include_hidden=self.include_hidden.get(),
            max_depth=None if self.recursive.get() else 0,
        )
        self.pending_plan = plan
        self._clear()
        self._set_headings("原文件", "", "目标文件夹")

        for action in plan.actions[:300]:
            try:
                target = str(action.target.parent.relative_to(plan.root))
            except ValueError:
                target = str(action.target.parent)
            self.tree.insert("", "end", values=(action.source.name, "", target))

        self._log(f"计划移动 {len(plan.actions)} 个文件，共 {human_size(plan.total_size)}。")
        if len(plan.actions) > 300:
            self._log("（表格只显示前 300 条，实际执行会处理全部）")

    def do_execute(self) -> None:
        self._run("执行失败", self._execute)

    def _execute(self) -> None:
        plan = self.pending_plan
        if plan is None or not plan.actions:
            messagebox.showinfo("提示", "请先「预览整理」生成计划。")
            return
        if not messagebox.askyesno("确认", f"即将移动 {len(plan.actions)} 个文件，确认执行？"):
            return

        moved, failed = organizer.execute_plan(plan)
        self.pending_plan = None
        self._log(f"已移动 {len(moved)} 个文件。")
        for action, reason in failed:
            self._log(f"[失败] {action.source}: {reason}")
        if moved:
            self._log("可以点「撤销上次」还原这次操作。")
        messagebox.showinfo("完成", f"已移动 {len(moved)} 个文件，失败 {len(failed)} 个。")

    def do_undo(self) -> None:
        self._run("撤销失败", self._undo)

    def _undo(self) -> None:
        history_file = history.default_history_path(Path(self.directory.get()))
        restored, missing = history.undo_last(history_file)
        if restored == 0 and not missing:
            messagebox.showinfo("提示", "没有可撤销的整理记录。")
            return
        self._log(f"已还原 {restored} 个文件。")
        for item in missing:
            self._log(f"[跳过] 目标已不存在：{item}")
        messagebox.showinfo("完成", f"已还原 {restored} 个文件。")


def main() -> None:
    root = tk.Tk()
    FileTidyApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
