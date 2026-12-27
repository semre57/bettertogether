"""Kurulum programını yapar: dagitim/BetterTogether-Setup.exe   (önce paketle_zip.py çalışmış olmalı)

Windows'un kendi C# derleyicisini kullanır, bir şey indirmez. İçinde zip'in aynısı vardır.
"""
import hashlib
import os
import re
import struct
import subprocess
import sys
import tempfile

from logo_ciz import ciz

BURASI = os.path.dirname(os.path.abspath(__file__))
DAGITIM = os.path.join(BURASI, "dagitim")
CSC = os.path.join(os.environ["SystemRoot"], "Microsoft.NET", "Framework64", "v4.0.30319", "csc.exe")
# asInvoker olmazsa Windows adında Setup geçen programa yönetici izni sorar.
BILDIRIM = """<?xml version="1.0" encoding="utf-8"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
  <trustInfo xmlns="urn:schemas-microsoft-com:asm.v3"><security><requestedPrivileges>
    <requestedExecutionLevel level="asInvoker" uiAccess="false"/>
  </requestedPrivileges></security></trustInfo>
  <compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1"><application>
    <supportedOS Id="{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}"/>
  </application></compatibility>
  <application xmlns="urn:schemas-microsoft-com:asm.v3"><windowsSettings>
    <dpiAware xmlns="http://schemas.microsoft.com/SMI/2005/WindowsSettings">true</dpiAware>
  </windowsSettings></application>
</assembly>"""


def ico():
    boylar = (16, 32, 48, 256)
    resimler, yer = [ciz(b) for b in boylar], 6 + 16 * len(boylar)
    bas = struct.pack("<HHH", 0, 1, len(boylar))
    for b, r in zip(boylar, resimler):
        bas += struct.pack("<BBBBHHII", b % 256, b % 256, 0, 0, 1, 32, len(r), yer)
        yer += len(r)
    return bas + b"".join(resimler)


def derle(klasor, hedef, baslik, *ek):
    c = subprocess.run([CSC, "/nologo", "/target:winexe", "/optimize+", "/out:" + hedef, "/win32icon:" + os.path.join(klasor, "logo.ico"),
                        "/win32manifest:" + os.path.join(klasor, "bildirim.xml"), "/codepage:65001", "/r:Microsoft.CSharp.dll",
                        "/r:System.IO.Compression.dll", "/r:System.IO.Compression.FileSystem.dll", *ek,
                        os.path.join(BURASI, "kurulum.cs"), baslik], capture_output=True, text=True)
    if c.returncode:
        sys.exit(c.stdout)


def main():
    with open(os.path.join(BURASI, "ardy_istemci.py"), encoding="utf-8") as f:
        surum = re.search(r'^SURUM = "([\d.]+)"', f.read(), re.M)[1]
    paket, hedef = os.path.join(DAGITIM, "BetterTogether.zip"), os.path.join(DAGITIM, "BetterTogether-Setup.exe")
    with tempfile.TemporaryDirectory() as k:
        yol = lambda ad: os.path.join(k, ad)
        with open(yol("logo.ico"), "wb") as f:
            f.write(ico())
        with open(yol("bildirim.xml"), "w", encoding="utf-8") as f:
            f.write(BILDIRIM)
        for ad, baslik in (("kur", "BetterTogether Setup"), ("kaldir", "BetterTogether Uninstall")):
            with open(yol(ad + ".cs"), "w", encoding="utf-8") as f:
                f.write("using System.Reflection;\n" + "".join(f'[assembly: Assembly{a}("{v}")]\n' for a, v in (
                    ("Title", baslik), ("Product", "BetterTogether"), ("Description", baslik), ("Company", "BetterTogether (open source)"),
                    ("Version", surum + ".0"), ("FileVersion", surum + ".0"))))
        derle(k, yol("kaldir.exe"), yol("kaldir.cs"))
        derle(k, hedef, yol("kur.cs"), "/define:KURULUM", f"/resource:{paket},paket.zip", f"/resource:{yol('kaldir.exe')},kaldir.exe")
    with open(os.path.join(DAGITIM, "SHA256.txt"), "w", encoding="ascii", newline="\n") as f:
        for y in (hedef, paket):
            with open(y, "rb") as d:
                f.write(f"{hashlib.file_digest(d, 'sha256').hexdigest()}  {os.path.basename(y)}\n")
    print(f"{hedef}\n{os.path.getsize(hedef) / 1e6:.1f} MB, sürüm {surum}")


if __name__ == "__main__":
    main()
