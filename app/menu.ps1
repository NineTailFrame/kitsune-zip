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
# "Pack" gets the whole selection in one go: Windows starts kitsunezipw.exe under this number and hands the
# list over (a "DropTarget" entry). A plain command line would be started once for every selected item.
$packId = "{C89A568B-B197-4706-BC38-79D52E229CA3}"
$packClass = "CLSID\$packId"

# key (under HKCU\Software\Classes), menu text, command word
$entries = @(
    @("Directory\shell\KitsuneZip.Pack", "Pack with Kitsune Zip", "pack"),
    @("*\shell\KitsuneZip.Pack", "Pack with Kitsune Zip", "pack"),
    @("SystemFileAssociations\.zip\shell\KitsuneZip.Look", "Look inside with Kitsune Zip", "view"),
    @("SystemFileAssociations\.zip\shell\KitsuneZip.Unpack", "Unpack with Kitsune Zip", "unpack-here"),
    @("SystemFileAssociations\.zip\shell\KitsuneZip.Test", "Check for damage with Kitsune Zip", "test")
)
# everything any version has added: "off" removes these keys with all that is in them, "on" starts afresh
$ours = @($entries | ForEach-Object { $_[0] }) + @($packClass, $openWith)

if ($Action -ne "on" -and $Action -ne "off") { Write-Host "usage: menu.ps1 on|off [dryrun]"; exit 2 }

function Remove-Ours {
    foreach ($k in $ours) { [Microsoft.Win32.Registry]::CurrentUser.DeleteSubKeyTree("$classes\$k", $false) }
}

if ($Action -eq "on") {
    if (-not (Test-Path -LiteralPath $exe) -or -not (Test-Path -LiteralPath $gui)) {
        Write-Host "kitsunezip.exe or kitsunezipw.exe is missing. Both must be in the same folder as this file:"
        Write-Host "  $PSScriptRoot"
        exit 1
    }
    # key, value name ("" = the default value), text
    $values = @()
    foreach ($e in $entries) {
        $values += ,@($e[0], "", $e[1])
        $values += ,@($e[0], "Icon", "$q$exe$q,0")
        if ($e[2] -eq "pack") {
            $values += ,@($e[0], "MultiSelectModel", "Player")
            # a zip has its own entries
            if ($e[0].StartsWith("*")) { $values += ,@($e[0], "AppliesTo", "NOT System.FileExtension:=.zip") }
            $values += ,@("$($e[0])\DropTarget", "Clsid", $packId)
        } else {
            $values += ,@($e[0], "MultiSelectModel", "Single")
            $command = if ($e[2] -eq "view") { "$q$gui$q view -- $q%1$q" } else { "$q$gui$q --window $($e[2]) -- $q%1$q" }
            $values += ,@("$($e[0])\command", "", $command)
        }
    }
    $values += ,@($packClass, "", "Kitsune Zip")
    $values += ,@("$packClass\LocalServer32", "", "$q$gui$q menu-pack")
    $values += ,@("$packClass\LocalServer32", "ServerExecutable", $gui)
    $values += ,@($openWith, "FriendlyAppName", "Kitsune Zip")
    $values += ,@("$openWith\SupportedTypes", ".zip", "")
    $values += ,@("$openWith\shell\open\command", "", "$q$gui$q view -- $q%1$q")

    Write-Host "This adds right-click entries, for your Windows user only:"
    Write-Host "  on files and folders, one or many:  Pack with Kitsune Zip  (all of them into ONE zip)"
    Write-Host "  on a .zip:  Look inside, Unpack, Check for damage with Kitsune Zip"
    Write-Host "  and Kitsune Zip is offered under 'Open with' for .zip files."
    Write-Host "'Check for damage' looks for broken contents. It is not a virus check."
    Write-Host "No administrator rights. The program that opens .zip files stays the same."
    Write-Host "Nothing is loaded into Explorer, and nothing keeps running."
    Write-Host "On Windows 11 they are under 'Show more options' (or Shift + right-click)."
    Write-Host "The entries point to: $gui"
    Write-Host "Entries of an earlier Kitsune Zip are replaced. menu_off.bat removes them all again."
    Write-Host ""
    $last = ""
    foreach ($v in $values) {
        if ($v[0] -ne $last) { Write-Host "HKCU\$classes\$($v[0])"; $last = $v[0] }
        $name = if ($v[1] -eq "") { "(Default)" } else { $v[1] }
        $text = if ($v[2] -eq "") { "(empty)" } else { $v[2] }
        Write-Host "    $($name.PadRight(16)) = $text"
    }
    Write-Host ""
    if ($dry) { Write-Host "Dry run: nothing was written."; exit 0 }
    $answer = Read-Host "Add these entries? (Y/N)"
    if ($answer -ne "y") { Write-Host "Nothing was changed."; exit 0 }
    Remove-Ours
    foreach ($v in $values) {
        $key = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey("$classes\$($v[0])")
        $key.SetValue($v[1], $v[2])
        $key.Close()
    }
    Write-Host "Done. The entries are on."
    exit 0
}

Write-Host "Removing only these keys (and what is inside them):"
foreach ($k in $ours) { Write-Host "  HKCU\$classes\$k" }
if ($dry) { Write-Host "Dry run: nothing was removed."; exit 0 }
Remove-Ours
Write-Host "Done. The Kitsune Zip entries are off."
