"""Tests of the finished program: round trips and hostile archives. Uses only a temporary folder.

    python tests/run_tests.py out/kitsunezip.exe [--quick] [--threads N]

Compares contents (SHA-256), folders and dates after packing and unpacking, with Python's zipfile and, when it is
installed, 7-Zip as the second opinion. --quick runs 60 instead of 600 random damages.
The unit tests are separate: run "blood test" in src.
"""
import argparse, ctypes, hashlib, os, random, shutil, struct, subprocess, sys, tempfile, time, zipfile, zlib

ap = argparse.ArgumentParser()
ap.add_argument("exe")
ap.add_argument("--quick", action="store_true")
ap.add_argument("--threads", default="2")
ap.add_argument("--seed", type=int, default=1)
args = ap.parse_args()
EXE = os.path.abspath(args.exe)
SEVEN = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "7-Zip", "7z.exe")
TOP = tempfile.mkdtemp(prefix="kitsunezip_tests_")
FLAGS = subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW
failed = passed = 0


def say(ok, text):
    global failed, passed
    failed, passed = failed + (not ok), passed + bool(ok)
    print("PASS" if ok else "FAIL", text, flush=True)


def long(p):
    return "\\\\?\\" + os.path.abspath(p)


def rm(p):
    assert os.path.abspath(p).lower().startswith(TOP.lower() + os.sep), p
    if os.path.isdir(p):
        shutil.rmtree(long(p))
    elif os.path.exists(p):
        os.remove(p)


def run(op, *a):
    r = subprocess.run([EXE, op, "--threads", args.threads, "--", *a] if op != "version" else [EXE, op],
                       capture_output=True, timeout=120, creationflags=FLAGS, stdin=subprocess.DEVNULL)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace").strip()


def tree(root):
    files, folders = {}, set()
    base = long(root)
    for r, ds, fs in os.walk(base):
        folders.update(os.path.normpath(os.path.join(os.path.relpath(r, base), d)) for d in ds)
        for f in fs:
            p = os.path.join(r, f)
            with open(p, "rb") as h:
                files[os.path.normpath(os.path.join(os.path.relpath(r, base), f))] = (hashlib.file_digest(h, "sha256").hexdigest(), os.path.getmtime(p))
    return files, folders


def same(a, b, text, dates=True):
    (fa, da), (fb, db) = a, b
    wrong = [n for n in fa if n not in fb or fa[n][0] != fb[n][0]] + [n for n in fb if n not in fa] + sorted(da ^ db)
    drift = max((abs(fa[n][1] - fb[n][1]) for n in fa if n in fb), default=0)
    say(not wrong and (not dates or drift <= 2), f"{text}: {len(fa)} files, {len(da)} folders, {len(wrong)} wrong" + (f", dates within {drift:.1f} s" if dates else "") + "".join("\n     " + ascii(n) for n in wrong[:5]))


# --- round trips -----------------------------------------------------------------------------------------------
def make_data(d):
    rng = random.Random(7)
    words = "alpha beta gamma delta epsilon zeta eta theta iota kappa".split()
    os.makedirs(os.path.join(d, "empty folder"))
    os.makedirs(os.path.join(d, "tiny"))
    named = os.path.join(d, "bl\u00e5b\u00e6r \u00e6\u00f8\u00e5")
    os.makedirs(named)
    deep = os.path.join(d, *[f"long_folder_name_{i}_abcdefghijklmnopqrstuvwxyz" for i in range(7)])
    os.makedirs(long(deep))
    text = " ".join(rng.choice(words) for _ in range(400_000)).encode()
    items = {"empty.txt": b"", "one.txt": b"x", "text.txt": text, "random.bin": rng.randbytes(9_000_001), "zeros.bin": bytes(12_000_000)}
    for n in (1 << 20, 4 << 20):
        for off in (-1, 0, 1):
            items[f"edge_{n + off}.bin"] = (text * 3)[:n + off - 1000] + rng.randbytes(1000)
    items.update({os.path.join(named, n): n.encode() for n in ("\u00e6\u00f8\u00e5.txt", "smile \U0001F600.txt", "\u65e5\u672c\u8a9e.txt", "e\u0301.txt", "\u00e9.txt")})
    items.update({os.path.join("tiny", f"{i:04}.txt"): " ".join(rng.choice(words) for _ in range(rng.randrange(40))).encode() for i in range(1000)})
    items[os.path.join(deep, "at the end of a long path.txt")] = b"deep"
    for i, (n, b) in enumerate(items.items()):
        p = long(os.path.join(d, n))
        with open(p, "wb") as f:
            f.write(b)
        # in January, away from a clock change: a plain zip date cannot tell the two halves of that night apart
        os.utime(p, (1_610_700_000 + i * 61,) * 2)


