# Windows 构建与测试

支持 Windows x64。以下命令在仓库根目录的 PowerShell 7 中执行。开发需要 Go 1.26 或兼容版本、Node.js 22.12+、Python 3.12 x64 与 uv。验收环境使用 Go 1.27.5 和 Node.js 24。桌面窗口依赖 WebView2，PDF 打印测试使用本机 Edge 或 Chrome。无需下载单独的 Playwright 浏览器。

## 安装与开发

~~~powershell
uv venv --python 3.12 .venv
uv pip sync --python .venv\Scripts\python.exe requirements.txt
uv pip check --python .venv\Scripts\python.exe
npm.cmd --prefix ui ci --no-audit --no-fund
go mod download
go mod verify
.\package.ps1
~~~

双击 `dist\FolioSail\FolioSail.exe`。首次构建需要联网安装依赖，构建脚本会先生成前端静态资源，再编译 Go 桌面程序。单独运行 `go build` 前需先执行 `npm.cmd --prefix ui run build`，否则嵌入目录不存在。可在当前终端按需设置 `UV_DEFAULT_INDEX` 和 `npm_config_registry` 选择镜像。

- `.\package.ps1 -DesktopOnly` 重建 Vue 界面、图标和 Windows 程序。
- `.\package.ps1 -EngineOnly` 重建 Python 引擎。桌面端通过标准输入输出交换 JSON。外部 Agent 使用[工程专属 MCP 服务或译文文件](agent-api.md)。
- `.\.venv\Scripts\python.exe -m pytest -q tests` 检查冲突保护、数据校验、翻译请求、超时恢复及 MCP 工具。在线请求使用模拟响应。
- `.\.venv\Scripts\python.exe tests\check-ui.py` 用本机浏览器加载已构建的界面，验证五种窗口尺寸、快捷键、文件筛选、历史搜索以及编辑和导出弹窗。文件选择和引擎调用使用合成数据。
- `.\.venv\Scripts\python.exe tests\check-release.py` 测试已打包的客户端引擎。它在临时目录生成 Markdown、DOCX、电子书、图像、扫描页和两页论文，完成真实排版与导出。不读取个人论文，也不调用在线翻译。

## 构建 Windows 发行包

要复现 v0.2.0，请下载并解压[此版本的源码](https://github.com/sinxy-sai/FolioSail/archive/refs/tags/v0.2.0.zip)，按上文安装依赖，再执行构建命令。

~~~powershell
.\package.ps1 -Release
~~~

脚本会重新生成独立的打包目录，运行 Go 静态检查、单元测试、界面测试与真实可执行文件测试，并核对版面模型的散列值和许可文件。通过后，在 `dist` 输出 `FolioSail-0.2.0-windows-x64.zip` 和对应的 `.sha256`。使用 `-Preview` 可生成独立命名的预览包。两种模式均只在本机生成文件，重复构建同一版本会替换同名产物。

## 校验下载文件

从[发布页](https://github.com/sinxy-sai/FolioSail/releases/tag/v0.2.0)下载 ZIP 与同名的 `.sha256` 文件，在下载目录用 PowerShell 执行下列命令。也可以用 `Get-FileHash` 的结果对照发布页上的校验值。

~~~powershell
$file = '.\FolioSail-0.2.0-windows-x64.zip'
$expected = (Get-Content -LiteralPath "$file.sha256" -Raw).Split(' ')[0]
if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $expected) {
    throw 'Checksum mismatch'
}
Write-Output 'SHA-256 OK'
~~~

## 发布前核对

- [ ] 在 `ui/package.json` 确认 `productName` 与 `version`。使用 `npm.cmd --prefix ui version patch --no-git-tag-version` 等命令更新版本时，同时核对锁文件。名称决定窗口标题、界面、程序名、译本页眉与元数据。更新文档里的示例名。
- [ ] 核对 Windows 程序图标、顶部像素标志和海景插画。程序图标与说明页标志位于 `assets/`，像素图形由 `ui/src/` 中的 Vue 组件绘制。
- [ ] 确认项目许可证和 [第三方依赖](../THIRD_PARTY.md) 的分发方式。核对 `licenses/index.json`，补齐缺失的声明和所需的对应源代码。确认发布版本的签名状态。
- [ ] 检查 Git 历史及提交邮箱，确认没有私有样本、译文、令牌或本机配置。检查 ZIP 中的程序、文档、运行时和依赖声明。
- [ ] 在独立 Windows 环境解压测试，核对中文路径、拖入多张图片、静态 HTML 排版、论文续译和双语导出。如需实测 Codex，使用可发送的非敏感文档并确认账号额度。
- [ ] 核对变更记录、最终版本和校验值。只选本次验证的产物，不把整个 `dist` 目录作为发行附件。
