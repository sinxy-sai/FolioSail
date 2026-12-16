"""Translate only content. Keep diagrams, tabular values and equations as original crops."""

import html
import tempfile
from pathlib import Path

from convert import SAFE, print_html
from files import asset, data_url, folder, staged, unique
from product import NAME

STYLE = """
@page{size:A4;margin:0}
*{box-sizing:border-box}
html,body{margin:0;padding:0;color:#1e2e3b}
.sheet{height:296mm;width:210mm;padding:14mm 18mm 13mm;break-after:page;display:flex;flex-direction:column}
.sheet:last-child{break-after:auto}
header,footer{font:9pt "Microsoft YaHei",sans-serif;color:#5c647c;display:flex;gap:12px;align-items:center}
header{padding-bottom:3mm;border-bottom:1px solid #d9dbee;margin-bottom:5mm}
footer{padding-top:3mm;border-top:1px solid #d9dbee;margin-top:4mm}
strong{color:#5740b9;font-weight:700;white-space:nowrap}
.name{flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.viewport{flex:1;min-height:0}
.flow{display:flow-root;font:11.4pt/1.62 "SimSun","Noto Serif CJK SC",serif;overflow-wrap:anywhere}
.block{margin:0 0 .62em;white-space:pre-wrap}
.title,.section-header{font: bold 13.8pt/1.35 "Microsoft YaHei",sans-serif;color:#2f2767;margin:.7em 0 .42em}
.title{font-size:17pt}
.block:first-child{margin-top:0}
.caption,.picture,.table,.page-header,.footnote,.page-footer,.formula{font:9.7pt/1.58 "Microsoft YaHei",sans-serif;color:#4e5d74}
img{display:block;max-width:100%;max-height:144mm;margin:2mm auto;object-fit:contain}
.formula img{max-height:47mm}.missing{border-left:2pt solid #c49341;padding-left:7pt;color:#735321}
"""

# Run only on markup assembled from escaped plain text and verified PNGs.
PAGINATE = r"""async () => {
  await Promise.all(Array.from(document.images, im => im.decode()));
  const counts = [];
  const pages = Array.from(document.querySelectorAll('.sheet'));
  for (const sheet of pages) {
    let count=1, current=sheet;
    const content=current.querySelector('.flow');
    const viewport=current.querySelector('.viewport');
    const over=()=>content.getBoundingClientRect().height > viewport.clientHeight-2;
    for (const z of [0.97,0.94,0.91,0.88,0.85,0.82]) {
      if (!over()) break;
      content.style.zoom=String(z);
    }
    if(over()){
      content.style.zoom='1';
      const queue=Array.from(content.children);
      content.replaceChildren();
      let target=content;
      while(queue.length){
        const item=queue.shift();
        target.appendChild(item);
        if(target.getBoundingClientRect().height <= viewport.clientHeight-2)continue;
        item.remove();
        if(!target.childElementCount){
          const txt=item.textContent;
          if(txt.length<2)throw new Error("单个内容块超过页面高度");
          const mid=Math.floor(txt.length/2);
          const next=item.cloneNode(false);
          next.textContent=txt.slice(mid);
          const image=item.querySelector('img');
          item.textContent=txt.slice(0,mid);
          if(image)item.prepend(image);
          queue.unshift(item,next);
          continue;
        }
        queue.unshift(item);
        const clone=sheet.cloneNode(true);
        target=clone.querySelector('.flow');
        target.replaceChildren();
        clone.querySelector('.part').textContent+=' · 续 '+(++count);
        current.after(clone);
        current=clone;
      }
    }
    counts.push(count);
  }
  return counts;
}"""


