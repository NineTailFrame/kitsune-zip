# Changelog

## 0.9.2

- Opens, checks and unpacks zips that Windows itself made of very big files. Windows uses the method Deflate64 there, and
  0.9.1 refused it with "unsupported compression method 9". Packing did not change

## 0.9.1

- Right-click with several files and folders selected: "Pack with Kitsune Zip" makes one zip with all of them, with
  no limit on how many. Two items with the same name from different folders are named and nothing is packed
- "Test with Kitsune Zip" is now called "Check for damage with Kitsune Zip". It says "No damage found" with the
  number of files, or names every damaged file instead of only the first. The command is still `test`
- A `.zip` no longer has a "Pack" entry of its own
- Run `menu_on.bat` again after updating; it replaces the older entries. `menu_off.bat` removes old and new ones

## 0.9.0

- Pack, unpack, test and list ordinary `.zip` files, also over 4 GB, with long paths and any letters in names
- Look inside a zip: folders, sorting, filter, unpack all or a selection
- Right-click menu that can be switched on and removed
- Progress picture with the fox
- Update button that only looks on GitHub when pressed
- Runs on any 64-bit Intel or AMD processor that Windows 10 supports, without the Visual C++ runtime
