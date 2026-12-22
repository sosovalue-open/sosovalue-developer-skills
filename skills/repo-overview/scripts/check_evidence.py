#!/usr/bin/env python3
"""离线核对交接文档的本地源码链接。只读取仓库内文件，不执行项目代码。"""

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit


FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
INLINE_CODE = re.compile(r"(`+).*?\1")
LINK = re.compile(r"\[[^\]\n]*\]\(([^()\n]+)\)")
LINES = re.compile(r"L([1-9][0-9]*)(?:-L([1-9][0-9]*))?")


def source_links(markdown):
    """只处理约定的行内链接，忽略示例代码、外部网页和普通章节锚点。"""
    fence = None
    for number, line in enumerate(markdown.splitlines(), 1):
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = None
            continue
        if marker:
            fence = marker[1]
            continue
        for link in LINK.finditer(INLINE_CODE.sub("", line)):
            dest = link[1].strip().strip("<>")
            if re.search(r"#L(?:[0-9]|\Z|-)", dest) and not dest.lower().startswith(
                ("https://", "http://")
            ):
                yield number, dest


def validate(dest, root, doc, counts):
    """先检查路径和行区间，再统计行数。相同文件在本次验证中只读一次。"""
    url = urlsplit(dest)
    match = LINES.fullmatch(url.fragment)
    if not match:
        return "行号格式应为 #L12 或 #L12-L20"
    first = int(match[1])
    last = int(match[2] or match[1])
    if first > last:
        return "起始行超过结束行"

    name = unquote(url.path, errors="strict")
    if url.scheme or url.netloc or url.query or not name or Path(name).is_absolute():
        return "请使用相对文档的本地文件路径"
    target = (doc.parent / name).resolve()
    if root not in target.parents or target == doc:
        return "链接越出仓库或指向交接文档自身"
    parts = [part.casefold() for part in target.relative_to(root).parts]
    suffix = target.suffix.casefold()
    sample = suffix in {".example", ".sample", ".template"}
    env_file = parts[-1] == ".env" or (parts[-1].startswith(".env.") and not sample)
    if ".git" in parts or env_file or suffix in {".pem", ".key", ".p12", ".pfx"}:
        return "请改引配置定义或脱敏示例"
    if not target.is_file():
        return "找不到目标文件"
    if target not in counts:
        with target.open("rb") as source:
            counts[target] = sum(1 for _ in source)
    if last > counts[target]:
        return f"引用到第 {last} 行，文件只有 {counts[target]} 行"
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", nargs="?", default="docs/SERVICE_OVERVIEW.md")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="仓库根目录")
    args = parser.parse_args()
    try:
        root = args.root.resolve(strict=True)
        doc = (root / args.document).resolve(strict=True)
        if root not in doc.parents or not doc.is_file():
            parser.error("文档必须是仓库内的普通文件")
        content = doc.read_text(encoding="utf-8")
    except (OSError, RuntimeError, ValueError):
        parser.error("无法读取仓库或 UTF-8 文档")

    counts = {}
    total = failed = 0
    for number, dest in source_links(content):
        total += 1
        try:
            issue = validate(dest, root, doc, counts)
        except (OSError, RuntimeError, ValueError):
            issue = "无法读取目标或链接格式错误"
        if issue:
            print(f"文档第 {number} 行，{issue}", file=sys.stderr)
            failed += 1
    if not total:
        print("未找到本地源码行号链接，请按约定格式补充证据。", file=sys.stderr)
        return 1
    print(f"源码行号链接共 {total} 处，通过 {total - failed} 处，异常 {failed} 处。")
    return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())
