"""Local conversions. Untrusted HTML is never loaded into the application WebView."""

import html
import io
import os
import shutil
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

from files import data_url, folder, input_file, staged, unique

TARGETS = {
    "md": ["pdf", "html"],
    "markdown": ["pdf", "html"],
    "png": ["pdf", "jpeg"],
    "jpg": ["png", "pdf"],
    "jpeg": ["png", "pdf"],
    "html": ["pdf"],
    "htm": ["pdf"],
    "docx": ["pdf"],
    "mobi": ["pdf"],
}
STYLE = """
@page {size:A4;margin:19mm 18mm}
*{box-sizing:border-box}
body{max-width:840px;margin:0 auto;color:#1f293b;background:white;font:16px/1.75 "Segoe UI","Microsoft YaHei",sans-serif;overflow-wrap:anywhere}
article{padding:28px 40px} a{color:#5140b8} h1,h2,h3,h4{break-after:avoid;line-height:1.35;margin:1.25em 0 .65em;color:#162236}
h1{font-size:1.9em;margin-top:0;border-bottom:1px solid #dde2ed;padding-bottom:.38em}h2{font-size:1.42em}
h3{font-size:1.16em}pre,code{font: .92em/1.6 Consolas,monospace;background:#f1f3f8;border-radius:5px}
pre{white-space:pre-wrap;overflow-wrap:anywhere;padding:14px}code{padding:.15em .25em}pre code{padding:0}
blockquote{border-left:4px solid #8673df;color:#4a5371;margin:1em 0;padding:.15em 1em;background:#f5f5fc}
img,svg{max-width:100%;height:auto;max-height:230mm;object-fit:contain}figure{margin:1em 0;break-inside:avoid}
table{width:100%;border-collapse:collapse;font-size:.88em;line-height:1.5;margin:1em 0}
th,td{padding:.45em;border:1px solid #ced5e0;vertical-align:top}th{background:#f0f1fa;color:#313766}tr{break-inside:avoid}
hr{border:0;border-top:1px solid #d5dbe5;margin:2em 0}.math.block{text-align:center;break-inside:avoid}
@media print{article{padding:0}body{font-size:11pt;max-width:none}*{print-color-adjust:exact} table.wide{font-size:7pt}table.wide td,table.wide th{padding:.22em}}
"""
SAFE = (
    "default-src 'none'; img-src data:; style-src 'unsafe-inline'; font-src data:; "
    "base-uri 'none'; form-action 'none'; frame-src 'none'; object-src 'none'"
)


def browser_path():
    for var in ["PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"]:
        root = os.environ.get(var)
        if not root:
            continue
        for brand in (
            "Microsoft/Edge/Application/msedge.exe",
            "Google/Chrome/Application/chrome.exe",
        ):
            p = Path(root) / brand
            if p.is_file():
                return str(p)
    return next(
        (p for name in ("chromium", "google-chrome", "msedge") if (p := shutil.which(name))), ""
    )


def print_html(markup, path, *, paper=False):
    from playwright.sync_api import sync_playwright

    browser = browser_path()
    if not browser:
        raise ValueError("需要 Microsoft Edge 或 Google Chrome 才能排版 PDF。")
    with sync_playwright() as pw:
        # Isolated temporary profile. Only the application-generated layout script runs.
        br = pw.chromium.launch(
            executable_path=browser,
            headless=True,
            chromium_sandbox=True,
            args=["--disable-background-networking", "--disable-extensions", "--no-first-run"],
        )
        try:
            page = br.new_page(java_script_enabled=paper, offline=True, service_workers="block")
            page.route("**/*", lambda route: route.abort())
            page.emulate_media(media="print")
            page.set_content(markup, wait_until="load", timeout=90000)
            page.evaluate("document.fonts.ready")
            counts = None
            if paper:
                from paper import PAGINATE

                counts = page.evaluate(PAGINATE)
            page.pdf(
                path=str(path),
                format="A4",
                prefer_css_page_size=True,
                print_background=True,
                display_header_footer=False,
                tagged=True,
            )
            return counts
        finally:
            br.close()


def read_text(path):
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeError:
        return data.decode("gb18030")


def wrap(body, title):
    return (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>" + html.escape(title) + "</title><style>" + STYLE + "</style></head>"
        "<body><article>" + body + "</article></body></html>"
    )


