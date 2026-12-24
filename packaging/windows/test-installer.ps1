# Install tests for the MSI and setup.exe on a throwaway Windows machine
# (GitHub Actions runner). Changes the machine: installs, upgrades and removes
# igel-mcp, removes ODBC Driver 18 and installs it again with igel-mcp odbc install. Never run it on a PC
# you care about.
param([Parameter(Mandatory)][string]$Msi, [Parameter(Mandatory)][string]$Setup,
      [Parameter(Mandatory)][string]$NewerMsi, [string]$ReleasedMsi = "")

$ErrorActionPreference = 'Stop'
$upgradeCode = '{6ECE5E6D-F895-4301-899A-C2D98174B4D9}'
$logs = Join-Path $PSScriptRoot "..\..\dist\install-logs"
New-Item -ItemType Directory -Force $logs | Out-Null
$failed = 0

# a program that hangs must fail the test, not the whole job: stop after $sec seconds
function Exec([string]$file, [string[]]$arguments, [int]$sec = 300) {
    "  run: $(Split-Path $file -Leaf) $($arguments -join ' ')"
    $o = Join-Path $logs ("exec-" + [guid]::NewGuid().ToString('N').Substring(0, 8))
    $p = Start-Process $file -ArgumentList $arguments -PassThru -NoNewWindow -RedirectStandardOutput "$o.out" -RedirectStandardError "$o.err"
    if (-not $p.WaitForExit($sec * 1000)) {
        "  TIMEOUT after $sec s, killing $($p.Id)"
        Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
        return @{ Code = -1; Out = "timeout" }
    }
    $text = (Get-Content "$o.out", "$o.err" -Raw -ErrorAction SilentlyContinue) -join "`n"
    return @{ Code = $p.ExitCode; Out = $text }
}

function Check($what, [bool]$ok) {
    if ($ok) { "PASS $what" } else { "FAIL $what"; $script:failed++ }
}
function Msiexec([string[]]$arguments, [string]$log) {
    $p = Start-Process msiexec.exe -ArgumentList ($arguments + @('/qn', '/norestart', '/l*v', "`"$logs\$log`"")) -Wait -PassThru
    return $p.ExitCode
}
function Installed {
    Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*' -ErrorAction SilentlyContinue |
        Where-Object { $_.DisplayName -eq 'igel-mcp' -and $_.WindowsInstaller -eq 1 }
}
function MachinePath { [Environment]::GetEnvironmentVariable('PATH', 'Machine') }
function Odbc18 { Test-Path 'HKLM:\SOFTWARE\ODBC\ODBCINST.INI\ODBC Driver 18 for SQL Server' }
$shortcut = Join-Path $env:ProgramData 'Microsoft\Windows\Start Menu\Programs\Configure igel-mcp.lnk'

# 1. silent MSI install into a chosen folder
$dir = 'C:\igel-test\custom folder'
Check "MSI install exit code" ((Msiexec @('/i', "`"$Msi`"", "INSTALLFOLDER=`"$dir`"") 'msi-install.log') -eq 0)
Check "exe in the chosen folder" (Test-Path "$dir\igel-mcp.exe")
Check "wizard exe installed" (Test-Path "$dir\igel-mcp-configure.exe")
Check "exe runs" ((& "$dir\igel-mcp.exe" --version) -match '^\d+\.\d+\.\d+')
Check "folder on the system PATH" ((MachinePath) -like "*$dir*")
Check "Start menu shortcut" (Test-Path $shortcut)
$open = (Get-ItemProperty 'HKLM:\Software\Classes\igelmcp.clientfile\shell\open\command' -ErrorAction SilentlyContinue).'(default)'
Check "client files open with the wizard" ($open -like "*$dir\igel-mcp-configure.exe*%1*")
Check ".igelmcp is registered" ((Get-ItemProperty 'HKLM:\Software\Classes\.igelmcp' -ErrorAction SilentlyContinue).'(default)' -eq 'igelmcp.clientfile')
Check "one entry in Programs and Features" (@(Installed).Count -eq 1)

