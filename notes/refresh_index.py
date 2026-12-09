#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一键刷新 notes/README.md 的目录树与文档索引。

用法：
    python notes/refresh_index.py
    python notes/refresh_index.py --no-check

工作方式：
- 扫描 notes/ 下的全部 Markdown 文件；
- 重新生成 README 中 <!-- AUTO-INDEX:START --> 与 <!-- AUTO-INDEX:END --> 之间的内容；
- 表格“内容”列优先沿用 README 里已有的描述，新文件自动摘取正文第一段；
- 章节文件按“第N章-*.md”自动合并，占位章节折叠成一行；
- 默认调用 check-links.py 做一次链接校验（可用 --no-check 关闭）。

新增文档后只需运行本脚本，不再手工维护目录树和索引表。
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent
README = ROOT / "README.md"
START = "<!-- AUTO-INDEX:START -->"
END = "<!-- AUTO-INDEX:END -->"

# ---------------------------------------------------------------------------
# 可配置项：分组顺序、显示名、根目录文档归类
# ---------------------------------------------------------------------------
GROUP_ORDER = [
    "自动控制原理",
    "现代控制",
    "PI参数整定",
    "FOC与算法",
    "PMSM矢量控制系统模型和MATLAB仿真",
    "电路和硬件",
    "MCU",
]

GROUP_LABELS = {
    "自动控制原理": "自动控制原理",
    "现代控制": "现代控制",
    "PI参数整定": "PI 参数整定",
    "FOC与算法": "FOC 与算法",
    "PMSM矢量控制系统模型和MATLAB仿真": "PMSM 建模与仿真",
    "电路和硬件": "电路和硬件",
    "MCU": "MCU",
}

ROOT_GROUP_ORDER = ["学习路线", "调试记录", "工具与环境", "其他"]
ROOT_PATTERNS = [
    (re.compile(r"学习路线|学习开发方案"), "学习路线"),
    (re.compile(r"^mc_foc_"), "调试记录"),
    (re.compile(r"^Git"), "工具与环境"),
    (re.compile(r"^Python"), "工具与环境"),
]

CHAPTER_RE = re.compile(r"^第(\d+)章-(.+)\.md$")
ASSET_DIR = "assets"
DESC_LIMIT = 72

# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------
@dataclass
class Node:
    label: str
    comment: str = ""
    children: list["Node"] = field(default_factory=list)


def md_path(path: Path) -> str:
    """返回相对 notes/ 的 Markdown 链接目标；含空格或括号时用尖括号包裹。"""
    rel = path.relative_to(ROOT).as_posix()
    if any(ch in rel for ch in " ()<>"):
        return f"<{rel}>"
    return rel


def md_link(path: Path, label: str | None = None) -> str:
    text = label if label is not None else path.name
    return f"[`{text}`]({md_path(path)})"


def clean_desc(text: str) -> str:
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = text.replace("**", "").replace("__", "").replace("`", "")
    text = re.sub(r"\$[^$]*\$", "", text)
    text = re.sub(r"\s+", " ", text).strip(" -—:：")
    if len(text) > DESC_LIMIT:
        text = text[: DESC_LIMIT - 1].rstrip() + "…"
    return text.replace("|", "\\|")


def auto_desc(path: Path) -> str:
    """从正文第一段（优先引用块）提取一句描述。"""
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return ""
    in_code = False
    for line in lines:
        s = line.strip().lstrip("\ufeff")
        if s.startswith("```") or s.startswith("~~~"):
            in_code = not in_code
            continue
        if in_code or not s:
            continue
        if s.startswith("#"):
            continue
        if s.startswith("!["):
            continue
        if s.startswith(">"):
            s = re.sub(r"^>\s*", "", s)
            if not s:
                continue
        if s.startswith("|") or s.startswith("$$") or s in {"---", "***"}:
            continue
        desc = clean_desc(s)
        if desc:
            return desc
    return ""


def is_placeholder(path: Path) -> bool:
    """只有“待整理/待补充/占位”引用块、没有任何正文或标题的文件视为占位。"""
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return False
    in_code = False
    has_body = False
    has_todo = False
    for line in lines:
        s = line.strip().lstrip("\ufeff")
        if s.startswith("```") or s.startswith("~~~"):
            in_code = not in_code
            has_body = True
            continue
        if in_code:
            has_body = True
            continue
        if not s:
            continue
        if s.startswith("#"):
            continue
        if s.startswith(">"):
            if any(word in s for word in ("待整理", "待补充", "占位")):
                has_todo = True
            continue
        has_body = True
    return has_todo and not has_body


def compress_numbers(nums: list[int]) -> str:
    if not nums:
        return ""
    nums = sorted(set(nums))
    parts: list[str] = []
    start = prev = nums[0]
    for n in nums[1:]:
        if n == prev + 1:
            prev = n
            continue
        parts.append(f"{start}～{prev}" if prev > start else str(start))
        start = prev = n
    parts.append(f"{start}～{prev}" if prev > start else str(start))
    return "、".join(parts)


