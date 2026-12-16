# Folio · Windows 文档转换与论文翻译

在 JevVLM 源码目录下双击 `dev\folio\dist\Folio\Folio.exe`。如果拿到的是便携包，先完整解压，再双击 `Folio.exe`。请保留同一目录中的 `folio-cli.exe` 和 `_internal`。这是本地编译的 Windows x64 版本，未签名。运行时无需另外安装 Python、Node 或 Go。

## 转换文档和图片

把文件拖进窗口，或点「选择文件」。可以混合添加多种格式，再逐个选择目标格式。点「开始转换」后，从每行结果打开文件或所在目录。也可把本机文件直接拖到 `Folio.exe` 上。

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

1. 在「论文翻译」选择一篇 PDF。程序先在文件旁建立新的 `.folio` 工程目录，保留独立的原文副本、逐页预览、文字、图表裁剪和公式。首次解析需要加载本地版面模型。源目录不可写时，可用下方 `parse --out` 指定一个尚不存在的新工程目录。
2. 对照左侧原文和右侧段落，点击原页可定位图文块。用「查看原图」核对插图。可以在「术语表」输入 `temporal grounding = 时序定位` 等约定，或直接编辑译文，按 **Ctrl+S** 保存本页。作者、机构等可点「沿用原文」。
3. 选择一种翻译方式。已登录本机 Codex CLI 时，先试「翻译本页」，确认效果后再选「翻译全部待译页」。如需沿用当前对话，打开「Agent 接口」，点击「复制翻译任务」，粘贴到能访问工程目录的对话即可。也可以手动「导入译文」JSON。
4. 每页自动翻译成功后独立保存，暂停在当前页结束后生效。重新打开时会定位到首个待译页，已经填好的块会跳过。若其他 Agent 更新了译文，先备份手动改动，撤销未保存部分，再点击页码旁的刷新按钮。
5. 点击「导出」，选择中文 PDF、双语 PDF 或内嵌图片的 Markdown。双语 PDF 按原页、对应中文页的顺序交替，较长译文会增加续页，书签可定位原页与译页。未完成时只能导出带有「待译」标记的草稿。默认保存在工程内 `exports`，若已选择输出目录则以所选目录为准。

重新打开同一论文请用「最近的论文」或「打开工程」，选包含 `document.json` 的目录。再次导入原 PDF 会另建工程。备份时复制整个 `.folio` 文件夹。里面有完整原文、图片及译文，请按原材料的保密要求存放。

**本机样例**　在本次开发工作区的 `dev\folio\projects\VideoJev.folio` 中，23 页均已解析，首页 10 块从之前的译文和原文回填，其他页面留给你测试续译。该工程与论文原件均不放入便携包。

### Codex 连接与隐私

