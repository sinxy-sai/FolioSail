[CmdletBinding()]
param(
    [switch]$EngineOnly,
    [switch]$DesktopOnly,
    [switch]$Preview,
    [switch]$Release
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$archive = $Preview -or $Release
if (($EngineOnly -and $DesktopOnly) -or ($archive -and ($DesktopOnly -or $EngineOnly)) -or ($Preview -and $Release)) {
    throw 'Choose at most one build mode.'
}
if ([Environment]::OSVersion.Platform -ne 'Win32NT' -or ![Environment]::Is64BitOperatingSystem) {
    throw 'This build targets Windows x64.'
}

$product = Get-Content -LiteralPath 'ui\package.json' -Raw -Encoding UTF8 | ConvertFrom-Json
$name = $product.productName
if ($name -notmatch '^[\p{L}\p{N}][\p{L}\p{N} _-]{0,47}$' -or $name.EndsWith(' ')) {
    throw 'Invalid productName in ui/package.json.'
}
$env:PYTHONUTF8 = '1'
$env:PYINSTALLER_CONFIG_DIR = Join-Path $PWD '.cache\pyinstaller'
if (!$env:GOCACHE) { $env:GOCACHE = Join-Path $PWD '.cache\go-build' }
$env:GOWORK = 'off'
$python = Join-Path $PWD '.venv\Scripts\python.exe'
# PyInstaller recreates its own onedir folder. An archive never reads dist/<app>
# or changes an installed copy of the desktop client.
$stage = Join-Path $PWD 'build\stage\foliosail-engine'
$outputDir = if ($archive) { $stage } else { Join-Path $PWD "dist\$name" }
New-Item -ItemType Directory -Force -Path 'dist', 'build' | Out-Null

if (!$DesktopOnly) {
    if (!(Test-Path -LiteralPath $python)) { throw 'Install requirements.txt in .venv first.' }
    $options = @(
        '--noconfirm', '--onedir', '--console', '--noupx', '--log-level', 'WARN',
        '--distpath', 'build\stage', '--workpath', 'build\freeze', '--specpath', 'build',
        '--add-data', "$PSScriptRoot\ui\package.json:.",
        '--icon', "$PSScriptRoot\assets\foliosail.ico",
        '--hidden-import', 'pymupdf.layout', '--collect-data', 'pymupdf.layout',
        '--collect-data', 'latex2mathml', '--collect-data', 'mammoth',
        '--collect-binaries', 'onnxruntime',
        '--exclude-module', 'pytest', '--exclude-module', 'pymupdf4llm',
        '--exclude-module', 'tkinter', '--name', 'foliosail-engine', 'engine\bridge.py'
    )
    & $python -m PyInstaller @options
    if ($LASTEXITCODE) { throw 'Could not package the local engine.' }
    if (!$archive) {
        New-Item -ItemType Directory -Force -Path $outputDir | Out-Null
        Copy-Item -LiteralPath "$stage\foliosail-engine.exe", "$stage\_internal" -Destination $outputDir -Recurse -Force
    }
}
if (!$EngineOnly) {
    New-Item -ItemType Directory -Force -Path $outputDir | Out-Null
    npm.cmd --prefix ui run build
    if ($LASTEXITCODE) { throw 'Frontend build failed.' }
    go run -mod=readonly -buildvcs=false ./cmd/icon
    if ($LASTEXITCODE) { throw 'Icon generation failed.' }
    go build -mod=readonly -buildvcs=false -trimpath -tags 'desktop,production' -ldflags '-H windowsgui -s -w' -o "$outputDir\$name.exe" .
    if ($LASTEXITCODE) { throw 'Desktop build failed.' }
}
Copy-Item -LiteralPath 'README.md', 'LICENSE', 'CHANGELOG.md', 'THIRD_PARTY.md' -Destination $outputDir -Force
New-Item -ItemType Directory -Force -Path "$outputDir\docs", "$outputDir\assets" | Out-Null
Copy-Item -LiteralPath 'assets\foliosail.svg', 'assets\home.png' -Destination "$outputDir\assets" -Force
Copy-Item -LiteralPath 'docs\agent-api.md', 'docs\building.md' -Destination "$outputDir\docs" -Force
if ($archive) {
    go vet -mod=readonly -tags 'desktop,production' ./...
    if ($LASTEXITCODE) { throw 'Go vet failed.' }
    & $python -m pytest -q tests
    if ($LASTEXITCODE) { throw 'Unit tests failed.' }
    & $python tests\check-ui.py
    if ($LASTEXITCODE) { throw 'Desktop interface checks failed.' }
    & $python tests\check-release.py --dir $stage
    if ($LASTEXITCODE) { throw 'Packaged application tests failed.' }
    $bundleOptions = @()
    if ($Release) { $bundleOptions += '--release' }
    & $python scripts\bundle.py @bundleOptions
    if ($LASTEXITCODE) { throw 'Archive verification failed.' }
}
Get-ChildItem -LiteralPath $outputDir -File | Select-Object Name, Length
