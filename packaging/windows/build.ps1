# Build the Windows package: dist\igel-mcp\igel-mcp.exe and
# dist\igel-mcp-<version>-windows-x64.zip. Needs uv (https://docs.astral.sh/uv/).
# Runs in GitHub Actions (.github/workflows/windows-package.yml) and in the lab.
# Every package comes from uv.lock, also PyInstaller: the exe that ships is
# built from the versions the tests ran with.
# -ZipOnly: only make the ZIP again from dist\igel-mcp, after its exes were signed.
param([string]$Python = "3.12", [switch]$ZipOnly)

$ErrorActionPreference = 'Continue'   # uv writes progress to stderr, Windows PowerShell 5 would stop on it
$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $repo
if ($ZipOnly) {
    $version = (& "dist\igel-mcp\igel-mcp.exe" --version).Trim()
    if ($LASTEXITCODE -ne 0 -or -not $version) { throw "dist\igel-mcp\igel-mcp.exe does not start" }
    $zip = "dist\igel-mcp-$version-windows-x64.zip"
    Compress-Archive -Path dist\igel-mcp -DestinationPath $zip -Force
    "built $zip again"
    return
}
$env:UV_LINK_MODE = 'copy'
$env:UV_PROJECT_ENVIRONMENT = 'build\venv'
Remove-Item -Recurse -Force build, dist -ErrorAction SilentlyContinue

function Step($what, [scriptblock]$cmd) {
    & $cmd 2>&1 | ForEach-Object { "$_" }
    if ($LASTEXITCODE -ne 0) { throw "$what failed (exit $LASTEXITCODE)" }
}

# --locked: fail when uv.lock does not match pyproject.toml, never resolve anew.
# --no-editable: the package data is in site-packages for PyInstaller.
Step "install" { uv sync --locked --python $Python --no-editable --extra mssql --extra derby --extra windows --extra web --extra build }
$py = "build\venv\Scripts\python.exe"
Step "pyinstaller" { & $py -m PyInstaller packaging\windows\igel-mcp.spec --noconfirm --distpath dist --workpath build\pyi }

$exe = "dist\igel-mcp\igel-mcp.exe"
$version = (& $exe --version).Trim()
if ($LASTEXITCODE -ne 0 -or -not $version) { throw "the built exe does not start" }

# licenses of everything inside the package
$notices = "dist\igel-mcp\THIRD-PARTY-NOTICES.txt"
Step "third-party notices" {
    & $py -m piplicenses --format=plain-vertical --with-license-file --no-license-path --with-notice-file `
        --with-urls --ignore-packages igel-mcp pip-licenses prettytable wcwidth --output-file "build\pip-licenses.txt"
}
$head = Get-Content packaging\THIRD-PARTY-HEADER.txt -Raw
Set-Content -Path $notices -Value ($head + "`r`n" + (Get-Content "build\pip-licenses.txt" -Raw)) -Encoding utf8
if ((Get-Item $notices).Length -lt 20000) { throw "THIRD-PARTY-NOTICES.txt looks incomplete" }

Copy-Item LICENSE, NOTICE, README.md dist\igel-mcp\
# the license of the WiX parts in setup.exe and the MSI, named in THIRD-PARTY-NOTICES.txt
Copy-Item packaging\windows\installer\LICENSE-WiX.txt dist\igel-mcp\WIX-LICENSE.txt
# the README links to these pages and pictures
New-Item -ItemType Directory -Force -Path dist\igel-mcp\docs\img | Out-Null
Copy-Item docs\*.md dist\igel-mcp\docs\
Copy-Item docs\img\* dist\igel-mcp\docs\img\
$zip = "dist\igel-mcp-$version-windows-x64.zip"
Compress-Archive -Path dist\igel-mcp -DestinationPath $zip -Force
"built $exe ($version) and $zip"
