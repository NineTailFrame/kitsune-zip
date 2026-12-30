Kitsune Zip 0.9.2 - a small zip program for Windows
==============================================

What it does: packs files and folders into ordinary .zip files, unpacks them, checks them for damage and lists them.
Windows, 7-Zip and others can open what it makes.

LOOK INSIDE
  Double-click is not taken over. Right-click a .zip: "Look inside with Kitsune Zip" (or "Open with"), or drag
  one .zip onto kitsunezip.exe. A list opens: walk into folders (Enter, double-click; Backspace goes up), click
  a column to sort, just type to filter (Esc clears). Nothing is unpacked until you ask.
    Unpack all        -> a new folder beside the zip (a warning or a problem shows in a box)
    Unpack selected   -> a new folder "name (selection)" beside the zip. If one of the chosen items cannot be
                         unpacked, nothing is: a box names it, take it out of the selection and try again.
    Check for damage  -> every file is read and compared with its checksum; damaged files are named
    Double-click a file -> only that file is unpacked, to a new folder below your temporary folder
                           (%TEMP%\KitsuneZip), and shown in Explorer. It is NOT opened or run.
                           Windows does not clear that folder by itself.
    Stop              -> shows while a job runs. It, closing the list or closing the fox picture ends the job;
                         nothing half-unpacked is left. One job runs at a time.
    About / Update    -> the version; Update asks GitHub for a newer one only when you press it, and
                         offers to open the download page in your browser. Nothing about you or your
                         files is sent (GitHub sees your internet address, as with any web page), and
                         nothing is downloaded or installed.
  If the zip is changed or replaced while the list is open, the window refuses: close it and open again.

THE PROGRESS PICTURE
  A fox in a zip bag shows the progress (20 stitches = 100 %). Awake while packing, asleep when done; the
  other way round when unpacking.
  From the right-click menu there is only the fox. It goes away by itself when all went well; the result of
  a check, a note, a warning or an error comes in a box afterwards. Closing the fox stops the job and leaves
  nothing half-done. If there is too much for a box, the box names a text file with all of it (in
  %TEMP%\KitsuneZip; Windows does not clear that folder by itself).
  After dragging, a text window shows beside the fox. The command line shows the text only.

RIGHT-CLICK MENU
  Double-click menu_on.bat once, read what it shows, answer Y. menu_off.bat removes it again.
  If the menu was on from an earlier version, run menu_on.bat again: then no text window opens any more.
  On Windows 11 the entries are under "Show more options" (or Shift + right-click).
    files and folders:   Pack with Kitsune Zip     -> ONE .zip with everything you selected, beside it
    .zip file:           Look inside with Kitsune Zip -> the list described above
                         Unpack with Kitsune Zip   -> a folder beside it
                         Check for damage with Kitsune Zip -> "No damage found", or which files are damaged
  "Check for damage" finds contents that broke, for example in a bad download. It is not a virus check.
  Packing several: select them, right-click one of them, Pack. There is no limit on how many.
    The name: one item gives its own name (photo.jpg -> photo.zip). Several give the name of the folder that the
    first of them is in (its files -> Holiday.zip, inside the folder Holiday); straight on a drive: Archive.zip.
    If that name is taken, it becomes "Holiday (2).zip". Nothing is written over.
    Search results can hold two items with the same name from different folders. A zip can hold it only once, so
    nothing is packed and a box names both.
    If anything selected is not an ordinary file or folder, or did not arrive, nothing is packed and a box says so.
  A .zip has no Pack entry. It goes by the item you right-click: to put a zip into a new zip together with other
  files, right-click one of the OTHER files. To pack only zips, drag them together onto kitsunezip.exe.
  Look inside, Unpack and Check for damage are for ONE selected zip.
  Nothing is loaded into Explorer and nothing keeps running: Windows starts the program for each click.
  Keep this folder where it is while the menu is on (after moving it, run menu_on.bat again).

OTHER WAYS
  Drag files or folders onto kitsunezip.exe (one .zip dropped alone is opened to look inside).
  In a terminal:  kitsunezip pack OUT.zip SOURCE...     kitsunezip unpack IN.zip NEWFOLDER
                  kitsunezip test IN.zip                kitsunezip list IN.zip
                  kitsunezip view IN.zip                kitsunezip version | update
  Options: --level 0..9 (6)  --threads 1..32 (6)  --with-folder  --no-verify  --force-space
           --allow-large  --quiet   --  (everything after it is a file name)

