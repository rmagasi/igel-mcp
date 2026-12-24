# Logs SimplySign Desktop in without a phone and waits until the code signing
# certificate is usable in the Windows certificate store of this user.
#
# Reads three environment variables and prints none of them:
#   CERTUM_USERNAME    the SimplySign login (mail address)
#   CERTUM_OTP_URI     the otpauth://totp/... line from the activation QR code.
#                      It is the seed of the six-digit codes. Together with the
#                      login it is as good as the private key.
#   CERTUM_THUMBPRINT  SHA-1 thumbprint of the certificate that must show up
#
# The six-digit code is computed here (RFC 6238), no outside code touches the
# seed. The login uses the start switch /autologin of SimplySign Desktop, which
# Certum does not document: if it stops working, this script fails and nothing
# is signed.

$ErrorActionPreference = 'Stop'
foreach ($n in 'CERTUM_USERNAME', 'CERTUM_OTP_URI', 'CERTUM_THUMBPRINT') {
    if (-not [Environment]::GetEnvironmentVariable($n)) { throw "$n is not set" }
}
$thumb = ($env:CERTUM_THUMBPRINT -replace '\s', '').ToUpper()
$exe = "$env:ProgramFiles\Certum\SimplySign Desktop\SimplySignDesktop.exe"
if (-not (Test-Path $exe)) { throw "SimplySign Desktop is not installed" }

function ConvertFrom-Base32([string]$text) {
    $alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'
    $bits = 0; $value = 0
    $out = [System.Collections.Generic.List[byte]]::new()
    foreach ($ch in $text.ToUpper().TrimEnd('=').ToCharArray()) {
        if ($ch -eq ' ' -or $ch -eq '-') { continue }
        $i = $alphabet.IndexOf($ch)
        if ($i -lt 0) { throw "the seed is not valid base32" }
        $value = (($value -shl 5) -bor $i) -band 0xFFFF
        $bits += 5
        if ($bits -ge 8) { $bits -= 8; $out.Add([byte](($value -shr $bits) -band 0xFF)) }
    }
    , $out.ToArray()
}

function Get-Totp([byte[]]$key, [long]$unixTime, [int]$digits, [int]$period, [string]$algorithm) {
    $counter = [BitConverter]::GetBytes([long][math]::Floor($unixTime / $period))
    if ([BitConverter]::IsLittleEndian) { [Array]::Reverse($counter) }
    $hmac = switch ($algorithm.ToUpper()) {
        'SHA1'   { [System.Security.Cryptography.HMACSHA1]::new($key) }
        'SHA256' { [System.Security.Cryptography.HMACSHA256]::new($key) }
        'SHA512' { [System.Security.Cryptography.HMACSHA512]::new($key) }
        default  { throw "unknown TOTP algorithm $algorithm" }
    }
    try { $h = $hmac.ComputeHash($counter) } finally { $hmac.Dispose() }
    $o = $h[$h.Length - 1] -band 0x0F
    $n = (([int]($h[$o] -band 0x7F)) -shl 24) -bor (([int]$h[$o + 1]) -shl 16) -bor (([int]$h[$o + 2]) -shl 8) -bor ([int]$h[$o + 3])
    ($n % [int][math]::Pow(10, $digits)).ToString().PadLeft($digits, '0')
}

# the code maker is checked against the test value of RFC 6238 before it is used
$rfcKey = ConvertFrom-Base32 'GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ'
if ((Get-Totp $rfcKey 59 8 30 'SHA1') -ne '94287082') { throw "TOTP self-check failed, not logging in" }

# otpauth://totp/<label>?secret=...&digits=6&period=30&algorithm=SHA1
$uri = $env:CERTUM_OTP_URI.Trim()
if ($uri -notmatch '^otpauth://totp/[^?]*\?(.+)$') { throw "CERTUM_OTP_URI is not an otpauth://totp/ address" }
$q = @{}
foreach ($pair in $Matches[1] -split '&') {
    $k, $v = $pair -split '=', 2
    if ($k) { $q[$k.ToLower()] = [uri]::UnescapeDataString("$v") }
}
if (-not $q['secret']) { throw "CERTUM_OTP_URI has no secret" }
$key = ConvertFrom-Base32 $q['secret']
$digits = if ($q['digits']) { [int]$q['digits'] } else { 6 }
$period = if ($q['period']) { [int]$q['period'] } else { 30 }
$algorithm = if ($q['algorithm']) { $q['algorithm'] } else { 'SHA1' }

function Find-Certificate {
    Get-ChildItem Cert:\CurrentUser\My | Where-Object { $_.Thumbprint -eq $thumb -and $_.HasPrivateKey }
}

$found = $null
foreach ($try in 1..3) {
    Get-Process SimplySignDesktop -ErrorAction SilentlyContinue | Stop-Process -Force
    # a fresh code for every try, and never one that runs out within seconds:
    # Certum does not take a rejected code again in the same time window
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    $left = $period - ($now % $period)
    if ($try -gt 1 -or $left -lt 10) { Start-Sleep -Seconds ($left + 1) }
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    $code = Get-Totp $key $now $digits $period $algorithm
    Write-Host "::add-mask::$code"
    Start-Process -FilePath $exe -ArgumentList '/autologin', $env:CERTUM_USERNAME, $code | Out-Null
    $code = $null
    foreach ($wait in 1..30) {
        Start-Sleep -Seconds 2
        $found = Find-Certificate
        if ($found) { break }
    }
    if ($found) { break }
    "login try $try of 3: the certificate did not show up within 60 seconds"
}
$key = $null
if (-not $found) {
    $seen = @(Get-ChildItem Cert:\CurrentUser\My -CodeSigningCert | ForEach-Object { $_.Thumbprint })
    throw "SimplySign login failed: certificate $thumb is not in the store. Code signing certificates seen: $($seen.Count)"
}
"logged in, certificate ready: $($found.Subject), valid until $($found.NotAfter.ToString('yyyy-MM-dd'))"
