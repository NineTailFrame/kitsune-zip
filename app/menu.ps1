# Adds or removes the Kitsune Zip right-click entries for the current user only.
# Usage: menu.ps1 on|off [dryrun]
param([string]$Action = "", [string]$Mode = "")

$ErrorActionPreference = "Stop"
$exe = Join-Path $PSScriptRoot "kitsunezip.exe"
# the same program without a console window, for the menu entries
$gui = Join-Path $PSScriptRoot "kitsunezipw.exe"
$dry = $Mode -eq "dryrun"
$q = [char]34
$classes = "Software\Classes"
# makes the program selectable under "Open with" for .zip; the program that opens .zip by default stays
$openWith = "Applications\kitsunezipw.exe"

# key (under HKCU\Software\Classes), menu text, command word
$entries = @(
    @("Directory\shell\KitsuneZip.Pack", "Pack with Kitsune Zip", "pack-here"),
    @("*\shell\KitsuneZip.Pack", "Pack with Kitsune Zip", "pack-here"),
    @("SystemFileAssociations\.zip\shell\KitsuneZip.Look", "Look inside with Kitsune Zip", "view"),
    @("SystemFileAssociations\.zip\shell\KitsuneZip.Unpack", "Unpack with Kitsune Zip", "unpack-here"),
    @("SystemFileAssociations\.zip\shell\KitsuneZip.Test", "Test with Kitsune Zip", "test")
)

if ($Action -ne "on" -and $Action -ne "off") { Write-Host "usage: menu.ps1 on|off [dryrun]"; exit 2 }

if ($Action -eq "on") {
    if (-not (Test-Path -LiteralPath $exe) -or -not (Test-Path -LiteralPath $gui)) {
        Write-Host "kitsunezip.exe or kitsunezipw.exe is missing. Both must be in the same folder as this file:"
        Write-Host "  $PSScriptRoot"
        exit 1
    }
    Write-Host "This adds five right-click entries, for your Windows user only:"
    Write-Host "  on a folder:  Pack with Kitsune Zip"
    Write-Host "  on one file:  Pack with Kitsune Zip"
    Write-Host "  on a .zip:    Look inside, Unpack, Test with Kitsune Zip"
    Write-Host "  and Kitsune Zip is offered under 'Open with' for .zip files."
    Write-Host "No administrator rights. The program that opens .zip files stays the same."
    Write-Host "On Windows 11 they are under 'Show more options' (or Shift + right-click)."
    Write-Host "The entries point to: $gui"
    Write-Host "menu_off.bat removes them again."
    Write-Host ""
    foreach ($e in $entries) {
        $command = if ($e[2] -eq "view") { "$q$gui$q view -- $q%1$q" } else { "$q$gui$q --window $($e[2]) -- $q%1$q" }
        Write-Host "HKCU\$classes\$($e[0])"
        Write-Host "    (Default)        = $($e[1])"
        Write-Host "    Icon             = $q$exe$q,0"
        Write-Host "    MultiSelectModel = Single"
        Write-Host "HKCU\$classes\$($e[0])\command"
        Write-Host "    (Default)        = $command"
    }
    Write-Host "HKCU\$classes\$openWith"
    Write-Host "    FriendlyAppName  = Kitsune Zip"
    Write-Host "HKCU\$classes\$openWith\SupportedTypes"
    Write-Host "    .zip             = (empty)"
    Write-Host "HKCU\$classes\$openWith\shell\open\command"
    Write-Host "    (Default)        = $q$gui$q view -- $q%1$q"
    Write-Host ""
    if ($dry) { Write-Host "Dry run: nothing was written."; exit 0 }
    $answer = Read-Host "Add these entries? (Y/N)"
    if ($answer -ne "y") { Write-Host "Nothing was changed."; exit 0 }
    foreach ($e in $entries) {
        $key = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey("$classes\$($e[0])")
        $key.SetValue("", $e[1])
        $key.SetValue("Icon", "$q$exe$q,0")
        $key.SetValue("MultiSelectModel", "Single")
        $sub = $key.CreateSubKey("command")
        $command = if ($e[2] -eq "view") { "$q$gui$q view -- $q%1$q" } else { "$q$gui$q --window $($e[2]) -- $q%1$q" }
        $sub.SetValue("", $command)
        $sub.Close()
        $key.Close()
    }
    $app = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey("$classes\$openWith")
    $app.SetValue("FriendlyAppName", "Kitsune Zip")
    $types = $app.CreateSubKey("SupportedTypes")
    $types.SetValue(".zip", "")
    $types.Close()
    $open = $app.CreateSubKey("shell\open\command")
    $open.SetValue("", "$q$gui$q view -- $q%1$q")
    $open.Close()
    $app.Close()
    Write-Host "Done. The entries are on."
    exit 0
}

Write-Host "Removing only these keys (and what is inside them):"
foreach ($e in $entries) { Write-Host "  HKCU\$classes\$($e[0])" }
Write-Host "  HKCU\$classes\$openWith"
if ($dry) { Write-Host "Dry run: nothing was removed."; exit 0 }
foreach ($e in $entries) {
    [Microsoft.Win32.Registry]::CurrentUser.DeleteSubKeyTree("$classes\$($e[0])", $false)
}
[Microsoft.Win32.Registry]::CurrentUser.DeleteSubKeyTree("$classes\$openWith", $false)
Write-Host "Done. The Kitsune Zip entries are off."
