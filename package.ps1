param([switch]$EngineOnly, [switch]$DesktopOnly)
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
$env:PYTHONUTF8 = "1"
$env:PYINSTALLER_CONFIG_DIR = Join-Path $PWD ".cache\pyinstaller"
$env:GOCACHE = Join-Path $PWD ".cache\go-build"
$env:GOWORK = "off"
$env:GOFLAGS = "-buildvcs=false"
if ($EngineOnly -and $DesktopOnly) { throw 'Choose either -EngineOnly or -DesktopOnly.' }
$localGo = Get-ChildItem -Path "$env:USERPROFILE\go\pkg\mod\golang.org\toolchain@v0.0.1-go1.2*.windows-amd64\bin\go.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | Select-Object -First 1
if ($localGo -and $localGo.FullName -match 'go(1\.2[67]\.\d+)\.windows') { $env:GOTOOLCHAIN = "go$($Matches[1])" }
$release = Join-Path $PWD 'dist\Folio'
New-Item -ItemType Directory -Force -Path $release, 'build' | Out-Null
if (!$DesktopOnly) {
    & .\.venv\Scripts\python.exe -m PyInstaller --noconfirm --onedir --console --noupx --log-level WARN --distpath build\stage --workpath build\freeze --specpath build --hidden-import pymupdf.layout --collect-data pymupdf.layout --collect-data latex2mathml --collect-data mammoth --collect-binaries onnxruntime --exclude-module pytest --exclude-module pymupdf4llm --exclude-module tkinter engine\folio-cli.py
    if ($LASTEXITCODE) {throw 'Could not package the local engine.'}
    Copy-Item -LiteralPath 'build\stage\folio-cli\folio-cli.exe' -Destination $release -Force
    Copy-Item -LiteralPath 'build\stage\folio-cli\_internal' -Destination $release -Recurse -Force
}
if (!$EngineOnly) {
    npm.cmd --prefix ui run build
    if ($LASTEXITCODE) {throw 'Frontend failed.'}
    go run ./cmd/icon
    if ($LASTEXITCODE) {throw 'Icon generation failed.'}
    go build -trimpath -tags "desktop,production" -ldflags "-H windowsgui -s -w" -o "$release\Folio.exe" .
    if ($LASTEXITCODE) {throw 'Desktop build failed.'}
}
if (Test-Path -LiteralPath 'README.md') {Copy-Item -LiteralPath 'README.md' -Destination $release -Force}
Get-ChildItem -LiteralPath $release -File | Select-Object Name,Length
