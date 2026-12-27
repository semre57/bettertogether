"""Tek tıkla güncelleme. Dosyalar GitHub'dan gelir, ama yalnızca sahibinin imzası tutarsa kurulur.

İmzalayan anahtar depoda ve GitHub'da yoktur; GitHub hesabı ele geçirilse bile sahte sürüm kurulamaz.
Paket: ilk satır onaltılık imza, kalanı imzalanan JSON (yayinla.py yapar).
"""
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

DEPO = "semre57/bettertogether"  # "kullanici/depo"; boşsa güncelleme aranmaz
URL = "https://github.com/{}/releases/latest/download/guncelleme.imzali"
SINIR = 3 * 1024 * 1024
ACILMA_SURESI = 25
E = 65537
N = int("abc33444ce48abafa7c4f71011f4b418a3e896a5a05144d7581538024e58c83edd1a19e22e41ab85eb4c5ae1d93ac7676ae082c90d681317db498be539f95b17c5fc402a04bb7d254a1e1ef69a71c4697831d69e7d89230895ac3efa852bf5b40f15ad90038464c0334043fb0ed08aa1cd50310c8e0621a077b6bc9e4f6e43f4960320db016eee25210d34ec88fdc49601ba57cf4b9c41b6412e95100a690bae6da756679d6f5cbd4ed21ea8d78ee0d691f7bd0729688c8b8a2fa018982b22a337855f8ba00d9243bab8ce136902e471712d2715e41846fb69c9e02b1d6193200bc0ec99c2904d9a89add1dfcc8a26ac4fd496cf2c9a6592430bf3de33b1614683be6104ca7fa775825f9e976eddc1c8ef8cdc1a79ef275b4f9ac984497988c9221ca0e14b80a1d0933742e843b2e43ff5473de8f39a1745c02704d23fb356659b0cc6491daae254b0fb1782a5bbc7a2cbf0d7c40bf02def6a0c2c66cb7dbf8c052486e16b44198cae89139426397d04e502fc9eef389047956c771d237a7783", 16)
_BOY = 384
_SHA256 = bytes.fromhex("3031300d060960864801650304020105000420")
_AD = re.compile(r"[A-Za-z0-9_-]{1,40}\.(py|pem|txt|png)\Z")


class GuncellemeHatasi(Exception):
    pass


def surum_oku(metin):
    if not isinstance(metin, str) or not re.fullmatch(r"\d{1,4}\.\d{1,4}\.\d{1,4}", metin):
        raise GuncellemeHatasi("surum")
    return tuple(map(int, metin.split(".")))


def imza_dolgusu(veri):
    """RSA PKCS#1 v1.5, SHA-256. Beklenen değer baştan kurulup bütünüyle karşılaştırılır."""
    son = _SHA256 + hashlib.sha256(veri).digest()
    return b"\0\1" + b"\xff" * (_BOY - 3 - len(son)) + b"\0" + son


def dogrula(ham, simdiki):
    """İmzası tutan ve daha yeni olan paket: {"surum", "not", "dosyalar"}. Daha yeni değilse None."""
    ilk, _, govde = ham.partition(b"\n")
    if not re.fullmatch(rb"[0-9a-f]{%d}" % (2 * _BOY), ilk):
        raise GuncellemeHatasi("imza")
    imza = int(ilk, 16)
    if imza >= N or pow(imza, E, N).to_bytes(_BOY, "big") != imza_dolgusu(govde):
        raise GuncellemeHatasi("imza")
    try:
        v = json.loads(govde)
        if v["urun"] != "bettertogether":
            raise GuncellemeHatasi("paket")
        if surum_oku(v["surum"]) <= surum_oku(simdiki):  # eski, açığı olan bir sürüme geri döndürülemez
            return None
        dosyalar = {}
        for ad, icerik in v["dosyalar"].items():
            if not _AD.match(ad):
                raise GuncellemeHatasi("paket")
            dosyalar[ad] = base64.b64decode(icerik, validate=True)
            if ad.endswith(".py"):
                compile(dosyalar[ad], ad, "exec")
        if "ardy_istemci.py" not in dosyalar:
            raise GuncellemeHatasi("paket")
        return {"surum": v["surum"], "not": {d: str(v["not"][d])[:300] for d in ("tr", "en")}, "dosyalar": dosyalar}
    except (ValueError, KeyError, TypeError, AttributeError, SyntaxError) as e:
        raise GuncellemeHatasi("paket") from e


class _YalnizHttps(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, istek, fp, kod, mesaj, basliklar, yeni):
        if not yeni.startswith("https://"):
            raise GuncellemeHatasi("yonlendirme")
        return super().redirect_request(istek, fp, kod, mesaj, basliklar, yeni)


def indir(baglam):
    ac = urllib.request.build_opener(urllib.request.HTTPSHandler(context=baglam), _YalnizHttps)
    with ac.open(urllib.request.Request(URL.format(DEPO), headers={"User-Agent": "bettertogether"}), timeout=15) as c:
        ham = c.read(SINIR + 1)
    if len(ham) > SINIR:
        raise GuncellemeHatasi("boyut")
    return ham


def ara(simdiki, baglam):
    """Yeni sürüm varsa paketi, yoksa None."""
    return dogrula(indir(baglam), simdiki) if DEPO else None


def kur(dosyalar, klasor):
    """Dosyaları değiştirir, geri almak için gerekenleri döndürür."""
    alan = os.path.join(klasor, "guncelleme")
    yeni, eski = os.path.join(alan, "yeni"), os.path.join(alan, "eski")
    for k in (yeni, eski):
        shutil.rmtree(k, ignore_errors=True)
        os.makedirs(k)
    # Önce hepsi yazılır: disk dolu veya klasör kilitliyse çalışan sürüme hiç dokunulmamış olur.
    for ad, icerik in dosyalar.items():
        with open(os.path.join(yeni, ad), "wb") as f:
            f.write(icerik)
        if os.path.exists(os.path.join(klasor, ad)):
            shutil.copy2(os.path.join(klasor, ad), eski)
    geri = (klasor, eski, list(dosyalar))
    try:
        for ad in dosyalar:
            _degistir(os.path.join(yeni, ad), os.path.join(klasor, ad))
    except OSError:
        geri_al(geri)
        raise
    return geri


def geri_al(geri):
    klasor, eski, adlar = geri
    for ad in adlar:
        if os.path.exists(os.path.join(eski, ad)):
            shutil.copy2(os.path.join(eski, ad), os.path.join(klasor, ad))
        else:
            try:
                os.remove(os.path.join(klasor, ad))
            except FileNotFoundError:
                pass


def _degistir(kaynak, hedef):
    for deneme in range(20):
        try:
            return os.replace(kaynak, hedef)
        except PermissionError:  # virüs programı dosyaya o an bakıyor olabilir
            if deneme == 19:
                raise
            time.sleep(0.1)


def yeniyi_ac(klasor, ayar_klasoru):
    """Yeni sürümü açar; penceresi gelirse True. Gelmezse kapatır, çağıran eski sürüme döner."""
    isaret = os.path.join(klasor, "guncelleme", "acildi")
    if os.path.exists(isaret):
        os.remove(isaret)
    surec = subprocess.Popen([sys.executable, "-I", "-B", os.path.join(klasor, "ardy_istemci.py"), ayar_klasoru, isaret])
    son = time.monotonic() + ACILMA_SURESI
    while time.monotonic() < son:
        if os.path.exists(isaret):
            return True
        if surec.poll() is not None:
            return False
        time.sleep(0.1)
    surec.kill()
    surec.wait(10)
    return False
