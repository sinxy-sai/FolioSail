"""Local file primitives shared by the desktop bridge and translation tools."""

import base64
import json
import os
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path


def folder(value):
    path = Path(value).expanduser().resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


def input_file(value):
    path = Path(value).expanduser().resolve()
    if not path.is_file():
        raise ValueError("找不到文件，请确认文件仍在原位置。")
    return path


def unique(path):
    candidate, n = path, 2
    while candidate.exists():
        candidate = path.with_name(f"{path.stem} ({n}){path.suffix}")
        n += 1
    return candidate


@contextmanager
def staged(path, *, replace=False):
    """Publish completed artifacts only. A parallel job must never replace another result."""
    path = Path(path)
    fd, temp = tempfile.mkstemp(prefix=".foliosail-", suffix=path.suffix, dir=path.parent)
    os.close(fd)
    temp = Path(temp)
    try:
        yield temp
        if not temp.stat().st_size:
            raise ValueError("没有生成有效内容。")
        if replace:
            temp.replace(path)
        elif os.name == "nt":
            temp.rename(path)  # fails if another writer already created path
        else:
            os.link(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def save_json(path, data):
    with staged(path, replace=True) as output:
        output.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def read_json(path):
    return Path(path).read_text(encoding="utf-8-sig")


def json_data(path):
    def strict(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("JSON 中有重复字段 " + str(key)[:60])
            result[key] = value
        return result

    return json.loads(read_json(path), object_pairs_hook=strict)


def data_url(data, mime="image/png"):
    return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")


def asset(root, filename):
    if not isinstance(filename, str) or not re.fullmatch(
        r"(pages|figures)/[a-z0-9-]+\.png", filename
    ):
        raise ValueError("无效的项目图片路径。")
    path = (root / filename).resolve()
    if not path.is_relative_to(root):
        raise ValueError("项目图片超出项目目录。")
    return input_file(path)
