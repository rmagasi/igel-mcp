# Signs files with the certificate CERTUM_THUMBPRINT (SHA-256, time stamp from
# Certum) and checks each one afterwards: signature valid, signed by exactly
# that certificate, time stamp present. A file that fails a check stops the build.
# SimplySign Desktop must be logged in (Connect-SimplySign.ps1).
param(
    [Parameter(Mandatory)][string[]]$Path,
    [string]$Description = "igel-mcp",
    [string]$Url = "https://igel-mcp.com",
    [string]$TimestampUrl = "http://time.certum.pl"
)

$ErrorActionPreference = 'Stop'
if (-not $env:CERTUM_THUMBPRINT) { throw "CERTUM_THUMBPRINT is not set" }
$thumb = ($env:CERTUM_THUMBPRINT -replace '\s', '').ToUpper()

$signtool = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\*\x64\signtool.exe" -ErrorAction SilentlyContinue |
    Sort-Object { [version]$_.Directory.Parent.Name } | Select-Object -Last 1
if (-not $signtool) { throw "signtool.exe not found (Windows SDK)" }

$files = @($Path | ForEach-Object { (Resolve-Path $_).Path })
foreach ($f in $files) {
    & $signtool.FullName sign /sha1 $thumb /fd sha256 /tr $TimestampUrl /td sha256 /d $Description /du $Url $f
    if ($LASTEXITCODE -ne 0) { throw "signing failed: $f (exit $LASTEXITCODE)" }

    $sig = Get-AuthenticodeSignature $f
    if ($sig.Status -ne 'Valid') { throw "signature of $f is $($sig.Status): $($sig.StatusMessage)" }
    if ($sig.SignerCertificate.Thumbprint -ne $thumb) { throw "$f is signed by another certificate: $($sig.SignerCertificate.Thumbprint)" }
    if (-not $sig.TimeStamperCertificate) { throw "$f has no time stamp" }
    "signed and checked: $(Split-Path $f -Leaf) ($($sig.SignerCertificate.Subject))"
}
