# Build igel-mcp-<version>-x64.msi and igel-mcp-<version>-setup.exe from the
# PyInstaller folder that build.ps1 made (dist\igel-mcp). Needs the .NET SDK
# (dotnet) for the WiX tool, installs WiX itself when missing.
# Runs in GitHub Actions (.github/workflows/windows-package.yml) and in the lab.
#
# WiX Toolset is under the Open Source Maintenance Fee EULA: free for projects
# that make no money, see https://opensourcemaintenancefee.org/
# -MsiOnly -OutDir <folder>: just the MSI, for the upgrade test (a second build
# with a higher -BuildNumber).
# -MsiVersion: an explicit MSI version, the upgrade test needs one that is
# higher in the first three fields (Windows Installer ignores the fourth).
# -Sign: sign the MSI, the engine inside setup.exe and setup.exe with the
# certificate CERTUM_THUMBPRINT (signing\Sign-Files.ps1, SimplySign Desktop must
# be logged in). The two exes must be signed before, the MSI packs them as they are.
param([int]$BuildNumber = 0, [string]$WixVersion = "7.0.0", [switch]$MsiOnly, [string]$OutDir = "dist",
      [string]$MsiVersion = "", [switch]$Sign)

$ErrorActionPreference = 'Stop'
$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $repo
$app = Join-Path $repo "dist\igel-mcp"
if (-not (Test-Path "$app\igel-mcp.exe")) { throw "dist\igel-mcp\igel-mcp.exe missing, run build.ps1 first" }
if (-not (Test-Path "$app\igel-mcp-configure.exe")) { throw "dist\igel-mcp\igel-mcp-configure.exe missing" }
$signFiles = Join-Path $PSScriptRoot "signing\Sign-Files.ps1"
if ($Sign) {
    foreach ($f in "$app\igel-mcp.exe", "$app\igel-mcp-configure.exe") {
        if ((Get-AuthenticodeSignature $f).Status -ne 'Valid') { throw "$f is not signed, sign it before the installers are built" }
    }
}

function Run($what, [scriptblock]$cmd) {
    & $cmd 2>&1 | ForEach-Object { "$_" }
    if ($LASTEXITCODE -ne 0) { throw "$what failed (exit $LASTEXITCODE)" }
}

# versions: 0.1.0.dev0 -> MSI 0.1.0.<build>, file names keep the Python version
$pyVersion = (& "$app\igel-mcp.exe" --version).Trim()
if ($pyVersion -notmatch '^(\d+)\.(\d+)\.(\d+)') { throw "unexpected version '$pyVersion'" }
$msiVersion = if ($MsiVersion) { $MsiVersion } else { "$($Matches[1]).$($Matches[2]).$($Matches[3]).$BuildNumber" }
"igel-mcp $pyVersion, MSI version $msiVersion"

# WiX
$env:PATH = "$env:USERPROFILE\.dotnet\tools;$env:PATH"
$have = if (Get-Command wix -ErrorAction SilentlyContinue) { (& wix --version 2>$null) } else { $null }
if (-not $have -or -not $have.StartsWith($WixVersion)) {
    if ($have) { dotnet tool uninstall --global wix | Out-Null }
    Run "install WiX" { dotnet tool install --global wix --version $WixVersion }
}
# igel-mcp makes no money, so no fee is due under the OSMF terms (fee only above
# US$10,000 annual revenue). The extension cache needs the EULA accepted too.
Run "accept the WiX EULA" { wix eula accept wix7 }
foreach ($ext in "WixToolset.UI.wixext", "WixToolset.BootstrapperApplications.wixext", "WixToolset.Util.wixext") {
    Run "WiX extension $ext" { wix extension add --global "$ext/$WixVersion" }
}

$brand = Join-Path $repo "assets\brand"
$work = Join-Path $repo "build\installer"
New-Item -ItemType Directory -Force $work | Out-Null

