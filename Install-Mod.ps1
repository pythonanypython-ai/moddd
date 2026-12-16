[CmdletBinding()]
param([string]$ModsDir = $env:MSC_MODS_DIR)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$dll = Join-Path $root 'bin\Release\MSCPartExpansion.dll'
$assets = Join-Path $root 'Assets\MSCPartExpansion'
if (-not (Test-Path $dll)) { throw 'DLL is not built yet. Run Build-Windows.ps1 first.' }
if (-not $ModsDir -or -not (Test-Path $ModsDir)) {
    $ModsDir = Read-Host 'Enter your MSCLoader Mods folder'
}
if (-not (Test-Path $ModsDir)) { throw "Mods folder not found: $ModsDir" }
New-Item -ItemType Directory -Force -Path (Join-Path $ModsDir 'Assets') | Out-Null
Copy-Item $dll (Join-Path $ModsDir 'MSCPartExpansion.dll') -Force
$target = Join-Path $ModsDir 'Assets\MSCPartExpansion'
if (Test-Path $target) { Remove-Item -Recurse -Force $target }
Copy-Item $assets $target -Recurse -Force
Write-Host 'MSC Part Expansion installed.' -ForegroundColor Green
