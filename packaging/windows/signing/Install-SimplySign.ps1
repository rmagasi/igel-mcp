# Installs Certum's SimplySign Desktop on a build machine. It makes the code
# signing certificate from the SimplySign cloud usable for signtool, the
# private key stays at Certum.
# The installer is pinned: this version, this SHA-256, and a valid publisher
# signature of Asseco Data Systems (the company behind Certum). A changed file
# fails here. Download page: https://support.certum.eu/en/cert-offer-software-and-libraries/
param(
    [string]$Version = "9.4.7.95",
    [string]$Sha256 = "D6A6C633514D72840BC50FC065DAE0A43C1F9C5910677E5845DDC92C2038804B"
)

$ErrorActionPreference = 'Stop'
$url = "https://www.files.certum.eu/software/SimplySignDesktop/Windows/$Version/SimplySignDesktop-$Version-64-bit-en.msi"
$dir = if ($env:RUNNER_TEMP) { $env:RUNNER_TEMP } else { $env:TEMP }
$msi = Join-Path $dir "SimplySignDesktop-$Version-64-bit-en.msi"

$ProgressPreference = 'SilentlyContinue'
foreach ($try in 1..3) {
    try { Invoke-WebRequest -Uri $url -OutFile $msi -UseBasicParsing; break }
    catch { if ($try -eq 3) { throw }; Start-Sleep -Seconds 10 }
}

$hash = (Get-FileHash $msi -Algorithm SHA256).Hash
if ($hash -ne $Sha256.ToUpper()) {
    throw "SimplySign Desktop $Version has SHA256 $hash, expected $Sha256. Not installed."
}
$sig = Get-AuthenticodeSignature $msi
if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'O=Asseco Data Systems') {
    throw "SimplySign Desktop installer signature: $($sig.Status) $($sig.SignerCertificate.Subject)"
}
"SimplySign Desktop $Version checked (SHA256, signed by $($sig.SignerCertificate.Subject))"

$log = Join-Path $dir "simplysign-install.log"
$p = Start-Process msiexec.exe -ArgumentList "/i", "`"$msi`"", "/qn", "/norestart", "/l*v", "`"$log`"" -Wait -PassThru
if ($p.ExitCode -notin 0, 3010) { throw "SimplySign Desktop install failed (exit $($p.ExitCode)), log: $log" }

$exe = "$env:ProgramFiles\Certum\SimplySign Desktop\SimplySignDesktop.exe"
if (-not (Test-Path $exe)) { throw "SimplySignDesktop.exe not found at $exe after the install" }
"installed $exe"