WHAT IT PROMISES
  It never writes over an existing zip or into a folder with something in it; it picks "name (2)" instead.
  A zip gets its name only when it is written, flushed to disk and read back. An unpacked folder gets its name
  only when every file in it is right. A stopped or killed run therefore never looks finished; it may leave
  "...kitsunezip-partial-1234" behind, which you delete yourself (the next run in a terminal or from the
  menu tells you; jobs started from the list window do not).
  If a file cannot be read or changes while packing, the zip is called NAME.INCOMPLETE.zip and the missing
  files are listed. It needs 500 MB of free space beyond what it writes.
  The text window (after dragging) closes by itself after 3 seconds when all went well, and stays open otherwise.

FILES FROM STRANGERS
  A downloaded zip's "from the internet" mark is passed on to the unpacked files, so Windows still warns.
  Unsafe names (leading outside the folder, reserved names, very deep) refuse the whole archive.
  More than 1 GB and more than 100 times the zip's own size: it asks first (terminal: --allow-large).
  It is not a virus scanner. If your virus protection removes a file right after unpacking, you get an error
  that names it (see Windows Security, Protection history).
  Names with hidden text-direction characters (a trick that makes "photo...exe" look like "photo...png") are
  unpacked, but you are warned with the real ending. You are also told about an incomplete archive, an
  internet mark that could not be stored, times that could not be set and extra data in front.
  If another program swaps a folder for a link while unpacking, empty folders can appear elsewhere; files
  cannot. On drives that cannot report real paths this check is off.
  Hidden data between the files of a zip is not reported.

WHAT IT DOES NOT DO
  * No permissions: unpacked files get the normal ones of the folder; none are stored when packing.
  * No alternate data streams (extra hidden data attached to a file; only the "from the internet" mark is
    carried over when unpacking).
  * No file attributes: read-only, hidden, system and archive are not kept.
  * No passwords and no encryption: it cannot make or open protected zips.
  * No .rar, .7z, .tar or other formats: .zip only.

HONEST LIMITS - read these
  * Needs Windows 10 (version 1607) or later.
  * New program, written in a pre-alpha language, not reviewed by many. Do not let it hold your only copy.
  * Not for backups of Windows itself or of program installations (see above); times are kept to the nearest
    second. Links and junctions are skipped.
  * Dates from 1696 to 2234 are kept. Older ones come back as 1901, later ones as 2038, without a warning.
  * Names: zips made here mark their letters as UTF-8, so every program reads them right. In older zips and in
    those of Windows tar nothing says how letters outside plain English (rings, dots, accents, Greek, Russian)
    are stored. Kitsune Zip then guesses: as UTF-8 when all such names in the zip can be read that way, else
    the way this PC does. A guess can be wrong, above all for zips from a PC with another language setting.
    Whenever it guesses, a note says so (in the list window: below the list, and in a box after unpacking):
    look at those names. This is only about names, not contents. A name whose letters cannot be read at all
    refuses the whole zip.
  * One name can have 255 characters in Windows. If a zip or folder would get a longer one, the name is cut, and
    for a new zip a note says so.
  * Reads the zip methods Stored, Deflate and Deflate64 (Windows uses the last one for very big files);
    writes Stored and Deflate. No split archives, no self-extracting zips.
  * Unpacked files are not individually forced to disk: after a power cut just after unpacking, unpack again.
  * The zip is a little larger than 7-Zip's (under 2 percent); 7-Zip's own .7z format is clearly smaller.
  * Very many tiny files take more processor work than in 7-Zip (not more time).
  * One big file unpacks on one processor core.
  * An empty folder you name as the target is replaced: it keeps hidden/read-only, not its own permissions.
  * On FAT/exFAT sticks the internet mark cannot be stored; you get a warning.
  * Keep the program in a folder of its own.
  * Two program files that belong together: kitsunezip.exe (terminal, drag and drop) and
    kitsunezipw.exe (the same without a text window, used by the right-click menu and "Open with").
  * It makes no sounds of its own.
