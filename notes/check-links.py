#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查 notes/ 下的相对链接、图片引用与 Obsidian 嵌入是否有效。

用法：
    python notes/check-links.py
    python notes/check-links.py --unused   # 额外列出 assets/ 中未被引用的文件
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent
MD_LINK = re.compile(r"!?\[[^\]]*\]\((?:<([^>]*)>|([^)]*))\)")
WIKI = re.compile(r"!\[\[([^\]]+)\]\]")
FENCED_CODE = re.compile(r"```.*?```", re.S)
INLINE_CODE = re.compile(r"`[^`\n]*`")


def strip_code(text: str) -> str:
    """去掉围栏代码块和行内代码，避免把示例链接当成真实引用。"""
    return INLINE_CODE.sub("", FENCED_CODE.sub("", text))


def main() -> int:
    show_unused = "--unused" in sys.argv
    files = [p for p in ROOT.rglob("*") if p.is_file()]
    by_name: dict[str, list[Path]] = {}
    for p in files:
        by_name.setdefault(p.name, []).append(p)

    referenced: set[Path] = set()
    problems: list[str] = []
    markdown_files = sorted(ROOT.rglob("*.md"))

    for md in markdown_files:
        text = strip_code(md.read_text(encoding="utf-8-sig"))
        for match in MD_LINK.finditer(text):
            target = (match.group(1) if match.group(1) is not None else match.group(2)).strip()
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = target.split("#", 1)[0].strip()
            if not target:
                continue
            resolved = (md.parent / unquote(target)).resolve()
            if resolved.exists():
                referenced.add(resolved)
            else:
                problems.append(f"{md.relative_to(ROOT)} -> 链接失效: {target}")

        for match in WIKI.finditer(text):
            name = match.group(1).split("|", 1)[0].split("#", 1)[0].strip()
            if "/" in name or "\\" in name:
                resolved = (ROOT / name).resolve()
                if resolved.exists():
                    referenced.add(resolved)
                else:
                    problems.append(f"{md.relative_to(ROOT)} -> 嵌入失效: {name}")
            elif name in by_name:
                referenced.update(p.resolve() for p in by_name[name])
            else:
                problems.append(f"{md.relative_to(ROOT)} -> 嵌入失效: {name}")

    if problems:
        print(f"发现 {len(problems)} 个失效引用：")
        for problem in problems:
            print("  -", problem)
    else:
        print(f"OK：检查 {len(markdown_files)} 个 Markdown 文件，所有本地引用均有效。")

    if show_unused:
        unused = [
            p for p in files
            if "assets" in p.parts and p.suffix.lower() not in {".md", ".txt"} and p.resolve() not in referenced
        ]
        if unused:
            print(f"\nassets/ 中未被引用的文件（{len(unused)} 个，可按需清理）：")
            for p in sorted(unused):
                print("  -", p.relative_to(ROOT))
        else:
            print("\nassets/ 中没有未引用文件。")

    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
