# Builds Kitsune Zip into .\out. Tested with Blood 0.0.26, Clang/LLVM 23.1.7, Visual Studio Build Tools 2022
# (C++ tools and a Windows SDK) and Python 3.
#
#   powershell -ExecutionPolicy Bypass -File build.ps1 [-Blood C:\path\blood.exe] [-Clang C:\path\clang.exe]
#                                                      [-Python C:\path\python.exe] [-Source src] [-Out out] [-Cpu x86-64] [-Test]
#
# -Test runs the unit tests first. -Cpu x86-64-v3 makes a build for newer processors only (AVX2).
param([string]$Blood = "blood", [string]$Clang = "clang", [string]$Python = "python", [string]$Source = "src",
      [string]$Out = "out", [string]$Cpu = "x86-64", [string]$VisualStudio = "", [switch]$Test)
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
function Resolve-Tool([string]$name) { (Get-Command $name -ErrorAction Stop).Source }
function Resolve-Folder([string]$p) { if ([IO.Path]::IsPathRooted($p)) { $p } else { Join-Path $root $p } }
$Blood = Resolve-Tool $Blood; $Clang = Resolve-Tool $Clang; $Python = Resolve-Tool $Python
$src = Resolve-Folder $Source; $outDir = Resolve-Folder $Out

# Microsoft's C++ libraries and the Windows SDK
if (-not $VisualStudio) {
    $vswhere = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio\Installer\vswhere.exe"
    $VisualStudio = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
}
$vc = Get-ChildItem (Join-Path $VisualStudio "VC\Tools\MSVC") | Sort-Object { [version]$_.Name } | Select-Object -Last 1
$vcLib = Join-Path $vc.FullName "lib\x64"
$sdkRoot = (Get-ItemProperty "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Microsoft SDKs\Windows\v10.0").InstallationFolder
$sdk = Get-ChildItem (Join-Path $sdkRoot "Lib") | Where-Object { Test-Path (Join-Path $_.FullName "ucrt\x64\ucrt.lib") } |
    Sort-Object { [version]$_.Name } | Select-Object -Last 1
$ucrt = Join-Path $sdk.FullName "ucrt\x64"; $um = Join-Path $sdk.FullName "um\x64"

# Blood always asks the linker for the DLL version of the C runtime, and then the program needs the "Visual C++
# Redistributable". These copies under other names give it Microsoft's static start-up code and VCRUNTIME instead,
# while the rest of the C runtime (ucrtbase) stays the one that is part of Windows 10 and 11.
$work = Join-Path $root "build"
$crt = Join-Path $work "crt"
New-Item -ItemType Directory -Force $crt, $outDir | Out-Null
Copy-Item (Join-Path $vcLib "libcmt.lib") (Join-Path $crt "msvcrt.lib") -Force
Copy-Item (Join-Path $vcLib "libvcruntime.lib") (Join-Path $crt "vcruntime.lib") -Force
Copy-Item (Join-Path $ucrt "ucrt.lib") (Join-Path $crt "libucrt.lib") -Force
$env:LIB = "$crt;$vcLib;$ucrt;$um"
$env:BLOOD_CC = $Clang
$env:BLOOD_CPU = $Cpu          # the default would be x86-64-v3, which needs a processor with AVX2
$env:PATH = "$(Split-Path $Blood);$(Split-Path $Clang);$env:PATH"

Push-Location $src
try {
    if ($Test) { & $Blood test; if ($LASTEXITCODE) { throw "unit tests failed" } }
    & $Blood build -o (Join-Path $work "raw.exe")
    if ($LASTEXITCODE) { throw "blood build failed" }
} finally { Pop-Location }
$version = [regex]::Match([IO.File]::ReadAllText((Join-Path $src "about.blood")), 'VERSION: str = "([^"]+)"').Groups[1].Value
& $Python -I (Join-Path $root "tools\finish.py") (Join-Path $work "raw.exe") $outDir $version
if ($LASTEXITCODE) { throw "finish.py failed" }
Get-FileHash (Join-Path $outDir "kitsunezip*.exe") | Format-Table Hash, Path -AutoSize | Out-String -Width 200
