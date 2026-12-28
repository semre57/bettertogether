"""BetterTogether, ARDY istemcisi: N8RO'nun 127.0.0.1:9560'ta aradığı ARDY'nin yerine geçer, istekleri
kişinin anahtarıyla paylaşılan ekran kartına iletir. Yalnızca bu bilgisayardan erişilir.
"""
import base64
import collections
import ctypes
import gzip
import http.client
import io
import json
import os
import re
import secrets
import socket
import ssl
import sys
import threading
import time
import winreg
import zlib
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

BURASI = os.path.dirname(os.path.abspath(__file__))
if BURASI not in sys.path:
    sys.path.append(BURASI)  # sona: buradaki bir dosya Python'ınkinin yerine geçemez; paket Python'ı -I ile açar; yanındaki dosyayı kendiliğinden görmez

import guncelleme  # noqa: E402
from kilavuz import kilavuz  # noqa: E402
from metinler import HATALAR, bolumler, dil, dil_sec, sorular, t, windows_dili  # noqa: E402

SURUM = "1.3.0"
PORT = 9560
TEPSI = f"BetterTogetherTepsi{PORT}"
KOKLER = os.path.join(BURASI, "kok-sertifikalar.pem")
BAGLANMA_SURESI, DENEME = 3, 4
GUNCELLEME_ARASI = 6 * 3600
GUNCELLEME_HATASI = ("g_guvensiz", "g_acilmadi", "g_yazilamadi")
GOVDE_SINIRI = 1024 * 1024
CEVAP_SINIRI = 8 * 1024 * 1024
YOLLAR = {("GET", "/health"), ("GET", "/tokens"), ("POST", "/session/step"), ("POST", "/session/reset")}
# N8RO'nun görüntüleyicisi bu bilgisayardaki bir web sayfasıdır; başka hiçbir site kabul edilmez.
YEREL_SAYFA = re.compile(r"https?://(127\.0\.0\.1|localhost)(:\d{1,5})?\Z")


class IstemciHatasi(Exception):
    """Metni değil HATALAR'daki kodu taşır."""


# --- ayarlar: anahtar Windows'un kullanıcıya özel şifrelemesiyle (DPAPI) saklanır ---
class _Blok(ctypes.Structure):
    _fields_ = [("boy", wintypes.DWORD), ("veri", ctypes.POINTER(ctypes.c_char))]


