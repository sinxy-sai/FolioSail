"""Guard the preview package against local files and stale engine metadata."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bundle


@pytest.fixture
def stage(tmp_path):
    for entry in bundle.REQUIRED:
        path = tmp_path / entry
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"test")
    (tmp_path / "_internal/package.json").write_text(json.dumps(bundle.MANIFEST), encoding="utf-8")
    return tmp_path


def test_stage_is_self_contained(stage):
    assert set(bundle.staged_files(stage)) == bundle.REQUIRED
    path = stage / "_internal/package.json"
    path.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="stale"):
        bundle.staged_files(stage)
    path.unlink()
    with pytest.raises(ValueError, match="Missing"):
        bundle.staged_files(stage)


@pytest.mark.parametrize(
    "relative",
    [
        "notes.txt",
        "projects/example.foliosail/pages/p0001.png",
        "_internal/paper.PDF",
        "_internal/AGENTS.md",
        "_internal/.env.local",
        "_internal/auth.json",
        "_internal/key.pem",
        "_internal/.ssh/id_ed25519",
        "_internal/.npmrc",
        "_internal/exports/result.md",
        "_internal/example.foliosail/pages/p0001.png",
    ],
)
def test_reject_local_content(stage, relative):
    extra = stage / relative
    extra.parent.mkdir(parents=True, exist_ok=True)
    extra.write_text("unrelated file", encoding="utf-8")
    with pytest.raises(ValueError):
        bundle.staged_files(stage)