# license page of the MSI dialog (its "I accept" box is required to go on):
# the own-risk notice first, then LICENSE, as plain RTF
function RtfText([string]$t) {
    $t = $t -replace '\\', '\\' -replace '\{', '\{' -replace '\}', '\}'
    ($t -split "`r?`n") -join "\par`r`n"
}
$risk = "USE AT YOUR OWN RISK`n`nigel-mcp is a personal open-source project, not a product of IGEL Technology, Anthropic, OpenAI, Microsoft or Google, and none of them support it. It is provided `"as is`", without warranty of any kind, and the author is not liable for any damage, data loss, outage or cost that comes from using it (Apache License 2.0, sections 7 and 8, below).`n`nigel-mcp only reads, but the AI app you connect sends what it reads from your UMS to that app's provider. Try it in a lab first and follow your organisation's rules.`n`nFor a UMS database on SQL Server the setup wizard offers to download Microsoft ODBC Driver 18 for SQL Server from Microsoft, under Microsoft's license terms.`n"
# The LICENSE file centres its title with spaces and indents every paragraph. In the small setup window
# with a proportional font that looks broken, so the lines are shown from the left. Only the leading
# blanks of the display copy go, the wording and the LICENSE file itself stay untouched.
$license = ((Get-Content LICENSE) | ForEach-Object { $_.TrimStart() }) -join "`r`n"
$body = "{\b " + (RtfText $risk) + "}\par`r`n" + (RtfText $license)
$rtf = "{\rtf1\ansi\deff0{\fonttbl{\f0 Segoe UI;}}\fs17`r`n$body`r`n}"
Set-Content -Path "$work\license.rtf" -Value $rtf -Encoding ascii

# ODBC Driver 18: not part of setup, the wizard downloads it. The build checks
# that the pinned file is still what Microsoft serves, so a changed file fails
# here and not on a user's PC.
$odbc = Get-Content "$repo\src\igel_mcp\odbc-driver.json" -Raw | ConvertFrom-Json
$odbcMsi = "$work\msodbcsql18.msi"
if (-not (Test-Path $odbcMsi) -or (Get-FileHash $odbcMsi -Algorithm SHA256).Hash -ne $odbc.sha256) {
    Invoke-WebRequest -Uri $odbc.url -OutFile $odbcMsi -UseBasicParsing
}
$hash = (Get-FileHash $odbcMsi -Algorithm SHA256).Hash
if ($hash -ne $odbc.sha256) { throw "ODBC driver download has SHA256 $hash, expected $($odbc.sha256): Microsoft changed the file, update odbc-driver.json" }
$sig = Get-AuthenticodeSignature $odbcMsi
if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'O=Microsoft Corporation') {
    throw "ODBC driver signature: $($sig.Status) $($sig.SignerCertificate.Subject)"
}
"ODBC Driver $($odbc.version) checked (SHA256, signed by Microsoft)"

$out = Join-Path $repo $OutDir
New-Item -ItemType Directory -Force $out | Out-Null
$msi = Join-Path $out "igel-mcp-$pyVersion-x64.msi"
$setup = Join-Path $out "igel-mcp-$pyVersion-setup.exe"
Run "MSI" {
    wix build -arch x64 -acceptEula wix7 -ext WixToolset.UI.wixext -ext WixToolset.Util.wixext `
        -d "Version=$msiVersion" -d "BrandDir=$brand" -d "AppDir=$app" -d "LicenseRtf=$work\license.rtf" `
        -intermediatefolder "$work\msi-$BuildNumber" -o $msi "$PSScriptRoot\installer\igel-mcp.wxs"
}
if ($Sign) { & $signFiles -Path $msi -Description "igel-mcp" }
if ($MsiOnly) { Remove-Item "$out\*.wixpdb" -ErrorAction SilentlyContinue; "built $msi"; return }
Run "setup.exe" {
    wix build -arch x64 -acceptEula wix7 -ext WixToolset.BootstrapperApplications.wixext `
        -d "Version=$msiVersion" -d "BrandDir=$brand" -d "Msi=$msi" -d "LicenseRtf=$work\license.rtf" -d "ThemeFile=$PSScriptRoot\installer\theme.xml" `
        -intermediatefolder "$work\bundle" -o $setup "$PSScriptRoot\installer\bundle.wxs"
}
if ($Sign) {
    # order per the WiX documentation (https://docs.firegiant.com/wix/tools/signing/):
    # take the engine out of the bundle, sign it, put it back, then sign the bundle
    $engine = "$work\bundle\engine.exe"
    $signed = "$work\bundle\setup-signed.exe"
    Remove-Item $engine, $signed -ErrorAction SilentlyContinue
    Run "take the engine out of setup.exe" { wix burn detach $setup -engine $engine }
    & $signFiles -Path $engine -Description "igel-mcp setup"
    Run "put the signed engine back" { wix burn reattach $setup -engine $engine -o $signed }
    Move-Item -Force $signed $setup
    & $signFiles -Path $setup -Description "igel-mcp setup"
}
Remove-Item "$out\*.wixpdb" -ErrorAction SilentlyContinue
if (Test-Path "$out\msodbcsql18.msi") { throw "msodbcsql18.msi must never be shipped" }
"built $msi and $setup"
