# <img src="assets/foliosail.svg" width="48" height="48" align="absmiddle" alt=""> FolioSail

[![AGPL-3.0-only](https://img.shields.io/badge/License-AGPL--3.0--only-554bb8)](LICENSE)
[![Windows build](https://github.com/sinxy-sai/FolioSail/actions/workflows/windows.yml/badge.svg)](https://github.com/sinxy-sai/FolioSail/actions/workflows/windows.yml)

一个面向 Windows x64 的文档转换与论文翻译客户端。常用格式可在本地批量转换。翻译论文时，FolioSail 提取段落、页面和图表，按编号接收译文，再生成中文 PDF、双语 PDF 或 Markdown。

**[下载 Windows x64 便携包](https://github.com/sinxy-sai/FolioSail/releases/download/v0.2.0/FolioSail-0.2.0-windows-x64.zip)**　·　[版本说明与校验值](https://github.com/sinxy-sai/FolioSail/releases/tag/v0.2.0)　·　[更新记录](CHANGELOG.md)

![FolioSail v0.2.0 格式转换首页，含文件拖放区和八个快捷转换入口](assets/home.png)

## 快速开始

- **使用便携包**　将 ZIP 完整解压到空目录，打开 `FolioSail` 文件夹，双击 `FolioSail.exe`。请保持 `foliosail-engine.exe` 和 `_internal` 与主程序在同一目录。程序未签名，建议先[校验下载文件](docs/building.md#校验下载文件)。无需安装开发工具。
- **从源码构建**　按 [Windows 构建与测试](docs/building.md) 安装依赖并运行 `.\package.ps1`。
- **使用现有 Agent**　打开翻译工程后点击「Agent 接口」复制任务说明。JSON 示例和 MCP 配置见 [Agent 接入指南](docs/agent-api.md)。

### 从 v0.1.0 升级

将 v0.2.0 完整解压到新目录，启动后可直接打开已有的 `.foliosail` 工程。顶部导航可切换格式转换、论文翻译和最近记录。底部可更改输出目录，右上角齿轮可调整 JPEG 质量和查看运行环境。

在格式转换和论文翻译页按 **Ctrl+O** 可直接选择文件。快捷转换可按文档或图片筛选，最近记录支持搜索文件名、扩展名或操作类型。

## 转换文档和图片

把文件拖进窗口，或点「选择文件」。可以混合添加多种格式，再逐个选择目标格式。点「开始转换」后，从每行结果打开文件或所在目录。也可把本机文件直接拖到 `FolioSail.exe` 上。

| 输入 | 可选输出 | 处理方式 |
|---|---|---|
| Markdown | PDF、HTML | 支持标题、表格、代码、任务列表、常用美元符号数学公式和相对路径图片 |
| PNG | PDF、JPEG | 转 JPEG 时用白色填充透明区域，在「偏好设置」里调质量 |
| JPG、JPEG | PNG、PDF | 按照片方向信息纠正方向，转 PNG 无法恢复 JPEG 已丢失的细节 |
| 多张 PNG、JPEG | 一个 PDF | 勾选合并，用上下箭头调整顺序，每张一页，页面随图片比例变化 |
| HTML、HTM | PDF | 静态打印，禁用页面脚本和远程资源，动态生成的正文或图表可能缺失 |
| DOCX | PDF | 读取正文、基本样式、图片和表格后重新排版。复杂浮动对象、分页、批注、公式和页眉页脚可能不同或缺失 |
| MOBI | PDF | 只处理可正常读取的无 DRM 电子书，按 A4 重新分页 |

普通转换默认写到原文件旁。可在底部或偏好设置中选择其他目录。遇到同名结果会加序号，保留已有文件。数据表、公式和图片请在交付前核对。Markdown 和 HTML 中的本地图片应放在源文件的同一目录或子目录，使用相对路径。静态 HTML 也支持同一目录树中的样式表链接。

Windows 界面使用 WebView2。排版 Markdown、HTML、DOCX 和译文 PDF 需要本机 Edge 或 Chrome。图片转换、MOBI、论文解析及 Markdown 译本不依赖在线服务。最近记录只保存路径、文件名、操作类型和时间，清除记录不会删除文件。

## 翻译英文论文

1. 在「论文翻译」选择一篇 PDF。程序会在文件旁建立新的 `.foliosail` 工程目录，保存原文副本、逐页预览、文字、图表裁剪和公式。首次解析需要加载本地版面模型。若原文件所在目录只读，请先将 PDF 复制到可写目录。
2. 对照左侧原文和右侧段落，点击原页可定位图文块。用「查看原图」核对插图。可以在「术语表」输入 `temporal grounding = 时序定位` 等约定，或直接编辑译文，按 **Ctrl+S** 保存本页。作者、机构等可点「沿用原文」。
3. 选择一种翻译方式。已登录本机 Codex CLI 时，先试「翻译本页」，确认效果后再选「翻译全部待译页」。如需沿用当前对话，打开「Agent 接口」，点击「复制翻译任务」，粘贴到能访问工程目录的对话即可。也可以手动「导入译文」JSON。
4. 每页自动翻译成功后独立保存，暂停在当前页结束后生效。重新打开时会定位到首个待译页，已经填好的块会跳过。若其他 Agent 更新了译文，先备份手动改动，撤销未保存部分，再点击页码旁的刷新按钮。
5. 点击「导出」，选择中文 PDF、双语 PDF 或内嵌图片的 Markdown。双语 PDF 按原页、对应中文页的顺序交替，较长译文会增加续页，书签可定位原页与译页。未完成时只能导出带有「待译」标记的草稿。默认保存在工程内 `exports`，若已选择输出目录则以所选目录为准。

继续翻译时，使用「继续翻译」或「打开工程」选择 `.foliosail` 目录。客户端只接受 FolioSail 工程。v0.1.0 之前的内部试用工程需重新导入原始 PDF，改目录名无法迁移译文。每次导入都会另建工程。备份时复制整个工程文件夹，按原材料的保密要求存放原文、图片及译文。

### Codex 连接与隐私

- 解析、校对、格式转换和导出都在本地完成。在界面点「确认翻译」时，会使用本机 Codex CLI 的登录、模型配置和额度。
- 每次请求只准备本页待译块、术语表和最多 550 个字符的前文。遇到待译的插图、表格或扫描页时，会附上**整页预览**，其中可能包含其他内容。逐页使用临时工作目录和只读模式调用 [Codex 非交互模式](https://developers.openai.com/codex/noninteractive/)，要求返回带块编号的结构化 JSON。请只处理允许交给对应服务的材料。
- 检测到程序路径不代表登录、网络或额度正常。每页超时为 15 分钟。如果编号与请求不符、写入版本冲突或请求失败，该页不会覆盖已保存的翻译。重新打开工程可继续。实际耗时取决于页面、模型与网络。
- 扫描件或旋转页会使用整页图像，需要支持看图的模型或人工录入。多栏、嵌入公式、复杂脚注、图例及跨页文字可能识别不准。译版保留原图表，另附中文说明，正文重新排版。请核对技术名词、数值和引用。
- 在「偏好设置」查看 Codex CLI 检测结果。自动检测失败时，可在启动客户端的 PowerShell 会话里设置 `$env:FOLIOSAIL_CODEX = 'C:\你的路径\codex.exe'`，再从同一会话启动程序。无需把 API 密钥填进 FolioSail。

**报告问题时请保护原文。** 优先提交由合成内容复现的最小样例。不要上传整份工程、个人路径、登录信息、未公开论文或未脱敏的日志。

## 许可证与源码

Copyright © 2026 FolioSail contributors. FolioSail 采用 [GNU Affero General Public License 第 3 版](LICENSE)（仅第 3 版，`AGPL-3.0-only`）。你可以依照许可条款使用、修改和再分发本程序。本程序不提供任何担保。

[v0.2.0 源码](https://github.com/sinxy-sai/FolioSail/archive/refs/tags/v0.2.0.zip) 包含构建脚本、依赖清单和测试，详见[构建说明](docs/building.md)。第三方组件保留各自的许可条款，来源及对应源码见[第三方组件说明](THIRD_PARTY.md)。
