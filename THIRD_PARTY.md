# 第三方组件与分发核对

本项目尚未选定自身的许可证。下列条目记录依赖来源，第三方许可证只适用于对应组件。

## PDF 与版面识别

当前构建使用 PyMuPDF 2.2 及其配套布局模块。根据 [PyMuPDF 官方授权说明](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright)，PyMuPDF 和 MuPDF 提供 AGPL 与 Artifex 商业许可两种选择。公开分发前应确认采用的授权路径、应用与依赖的许可兼容性、对应源代码及告知义务。随附的依赖许可证副本不代表已经取得商业许可。

当前锁定的 `pymupdf-layout` 和 `pymupdf4llm` 2.2 安装包仅含兼容性元数据，清单将它们标为 `metadata_only`。[版面模块](https://pymupdf.readthedocs.io/en/latest/rag.html) 已包含在 PyMuPDF 中。仍需核对随包模型、原生库及 ONNX Runtime 的第三方声明。

## 其他主要组件

| 用途 | 直接依赖或运行时 | 版本位置 |
|---|---|---|
| Windows 窗口与资源 | Wails、Go WebView2、x/sys、winres | `go.mod`、`go.sum` |
| 桌面界面 | Vue、Lucide Vue Next，构建使用 Vite 与 TypeScript | `ui/package-lock.json` |
| Markdown 与公式 | markdown-it-py、mdit-py-plugins、latex2mathml | `requirements.txt` |
| DOCX、图片与 HTML | Mammoth、Pillow、Beautiful Soup、Playwright 及驱动 | `requirements.txt` |
| 本地推理与运行环境 | ONNX Runtime、NumPy、CPython、PyInstaller 引导程序 | `requirements.txt` 和实际构建环境 |

Edge、Chrome、WebView2 Runtime 和 Codex CLI 由用户环境提供，不随预览包分发。

## 安装包未附全文的组件

- [latex2mathml 3.81.1](https://github.com/roniemartinez/latex2mathml/blob/fb724a91658cf41d2fad0192da0845b05446f208/LICENSE) 的 MIT 授权文件取自上游标签对应的固定提交 `fb724a91658cf41d2fad0192da0845b05446f208`。源码中保存在 `third-party/latex2mathml-3.81.1.txt`，打包时随版本收录。其 `unimathsymbols.txt` 另附 Günter Milde 的版权与 [LPPL](https://www.latex-project.org/lppl/) 声明，保留在原数据文件中。
- [cobble 0.1.4](https://github.com/mwilliamson/python-cobble/blob/a4f92a3462303c1402c8c55e3b5a45fa3bc2fa37/README.rst) 的作者为 Michael Williamson。该版本的包元数据与上游说明标示 [BSD-2-Clause](https://opensource.org/license/bsd-2-clause)。经核对提交 `a4f92a3462303c1402c8c55e3b5a45fa3bc2fa37`，该版本未提供独立的许可证全文。清单保留待核对标记，正式分发前需确认适用的署名和完整声明。

## 预览包内的声明

`.\package.ps1 -Preview` 在 ZIP 的 `licenses` 中汇总构建环境能找到的授权与告知文件。`index.json` 按来源记录组件、版本、附带文本和缺失项。Python 清单按完整锁定环境保守收集，可能含仅参与构建或测试的工具。Go 模块根据成品的构建信息识别。前端清单包括 Vue 运行时和图标库。

自动清单便于核对，不能单独用作许可合规结论。分发前还需人工复核未提供单独文本的上游包、内嵌的原生库和模型、运行时及图标素材。
