"""Tiny offline fixtures created locally, including an uncompressed PalmDOC/MOBI 6 book."""

import struct
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw


def write_book(dest):
    body = "<html><body><h1>Folio book</h1><p>Local ebook test. 电子书正文。</p></body></html>".encode()
    pdb = bytearray(78)
    pdb[:5] = b"Folio"
    pdb[60:68] = b"BOOKMOBI"
    struct.pack_into(">H", pdb, 76, 2)
    title = b"Folio test"
    palm = struct.pack(">HHIHHHH", 1, 0, len(body), 1, 4096, 0, 0)
    mobi = bytearray(232)
    struct.pack_into(">4sIIIII", mobi, 0, b"MOBI", 232, 2, 65001, 707, 6)
    for offset in range(24, 64, 4):
        struct.pack_into(">I", mobi, offset, 0xFFFFFFFF)
    struct.pack_into(">IIII", mobi, 64, 2, 16 + 232, len(title), 9)
    struct.pack_into(">II", mobi, 88, 6, 2)
    struct.pack_into(">I", mobi, 152, 0xFFFFFFFF)
    struct.pack_into(">HH", mobi, 176, 1, 1)
    header = palm + mobi + title + b"\0" * 32
    start = len(pdb) + 18
    dest.write_bytes(
        pdb + struct.pack(">IIIIH", start, 0, start + len(header), 2, 0) + header + body
    )


def fixtures(dest):
    dest.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (600, 260), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((30, 18, 570, 242), 38, "#6452d1")
    draw.ellipse((255, 80, 345, 170), fill="white")
    img.save(dest / "图 1.png")
    img.convert("RGB").save(dest / "picture.jpg")
    (dest / "文稿.md").write_text(
        """# Folio 笔记

文档转换测试。English and **中文**.

| 模型 | 数值 |
|---|---:|
| Example | 95.4 |

![测试图片](图%201.png)

$$
a^2 + b^2 = c^2
$$
""",
        encoding="utf-8",
    )
    (dest / "sample.html").write_text(
        """<!doctype html><meta charset="utf-8"><style>h1{color:rebeccapurple}</style>
<h1>HTML 中文页面</h1><script>document.body.innerHTML='BadScript';</script>
<img src="图%201.png"><p>Page two.</p>""",
        encoding="utf8",
    )
    with ZipFile(dest / "稿件.docx", "w") as z:
        z.writestr(
            "[Content_Types].xml",
            """<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>""",
        )
        z.writestr(
            "_rels/.rels",
            """<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>""",
        )
        z.writestr(
            "word/document.xml",
            """<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Word 中文测试文档</w:t></w:r></w:p></w:body></w:document>""",
        )
    write_book(dest / "book.mobi")


if __name__ == "__main__":
    fixtures(Path(".cache/samples"))
