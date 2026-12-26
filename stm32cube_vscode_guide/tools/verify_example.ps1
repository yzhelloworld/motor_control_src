#requires -Version 5.1
<#
.SYNOPSIS
    Offline verification for example/STM32G4_FOC_SpeedLoop.
.DESCRIPTION
    Uses the STM32CubeIDE for VS Code bundled cube-cmake + GCC to configure and build
    Debug/Release presets, then checks ELF size, compile_commands.json, key symbols and
    optionally runs clangd --check. No hardware / ST-Link required.
#>
[CmdletBinding()]
param(
    [switch]$SkipRelease,
    [switch]$SkipClangd
)
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
$proj = Join-Path $root 'example\STM32G4_FOC_SpeedLoop'
if (-not (Test-Path $proj)) { throw "Example project not found: $proj" }

$ext = Join-Path $env:USERPROFILE '.vscode\extensions'
$cubeCmakeDir = Join-Path $ext 'stmicroelectronics.stm32cube-ide-build-cmake-1.48.0-win32-x64\resources\cube-cmake\win32\x86_64'
$cubeCoreDir  = Join-Path $ext 'stmicroelectronics.stm32cube-ide-core-1.6.0-win32-x64\resources\binaries\win32\x86_64'
if (-not (Test-Path (Join-Path $cubeCmakeDir 'cube-cmake.exe'))) { throw "cube-cmake.exe not found under $cubeCmakeDir" }
$env:PATH = "$cubeCmakeDir;$cubeCoreDir;$env:PATH"

$bundleRoot = Join-Path $env:LOCALAPPDATA 'stm32cube\bundles'
$gccBin = Get-ChildItem (Join-Path $bundleRoot 'gnu-tools-for-stm32') -Directory | Sort-Object Name -Descending | Select-Object -First 1 | ForEach-Object { Join-Path $_.FullName 'bin' }
$sizeExe = Join-Path $gccBin 'arm-none-eabi-size.exe'
$nmExe   = Join-Path $gccBin 'arm-none-eabi-nm.exe'
$clangdExe = Get-ChildItem (Join-Path $bundleRoot 'st-arm-clangd') -Directory | Sort-Object Name -Descending | Select-Object -First 1 | ForEach-Object { Join-Path $_.FullName 'bin\starm-clangd.exe' }

Push-Location $proj
try {
    Write-Host '=== [1/4] Configure + Build Debug ===' -ForegroundColor Cyan
    & cube-cmake --preset Debug
    if ($LASTEXITCODE -ne 0) { throw 'CMake configure (Debug) failed' }
    & cube-cmake --build --preset Debug
    if ($LASTEXITCODE -ne 0) { throw 'Build (Debug) failed' }

    if (-not $SkipRelease) {
        Write-Host '=== [2/4] Configure + Build Release ===' -ForegroundColor Cyan
        & cube-cmake --preset Release
        if ($LASTEXITCODE -ne 0) { throw 'CMake configure (Release) failed' }
        & cube-cmake --build --preset Release
        if ($LASTEXITCODE -ne 0) { throw 'Build (Release) failed' }
    }

    Write-Host '=== [3/4] Artifacts & symbols ===' -ForegroundColor Cyan
    $elfDebug = Join-Path $proj 'build\Debug\STM32G4_FOC_SpeedLoop.elf'
    $ccJson   = Join-Path $proj 'build\Debug\compile_commands.json'
    if (-not (Test-Path $elfDebug)) { throw "Missing $elfDebug" }
    if (-not (Test-Path $ccJson))   { throw "Missing $ccJson" }
    & $sizeExe $elfDebug
    $syms = & $nmExe $elfDebug | Select-String 'foc_high_freq_task|medium_freq_task|HAL_ADCEx_InjectedConvCpltCallback|hall_sensor_update'
    $syms | ForEach-Object { Write-Host $_.Line }
    $cmdCount = (Get-Content $ccJson -Raw | ConvertFrom-Json).Count
    Write-Host "compile_commands.json entries: $cmdCount"

    if (-not $SkipClangd -and (Test-Path $clangdExe)) {
        Write-Host '=== [4/4] clangd syntax check (main.c) ===' -ForegroundColor Cyan
        $gccPattern = (Join-Path $gccBin 'arm-none-eabi-gcc.exe').Replace('\', '/') + '*'
        $clangdLog = Join-Path $env:TEMP 'stm32cube_clangd_check.log'
        $oldEap = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        & $clangdExe "--query-driver=$gccPattern" --compile-commands-dir=build\Debug --check=Core\Src\main.c *> $clangdLog
        $clangdExit = $LASTEXITCODE
        $ErrorActionPreference = $oldEap
        $summary = Select-String -Path $clangdLog -Pattern 'All checks completed|error:' | Select-Object -Last 5
        $summary | ForEach-Object { Write-Host $_.Line }
        if ($clangdExit -ne 0) { throw "clangd check failed (exit $clangdExit); see $clangdLog" }
    } else {
        Write-Host '=== [4/4] clangd check skipped ===' -ForegroundColor Yellow
    }
    Write-Host 'ALL CHECKS PASSED' -ForegroundColor Green
}
finally {
    Pop-Location
}

