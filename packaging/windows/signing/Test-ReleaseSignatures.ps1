# Last check before the files of a signed build are tested and published:
# every file that ships must carry a valid signature of the certificate
# CERTUM_THUMBPRINT with a time stamp. Checked are the two exes, the same two
# inside the ZIP, the MSI, setup.exe and the engine inside setup.exe.
# Needs no login, runs after SimplySign Desktop was ended.
param([string]$Dist = "dist")

$ErrorActionPreference = 'Stop'
if (-not $env:CERTUM_THUMBPRINT) { throw "CERTUM_THUMBPRINT is not set" }
$thumb = ($env:CERTUM_THUMBPRINT -replace '\s', '').ToUpper()
$Dist = (Resolve-Path $Dist).Path

function Check([string]$file, [string]$what) {
    $sig = Get-AuthenticodeSignature $file
    if ($sig.Status -ne 'Valid') { throw "${what}: signature is $($sig.Status) ($($sig.StatusMessage))" }
    if ($sig.SignerCertificate.Thumbprint -ne $thumb) { throw "${what}: signed by another certificate $($sig.SignerCertificate.Thumbprint)" }
    if (-not $sig.TimeStamperCertificate) { throw "${what}: no time stamp" }
    "ok  $what"
}
function One([string]$pattern) {
    $f = @(Get-ChildItem (Join-Path $Dist $pattern))
    if ($f.Count -ne 1) { throw "expected one file $pattern in $Dist, found $($f.Count)" }
    $f[0].FullName
}

Check (Join-Path $Dist "igel-mcp\igel-mcp.exe") "igel-mcp.exe"
Check (Join-Path $Dist "igel-mcp\igel-mcp-configure.exe") "igel-mcp-configure.exe"
$msi = One "*-x64.msi"
$setup = One "*-setup.exe"
$zip = One "*-windows-x64.zip"
Check $msi (Split-Path $msi -Leaf)
Check $setup (Split-Path $setup -Leaf)

$tmp = Join-Path ([IO.Path]::GetTempPath()) ("sigcheck-" + [Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force $tmp | Out-Null
try {
    Expand-Archive -Path $zip -DestinationPath "$tmp\zip"
    Check "$tmp\zip\igel-mcp\igel-mcp.exe" "igel-mcp.exe in the ZIP"
    Check "$tmp\zip\igel-mcp\igel-mcp-configure.exe" "igel-mcp-configure.exe in the ZIP"

    $env:PATH = "$env:USERPROFILE\.dotnet\tools;$env:PATH"
    & wix burn detach $setup -engine "$tmp\engine.exe" 2>&1 | ForEach-Object { "$_" }
    if ($LASTEXITCODE -ne 0) { throw "could not take the engine out of setup.exe (exit $LASTEXITCODE)" }
    Check "$tmp\engine.exe" "the engine inside setup.exe"
}
finally { Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue }
"all signatures are valid: $thumb"