def round_trips():
    d = os.path.join(TOP, "data")
    make_data(d)
    before = tree(d)
    for level in "0", "1", "6", "9":
        z, o = os.path.join(TOP, f"l{level}.zip"), os.path.join(TOP, "o")
        r = subprocess.run([EXE, "pack", "--level", level, "--threads", args.threads, z, d], capture_output=True, creationflags=FLAGS, stdin=subprocess.DEVNULL)
        say(r.returncode == 0, f"level {level}: pack, {os.path.getsize(z) if os.path.exists(z) else 0} bytes")
        say(run("test", z)[0] == 0, f"level {level}: test")
        say(run("unpack", z, o)[0] == 0, f"level {level}: unpack")
        same(before, tree(o), f"level {level}: round trip")
        rm(o)
        with zipfile.ZipFile(z) as a:
            say(a.testzip() is None, f"level {level}: Python's zipfile reads every file")
            if level == "6":
                a.extractall(long(o))
                same(before, tree(o), "packed here, unpacked by Python", dates=False)
                rm(o)
        if os.path.exists(SEVEN):
            r = subprocess.run([SEVEN, "t", z], capture_output=True, creationflags=FLAGS, stdin=subprocess.DEVNULL)
            say(r.returncode == 0, f"level {level}: 7-Zip accepts it")
    say(tree(d) == before, "the originals are unchanged")
    makers = {"Python": None}
    if os.path.exists(SEVEN):
        makers["7-Zip with Deflate64"] = lambda z: subprocess.run([SEVEN, "a", "-tzip", "-mm=Deflate64", "-mmt" + args.threads, z, "."], cwd=d, capture_output=True, creationflags=FLAGS, stdin=subprocess.DEVNULL, check=True)
        makers["7-Zip"] = lambda z: subprocess.run([SEVEN, "a", "-tzip", "-mmt" + args.threads, z, "."], cwd=d, capture_output=True, creationflags=FLAGS, stdin=subprocess.DEVNULL, check=True)
    for who, make in makers.items():
        z, o = os.path.join(TOP, f"by_{who}.zip"), os.path.join(TOP, "o")
        if who == "Python":
            with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as a:
                base = long(d)
                for r, ds, fs in os.walk(base):
                    for n in ds + fs:
                        a.write(os.path.join(r, n), os.path.normpath(os.path.join(os.path.relpath(r, base), n)))
        else:
            make(z)
        say(run("unpack", z, o)[0] == 0, f"unpack a zip made by {who}")
        same(before, tree(o), f"packed by {who}, unpacked here")
        rm(o)
    z, o = os.path.join(TOP, "d64.zip"), os.path.join(TOP, "o")
    with open(z, "wb") as f:
        f.write(build([entry("a.txt"), entry("stored blocks.bin", RAND, 9), entry("long copy.txt", b"x" * 65539, 9, comp=LONG_COPY), entry("empty.txt", b"", 9), entry("c.bin", RAND[:500], 0)]))
    code, text = run("unpack", z, o)
    say(code == 0 and {n: h for n, (h, _) in tree(o)[0].items()} == {n: hashlib.sha256(b).hexdigest() for n, b in {"a.txt": b"hello world " * 20, "stored blocks.bin": RAND, "long copy.txt": b"x" * 65539, "empty.txt": b"", "c.bin": RAND[:500]}.items()}, f"Deflate64 beside Stored and Deflate {ascii(text)[:200] if code else ''}")
    rm(o)
    rm(d)


