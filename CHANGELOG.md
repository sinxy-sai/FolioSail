# 变更记录

## [v0.2.0](https://github.com/sinxy-sai/FolioSail/releases/tag/v0.2.0) · 2026-12-17

- 顶部导航和底部状态栏为转换队列、论文原文与译文腾出更多横向空间。
- 新增像素帆船与翻译书页插画。使用高饱和色块区分快捷转换，阅读区域保持浅色底。
- 快捷转换可筛选文档和图片。最近记录支持按文件名或类型搜索。
- 按 `Ctrl+O` 选择文件，按 `Ctrl+S` 保存本页译文。弹窗支持键盘导航和 `Esc` 关闭。
- 继续使用 `.foliosail` 工程，保留已有工程和偏好设置。

## [v0.1.0](https://github.com/sinxy-sai/FolioSail/releases/tag/v0.1.0) · 2026-12-17

首个公开版本面向 Windows x64。完整解压便携包后打开 `FolioSail.exe` 即可使用。

- 支持 Markdown 转 PDF 或 HTML、静态 HTML 转 PDF，以及 DOCX 和无 DRM 的 MOBI 重排为 PDF。
- 支持 PNG 与 JPEG 互转、单张图片转 PDF、多图排序合并与批量队列。
- 新增本地论文工程、原页定位、图表预览、术语表、按页续译、中文与双语 PDF 和 Markdown 导出。
- 支持用户确认后调用 Codex CLI，也可以使用 JSON 文件或工程专属 MCP 服务交接译文。
- 翻译工程使用 `.foliosail`。内部预览版用户请从原始 PDF 重新创建工程。
- 采用 AGPL-3.0-only，随附许可证、第三方声明及 SHA-256 校验文件。