def export(project, fmt="pdf", out="", draft=False):
    import pymupdf as fitz

    if fmt not in ("md", "pdf", "bilingual"):
        raise ValueError("导出格式应为 pdf、bilingual 或 md。")
    missing = project.validate()
    if missing and not draft:
        raise ValueError(f"尚有 {len(missing)} 个内容块待译，请完成翻译或选择导出草稿。")
    draft = bool(missing)
    name = project.doc["name"]
    stem = name + ("-双语" if fmt == "bilingual" else "-中文") + ("-草稿" if draft else "")
    dest = unique(
        folder(out or project.root / "exports") / (stem + (".md" if fmt == "md" else ".pdf"))
    )
    md = ["# " + name.replace("<", "&lt;") + (" · 译文草稿" if draft else " · 中文译文")]
    markup = [
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">',
        '<meta http-equiv="Content-Security-Policy" content="' + SAFE + '">',
        "<title>" + html.escape(stem) + "</title><style>" + STYLE + "</style></head><body>",
    ]
    for p in project.pages:
        n = p["number"]
        md.append(f"## 原文第 {n} 页")
        notice = "草稿 · 含未译内容" if draft else "简体中文译本"
        markup.append(
            f'<section class="sheet"><header><strong>{html.escape(NAME.upper())}</strong><div class="name">{html.escape(name)}</div>'
            f'<span>{notice}</span></header><div class="viewport"><div class="flow">'
        )
        for b in p["blocks"]:
            kind = b["kind"]
            if kind == "page-footer" and not b["translate"]:
                continue
            text = project.items.get(b["id"], "")
            pending = b["translate"] and not text
            if pending:
                text = "〔待译〕" + b["source"]
            elif not b["translate"] and not b.get("image"):
                text = b["source"]
            style = html.escape(kind) + (" missing" if pending else "")
            markup.append(f'<div class="block {style}">')
            if b.get("image") and kind != "scan":
                image = data_url(asset(project.root, b["image"]).read_bytes())
                width = min(100, max(12, (b["bbox"][2] - b["bbox"][0]) / p["width"] * 125))
                if fmt == "md":
                    md.append(f"![{b['id']}]({image})")
                else:
                    markup.append(f'<img src="{image}" style="width:{width:.2f}%">')
            if pending and kind == "scan":
                image = data_url(asset(project.root, b["image"]).read_bytes())
                md.append(f"![扫描页 {n}]({image})")
                markup.append(f'<img src="{image}">')
            if text:
                md.append(
                    ("### " if kind in ("title", "section-header") else "")
                    + text.replace("<", "&lt;")
                )
                markup.append(html.escape(text))
            markup.append("</div>")
        markup.append(
            f'</div></div><footer><span class="name">{html.escape(NAME)}　/　{notice}</span>'
            f'<strong class="part">原文第 {n} 页</strong></footer></section>'
        )
    with staged(dest) as output:
        if fmt == "md":
            output.write_text("\n\n".join(md) + "\n", encoding="utf-8")
        else:
            with tempfile.TemporaryDirectory(dir=dest.parent) as tmpdir:
                intermediate = Path(tmpdir) / "translation.pdf"
                counts = print_html("".join(markup) + "</body></html>", intermediate, paper=True)
                with (
                    fitz.open(intermediate) as zh,
                    fitz.open(project.root / "original.pdf") as original,
                    fitz.open() as result,
                ):
                    if len(zh) != sum(counts) or len(original) != len(counts):
                        raise ValueError("PDF 页数与排版结果不一致，未导出。")
                    toc = []
                    start = 0
                    for n, count in enumerate(counts, 1):
                        if fmt == "bilingual":
                            toc.append([1, f"第 {n} 页 · 原文", len(result) + 1])
                            result.insert_pdf(
                                original,
                                from_page=n - 1,
                                to_page=n - 1,
                                links=False,
                                annots=False,
                                widgets=False,
                                final=n == len(counts),
                            )
                        toc.append([1, f"第 {n} 页 · 译文", len(result) + 1])
                        result.insert_pdf(
                            zh, from_page=start, to_page=start + count - 1, final=n == len(counts)
                        )
                        start += count
                    result.set_toc(toc)
                    result.set_metadata({"title": stem, "creator": NAME})
                    result.save(output, garbage=3, deflate=True)
    return {
        "path": str(dest),
        "size": dest.stat().st_size,
        "notes": [f"草稿中有 {len(missing)} 处待译"] if draft else [],
    }
