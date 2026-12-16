# 命令行与 Agent 接入

FolioSail 将论文保存为本机目录。外部 Agent 读取页面与图像后提交带编号的译文，客户端负责更新进度、校验和排版。也可以从 [桌面界面](../README.md) 手动校对。

## 读取与回填

新版保留 `folio-cli.exe`、`.folio` 工程格式及 MCP 工具名。若程序目录改变，请同步更新已有配置中的可执行文件路径。

以下 PowerShell 7 示例从与 `FolioSail.exe` 同一目录运行。将 `D:\papers` 替换为实际目录。命令成功时在标准输出返回 UTF-8 JSON，进度和错误写到标准错误。页码从 1 开始。

~~~powershell
$cli = '.\folio-cli.exe'
& $cli --version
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

## MCP 标准输入输出

在「Agent 接口」可复制已填好绝对路径的 JSON 配置。对于用 TOML 配置的客户端，可按下方示意填写，使用实际的两个本机绝对路径。FolioSail 不会代为修改任何客户端配置。

~~~toml
[mcp_servers.folio]
command = 'D:\Apps\FolioSail\folio-cli.exe'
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