# what an uninstall has to take away, and an upgrade has to leave alone: the firewall rule of server
# mode and the igel entry in an AI app of this user (next to an entry that is not ours)
$rule = 'igel-mcp server mode'
function RuleThere { (netsh advfirewall firewall show rule "name=$rule" | Out-String) -match 'Rule Name' }
netsh advfirewall firewall add rule "name=$rule" dir=in action=allow protocol=TCP localport=8765 remoteip=127.0.0.1 | Out-Null
$claude = Join-Path $env:APPDATA 'Claude\claude_desktop_config.json'
New-Item -ItemType Directory -Force -Path (Split-Path $claude) | Out-Null
@{ mcpServers = @{ igel = @{ command = "$dir\igel-mcp.exe"; args = @('--env-file', 'x') }; other = @{ command = 'other.exe' } } } |
    ConvertTo-Json -Depth 5 | Set-Content -Path $claude -Encoding utf8
function ClaudeServers { (Get-Content $claude -Raw | ConvertFrom-Json).mcpServers.PSObject.Properties.Name }
Check "test firewall rule and AI app entry are in place" ((RuleThere) -and ((ClaudeServers) -contains 'igel'))

# 2. upgrade to a newer build replaces it in place
Check "upgrade exit code" ((Msiexec @('/i', "`"$NewerMsi`"", "INSTALLFOLDER=`"$dir`"") 'msi-upgrade.log') -eq 0)
$entries = @(Installed)
Check "still one entry after the upgrade" ($entries.Count -eq 1)
Check "the newer version is installed" ($entries.Count -eq 1 -and ([version]$entries[0].DisplayVersion).Major -eq 99)
Check "exe still runs" ((& "$dir\igel-mcp.exe" --version) -match '^\d+\.\d+\.\d+')
Check "the upgrade left the firewall rule and the AI app entry alone" ((RuleThere) -and ((ClaudeServers) -contains 'igel'))

# 3. the older build does not downgrade
Check "downgrade refused" ((Msiexec @('/i', "`"$Msi`"") 'msi-downgrade.log') -ne 0)

# 4. uninstall removes files, PATH entry and shortcut
$entries = @(Installed)
Check "the newer version is still installed" ($entries.Count -eq 1 -and ([version]$entries[0].DisplayVersion).Major -eq 99)
foreach ($e in $entries) {
    Check "uninstall exit code" ((Msiexec @('/x', $e.PSChildName) 'msi-uninstall.log') -eq 0)
}
Check "files gone" (-not (Test-Path "$dir\igel-mcp.exe"))
Check "PATH entry gone" (-not ((MachinePath) -like "*$dir*"))
Check "shortcut gone" (-not (Test-Path $shortcut))
Check "client file type gone" (-not (Test-Path 'HKLM:\Software\Classes\igelmcp.clientfile') -and -not (Test-Path 'HKLM:\Software\Classes\.igelmcp'))
Check "firewall rule of server mode gone" (-not (RuleThere))
Check "igel entry gone from the AI app, the other entry kept" (-not ((ClaudeServers) -contains 'igel') -and ((ClaudeServers) -contains 'other'))
Check "no entry left" (@(Installed).Count -eq 0)

# 5. setup.exe on a machine without ODBC Driver 18: installs igel-mcp only
Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*' -ErrorAction SilentlyContinue |
    Where-Object { $_.DisplayName -like 'Microsoft ODBC Driver 18 for SQL Server*' } |
    ForEach-Object { "removing $($_.DisplayName) $($_.DisplayVersion)"; Msiexec @('/x', $_.PSChildName) 'odbc-remove.log' | Out-Null }
Check "ODBC Driver 18 absent before setup" (-not (Odbc18))
$dir2 = 'C:\igel-test\bundle'
"5. setup.exe without the driver"
$r = Exec $Setup @('/quiet', '/norestart', '/log', "`"$logs\setup-install.log`"", "InstallFolder=`"$dir2`"") 600
Check "setup.exe exit code ($($r.Code))" ($r.Code -eq 0)
Check "no restart needed (exit code not 3010)" ($r.Code -ne 3010)
Check "igel-mcp in the folder given to setup" (Test-Path "$dir2\igel-mcp.exe")
Check "setup.exe leaves the ODBC driver alone" (-not (Odbc18))
# a signed build: the installed exe carries the signature, and so does the copy of setup that
# Windows keeps in the Package Cache for repair and uninstall. That copy is the engine of setup.exe,
# which is signed on its own in the build.
if ($env:SIGN -eq 'true') {
    $thumb = ($env:CERTUM_THUMBPRINT -replace '\s', '').ToUpper()
    $sig = Get-AuthenticodeSignature "$dir2\igel-mcp.exe"
    Check "installed igel-mcp.exe is signed ($($sig.Status))" ($sig.Status -eq 'Valid' -and $sig.SignerCertificate.Thumbprint -eq $thumb)
    $kept = @(Get-ChildItem "$env:ProgramData\Package Cache\*\$(Split-Path $Setup -Leaf)" -ErrorAction SilentlyContinue)
    Check "setup kept one copy of itself in the Package Cache ($($kept.Count))" ($kept.Count -eq 1)
    if ($kept.Count -ge 1) {
        $sig = Get-AuthenticodeSignature $kept[0].FullName
        Check "the kept copy of setup (its engine) is signed ($($sig.Status))" ($sig.Status -eq 'Valid' -and $sig.SignerCertificate.Thumbprint -eq $thumb)
    }
}
$r = Exec "$dir2\igel-mcp.exe" @('odbc', 'status') 60
Check "igel-mcp odbc status reports it missing ($($r.Code))" ($r.Code -eq 1)

# 6. the driver on demand, as the wizard does it: download from Microsoft, check, install
"6. igel-mcp odbc install"
$r = Exec "$dir2\igel-mcp.exe" @('odbc', 'install') 600
"odbc install: $($r.Out.Trim())"
Check "igel-mcp odbc install exit code ($($r.Code))" ($r.Code -eq 0)
Check "ODBC Driver 18 installed on demand" (Odbc18)
# igel-mcp finds the driver: a check against a closed port fails on the
# connection, not with "install Microsoft ODBC Driver 18"
$envFile = "$logs\odbc-check.env"
Set-Content $envFile "IGEL_MCP_DB_TYPE=mssql`nIGEL_MCP_DB_HOST=127.0.0.1`nIGEL_MCP_DB_PORT=1`nIGEL_MCP_DB_NAME=umsdb`nIGEL_MCP_DB_USER=x`nIGEL_MCP_DB_PASSWORD=x`nIGEL_MCP_SECRET_STORE=none" -Encoding ascii
$r = Exec "$dir2\igel-mcp.exe" @('--env-file', "`"$envFile`"", '--check') 120
"check output: $($r.Out.Trim())"
Check "igel-mcp finds the ODBC driver" ($r.Out -notmatch 'ODBC driver .* is not installed|IM002|timeout')

# 7. setup.exe uninstall: igel-mcp gone, the driver stays
"7. setup.exe uninstall"
$r = Exec $Setup @('/uninstall', '/quiet', '/norestart', '/log', "`"$logs\setup-uninstall.log`"") 600
Check "setup.exe uninstall exit code ($($r.Code))" ($r.Code -eq 0)
Check "igel-mcp removed" (-not (Test-Path "$dir2\igel-mcp.exe"))
Check "ODBC Driver 18 stays" (Odbc18)

# 8. upgrade while igel-mcp.exe is running, as an AI app keeps it running (issue #2). It has no window,
#    so with the policy DisableAutomaticApplicationShutdown Windows cannot offer to close it and puts the
#    files off until a restart. The setup has to end it itself: no restart, a program that starts.
function StartStdio([string]$exe) {
    $psi = [System.Diagnostics.ProcessStartInfo]::new($exe)
    $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true
    $psi.RedirectStandardInput = $true; $psi.RedirectStandardOutput = $true; $psi.RedirectStandardError = $true
    foreach ($k in @($psi.Environment.Keys)) { if ($k -like 'IGEL_MCP_*') { $psi.Environment.Remove($k) | Out-Null } }
    $p = [System.Diagnostics.Process]::Start($psi)   # stdin stays open, so the stdio server keeps running
    Start-Sleep -Seconds 8
    return $p
}
function PendingRenames([string]$folder) {
    $v = (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager' -ErrorAction SilentlyContinue).PendingFileRenameOperations
    @($v | Where-Object { $_ -like "*$folder*" }).Count
}
$policyKey = 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\Installer'
$dir3 = 'C:\igel-test\running'
foreach ($policy in 1, 0) {
    $label = if ($policy) { "policy on" } else { "policy off" }
    "8. upgrade while igel-mcp.exe runs, $label"
    if ($policy) {
        New-Item -Path $policyKey -Force | Out-Null
        Set-ItemProperty -Path $policyKey -Name DisableAutomaticApplicationShutdown -Value 1 -Type DWord
    } else {
        Remove-ItemProperty -Path $policyKey -Name DisableAutomaticApplicationShutdown -ErrorAction SilentlyContinue
    }
    Check "install before the upgrade ($label)" ((Msiexec @('/i', "`"$Msi`"", "INSTALLFOLDER=`"$dir3`"") "msi-running-install-$policy.log") -eq 0)
    $proc = StartStdio "$dir3\igel-mcp.exe"
    Check "igel-mcp.exe is running before the upgrade ($label)" (-not $proc.HasExited)
    $code = Msiexec @('/i', "`"$NewerMsi`"", "INSTALLFOLDER=`"$dir3`"") "msi-running-upgrade-$policy.log"
    Check "upgrade exit code $code, 0 expected, 3010 means restart needed ($label)" ($code -eq 0)
    Check "the running igel-mcp.exe was ended ($label)" ($proc.WaitForExit(15000))
    Check "no file is put off until the restart ($label)" ((PendingRenames $dir3) -eq 0)
    $v = try { & "$dir3\igel-mcp.exe" --version } catch { "does not start: $_" }
    Check "the program starts after the upgrade: $v ($label)" ("$v" -match '^\d+\.\d+\.\d+')
    if (-not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
    foreach ($e in @(Installed)) { Msiexec @('/x', $e.PSChildName) "msi-running-uninstall-$policy.log" | Out-Null }
    Check "removed again ($label)" (@(Installed).Count -eq 0)
}
Remove-ItemProperty -Path $policyKey -Name DisableAutomaticApplicationShutdown -ErrorAction SilentlyContinue

# 9. upgrade in server mode: the Windows service holds igel-mcp.exe and restarts itself after a kill.
#    Setup has to stop it before and start it again after, without a restart of the machine.
"9. upgrade while the Windows service of server mode runs"
$dir4 = 'C:\igel-test\service'
$svcData = Join-Path $env:ProgramData 'igel-mcp'
function SvcState { ((sc.exe query igel-mcp | Out-String) -split "`n" | Where-Object { $_ -match 'STATE' }) -replace '.*:\s*\d+\s*', '' | ForEach-Object { $_.Trim() } }
function WaitSvc([string]$want, [int]$sec = 90) {
    for ($i = 0; $i -lt $sec; $i++) { if ((SvcState) -eq $want) { return $true }; Start-Sleep -Seconds 1 }
    return $false
}
Check "install before the service test" ((Msiexec @('/i', "`"$Msi`"", "INSTALLFOLDER=`"$dir4`"") 'msi-service-install.log') -eq 0)
$tok = Exec "$dir4\igel-mcp.exe" @('token', 'new', 'ci-test') 60
$entry = ($tok.Out.Trim() -split "`r?`n" | Where-Object { $_.Trim() })[-1].Trim()
New-Item -ItemType Directory -Force -Path "$svcData\config" | Out-Null
Set-Content -Path "$svcData\config\server.env" -Value "IGEL_MCP_HTTP_TOKENS=$entry`nIGEL_MCP_HTTP_PORT=18765" -Encoding ascii
$r = Exec "$dir4\igel-mcp.exe" @('service', 'install', '--start') 120
"service install: $($r.Out.Trim())"
$running = WaitSvc 'RUNNING' 60
Check "the service runs before the upgrade ($(SvcState))" $running
if (-not $running) {
    "service log:"; Get-Content "$svcData\logs\igel-mcp.log" -Tail 30 -ErrorAction SilentlyContinue
} else {
    $before = (Get-CimInstance Win32_Service -Filter "Name='igel-mcp'").ProcessId
    $code = Msiexec @('/i', "`"$NewerMsi`"", "INSTALLFOLDER=`"$dir4`"") 'msi-service-upgrade.log'
    Check "upgrade exit code $code, 0 expected, 3010 means restart needed (service)" ($code -eq 0)
    Check "no file is put off until the restart (service)" ((PendingRenames $dir4) -eq 0)
    Check "the service runs again after the upgrade ($(SvcState))" (WaitSvc 'RUNNING' 90)
    $after = (Get-CimInstance Win32_Service -Filter "Name='igel-mcp'").ProcessId
    Check "the service was restarted, process $before before and $after after (service)" ($after -and $after -ne $before)
    $marker = (Get-ItemProperty 'HKLM:\SOFTWARE\igel-mcp' -ErrorAction SilentlyContinue).RestartService
    Check "the restart note is gone from the registry (service)" ($null -eq $marker)
}
foreach ($e in @(Installed)) { Msiexec @('/x', $e.PSChildName) 'msi-service-uninstall.log' | Out-Null }
Check "uninstall removes the service" ((sc.exe query igel-mcp | Out-String) -match '1060')
Check "removed again (service)" (@(Installed).Count -eq 0)
Remove-Item -Recurse -Force $svcData -ErrorAction SilentlyContinue

# 10. the same from a released version: its MSI knows nothing of all this, the new one has to do it alone
if ($ReleasedMsi) {
    "10. upgrade from the released $(Split-Path $ReleasedMsi -Leaf) while igel-mcp.exe runs, policy on"
    New-Item -Path $policyKey -Force | Out-Null
    Set-ItemProperty -Path $policyKey -Name DisableAutomaticApplicationShutdown -Value 1 -Type DWord
    $dir5 = 'C:\igel-test\released'
    Check "install of the released version" ((Msiexec @('/i', "`"$ReleasedMsi`"", "INSTALLFOLDER=`"$dir5`"") 'msi-released-install.log') -eq 0)
    $proc = StartStdio "$dir5\igel-mcp.exe"
    Check "igel-mcp.exe of the released version is running" (-not $proc.HasExited)
    $code = Msiexec @('/i', "`"$NewerMsi`"", "INSTALLFOLDER=`"$dir5`"") 'msi-released-upgrade.log'
    Check "upgrade exit code $code, 0 expected, 3010 means restart needed (released)" ($code -eq 0)
    Check "the running igel-mcp.exe was ended (released)" ($proc.WaitForExit(15000))
    Check "no file is put off until the restart (released)" ((PendingRenames $dir5) -eq 0)
    $entries = @(Installed)
    Check "one entry, the new version (released)" ($entries.Count -eq 1 -and ([version]$entries[0].DisplayVersion).Major -eq 99)
    $v = try { & "$dir5\igel-mcp.exe" --version } catch { "does not start: $_" }
    Check "the program starts after the upgrade: $v (released)" ("$v" -match '^\d+\.\d+\.\d+')
    if (-not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
    foreach ($e in @(Installed)) { Msiexec @('/x', $e.PSChildName) 'msi-released-uninstall.log' | Out-Null }
    Check "removed again (released)" (@(Installed).Count -eq 0)
    Remove-ItemProperty -Path $policyKey -Name DisableAutomaticApplicationShutdown -ErrorAction SilentlyContinue
}

if ($failed) { throw "$failed install test(s) failed, logs in dist\install-logs" }
"all install tests passed"
exit 0   # the --check above leaves exit code 1 behind
