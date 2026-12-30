[CmdletBinding()]
param(
    [string]$TargetRoot = (Join-Path $env:USERPROFILE ".gemini\config\plugins")
)

$ErrorActionPreference = "Stop"

$PluginName = "antigravity-gemini-theme"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$SourceDir = Join-Path $ProjectRoot ("theme-plugin\" + $PluginName)
$Sep = [System.IO.Path]::DirectorySeparatorChar
$ResolvedSourceDir = [System.IO.Path]::GetFullPath($SourceDir).TrimEnd([char[]]@('\', '/'))
$SourceManifest = Join-Path $ResolvedSourceDir "plugin.json"

$RequiredFiles = @(
    "plugin.json",
    "themes\gemini-starlight-light.json",
    "themes\gemini-starlight-dark.json",
    "assets\home-light.webp",
    "assets\home-dark.webp"
)

if ([string]::IsNullOrWhiteSpace($TargetRoot)) {
    throw "TargetRoot cannot be empty."
}

$ResolvedTargetRoot = [System.IO.Path]::GetFullPath($TargetRoot).TrimEnd([char[]]@('\', '/'))
$DestDir = Join-Path $ResolvedTargetRoot $PluginName
$ResolvedDestDir = [System.IO.Path]::GetFullPath($DestDir).TrimEnd([char[]]@('\', '/'))

if ((Split-Path -Leaf $ResolvedDestDir) -ne $PluginName) {
    throw "Refusing to modify unexpected destination path: $ResolvedDestDir"
}

if ([string]::Equals($ResolvedDestDir, $ResolvedSourceDir, [System.StringComparison]::OrdinalIgnoreCase) -or
    $ResolvedSourceDir.StartsWith($ResolvedDestDir + $Sep, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "Refusing to install over source plugin directory or its ancestor: $ResolvedDestDir (source: $ResolvedSourceDir)"
}

foreach ($relPath in $RequiredFiles) {
    $srcPath = Join-Path $ResolvedSourceDir $relPath
    if (-not (Test-Path -LiteralPath $srcPath -PathType Leaf)) {
        throw "Source plugin validation failed; missing required file: $srcPath"
    }
}

if (-not (Test-Path -LiteralPath $ResolvedTargetRoot -PathType Container)) {
    New-Item -ItemType Directory -Path $ResolvedTargetRoot -Force | Out-Null
}

if (-not (Test-Path -LiteralPath $ResolvedDestDir -PathType Container)) {
    New-Item -ItemType Directory -Path $ResolvedDestDir -Force | Out-Null
}
else {
    # Clear stale files inside this plugin directory only.
    Get-ChildItem -LiteralPath $ResolvedDestDir -Force | Remove-Item -Recurse -Force
}

Copy-Item -LiteralPath $SourceManifest -Destination (Join-Path $ResolvedDestDir "plugin.json") -Force
Copy-Item -LiteralPath (Join-Path $ResolvedSourceDir "themes") -Destination (Join-Path $ResolvedDestDir "themes") -Recurse -Force
Copy-Item -LiteralPath (Join-Path $ResolvedSourceDir "assets") -Destination (Join-Path $ResolvedDestDir "assets") -Recurse -Force

foreach ($relPath in $RequiredFiles) {
    $fullPath = Join-Path $ResolvedDestDir $relPath
    if (-not (Test-Path -LiteralPath $fullPath -PathType Leaf)) {
        throw "Installation verification failed; missing file: $fullPath"
    }
}

Write-Output "Installed Antigravity theme plugin successfully."
Write-Output ("Destination: " + $ResolvedDestDir)
foreach ($relPath in $RequiredFiles) {
    $item = Get-Item -LiteralPath (Join-Path $ResolvedDestDir $relPath)
    Write-Output ("  - {0} ({1} bytes)" -f $relPath, $item.Length)
}
Write-Output "Next step: open Antigravity Settings > Appearance and select 'Gemini Starlight'."
