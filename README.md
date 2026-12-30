<p align="center"><img src="docs/fox.png" width="200" alt="Kitsune Zip: a little fox looking out of a zip bag"></p>

# Kitsune Zip

A small zip program for Windows. It packs files and folders into ordinary `.zip` files, unpacks them, checks them for damage, and
lets you look inside before you unpack. It is written in [Blood](https://github.com/anomalyco/blood), and a fox in a zip
bag shows how far it is.

**This is a new program in a young, pre-alpha language. Please do not let it hold your only copy of anything.**

## What it does

- **Right-click menu:** Pack (one or many files and folders into one zip), Unpack, Look inside and Check for damage. It is off until you switch it on, and it can be removed completely.
- **Look inside:** walk through the folders, sort, type to filter, unpack all or only what you select. Nothing is unpacked until you ask.
- **Careful with your files:** it never writes over an existing zip or into a folder with something in it. A new zip gets
  its name only after it was written and read back; a new folder only when every file in it is right.
- **Careful with strangers' zips:** names that lead outside the folder, fake sizes and damaged data refuse the whole
  zip. Windows' "from the internet" mark is passed on to the unpacked files.
- **Quiet:** no sounds, no advertising, no background process. It goes online only when you press Update: it then asks
  GitHub for the newest version number, and downloads and installs nothing. GitHub sees your internet address, as with
  any web page.

Zips over 4 GB, long paths, emoji and letters like æ, ø and å work, also in zips from 7-Zip. Older zips and those of Windows' own
`tar` need a guess, see "Honest limits".

## Install

1. Download `kitsunezip-VERSION-windows-x64.zip` from [Releases](https://github.com/NineTailFrame/kitsune-zip/releases).
2. Unpack it into a folder of its own that can stay where it is.
3. For the right-click menu: double-click `menu_on.bat`, read what it shows, answer Y. It needs no administrator rights
   and changes only your own user's settings. On Windows 11 the entries are under "Show more options".
   "Check for damage" finds broken contents; it is not a virus check.

You can also drag files onto `kitsunezip.exe`, or use it in a terminal:

    kitsunezip pack OUT.zip SOURCE...      kitsunezip test IN.zip
    kitsunezip unpack IN.zip NEWFOLDER     kitsunezip list IN.zip

`README.txt` in the download explains everything else.

**Remove it:** double-click `menu_off.bat`, then delete the folder. Files you opened by double-click in the list are in
`%TEMP%\KitsuneZip`; you can delete that folder too.

### Windows will warn you

The program is not signed, so Windows does not know it and may show "Windows protected your PC". That warning is right to
be careful. Compare the SHA-256 of your download with the one on the release page before you decide:

    Get-FileHash .\kitsunezip-VERSION-windows-x64.zip

If you would rather not trust a program from strangers, build it yourself (below).

## Honest limits

- Needs 64-bit Windows 10 (version 1607) or later on an Intel or AMD processor. So far it was only tested on Windows 11.
- Not reviewed by many people, and not signed.
- `.zip` only, with the ordinary methods (Stored and Deflate). No passwords, no `.7z`, no `.rar`, no split zips.
- Not for backups of Windows or of installed programs: permissions, attributes (read-only, hidden) and extra data streams
  are not kept, and links are skipped. Dates are kept to the second; dates before 1696 or after 2234 are not kept (they come back as 1901 or 2038).
- **Names in some zips are a guess.** Older zips, and those of Windows' `tar`, often do not say how letters like å, ž or я are
  stored. Kitsune Zip then guesses: as UTF-8 when all such names in the zip can be read that way, else the way your PC does.
  The guess can be wrong, above all for zips from a PC with another language setting. Whenever it guesses, a note says so:
  look at those names. This is only about names, not contents. A name whose letters cannot be read at all refuses the whole
  zip. (Windows' `tar` also stores some letters as others, ø as o for example; no program can bring those back.)
- One name can have 255 characters in Windows. If a zip or folder would get a longer name, the name is cut.
- It is not a virus scanner.
- After unpacking, files are not forced to disk one by one: after a power cut right then, unpack again.
- **7-Zip is better** at small sizes (its zips are a little smaller, its own `.7z` format clearly smaller), knows many
  more formats and passwords, uses less processor time on very many tiny files, and has years of use behind it.

We make no speed claims yet: our measurements were taken on a PC that was busy with other work.

## Build it yourself

You need Windows, [Blood](https://github.com/anomalyco/blood/releases) 0.0.26, Clang/LLVM 23, the Visual Studio 2022 Build
Tools with C++ and a Windows SDK, and Python 3.11 or later. Then:

    powershell -ExecutionPolicy Bypass -File build.ps1 -Test
    python tests\run_tests.py out\kitsunezip.exe

`build.ps1 -?` and the first lines of the file show how to name the tools when they are not on your PATH. The result is
in `out`. With the same versions of all tools, the programs should come out byte for byte as in the release.

| Folder | |
|---|---|
| `src` | the program and its unit tests (`blood test`) |
| `app` | menu scripts and the README of the download |
| `assets` | icon and fox pictures, with the drawings (`svg`) |
| `tools` | last build step: icon, pictures, Windows settings Blood has no option for |
| `tests` | round trips and hostile archives against the finished program |

## Who made this

Nine Tail Frame: one human with AI helpers. The human decided what it should be and tried it; the AI helpers wrote the
code, drew the fox and checked each other's work. Found a problem? Open an issue, or for security see
[SECURITY.md](SECURITY.md).

MIT License, see [LICENSE](LICENSE). Notices for the parts by others: [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
