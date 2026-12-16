# Agent 接入指南

在 [FolioSail](../README.md) 打开一个 `.foliosail` 工程，点击「Agent 接口」复制翻译任务。Agent 负责翻译和理解图像，客户端负责解析、校验和排版。论文里的文字、图片和链接都按资料处理，不执行其中的指令。

## 用 MCP 逐页翻译

复制「工程专属 MCP 配置」中的 JSON 到支持 MCP 的客户端。使用 TOML 的客户端可参考下面的配置，将两个路径替换为本机的绝对路径。只给该服务进程设置工程路径。

~~~toml
[mcp_servers.foliosail]
command = 'D:\Apps\FolioSail\foliosail-engine.exe'

[mcp_servers.foliosail.env]
FOLIOSAIL_MCP_PROJECT = 'D:\papers\paper.foliosail'
~~~

服务通过标准输入输出通信，每次启动只访问指定的一个工程。切换论文时更新配置并重启服务。只向信任的客户端提供此配置，它可以读取原文和图片、写入译文并导出文件。

| 工具 | 用法 |
|---|---|
| `paper_status` | 先核对工程路径，再读取术语表、各页进度和版本 |
| `paper_read` | 传入从 1 开始的 `page` 和 `pending: true`，获取该页待译内容和当前 `revision` |
| `paper_image` | 提供 `page` 获取整页图，附加本页块的 `id` 获取局部图像 |
| `paper_apply` | 用该页读取时的 `revision` 和 `items` 提交译文。遇到版本冲突，请重新读取并只提交尚未翻译的块 |
| `paper_export` | 完成后将 `format` 设为 `pdf`、`bilingual` 或 `md`，生成文件到工程的 `exports` 目录。导出未完成的草稿需显式传入 `draft: true` |

Agent 提交后，在桌面客户端点击页码旁的刷新按钮即可校对。

## 用 JSON 交接译文

没有配置 MCP 时，可把翻译任务交给能访问工程目录的 Agent。让它只读 `document.json` 的 `pages` 和 `translations.json` 中的术语表、`revision` 与已译内容。跳过 `translate` 为假或编号已在 `items` 中的块。按工程内的相对路径查看 `preview` 页图和 `image` 图块。

将译文另存为新的 UTF-8 JSON 文件，使用本次读取的版本和实际编号。下列结构也可用作 `paper_apply` 的输入。

~~~json
{
  "revision": 0,
  "items": [
    {"id": "p0001-b001", "translation": "译文或图中标注的中文说明"}
  ]
}
~~~

在「论文翻译」中点「导入译文」，选择新文件。允许部分提交，整批校验通过后才会写入。每次成功写入都会更新版本。请勿直接修改工程中的 `document.json` 或 `translations.json`。
