"""Offline regression suite. Never contacts a model provider."""

import base64
import json
import subprocess
import sys
from pathlib import Path

import pymupdf
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
import agent
from convert import convert, static_html
from files import asset, staged
from paper import export
from project import Project, parse
from samples import fixtures


@pytest.fixture
def book(tmp_path):
    original = tmp_path / "中文 paper.pdf"
    with pymupdf.open() as pdf:
        page = pdf.new_page()
        page.insert_text((50, 90), "First test paragraph.")
        page.insert_text((50, 190), "Second paragraph, 43.2%.")
        pdf.new_page().draw_rect((20, 20, 390, 440))
        pdf.save(original)
    state = parse(original, fast=True)
    return Project(state["project"])


def row(index, text="译文", page=1):
    return {"id": f"p{page:04}-b{index:03}", "translation": text}


def test_repeat_parse_and_outputs_are_independent(book):
    src = book.root.with_suffix(".pdf")
    before = src.read_bytes()
    second = parse(src, fast=True)
    assert second["project"] != str(book.root)
    assert book.root.suffix == ".foliosail" and book.doc["schema"] == "foliosail.paper/1"
    assert Path(second["project"]).suffix == ".foliosail"
    assert before == src.read_bytes() == (book.root / "original.pdf").read_bytes()
    assert book.status()["total"] == 3
    assert book.page(2)["blocks"][0]["kind"] == "scan"
    assert book.page(1, ui=True)["previewData"].startswith("data:image/png;base64,")
    for page in (0, -1, 3, True):
        with pytest.raises(ValueError):
            book.page(page)


def test_project_requires_native_folder_and_schema(book):
    with pytest.raises(ValueError, match="工程目录"):
        Project(book.root / "document.json")
    foreign = book.root.with_suffix(".folio")
    book.root.rename(foreign)
    try:
        with pytest.raises(ValueError, match="工程目录"):
            Project(foreign)
    finally:
        foreign.rename(book.root)
    doc = {**book.doc, "schema": "folio.paper/1"}
    (book.root / "document.json").write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError, match="无法识别"):
        Project(book.root)


@pytest.mark.parametrize("bad", [row(1), row(12), row(2, ""), row(2, None), 3])
def test_reject_entire_batch(book, bad):
    with pytest.raises(ValueError):
        book.update([row(1), bad], 0)
    other = Project(book.root)
    assert other.revision == 0 and other.items == {}


def test_two_writers_and_undo(book):
    stale = Project(book.root)
    book.update([row(1)], 0, glossary="query = 查询")
    with pytest.raises(ValueError, match="刷新"):
        stale.update([row(2)], 0)
    with pytest.raises(ValueError, match="revision"):
        stale.update([row(1, "覆盖旧译文")])
    with pytest.raises(ValueError, match="revision"):
        stale.update([], glossary="覆盖术语")
    stale.update([row(2)], 1)
    assert not Project(book.root).page(1, pending=True)["blocks"]
    assert stale.glossary == "query = 查询"
    stale.update([row(1, "")], 2, allow_clear=True)
    assert len(stale.validate()) == 2


def test_validate_and_export_guard(book):
    with pytest.raises(ValueError, match="3 个"):
        export(book, "md")
    path = Path(export(book, "md", draft=True)["path"])
    assert path.read_text(encoding="utf-8").count("〔待译〕") == 3
    assert Path(export(book, "md", draft=True)["path"]) != path
    with (book.root / "original.pdf").open("ab") as stream:
        stream.write(b"modified")
    with pytest.raises(ValueError, match="已改变"):
        book.validate()


def test_read_only_paths_and_atomic_publication(book):
    for name in ("../x.png", "figures/../../secret.png", "original.pdf", None):
        with pytest.raises(ValueError):
            asset(book.root, name)
    dest = book.root / "unpublished.txt"
    with pytest.raises(RuntimeError):
        with staged(dest) as path:
            path.write_text("incomplete")
            raise RuntimeError()
    assert not dest.exists() and not path.exists()


def test_local_static_rendering(tmp_path):
    fixtures(tmp_path)
    child = tmp_path / "doc"
    child.mkdir()
    body = """<html><head><meta http-equiv="refresh" content="0;url=https://example.org"></head>
    <body><script>bad()</script><img src="../picture.jpg" onerror="bad()">
    <img src="https://example.org/a.png"><a href="javascript:run()">link</a></body></html>"""
    notes = set()
    result = static_html(body, child, notes)
    assert "Content-Security-Policy" in result and notes
    assert all(
        x not in result
        for x in ("javascript:", "bad()", 'http-equiv="refresh"', "example.org", "data:image/jpeg")
    )
    src = tmp_path / "文稿.md"
    html = Path(convert([src], "html")["path"]).read_text(encoding="utf-8")
    assert "data:image/png" in html and "<math" in html and "<table" in html


