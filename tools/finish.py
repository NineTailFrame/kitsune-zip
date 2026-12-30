"""The last build step: things the Blood compiler has no option for (Blood 0.0.26).

    python tools/finish.py RAW.exe OUT_FOLDER VERSION

Writes OUT_FOLDER/kitsunezip.exe (for the terminal) and OUT_FOLDER/kitsunezipw.exe (the same program without a
console window). It adds the icon, the fox pictures of the progress window and the modern look of buttons and
lists, fills in the file properties, and sets that linked DLLs load from the System32 folder only. Needs Windows; no extra Python packages.
"""
import ctypes, ctypes.wintypes as wt, os, shutil, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RT_BITMAP, RT_ICON, RT_GROUP_ICON, RT_VERSION, RT_MANIFEST = 2, 3, 14, 16, 24
k = ctypes.WinDLL("kernel32", use_last_error=True)
k.BeginUpdateResourceW.restype = wt.HANDLE
k.BeginUpdateResourceW.argtypes = [wt.LPCWSTR, wt.BOOL]
k.UpdateResourceW.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, wt.WORD, ctypes.c_void_p, wt.DWORD]
k.EndUpdateResourceW.argtypes = [wt.HANDLE, wt.BOOL]
k.LoadLibraryExW.restype = wt.HMODULE
k.LoadLibraryExW.argtypes = [wt.LPCWSTR, wt.HANDLE, wt.DWORD]
k.FreeLibrary.argtypes = [wt.HMODULE]
ENUM = ctypes.WINFUNCTYPE(wt.BOOL, wt.HMODULE, ctypes.c_void_p, ctypes.c_void_p, wt.WORD, ctypes.c_void_p)
k.EnumResourceLanguagesW.argtypes = [wt.HMODULE, ctypes.c_void_p, ctypes.c_void_p, ENUM, ctypes.c_void_p]


def need(ok, what):
    if not ok:
        raise SystemExit(f"finish.py: {what} (Windows error {ctypes.get_last_error()})")


def languages(exe, kind):
    """The languages under which resource number 1 of this kind is filed."""
    found = []
    module = k.LoadLibraryExW(exe, None, 2)
    need(module, "cannot open the program")
    k.EnumResourceLanguagesW(module, kind, 1, ENUM(lambda m, t, n, language, p: found.append(language) or True), None)
    k.FreeLibrary(module)
    return found


