"""Run locally with .venv Python; uses the offline Windows build without a Codex request."""

import argparse
import base64
import json
import struct
import subprocess
import tempfile
from pathlib import Path

import pefile
import pymupdf
from PIL import Image
from samples import fixtures

ROOT = Path(__file__).resolve().parents[1]
PRODUCT = json.loads((ROOT / "ui/package.json").read_text(encoding="utf-8"))
EXE = ROOT / "dist" / PRODUCT["productName"] / "folio-cli.exe"


def run(*args):
    p = subprocess.run([EXE, *map(str, args)], capture_output=True, encoding="utf8", timeout=170)
    assert not p.returncode, (args, p.stderr[-800:])
    return json.loads(p.stdout)


def verify_pdf(path, phrase):
    with pymupdf.open(path) as doc:
        content = "".join(p.get_text() for p in doc)
        assert phrase in content and "BadScript" not in content, (path, content[:300])
        print(path.name, doc.page_count, phrase, flush=True)


def check_icons(binary):
    """Check that the PE resource preserves each original, including the small sizes."""
    ico = (ROOT / "assets/foliosail.ico").read_bytes()
    count = struct.unpack_from("<H", ico, 4)[0]
    expected = set()
    for i in range(count):
        size, offset = struct.unpack_from("<II", ico, 6 + i * 16 + 8)
        expected.add(ico[offset : offset + size])
    with pefile.PE(str(binary), fast_load=True) as pe:
        pe.parse_data_directories(
            directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_RESOURCE"]]
        )
        groups = {r.id: r.directory.entries for r in pe.DIRECTORY_ENTRY_RESOURCE.entries}
        if binary != EXE:
            assert 3 in {entry.id for entry in groups[pefile.RESOURCE_TYPE["RT_GROUP_ICON"]]}
        icons = [
            item.data.struct
            for entry in groups[pefile.RESOURCE_TYPE["RT_ICON"]]
            for item in entry.directory.entries
        ]
        assert expected == {pe.get_data(i.OffsetToData, i.Size) for i in icons}, binary
    print(binary.name, count, "embedded icons verified", flush=True)


def check_stdio(root):
    sample = root / "scan.pdf"
    with pymupdf.open() as doc:
        doc.new_page().draw_rect((10, 10, 60, 100))
        doc.save(sample)
    path = run("parse", sample, "--fast")["project"]
    # Reject invalid page numbers before selecting any content.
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
    assert results[0]["serverInfo"]["version"] == PRODUCT["version"]
    assert results[0]["serverInfo"]["title"] == PRODUCT["productName"]
    assert len(results[1]["tools"]) == 5
    assert not any(r.get("isError") for r in results)
    assert base64.b64decode(results[4]["content"][0]["data"]).startswith(b"\x89PNG")
    output = Path(json.loads(results[-1]["content"][0]["text"])["path"])
    assert "矩形图示" in output.read_text("utf-8")
    print("MCP stdio OK", flush=True)


def test_all(root):
    check_icons(EXE.with_name(PRODUCT["productName"] + ".exe"))
    check_icons(EXE)
    device = run("doctor")
    assert device["name"] == PRODUCT["productName"] and device["version"] == PRODUCT["version"]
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
    check_paper(root)
    print("passed", root, flush=True)


def check_paper(root):
    """Exercise the real layout model and typesetter without a private paper or a model call."""
    source = root / "研究样例.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text((54, 80), "Local document processing", fontsize=20)
        page.insert_text((54, 128), "A test figure is shown below.", fontsize=12)
        page.insert_image(pymupdf.Rect(60, 180, 510, 375), filename=str(root / "图 1.png"))
        page.insert_text((54, 410), "Figure 1. A synthetic shape.", fontsize=11)
        page = doc.new_page()
        page.insert_text((54, 90), "Another page for translation.", fontsize=12)
        doc.save(source)
    parsed = run("parse", source)
    assert parsed["count"] == 2 and parsed["figures"] >= 1
    assert not any(page["warning"] for page in parsed["pages"]), parsed["pages"]
    project = Path(parsed["project"])
    for n in (1, 2):
        page = run("read", project, "--page", n, "--pending")
        assert any(
            "page" in b["source"] if n == 2 else "processing" in b["source"] for b in page["blocks"]
        ), page["blocks"]
        if n == 1:
            image = next(b for b in page["blocks"] if "image" in b)
            assert run("image", project, "--id", image["id"])["url"].startswith("data:image/png;")
        rows = [{"id": b["id"], "translation": f"译文样例 {n} {b['id']}"} for b in page["blocks"]]
        imported = root / f"page{n}.json"
        imported.write_text(
            json.dumps({"revision": page["revision"], "items": rows}, ensure_ascii=False),
            encoding="utf-8",
        )
        run("apply", project, imported)
        if n == 1:
            assert not run("validate", project)["ready"]
            draft = run("export", project, "--draft", "--format", "md")
            assert "〔待译〕" in Path(draft["path"]).read_text(encoding="utf-8")
    assert run("validate", project)["ready"]
    for fmt in ("pdf", "bilingual", "md"):
        file = Path(run("export", project, "--format", fmt)["path"])
        if fmt == "md":
            text = file.read_text(encoding="utf-8")
            assert "译文样例" in text and "data:image/png" in text and "〔待译〕" not in text
        else:
            verify_pdf(file, "译文样例")
            with pymupdf.open(file) as doc:
                assert len(doc) == (4 if fmt == "bilingual" else 2)
                assert "p0002" in doc[-1].get_text()
                assert doc.metadata["creator"] == PRODUCT["productName"]
                assert PRODUCT["productName"] in doc[-1].get_text()
                if fmt == "bilingual":
                    assert "Local document processing" in doc[0].get_text()
                    assert "Another page" in doc[2].get_text()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Check a bundled Windows client offline")
    parser.add_argument("--dir", type=Path, help="Directory containing the two executables")
    args = parser.parse_args()
    if args.dir:
        EXE = args.dir.resolve() / "folio-cli.exe"
    (ROOT / ".cache").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="smoke-", dir=ROOT / ".cache") as work:
        test_all(Path(work))
