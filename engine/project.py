"""A portable folder is the complete translation project. Never edit the source PDF."""

import contextlib
import hashlib
import os
import re
import shutil
import tempfile
from pathlib import Path

from files import asset, data_url, folder, input_file, json_data, save_json, unique

SCHEMA = "folio.paper/1"
VISUAL = {"picture", "table", "formula", "scan"}


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def clean(text):
    text = text.replace("\u00ad", "").replace("\x00", "")
    text = re.sub(r"(?<=[a-z])-\s*\n(?=[a-z])", "", text)
    return re.sub(r"\s+", " ", text).strip()


def extract(page, root, n, use_layout):
    import pymupdf as fitz

    view = page.rect
    pic_path = f"pages/p{n:04}.png"
    scale = min(2.4, 1800 / max(view.width, view.height, 1))
    page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False, annots=False).save(
        root / pic_path
    )
    layout = []
    warning = ""
    textblocks = page.get_text("blocks", flags=fitz.TEXTFLAGS_BLOCKS & ~fitz.TEXT_PRESERVE_IMAGES)
    if use_layout and textblocks and not page.rotation:
        try:
            page.get_layout()
            layout = page.layout_information or []
            if not layout:
                warning = "版面识别未提供分区，已按文本块解析"
        except Exception as e:
            warning = f"已退回文本块解析（{type(e).__name__}）"
    regions = []

    def add(rect, kind, text=""):
        rect = rect & view
        if not rect.is_empty and rect.width > 0.5 and rect.height > 0.5:
            regions.append([rect, kind, text])

    def overlap(r, target):
        return (r & target).get_area() / max(0.01, r.get_area())

    if not any(clean(b[4]) for b in textblocks) or page.rotation:
        add(view, "scan")
    else:
        if layout:
            # Use the local layout model's reading order, including two-column documents.
            for x0, y0, x1, y1, kind in layout:
                box = fitz.Rect(x0, y0, x1, y1)
                add(box, kind)
            # Assign each source line once. Some layout boxes omit the tops of glyphs.
            lines = page.get_text("dict", flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)
            unassigned = []
            for obj in lines["blocks"]:
                for line in obj.get("lines", []):
                    s = "".join(span["text"] for span in line["spans"]).strip()
                    if not s:
                        continue
                    r = fitz.Rect(line["bbox"])
                    score, i = max(
                        ((overlap(r, box), j) for j, (box, _, _) in enumerate(regions)),
                        default=(0, -1),
                    )
                    if score >= 0.42:
                        regions[i][2] += s + "\n"
                    else:
                        unassigned.append((r, s))
            for r, s in unassigned:
                if len(s) > 1 or s.isalnum():
                    pos = next(
                        (i for i, (box, _, _) in enumerate(regions) if box.y0 > r.y1), len(regions)
                    )
                    regions.insert(pos, [r, "text", s])
        else:
            for b in textblocks:
                if clean(b[4]):
                    add(fitz.Rect(b[:4]), "text", b[4])

        # Include raster strips that the layout detector missed, for instance video frame rows.
        images = []
        for meta in page.get_image_info():
            r = fitz.Rect(meta["bbox"]) & view
            if r.width < 18 or r.height < 14 or overlap(view, r) > 0.90:
                continue
            if any(kind in VISUAL and overlap(r, box) > 0.52 for box, kind, _ in regions):
                continue
            images.append(r)
        strips = []
        for r in sorted(images, key=lambda box: (round(box.y0 / 6), box.x0)):
            if strips and r.x0 <= strips[-1].x1 + 8 and abs(r.y0 - strips[-1].y0) < 5:
                strips[-1] |= r
            else:
                strips.append(r)
        for r in strips:
            if r.get_area() < view.get_area() * 0.006:
                continue
            pos = next((i for i, (box, _, _) in enumerate(regions) if box.y0 > r.y0), len(regions))
            regions.insert(pos, [r, "picture", ""])
        if not layout:
            regions.sort(key=lambda item: (item[0].y0, item[0].x0))

    blocks = []
    for box, kind, s in regions:
        s = clean(s)
        if kind not in VISUAL and not s:
            continue
        if kind == "page-header" and n == 1 and box.width > view.width * 0.4:
            kind = "title"
        keep = kind == "formula" or bool(
            re.fullmatch(r"\d{1,4}", s) and box.y0 > view.height * 0.88
        )
        bid = f"p{n:04}-b{len(blocks) + 1:03}"
        block = {
            "id": bid,
            "kind": kind,
            "source": s,
            "translate": not keep,
            "bbox": [round(v, 2) for v in box],
        }
        if kind in VISUAL:
            filename = pic_path
            if kind != "scan":
                clip = (box + (-3, -3, 3, 3)) & view
                zoom = min(3.5, 1800 / max(clip.width, clip.height, 1))
                filename = f"figures/{bid}.png"
                page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=clip, annots=False).save(
                    root / filename
                )
            block["image"] = filename
        blocks.append(block)
    if not blocks:
        blocks = [
            {
                "id": f"p{n:04}-b001",
                "kind": "scan",
                "image": pic_path,
                "source": "",
                "translate": True,
                "bbox": list(view),
            }
        ]
    return {
        "number": n,
        "width": view.width,
        "height": view.height,
        "preview": pic_path,
        "blocks": blocks,
        "warning": warning,
    }