# --- hostile and damaged archives ------------------------------------------------------------------------------
def entry(name, data=b"hello world " * 20, method=8, **o):
    name = name.encode("utf-8") if isinstance(name, str) else name
    if method == 8:
        c = zlib.compressobj(6, zlib.DEFLATED, -15)
        comp = c.compress(data) + c.flush()
    elif method == 9:  # Deflate64: stored blocks are enough here
        parts = [data[i:i + 65535] for i in range(0, len(data), 65535)] or [b""]
        comp = b"".join(struct.pack("<BHH", i == len(parts) - 1, len(p), len(p) ^ 0xFFFF) + p for i, p in enumerate(parts))
    else:
        comp = data
    return dict(name=name, comp=o.get("comp", comp), method=method, crc=o.get("crc", zlib.crc32(data)),
                usize=o.get("usize", len(data)), csize=o.get("csize", len(o.get("comp", comp))),
                lname=o.get("lname", name), lho=o.get("lho"))


def build(entries, count=None, cd_shift=0):
    body, cd = b"", b""
    for e in entries:
        lho = len(body) if e["lho"] is None else e["lho"]
        if e["lho"] is None:
            body += struct.pack("<IHHHHHIIIHH", 0x04034B50, 20, 0x800, e["method"], 0, 33, e["crc"],
                                e["csize"] & 0xFFFFFFFF, e["usize"] & 0xFFFFFFFF, len(e["lname"]), 0) + e["lname"] + e["comp"]
        cd += struct.pack("<IHHHHHHIIIHHHHHII", 0x02014B50, 20, 20, 0x800, e["method"], 0, 33, e["crc"],
                          e["csize"] & 0xFFFFFFFF, e["usize"] & 0xFFFFFFFF, len(e["name"]), 0, 0, 0, 0, 0, lho) + e["name"]
    n = len(entries) if count is None else count
    return body + cd + struct.pack("<IHHHHIIH", 0x06054B50, 0, 0, n, n, len(cd), len(body) + cd_shift, 0)


BIG = (b"the quick brown fox jumps over the lazy dog\n" * 200000)  # 8.8 MB, takes the streaming path
RAND = random.Random(5).randbytes(5_000_000)
good = entry("ok.txt")
LONG_COPY = bytes.fromhex("ab18fdff0700")  # Deflate64: an x, then one copy of 65,538 bytes


def with_bad(*bad):
    return build([good, *bad])