def modern_manifest(exe):
    """The program's own manifest plus Common-Controls 6, and the language it is filed under."""
    blob = open(exe, "rb").read()
    a = blob.find(b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>')
    z = blob.find(b"</assembly>", a)
    need(a > 0 and z > a, "no manifest found")
    text = blob[a:z]
    if b"Common-Controls" not in text:
        text += (b'  <dependency><dependentAssembly><assemblyIdentity type="win32" name="Microsoft.Windows.Common-Controls" '
                 b'version="6.0.0.0" processorArchitecture="*" publicKeyToken="6595b64144ccf1df" language="*"/></dependentAssembly></dependency>\n')
    found = languages(exe, RT_MANIFEST)
    need(len(found) == 1, f"expected one manifest, found {len(found)}")
    return text + b"</assembly>", found[0]


def file_properties(version):
    """What Windows shows under Properties, Details, and in the Task Manager. Both programs carry the same
    text, also the original name: the second one is a copy of kitsunezip.exe with one switch changed."""
    numbers = ([int(n) for n in version.split(".")] + [0, 0, 0])[:4]

    def block(key, value=b"", length=0, kind=0, inside=()):
        b = struct.pack("<HHH", 0, length, kind) + (key + "\0").encode("utf-16-le")
        b += b"\0" * (-len(b) % 4) + value
        for part in inside:
            b += b"\0" * (-len(b) % 4) + part
        return struct.pack("<H", len(b)) + b[2:]

    texts = {"FileDescription": "Kitsune Zip", "FileVersion": version, "InternalName": "kitsunezip",
             "OriginalFilename": "kitsunezip.exe", "ProductName": "Kitsune Zip", "ProductVersion": version}
    strings = [block(name, (text + "\0").encode("utf-16-le"), len(text) + 1, 1) for name, text in texts.items()]
    high, low = numbers[0] << 16 | numbers[1], numbers[2] << 16 | numbers[3]
    fixed = struct.pack("<13I", 0xFEEF04BD, 0x10000, high, low, high, low, 0x3F, 0, 0x40004, 1, 0, 0, 0)
    return block("VS_VERSION_INFO", fixed, len(fixed), 0, (
        block("StringFileInfo", kind=1, inside=[block("040904B0", kind=1, inside=strings)]),
        block("VarFileInfo", kind=1, inside=[block("Translation", struct.pack("<HH", 0x409, 1200), 4)])))


def rle8(path):
    """A packed 8-bit picture, run-length compressed, from an 8-bit BMP file."""
    b = open(path, "rb").read()
    start = struct.unpack_from("<I", b, 10)[0]
    head = bytearray(b[14:54])
    wd, ht = struct.unpack_from("<ii", head, 4)
    need(struct.unpack_from("<H", head, 14)[0] == 8 and struct.unpack_from("<I", head, 16)[0] == 0 and ht > 0, f"{path}: not a plain 8-bit BMP")
    stride = (wd + 3) & ~3
    out = bytearray()
    for y in range(ht):
        row = b[start + y * stride:start + y * stride + wd]
        x = 0
        while x < wd:
            n = 1
            while x + n < wd and n < 255 and row[x + n] == row[x]:
                n += 1
            out += bytes((n, row[x]))
            x += n
        out += b"\0\0"
    out += b"\0\1"
    struct.pack_into("<I", head, 16, 1)  # BI_RLE8
    struct.pack_into("<I", head, 20, len(out))
    return bytes(head) + b[54:start] + bytes(out)


def resources(exe, version):
    manifest, language = modern_manifest(exe)
    old = languages(exe, RT_VERSION)
    h = k.BeginUpdateResourceW(exe, False)
    need(h, "cannot change the program")

    def put(kind, number, lang, data):
        need(k.UpdateResourceW(h, kind, number, lang, data, len(data)), f"resource {kind}/{number}")

    put(RT_MANIFEST, 1, language, manifest)
    for other in old:  # the compiler's own file properties
        need(k.UpdateResourceW(h, RT_VERSION, 1, other, None, 0), "old file properties")
    put(RT_VERSION, 1, 0x409, file_properties(version))
    ico = open(os.path.join(ROOT, "assets", "kitsunezip.ico"), "rb").read()
    _, kind, count = struct.unpack_from("<HHH", ico, 0)
    need(kind == 1 and count > 0, "kitsunezip.ico is not an icon")
    group = struct.pack("<HHH", 0, 1, count)
    for i in range(count):
        w, hgt, colors, res, planes, bits, size, off = struct.unpack_from("<BBBBHHII", ico, 6 + 16 * i)
        put(RT_ICON, i + 1, 0, ico[off:off + size])
        group += struct.pack("<BBBBHHIH", w, hgt, colors, res, planes, bits, size, i + 1)
    put(RT_GROUP_ICON, 1, 0, group)
    for si, scale in enumerate((100, 125, 150, 200)):
        for ti, theme in enumerate(("light", "dark")):
            for st, state in enumerate(("awake", "asleep", "stopped")):
                put(RT_BITMAP, 100 + si * 100 + ti * 10 + st, 0, rle8(os.path.join(ROOT, "assets", "pictures", f"a_{state}_{theme}_{scale}.bmp")))
    need(k.EndUpdateResourceW(h, False), "cannot save the resources")


def system32_only(exe):
    """DependentLoadFlags = LOAD_LIBRARY_SEARCH_SYSTEM32: a DLL planted beside the program is not loaded."""
    pe = bytearray(open(exe, "rb").read())
    at = struct.unpack_from("<I", pe, 0x3C)[0]
    opt = at + 24
    need(pe[at:at + 4] == b"PE\0\0" and struct.unpack_from("<H", pe, opt)[0] == 0x20B, "not a 64-bit program")
    sections, optsize = struct.unpack_from("<H", pe, at + 6)[0], struct.unpack_from("<H", pe, at + 20)[0]
    rva = struct.unpack_from("<I", pe, opt + 112 + 8 * 10)[0]
    for i in range(sections):
        vsize, vaddr, rsize, raw = struct.unpack_from("<IIII", pe, opt + optsize + 40 * i + 8)
        if rva and vaddr <= rva < vaddr + max(vsize, rsize):
            lc = raw + rva - vaddr
            need(struct.unpack_from("<I", pe, lc)[0] >= 0x50, "load configuration too short")
            struct.pack_into("<H", pe, lc + 0x4E, 0x800)
            open(exe, "wb").write(pe)
            return opt + 68  # where the subsystem is written
    raise SystemExit("finish.py: no load configuration")


raw, out, version = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
os.makedirs(out, exist_ok=True)
exe, windowed = os.path.join(out, "kitsunezip.exe"), os.path.join(out, "kitsunezipw.exe")
shutil.copyfile(raw, exe)
resources(exe, version)
subsystem = system32_only(exe)
data = bytearray(open(exe, "rb").read())
need(struct.unpack_from("<H", data, subsystem)[0] == 3, "expected a console program")
struct.pack_into("<H", data, subsystem, 2)
open(windowed, "wb").write(data)
print("written:", exe, "and", windowed)
