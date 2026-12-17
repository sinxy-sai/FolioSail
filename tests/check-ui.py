"""Exercise the built UI offline. File dialogs and engine calls stay inside the test page."""

import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from convert import browser_path

DIST = Path(__file__).resolve().parents[1] / "ui/dist"

HOST = """
window.files = []
window.ops = []
window.runtime = {OnFileDrop: fn => window.dropFiles = fn, EventsOn: () => {}}
window.go = {main: {App: {
  Inputs: async () => [],
  Editing: async () => {},
  Pick: async kind => { window.ops.push(kind); return window.files },
  Files: async paths => paths.map(path => ({path, name: path.split('/').pop(), size: 512})),
  Run: async data => {
    const r = JSON.parse(data)
    window.ops.push(r)
    if (r.op === 'environment') return JSON.stringify({engine: 'engine.exe', codex: '', browser: ''})
    if (r.op === 'convert') return JSON.stringify({path: r.paths[0] + '.' + r.target, notes: []})
    if (['parse','apply'].includes(r.op)) return JSON.stringify({
      project: 'D:/Work/test.foliosail', name: 'test', count: 1, total: 1, done: 0, revision: 0,
      figures: 0, pages: [{number:1, total:1, done:0}]
    })
    if (r.op === 'read') return JSON.stringify({
      number: 1, revision: 0, width: 1, height: 1, previewData:
        'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==',
      blocks: [{id: 'p0001-b001', kind: 'text', source: 'Hello', translate: true,
                translation: '', bbox: [0,0,1,1]}]
    })
    throw Error(r.op)
  }
}}}
"""


def local_asset(route):
    url = urlsplit(route.request.url)
    path = (DIST / (url.path.lstrip("/") or "index.html")).resolve()
    if url.hostname != "local.test" or not path.is_relative_to(DIST) or not path.is_file():
        return route.abort()
    # File associations for JS on Windows can yield the wrong MIME type.
    types = {".js": "application/javascript", ".html": "text/html", ".css": "text/css"}
    route.fulfill(path=path, content_type=types.get(path.suffix))


def check(page):
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.route("**/*", local_asset)
    page.add_init_script(HOST)
    page.goto("http://local.test/")
    expect(page.locator(".tile")).to_have_count(8)
    for width, height in [(904, 616), (1024, 701), (1150, 754), (1280, 720), (1440, 900)]:
        page.set_viewport_size({"width": width, "height": height})
        clipped = page.evaluate("""() => Array.from(document.querySelectorAll(
            'main,.tile,.mast-inner,.status-inner'
        )).filter(el => el.scrollWidth > el.clientWidth + 1 ||
            el.scrollHeight > el.clientHeight + 1).map(el => el.className || el.tagName)""")
        assert not clipped, (width, height, clipped)

    for label, count in [("图片", 3), ("文档", 5), ("全部", 8)]:
        page.get_by_role("button", name=label, exact=True).click()
        expect(page.locator(".tile")).to_have_count(count)
    page.evaluate("window.files = ['D:/Work/sample.jpg']")
    page.get_by_role("button", name="PNG 与 JPEG 互转").click()
    expect(page.locator(".file select")).to_have_value("png")
    page.evaluate("window.files = ['D:/Work/转换测试.md']")
    page.keyboard.press("Control+o")
    expect(page.locator(".file")).to_have_count(2)
    page.locator(".queue-actions .primary").click()
    expect(page.locator(".file.ok")).to_have_count(2)
    page.locator("nav").get_by_text("最近记录").click()
    page.get_by_role("searchbox").fill("sample")
    expect(page.locator(".file")).to_have_count(1)

    page.set_viewport_size({"width": 904, "height": 616})
    page.locator(".settings").click()
    expect(page.get_by_role("dialog")).to_be_focused()
    page.keyboard.press("Escape")
    expect(page.locator(".settings")).to_be_focused()
    page.evaluate("window.dropFiles(0, 0, ['D:/Work/test.pdf'])")
    page.locator(".block textarea").fill("你好")
    page.keyboard.press("Control+s")
    expect(page.locator(".status-toast")).to_have_text("已保存到工程")
    assert page.evaluate("window.ops.find(r=>r.op==='apply').items[0].translation") == "你好"
    page.locator(".reader-title .primary").click()
    expect(page.get_by_role("dialog")).to_contain_text("导出译文")
    expect(page.locator(".status-toast")).to_have_count(0)
    assert not errors, errors
    print("UI layout, shortcuts, conversion, history, editor and dialogs passed")


if __name__ == "__main__":
    with sync_playwright() as driver:
        browser = driver.chromium.launch(executable_path=browser_path(), headless=True)
        try:
            check(browser.new_page(locale="zh-CN", reduced_motion="reduce"))
        finally:
            browser.close()
