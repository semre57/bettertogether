"""Yeni sürümü yayına hazırlar: zip ve imzalı güncelleme paketi. İnternete bir şey yüklemez.

  python yayinla.py anahtar ANAHTAR_DOSYASI                    İmza anahtarını BİR KEZ üretir, açık yarısını istemciye yazar
  python yayinla.py paket ANAHTAR_DOSYASI "Türkçe not" "English note"

Anahtar dosyası Windows hesabına özel şifrelidir ve depoya konmaz. Sürüm numarası ardy_istemci.py içindedir.
"""
import base64
import html
import json
import os
import re
import subprocess
import sys

BURASI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BURASI)
import kilavuz  # noqa: E402
import metinler  # noqa: E402

DOSYALAR = ("metinler.py", "kilavuz.py", "cizim.py", "tepsi.py", "guncelleme.py", "kok-sertifikalar.pem", "BENI-OKU.txt", "README.txt",
            "logo-32.png", "logo-64.png", "logo-256.png", "ardy_istemci.py")


def imzala(govde, n, d):
    from guncelleme import _BOY, E, imza_dolgusu
    m = int.from_bytes(imza_dolgusu(govde), "big")
    imza = pow(m, d, n)
    if pow(imza, E, n) != m:
        raise SystemExit("İmza hesabı tutmadı")
    return f"{imza:0{2 * _BOY}x}".encode() + b"\n" + govde


def paket(surum, notlar, dosyalar, n, d):
    govde = json.dumps({"urun": "bettertogether", "surum": surum, "not": notlar,
                        "dosyalar": {ad: base64.b64encode(i).decode() for ad, i in dosyalar.items()}}, ensure_ascii=False).encode()
    return imzala(govde, n, d)


def anahtar_uret():
    """OpenSSL ile 3072 bit RSA; (n, d). Özel yarı diske açık yazılmaz."""
    pem = subprocess.run(["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:3072"],
                         capture_output=True, check=True).stdout
    metin = subprocess.run(["openssl", "rsa", "-noout", "-text"], input=pem, capture_output=True, check=True).stdout.decode().replace("\r", "")
    al = lambda ad: int(re.sub(r"[\s:]", "", re.search(ad + r":\s*\n((?:\s+[0-9a-f:]+\n)+)", metin)[1]), 16)
    return al("modulus"), al("privateExponent")


def sss_md(dil):
    """README'deki SSS; programdakiyle aynı metinden üretilir."""
    n, satir = ("tr", "en").index(dil), []
    for baslik, liste in metinler.BOLUMLER:
        satir.append(f"**{baslik[n]}**\n")
        for soru, cevap in liste:
            govde = html.escape(cevap[dil], quote=False).replace("\n", "<br>\n")
            satir.append(f"<details><summary>{html.escape(soru[dil], quote=False)}</summary>\n\n{govde}\n\n</details>\n")
    return "\n".join(satir)


def readme_yaz():
    yol = os.path.join(BURASI, "README.md")
    with open(yol, encoding="utf-8") as f:
        s = f.read()
    for dil in ("en", "tr"):
        s, sayi = re.subn(f"(<!-- sss-{dil} -->\n).*?(<!-- /sss-{dil} -->)", lambda m: m[1] + "\n" + sss_md(dil) + "\n" + m[2], s, flags=re.S)
        assert sayi == 1
    with open(yol, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)
    with open(os.path.join(BURASI, "CLAUDE-GUIDE.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(kilavuz.md())


def main():
    from ardy_istemci import SURUM, _dpapi
    is_, yol = sys.argv[1:3]
    if is_ == "anahtar":
        if os.path.exists(yol):
            sys.exit("Bu dosya zaten var; üstüne yazılırsa arkadaşların güncelleme alamaz.")
        n, d = anahtar_uret()
        with open(yol, "xb") as f:
            f.write(_dpapi("CryptProtectData", json.dumps({"n": n, "d": d}).encode()))
        kaynak = os.path.join(BURASI, "guncelleme.py")
        with open(kaynak, encoding="utf-8") as f:
            s = f.read()
        s, sayi = re.subn(r'N = int\("\w+", 16\)', f'N = int("{n:x}", 16)', s)
        assert sayi == 1
        with open(kaynak, "w", encoding="utf-8", newline="\n") as f:
            f.write(s)
        return print("Anahtar üretildi:", yol)
    import guncelleme
    with open(yol, "rb") as f:
        a = json.loads(_dpapi("CryptUnprotectData", f.read()))
    if a["n"] != guncelleme.N:
        sys.exit("Bu anahtar istemcideki açık anahtarın eşi değil")
    if not guncelleme.DEPO:
        sys.exit("Önce guncelleme.py içindeki DEPO yazılmalı")
    readme_yaz()
    for ad in ("paketle_zip.py", "paketle_exe.py"):
        subprocess.run([sys.executable, "-B", os.path.join(BURASI, ad)], check=True)
    import zipfile
    with zipfile.ZipFile(os.path.join(BURASI, "dagitim", "BetterTogether.zip")) as z:
        dosyalar = {ad: z.read("BetterTogether/" + ad) for ad in DOSYALAR}
    ham = paket(SURUM, {"tr": sys.argv[3], "en": sys.argv[4]}, dosyalar, a["n"], a["d"])
    assert guncelleme.dogrula(ham, "0.0.0")["dosyalar"] == dosyalar
    hedef = os.path.join(BURASI, "dagitim", "guncelleme.imzali")
    with open(hedef, "wb") as f:
        f.write(ham)
    print(f"{hedef}  sürüm {SURUM}, {len(ham) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
