# 第三方组件与对应源码

FolioSail 的自研代码采用 [AGPL-3.0-only](LICENSE)。第三方组件保留上游版权声明和许可条款。Windows 发行包中的 `licenses/index.json` 可用于查找各组件的版本与许可文件。

## PDF 与版面识别

本版本使用 Artifex 的开源发行版。[PyMuPDF 2.2](https://pypi.org/project/pymupdf/2.2/) 和 [MuPDF](https://artifex.com/licensing) 提供 AGPLv3 和商业授权选项。各源文件中单独标注的许可仍然适用，例如 PyMuPDF 的 `__init__.py` 标有 GPL-3.0-only。随包收录了 AGPLv3 和 GPLv3 全文。

| 组件 | 本版本对应的上游源码 |
|---|---|
| PyMuPDF 2.2 | [源码压缩包](https://files.pythonhosted.org/packages/a9/c5/25a5e7d63224bece0196207ab3e8f300abcd079051a79447be370d387e02/pymupdf-2.2.tar.gz)，构建记录对应[提交 ac3ad01](https://github.com/pymupdf/PyMuPDF/tree/ac3ad01a923b647d7f963d288126259ca8a8fdbc) |
| MuPDF 1.28.6 | [含依赖的源码压缩包](https://mupdf.com/downloads/archive/mupdf-1.28.6-source.tar.gz) · [上游标签](https://github.com/ArtifexSoftware/mupdf/tree/1.28.6) |
| PyMuPDF Layout 2.2 | [源码和模型](https://github.com/ArtifexSoftware/pymupdf_layout/tree/6f009fbf65901119893c25c45632d067d0eb9a89) · [上游许可](https://github.com/ArtifexSoftware/pymupdf_layout/blob/6f009fbf65901119893c25c45632d067d0eb9a89/LICENSE) |
| ONNX Runtime 1.32.0 | [上游源码](https://github.com/microsoft/onnxruntime/tree/v1.32.0)，随包附有 MIT 许可和 ThirdPartyNotices.txt |

PyMuPDF 2.2 的 Windows wheel 内置版面模块。上表的 PyMuPDF 源码包不含该模块，需要同时取得 Layout 源码。其 16 个 ONNX 文件与上游提交中的 `source/layout/resources/onnx/` 逐一匹配。构建时用 `third-party/pymupdf-layout-2.2.sha256` 复核，发行包在 `licenses/` 中附同一份清单。锁定的 `pymupdf-layout` 和 `pymupdf4llm` 2.2 依赖包仅含元数据，清单将它们标为 `metadata_only`。

## 其他主要组件

| 用途 | 直接依赖或运行时 | 版本位置 |
|---|---|---|
| Windows 窗口与资源 | Wails、Go WebView2、x/sys、winres | `go.mod`、`go.sum` |
| 桌面界面 | Vue、Lucide Vue Next，构建使用 Vite 与 TypeScript | `ui/package-lock.json` |
| Markdown 与公式 | markdown-it-py、mdit-py-plugins、latex2mathml | `requirements.txt` |
| DOCX、图片与 HTML | Mammoth、Pillow、Beautiful Soup、Playwright 及驱动 | `requirements.txt` |
| 本地推理与运行环境 | ONNX Runtime、NumPy、CPython、PyInstaller 引导程序 | `requirements.txt` 和实际构建环境 |

Edge、Chrome、WebView2 Runtime 和 Codex CLI 由用户环境提供，不随发行包分发。

## 安装包未附全文的组件

- [latex2mathml 3.81.1](https://github.com/roniemartinez/latex2mathml/blob/fb724a91658cf41d2fad0192da0845b05446f208/LICENSE) 的 MIT 授权文件取自上游标签对应的固定提交 `fb724a91658cf41d2fad0192da0845b05446f208`。源码中保存在 `third-party/latex2mathml-3.81.1.txt`，打包时随版本收录。其 `unimathsymbols.txt` 另附 Günter Milde 的版权与 [LPPL](https://www.latex-project.org/lppl/) 声明，保留在原数据文件中。
- [cobble 0.1.4](https://github.com/mwilliamson/python-cobble/blob/a4f92a3462303c1402c8c55e3b5a45fa3bc2fa37/README.rst) 的作者为 Michael Williamson。上游标明 [BSD-2-Clause](https://opensource.org/license/bsd-2-clause)，未附独立的许可全文。发行包补充收录作者信息、上游地址和 [SPDX 标准条款](https://spdx.org/licenses/BSD-2-Clause.html)，见 `third-party/cobble-0.1.4.txt`。

## 发行包内的声明

`.\package.ps1 -Release` 在 ZIP 的 `licenses` 中汇总许可与告知文件。Python 清单覆盖完整锁定环境，可能含仅参与构建或测试的工具。Go 模块根据成品的构建信息识别。前端清单包括 Vue 运行时和图标库。FolioSail 的[对应源码及构建脚本](https://github.com/sinxy-sai/FolioSail/tree/v0.1.0)与上游组件可以分别获取。
