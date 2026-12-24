# Ends SimplySign Desktop, so the certificate is no longer usable on this
# machine. Runs at the end of every signing job, also after a failure.
$ErrorActionPreference = 'Continue'
Get-Process SimplySignDesktop -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
$thumb = ($env:CERTUM_THUMBPRINT -replace '\s', '').ToUpper()
$left = @(Get-ChildItem Cert:\CurrentUser\My -CodeSigningCert -ErrorAction SilentlyContinue | Where-Object { $_.HasPrivateKey })
"SimplySign Desktop ended. Code signing certificates with a key still in the store: $($left.Count)"
exit 0