# ---------------------------------------------------------------------------
# 读取旧 README 的描述，按“路径 → 文件名”两级复用
# ---------------------------------------------------------------------------
LINK_RE = re.compile(r"\[(?:`)?([^\]`]+?)(?:`)?\]\((<[^>]+>|[^)]+)\)")


def load_existing_desc(text: str) -> tuple[dict[str, str], dict[str, str]]:
    by_path: dict[str, str] = {}
    by_name: dict[str, str] = {}
    name_counts: dict[str, int] = {}
    for p in ROOT.rglob("*.md"):
        name_counts[p.name] = name_counts.get(p.name, 0) + 1

    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 2:
            continue
        desc = cells[-1]
        if not desc:
            continue
        target = None
        for cell in cells[:-1]:
            m = LINK_RE.search(cell)
            if m:
                target = m.group(2).strip("<>").strip()
                break
        if not target:
            continue
        p = (ROOT / target).resolve()
        if p.exists():
            by_path[str(p)] = desc
        name = Path(target).name
        if name_counts.get(name, 0) == 1:
            by_name[name] = desc
    return by_path, by_name


def get_desc(path: Path, by_path: dict[str, str], by_name: dict[str, str]) -> str:
    key = str(path.resolve())
    if key in by_path:
        return by_path[key]
    if path.name in by_name:
        return by_name[path.name]
    return auto_desc(path) or "—"


# ---------------------------------------------------------------------------
# 目录树
# ---------------------------------------------------------------------------
def root_group_of(path: Path) -> str:
    for pattern, group in ROOT_PATTERNS:
        if pattern.search(path.name):
            return group
    return "其他"


def build_dir_nodes(directory: Path, md_text: str) -> list[Node]:
    entries = list(directory.iterdir())
    files = [e for e in entries if e.is_file()]
    dirs = [e for e in entries if e.is_dir()]

    nodes: list[Node] = []

    # README 优先
    readme = directory / "README.md"
    if readme.is_file():
        nodes.append(Node("README.md"))

    # 章节文件折叠
    chapter_files = sorted(
        [f for f in files if CHAPTER_RE.match(f.name)],
        key=lambda p: int(CHAPTER_RE.match(p.name).group(1)),
    )
    other_files = [f for f in files if f not in chapter_files and f.name != "README.md"]

    if len(chapter_files) >= 3:
        nums = [int(CHAPTER_RE.match(p.name).group(1)) for p in chapter_files]
        done = [
            int(CHAPTER_RE.match(p.name).group(1))
            for p in chapter_files
            if not is_placeholder(p)
        ]
        todo = [n for n in nums if n not in done]
        comment = "# 每章一个文档"
        if done:
            comment += f"；已整理：{compress_numbers(done)}"
        if todo:
            comment += f"；其余 {compress_numbers(todo)} 章占位"
        nodes.append(Node(f"第{nums[0]}章～第{nums[-1]}章-*.md", comment))
    else:
        for f in chapter_files:
            nodes.append(Node(f.name, "# 占位" if is_placeholder(f) else ""))

    # 其余文件
    for f in sorted(other_files, key=lambda p: (p.suffix.lower(), p.name)):
        comment = ""
        if f.name == "check-links.py":
            comment = "# 链接检查脚本"
        elif f.name == "refresh_index.py":
            comment = "# 索引刷新脚本"
        elif f.suffix.lower() == ".md" and is_placeholder(f):
            comment = "# 占位"
        elif f.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}:
            if f.name not in md_text:
                comment = "# 暂未被正文引用"
        nodes.append(Node(f.name, comment))

    # 子目录
    def dir_key(d: Path) -> tuple[int, str]:
        if d.parent == ROOT and d.name in GROUP_ORDER:
            return (GROUP_ORDER.index(d.name), "")
        return (len(GROUP_ORDER), d.name)

    for d in sorted(dirs, key=dir_key):
        if d.name == ASSET_DIR:
            nodes.append(Node("assets/", "# 本主题图片"))
        else:
            nodes.append(Node(d.name + "/", children=build_dir_nodes(d, md_text)))

    return nodes


def render_nodes(nodes: list[Node], prefix: str = "") -> list[str]:
    lines: list[str] = []
    for i, node in enumerate(nodes):
        last = i == len(nodes) - 1
        connector = "└─ " if last else "├─ "
        suffix = f"  {node.comment}" if node.comment else ""
        lines.append(prefix + connector + node.label + suffix)
        if node.children:
            lines.extend(render_nodes(node.children, prefix + ("   " if last else "│  ")))
    return lines


def build_tree(md_text: str) -> str:
    lines = ["notes/"] + render_nodes(build_dir_nodes(ROOT, md_text))
    return "```text\n" + "\n".join(lines) + "\n```"


