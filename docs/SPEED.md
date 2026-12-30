# Speed test, 30 December 2026

Kitsune Zip 0.9.1, 7-Zip 26.02 with default settings (.zip) and the zip that is built into Windows Explorer. Median of 2 to 5 runs, times in seconds, smaller is better.

| Test files | Kitsune Zip: pack / unpack | 7-Zip: pack / unpack | Windows Explorer: pack / unpack | Zip size: Kitsune / 7-Zip / Explorer |
|---|---:|---:|---:|---:|
| Many small files (5,000 files, 91 MB) | 0.69 / 0.70 | 1.15 / 3.47 | 5.66 / 26.0 | 20.4 / 20.3 / 20.9 MB |
| Mixed folder (865 files, 616 MB) | 1.60 / 0.36 | 5.18 / 3.26 | 20.7 / 9.27 | 355.0 / 351.1 / 359.2 MB |
| Already compressed files (123 files, 502 MB) | 0.87 / 0.16 | 2.21 / 0.59 | 14.8 / 4.63 | 500.8 / 500.8 / 501.1 MB |
| One big file (4,400 MB) | 12.2 / 7.13 | 271 / 15.5 | 166 / 33.1 | 2767.3 / 2746.1 / 2768.6 MB |

Against the zip in Windows Explorer, Kitsune Zip was faster in all of these tests when packing and was faster in all of these tests when unpacking.
Against 7-Zip with default settings, Kitsune Zip was faster in all of these tests when packing and was faster in all of these tests when unpacking.
It uses several processor cores at once. Counted in processor seconds it did not need more work than 7-Zip in these tests.
While packing the mixed folder it had at most 64 MB of memory in use (7-Zip 256 MB, Explorer zip 52 MB). It needed more memory than 7-Zip when packing: one big file 50 MB against 30 MB. While unpacking it had at most 26 MB in use (7-Zip 17 MB, Explorer 47 MB).
7-Zip can also be told to be fast (-mx=1). Then packing the mixed folder took it 1.85 s and the many small files 0.75 s; Kitsune Zip took 1.60 s and 0.69 s. The zips of that setting were 362.6 MB and 21.6 MB.
Its packing times include forcing the new zip to the disk and reading all of it back as a check.

**7-Zip is better at:** smaller zips (mixed folder: ours is 1.1 % larger); much smaller archives in its own .7z format (mixed folder: 285.8 MB, our zip 355.0 MB); many more formats, passwords and settings; and it has been tested by very many people for decades. Kitsune Zip is new and only does plain .zip.

**With Windows Defender on** (measured later the same day with version 0.9.2, same PC, median of 3 runs, only this one test): unpacking the 5,000 small files took Kitsune Zip 0.8 s and Windows Explorer 40.1 s. 7-Zip was not measured that way.

Measured with version 0.9.1. Version 0.9.2 makes the same zips byte for byte; what it adds is opening the zips Windows makes of very big files (method Deflate64).

Measured on one PC (Intel(R) Core(TM) i7-8700K CPU @ 3.70GHz, 32 GB memory, NVMe disk, Microsoft Windows 11 Home 26H2, Defender real-time protection off). Yours will give other numbers.
