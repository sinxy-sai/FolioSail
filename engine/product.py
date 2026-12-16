"""Keep desktop, CLI, PDF metadata and MCP aligned with the same build manifest."""

import json
import sys
from pathlib import Path

_manifest = (
    Path(sys._MEIPASS) / "package.json"
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[1] / "ui" / "package.json"
)
_product = json.loads(_manifest.read_text(encoding="utf-8"))
NAME = _product["productName"]
VERSION = _product["version"]