def _dpapi(ad, veri):
    tampon = ctypes.create_string_buffer(veri, len(veri))
    giris, cikis = _Blok(len(veri), ctypes.cast(tampon, ctypes.POINTER(ctypes.c_char))), _Blok()
    islev = getattr(ctypes.WinDLL("crypt32", use_last_error=True), ad)
    if not islev(ctypes.byref(giris), None, None, None, None, 1, ctypes.byref(cikis)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(cikis.veri, cikis.boy)
    finally:
        yerel = ctypes.WinDLL("kernel32").LocalFree
        yerel.argtypes = [ctypes.c_void_p]
        yerel(cikis.veri)


def adres_coz(adres):
    """(şifreli mi, ad, port). Şifresiz bağlantıya yalnızca bu bilgisayar için izin verilir."""
    adres = adres.strip().rstrip("/")
    try:
        p = urlsplit(adres if "://" in adres else "https://" + adres)
        port = p.port
    except ValueError:
        raise IstemciHatasi("adres_bozuk") from None
    if p.scheme not in ("http", "https") or not p.hostname or p.path or p.query or p.fragment or p.username:
        raise IstemciHatasi("adres_bozuk")
    if p.scheme == "http" and p.hostname not in ("127.0.0.1", "localhost"):
        raise IstemciHatasi("adres_sifresiz")
    if port == PORT and p.hostname in ("127.0.0.1", "localhost"):
        raise IstemciHatasi("adres_kendisi")
    return p.scheme == "https", p.hostname, port


def ayni_sunucu(yeni, eski):
    ad = adres_coz(yeni)[1]
    try:
        return ad == adres_coz(eski)[1]
    except IstemciHatasi:
        return False  # kayıtlı adres bozulmuş


def guvenli_baglam():
    """Sertifika her zaman doğrulanır. Yeni kurulmuş Windows'ta kök sertifikalar eksik olabildiği için
    paketteki liste (Mozilla'nınki) Windows'unkine eklenir."""
    baglam = ssl.create_default_context()
    if os.path.exists(KOKLER):
        baglam.load_verify_locations(KOKLER)
    return baglam


class Ayarlar:
    def __init__(self, klasor):
        self.yol, self._dil_yolu = os.path.join(klasor, "ayarlar.json"), os.path.join(klasor, "dil.txt")
        self._tema_yolu, self.tema = os.path.join(klasor, "tema.txt"), ""  # "koyu", "acik" veya "": Windows'a uyar
        try:
            with open(self._tema_yolu, encoding="ascii") as f:
                tema = f.read(4)
            self.tema = tema if tema in ("koyu", "acik") else ""
        except (OSError, ValueError):
            pass
        try:
            with open(self._dil_yolu, encoding="ascii") as f:
                dil_sec(f.read(2))
        except (OSError, ValueError):
            dil_sec(windows_dili())
        self.adres = self.anahtar = self.cihaz = ""
        try:
            with open(self.yol, encoding="utf-8") as f:
                v = json.load(f)
            self.anahtar = _dpapi("CryptUnprotectData", base64.b64decode(v["anahtar"])).decode()
            self.adres = v["adres"]
            self.cihaz = _dpapi("CryptUnprotectData", base64.b64decode(v["cihaz"])).decode() if "cihaz" in v else ""
            if not self.cihaz:
                self._yaz(self.adres, self.anahtar)  # eski sürümün dosyası
        except (OSError, ValueError, KeyError, TypeError):
            pass  # ilk açılış veya başka kullanıcının dosyası: yeniden girilir

    def dil_kaydet(self, yeni):
        dil_sec(yeni)
        try:
            os.makedirs(os.path.dirname(self.yol), exist_ok=True)
            with open(self._dil_yolu, "w", encoding="ascii") as f:
                f.write(dil())
        except OSError:
            pass  # dil bu açılışta yine değişti, yalnızca hatırlanmaz

    def koyu(self):
        return self.tema == "koyu" or not self.tema and windows_koyu()

    def tema_degistir(self):
        """Seçilen, Windows'unkiyle aynıysa kayıt tutulmaz; pencere yine Windows'a uyar."""
        yeni = not self.koyu()
        self.tema = "" if yeni == windows_koyu() else "koyu" if yeni else "acik"
        try:
            os.makedirs(os.path.dirname(self.yol), exist_ok=True)
            with open(self._tema_yolu, "w", encoding="ascii") as f:
                f.write(self.tema)
        except OSError:
            pass  # bu açılışta yine değişti, yalnızca hatırlanmaz

    def kaydet(self, adres, anahtar):
        adres, anahtar = adres.strip(), anahtar.strip()
        adres_coz(adres)
        if not re.fullmatch(r"ardy_[A-Za-z0-9_-]{20,100}", anahtar):
            raise IstemciHatasi("anahtar_bozuk")
        if self.adres and not ayni_sunucu(adres, self.adres):
            self.cihaz = ""  # başka sunucu bu bilgisayarın kimliğini öğrenip eskisinde kullanamasın
        self._yaz(adres, anahtar)

    def _yaz(self, adres, anahtar):
        """Cihaz kimliği rastgeledir, bilgisayar hakkında bilgi içermez; anahtarı bu bilgisayara bağlar."""
        self.cihaz = self.cihaz or secrets.token_urlsafe(32)
        os.makedirs(os.path.dirname(self.yol), exist_ok=True)
        with open(self.yol, "w", encoding="utf-8") as f:
            json.dump({"adres": adres, **{ad: base64.b64encode(_dpapi("CryptProtectData", deger.encode())).decode()
                                          for ad, deger in (("anahtar", anahtar), ("cihaz", self.cihaz))}}, f)
        self.adres, self.anahtar = adres, anahtar


# --- geçitle konuşma ---
class Hat:
    """Geçide tek bağlantı. İstekler sırayla gider: geçit kişi başına aynı anda tek istek kabul eder."""

    def __init__(self, ayarlar):
        self._ayarlar, self._kilit = ayarlar, threading.Lock()
        self._bag = None
        self._son = 0
        self._hedef = None
        self._sira = 0  # en son çalışan sunucu

    def _ac(self):
        hedef = adres_coz(self._ayarlar.adres)
        # Uzun boş kalan bağlantıyı karşı taraf kapatmış olabilir.
        if self._bag and hedef == self._hedef and time.monotonic() - self._son < 20:
            return True
        self.kapat()
        sifreli, ad, port = hedef
        baglam = guvenli_baglam() if sifreli else None
        bag = (http.client.HTTPSConnection(ad, port, timeout=20, context=baglam)
               if sifreli else http.client.HTTPConnection(ad, port, timeout=20))
        bag.sock = self._soket_ac(ad, bag.port, baglam)
        self._bag = bag
        self._hedef = hedef
        return False

    def _soket_ac(self, ad, port, baglam):
        """Tünelin sunucularından biri ara sıra cevap vermiyor; uzun beklemek yerine sıradaki denenir."""
        bulunan = socket.getaddrinfo(ad, port, type=socket.SOCK_STREAM)
        # IPv6 sona kalır: sanal makinelerde var görünüp çalışmayabiliyor.
        adresler = list(dict.fromkeys(a[4][:2] for a in sorted(bulunan, key=lambda a: a[0] == socket.AF_INET6)))
        for deneme in range(DENEME):
            soket = None
            try:
                soket = socket.create_connection(adresler[self._sira % len(adresler)], BAGLANMA_SURESI)
                soket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                if baglam:
                    soket = baglam.wrap_socket(soket, server_hostname=ad)
                soket.settimeout(20)
                return soket
            except OSError as e:
                if soket:
                    soket.close()
                self._sira += 1
                if deneme == DENEME - 1 or isinstance(e, ssl.SSLCertVerificationError):
                    raise

    def kapat(self):
        if self._bag:
            self._bag.close()
        self._bag = None

    def _bir(self, yontem, yol, govde, kaynak):
        eski = self._ac()
        try:
            self._bag.request(yontem, yol, govde, {
                "Authorization": "Bearer " + self._ayarlar.anahtar, "X-Cihaz": self._ayarlar.cihaz, "Accept-Encoding": "gzip",
                "Content-Type": "application/json", **({"X-Kaynak": kaynak} if kaynak else {})})
            c = self._bag.getresponse()
        except (http.client.RemoteDisconnected, ConnectionError):
            if not eski:
                raise
            return None  # beklerken kapanmış bağlantı: yenisiyle bir kez denenir
        ham = c.read(CEVAP_SINIRI + 1)
        if c.getheader("Content-Encoding") == "gzip":
            with gzip.GzipFile(fileobj=io.BytesIO(ham)) as z:
                ham = z.read(CEVAP_SINIRI + 1)
        if len(ham) > CEVAP_SINIRI:
            raise OSError("cevap cok buyuk")
        if c.will_close:
            self.kapat()
        self._son = time.monotonic()
        return c.status, ham

    def cagir(self, yontem, yol, govde=None, kaynak=None):
        if not self._ayarlar.anahtar:
            return hata_cevabi(503, "ayar_yok")
        kod = "baglanti_yok"
        with self._kilit:
            try:
                sonuc = self._bir(yontem, yol, govde, kaynak)
                if sonuc is None:
                    self.kapat()
                    sonuc = self._bir(yontem, yol, govde, kaynak)
            except ssl.SSLCertVerificationError:
                sonuc, kod = None, "sertifika"
            except socket.gaierror:
                sonuc, kod = None, "adres_yok"
            except (OSError, EOFError, zlib.error, http.client.HTTPException, IstemciHatasi):
                sonuc = None
            if sonuc is None:
                self.kapat()
                return hata_cevabi(503, kod)
        durum, ham = sonuc
        try:  # yönlendirme veya tünelin HTML hata sayfası N8RO'ya geçmez
            veri = json.loads(ham)
            if durum != 200 and type(veri["detail"]["code"]) is not str:
                raise ValueError
        except (ValueError, KeyError, TypeError, RecursionError):
            return hata_cevabi(503, "baglanti_yok")
        kod = kod_oku(durum, ham)
        if durum == 200:
            return durum, ham
        if kod in HATALAR:
            return hata_cevabi(durum, kod)
        # Karşıdan gelen serbest metin geçmez: bunu Claude gibi bir araç talimat sanabilirdi.
        kod = kod if re.fullmatch(r"[a-z0-9_]{1,40}", kod) else "bilinmeyen"
        metin = "no walkable way to that destination" if kod == "walk_unreachable" else t("beklenmeyen", kod=kod)
        return durum, json.dumps({"detail": {"code": kod, "message": metin}}, ensure_ascii=False).encode()


def sozluk(ham):
    v = json.loads(ham)
    if type(v) is not dict:
        raise ValueError("nesne degil")
    return v


def hata_cevabi(durum, kod):
    return durum, json.dumps({"detail": {"code": kod, "message": t(kod)}}, ensure_ascii=False).encode()


def hata_metni(kod):
    return t(kod) if kod in HATALAR else t("beklenmeyen", kod=str(kod)[:40])


def kisalt(metin, sinir=42):
    return metin if len(metin) <= sinir else metin[:sinir - 1] + "…"


def kod_oku(durum, ham):
    return None if durum == 200 else json.loads(ham)["detail"]["code"]


class Istemci:
    def __init__(self, klasor):
        self.ayarlar = Ayarlar(klasor)
        self.hareket, self.kuyruk = Hat(self.ayarlar), Hat(self.ayarlar)
        self.durum = {"durum": "baslangic"}
        self.kart = None             # paylaşılan ekran kartının adı
        self.son_n8ro = self.gecikme = None
        self.gecikmeler = collections.deque(maxlen=24)  # son hareketler, ms
        self.gunluk_toplam = None    # bugünkü sürenin tamamı, saniye; eski geçit göndermez
        self.gunluk_kalan = ""       # bugün kalan saniye, None sınırsız, "" bilinmiyor
        self.sunucu = None
        self.paket, self.guncelleme_notu = None, ""  # bekleyen yeni sürüm ve son güncelleme mesajının kodu
        self._uyandir = threading.Event()
        self._dur = False

    def n8ro_istegi(self, yontem, yol, govde, kaynak=None):
        self.son_n8ro = bas = time.monotonic()
        cevap = self.hareket.cagir(yontem, yol, govde, kaynak)
        # Boş kaldığı için koltuğu gittiyse ve bekleyen yoksa kişi fark etmeden geri alınır.
        if yol == "/session/step" and kod_oku(*cevap) == "koltuk_yok":
            if self._kuyruk_iste("POST", "/kuyruk/katil").get("durum") == "koltukta":
                cevap = self.hareket.cagir(yontem, yol, govde, kaynak)
        if yol == "/session/step" and cevap[0] == 200:
            self.gecikme = round((time.monotonic() - bas) * 1000)
            self.gecikmeler.append(self.gecikme)
        return cevap

    def _kart_oku(self):
        durum, ham = self.kuyruk.cagir("GET", "/health")
        ad = sozluk(ham).get("gpu_device") if durum == 200 else None
        self.kart = str(ad)[:60] if ad else None
        return durum, ham

    def dene(self):
        """Bağlantı denemesi: [(tamam mı, ad, sonuç)]. Anahtar sonuçta yer almaz."""
        self.kuyruk.cagir("GET", "/kuyruk")  # ilk istek bağlantıyı kurar, süresi ölçülmez
        bas = time.monotonic()
        durum, ham = self.kuyruk.cagir("GET", "/kuyruk")
        ms, kod = round((time.monotonic() - bas) * 1000), kod_oku(durum, ham)
        if kod in ("ayar_yok", "adres_yok", "baglanti_yok", "sertifika"):
            return [(False, t("s_ulasma"), t(kod))]
        sonuc = [(True, t("s_ulasma"), t("s_ulasti", ms=ms))]
        if kod:
            return [*sonuc, (False, t("s_anahtar"), hata_metni(kod))]
        durum, ham = self._kart_oku()
        kod = kod_oku(durum, ham)
        return [*sonuc, (True, t("s_anahtar"), t("s_gecerli")),
                (not kod, t("s_ardy"), hata_metni(kod) if kod else t("s_hazir", kart=self.kart)),
                (self.son_n8ro is not None, t("n8ro"), self.n8ro_yazisi())]

    def n8ro_yazisi(self):
        if self.son_n8ro is None:
            return t("n8ro_yok")
        dakika = int((time.monotonic() - self.son_n8ro) // 60)
        return t("n8ro_sustu", n=dakika) if dakika else t("n8ro_var")

    def _kuyruk_iste(self, yontem, yol):
        durum, ham = self.kuyruk.cagir(yontem, yol)
        veri = sozluk(ham)
        if durum == 200:
            if type(veri.get("durum")) is not str:
                raise ValueError("durum")
            self.gunluk_kalan, self.gunluk_toplam = veri.get("gunluk_kalan", ""), veri.get("gunluk_sinir")
        self.durum = veri if durum == 200 else {"durum": "hata", "kod": veri["detail"]["code"]}
        return self.durum

    def katil(self):
        return self._kuyruk_iste("POST", "/kuyruk/katil")

    def baglan(self):
        """Yeni kaydedilen adres ve anahtarla sıraya girer; olmazsa nedeni pencerede görünür."""
        try:
            self.katil()
        except (ValueError, KeyError, TypeError):
            self.durum = {"durum": "hata", "kod": "baglanti_yok"}
        self.hemen_yokla()

    def ayril(self):
        return self._kuyruk_iste("POST", "/kuyruk/ayril")

    def yokla(self):
        """Sıradaki yerini korur ve pencereyi günceller."""
        while not self._dur:
            if self.ayarlar.anahtar:
                try:
                    if self._kuyruk_iste("GET", "/kuyruk")["durum"] != "hata" and not self.kart:
                        self._kart_oku()
                except Exception:  # karşıdan ne gelirse gelsin yoklama durmamalı
                    self.durum = {"durum": "hata", "kod": "baglanti_yok"}
            self._uyandir.wait(5)
            self._uyandir.clear()

    # --- N8RO'nun bağlandığı kapı ---
    def sunucu_ac(self, port=PORT, bekle=0):
        """bekle: güncellenen eski sürüm portu bırakana kadar kaç saniye denensin."""
        son = time.monotonic() + bekle
        while True:
            try:
                self.sunucu = YerelSunucu(self, port)
                break
            except OSError:
                if time.monotonic() >= son:
                    raise
                time.sleep(0.2)
        threading.Thread(target=self.sunucu.serve_forever, args=(0.1,), daemon=True).start()

    def sunucu_kapat(self):
        if self.sunucu:
            self.sunucu.shutdown()
            self.sunucu.server_close()
        self.sunucu = None

    # --- güncelleme ---
    def guncelleme_ara(self):
        try:
            self.paket = guncelleme.ara(SURUM, guvenli_baglam())
            self.guncelleme_notu = "" if self.paket else "g_yok"
        except guncelleme.GuncellemeHatasi:
            self.paket, self.guncelleme_notu = None, "g_guvensiz"
        except (OSError, http.client.HTTPException, ValueError):
            self.guncelleme_notu = "g_ulasilamadi"

    def guncelleme_bekcisi(self):
        while not self._dur:
            self.guncelleme_ara()
            if self.guncelleme_notu != "g_guvensiz":
                self.guncelleme_notu = ""  # kendiliğinden yapılan aramada yalnızca önemli olan söylenir
            time.sleep(GUNCELLEME_ARASI)

    def guncelle(self):
        """Yeni sürüm açıldıysa True; bu program artık kapanmalıdır. Koltuk bırakılmaz, yeni sürüm devam eder."""
        port = self.sunucu.server_port if self.sunucu else None
        try:
            geri = guncelleme.kur(self.paket["dosyalar"], BURASI)
        except OSError:
            self.guncelleme_notu = "g_yazilamadi"
            return False
        self.sunucu_kapat()
        try:
            if guncelleme.yeniyi_ac(BURASI, os.path.dirname(self.ayarlar.yol)):
                self._dur = True
                return True
        except OSError:
            pass
        guncelleme.geri_al(geri)
        self.paket, self.guncelleme_notu = None, "g_acilmadi"
        if port:
            self.sunucu_ac(port, 5)
        return False

    def hemen_yokla(self):
        self._uyandir.set()

    def kapat(self):
        self._dur = True
        self._uyandir.set()
        if self.durum.get("durum") in ("koltukta", "bekliyor", "sira_sende"):
            self.ayril()


# --- N8RO'nun bağlandığı yerel sunucu ---
class Isleyici(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 60
    disable_nagle_algorithm = True

    def log_message(self, *_):
        pass

    def _yaz(self, durum, ham=b""):
        self.send_response(durum)
        self.send_header("Content-Length", str(len(ham)))
        if ham:
            self.send_header("Content-Type", "application/json")
        kaynak = self.headers.get("Origin")
        if kaynak and YEREL_SAYFA.match(kaynak):
            self.send_header("Access-Control-Allow-Origin", kaynak)
            self.send_header("Vary", "Origin")
            if self.command == "OPTIONS":
                self.send_header("Access-Control-Allow-Methods", "GET, POST")
                self.send_header("Access-Control-Allow-Headers", "content-type")
                self.send_header("Access-Control-Allow-Private-Network", "true")
                self.send_header("Access-Control-Max-Age", "600")
        if self.close_connection:
            self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(ham)

    def _red(self, durum):
        self.close_connection = True
        self._yaz(durum, b'{"detail":"izin yok"}')

    def _isle(self):
        kaynak = self.headers.get("Origin")
        # Host denetimi, bir sitenin adını 127.0.0.1'e çevirip (DNS rebinding) girmesini engeller.
        if (self.headers.get("Host") not in (f"127.0.0.1:{self.server.server_port}",
                                             f"localhost:{self.server.server_port}")
                or (kaynak is not None and not YEREL_SAYFA.match(kaynak))
                # Yabancı sayfanın gizli resim/bağlantı isteği Origin taşımaz ama tarayıcı bunu yazar.
                or (kaynak is None and self.headers.get("Sec-Fetch-Site") == "cross-site")):
            return self._red(403)
        if self.command == "OPTIONS":
            return self._yaz(204)
        if (self.command, self.path) not in YOLLAR:
            return self._red(404)
        boylar = self.headers.get_all("Content-Length") or ["0"]
        boy = boylar[0]
        if self.headers.get("Transfer-Encoding") or len(boylar) > 1 or not (boy.isascii() and boy.isdigit() and len(boy) < 10):
            return self._red(400)
        if self.command == "GET" and int(boy):
            return self._red(400)  # okunmayan gövde sonraki istek sanılmasın
        if int(boy) > GOVDE_SINIRI:
            return self._red(413)
        govde = self.rfile.read(int(boy)) if self.command == "POST" else None
        # N8RO bir web sayfasından ister (Origin var), Claude'un betiği yazmaz. Geçit ikisine ayrı hareket oturumu açar.
        self._yaz(*self.server.istemci.n8ro_istegi(self.command, self.path, govde, "n8ro" if kaynak else "diger"))

    do_GET = do_POST = do_OPTIONS = _isle


class YerelSunucu(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, istemci, port=PORT):
        self.istemci = istemci
        super().__init__(("127.0.0.1", port), Isleyici)

    def server_bind(self):
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def handle_error(self, *_):
        pass  # N8RO bağlantıyı yarıda kesti


# --- pencere ---
def durum_yazisi(d):
    """(başlık, açıklama, düğme yazısı veya None, renk)"""
    ad, kalan = d.get("durum"), d.get("kalan_saniye")
    sure = f"{kalan // 60}:{kalan % 60:02d}" if type(kalan) is int else ""
    if ad == "baslangic":
        return t("d_baslangic"), t("a_baslangic"), None, "gri"
    if ad == "ayarsiz":
        return t("d_ayarsiz"), t("a_ayarsiz"), None, "gri"
    if ad == "disarida":
        n = d.get("bekleyen", 0)
        return t("d_disarida"), t("a_disarida", n=n) if n else t("a_disarida_bos"), t("b_disarida"), "gri"
    if ad == "bekliyor":
        return t("d_bekliyor", n=d.get("sira")), t("a_bekliyor"), t("b_bekliyor"), "sari"
    if ad == "sira_sende":
        return t("d_sira_sende"), t("a_sira_sende", sure=sure), t("b_sira_sende"), "sari"
    if ad == "koltukta":
        return t("d_koltukta"), t("a_koltukta_sure", sure=sure) if sure else t("a_koltukta"), t("b_koltukta"), "yesil"
    if ad == "hata":
        return t("d_hata"), hata_metni(d.get("kod")), t("b_hata"), "kirmizi"
    return t("d_yeni"), t("a_yeni"), t("b_hata"), "kirmizi"


# Renkler tema değişince yerinde yenilenir; kod her yerde RENK, DURUM ve TUR'a bakar.
ACIK = {"zemin": "#f1f5f2", "kart": "#ffffff", "yazi": "#14211d", "soluk": "#566660", "cizgi": "#dde5e0", "alan": "#8a9b94",
        "ana": "#0b6b57", "ust": "#0b4a3d", "ust_yazi": "#ffffff", "ust_soluk": "#cde3db",
        "yesil": "#0b6b57", "kirmizi": "#b3261e", "sari": "#8f5600", "rozet": "#dcf3ea", "iz": "#dfe8e3", "cubuk": "#c3d0c9",
        "hata": "#fdeceb", "hata_cizgi": "#f3c9c5", "yeni": "#fff6e2", "yeni_cizgi": "#f0dcae"}
KOYU = {"zemin": "#0f1614", "kart": "#19221f", "yazi": "#e7efeb", "soluk": "#a3b3ac", "cizgi": "#2b3733", "alan": "#6f827a",
        "ana": "#5cd6b4", "ust": "#0f4237", "ust_yazi": "#ffffff", "ust_soluk": "#cde3db",
        "yesil": "#5cd6b4", "kirmizi": "#ff9c8f", "sari": "#ffbe5c", "rozet": "#17453a", "iz": "#2f3d38", "cubuk": "#3b4a45",
        "hata": "#351b19", "hata_cizgi": "#5e2d29", "yeni": "#2e2614", "yeni_cizgi": "#57471f"}
# Üst paneldeki durum işareti; iki temada da koyu zemindedir.
DURUM = {"gri": "#a9c4bb", "yesil": "#5cd6b4", "sari": "#ffbe5c", "kirmizi": "#ff8f80"}
# (dolgu, üstüne gelince, yazı, çizgi, kapalı dolgu, kapalı yazı)
TUR_UST = {"ust_ana": ("#5cd6b4", "#86e4ca", "#06372c", None, "#2c6557", "#b9d3ca"),
           "ust_ikincil": ("#21594c", "#2f6a5c", "#ffffff", "#4b8374", "#21594c", "#b9d3ca")}
TUR_ACIK = {"ana": ("#0b6b57", "#095847", "#ffffff", None, "#dbe5e0", "#66766f"),
            "ikincil": ("#ffffff", "#e6eee9", "#14211d", "#d3ddd7", "#eef2ef", "#66766f"),
            "sade": ("#f1f5f2", "#e2ebe6", "#0b6b57", None, "#f1f5f2", "#66766f"),
            "kart_sade": ("#ffffff", "#e9f1ed", "#0b6b57", None, "#ffffff", "#66766f")}
TUR_KOYU = {"ana": ("#5cd6b4", "#86e4ca", "#06372c", None, "#26332f", "#8b9b94"),
            "ikincil": ("#1f2a26", "#2a3833", "#e7efeb", "#36443f", "#19221f", "#8b9b94"),
            "sade": ("#0f1614", "#1f2a26", "#5cd6b4", None, "#0f1614", "#8b9b94"),
            "kart_sade": ("#19221f", "#26332f", "#5cd6b4", None, "#19221f", "#8b9b94")}
RENK, TUR = dict(ACIK), {**TUR_ACIK, **TUR_UST}


def renkleri_sec(koyu):
    RENK.update(KOYU if koyu else ACIK)
    TUR.update(TUR_KOYU if koyu else TUR_ACIK)


def windows_koyu():
    """Windows'ta uygulamalar için koyu tema seçiliyse True."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
    except OSError:
        return False


ERISIM_BITTI = ("gunluk_sinir", "saat_disi", "kesildi", "engellendi", "durduruldu", "paylasim_kapali", "anahtar_gecersiz")


class Pencere:
    """Tek pencere, dört sayfa: ana, yardim, deneme, claude. Dil değişince sayfa yeniden çizilir."""

    def __init__(self, istemci):
        import tkinter as tk
        import cizim
        import tepsi
        try:
            ctypes.WinDLL("shcore").SetProcessDpiAwareness(1)  # yazılar bulanık görünmesin
        except (OSError, AttributeError):
            pass
        self.tk, self.cizim, self.i, self._cagrildi, self._mesgul = tk, cizim, istemci, False, False
        self._kuruluyor = self._bitti = False
        self._cizilen_g = None
        try:  # görev çubuğunda Python'ın değil bizim simgemiz görünsün
            ctypes.WinDLL("shell32").SetCurrentProcessExplicitAppUserModelID("BetterTogether.Istemci")
        except (OSError, AttributeError):
            pass
        self.kok = k = tk.Tk()
        self._olcek = k.winfo_fpixels("1i") / 96
        self._cizer = cizim.Cizer(k, self._olcek)
        self._logo = {}
        for boy in (32, 64, 256):
            try:
                self._logo[boy] = tk.PhotoImage(file=os.path.join(BURASI, f"logo-{boy}.png"))
            except tk.TclError:
                pass  # simge olmadan da çalışır
        if self._logo:
            k.iconphoto(True, *(self._logo[b] for b in sorted(self._logo, reverse=True)))
        k.resizable(False, False)
        k.protocol("WM_DELETE_WINDOW", self._kapat)
        k.bind("<Escape>", lambda _: self._vazgec())
        k.bind("<F1>", lambda _: self.sayfa_ac("yardim"))
        self.sayfa, self._acik_soru, self._sonuc = "ana", None, None
        self._duzenle, self._yazilan, self.adres = False, None, None
        self._onceki, self._ayriliyor, self._uyarildi, self._gizlendi = None, False, set(), False
        try:
            with open(os.path.join(BURASI, "logo-32.png"), "rb") as f:
                png = f.read()
        except OSError:
            png = b""
        self._tepsi = tepsi.Tepsi(TEPSI, png, t("pencere"), lambda: (t("tp_ac"), t("tp_cik")))
        k.bind("<Destroy>", lambda o: self._tepsi.kapat() if o.widget is k else None)
        self._tema_uygula()
        threading.Thread(target=istemci.yokla, daemon=True).start()
        threading.Thread(target=istemci.guncelleme_bekcisi, daemon=True).start()
        self._yenile()

    def _tema_uygula(self):
        self._koyu = self.i.ayarlar.koyu()
        renkleri_sec(self._koyu)
        self.kok.configure(bg=RENK["zemin"])
        self.sayfa_ac(self.sayfa)
        self.cizim.baslik_cubugu(self.kok, RENK["zemin"], RENK["yazi"], self._koyu)

    def _tema_degistir(self):
        self.i.ayarlar.tema_degistir()
        self._tema_uygula()

    # --- küçük parçalar ---
    def _px(self, n):
        return round(n * self._olcek)

    def _yazi(self, ust, metin="", boy=10, kalin=False, renk="yazi", en=408, **k):
        return self.tk.Label(ust, text=metin, bg=ust["bg"], fg=RENK[renk], justify="left", anchor="w", wraplength=self._px(en), bd=0, padx=0,
                             font=(self.cizim.KALIN if kalin else self.cizim.YAZI, boy), **k)

    def _dugme(self, ust, metin, islev, tur="ikincil", **k):
        return self.cizim.Dugme(ust, self._cizer, metin, islev, TUR[tur], kalin=tur in ("ana", "ust_ana"), **k)

    def _kutu(self, dolgu="kart", cizgi="cizgi", **k):
        c = self.cizim.Kutu(self.govde, self._cizer, RENK[dolgu], RENK[cizgi], **k)
        c.pack(fill="x", pady=(0, self._px(12)))
        return c.ic

    def _satir(self, ust, **k):
        s = self.tk.Frame(ust, bg=ust["bg"])
        s.pack(fill="x", **k)
        return s

    # --- sayfalar ---
    def sayfa_ac(self, ad):
        if self.sayfa == "ana" and self.adres:  # sayfa yeniden çizilirken yarım yazılan kaybolmasın
            odak = self.kok.focus_get()
            self._yazilan = self.adres.get(), self.anahtar.get(), odak is self.anahtar.giris
        self.sayfa, self.adres, self.dugme, self.bilgi = ad, None, None, {}
        for c in self.kok.winfo_children():
            c.destroy()
        self.kok.title(t("pencere"))
        dis = self.tk.Frame(self.kok, bg=RENK["zemin"], padx=self._px(20), pady=self._px(14))
        dis.pack()
        self.tk.Frame(dis, bg=RENK["zemin"], width=self._px(444)).pack()  # sayfalar aynı genişlikte kalsın
        ust = self._satir(dis, pady=(0, self._px(12)))
        logo = self._logo.get(64 if self._olcek >= 1.75 else 32)
        if ad != "ana":
            self._dugme(ust, "←", lambda: self.sayfa_ac("ana"), en=38).pack(side="left", padx=(0, self._px(10)))
        elif logo:
            self.tk.Label(ust, image=logo, bg=RENK["zemin"], bd=0).pack(side="left", padx=(0, self._px(10)))
        self._yazi(ust, t({"ana": "pencere", "yardim": "sorular", "deneme": "dene", "claude": "claude"}[ad]), 14, True, en=300).pack(side="left")
        diger = "en" if dil() == "tr" else "tr"
        self._dugme(ust, "English" if diger == "en" else "Türkçe", lambda: self.dil_degistir(diger), "sade").pack(side="right")
        tema = self._dugme(ust, "☀" if self._koyu else "☾", self._tema_degistir, "sade", en=38)
        tema.configure(font=("Segoe UI Symbol", 13))
        tema.pack(side="right")
        self.govde = self._satir(dis)
        getattr(self, "_sayfa_" + ad)()
        self._guncelle()

    def dil_degistir(self, yeni):
        self.i.ayarlar.dil_kaydet(yeni)
        if self.sayfa == "deneme":
            self._sonuc = None
        self.sayfa_ac(self.sayfa)

    def _vazgec(self):
        if self.sayfa != "ana" or self._duzenle:
            self._duzenle, self._yazilan, self.adres = False, None, None
            self.sayfa_ac("ana")

    def _guncelleme_hali(self):
        return self._kuruluyor, self.i.paket and self.i.paket["surum"], self.i.guncelleme_notu in GUNCELLEME_HATASI

    def _guncelleme_kutusu(self):
        self._cizilen_g = self._guncelleme_hali()
        if self._kuruluyor or self.i.guncelleme_notu in GUNCELLEME_HATASI:
            hata = not self._kuruluyor
            c = self._kutu("hata", "hata_cizgi") if hata else self._kutu()
            self._yazi(c, t(self.i.guncelleme_notu if hata else "g_kuruluyor"), renk="kirmizi" if hata else "yazi").pack(fill="x")
        elif self.i.paket:
            c = self._kutu("yeni", "yeni_cizgi", ic_bosluk=(18, 12))
            self._dugme(c, t("g_kur"), self._guncelleme_kur, "ana", en=100).pack(side="right")
            self._yazi(c, t("g_var", surum=self.i.paket["surum"]), kalin=True, en=290).pack(fill="x")
            self._yazi(c, self.i.paket["not"][dil()], 9, renk="soluk", en=290).pack(fill="x")

    def _guncelleme_kur(self):
        if self._kuruluyor or self._mesgul:
            return
        self._kuruluyor = True

        def calis():
            try:
                self._bitti = self.i.guncelle()
            finally:
                self._kuruluyor = False
        threading.Thread(target=calis, daemon=True).start()

    def _sayfa_ana(self):
        self._guncelleme_kutusu()
        kayitli = bool(self.i.ayarlar.anahtar)
        c = self._kutu("ust", "ust", ic_bosluk=(18, 18))
        satir = self._satir(c)
        self.nokta = self.tk.Label(satir, bg=c["bg"], bd=0)
        self.nokta.pack(side="left", padx=(0, self._px(12)))
        self.baslik = self._yazi(satir, boy=17, kalin=True, renk="ust_yazi", en=350)
        self.baslik.pack(side="left")
        self.aciklama = self._yazi(c, renk="ust_soluk", height=2 if kayitli else 1)
        self.aciklama.configure(anchor="nw")
        self.aciklama.pack(fill="x", pady=(self._px(10), 0))
        if kayitli:
            self.dugme = self._dugme(c, "", self._bas, "ust_ana", en=408, boy=42)
            self.dugme.pack(pady=(self._px(12), 0))
        if kayitli and not self._duzenle:
            self._bilgi_kutusu()
            self._baglanti_satiri()
        else:
            self._baglanti_formu()
        if not kayitli:  # ilk açılışta sıraya girmeden de okunabilsin
            alt = self._satir(self.govde)
            self._dugme(alt, t("tum_sorular", n=len(sorular())), lambda: self._sorulara_git(None), "sade", boy=28).pack(side="right")
            self._yazi(alt, t("sorular"), 11, True, en=300).pack(side="left")
            for n in range(3):
                self._soru_baglantisi(n)
        else:
            alt = self._satir(self.govde, pady=(self._px(2), 0))
            for n, (ad, islev) in enumerate((("sorular_kisa", lambda: self._sorulara_git(None)), ("claude", lambda: self.sayfa_ac("claude")),
                                             ("dene", self._dene))):
                self._dugme(alt, t(ad), islev, en=140).pack(side="left", padx=(self._px(12) if n else 0, 0))
        son = self._satir(self.govde, pady=(self._px(8), 0))
        self._dugme(son, t("g_ara"), lambda: self._arkada(self.i.guncelleme_ara), "sade", boy=30).pack(side="right")
        self.g_sonuc = self._yazi(son, boy=9, renk="soluk", en=290)
        self.g_sonuc.pack(side="left")

    def _bilgi_kutusu(self):
        b = self._kutu()
        for n, ad in enumerate(("kart", "n8ro", "gecikme", "bugun")):
            h = self.tk.Frame(b, bg=b["bg"])
            h.grid(row=n // 2, column=n % 2, sticky="nw", pady=(self._px(12) if n > 1 else 0, 0))
            b.columnconfigure(n % 2, minsize=self._px(204))
            self._yazi(h, t(ad), 9, renk="soluk", en=196).pack(fill="x")
            self.bilgi[ad] = self._yazi(h, kalin=True, en=196)
            self.bilgi[ad].pack(fill="x")
            if ad == "gecikme":
                self.grafik = self.tk.Canvas(h, width=self._px(189), height=self._px(18), bg=b["bg"], bd=0, highlightthickness=0)
                self.grafik.pack(anchor="w", pady=(self._px(4), 0))
                self._cizilen_grafik = None
        self.cubuk = self.tk.Label(h, bg=b["bg"], bd=0, image=self._sure_cubugu())  # "bugun"un altında
        self.cubuk.pack(anchor="w", pady=(self._px(6), 0))

    def _sure_cubugu(self):
        """Sınır yoksa veya bilinmiyorsa çubuk zeminle aynı renktedir; pencerenin boyu değişmesin diye yeri durur."""
        k, n, kart = self.i.gunluk_kalan, self.i.gunluk_toplam, RENK["kart"]
        var = type(k) is int and type(n) is int and n > 0
        oran = round(max(0, min(1, k / n)), 2) if var else 0
        renk = RENK["kirmizi" if var and k <= 60 else "sari" if var and k <= 300 else "yesil"]
        return self._cizer.cubuk(self._px(186), self._px(6), oran, renk, RENK["iz"] if var else kart, kart)

    def _gecikme_grafigi(self):
        """Son hareketler soldan sağa; uzun çubuk yavaş demektir. Bir istek 2 saniyelik harekettir, 2 saniyeyi aşarsa hareket takılır."""
        g = tuple(self.i.gecikmeler)
        if g == self._cizilen_grafik:
            return
        self._cizilen_grafik = g
        c, boy = self.grafik, self._px(18)
        c.delete("all")
        for n, ms in enumerate(g):
            x, h = self._px(8 * n), round(boy * min(1, max(ms, 10) / 1000) ** .5)  # karekök: tek yavaş hareket ötekileri ezmesin
            c.create_rectangle(x, boy - h, x + self._px(5), boy, width=0,
                               fill=RENK["kirmizi" if ms > 2000 else "sari" if ms > 1000 else "yesil"])

    def _baglanti_satiri(self):
        c = self._kutu(ic_bosluk=(18, 10))
        self._dugme(c, t("degistir"), self._duzenlemeye_gec, "kart_sade").pack(side="right")
        self._yazi(c, t("baglanti"), 9, renk="soluk", en=290).pack(fill="x")
        self._yazi(c, kisalt(self.i.ayarlar.adres.split("://")[-1]), kalin=True, en=300).pack(fill="x")

    def _duzenlemeye_gec(self):
        self._duzenle, self._yazilan = True, None
        self.sayfa_ac("ana")

    def _baglanti_formu(self):
        c, a = self._kutu(), self.i.ayarlar
        yazilan, self._yazilan = self._yazilan or (a.adres, "", bool(a.adres)), None
        renkler = RENK["kart"], RENK["yazi"], RENK["alan"], RENK["ana"]
        for ad, metin, k in (("adres", yazilan[0], {}), ("anahtar", yazilan[1], {"show": "•"})):
            ust = self._satir(c)
            self._yazi(ust, t(ad), 9, True, en=200).pack(side="left")
            if ad == "anahtar":
                self.goster = self._dugme(ust, t("goster"), self._goster, "kart_sade", boy=24)
                self.goster.pack(side="right")
            alan = self.cizim.Alan(c, self._cizer, metin, 408, renkler, **k)
            alan.pack(pady=(self._px(4), self._px(10)))
            alan.giris.bind("<Return>", lambda _: self._kaydet())
            setattr(self, ad, alan)
        self.not_ = self._yazi(c, boy=9, renk="soluk")
        if a.anahtar:
            self._not_yaz("anahtar_kayitli", "soluk")
        alt = self._satir(c)
        if a.anahtar:
            self._dugme(alt, t("vazgec"), self._vazgec, en=120, boy=42).pack(side="left", padx=(0, self._px(10)))
        self._dugme(alt, t("baglan"), self._kaydet, "ana", en=278 if a.anahtar else 408, boy=42).pack(side="left")
        if not a.anahtar:
            self._yazi(c, t("gizlilik"), 9, renk="soluk").pack(fill="x", pady=(self._px(10), 0))
        (self.anahtar if yazilan[2] else self.adres).giris.focus_set()

    def _not_yaz(self, ad, renk):
        self.not_.configure(text=t(ad), fg=RENK[renk])
        self.not_.pack(fill="x", pady=(0, self._px(10)), after=self.anahtar)

    def _goster(self):
        gizli = not self.anahtar.giris["show"]
        self.anahtar.giris.configure(show="•" if gizli else "")
        self.goster.ayarla(t("goster" if gizli else "gizle"))

    def _soru_baglantisi(self, n):
        b = self.tk.Button(self.govde, text="›  " + sorular()[n][0], command=lambda: self._sorulara_git(n), relief="flat", bd=0, anchor="w",
                           cursor="hand2", bg=RENK["zemin"], fg=RENK["ana"], activebackground=TUR["sade"][1], activeforeground=RENK["ana"],
                           highlightthickness=1, highlightbackground=RENK["zemin"], highlightcolor=RENK["ana"], font=(self.cizim.YAZI, 10), pady=0)
        b.bind("<Return>", lambda _: b.invoke())
        b.pack(fill="x")

    def _sorulara_git(self, n):
        self._acik_soru = n
        self.sayfa_ac("yardim")

    def _sayfa_yardim(self):
        c = self._kutu(ic_bosluk=(6, 10))
        self.metin = m = self.tk.Text(c, width=10, height=25, wrap="word", relief="flat", bd=0, bg=RENK["kart"], fg=RENK["yazi"],
                                      font=(self.cizim.YAZI, 10), padx=self._px(12), pady=0, cursor="arrow", highlightthickness=0)
        cubuk = self.cizim.Kaydirma(c, self._cizer, m, RENK["cubuk"], RENK["alan"])
        cubuk.pack(side="right", fill="y")
        m.configure(yscrollcommand=cubuk.set)
        m.pack(side="left", fill="both", expand=True)
        m.tag_configure("cevap", foreground=RENK["soluk"], lmargin1=self._px(18), lmargin2=self._px(18), spacing1=self._px(1), spacing3=self._px(3))
        m.tag_configure("bolum", foreground=RENK["ana"], font=(self.cizim.KALIN, 11), spacing1=self._px(18), spacing3=self._px(4))
        basliklar = {n: b for b, n in bolumler()}
        for n, (soru, cevap) in enumerate(sorular()):
            if n in basliklar:
                m.insert("end", basliklar[n] + "\n", "bolum")
            etiket = f"soru{n}"
            m.tag_configure(etiket, font=(self.cizim.KALIN if n == self._acik_soru else self.cizim.YAZI, 10), spacing1=self._px(6),
                            spacing3=self._px(6), lmargin2=self._px(18))
            m.tag_bind(etiket, "<Button-1>", lambda _, n=n: self._soru_ac(n))
            m.tag_bind(etiket, "<Enter>", lambda _, e=etiket: (m.configure(cursor="hand2"), m.tag_configure(e, foreground=RENK["ana"])))
            m.tag_bind(etiket, "<Leave>", lambda _, e=etiket: (m.configure(cursor="arrow"), m.tag_configure(e, foreground=RENK["yazi"])))
            m.insert("end", ("▾  " if n == self._acik_soru else "▸  ") + soru + "\n", etiket)
            if n == self._acik_soru:
                m.insert("end", cevap + "\n", "cevap")
        m.configure(state="disabled")
        if self._acik_soru is not None:
            self._soruyu_goster()

    def _soruyu_goster(self):
        self.kok.update_idletasks()
        self.metin.see(f"soru{self._acik_soru + 1}.first" if self._acik_soru + 1 < len(sorular()) else "end")
        self.metin.see(f"soru{self._acik_soru}.first")

    def _soru_ac(self, n):
        yer = self.metin.yview()[0]
        self._acik_soru = None if n == self._acik_soru else n
        self.sayfa_ac("yardim")
        self.kok.update_idletasks()
        self.metin.yview_moveto(yer)
        if self._acik_soru is not None:
            self._soruyu_goster()

    def _dene(self):
        self._sonuc = None
        self.sayfa_ac("deneme")

    def _sayfa_deneme(self):
        self.sonuc_kutusu = self._kutu()
        self._yazi(self.govde, t("deneme_not"), 9, renk="soluk", en=440).pack(fill="x", pady=(0, self._px(12)))
        self.kopya = self._dugme(self.govde, t("kopyala"), self._kopyala, en=444, boy=42)
        self.kopya.pack(anchor="w")
        self._cizilen = object()
        if self._sonuc is None:
            def calis():
                try:
                    self._sonuc = self.i.dene()
                except (ValueError, KeyError, TypeError):
                    self._sonuc = [(False, t("s_ulasma"), t("baglanti_yok"))]
            self._arkada(calis)

    def _sayfa_claude(self):
        c = self._kutu()
        self._yazi(c, t("c_ne")).pack(fill="x", pady=(0, self._px(12)))
        for n, adim in enumerate(t("c_adimlar").split("\n"), 1):
            s = self._satir(c, pady=self._px(3))
            boy = self._px(26)
            self.tk.Label(s, text=str(n), image=self._cizer.kutu(boy, boy, boy // 2, RENK["rozet"], c["bg"]), compound="center", bd=0, bg=c["bg"],
                          fg=RENK["ana"], font=(self.cizim.KALIN, 10)).pack(side="left", padx=(0, self._px(10)))
            self._yazi(s, adim, en=370).pack(side="left")
        self.kopya = self._dugme(c, t("c_kopyala"), lambda: self._panoya(kilavuz(dil())), "ana", en=408, boy=42)
        self.kopya.pack(pady=(self._px(14), 0))
        self._yazi(self.govde, t("c_not"), 9, renk="soluk", en=440).pack(fill="x")

    def _kopyala(self):
        self._panoya(self.sonuc_metni())

    def _panoya(self, metin):
        self.kok.clipboard_clear()
        self.kok.clipboard_append(metin)
        self.kopya.ayarla(t("kopyalandi"))

    def sonuc_metni(self):
        return "\n".join([f"BetterTogether {SURUM}  {time.strftime('%Y-%m-%d %H:%M')}  {self.i.ayarlar.adres}",
                          *(f"[{'OK' if ok else '!!'}] {ad}: {sonuc}" for ok, ad, sonuc in self._sonuc or [])])

    # --- olaylar ---
    def _arkada(self, is_):
        """Ağ beklerken pencere donmasın."""
        if self._mesgul:
            return
        self._mesgul = True

        def calis():
            try:
                is_()
            finally:
                self._mesgul = False
        threading.Thread(target=calis, daemon=True).start()

    def _bas(self):
        d = self.i.durum.get("durum")
        self._ayriliyor = d in ("bekliyor", "koltukta")  # kendi ayrılana "yerin gitti" denmez
        self._arkada({"disarida": self.i.katil, "sira_sende": self.i.katil, "bekliyor": self.i.ayril,
                      "koltukta": self.i.ayril}.get(d, self.i.hemen_yokla))

    def _kaydet(self):
        try:
            a = self.i.ayarlar
            # Kayıtlı anahtar kendiliğinden başka bir adrese gönderilmez; kişi yeniden yazmalıdır.
            if a.anahtar and not self.anahtar.get().strip() and not ayni_sunucu(self.adres.get(), a.adres):
                raise IstemciHatasi("adres_degisti")
            a.kaydet(self.adres.get(), self.anahtar.get() or a.anahtar)
        except (IstemciHatasi, OSError) as e:
            return self._not_yaz(str(e) if isinstance(e, IstemciHatasi) else "kaydedilemedi", "kirmizi")
        self.i.durum, self.i.kart = {"durum": "baslangic"}, None
        self._arkada(self.i.baglan)
        self._duzenle, self._yazilan, self.adres = False, None, None
        self.sayfa_ac("ana")

    def _guncelle(self):
        if self.sayfa == "ana" and self._cizilen_g != self._guncelleme_hali():
            return self.sayfa_ac("ana")
        if self.sayfa == "ana":
            p, n = self.i.paket, self.i.guncelleme_notu
            self._yaz(self.g_sonuc, t("surum", surum=SURUM) if p or not n or n in GUNCELLEME_HATASI else t(n))
            d = self.i.durum if self.i.ayarlar.anahtar else {"durum": "ayarsiz"}
            baslik, aciklama, dugme, renk = durum_yazisi(d)
            if d.get("durum") == "koltukta" and self.i.son_n8ro is None and d.get("kalan_saniye") is None:
                aciklama = t("n8ro_ipucu")
            self.nokta["image"] = self._cizer.durum(self._px(30), DURUM[renk], RENK["ust"])
            self._yaz(self.baslik, baslik), self._yaz(self.aciklama, aciklama)
            if self.dugme:  # çıkış düğmesi asıl iş gibi görünmesin
                self.dugme.ayarla(dugme or t("b_disarida"), TUR["ust_ikincil" if d.get("durum") in ("koltukta", "bekliyor") else "ust_ana"],
                                  bool(dugme) and not self._mesgul and not self._kuruluyor)
            if not self.bilgi:
                return
            k = self.i.gunluk_kalan
            self._yaz(self.bilgi["kart"], self.i.kart or t("kart_yok"))
            self._yaz(self.bilgi["n8ro"], self.i.n8ro_yazisi())
            self._yaz(self.bilgi["bugun"], t("bugun_sinirsiz") if k is None else t("bugun_kalan", n=-(-k // 60)) if type(k) is int
                      else t("bugun_yok"), "sari" if type(k) is int and k <= 300 else "yazi")
            self._gecikme_grafigi()
            resim = self._sure_cubugu()
            if self.cubuk["image"] != str(resim):
                self.cubuk["image"] = resim
            self._yaz(self.bilgi["gecikme"], f"{self.i.gecikme} ms" if self.i.gecikme else t("gecikme_yok"))
        elif self.sayfa == "deneme" and self._cizilen is not self._sonuc:
            self._cizilen = self._sonuc
            for c in self.sonuc_kutusu.winfo_children():
                c.destroy()
            for ok, ad, sonuc in self._sonuc or [(None, t("deneniyor"), "")]:
                s = self._satir(self.sonuc_kutusu, pady=self._px(5))
                self._yazi(s, {True: "✓", False: "✕", None: "…"}[ok], 12, True,
                           {True: "yesil", False: "kirmizi", None: "soluk"}[ok]).pack(side="left", anchor="n", padx=(0, self._px(10)))
                yan = self.tk.Frame(s, bg=s["bg"])
                yan.pack(side="left")
                self._yazi(yan, ad, kalin=True, en=370).pack(fill="x")
                if sonuc:
                    self._yazi(yan, sonuc, renk="soluk", en=370).pack(fill="x")
            self.kopya.ayarla(acik=bool(self._sonuc))

    def _yaz(self, etiket, metin, renk=None):
        if etiket["text"] != metin:
            etiket["text"] = metin
        if renk:
            etiket["fg"] = RENK[renk]

    def _yenile(self):
        if self._bitti:  # yeni sürüm açıldı
            return self.kok.destroy()
        if self.i.ayarlar.koyu() != self._koyu:  # Windows'un teması değişti
            self._tema_uygula()
        self._guncelle()
        self._bildir()
        while self._tepsi.olaylar:
            if self._tepsi.olaylar.popleft() == "ac":
                self._goster_pencere()
            elif not self._kuruluyor:
                return self._cik()
        if self.i.durum.get("durum") == "sira_sende":
            if not self._cagrildi:
                self._cagrildi = True
                self.sayfa_ac("ana")
                self.kok.bell()
                self.kok.deiconify()
                self.kok.attributes("-topmost", True)
        elif self._cagrildi:
            self._cagrildi = False
            self.kok.attributes("-topmost", False)
        self.kok.after(300, self._yenile)

    def _bildir(self):
        """Durum değişince Windows bildirimi; pencereye bakan kişiye gösterilmez."""
        v = self.i.durum
        d, kod, kalan, gunluk = v.get("durum"), v.get("kod"), v.get("kalan_saniye"), self.i.gunluk_kalan
        self._tepsi.ipucu(f"{t('pencere')}: {self.baslik['text']}" if self.sayfa == "ana" else t("pencere"))
        if d == "hata" and kod not in ERISIM_BITTI:
            return  # internetin bir anlık kopması bildirilmez
        once, self._onceki = self._onceki, d
        mesaj = None
        if d == "sira_sende" and once != d:
            mesaj = "tp_sira", durum_yazisi(v)[1]
        elif once in ("koltukta", "bekliyor", "sira_sende") and d in ("disarida", "hata") and not self._ayriliyor:
            mesaj = "tp_bitti", hata_metni(kod) if d == "hata" else t("tp_bitti_a")
        elif d == "koltukta":
            for ad, sn in (("gunluk", gunluk), ("kalan", kalan)):
                if type(sn) is not int or sn > 300:
                    self._uyarildi.discard(ad)
                elif ad not in self._uyarildi:
                    self._uyarildi.add(ad)
                    mesaj = "tp_az", t("tp_az_" + ad, n=max(1, -(-sn // 60)))
        if d not in ("koltukta", "bekliyor"):
            self._ayriliyor = False
        if mesaj and self.kok.focus_displayof() is None:
            self._tepsi.bildir(f"{t('pencere')}: {t(mesaj[0])}", mesaj[1])

    def _goster_pencere(self):
        self.kok.deiconify()
        self.kok.lift()
        self.kok.focus_force()

    def _kapat(self):
        """Sıradayken veya bağlıyken pencere kapanınca program saatin yanında sürer; yer kaybedilmez."""
        if self._kuruluyor:
            return  # dosyalar değişirken kapanmasın
        if not self._tepsi.var or self.i.durum.get("durum") not in ("bekliyor", "sira_sende", "koltukta"):
            return self._cik()
        self.kok.withdraw()
        if not self._gizlendi:
            self._gizlendi = True
            self._tepsi.bildir(f"{t('pencere')}: {t('tp_acik')}", t("tp_acik_a"))

    def _cik(self):
        self.kok.withdraw()
        t_ = threading.Thread(target=self.i.kapat, daemon=True)
        t_.start()
        t_.join(4)  # yeri bırakmayı dene, ama internet yoksa bekletme
        self.kok.destroy()


def main():
    klasor = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.environ["LOCALAPPDATA"], "ArdyIstemci")
    istemci = Istemci(klasor)
    isaret = sys.argv[2] if len(sys.argv) > 2 else None  # eski sürüm bizi açtı ve bu dosyayı bekliyor
    try:
        istemci.sunucu_ac(bekle=10 if isaret else 0)
    except OSError:
        if isaret:
            sys.exit(1)
        import tepsi
        if tepsi.onceki_ac(TEPSI):
            return  # zaten açık olan öne geldi
        import tkinter
        from tkinter import messagebox
        tkinter.Tk().withdraw()
        messagebox.showerror(t("pencere"), t("port_dolu"))
        return
    global _pencere  # program bitene kadar tutulur: Tk'yi başka iş parçacığı silerse Tcl çöker
    _pencere = p = Pencere(istemci)
    if isaret:
        p.kok.after(700, lambda: open(isaret, "w").close())
    p.kok.mainloop()
    istemci.sunucu_kapat()


if __name__ == "__main__":
    main()
