"""Command-line and JSON bridge for the FolioSail Windows client."""

import argparse
import contextlib
import json
import sys
from pathlib import Path

from convert import browser_path, convert
from files import asset, json_data
from product import NAME, VERSION
from project import Project, parse

for f in (sys.stdin, sys.stdout, sys.stderr):
    if f and hasattr(f, "reconfigure"):
        f.reconfigure(encoding="utf-8", errors="replace")


def call(op, a, progress=lambda *args: None):
    if op == "convert":
        return convert(
            a["paths"], a["target"], a.get("out", ""), a.get("quality", 94), a.get("merge", False)
        )
    if op == "parse":
        return parse(a["file"], a.get("out", ""), a.get("fast", False), progress)
    if op == "doctor":
        from agent import codex_path

        return {
            "name": NAME,
            "version": VERSION,
            "browser": browser_path(),
            "codex": codex_path(),
            "cli": str(
                Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve()
            ),
        }
    p = Project(a["project"])
    if op == "status":
        return p.status()
    if op == "validate":
        missing = p.validate()
        return {"ready": not missing, "missing": missing, **p.status()}
    if op == "read":
        return p.page(a["page"], ui=a.get("ui", False), pending=a.get("pending", False))
    if op == "image":
        from files import data_url

        b = p.ids.get(a["id"])
        if not b or not b.get("image"):
            raise ValueError("未找到图片编号。")
        return {"url": data_url(asset(p.root, b["image"]).read_bytes())}
    if op == "apply":
        data = json_data(a["file"]) if a.get("file") else a
        if not isinstance(data, dict) or "items" not in data:
            raise ValueError("译文文件需包含 items 数组。")
        return p.update(
            data["items"],
            data.get("revision"),
            data.get("glossary"),
            allow_clear=a.get("ui", False),
        )
    if op == "export":
        from paper import export

        return export(p, a.get("format", "pdf"), a.get("out", ""), a.get("draft", False))
    if op == "translate":
        from agent import translate

        for n in [a["page"]] if a.get("page") is not None else range(1, len(p.pages) + 1):
            progress(n, len(p.pages))
            translate(p, n)
        return p.status()
    raise ValueError("不支持的操作。")


def cli():
    arg = argparse.ArgumentParser(description=f"{NAME} · 本地格式转换与论文翻译")
    arg.add_argument("--version", action="version", version=f"{NAME} {VERSION}")
    commands = arg.add_subparsers(dest="op", required=True)
    c = commands.add_parser("convert", help="转换文件，多个图片输入须使用 --merge")
    c.add_argument("paths", nargs="+")
    c.add_argument(
        "--to", dest="target", required=True, choices=["pdf", "jpeg", "jpg", "png", "html"]
    )
    c.add_argument("--out", default="", help="输出目录")
    c.add_argument("--quality", type=int, default=94)
    c.add_argument("--merge", action="store_true")
    c = commands.add_parser("parse", help="解析论文到新工程")
    c.add_argument("file")
    c.add_argument("--out", default="", help="新工程目录，默认与原文件同目录")
    c.add_argument("--fast", action="store_true", help="仅按文本块解析，不启动版面模型")
    for name, description in (
        ("status", "进度"),
        ("validate", "校验完整性"),
        ("read", "读取指定页"),
        ("image", "读取图片（data URL）"),
        ("apply", "导入译文 JSON"),
        ("export", "生成译文"),
        ("translate", "通过 Codex CLI 翻译指定页或全部待译页"),
        ("mcp", "启动项目专属 MCP stdio 服务"),
    ):
        c = commands.add_parser(name, help=description)
        c.add_argument("project")
        if name == "read":
            c.add_argument("--page", type=int, required=True)
            c.add_argument("--pending", action="store_true")
        elif name == "image":
            c.add_argument("--id", required=True)
        elif name == "apply":
            c.add_argument("file", help="JSON 文件或 - 读取标准输入")
        elif name == "translate":
            group = c.add_mutually_exclusive_group(required=True)
            group.add_argument("--page", type=int)
            group.add_argument("--all", action="store_true")
        elif name == "export":
            c.add_argument("--format", default="pdf", choices=["pdf", "bilingual", "md"])
            c.add_argument("--out", default="")
            c.add_argument("--draft", action="store_true")
    commands.add_parser("doctor", help="检查浏览器与 Codex CLI")
    commands.add_parser("rpc", help=argparse.SUPPRESS)
    a = vars(arg.parse_args())
    if a["op"] == "mcp":
        from agent import serve

        return serve(a["project"])
    rpc = a["op"] == "rpc"
    output = sys.stdout

    def emit(obj):
        print(json.dumps(obj, ensure_ascii=False), file=output, flush=True)

    try:
        if rpc:
            a = json.load(sys.stdin)
        elif a["op"] == "apply" and a["file"] == "-":
            data = json.load(sys.stdin)
            a = {
                "op": "apply",
                "project": a["project"],
                "items": data["items"],
                "revision": data.get("revision"),
                "glossary": data.get("glossary"),
            }

        def progress(n, total):
            if rpc:
                emit({"progress": [n, total]})
            else:
                print(f"{n}/{total}", file=sys.stderr)

        with contextlib.redirect_stdout(sys.stderr):
            result = call(a["op"], a, progress)
        emit({"result": result} if rpc else result)
    except Exception as e:
        error = str(e).split("\n")[0][:350] or type(e).__name__
        if rpc:
            emit({"error": error})
        else:
            print(json.dumps({"error": error}, ensure_ascii=False), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(cli())
