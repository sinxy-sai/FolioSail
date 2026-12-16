"""Guard release archives against local files, changed models and stale metadata."""

import hashlib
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
    (tmp_path / "LICENSE").write_bytes((bundle.ROOT / "LICENSE").read_bytes())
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


def test_release_license(stage):
    assert bundle.MANIFEST["license"] == "AGPL-3.0-only"
    (stage / "LICENSE").write_text("wrong license", encoding="utf-8")
    with pytest.raises(ValueError, match="license"):
        bundle.staged_files(stage)


def test_only_reviewed_models_allowed(tmp_path):
    model = tmp_path / "sample.onnx"
    model.write_bytes(b"reviewed")
    manifest = tmp_path / "models.sha256"
    digest = hashlib.sha256(model.read_bytes()).hexdigest()
    manifest.write_text(f"{digest}  sample.onnx\n", encoding="utf-8")
    entries = {bundle.MODEL_DIR + model.name: model}
    bundle.verify_models(entries, manifest)
    for wrong in ({}, {**entries, "_internal/extra.onnx": model}):
        with pytest.raises(ValueError, match="ONNX"):
            bundle.verify_models(wrong, manifest)
    model.write_bytes(b"changed")
    with pytest.raises(ValueError, match="ONNX"):
        bundle.verify_models(entries, manifest)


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
