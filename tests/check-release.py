"""Run locally with .venv Python; uses the offline Windows build without a Codex request."""

import base64
import json
import subprocess
import tempfile
from pathlib import Path

import pymupdf
from PIL import Image
from samples import fixtures

EXE = Path("dist/Folio/folio-cli.exe").resolve()


def run(*args):
    p = subprocess.run([EXE, *map(str, args)], capture_output=True, encoding="utf8", timeout=170)
    assert not p.returncode, (args, p.stderr[-800:])
    return json.loads(p.stdout)


def verify_pdf(path, phrase):
    with pymupdf.open(path) as doc:
        content = "".join(p.get_text() for p in doc)
        assert phrase in content and "BadScript" not in content, (path, content[:300])
        print(path.name, doc.page_count, phrase, flush=True)


def check_stdio(root):
    sample = root / "scan.pdf"
    with pymupdf.open() as doc:
        doc.new_page().draw_rect((10, 10, 60, 100))
        doc.save(sample)
    path = run("parse", sample, "--fast")["project"]
    # Invalid page values must not silently trigger --all.
    invalid = subprocess.run([EXE, "read", path, "--page", "0"], capture_output=True, timeout=10)
    assert invalid.returncode
    messages = [
        {"method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
        {"method": "tools/list"},
    ]
    for name, arguments in [
        ("paper_status", {}),
        ("paper_read", {"page": 1, "pending": True}),
        ("paper_image", {"page": 1, "id": "p0001-b001"}),
        (
            "paper_apply",
            {"revision": 0, "items": [{"id": "p0001-b001", "translation": "矩形图示"}]},
        ),
        ("paper_export", {"format": "md"}),
    ]:
        messages.append({"method": "tools/call", "params": {"name": name, "arguments": arguments}})
    rows = [json.dumps({"jsonrpc": "2.0", "id": i, **msg}) for i, msg in enumerate(messages)]
    rows.insert(1, json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))
    proc = subprocess.run(
        [EXE, "mcp", path],
        input="\n".join(rows) + "\n",
        capture_output=True,
        timeout=25,
        encoding="utf8",
    )
    assert not proc.returncode, proc.stderr[-600:]
    responses = [json.loads(line) for line in proc.stdout.splitlines()]
    assert [r["id"] for r in responses] == list(range(7))
    results = [r["result"] for r in responses]
    assert results[0]["protocolVersion"] == "2025-06-18"
    assert len(results[1]["tools"]) == 5
    assert not any(r.get("isError") for r in results)
    assert base64.b64decode(results[4]["content"][0]["data"]).startswith(b"\x89PNG")
    output = Path(json.loads(results[-1]["content"][0]["text"])["path"])
    assert "矩形图示" in output.read_text("utf-8")
    print("MCP stdio OK", flush=True)


def test_all(root):
    fixtures(root)
    check_stdio(root)
    for filename, phrase in [
        ("文稿.md", "文档转换测试"),
        ("sample.html", "中文页面"),
        ("稿件.docx", "中文测试文档"),
        ("book.mobi", "电子书正文"),
    ]:
        dest = run("convert", root / filename, "--to", "pdf")
        verify_pdf(Path(dest["path"]), phrase)
    html = Path(run("convert", root / "文稿.md", "--to", "html")["path"]).read_text(
        encoding="utf-8"
    )
    assert "data:image/png" in html and "<math" in html and "<table" in html
    for name, f in [("图 1.png", "jpeg"), ("picture.jpg", "png")]:
        path = run("convert", root / name, "--to", f)["path"]
        with Image.open(path) as im:
            assert im.format == f.upper() and im.size == (600, 260)
            if f == "jpeg":
                assert im.getpixel((0, 0)) == (255, 255, 255)
        print(name, f, flush=True)
    for args, count in [([], 1), ([root / "picture.jpg", "--merge"], 2)]:
        with pymupdf.open(run("convert", root / "图 1.png", *args, "--to", "pdf")["path"]) as doc:
            assert len(doc) == count
            assert doc[0].rect.width / doc[0].rect.height == 600 / 260
    src = Path("../../research/literature/papers/VideoJev-arXiv-2610.18615v1.pdf")
    zh = Path("../../output/pdf/VideoJev-zh/VideoJev-zh.md")
    if not (src.exists() and zh.exists()):
        return
    with pymupdf.open(src) as original, pymupdf.open() as short:
        short.insert_pdf(original, from_page=0, to_page=0)
        short.save(root / "VideoJev.pdf")
    project = run("parse", root / "VideoJev.pdf")["project"]
    page = run("read", project, "--page", 1, "--pending")
    abstract = (
        zh.read_text(encoding="utf8")
        .split("## 摘要")[1]
        .split("[论文原文]")[0]
        .strip()
        .replace("**", "")
    )
    replacements = [
        "京东",
        "VideoJev：面向视频理解与交互的系统一模型",
        None,
        None,
        "南京大学、京东、中国科学院大学、清华大学、厦门大学、上海交通大学、中国科学技术大学、复旦大学",
        "* 同等贡献　‡ 项目负责人　† 通信作者",
        "摘要",
        abstract,
        "图中横轴为延迟（秒），纵轴为性能。左图为时序定位，右图为视频问答。",
        "图 1　共享计算下的结构化视觉决策。缓存推理为陆续到来的查询复用视频前缀，联合推理每组查询只做一次前向传播。",
    ]
    assert len(page["blocks"]) == len(replacements), page["warning"]
    rows = [
        dict(id=b["id"], translation=t or b["source"]) for b, t in zip(page["blocks"], replacements)
    ]
    imported = root / "translations.json"
    imported.write_text(json.dumps(dict(items=rows), ensure_ascii=False), encoding="utf-8")
    run("apply", project, imported)
    assert run("validate", project)["ready"]
    for fmt in ("pdf", "bilingual", "md"):
        file = Path(run("export", project, "--format", fmt)["path"])
        if fmt == "md":
            assert "视觉智能体" in file.read_text(encoding="utf-8")
        else:
            verify_pdf(file, "视觉智能体")
            with pymupdf.open(file) as doc:
                assert len(doc) == (2 if fmt == "bilingual" else 1)
                doc[-1].get_pixmap().save(root / "translated.png")
    print("passed", root, flush=True)


if __name__ == "__main__":
    Path(".cache").mkdir(exist_ok=True)
    test_all(Path(tempfile.mkdtemp(prefix="release-", dir=".cache")))
