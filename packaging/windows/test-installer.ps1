# Install tests for the MSI and setup.exe on a throwaway Windows machine
# (GitHub Actions runner). Changes the machine: installs, upgrades and removes
# igel-mcp, removes ODBC Driver 18 and installs it again with igel-mcp odbc install. Never run it on a PC
# you care about.
param([Parameter(Mandatory)][string]$Msi, [Parameter(Mandatory)][string]$Setup,
      [Parameter(Mandatory)][string]$NewerMsi)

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

if ($failed) { throw "$failed install test(s) failed, logs in dist\install-logs" }
"all install tests passed"
exit 0   # the --check above leaves exit code 1 behind