def markdown(text, title):
    from latex2mathml.converter import convert as mathml
    from markdown_it import MarkdownIt
    from mdit_py_plugins.dollarmath import dollarmath_plugin
    from mdit_py_plugins.tasklists import tasklists_plugin

    def formula(source, options):
        try:
            return mathml(source, display="block" if options.get("display_mode") else "inline")
        except Exception:
            return html.escape(source)

    md = (
        MarkdownIt("commonmark", {"html": True})
        .enable(["table", "strikethrough"])
        .use(tasklists_plugin)
        .use(dollarmath_plugin, renderer=formula, double_inline=True)
    )
    return wrap(md.render(text), title)


def static_html(markup, root, notes, *, allow_local=True):
    """Bundle sibling images and stylesheet links. Never read arbitrary paths or contact an origin."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(markup, "html.parser")

    def local(uri, extensions):
        url = urlsplit(uri)
        rel = unquote(url.path).replace("\\", "/")
        if (
            not allow_local
            or url.netloc
            or url.scheme
            or not rel
            or rel.startswith("/")
            or ":" in rel
            or ".." in rel.split("/")
        ):
            return
        f = (root / rel).resolve()
        if f.is_relative_to(root) and f.suffix.lower() in extensions and f.is_file():
            return f

    if soup.head is None:
        h = soup.new_tag("head")
        if soup.html:
            soup.html.insert(0, h)
        else:
            doc = BeautifulSoup(
                "<!doctype html><html><head></head><body></body></html>", "html.parser"
            )
            for el in list(soup.contents):
                doc.body.append(el.extract())
            soup = doc
    for node in list(
        soup.find_all(["script", "iframe", "object", "embed", "base", "form", "foreignobject"])
    ):
        if node.name == "form":
            node.unwrap()
        else:
            node.decompose()
    for node in soup.find_all("meta"):
        if node.has_attr("http-equiv") or node.has_attr("charset"):
            node.decompose()
    for tag in soup.find_all(True):
        for attr in list(tag.attrs):
            if attr.lower().startswith("on") or attr in (
                "srcset",
                "ping",
                "action",
                "formaction",
                "srcdoc",
                "xlink:href",
            ):
                del tag[attr]
        if tag.name == "a" and tag.get("href"):
            href = tag["href"].strip()
            if not href.startswith("#") and urlsplit(href).scheme.lower() not in (
                "https",
                "http",
                "mailto",
            ):
                tag.attrs.pop("href", None)
    for link in soup.find_all("link"):
        sheet = (
            local(link.get("href", ""), [".css"]) if "stylesheet" in link.get("rel", []) else None
        )
        if sheet:
            style = soup.new_tag("style")
            style.string = read_text(sheet)
            link.replace_with(style)
        else:
            if "stylesheet" in link.get("rel", []):
                notes.add("部分外部样式未载入")
            link.decompose()
    mime = {
        ".jpg": "jpeg",
        ".jpeg": "jpeg",
        ".png": "png",
        ".gif": "gif",
        ".webp": "webp",
        ".svg": "svg+xml",
        ".bmp": "bmp",
    }
    for img in soup.find_all("img"):
        uri = img.get("src", "").strip()
        img.attrs.pop("loading", None)
        if uri.lower().startswith("data:image/"):
            continue
        f = local(uri, mime)
        if f:
            img["src"] = data_url(f.read_bytes(), "image/" + mime[f.suffix.lower()])
        else:
            img.attrs.pop("src", None)
            img["alt"] = img.get("alt") or "图片未载入"
            notes.add("部分图片不在文档目录内或无法读取")
    for table in soup.find_all("table"):
        if len(table.find_all("th")) > 7:
            table["class"] = [*table.get("class", []), "wide"]
    meta = soup.new_tag("meta", charset="utf-8")
    csp = soup.new_tag("meta", attrs={"http-equiv": "Content-Security-Policy", "content": SAFE})
    soup.head.insert(0, csp)
    soup.head.insert(0, meta)
    return str(soup)


def make_markup(path, ext, notes):
    if ext in ("md", "markdown"):
        content = markdown(read_text(path), path.stem)
    elif ext == "docx":
        import mammoth

        with zipfile.ZipFile(path) as doc:
            if sum(i.file_size for i in doc.infolist()) > 512 * 1024 * 1024:
                raise ValueError("文档解压后超过 512 MB。")
        with path.open("rb") as f:
            result = mammoth.convert_to_html(f, external_file_access=False)
        if not result.value.strip():
            raise ValueError("DOCX 中未找到可排版的正文。")
        notes.add("DOCX 已按正文重排，复杂版式请核对")
        if result.messages:
            notes.add("有未支持的 Word 样式或对象")
        content = wrap(result.value, path.stem)
    else:
        content = read_text(path)
    return static_html(content, path.parent, notes, allow_local=ext != "docx")


def raster(path):
    from PIL import Image, ImageOps

    with Image.open(path) as original:
        if original.format not in ("PNG", "JPEG"):
            raise ValueError("图片内容与 PNG/JPEG 格式不匹配。")
        oriented = ImageOps.exif_transpose(original)
        rgba = oriented.convert("RGBA")
        image = Image.new("RGB", rgba.size, "white")
        image.paste(rgba, mask=rgba.getchannel("A"))
        return image


def image_pdf(paths, destination):
    import pymupdf as fitz

    with fitz.open() as doc:
        for path in paths:
            img = raster(path)
            w, h = img.size
            # Keep the original pixels, use a page matching the image aspect ratio.
            scale = min(0.75, 14400 / max(w, h))
            page = doc.new_page(width=max(1, w * scale), height=max(1, h * scale))
            stream = io.BytesIO()
            img.save(stream, format="PNG")
            page.insert_image(page.rect, stream=stream.getvalue())
        doc.save(destination, deflate=True, garbage=3)


def mobi_pdf(path, output, notes):
    import pymupdf as fitz

    with path.open("rb") as f:
        head = f.read(78)
        if head[60:68] not in (b"BOOKMOBI", b"TEXtREAd"):
            raise ValueError("不是可识别的 MOBI 电子书。")
        offset = int.from_bytes(f.read(4), "big")
        if offset < 86 or offset + 16 > path.stat().st_size:
            raise ValueError("MOBI 的记录头不完整。")
        f.seek(offset + 12)
        if f.read(2) != b"\0\0":
            raise ValueError("电子书已加密，仅支持无 DRM 的 MOBI。")
    try:
        with fitz.open(path, filetype="mobi") as doc:
            doc.layout(width=595, height=842, fontsize=12)
            if not doc.page_count:
                raise ValueError("空书籍")
            output.write_bytes(doc.convert_to_pdf())
            notes.add("MOBI 已按 A4 页面重排")
    except Exception as exc:
        raise ValueError("无法读取此 MOBI，请确认文件完整且未加密。") from exc


def convert(paths, target, out="", quality=94, merge=False):
    paths = [input_file(p) for p in paths]
    if not paths:
        raise ValueError("请先选择源文件。")
    if len(paths) > 1 and not merge:
        raise ValueError("一次转换请提供一个文件，或启用图片合并。")
    ext = paths[0].suffix[1:].lower()
    target = target.lower().lstrip(".")
    if target == "jpg":
        target = "jpeg"
    if target not in TARGETS.get(ext, []):
        raise ValueError("不支持该格式组合。")
    if merge and (
        target != "pdf" or any(p.suffix.lower() not in [".png", ".jpg", ".jpeg"] for p in paths)
    ):
        raise ValueError("合并 PDF 只接受 PNG 和 JPEG 图片。")
    src = paths[0]
    dest = unique(
        folder(out or src.parent) / (src.stem + ("-合并" if merge else "") + "." + target)
    )
    notes = set()
    with staged(dest) as temp:
        if ext in ("jpg", "jpeg", "png"):
            if target == "pdf":
                image_pdf(paths, temp)
            elif target == "jpeg":
                raster(src).save(
                    temp,
                    "JPEG",
                    quality=max(1, min(int(quality), 100)),
                    subsampling=0,
                    optimize=True,
                )
            else:
                raster(src).save(temp, "PNG")
        elif ext == "mobi":
            mobi_pdf(src, temp, notes)
        else:
            doc = make_markup(src, ext, notes)
            if target == "html":
                temp.write_text(doc, encoding="utf-8")
            else:
                print_html(doc, temp)
        if target == "pdf":
            import pymupdf as fitz

            with fitz.open(temp) as pdf:
                if not pdf.page_count:
                    raise ValueError("生成的 PDF 没有页面。")
    return {"path": str(dest), "size": dest.stat().st_size, "notes": sorted(notes)}