cases = {
    "cut_tail": build([good, entry("b.txt")])[:-10],
    "cut_half": (lambda z: z[: len(z) // 2])(build([good, entry("b.bin", RAND, 0)])),
    "cut_front": build([good, entry("b.txt")])[7:],
    "empty_file": b"",
    "garbage": RAND[:3000],
    "crc_small": with_bad(entry("b.txt", crc=123)),
    "crc_stored": with_bad(entry("b.txt", method=0, crc=123)),
    "crc_big_stream": with_bad(entry("b.txt", BIG, crc=123)),
    "flipped_data": with_bad(entry("b.txt", BIG, comp=(lambda c: c[:1000] + bytes([c[1000] ^ 255]) + c[1001:])(entry("x", BIG)["comp"]))),
    "dotdot": with_bad(entry("../x.txt")),
    "dotdot_deep": with_bad(entry("a/../../x.txt")),
    "dotdot_backslash": with_bad(entry("..\\x.txt")),
    "drive": with_bad(entry("C:\\x.txt")),
    "drive_slash": with_bad(entry("C:/x.txt")),
    "absolute": with_bad(entry("/x.txt")),
    "unc": with_bad(entry("//server/share/x.txt")),
    "ads": with_bad(entry("ok.txt:stream")),
    "con": with_bad(entry("CON")),
    "nul_ext": with_bad(entry("sub/nul.txt")),
    "com1_space": with_bad(entry("COM1 .log")),
    "trailing_dot": with_bad(entry("evil.")),
    "trailing_space_dir": with_bad(entry(".. /x")),
    "control_char": with_bad(entry("a\x01b")),
    "nul_byte": with_bad(entry("a\x00b")),
    "bad_utf8": with_bad(entry(b"\xff\xfe.txt")),
    "size_too_small": with_bad(entry("b.txt", usize=10)),
    "size_too_big": with_bad(entry("b.txt", usize=100000)),
    "size_small_big_stream": with_bad(entry("b.txt", BIG, usize=5_000_000)),
    "size_zero_lie": with_bad(entry("b.txt", usize=0)),
    "size_big_big_stream": with_bad(entry("b.txt", BIG, usize=len(BIG) + 1000)),
    "size_4g_lie": with_bad(entry("b.txt", usize=0xFFFFFFFE)),
    "stored_size_lie": with_bad(entry("b.txt", method=0, usize=5)),
    "csize_lie_short": with_bad(entry("b.txt", csize=4)),
    "csize_lie_long": with_bad(entry("b.txt", csize=0x7FFFFFFF)),
    "stream_trailing_junk": with_bad(entry("b.txt", BIG, comp=entry("x", BIG)["comp"] + b"junkjunkjunk")),
    "small_trailing_junk": with_bad(entry("b.txt", comp=entry("x")["comp"] + b"junk")),
    "overlap_same": with_bad(entry("b.txt", lho=0)),
    "overlap_nested": (lambda: build([entry("a.bin", build([entry("inner")])[:80], 0), entry("inner", lho=36)]))(),
    "dup_name": with_bad(entry("ok.txt")),
    "dup_case": with_bad(entry("OK.TXT")),
    "file_and_dir": with_bad(entry("ok.txt/x")),
    "name_mismatch": with_bad(entry("b.txt", lname=b"c.txt")),
    "count_too_low": build([good, entry("b.txt")], count=1),
    "count_too_high": build([good, entry("b.txt")], count=9000),
    "cd_offset_wrong": build([good], cd_shift=1),
    "deflate64_crc": with_bad(entry("b.txt", RAND[:200000], 9, crc=123)),
    "deflate64_cut": with_bad(entry("b.txt", RAND[:200000], 9, comp=entry("x", RAND[:200000], 9)["comp"][:-7])),
    "deflate64_junk": with_bad(entry("b.txt", RAND[:200000], 9, comp=entry("x", RAND[:200000], 9)["comp"] + b"junk")),
    "deflate64_too_long": with_bad(entry("b.txt", RAND[:200000], 9, usize=199999)),
    "deflate64_too_short": with_bad(entry("b.txt", RAND[:200000], 9, usize=200001)),
    "deflate64_bomb": with_bad(entry("b.txt", b"x" * 65539, 9, comp=LONG_COPY, usize=100)),
    "deflate64_far_back": with_bad(entry("b.txt", b"", 9, comp=bytes.fromhex("030200"), usize=3)),
    "method_bzip2": with_bad(entry("b.txt", method=12)),
    "late_failure": build([good, *[entry(f"d/{i}.txt") for i in range(600)], entry("d/zz.txt", crc=1)]),
    "long_component": with_bad(entry("x" * 300)),
}


def left(d):
    return sorted(os.path.relpath(os.path.join(r, n), long(d)) for r, ds, fs in os.walk(long(d)) for n in ds + fs)


def check(name, data):
    d = os.path.join(TOP, "bad", name)
    rm(d)
    os.makedirs(d)
    z = os.path.join(d, "a.zip")
    with open(z, "wb") as f:
        f.write(data)
    try:
        code, text = run("unpack", z, os.path.join(d, "target"))
        return code, run("test", z)[0], left(d), text
    except subprocess.TimeoutExpired:
        return "too long", "", [], ""


def hostile():
    for name, data in cases.items():
        code, _, rest, text = check(name, data)
        say(code == 1 and rest == ["a.zip"], f"refused, nothing left: {name} | {ascii(text)[:90]}")
    say(not any(os.path.exists(os.path.join(p, "x.txt")) for p in (TOP, os.path.dirname(TOP), os.path.join(TOP, "bad"))), "nothing written outside the target")
    k = os.path.join(TOP, "keep")
    os.makedirs(os.path.join(k, "full"))
    for n, b in (("full/mine.txt", b"mine"), ("arc.zip", b"mine"), ("g.zip", build([good]))):
        open(os.path.join(k, n), "wb").write(b)
    a, b = run("unpack", os.path.join(k, "g.zip"), os.path.join(k, "full"))[0], run("pack", os.path.join(k, "arc.zip"), os.path.join(k, "full"))[0]
    say(a == 1 and b == 1 and os.listdir(os.path.join(k, "full")) == ["mine.txt"] and open(os.path.join(k, "arc.zip"), "rb").read() == b"mine", "a full folder and an existing zip are left alone")


def raw_zip(entries):
    """entries: (name as bytes, contents, marked as UTF-8, made by, extra field). For names in old code pages."""
    body, cd = b"", b""
    for name, data, marked, system, extra in entries:
        mid = struct.pack("<HHHHHIIIHH", 20, 0x800 * marked, 0, 0, 33, zlib.crc32(data), len(data), len(data), len(name), len(extra))
        cd += struct.pack("<IBB", 0x02014B50, 20, system) + mid + struct.pack("<HHHII", 0, 0, 0, 0, len(body)) + name + extra
        body += struct.pack("<I", 0x04034B50) + mid + name + extra + data
    return body + cd + struct.pack("<IHHHHIIH", 0x06054B50, 0, 0, len(entries), len(entries), len(cd), len(body), 0)


WORDS = {  # language: (old code pages, words)
    "Czech": (("cp852", "cp1250"), "sout\u011b\u017e v\u011b\u017e b\u011b\u017eec nad\u011b\u017eda \u010f\xe1bel p\u0159\xedb\u011bh m\u011bs\xedc \u017elu\u0165ou\u010dk\xfd k\u016f\u0148 \xfap\u011bl \u010f\xe1belsk\xe9 \xf3dy \u0159e\u0159icha t\u011b\u017eba mno\u017estv\xed p\u0159\xedtel st\u0159edn\xed \u0161kola po\u010d\xedta\u010d \xfa\u010det smlouva v\xfdplata \xfanor \u010derven z\xe1\u0159\xed \u0159\xedjen dovolen\xe1 d\u011bti svatebn\xed fotografie p\u016fj\u010dka ze\u010f lo\u010f s\xed\u0165 ob\u011b\u017en\xedk st\u011b\u017eejn\xed"),
    "Slovak": (("cp852", "cp1250"), "s\xfa\u0165a\u017e \u010faleko \u013eahko m\xf4\u017ee\u0161 k\xf4\u0148 m\xe4siar v\xf4\u013ea \u0165a\u017ek\xfd v\xe4\u010d\u0161\xed d\u013a\u017eka v\u0155ba h\u013abka \u017eiados\u0165 \xfa\u010dtovn\xedctvo kr\xed\u017eovka \u0161\u0165astie p\xe4\u0165desiat december janu\xe1r j\xfal zmluva fakt\xfara die\u0165a svadobn\xe9 dedi\u010dstvo lo\u010f rozl\xfa\u010dka"),
    "Polish": (("cp852", "cp1250"), "za\u017c\xf3\u0142\u0107 g\u0119\u015bl\u0105 ja\u017a\u0144 \u015bcie\u017cka ksi\u0105\u017cka \u017ar\xf3d\u0142o \u017c\xf3\u0142w \u0142\xf3d\u017a wi\u0119kszo\u015b\u0107 \u015bwiadectwo umowa kwiecie\u0144 pa\u017adziernik wrzesie\u0144 zdj\u0119cia \u015blub dzi\u0119kuj\u0119 cze\u015b\u0107 pi\u0119\u015b\u0107 g\u0119\u015b w\u0105\u017c m\u0119\u017cczyzna ksi\u0119\u017cyc \u0107wiczenie \u017c\u0105danie sprzeda\u017c chrz\u0105szcz \u0142\u0105ka"),
    "Hungarian": (("cp852", "cp1250"), "\xe1rv\xedzt\u0171r\u0151 t\xfck\xf6rf\xfar\xf3g\xe9p szerz\u0151d\xe9s gy\u0171jtem\xe9ny esk\xfcv\u0151 k\xe9pek \xf6n\xe9letrajz sz\xe1mla janu\xe1r febru\xe1r m\xe1rcius \xe1prilis m\xe1jus j\xfanius j\xfalius sz\xfcl\u0151i \xe9rtekezlet b\xe9rjegyz\xe9k \u0151szi utaz\xe1s h\u0151s\xe9g \u0171rhaj\xf3 eg\xe9szs\xe9g\xfcgyi"),
    "Serbo-Croatian": (("cp852", "cp1250"), "\u017eetva \u0161e\u0161ir \u0111ak \u010da\u0161a \u0107evap\u010di\u0107i ljubi\u010dasta ra\u010dun ro\u0111endan vjen\u010danje travanj svibanj o\u017eujak sije\u010danj velja\u010da srpanj ku\u0107anstvo \u017eivotopis ra\u010dunalo sveu\u010dili\u0161te do\u017eivljaj \u0161t\u0107\u017e\u0111 \u0111ur\u0111evdan d\u017eep \u0161ljiva"),
    "Latvian": (("cp775", "cp1257"), "me\u017e\u0101 \u0161\u0101di gl\u0101\u017e\u0161\u0137\u016b\u0146u r\u016b\u0137\u012b\u0161i dz\u0113rum\u0101 \u010diepj balo\u017eu iek\u0161pus\u0113 l\u012bgums r\u0113\u0137ins fotogr\u0101fijas k\u0101zas janv\u0101ris j\u016bnijs j\u016blijs augusts decembr\u012b skait\u013ci \u0123imene \u0137irsis \u0146emt \u013coti \u0161\u0137\u0113rso\u0161ana \u017e\u0101v\u0113t\u0101ja"),
    "Lithuanian": (("cp775", "cp1257"), "\u012flinkdama fechtuotojo \u0161paga sublyk\u010diojusi pragr\u0119\u017e\u0117 apval\u0173 arb\u016bz\u0105 sutartis s\u0105skaita vestuv\u0117s bir\u017eelis rugpj\u016btis rugs\u0117jis \u017e\u0105sis \u0161eima \u0117jimas \u016bkis \u017eem\u0117lapis m\u0117nuo \u012fra\u0161as \u0105\u017euolas"),
    "Estonian": (("cp775", "cp1257"), "j\xe4\xe4\xe4\xe4r \xf5un \xf6\xf6 \u017e\xfcrii \u0161okolaad leping \xfc\xfcrileping pulmapildid t\xf6\xf6tasu k\xf6\xf6giviljad m\xf5\xf5tmine m\xe4rts juuni detsember k\xfc\xfcnlad"),
    "Danish": (("cp850", "cp1252"), "r\xf8dgr\xf8d fl\xf8de bl\xe5b\xe6r \xe6r\xf8 \xf8l F\xe5 \xe5rsopg\xf8relse l\xf8nseddel k\xf8bekontrakt b\xf8rnehave \xe6blekage sm\xf8rrebr\xf8d p\xe5ske s\xf8\xf8re h\xf8fligt \xe5rhus \xe6\xf8\xe5 \xd8sterbro"),
    "Danish without \xf8": (("cp437",), "f\xe5 bl\xe5b\xe6r p\xe5ske \xe6ble \xe5rsag tr\xe6 \xc5rhus \xc5lborg \xe6\xe5"),
    "German": (("cp437", "cp850", "cp1252"), "M\xfcller Gr\xf6\xdfe Stra\xdfe \xdcbung \xd6l \xc4rger s\xfc\xdf F\xfc\xdfe Ma\xdf Fu\xdfg\xe4nger Vertr\xe4ge Hochzeitsfotos M\xe4rz Lohnb\xfcro Gem\xe4\xdf M\xe4uschen \xc4pfel \xd6lf\xe4sser Pr\xfcfungsergebnisse Gr\xfc\xdfe"),
    "French": (("cp437", "cp850", "cp1252"), "\xe9t\xe9 gar\xe7on No\xebl for\xeat ch\xe2teau o\xf9 \xeele h\xf4pital \xe9l\xe8ve d\xe9j\xe0 ao\xfbt cr\xeape na\xeff re\xe7u"),
    "Icelandic": (("cp850", "cp1252"), "ni\xf0\xe1 \xfej\xf3\xf0 \xe6\xf0i \xf6\xf0rum \xedsland \xfalfur \xfdmis g\xf6ngut\xfar br\xfa\xf0kaup samningur \xde\xf3r\xf0ur"),
    "Russian": (("cp866",), "\u0434\u043e\u0433\u043e\u0432\u043e\u0440 \u0441\u0447\u0451\u0442 \u0441\u0432\u0430\u0434\u044c\u0431\u0430 \u0444\u043e\u0442\u043e\u0433\u0440\u0430\u0444\u0438\u0438 \u044f\u043d\u0432\u0430\u0440\u044c \u0444\u0435\u0432\u0440\u0430\u043b\u044c \u043e\u0442\u0447\u0451\u0442 \u0437\u0430\u0440\u043f\u043b\u0430\u0442\u0430 \u0441\u044a\u0451\u043c\u043a\u0430 \u043e\u0431\u044a\u044f\u0432\u043b\u0435\u043d\u0438\u0435 \u0451\u043b\u043a\u0430 \u044e\u0431\u0438\u043b\u0435\u0439 \u043f\u0440\u0438\u0432\u0435\u0442 \u041c\u043e\u0441\u043a\u0432\u0430 \u0449\u0443\u043a\u0430 \u044f\u0449\u0438\u043a \u044d\u0445\u043e \u0420\u0415\u0417\u042e\u041c\u0415 \u0416\u0443\u0440\u043d\u0430\u043b \u0434\u0435\u0442\u0441\u043a\u0438\u0435"),
}


def guessed_words():
    """Real words in eight old code pages, without a mark: a name may be guessed wrong, but never without the note."""
    silent, right, total = [], 0, 0
    for language, (pages, text) in WORDS.items():
        for page in pages:
            words = [w for w in dict.fromkeys(text.split()) if not w.isascii()]
            for group in [words] + [[w] for w in words]:
                d = os.path.join(TOP, "words")
                rm(d)
                os.makedirs(d)
                z, o = os.path.join(d, "w.zip"), os.path.join(d, "o")
                with open(z, "wb") as f:
                    f.write(raw_zip([(w.encode(page), w.encode(), 0, 0, b"") for w in group]))
                code, text_out = run("unpack", z, o)
                got = {open(long(os.path.join(o, n)), "rb").read().decode(): n for n in os.listdir(o)} if code == 0 else {}
                total += len(group)
                right += sum(got.get(w) == w for w in group)
                if GUESS not in text_out and "error: " not in text_out:
                    silent += [(page, w, got.get(w)) for w in group]
    say(not silent, f"{total} names in old code pages: {right} read right, the others with a note, {len(silent)} without a note {ascii(silent[:4])}")


GUESS = "were guessed and may be wrong"


def old_names():
    """Names without the UTF-8 mark, as 7-Zip, Windows tar and old programs write them."""
    number = ctypes.create_unicode_buffer(12)
    ctypes.windll.kernel32.GetLocaleInfoW(0x800, 0xB, number, 12)  # this PC's old code page
    page = int(number.value or 0)
    field = lambda raw, name, v=1: struct.pack("<HHBI", 0x7075, 5 + len(name.encode()), v, zlib.crc32(raw)) + name.encode()

    def names(*entries):
        code, test, rest, text = check("names", raw_zip([(r, b"x", m, s, x) for r, m, s, x in entries]))
        return code, test, [n[7:] for n in rest if n.startswith("target" + os.sep)], text

    if page < 2 or page in (932, 936, 949, 950, 1361, 65001):
        print("skipped: names in the old code page", page)
    else:
        high = []
        for i in range(128, 256):
            try:
                high.append((b"%03d" % i + bytes([i]), (b"%03d" % i + bytes([i])).decode(f"cp{page}")))
            except (UnicodeDecodeError, LookupError):
                pass
        for system in (0, 3):
            code, test, got, text = names(*[(r, 0, system, b"") for r, _ in high])
            say(high and code == test == 0 and got == sorted(n for _, n in high) and text.count(GUESS) == 1, f"{len(high)} letters of code page {page}, made by system {system}: all right, one note")
        say(GUESS not in names((high[0][1].encode(), 1, 0, b""))[3], "a marked name gets no note")
        a = high[0][0]
        say(names((a, 0, 0, b""), (high[0][1].encode(), 1, 0, b""))[:3] == (1, 1, []), "two stored names that become the same name are refused")
        say(names((a, 0, 0, field(b"other", "wrong")))[2] == [high[0][1]] == names((a, 0, 0, field(a, "wrong", 2)))[2], "a Unicode field made for another name, or of another kind, does not count")
    for system in (0, 3):
        code, test, got, text = names(("F\u00e5 \u65e5.txt".encode(), 0, system, b""))
        say(code == test == 0 and got == ["F\u00e5 \u65e5.txt"] and GUESS in text, f"UTF-8 without the mark, made by system {system}")
    say(names((b"o.txt", 0, 0, field(b"o.txt", "\u00f8 \u65e5.txt")))[:3] == (0, 0, ["\u00f8 \u65e5.txt"]), "the name in the Unicode field is used")
    for bad in ("../x.txt", "..\\x.txt", "/x.txt", "C:/x.txt", "nul.txt", "a:s", "a."):
        code, test, got, text = names((b"o.txt", 0, 0, field(b"o.txt", bad)))
        say(code == test == 1 and not got, f"refused: {ascii(bad)} in the Unicode field")
    if os.path.exists(SEVEN):
        d = os.path.join(TOP, "seven")
        os.makedirs(d)
        for n in ("F\u00e5.txt", "f\u00e6.txt", "M\u00fcller.txt", "\u00f8.txt", "\u65e5.txt"):
            open(os.path.join(d, n), "w").write("x")
        subprocess.run([SEVEN, "a", "-tzip", os.path.join(TOP, "seven.zip"), os.path.join(d, "*")], capture_output=True, creationflags=FLAGS)
        code, text = run("unpack", os.path.join(TOP, "seven.zip"), os.path.join(TOP, "seven2"))
        say(code == 0 and sorted(os.listdir(os.path.join(TOP, "seven2"))) == sorted(os.listdir(d)), "names from 7-Zip")


def long_names():
    d = os.path.join(TOP, "longnames")
    os.makedirs(d)
    for n in (226, 227, 251, 255):
        p = os.path.join(d, "n" * n)
        os.makedirs(long(p))
        open(long(os.path.join(p, "a.txt")), "w").write("x")
        code, text = run("pack-here", p)
        zips = [f for f in os.listdir(long(d)) if f.endswith(".zip")]
        say(code == 0 and len(zips) == 1 and (zips == ["n" * n + ".zip"] or n > 251 and "shortened" in text), f"a folder with a name of {n} characters")
        for f in zips:
            os.remove(long(os.path.join(d, f)))
        shutil.rmtree(long(p))


def random_damage():
    rng = random.Random(args.seed)
    base = build([entry("a.txt"), entry("dir/b.bin", RAND[:3000], 0), entry("dir/c.txt", BIG[:300000]), entry("empty", b"", 0), entry("e.bin", RAND[:70000], 9)])
    big = build([entry("a.txt"), entry("b.txt", BIG)])
    codes, bad, n = {}, [], 60 if args.quick else 600
    for i in range(n):
        m = bytearray(big if i % 6 == 0 else base)
        for _ in range(rng.choice([1, 1, 2, 4, 16])):
            where = rng.randrange(max(0, len(m) - 400), len(m)) if rng.random() < 0.5 else rng.randrange(len(m))
            m[where] = rng.choice([0, 0xFF, m[where] ^ (1 << rng.randrange(8)), rng.randrange(256)])
        code, test, rest, text = check("damage", bytes(m))
        if code not in (0, 1) or test not in (0, 1) or (code == 1 and rest != ["a.zip"]):
            bad.append((i, code, test, text[:200]))
        codes[code] = codes.get(code, 0) + 1
    say(not bad, f"{n} random damages: exit codes {codes}, {len(bad)} bad runs {bad[:3]}")


try:
    print(run("version")[1])
    round_trips()
    hostile()
    old_names()
    guessed_words()
    long_names()
    random_damage()
finally:
    shutil.rmtree(long(TOP), ignore_errors=True)
print(f"{passed} passed, {failed} failed")
sys.exit(failed > 0)