def parse(source, out="", fast=False, progress=lambda *args: None):
    import pymupdf as fitz

    src = input_file(source)
    if src.suffix.lower() != ".pdf":
        raise ValueError("论文工作区只接受 PDF。")
    dest = Path(out).resolve() if out else unique(src.with_suffix(".folio"))
    if dest.exists():
        raise ValueError("工程目录已存在，请打开已有工程或使用新目录。")
    folder(dest.parent)
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".folio-") as tmp:
        root = Path(tmp) / "project"
        (root / "figures").mkdir(parents=True)
        (root / "pages").mkdir()
        original = root / "original.pdf"
        shutil.copyfile(src, original)
        with fitz.open(original) as doc:
            if doc.needs_pass:
                raise ValueError("PDF 已加密，请先提供可打开的版本。")
            if not doc.is_pdf or not doc.page_count:
                raise ValueError("无效的 PDF。")
            pages = []
            for i, page in enumerate(doc, 1):
                progress(i, doc.page_count)
                pages.append(extract(page, root, i, not fast))
            data = {
                "schema": SCHEMA,
                "name": src.stem,
                "sha256": digest(original),
                "title": (doc.metadata.get("title") or src.stem)[:300],
                "pages": pages,
            }
        save_json(root / "document.json", data)
        save_json(root / "translations.json", {"revision": 0, "items": {}, "glossary": ""})
        root.rename(dest)
    return Project(dest).status()


@contextlib.contextmanager
def lock(root):
    # A process crash automatically releases an OS file lock.
    with (root / ".write.lock").open("a+b") as f:
        f.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(f, fcntl.LOCK_EX)
        yield


