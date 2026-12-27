"""BetterTogether, ARDY istemcisi: N8RO'nun 127.0.0.1:9560'ta aradığı ARDY'nin yerine geçer, istekleri
kişinin anahtarıyla paylaşılan ekran kartına iletir. Yalnızca bu bilgisayardan erişilir.
"""
import base64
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
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

BURASI = os.path.dirname(os.path.abspath(__file__))
if BURASI not in sys.path:
    sys.path.append(BURASI)  # sona: buradaki bir dosya Python'ınkinin yerine geçemez; paket Python'ı -I ile açar; yanındaki dosyayı kendiliğinden görmez

import guncelleme  # noqa: E402
from metinler import HATALAR, bolumler, dil, dil_sec, sorular, t, windows_dili  # noqa: E402

SURUM = "1.2.0"
PORT = 9560
KOKLER = os.path.join(BURASI, "kok-sertifikalar.pem")
BAGLANMA_SURESI, DENEME = 3, 4
GUNCELLEME_ARASI = 6 * 3600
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

    def _bir(self, yontem, yol, govde):
        eski = self._ac()
        try:
            self._bag.request(yontem, yol, govde, {
                "Authorization": "Bearer " + self._ayarlar.anahtar, "X-Cihaz": self._ayarlar.cihaz, "Accept-Encoding": "gzip",
                "Content-Type": "application/json"})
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

    def cagir(self, yontem, yol, govde=None):
        if not self._ayarlar.anahtar:
            return hata_cevabi(503, "ayar_yok")
        kod = "baglanti_yok"
        with self._kilit:
            try:
                sonuc = self._bir(yontem, yol, govde)
                if sonuc is None:
                    self.kapat()
                    sonuc = self._bir(yontem, yol, govde)
            except ssl.SSLCertVerificationError:
                sonuc, kod = None, "sertifika"
            except socket.gaierror:
                sonuc, kod = None, "adres_yok"
            except (OSError, EOFError, http.client.HTTPException, IstemciHatasi):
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
        return hata_cevabi(durum, kod) if kod in HATALAR else (durum, ham)


def sozluk(ham):
    v = json.loads(ham)
    if type(v) is not dict:
        raise ValueError("nesne degil")
    return v


def hata_cevabi(durum, kod):
    return durum, json.dumps({"detail": {"code": kod, "message": t(kod)}}, ensure_ascii=False).encode()


def hata_metni(kod):
    return t(kod) if kod in HATALAR else t("beklenmeyen", kod=str(kod)[:40])


def kod_oku(durum, ham):
    return None if durum == 200 else json.loads(ham)["detail"]["code"]


class Istemci:
    def __init__(self, klasor):
        self.ayarlar = Ayarlar(klasor)
        self.hareket, self.kuyruk = Hat(self.ayarlar), Hat(self.ayarlar)
        self.durum = {"durum": "baslangic"}
        self.kart = None             # paylaşılan ekran kartının adı
        self.son_n8ro = self.gecikme = None
        self.gunluk_kalan = ""       # bugün kalan saniye, None sınırsız, "" bilinmiyor
        self.sunucu = None
        self.paket, self.guncelleme_notu = None, ""  # bekleyen yeni sürüm ve son güncelleme mesajının kodu
        self._uyandir = threading.Event()
        self._dur = False

    def n8ro_istegi(self, yontem, yol, govde):
        self.son_n8ro = bas = time.monotonic()
        cevap = self.hareket.cagir(yontem, yol, govde)
        # Boş kaldığı için koltuğu gittiyse ve bekleyen yoksa kişi fark etmeden geri alınır.
        if yol == "/session/step" and kod_oku(*cevap) == "koltuk_yok":
            if self._kuyruk_iste("POST", "/kuyruk/katil").get("durum") == "koltukta":
                cevap = self.hareket.cagir(yontem, yol, govde)
        if yol == "/session/step" and cevap[0] == 200:
            self.gecikme = round((time.monotonic() - bas) * 1000)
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
            self.gunluk_kalan = veri.get("gunluk_kalan", "")
        self.durum = veri if durum == 200 else {"durum": "hata", "kod": veri["detail"]["code"]}
        return self.durum

    def katil(self):
        return self._kuyruk_iste("POST", "/kuyruk/katil")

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
        self._yaz(*self.server.istemci.n8ro_istegi(self.command, self.path, govde))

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
        return t("d_ayarsiz"), t("a_ayarsiz"), t("b_ayarsiz"), "gri"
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


