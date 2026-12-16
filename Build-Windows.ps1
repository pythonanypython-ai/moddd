[CmdletBinding()]
param(
    [string]$GameDir = $env:MSC_GAME_DIR,
    [string]$RefsDir = $env:MSC_REFS_DIR,
    [string]$ModsDir = $env:MSC_MODS_DIR
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectFile = Join-Path $ProjectRoot 'MSCPartExpansion.csproj'

function Find-MSBuild {
    $fromPath = Get-Command msbuild.exe -ErrorAction SilentlyContinue
    if ($fromPath) { return $fromPath.Source }

    $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
    if (Test-Path $vswhere) {
        $found = & $vswhere -latest -products '*' -requires Microsoft.Component.MSBuild -find 'MSBuild\**\Bin\MSBuild.exe' 2>$null |
            Select-Object -First 1
        if ($found -and (Test-Path $found)) { return $found }
    }
    return $null
}

if (-not $GameDir -or -not (Test-Path (Join-Path $GameDir 'mysummercar_Data\Managed\UnityEngine.dll'))) {
    $defaultGame = Join-Path ${env:ProgramFiles(x86)} 'Steam\steamapps\common\My Summer Car'
    if (Test-Path (Join-Path $defaultGame 'mysummercar_Data\Managed\UnityEngine.dll')) {
        $GameDir = $defaultGame
    } else {
        $GameDir = Read-Host 'Enter the My Summer Car installation folder'
    }
}
$unityRef = Join-Path $GameDir 'mysummercar_Data\Managed\UnityEngine.dll'
if (-not (Test-Path $unityRef)) { throw "UnityEngine.dll not found: $unityRef" }

if (-not $RefsDir -or -not (Test-Path (Join-Path $RefsDir 'MSCLoader.dll'))) {
    $candidates = @(
        # MSCLoader's core assembly is normally installed beside Unity's game assemblies.
        (Join-Path $GameDir 'mysummercar_Data\Managed'),
        # Some setups keep copied build references in a separate References folder.
        (Join-Path $GameDir 'Mods\References'),
        (Join-Path $env:USERPROFILE 'Documents\MySummerCar\Mods\References'),
        (Join-Path $env:USERPROFILE 'Documents\My Summer Car\Mods\References'),
        (Join-Path $env:LOCALAPPDATA 'MySummerCar\Mods\References'),
        (Join-Path $env:LOCALAPPDATA '..\LocalLow\Amistech\My Summer Car\Mods\References')
    )
    $RefsDir = $candidates | Where-Object { Test-Path (Join-Path $_ 'MSCLoader.dll') } | Select-Object -First 1
}
if (-not $RefsDir -or -not (Test-Path (Join-Path $RefsDir 'MSCLoader.dll'))) {
    $RefsDir = Read-Host 'Enter the folder containing MSCLoader.dll (usually mysummercar_Data\Managed)'
}
$loaderRef = Join-Path $RefsDir 'MSCLoader.dll'
if (-not (Test-Path $loaderRef)) { throw "MSCLoader.dll not found: $loaderRef" }

$msbuild = Find-MSBuild
if (-not $msbuild) {
    throw 'MSBuild was not found. Install Visual Studio 2022 or Visual Studio Build Tools with the .NET desktop build tools.'
}

Write-Host ''
Write-Host 'MSC Part Expansion 0.3.0 - build' -ForegroundColor Cyan
Write-Host "Game:       $GameDir"
Write-Host "References: $RefsDir"
Write-Host "MSBuild:    $msbuild"
Write-Host ''

& $msbuild $ProjectFile /t:Rebuild /p:Configuration=Release "/p:MSC_GAME_DIR=$GameDir" "/p:MSC_REFS_DIR=$RefsDir" /nologo
if ($LASTEXITCODE -ne 0) { throw "MSBuild failed with exit code $LASTEXITCODE" }

$dll = Join-Path $ProjectRoot 'bin\Release\MSCPartExpansion.dll'
if (-not (Test-Path $dll)) { throw "Build completed but DLL was not found: $dll" }

$dist = Join-Path $ProjectRoot 'Release'
$distMods = Join-Path $dist 'Mods'
$distAssets = Join-Path $distMods 'Assets\MSCPartExpansion'
New-Item -ItemType Directory -Force -Path $distMods | Out-Null
if (Test-Path $distAssets) { Remove-Item -Recurse -Force $distAssets }
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $distAssets) | Out-Null
Copy-Item $dll (Join-Path $distMods 'MSCPartExpansion.dll') -Force
Copy-Item (Join-Path $ProjectRoot 'Assets\MSCPartExpansion') $distAssets -Recurse -Force
Copy-Item (Join-Path $ProjectRoot 'INSTALL.txt') $dist -Force

$zip = Join-Path $ProjectRoot 'MSCPartExpansion_v0.3.0_Install.zip'
if (Test-Path $zip) { Remove-Item $zip -Force }
Compress-Archive -Path (Join-Path $dist '*') -DestinationPath $zip -CompressionLevel Optimal

Write-Host ''
Write-Host '[SUCCESS] DLL built and install package created:' -ForegroundColor Green
Write-Host $dll
Write-Host $zip
Write-Host 'Install by extracting the ZIP into the selected MSCLoader Mods folder.'