class Project:
    def __init__(self, path):
        root = Path(path).resolve()
        if root.name == "document.json" and root.is_file():
            root = root.parent
        self.root = root
        for f in ("document.json", "translations.json", "original.pdf", ".write.lock"):
            if (root / f).resolve().parent != root:
                raise ValueError("工程文件路径异常。")
        self.doc = json_data(root / "document.json")
        if self.doc["schema"] != SCHEMA or Path(self.doc["name"]).name != self.doc["name"]:
            raise ValueError("无法识别此工程。")
        self.pages = self.doc["pages"]
        if not self.pages or not self.doc["name"] or self.doc["name"] in (".", ".."):
            raise ValueError("工程中缺少论文名称或页面。")
        self.ids = {}
        for i, p in enumerate(self.pages, 1):
            if p["number"] != i:
                raise ValueError("工程页码异常。")
            for j, b in enumerate(p["blocks"], 1):
                if b["id"] != f"p{i:04}-b{j:03}":
                    raise ValueError("工程中的段落编号无效。")
                self.ids[b["id"]] = b
        self.reload()

    def reload(self):
        saved = json_data(self.root / "translations.json")
        self.revision = saved["revision"]
        self.items = saved["items"]
        self.glossary = saved.get("glossary", "")
        if any(
            k not in self.ids or not isinstance(v, str) or not v.strip()
            for k, v in self.items.items()
        ):
            raise ValueError("译文文件中存在未知编号或无效内容，请检查 translations.json。")

    def status(self):
        pages = []
        for p in self.pages:
            ids = [b["id"] for b in p["blocks"] if b["translate"]]
            pages.append(
                {
                    "number": p["number"],
                    "total": len(ids),
                    "done": sum(i in self.items for i in ids),
                    "figures": sum("image" in b for b in p["blocks"]),
                    "warning": p["warning"],
                }
            )
        return {
            "project": str(self.root),
            "title": self.doc["title"],
            "name": self.doc["name"],
            "revision": self.revision,
            "glossary": self.glossary,
            "pages": pages,
            "count": len(pages),
            "total": sum(p["total"] for p in pages),
            "done": sum(p["done"] for p in pages),
            "figures": sum(p["figures"] for p in pages),
        }

    def validate(self):
        if digest(self.root / "original.pdf") != self.doc["sha256"]:
            raise ValueError("工程内的原文 PDF 已改变，请从原件重新创建工程。")
        for p in self.pages:
            asset(self.root, p["preview"])
            for b in p["blocks"]:
                if b.get("image"):
                    asset(self.root, b["image"])
        return [i for i, b in self.ids.items() if b["translate"] and i not in self.items]

    def page(self, n, ui=False, pending=False):
        if type(n) is not int or not 1 <= n <= len(self.pages):
            raise ValueError("页码超出范围。")
        p = self.pages[n - 1]
        blocks = [
            {**b, "translation": self.items.get(b["id"], "")}
            for b in p["blocks"]
            if not pending or (b["translate"] and b["id"] not in self.items)
        ]
        result = {**p, "blocks": blocks, "project": str(self.root), "revision": self.revision}
        if ui:
            result["previewData"] = data_url(asset(self.root, p["preview"]).read_bytes())
        return result

    def update(self, rows, revision=None, glossary=None, allow_clear=False):
        if not isinstance(rows, list):
            raise ValueError('需要 {"items":[{"id":"…","translation":"…"}]} 格式的 JSON。')
        if revision is not None and type(revision) is not int:
            raise ValueError("revision 应为整数。")
        changes = {}
        for row in rows:
            bid = row.get("id") if isinstance(row, dict) else None
            if not isinstance(bid, str) or bid not in self.ids or not self.ids[bid]["translate"]:
                raise ValueError(f"编号不存在或属于保留内容 {bid}")
            if bid in changes:
                raise ValueError(f"重复编号 {bid}")
            s = row.get("translation")
            if not isinstance(s, str) or (not s.strip() and not allow_clear) or len(s) > 100000:
                raise ValueError(f"译文为空或过长 {bid}")
            changes[bid] = s.strip()
        if glossary is not None and (not isinstance(glossary, str) or len(glossary) > 8000):
            raise ValueError("术语表长度应不超过 8,000 个字符。")
        with lock(self.root):
            self.reload()
            if revision is not None and self.revision != revision:
                raise ValueError("其他窗口或 Agent 已更新译文，请刷新后重试。")
            if revision is None and (
                any(k in self.items and self.items[k] != v for k, v in changes.items())
                or (glossary is not None and self.glossary and glossary != self.glossary)
            ):
                raise ValueError("覆盖已有译文时请提供工程当前 revision。")
            merged = {k: v for k, v in {**self.items, **changes}.items() if v}
            save_json(
                self.root / "translations.json",
                {
                    "revision": self.revision + 1,
                    "items": merged,
                    "glossary": self.glossary if glossary is None else glossary,
                },
            )
            self.reload()
        return self.status()
