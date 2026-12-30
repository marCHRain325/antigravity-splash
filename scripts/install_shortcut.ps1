[CmdletBinding()]
param(
    [ValidateSet("native", "web")]
    [string]$Engine = "native",
    [switch]$StartMenu,
    [string]$ShortcutName = "Antigravity (Gemini Start)",
    [switch]$IncludeSettings,
    [string]$SettingsShortcutName = "Antigravity Splash Settings",
    [string]$DesktopDir = [Environment]::GetFolderPath("Desktop"),
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$LaunchScript = Join-Path $ProjectRoot "launch.pyw"
$SettingsScript = Join-Path $ProjectRoot "settings.pyw"

if (-not (Test-Path -LiteralPath $LaunchScript -PathType Leaf)) {
    throw "Launch script not found: $LaunchScript"
}

if ([string]::IsNullOrWhiteSpace($ShortcutName)) {
    throw "ShortcutName cannot be empty."
}

if ($IncludeSettings) {
    if (-not (Test-Path -LiteralPath $SettingsScript -PathType Leaf)) {
        throw "Settings script not found: $SettingsScript"
    }
    if ([string]::IsNullOrWhiteSpace($SettingsShortcutName)) {
        throw "SettingsShortcutName cannot be empty."
    }
}

# Locate pythonw.exe without launching a console window.
$PythonwPath = $null
$PythonwCmd = Get-Command pythonw -ErrorAction SilentlyContinue | Select-Object -First 1
if ($null -ne $PythonwCmd -and -not [string]::IsNullOrWhiteSpace($PythonwCmd.Source)) {
    $PythonwPath = $PythonwCmd.Source
}
else {
    $PythonCmd = Get-Command python -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($null -ne $PythonCmd -and -not [string]::IsNullOrWhiteSpace($PythonCmd.Source)) {
        $Sibling = Join-Path (Split-Path -Parent $PythonCmd.Source) "pythonw.exe"
        if (Test-Path -LiteralPath $Sibling -PathType Leaf) {
            $PythonwPath = $Sibling
        }
    }
}

if ([string]::IsNullOrWhiteSpace($PythonwPath) -or -not (Test-Path -LiteralPath $PythonwPath -PathType Leaf)) {
    throw "Could not locate pythonw.exe on PATH or beside python.exe."
}

# Borrow the official Antigravity icon read-only when installed.
$IconLocation = $null
if (-not [string]::IsNullOrWhiteSpace($env:LOCALAPPDATA)) {
    $AntigravityExe = Join-Path $env:LOCALAPPDATA "Programs\antigravity\Antigravity.exe"
    if (Test-Path -LiteralPath $AntigravityExe -PathType Leaf) {
        $IconLocation = $AntigravityExe + ",0"
    }
}

$Arguments = '"' + $LaunchScript + '" --engine ' + $Engine
$SettingsArguments = '"' + $SettingsScript + '"'

$TargetDirs = @()
if (-not [string]::IsNullOrWhiteSpace($DesktopDir)) {
    $TargetDirs += $DesktopDir
}
if ($StartMenu) {
    $TargetDirs += (Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs")
}

if ($TargetDirs.Count -eq 0) {
    throw "No shortcut destination directories were specified."
}

$ShortcutPlans = @()
foreach ($dir in $TargetDirs) {
    $ShortcutPlans += [pscustomobject]@{
        Path        = (Join-Path $dir ($ShortcutName + ".lnk"))
        Arguments   = $Arguments
        Description = "Launch Antigravity with Gemini Starlight startup animation"
    }
    if ($IncludeSettings) {
        $ShortcutPlans += [pscustomobject]@{
            Path        = (Join-Path $dir ($SettingsShortcutName + ".lnk"))
            Arguments   = $SettingsArguments
            Description = "Configure Antigravity Gemini Starlight startup animation"
        }
    }
}

if ($DryRun) {
    Write-Output "[DryRun] Shortcut plan (no files written):"
    Write-Output ("  Engine:           " + $Engine)
    Write-Output ("  TargetPath:       " + $PythonwPath)
    Write-Output ("  WorkingDirectory: " + $ProjectRoot)
    Write-Output "  WindowStyle:      7"
    if ($null -ne $IconLocation) {
        Write-Output ("  IconLocation:     " + $IconLocation)
    }
    else {
        Write-Output "  IconLocation:     (not set; Antigravity.exe not found)"
    }
    foreach ($plan in $ShortcutPlans) {
        Write-Output ("  ShortcutPath:     " + $plan.Path)
        Write-Output ("    Arguments:      " + $plan.Arguments)
        Write-Output ("    Description:    " + $plan.Description)
    }
    return
}

$WScriptShell = New-Object -ComObject WScript.Shell
try {
    foreach ($plan in $ShortcutPlans) {
        $lnkPath = $plan.Path
        $ParentDir = Split-Path -Parent $lnkPath
        if (-not (Test-Path -LiteralPath $ParentDir -PathType Container)) {
            New-Item -ItemType Directory -Path $ParentDir -Force | Out-Null
        }

        $Shortcut = $WScriptShell.CreateShortcut($lnkPath)
        $Shortcut.TargetPath = $PythonwPath
        $Shortcut.Arguments = $plan.Arguments
        $Shortcut.WorkingDirectory = $ProjectRoot
        $Shortcut.WindowStyle = 7
        $Shortcut.Description = $plan.Description
        if ($null -ne $IconLocation) {
            $Shortcut.IconLocation = $IconLocation
        }
        $Shortcut.Save()

        if (-not (Test-Path -LiteralPath $lnkPath -PathType Leaf)) {
            throw "Failed to create shortcut: $lnkPath"
        }

        Write-Output ("Created shortcut: " + $lnkPath)
    }
}
finally {
    [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($WScriptShell)
}

Write-Output ("Target:    " + $PythonwPath)
Write-Output ("Arguments: " + $Arguments)
if ($IncludeSettings) {
    Write-Output ("Settings:  " + $SettingsArguments)
}
if ($null -ne $IconLocation) {
    Write-Output ("Icon:      " + $IconLocation)
}
else {
    Write-Output "Icon:      default (Antigravity.exe not found)"
}
