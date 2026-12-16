"""Private desktop requests and project-scoped MCP over standard I/O."""

import contextlib
import json
import os
import sys
from pathlib import Path

from convert import browser_path, convert
from files import asset, data_url, json_data
from product import NAME, VERSION
from project import Project, parse


def desktop(request, progress):
    op = request["op"]
    if op == "environment":
        from agent import codex_path

        return {
            "name": NAME,
            "version": VERSION,
            "browser": browser_path(),
            "codex": codex_path(),
            "engine": str(Path(sys.executable).resolve()),
        }
    if op == "convert":
        return convert(
            request["paths"],
            request["target"],
            request.get("out", ""),
            request.get("quality", 94),
            request.get("merge", False),
        )
    if op == "parse":
        return parse(request["file"], progress=progress)

    project = Project(request["project"])
    if op == "status":
        return project.status()
    if op == "read":
        return project.page(request["page"], ui=True)
    if op == "image":
        block = project.ids.get(request["id"])
        if not block or not block.get("image"):
            raise ValueError("未找到图片编号。")
        return {"url": data_url(asset(project.root, block["image"]).read_bytes())}
    if op == "apply":
        imported = bool(request.get("file"))
        data = json_data(request["file"]) if imported else request
        if not isinstance(data, dict) or "items" not in data:
            raise ValueError("译文文件需包含 items 数组。")
        return project.update(
            data["items"],
            data.get("revision"),
            data.get("glossary"),
            allow_clear=not imported,
        )
    if op == "export":
        from paper import export

        return export(
            project, request["format"], request.get("out", ""), request.get("draft", False)
        )
    if op == "translate":
        from agent import translate

        return translate(project, request["page"])
    raise ValueError("不支持的操作。")


def main():
    if len(sys.argv) != 1 or sys.stdin is None or sys.stdin.isatty():
        return 2
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    root = os.environ.get("FOLIOSAIL_MCP_PROJECT")
    if root:
        from agent import serve

        try:
            project = Project(root)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"无法打开 FolioSail 工程。{exc}", file=sys.stderr)
            return 1
        return serve(project.root)

    output = sys.stdout

    def emit(obj):
        print(json.dumps(obj, ensure_ascii=False), file=output, flush=True)

    def progress(n, total):
        emit({"progress": [n, total]})

    try:
        with contextlib.redirect_stdout(sys.stderr):
            result = desktop(json.load(sys.stdin), progress)
        emit({"result": result})
    except Exception as exc:
        emit({"error": str(exc).split("\n")[0][:350] or type(exc).__name__})
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
