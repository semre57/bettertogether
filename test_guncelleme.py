"""python -m unittest test_guncelleme   (internet gerekmez; openssl gerekir)"""
import base64
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

BURASI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BURASI)

import guncelleme as g  # noqa: E402
import yayinla  # noqa: E402

NOT = {"tr": "Yeni", "en": "New"}
KOD = {"ardy_istemci.py": b"x = 1\n"}


class GuncellemeTesti(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.n, cls.d = yayinla.anahtar_uret()

    def setUp(self):
        k = tempfile.TemporaryDirectory()
        self.addCleanup(k.cleanup)
        self.k = k.name
        y = mock.patch.object(g, "N", self.n)
        y.start()
        self.addCleanup(y.stop)

    def paket(self, surum="1.2.0", dosyalar=KOD):
        return yayinla.paket(surum, NOT, dosyalar, self.n, self.d)

    def ham_paket(self, v):
        return yayinla.imzala(json.dumps(v).encode(), self.n, self.d)

    def red(self, ham, neden):
        with self.assertRaises(g.GuncellemeHatasi) as h:
            g.dogrula(ham, "1.1.0")
        self.assertEqual(str(h.exception), neden)

    def test_gecerli_paket(self):
        self.assertEqual(g.dogrula(self.paket(), "1.1.0"), {"surum": "1.2.0", "not": NOT, "dosyalar": KOD})
        self.assertIsNotNone(g.dogrula(self.paket("1.10.0"), "1.9.0"))

    def test_openssl_ayni_imzayi_gecerli_sayar(self):
        """Kendi hesabımız değil, bağımsız bir program da imzayı doğrulasın."""
        ham = self.paket()
        ilk, _, govde = ham.partition(b"\n")
        yol = lambda ad: os.path.join(self.k, ad)
        with open(yol("asn"), "w") as f:
            f.write(f"asn1=SEQUENCE:a\n[a]\nalg=SEQUENCE:b\nk=BITWRAP,SEQUENCE:c\n[b]\no=OID:rsaEncryption\np=NULL\n[c]\n"
                    f"n=INTEGER:0x{self.n:x}\ne=INTEGER:0x10001\n")
        subprocess.run(["openssl", "asn1parse", "-genconf", yol("asn"), "-noout", "-out", yol("a.der")], check=True, capture_output=True)
        for ad, v in (("imza", bytes.fromhex(ilk.decode())), ("govde", govde)):
            with open(yol(ad), "wb") as f:
                f.write(v)
        c = subprocess.run(["openssl", "dgst", "-sha256", "-verify", yol("a.der"), "-keyform", "DER", "-signature", yol("imza"),
                            yol("govde")], capture_output=True, text=True)
        self.assertIn("Verified OK", c.stdout, c.stderr)

    def test_sahte_ve_degismis_paket(self):
        ham = self.paket()
        ilk, _, govde = ham.partition(b"\n")
        n2, d2 = yayinla.anahtar_uret()
        for kotu in (b"", b"\n", govde, ham[:-1], ham + b" ", ham.replace(b"1.2.0", b"9.2.0"), b"0" * 768 + b"\n" + govde,
                     b"0" * 767 + b"1\n" + govde, ilk.upper() + b"\n" + govde, ilk[:-2] + b"\n" + govde,
                     f"{int(ilk, 16) + self.n:x}".encode()[:768] + b"\n" + govde, f"{self.n - 1:0768x}".encode() + b"\n" + govde,
                     self._baska_anahtarla(govde, n2, d2), b"<html>404</html>"):
            self.red(kotu, "imza")

    def _baska_anahtarla(self, govde, n2, d2):
        return f"{pow(int.from_bytes(g.imza_dolgusu(govde), 'big'), d2, n2):0768x}".encode() + b"\n" + govde

    def test_eski_surume_dondurulemez(self):
        for s in ("1.1.0", "1.0.9", "0.9.0"):
            self.assertIsNone(g.dogrula(self.paket(s), "1.1.0"))

    def test_imzali_ama_bozuk_paket(self):
        b = base64.b64encode(b"x").decode()
        v = {"urun": "bettertogether", "surum": "1.2.0", "not": NOT, "dosyalar": {"ardy_istemci.py": b}}
        for ad in ("../x.py", "a/b.py", "a\\b.py", "C:x.py", "x.exe", "ARDY.cmd", "x.py\n", ".py"):
            self.red(self.ham_paket({**v, "dosyalar": {**v["dosyalar"], ad: b}}), "paket")
        for alan in ({"urun": "baska"}, {"dosyalar": {}}, {"dosyalar": []}, {"not": {}}, {"dosyalar": {"ardy_istemci.py": "?"}},
                     {"dosyalar": {"ardy_istemci.py": base64.b64encode(b"def (").decode()}}):
            self.red(self.ham_paket({**v, **alan}), "paket")
        for s in ("1.2", "a", 5, None, "1.2.0\n"):
            self.red(self.ham_paket({**v, "surum": s}), "surum")

    def test_depo_yoksa_aranmaz(self):
        with mock.patch.object(g, "DEPO", ""), mock.patch.object(g, "indir", side_effect=AssertionError):
            self.assertIsNone(g.ara("1.1.0", None))

    def test_yalniz_https_yonlendirme(self):
        for u in ("http://x/y", "file:///c:/x", "ftp://x"):
            with self.assertRaises(g.GuncellemeHatasi):
                g._YalnizHttps().redirect_request(None, None, 302, "", {}, u)

    def yaz(self, **d):
        for ad, v in d.items():
            with open(os.path.join(self.k, ad + ".py"), "wb") as f:
                f.write(v)

    def oku(self):
        d = {}
        for ad in os.listdir(self.k):
            if ad.endswith(".py"):
                with open(os.path.join(self.k, ad), "rb") as f:
                    d[ad[:-3]] = f.read()
        return d

    def test_kur_ve_geri_al(self):
        self.yaz(a=b"eski", b=b"kalan")
        geri = g.kur({"a.py": b"yeni", "c.py": b"ek"}, self.k)
        self.assertEqual(self.oku(), {"a": b"yeni", "b": b"kalan", "c": b"ek"})
        g.geri_al(geri)
        self.assertEqual(self.oku(), {"a": b"eski", "b": b"kalan"})

    def test_yarida_kalan_kurulum_geri_alinir(self):
        self.yaz(a=b"eski", b=b"eski")
        asil = os.replace

        def bozuk(k, h):
            if h.endswith("b.py"):
                raise OSError("disk")
            asil(k, h)
        with mock.patch("os.replace", bozuk), self.assertRaises(OSError):
            g.kur({"a.py": b"yeni", "b.py": b"yeni"}, self.k)
        self.assertEqual(self.oku(), {"a": b"eski", "b": b"eski"})

    def test_acilmayan_surum_anlasilir(self):
        for kod, sonuc in ((b"raise SystemExit(1)", False), (b"import time; time.sleep(60)", False),
                           (b"import sys; open(sys.argv[2], 'w').close()", True)):
            self.yaz(ardy_istemci=kod)
            os.makedirs(os.path.join(self.k, "guncelleme"), exist_ok=True)
            with mock.patch.object(g, "ACILMA_SURESI", 3):
                self.assertEqual(g.yeniyi_ac(self.k, self.k), sonuc, kod)


if __name__ == "__main__":
    unittest.main()
