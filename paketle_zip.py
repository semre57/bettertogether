"""Arkadaşlara verilecek paketi yapar: dagitim/BetterTogether.zip   (python paketle_zip.py, ek paket gerekmez)

İçinde Python'ın dijital imzalı, değiştirilmemiş programları, bizim ardy_istemci.py ve onu açan bir .cmd
vardır. İmzasız .exe yoktur; virüs programları tek dosyalık .exe'den yanlışlıkla şüphelenebiliyor.
"""
import hashlib
import os
import re
import subprocess
import sys
import zipfile

BURASI = os.path.dirname(os.path.abspath(__file__))
DAGITIM = os.path.join(BURASI, "dagitim")
PY = sys.base_prefix
AD = "BetterTogether"
KOK = ["pythonw.exe", "python3.dll", "python312.dll", "vcruntime140.dll", "vcruntime140_1.dll", "LICENSE.txt"]
DLL = ["_ctypes.pyd", "_hashlib.pyd", "_socket.pyd", "_ssl.pyd", "_tkinter.pyd", "select.pyd",
       "unicodedata.pyd", "libcrypto-3.dll", "libffi-8.dll", "libssl-3.dll", "tcl86t.dll", "tk86t.dll", "zlib1.dll"]
LIB_DISI = {"test", "idlelib", "site-packages", "ensurepip", "pydoc_data", "turtledemo", "lib2to3", "msilib", "venv",
            "unittest", "sqlite3", "distutils", "asyncio", "multiprocessing", "xmlrpc", "curses", "dbm", "wsgiref",
            "tomllib", "zoneinfo", "xml", "__pycache__"}
# Programın kullanmadığı geliştirici ve eski posta/ses modülleri; paket küçülsün diye konmaz.
MODUL_DISI = {f"{m}.py" for m in (
    "_aix_support _osx_support _pydatetime _pydecimal _pyio aifc bdb cgi cgitb chunk doctest fractions imaplib mailbox modulefinder "
    "nntplib optparse pdb pickletools plistlib profile pstats pydoc smtplib sndhdr statistics sunau telnetlib trace turtle uuid wave").split()}
# Windows'un sistem dili olarak kullanabildikleri (cp*) kalır.
KODLAMA = re.compile(r"(cp\d+|iso8859-\d+|ascii|symbol|utf-8)\.enc\Z")
TCL = {"tcl8.6": {"tzdata"}, "tk8.6": {"demos"}, "tcl8": set()}


def agac(kok, disi):
    for d, klasorler, dosyalar in os.walk(kok):
        klasorler[:] = sorted(k for k in klasorler if k not in disi)
        for f in sorted(dosyalar):
            yield os.path.join(d, f)


def imza_denetle(yollar):
    """Programların hepsi geçerli imzalı değilse paket yapılmaz."""
    liste = ",".join("'" + y.replace("'", "''") + "'" for y in yollar)
    c = subprocess.run(["powershell", "-NoProfile", "-Command",
                        f"@({liste}) | % {{ if ((Get-AuthenticodeSignature $_).Status -ne 'Valid') {{ $_ }} }}"],
                       capture_output=True, text=True, check=True)
    if c.stdout.strip():
        sys.exit("Geçerli imzası olmayan dosya: " + c.stdout.strip())


if sys.version_info[:2] != (3, 12):
    sys.exit("Python 3.12 gerekli")
programlar = [os.path.join(PY, f) for f in KOK[:-1]] + [os.path.join(PY, "DLLs", f) for f in DLL]
imza_denetle(programlar)
dosyalar = {f"python/{f}": os.path.join(PY, f) for f in KOK}
dosyalar |= {f"python/DLLs/{f}": os.path.join(PY, "DLLs", f) for f in DLL}
for y in agac(os.path.join(PY, "Lib"), LIB_DISI):
    if os.path.dirname(y) == os.path.join(PY, "Lib") and os.path.basename(y) in MODUL_DISI:
        continue
    dosyalar["python/" + os.path.relpath(y, PY).replace("\\", "/")] = y
for ad, disi in TCL.items():
    for y in agac(os.path.join(PY, "tcl", ad), disi):
        if y.endswith(".enc") and not KODLAMA.match(os.path.basename(y)):
            continue
        dosyalar["python/" + os.path.relpath(y, PY).replace("\\", "/")] = y
for ad in ("ardy_istemci.py", "guncelleme.py", "metinler.py", "kilavuz.py", "cizim.py", "tepsi.py", "logo-32.png", "logo-64.png", "logo-256.png"):
    dosyalar[ad] = os.path.join(BURASI, ad)
dosyalar["kok-sertifikalar.pem"] = os.path.join(PY, "Lib", "site-packages", "pip", "_vendor", "certifi", "cacert.pem")
for ad in ("BENI-OKU.txt", "README.txt"):
    dosyalar[ad] = os.path.join(DAGITIM, ad)

hedef = os.path.join(DAGITIM, AD + ".zip")
with zipfile.ZipFile(hedef, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    def ekle(ad, veri):  # sabit tarih: aynı dosyalardan hep aynı zip ve aynı kod çıkar
        b = zipfile.ZipInfo(f"{AD}/{ad}", (2026, 1, 1, 0, 0, 0))
        b.compress_type, b.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
        z.writestr(b, veri)
    ekle("BetterTogether.cmd", b'@start "" "%~dp0python\\pythonw.exe" -I -B "%~dp0ardy_istemci.py"\r\n')
    for ad in sorted(dosyalar):
        with open(dosyalar[ad], "rb") as f:
            ekle(ad, f.read())
with open(hedef, "rb") as f:
    ozet = hashlib.file_digest(f, "sha256").hexdigest()
with open(os.path.join(DAGITIM, "SHA256.txt"), "w", encoding="ascii") as f:
    f.write(f"{ozet}  {AD}.zip\n")
print(f"{hedef}\n{len(dosyalar) + 1} dosya, {os.path.getsize(hedef) / 1e6:.1f} MB\nSHA-256 {ozet}")