RENK = {"zemin": "#f4f5f2", "kart": "#ffffff", "yazi": "#1c2321", "soluk": "#5d6764", "cizgi": "#dde1dc", "ana": "#0b6b57",
        "gri": "#8a9490", "yesil": "#0b6b57", "sari": "#b36b00", "kirmizi": "#b3261e"}


class Pencere:
    """Tek pencere, dört sayfa: ana, ayar, yardim, deneme. Dil değişince sayfa yeniden çizilir."""

    def __init__(self, istemci):
        import tkinter as tk
        try:
            ctypes.WinDLL("shcore").SetProcessDpiAwareness(1)  # yazılar bulanık görünmesin
        except (OSError, AttributeError):
            pass
        self.tk, self.i, self._cagrildi, self._mesgul = tk, istemci, False, False
        self._kuruluyor = self._bitti = False
        self._cizilen_g = None
        try:  # görev çubuğunda Python'ın değil bizim simgemiz görünsün
            ctypes.WinDLL("shell32").SetCurrentProcessExplicitAppUserModelID("BetterTogether.Istemci")
        except (OSError, AttributeError):
            pass
        self.kok = k = tk.Tk()
        self._olcek = k.winfo_fpixels("1i") / 96
        self._logo = {}
        for boy in (32, 64, 256):
            try:
                self._logo[boy] = tk.PhotoImage(file=os.path.join(BURASI, f"logo-{boy}.png"))
            except tk.TclError:
                pass  # simge olmadan da çalışır
        if self._logo:
            k.iconphoto(True, *(self._logo[b] for b in sorted(self._logo, reverse=True)))
        k.configure(bg=RENK["zemin"])
        k.resizable(False, False)
        k.protocol("WM_DELETE_WINDOW", self._kapat)
        k.bind("<Escape>", lambda _: self.sayfa_ac("ana"))
        k.bind("<F1>", lambda _: self.sayfa_ac("yardim"))
        self.sayfa, self._acik_soru, self._sonuc = "ana", None, None
        self.sayfa_ac("ana")
        threading.Thread(target=istemci.yokla, daemon=True).start()
        threading.Thread(target=istemci.guncelleme_bekcisi, daemon=True).start()
        self._yenile()

    # --- küçük parçalar ---
    def _px(self, n):
        return round(n * self._olcek)

    def _yazi(self, ust, metin="", boy=10, kalin=False, renk="yazi", en=404, **k):
        return self.tk.Label(ust, text=metin, bg=ust["bg"], fg=RENK[renk], justify="left", anchor="w", wraplength=self._px(en),
                             font=("Segoe UI", boy, "bold" if kalin else "normal"), **k)

    def _dugme(self, ust, metin, islev, ana=False, **k):
        renk = {"bg": RENK["ana"], "fg": "#ffffff", "activebackground": "#095847", "activeforeground": "#ffffff"} if ana else \
               {"bg": RENK["kart"], "fg": RENK["yazi"], "activebackground": RENK["zemin"]}
        b = self.tk.Button(ust, text=metin, command=islev, relief="flat", bd=0, padx=self._px(14), pady=self._px(6), cursor="hand2",
                           highlightthickness=1, highlightbackground=RENK["ana" if ana else "cizgi"], highlightcolor=RENK["yazi"],
                           disabledforeground="#c9d6d1" if ana else RENK["gri"],
                           font=("Segoe UI", 10, "bold" if ana else "normal"), **renk, **k)
        b.bind("<Return>", lambda _: b.invoke())
        return b

    def _kutu(self):
        c = self.tk.Frame(self.govde, bg=RENK["kart"], highlightthickness=1, highlightbackground=RENK["cizgi"], highlightcolor=RENK["cizgi"],
                          padx=self._px(18), pady=self._px(16))
        c.pack(fill="x", pady=(0, self._px(12)))
        return c

    # --- sayfalar ---
    def sayfa_ac(self, ad):
        self.sayfa = ad
        for c in self.kok.winfo_children():
            c.destroy()
        self.kok.title(t("pencere"))
        dis = self.tk.Frame(self.kok, bg=RENK["zemin"], padx=self._px(20), pady=self._px(16))
        dis.pack()
        self.tk.Frame(dis, bg=RENK["zemin"], width=self._px(442)).pack()  # sayfalar aynı genişlikte kalsın
        ust = self.tk.Frame(dis, bg=RENK["zemin"])
        ust.pack(fill="x", pady=(0, self._px(12)))
        logo = self._logo.get(64 if self._olcek >= 1.75 else 32)
        if ad == "ana" and logo:
            self.tk.Label(ust, image=logo, bg=RENK["zemin"]).pack(side="left", padx=(0, self._px(10)))
        self._yazi(ust, t("pencere") if ad == "ana" else t({"ayar": "ayarlar", "yardim": "yardim", "deneme": "dene"}[ad]),
                   14, True).pack(side="left")
        diger = "en" if dil() == "tr" else "tr"
        self._dugme(ust, "English" if diger == "en" else "Türkçe", lambda: self.dil_degistir(diger)).pack(side="right")
        if ad == "ana":
            self._dugme(ust, t("yardim"), lambda: self.sayfa_ac("yardim")).pack(side="right", padx=self._px(8))
        else:
            self._dugme(ust, t("geri"), lambda: self.sayfa_ac("ana")).pack(side="right", padx=self._px(8))
        self.govde = self.tk.Frame(dis, bg=RENK["zemin"])
        self.govde.pack(fill="x")
        getattr(self, "_sayfa_" + ad)()
        self._guncelle()

    def dil_degistir(self, yeni):
        self.i.ayarlar.dil_kaydet(yeni)
        if self.sayfa == "deneme":
            self._sonuc = None
        yazilan = (self.adres.get(), self.anahtar.get()) if self.sayfa == "ayar" else None
        self.sayfa_ac(self.sayfa)
        if yazilan:
            self.adres.set(yazilan[0]), self.anahtar.set(yazilan[1])

    def _guncelleme_hali(self):
        return self._kuruluyor, self.i.paket and self.i.paket["surum"], self.i.guncelleme_notu

    def _guncelleme_kutusu(self):
        self._cizilen_g = self._guncelleme_hali()
        if self._kuruluyor or self.i.guncelleme_notu in ("g_guvensiz", "g_acilmadi", "g_yazilamadi"):
            hata = not self._kuruluyor
            c = self._kutu()
            self._yazi(c, t(self.i.guncelleme_notu if hata else "g_kuruluyor"), renk="kirmizi" if hata else "yazi").pack(fill="x")
        elif self.i.paket:
            c = self._kutu()
            self._dugme(c, t("g_kur"), self._guncelleme_kur, ana=True).pack(side="right")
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
        c = self._kutu()
        satir = self.tk.Frame(c, bg=c["bg"])
        satir.pack(fill="x")
        self.nokta = self.tk.Label(satir, text="●", bg=c["bg"], font=("Segoe UI", 14))
        self.nokta.pack(side="left", padx=(0, self._px(8)))
        self.baslik = self._yazi(satir, boy=16, kalin=True, en=370)
        self.baslik.pack(side="left")
        self.aciklama = self._yazi(c, renk="soluk", height=3)
        self.aciklama.configure(anchor="nw")
        self.aciklama.pack(fill="x", pady=(self._px(6), self._px(10)))
        self.dugme = self._dugme(c, "", self._bas, ana=True)
        self.dugme.pack(fill="x")
        self.bilgi = {}
        if self.i.ayarlar.anahtar:  # ilk açılışta gösterecek bilgi yok, yerinde sorular durur
            self._bilgi_kutusu()
        self._soru_kutusu()
        alt = self.tk.Frame(self.govde, bg=RENK["zemin"])
        alt.pack(fill="x")
        self._dugme(alt, t("ayarlar"), lambda: self.sayfa_ac("ayar")).pack(side="left")
        self._dugme(alt, t("dene"), self._dene).pack(side="left", padx=self._px(8))
        self._yazi(alt, t("surum", surum=SURUM), 9, renk="soluk").pack(side="right")

    def _bilgi_kutusu(self):
        b = self._kutu()
        b.columnconfigure(1, weight=1)
        for n, ad in enumerate(("kart", "n8ro", "gecikme", "bugun")):
            self._yazi(b, t(ad), renk="soluk", en=150).grid(row=n, column=0, sticky="w", pady=self._px(2), padx=(0, self._px(16)))
            self.bilgi[ad] = self._yazi(b, en=260)
            self.bilgi[ad].grid(row=n, column=1, sticky="w")
        self.ipucu = self._yazi(self.govde, renk="soluk", en=440, height=2)
        self.ipucu.configure(anchor="nw")
        self.ipucu.pack(fill="x", pady=(0, self._px(10)))

    def _soru_kutusu(self):
        """Giriş ekranındaki SSS; anahtar ve sıra gerekmez. Anahtarı kayıtlı olana tek satır yeter."""
        if not self.i.ayarlar.anahtar:
            c = self._kutu()
            self._yazi(c, t("sorular"), 11, True).pack(fill="x", pady=(0, self._px(4)))
            for n in range(4):
                self._soru_baglantisi(c, "▸  " + sorular()[n][0], n)
            self._soru_baglantisi(c, t("tum_sorular", n=len(sorular())), None, "ana")
        else:
            self._dugme(self.govde, t("sorular"), lambda: self._sorulara_git(None)).pack(fill="x", pady=(0, self._px(8)))

    def _soru_baglantisi(self, ust, metin, n, renk="yazi"):
        b = self.tk.Button(ust, text=metin, command=lambda: self._sorulara_git(n), relief="flat", bd=0, anchor="w", cursor="hand2",
                           bg=ust["bg"], fg=RENK[renk], activebackground=RENK["zemin"], highlightthickness=1,
                           highlightbackground=ust["bg"], highlightcolor=RENK["ana"], font=("Segoe UI", 10), pady=self._px(2))
        b.bind("<Return>", lambda _: b.invoke())
        b.pack(fill="x")

    def _sorulara_git(self, n):
        self._acik_soru = n
        self.sayfa_ac("yardim")

    def _sayfa_ayar(self):
        c, a = self._kutu(), self.i.ayarlar
        self.adres, self.anahtar = self.tk.StringVar(value=a.adres), self.tk.StringVar()
        goster = self.tk.BooleanVar(value=False)

        def giris(ad, degisken, **k):
            self._yazi(c, t(ad), 9, renk="soluk").pack(fill="x")
            e = self.tk.Entry(c, textvariable=degisken, font=("Segoe UI", 11), relief="flat", highlightthickness=1, bg="#ffffff",
                              fg=RENK["yazi"], highlightbackground=RENK["gri"], highlightcolor=RENK["ana"], **k)
            e.pack(fill="x", ipady=self._px(5), pady=(self._px(2), self._px(10)))
            e.bind("<Return>", lambda _: self._kaydet())
            return e
        ilk = giris("adres", self.adres)
        anahtar = giris("anahtar", self.anahtar, show="•")
        self.tk.Checkbutton(c, text=t("goster"), variable=goster, bg=c["bg"], activebackground=c["bg"], font=("Segoe UI", 9),
                            command=lambda: anahtar.configure(show="" if goster.get() else "•")).pack(anchor="w")
        self.not_ = self._yazi(c, t("anahtar_kayitli" if a.anahtar else "anahtar_iste"), renk="soluk")
        self.not_.pack(fill="x", pady=self._px(8))
        self._dugme(c, t("kaydet"), self._kaydet, ana=True).pack(fill="x")
        self._yazi(self.govde, t("gizlilik"), 9, renk="soluk", en=440).pack(fill="x")
        alt = self.tk.Frame(self.govde, bg=RENK["zemin"])
        alt.pack(fill="x", pady=(self._px(10), 0))
        self._dugme(alt, t("g_ara"), lambda: self._arkada(self.i.guncelleme_ara)).pack(side="right")
        self.g_sonuc = self._yazi(alt, renk="soluk", en=280)
        self.g_sonuc.pack(side="left")
        (anahtar if a.adres else ilk).focus_set()

    def _sayfa_yardim(self):
        self._yazi(self.govde, t("sorular"), 11, True).pack(fill="x", pady=(0, self._px(8)))
        cerceve = self.tk.Frame(self.govde, bg=RENK["kart"], highlightthickness=1, highlightbackground=RENK["cizgi"])
        cerceve.pack(fill="x")
        cubuk = self.tk.Scrollbar(cerceve)
        cubuk.pack(side="right", fill="y")
        self.metin = m = self.tk.Text(cerceve, width=10, height=19, wrap="word", relief="flat", bg=RENK["kart"], fg=RENK["yazi"],
                                      font=("Segoe UI", 10), padx=self._px(16), pady=self._px(10), cursor="arrow",
                                      yscrollcommand=cubuk.set, highlightthickness=0)
        m.pack(side="left", fill="both", expand=True)
        cubuk.configure(command=m.yview)
        m.tag_configure("cevap", foreground=RENK["soluk"], lmargin1=self._px(18), lmargin2=self._px(18), spacing3=self._px(3))
        m.tag_configure("bolum", foreground=RENK["ana"], font=("Segoe UI", 9, "bold"), spacing1=self._px(14), spacing3=self._px(2))
        basliklar = {n: b for b, n in bolumler()}
        for n, (soru, cevap) in enumerate(sorular()):
            if n in basliklar:
                m.insert("end", basliklar[n] + "\n", "bolum")
            etiket = f"soru{n}"
            m.tag_configure(etiket, font=("Segoe UI", 10, "bold"), spacing1=self._px(8), spacing3=self._px(4), lmargin2=self._px(18))
            m.tag_bind(etiket, "<Button-1>", lambda _, n=n: self._soru_ac(n))
            m.tag_bind(etiket, "<Enter>", lambda _: m.configure(cursor="hand2"))
            m.tag_bind(etiket, "<Leave>", lambda _: m.configure(cursor="arrow"))
            m.insert("end", ("▾  " if n == self._acik_soru else "▸  ") + soru + "\n", etiket)
            if n == self._acik_soru:
                m.insert("end", cevap + "\n", "cevap")
        m.configure(state="disabled")

    def _soru_ac(self, n):
        yer = self.metin.yview()[0]
        self._acik_soru = None if n == self._acik_soru else n
        self.sayfa_ac("yardim")
        self.kok.update_idletasks()
        self.metin.yview_moveto(yer)
        if self._acik_soru is not None:
            self.metin.see(f"soru{n + 1}.first" if n + 1 < len(sorular()) else "end")
            self.metin.see(f"soru{n}.first")

    def _dene(self):
        self._sonuc = None
        self.sayfa_ac("deneme")

    def _sayfa_deneme(self):
        self.sonuc_kutusu = self._kutu()
        self._yazi(self.govde, t("deneme_not"), 9, renk="soluk", en=440).pack(fill="x", pady=(0, self._px(10)))
        self.kopya = self._dugme(self.govde, t("kopyala"), self._kopyala, state="disabled")
        self.kopya.pack(anchor="w")
        self._cizilen = object()
        if self._sonuc is None:
            def calis():
                try:
                    self._sonuc = self.i.dene()
                except (ValueError, KeyError, TypeError):
                    self._sonuc = [(False, t("s_ulasma"), t("baglanti_yok"))]
            self._arkada(calis)

    def _kopyala(self):
        self.kok.clipboard_clear()
        self.kok.clipboard_append(self.sonuc_metni())
        self.kopya["text"] = t("kopyalandi")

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
        if not self.i.ayarlar.anahtar:
            return self.sayfa_ac("ayar")
        d = self.i.durum.get("durum")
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
            self.not_.configure(text=t(str(e) if isinstance(e, IstemciHatasi) else "kaydedilemedi"), fg=RENK["kirmizi"])
            return
        self.i.durum, self.i.kart = {"durum": "baslangic"}, None
        self.i.hemen_yokla()
        self.sayfa_ac("ana")

    def _guncelle(self):
        if self.sayfa == "ana" and self._cizilen_g != self._guncelleme_hali():
            return self.sayfa_ac("ana")
        if self.sayfa == "ayar":
            p, n = self.i.paket, self.i.guncelleme_notu
            self.g_sonuc["text"] = t("g_var", surum=p["surum"]) if p else t(n) if n else t("surum", surum=SURUM)
        elif self.sayfa == "ana":
            d = self.i.durum if self.i.ayarlar.anahtar else {"durum": "ayarsiz"}
            baslik, aciklama, dugme, renk = durum_yazisi(d)
            self.nokta["fg"] = RENK[renk]
            self.baslik["text"], self.aciklama["text"] = baslik, aciklama
            self.dugme.configure(text=dugme or t("b_disarida"),
                                 state="normal" if dugme and not self._mesgul and not self._kuruluyor else "disabled")
            ayril = d.get("durum") in ("koltukta", "bekliyor")  # çıkış düğmesi asıl iş gibi görünmesin
            self.dugme.configure(bg="#e6e9e5" if ayril else RENK["ana"], fg=RENK["yazi"] if ayril else "#ffffff",
                                 activebackground=RENK["zemin"] if ayril else "#095847",
                                 activeforeground=RENK["yazi"] if ayril else "#ffffff",
                                 highlightbackground=RENK["gri" if ayril else "ana"])
            if not self.bilgi:
                return
            self.bilgi["kart"]["text"] = self.i.kart or t("kart_yok")
            self.bilgi["n8ro"]["text"] = self.i.n8ro_yazisi()
            k = self.i.gunluk_kalan
            az = type(k) is int and k <= 300
            self.bilgi["bugun"].configure(fg=RENK["sari" if az else "yazi"], text=(
                t("bugun_sinirsiz") if k is None else t("bugun_kalan", n=-(-k // 60)) if type(k) is int else t("bugun_yok")))
            self.bilgi["gecikme"]["text"] = f"{self.i.gecikme} ms" if self.i.gecikme else t("gecikme_yok")
            self.ipucu["text"] = t("n8ro_ipucu") if d.get("durum") == "koltukta" and self.i.son_n8ro is None else ""
        elif self.sayfa == "deneme" and self._cizilen is not self._sonuc:
            self._cizilen = self._sonuc
            for c in self.sonuc_kutusu.winfo_children():
                c.destroy()
            for ok, ad, sonuc in self._sonuc or [(None, t("deneniyor"), "")]:
                s = self.tk.Frame(self.sonuc_kutusu, bg=RENK["kart"])
                s.pack(fill="x", pady=self._px(3))
                self._yazi(s, {True: "✓", False: "✗", None: "…"}[ok], 11, True,
                           {True: "yesil", False: "kirmizi", None: "soluk"}[ok]).pack(side="left", anchor="n", padx=(0, self._px(8)))
                self._yazi(s, f"{ad}: {sonuc}" if sonuc else ad, en=370).pack(side="left")
            self.kopya["state"] = "normal" if self._sonuc else "disabled"

    def _yenile(self):
        if self._bitti:  # yeni sürüm açıldı
            return self.kok.destroy()
        self._guncelle()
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

    def _kapat(self):
        if self._kuruluyor:
            return  # dosyalar değişirken kapanmasın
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
        import tkinter
        from tkinter import messagebox
        tkinter.Tk().withdraw()
        messagebox.showerror(t("pencere"), t("port_dolu"))
        return
    p = Pencere(istemci)
    if isaret:
        p.kok.after(700, lambda: open(isaret, "w").close())
    p.kok.mainloop()
    istemci.sunucu_kapat()


if __name__ == "__main__":
    main()
