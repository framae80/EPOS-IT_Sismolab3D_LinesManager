$ErrorActionPreference = "Stop"

$source = Join-Path $PSScriptRoot "SismoLab3DLinesManager"
$targetRoot = Join-Path $env:APPDATA "QGIS\QGIS3\profiles\default\python\plugins"
$target = Join-Path $targetRoot "SismoLab3DLinesManager"

if (-not (Test-Path -LiteralPath $source -PathType Container)) {
    throw "Source plugin folder not found: $source"
}

if (-not (Test-Path -LiteralPath $targetRoot -PathType Container)) {
    New-Item -ItemType Directory -Path $targetRoot -Force | Out-Null
}

if (Test-Path -LiteralPath $target) {
    Remove-Item -LiteralPath $target -Recurse -Force
}

Copy-Item -LiteralPath $source -Destination $target -Recurse -Force
Write-Output "Synced plugin to $target"