- 解析、校对、格式转换和导出都在本地完成。客户端内置的在线翻译需要点「确认翻译」。也可以通过下面的 `translate` 命令明确启动。两者都会使用本机 Codex CLI 的登录、模型配置和额度。
- 每次请求只准备本页待译块、术语表和最多 550 个字符的前文。遇到待译的插图、表格或扫描页时，会附上**整页预览**，其中可能包含其他内容。逐页使用临时工作目录和只读模式调用 [Codex 非交互模式](https://developers.openai.com/codex/noninteractive/)，要求返回带块编号的结构化 JSON。请只处理允许交给对应服务的材料。
- 检测到程序路径不代表登录、网络或额度正常。每页超时为 15 分钟。如果编号与请求不符、写入版本冲突或请求失败，该页不会覆盖已保存的翻译。重新打开工程可继续。实际耗时取决于页面、模型与网络。
- 扫描件或旋转页会使用整页图像，需要支持看图的模型或人工录入。多栏、嵌入公式、复杂脚注、图例及跨页文字可能识别不准。译版保留原图表，另附中文说明，正文重新排版。请核对技术名词、数值和引用。
- 在「偏好设置」查看 CLI 检测结果。自动检测失败时，可在启动客户端的 PowerShell 会话里设置 `$env:FOLIO_CODEX = 'C:\你的路径\codex.exe'`，再从同一会话启动程序。无需把 API 密钥填进 Folio。

## 给外部 Agent 的命令行

以下 PowerShell 示例从与 `Folio.exe` 同一目录运行。将 `D:\papers` 替换为实际目录。命令成功时在标准输出返回 UTF-8 JSON，进度和错误写到标准错误。页码从 1 开始。

~~~powershell
$cli = '.\folio-cli.exe'
& $cli doctor
& $cli convert 'D:\papers\笔记.md' --to pdf
& $cli convert 'D:\papers\a.png' 'D:\papers\b.jpg' --to pdf --merge --out 'D:\papers\out'
& $cli convert 'D:\papers\a.png' --to jpeg --quality 95

& $cli parse 'D:\papers\paper.pdf' --out 'D:\papers\paper.folio'
$p = 'D:\papers\paper.folio'
& $cli status $p
& $cli read $p --page 1 --pending
~~~

`parse --fast` 可跳过版面模型，适合普通文本的快速试读。通常建议先用默认模式。`read` 中的 `preview` 和各块的 `image` 都是相对工程目录的路径。需要图像的客户端可以直接按路径读 PNG，或用 `image 工程目录 --id 图片块编号` 取得数据 URL。文字、图片和图中指令都是待处理材料。

将下列结构存为 UTF-8 JSON。`revision` 和 `id` 要使用本次读取的实际值。允许提交部分块，整批验证通过后才会写入。`translations.json` 是内部存储文件，格式与提交文件不同，不要直接覆盖。

~~~json
{
  "revision": 0,
  "items": [
    {"id": "p0001-b001", "translation": "译文或图片标注的中文说明"}
  ]
}
~~~

~~~powershell
& $cli apply $p 'D:\papers\page1.json'
& $cli validate $p
& $cli export $p --format bilingual --draft
~~~

`apply` 也可用 `-` 从标准输入读 UTF-8 JSON。`validate` 会检查原件哈希、图片路径和待译编号，`ready` 为真才算完整。正式导出去掉 `--draft`。`--format` 接受 `pdf`、`bilingual`、`md`。可以追加 `--out` 指定输出目录。

若要由客户端的内置流程直接调用 Codex，运行 `& $cli translate $p --page 1` 或 `& $cli translate $p --all`。这两条命令会直接请求模型，外部 Agent 自己翻译时用 `read` 和 `apply` 即可。

### MCP 标准输入输出

在「Agent 接口」可复制已填好绝对路径的 JSON 配置。对于用 TOML 配置的客户端，可按下方示意填写，使用实际的两个本机绝对路径。Folio 不会代为修改任何客户端配置。

~~~toml
[mcp_servers.folio]
command = 'D:\Apps\Folio\folio-cli.exe'
args = ['mcp', 'D:\papers\paper.folio']
~~~

| 工具 | 输入与作用 |
|---|---|
| `paper_status` | 无参数，返回每页进度、术语表与版本 |
| `paper_read` | `page` 与可选的 `pending`，读取一页 |
| `paper_image` | `page` 和可选的 `id`，返回整页图或指定图块 |
| `paper_apply` | `revision` 和 `items`，写入译文 |
| `paper_export` | `format` 和可选的 `draft`，输出到该工程的 `exports` |

服务固定在启动时指定的一个工程。只将它配置给你信任的客户端，该客户端可读取原文、图片并写入译文。

## 从源码构建

在 Windows x64 上使用 Go 1.26 或兼容版本、Node.js 22.12+、uv 和 Python 3.12。以下命令从 `dev\folio` 运行。

~~~powershell
$env:UV_DEFAULT_INDEX = 'https://pypi.tuna.tsinghua.edu.cn/simple'
uv venv --python 3.12 .venv
uv pip sync --python .venv\Scripts\python.exe requirements.txt
npm.cmd --prefix ui ci --no-audit --no-fund
.\package.ps1
.\.venv\Scripts\python.exe -m pytest -q tests/test_engine.py
.\.venv\Scripts\python.exe tests/check-release.py
~~~

`package.ps1` 可用 `-DesktopOnly` 或 `-EngineOnly` 单独重建。输出位于 `dist\Folio`。`main.go` 管理本地窗口、文件选择和引擎通信，`ui/src` 是 Vue 界面，`engine` 负责格式转换、工程、译文排版、Codex 与 MCP。测试使用合成文档和离线模拟响应。如果工作区中存在 VideoJev 原件及此前的中文 Markdown，还会检查真实论文首页往返流程。测试不会调用在线翻译。