# ---------------------------------------------------------------------------
# 文档索引
# ---------------------------------------------------------------------------
def all_markdown_files() -> list[Path]:
    return sorted(
        p for p in ROOT.rglob("*.md") if p.resolve() != README.resolve()
    )


def doc_label(path: Path, all_paths: list[Path]) -> str:
    if sum(1 for p in all_paths if p.name == path.name) == 1:
        return path.name
    return path.relative_to(ROOT).as_posix()


def chapter_rows(
    files: list[Path],
    by_path: dict[str, str],
    by_name: dict[str, str],
) -> list[str]:
    rows: list[str] = []
    done = [p for p in files if not is_placeholder(p)]
    todo = [p for p in files if is_placeholder(p)]

    for p in sorted(done, key=lambda x: int(CHAPTER_RE.match(x.name).group(1))):
        rows.append(f"| {md_link(p)} | {get_desc(p, by_path, by_name)} |")

    if todo:
        nums = [int(CHAPTER_RE.match(p.name).group(1)) for p in todo]
        rows.append(f"| 第{compress_numbers(nums)}章（占位） | 占位，待整理 |")
    return rows


def group_table(
    group_dir: Path,
    files: list[Path],
    by_path: dict[str, str],
    by_name: dict[str, str],
    all_paths: list[Path],
) -> list[str]:
    rows: list[str] = []
    readme = group_dir / "README.md"
    if readme in files:
        rows.append(f"| {md_link(readme)} | {get_desc(readme, by_path, by_name)} |")
        files = [p for p in files if p != readme]

    chapters = [p for p in files if p.parent == group_dir and CHAPTER_RE.match(p.name)]
    others = [p for p in files if p not in chapters]
    rows.extend(chapter_rows(chapters, by_path, by_name))

    for p in sorted(others, key=lambda x: x.relative_to(ROOT).as_posix()):
        label = doc_label(p, all_paths)
        rows.append(f"| {md_link(p, label)} | {get_desc(p, by_path, by_name)} |")

    if not rows:
        return []
    return ["| 文档 | 内容 |", "|---|---|", *rows]


def build_index(
    by_path: dict[str, str],
    by_name: dict[str, str],
) -> str:
    all_paths = all_markdown_files()
    groups: dict[str, list[Path]] = {}
    root_files: dict[str, list[Path]] = {}

    for p in all_paths:
        rel = p.relative_to(ROOT)
        if len(rel.parts) == 1:
            root_files.setdefault(root_group_of(p), []).append(p)
            continue
        top = rel.parts[0]
        # 嵌套目录若有自己的 README，只收录该 README，由它维护子索引
        if len(rel.parts) > 2 and (ROOT / top / rel.parts[1] / "README.md").exists():
            if p.name != "README.md":
                continue
        groups.setdefault(top, []).append(p)

    sections: list[str] = ["## 文档索引"]

    ordered = [g for g in GROUP_ORDER if g in groups]
    ordered += sorted(g for g in groups if g not in GROUP_ORDER)
    for g in ordered:
        label = GROUP_LABELS.get(g, g)
        table = group_table(ROOT / g, groups[g], by_path, by_name, all_paths)
        if table:
            sections.extend(["", f"### {label}", "", *table])

    for g in ROOT_GROUP_ORDER:
        files = root_files.get(g)
        if not files:
            continue
        table = group_table(ROOT, files, by_path, by_name, all_paths)
        if table:
            sections.extend(["", f"### {g}", "", *table])

    return "\n".join(sections).strip()


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def refresh() -> None:
    if not README.exists():
        raise SystemExit(f"找不到 {README}")
    text = README.read_text(encoding="utf-8-sig")
    if START not in text or END not in text:
        raise SystemExit(
            f"README 中缺少自动索引标记，请先加入：\n{START}\n{END}"
        )

    before, rest = text.split(START, 1)
    _, after = rest.split(END, 1)

    by_path, by_name = load_existing_desc(text)
    md_text = "\n".join(p.read_text(encoding="utf-8-sig", errors="ignore") for p in all_markdown_files())
    generated = build_tree(md_text) + "\n\n" + build_index(by_path, by_name)
    new_text = before + START + "\n\n" + generated.rstrip() + "\n\n" + END + after
    README.write_text(new_text, encoding="utf-8", newline="\n")
    print(f"已刷新 {README.relative_to(ROOT.parent)}")


def run_check() -> None:
    script = ROOT / "check-links.py"
    if not script.exists():
        return
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=ROOT.parent,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    if result.stdout.strip():
        print("\n" + result.stdout.strip())


def main() -> int:
    parser = argparse.ArgumentParser(description="刷新 notes/README.md 的目录树与索引")
    parser.add_argument("--no-check", action="store_true", help="不运行 check-links.py")
    args = parser.parse_args()
    refresh()
    if not args.no_check:
        run_check()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
