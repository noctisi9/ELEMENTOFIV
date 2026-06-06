#Requires -Version 5.1
<#
.SYNOPSIS
    IPTracker Client for Windows — Silent Edition
.DESCRIPTION
    Reports this machine's IP to the IPTracker server.
    Runs completely hidden (no window, no tray icon, no taskbar entry).
    Installs itself as a Task Scheduler task that starts at logon.

.PARAMETER Install
    Register as a hidden scheduled task and exit.

.PARAMETER Uninstall
    Remove the scheduled task and exit.

.EXAMPLE
    # First-time install (run as Administrator for best results):
    powershell -ExecutionPolicy Bypass -File client_windows.ps1 -Install -ServerIP 192.168.1.10

    # Just run it (already configured):
    powershell -WindowStyle Hidden -ExecutionPolicy Bypass -File client_windows.ps1
#>

param(
    [switch]$Install,
    [switch]$Uninstall,
    [string]$ServerIP   = "",
    [string]$ServerPort = "5555",
    [string]$ClientName = $env:COMPUTERNAME,
    [int]$Interval      = 60        # heartbeat seconds
)

# ── Config file path ──────────────────────────────────────────────────────────
$ConfigDir  = Join-Path $env:APPDATA "IPTracker"
$ConfigFile = Join-Path $ConfigDir "config.json"
$LogFile    = Join-Path $ConfigDir "client.log"
$TaskName   = "IPTrackerClient"
$ScriptPath = $MyInvocation.MyCommand.Path

# ── Helpers ───────────────────────────────────────────────────────────────────
function Write-Log($msg) {
    $ts   = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $line = "[$ts] $msg"
    Add-Content -Path $LogFile -Value $line -ErrorAction SilentlyContinue
}

function Load-Config {
    if (Test-Path $ConfigFile) {
        try { return Get-Content $ConfigFile | ConvertFrom-Json }
        catch {}
    }
    return $null
}

function Save-Config($cfg) {
    New-Item -ItemType Directory -Force -Path $ConfigDir | Out-Null
    $cfg | ConvertTo-Json | Set-Content -Path $ConfigFile
}

function Get-LocalIP {
    try {
        $s = [System.Net.Sockets.UdpClient]::new()
        $s.Connect("8.8.8.8", 80)
        $ip = ($s.Client.LocalEndPoint.ToString() -split ":")[0]
        $s.Close()
        return $ip
    } catch {
        # Fallback: first non-loopback IPv4
        $addrs = [System.Net.Dns]::GetHostAddresses($env:COMPUTERNAME) |
            Where-Object { $_.AddressFamily -eq "InterNetwork" -and
                           $_.ToString() -notmatch "^127\." }
        if ($addrs) { return $addrs[0].ToString() }
        return "127.0.0.1"
    }
}

function Send-IP($ip, $cfg) {
    try {
        $url  = "http://$($cfg.ServerIP):$($cfg.ServerPort)/report"
        $body = @{ name = $cfg.ClientName; ip = $ip } | ConvertTo-Json
        $resp = Invoke-WebRequest -Uri $url -Method POST `
                    -ContentType "application/json" `
                    -Body $body `
                    -TimeoutSec 10 `
                    -UseBasicParsing `
                    -ErrorAction Stop
        return $resp.StatusCode -eq 200
    } catch {
        Write-Log "Send failed: $_"
        return $false
    }
}

# ── Install ───────────────────────────────────────────────────────────────────
function Install-Task {
    if (-not $ServerIP) {
        Write-Host "ERROR: Provide -ServerIP parameter. Example:" -ForegroundColor Red
        Write-Host "  powershell -ExecutionPolicy Bypass -File `"$ScriptPath`" -Install -ServerIP 192.168.1.10"
        exit 1
    }

    # Save config
    New-Item -ItemType Directory -Force -Path $ConfigDir | Out-Null
    Save-Config @{
        ServerIP   = $ServerIP
        ServerPort = $ServerPort
        ClientName = $ClientName
        Interval   = $Interval
    }

    # Build the hidden run command
    $psExe  = (Get-Command powershell.exe).Source
    $runCmd = "-WindowStyle Hidden -NonInteractive -ExecutionPolicy Bypass -File `"$ScriptPath`""

    # Create scheduled task — runs at logon, hidden, high priority
    $action   = New-ScheduledTaskAction -Execute $psExe -Argument $runCmd
    $trigger  = New-ScheduledTaskTrigger -AtLogOn
    $settings = New-ScheduledTaskSettingsSet `
        -Hidden `
        -ExecutionTimeLimit (New-TimeSpan -Hours 0) `
        -RestartInterval (New-TimeSpan -Minutes 1) `
        -RestartCount 999 `
        -MultipleInstances IgnoreNew

    $principal = New-ScheduledTaskPrincipal `
        -UserId $env:USERNAME `
        -LogonType Interactive `
        -RunLevel Highest

    Register-ScheduledTask `
        -TaskName $TaskName `
        -Action $action `
        -Trigger $trigger `
        -Settings $settings `
        -Principal $principal `
        -Force | Out-Null

    Write-Host "[OK] IPTracker installed as hidden task '$TaskName'" -ForegroundColor Green
    Write-Host "     Config: $ConfigFile"
    Write-Host "     Log:    $LogFile"
    Write-Host ""
    Write-Host "Starting now..."

    # Start it immediately in background
    Start-ScheduledTask -TaskName $TaskName
    Write-Host "[OK] Running silently in background." -ForegroundColor Green
}

# ── Uninstall ─────────────────────────────────────────────────────────────────
function Uninstall-Task {
    Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host "[OK] IPTracker task removed." -ForegroundColor Yellow
}

# ── Main loop ─────────────────────────────────────────────────────────────────
function Start-Loop {
    $cfg = Load-Config
    if (-not $cfg) {
        Write-Log "No config found. Run with -Install -ServerIP <ip> first."
        exit 1
    }

    Write-Log "IPTracker starting. Name=$($cfg.ClientName) Server=$($cfg.ServerIP):$($cfg.ServerPort)"

    $lastIP   = $null
    $lastSent = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    $interval = if ($cfg.Interval) { $cfg.Interval } else { 60 }

    # Report on startup immediately
    $ip = Get-LocalIP
    if (Send-IP $ip $cfg) {
        $lastIP   = $ip
        $lastSent = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
        Write-Log "Startup report: $ip"
    }

    while ($true) {
        Start-Sleep -Seconds 10

        $ip  = Get-LocalIP
        $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
        $due = ($now - $lastSent) -ge $interval

        if ($ip -ne $lastIP -or $due) {
            if ($ip -ne $lastIP -and $null -ne $lastIP) {
                Write-Log "IP changed: $lastIP → $ip"
            }
            if (Send-IP $ip $cfg) {
                $lastIP   = $ip
                $lastSent = $now
            } else {
                Start-Sleep -Seconds 15   # back off on failure
            }
        }
    }
}

# ── Entry ─────────────────────────────────────────────────────────────────────
if ($Install)   { Install-Task; exit 0 }
if ($Uninstall) { Uninstall-Task; exit 0 }
Start-Loop