def test_encrypted_mobi_rejected(tmp_path):
    fixtures(tmp_path)
    src = tmp_path / "book.mobi"
    data = bytearray(src.read_bytes())
    start = int.from_bytes(data[78:82], "big")
    data[start + 12 : start + 14] = b"\0\2"
    src.write_bytes(data)
    with pytest.raises(ValueError, match="加密"):
        convert([src], "pdf")
    assert not src.with_suffix(".pdf").exists()


def test_codex_payload_and_resume(book, monkeypatch):
    book.update([row(1, "第一段")], 0, glossary="paragraph = 段落")
    calls = []
    monkeypatch.setattr(agent, "codex_path", lambda: "fixture.exe")

    def stub(argv, **kwargs):
        calls.append(argv)
        assert argv[:2] == ["fixture.exe", "exec"] and argv[-1] == "-"
        assert argv[argv.index("--sandbox") + 1] == "read-only"
        assert kwargs["timeout"] == 900 and kwargs["cwd"] != book.root
        schema = Path(argv[argv.index("--output-schema") + 1])
        assert json.loads(schema.read_text("utf8")) == agent.SCHEMA
        payload = json.loads(kwargs["input"].decode().splitlines()[-1])
        assert len(payload["items"]) == 1
        assert payload["glossary"] == book.glossary
        if payload["page"] == 1:
            assert "--image" not in argv
            assert payload["items"][0]["id"] == "p0001-b002"
            rows = [row(2, "第二段 43.2%。")]
        else:
            assert "43.2%" in payload["previous"]
            assert Path(argv[argv.index("--image") + 1]).read_bytes().startswith(b"\x89PNG")
            rows = [row(1, "扫描页", 2)]
        Path(argv[argv.index("--output-last-message") + 1]).write_text(json.dumps({"items": rows}))
        return subprocess.CompletedProcess(argv, 0)

    monkeypatch.setattr(agent.subprocess, "run", stub)
    agent.translate(book, 1)
    agent.translate(book, 1)
    agent.translate(book, 2)
    assert len(calls) == 2 and not book.validate()
    assert book.items["p0001-b001"] == "第一段"
    assert "扫描页" in Path(export(book, "md")["path"]).read_text("utf-8")


@pytest.mark.parametrize("mode", ["timeout", "rate", "ids", "stale"])
def test_translation_failure_keeps_committed_text(book, monkeypatch, mode):
    book.update([row(1)], 0)
    monkeypatch.setattr(agent, "codex_path", lambda: "fixture.exe")

    def stub(argv, **kwargs):
        if mode == "timeout":
            raise subprocess.TimeoutExpired(argv, 900)
        if mode == "rate":
            return subprocess.CompletedProcess(argv, 1, stderr=b"HTTP 429")
        if mode == "stale":
            Project(book.root).update([], 1, glossary="edited")
        rows = [row(2 if mode == "stale" else 1, "incorrect")]
        (kwargs["cwd"] / "result.json").write_text(json.dumps({"items": rows}))
        return subprocess.CompletedProcess(argv, 0)

    monkeypatch.setattr(agent.subprocess, "run", stub)
    with pytest.raises(ValueError):
        agent.translate(book, 1)
    assert Project(book.root).items == {"p0001-b001": "译文"}


def test_mcp_project_tools(book):
    def call(name, **arguments):
        result = agent.handle(
            book.root, {"method": "tools/call", "params": {"name": name, "arguments": arguments}}
        )
        assert not result.get("isError"), result
        return result["content"][0]

    status = json.loads(call("paper_status")["text"])
    page = json.loads(call("paper_read", page=2)["text"])
    block = page["blocks"][0]
    image = call("paper_image", page=2, id=block["id"])
    assert base64.b64decode(image["data"]) == (book.root / block["image"]).read_bytes()
    call("paper_apply", items=[row(1), row(2), row(1, "图像", 2)], revision=status["revision"])
    result = json.loads(call("paper_export", format="md")["text"])
    assert Path(result["path"]).parent == book.root / "exports"
