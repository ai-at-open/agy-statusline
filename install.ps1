param(
    [string]$Style = "",
    [string]$Theme = "",
    [string]$Show = "",
    [string]$Hide = "",
    [string]$WarnTokens = "",
    [int]$Padding = -1,
    [switch]$Stack,
    [switch]$Compact,
    [switch]$Uninstall
)

$ErrorActionPreference = "Stop"

$AgyDir = Join-Path $env:USERPROFILE ".gemini\antigravity-cli"
$TargetScript = Join-Path $AgyDir "statusline.py"
$SettingsFile = Join-Path $AgyDir "settings.json"
$ReleaseUrl = "https://github.com/ai-at-open/agy-statusline/releases/latest/download/statusline.py"
$RawUrl = "https://raw.githubusercontent.com/ai-at-open/agy-statusline/main/statusline.py"

function Find-Python {
    foreach ($candidate in @("python3", "python", "py")) {
        $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
        if ($cmd) {
            if ($candidate -eq "py") {
                return @{ Exe = "py"; Prefix = "-3" }
            }
            return @{ Exe = $candidate; Prefix = "" }
        }
    }
    return $null
}

if ($Uninstall) {
    if (Test-Path $TargetScript) {
        Remove-Item -Force $TargetScript
    }
    if (Test-Path $SettingsFile) {
        $raw = Get-Content -Raw -Encoding UTF8 $SettingsFile
        if ($raw -and $raw.Trim()) {
            try {
                $obj = $raw | ConvertFrom-Json
                if ($obj.PSObject.Properties.Name -contains "statusLine") {
                    $obj.PSObject.Properties.Remove("statusLine")
                    $obj | ConvertTo-Json -Depth 10 | Set-Content -Encoding UTF8 $SettingsFile
                    Write-Host "Removed statusLine from $SettingsFile"
                } else {
                    Write-Host "No statusLine entry found in settings.json"
                }
            } catch {
                Write-Warning "Could not parse $SettingsFile; please remove statusLine manually."
            }
        }
    }
    Write-Host "Uninstalled agy-statusline."
    exit 0
}

$Py = Find-Python
if (-not $Py) {
    Write-Error "Python 3 is required. Please install Python 3 and try again."
    exit 1
}

New-Item -ItemType Directory -Force -Path $AgyDir | Out-Null

$LocalScript = if ($PSScriptRoot) { Join-Path $PSScriptRoot "statusline.py" } else { "" }
if ($LocalScript -and (Test-Path $LocalScript)) {
    Copy-Item -Force $LocalScript $TargetScript
} else {
    try {
        Invoke-WebRequest -UseBasicParsing -Uri $ReleaseUrl -OutFile $TargetScript
    } catch {
        Invoke-WebRequest -UseBasicParsing -Uri $RawUrl -OutFile $TargetScript
    }
}

$CmdParts = @($Py.Exe)
if ($Py.Prefix) { $CmdParts += $Py.Prefix }
$CmdParts += "`"$TargetScript`""
if ($Style) { $CmdParts += "--style"; $CmdParts += $Style }
if ($Theme) { $CmdParts += "--theme"; $CmdParts += $Theme }
if ($Show) { $CmdParts += "--show"; $CmdParts += $Show }
if ($Hide) { $CmdParts += "--hide"; $CmdParts += $Hide }
if ($WarnTokens) { $CmdParts += "--warn-tokens"; $CmdParts += $WarnTokens }
if ($Compact) { $CmdParts += "--compact" }
$StatusCommand = $CmdParts -join " "

$SettingsObj = [PSCustomObject]@{}
if (Test-Path $SettingsFile) {
    $raw = Get-Content -Raw -Encoding UTF8 $SettingsFile
    if ($raw -and $raw.Trim()) {
        try {
            $SettingsObj = $raw | ConvertFrom-Json
        } catch {
            $backup = "$SettingsFile.bak"
            Copy-Item -Force $SettingsFile $backup
            Write-Warning "Existing settings.json was invalid JSON; backed up to $backup"
            $SettingsObj = [PSCustomObject]@{}
        }
    }
}

$StatusLineConfig = [ordered]@{
    type    = "command"
    command = $StatusCommand
}
if ($Padding -ge 0) {
    $StatusLineConfig["padding"] = $Padding
}
if ($Stack) {
    $StatusLineConfig["stack_with_default"] = $true
}
$StatusLineConfig = [PSCustomObject]$StatusLineConfig

if ($SettingsObj.PSObject.Properties.Name -contains "statusLine") {
    $SettingsObj.statusLine = $StatusLineConfig
} else {
    $SettingsObj | Add-Member -MemberType NoteProperty -Name "statusLine" -Value $StatusLineConfig
}

$SettingsObj | ConvertTo-Json -Depth 10 | Set-Content -Encoding UTF8 $SettingsFile

Write-Host ""
Write-Host "Installed agy-statusline -> $TargetScript"
Write-Host ""

$PreviewArgs = @()
if ($Py.Prefix) { $PreviewArgs += $Py.Prefix }
$PreviewArgs += $TargetScript
$PreviewArgs += "--preview"
if ($Style) { $PreviewArgs += "--style"; $PreviewArgs += $Style }
if ($Theme) { $PreviewArgs += "--theme"; $PreviewArgs += $Theme }
if ($Show) { $PreviewArgs += "--show"; $PreviewArgs += $Show }
if ($Hide) { $PreviewArgs += "--hide"; $PreviewArgs += $Hide }
if ($WarnTokens) { $PreviewArgs += "--warn-tokens"; $PreviewArgs += $WarnTokens }
if ($Compact) { $PreviewArgs += "--compact" }
& $Py.Exe @PreviewArgs

Write-Host ""
Write-Host "Next: run '/statusline enable' in agy or open a new agy session."
Write-Host "Tip: preview styles/themes with '$($Py.Exe) `"$TargetScript`" --preview-styles'"
