"""Saatin yanındaki simge ve Windows bildirimleri. Ek paket gerekmez.

Simgenin kendi iş parçacığı vardır; tıklamalar `olaylar` listesine yazılır, pencere oradan okur."""
import collections
import ctypes
import threading
from ctypes import wintypes as w

SIMGE, GOSTER, KAPAN = 0x8001, 0x8002, 0x8003  # kendi pencere mesajlarımız
SOL, SAG, BILDIRIME_TIK = 0x0202, 0x0205, 0x0405
_ISLEV = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)


class _Sinif(ctypes.Structure):
    _fields_ = [("style", w.UINT), ("islev", _ISLEV), ("a", ctypes.c_int), ("b", ctypes.c_int), ("ornek", w.HINSTANCE), ("simge", w.HANDLE),
                ("imlec", w.HANDLE), ("zemin", w.HANDLE), ("menu", w.LPCWSTR), ("ad", w.LPCWSTR)]


class _Veri(ctypes.Structure):
    _fields_ = [("boy", w.DWORD), ("pencere", w.HWND), ("no", w.UINT), ("alanlar", w.UINT), ("mesaj", w.UINT), ("simge", w.HANDLE),
                ("ipucu", w.WCHAR * 128), ("hal", w.DWORD), ("hal_maske", w.DWORD), ("metin", w.WCHAR * 256), ("surum", w.UINT),
                ("baslik", w.WCHAR * 64), ("tur", w.DWORD), ("guid", w.DWORD * 4), ("buyuk", w.HANDLE)]


def _u():
    u = ctypes.WinDLL("user32")
    u.DefWindowProcW.restype, u.DefWindowProcW.argtypes = ctypes.c_ssize_t, [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    u.CreateWindowExW.restype = w.HWND
    u.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, *[ctypes.c_int] * 4, w.HWND, w.HANDLE, w.HINSTANCE, w.LPVOID]
    u.CreateIconFromResourceEx.restype = w.HANDLE
    u.CreateIconFromResourceEx.argtypes = [ctypes.c_char_p, w.DWORD, w.BOOL, w.DWORD, ctypes.c_int, ctypes.c_int, w.UINT]
    u.CreatePopupMenu.restype = w.HANDLE
    u.AppendMenuW.argtypes = [w.HANDLE, w.UINT, ctypes.c_size_t, w.LPCWSTR]
    u.SetMenuDefaultItem.argtypes = [w.HANDLE, w.UINT, w.UINT]
    u.TrackPopupMenu.argtypes = [w.HANDLE, w.UINT, *[ctypes.c_int] * 3, w.HWND, w.LPVOID]
    u.FindWindowW.restype, u.FindWindowW.argtypes = w.HWND, [w.LPCWSTR, w.LPCWSTR]
    for f, tur in ((u.PostMessageW, [w.HWND, w.UINT, w.WPARAM, w.LPARAM]), (u.SetForegroundWindow, [w.HWND]), (u.DestroyWindow, [w.HWND]),
                   (u.DestroyMenu, [w.HANDLE]), (u.DestroyIcon, [w.HANDLE]), (u.UnregisterClassW, [w.LPCWSTR, w.HINSTANCE])):
        f.argtypes = tur
    return u


def onceki_ac(sinif):
    """Program zaten açıksa penceresini öne getirir."""
    u = _u()
    p = u.FindWindowW(sinif, None)
    if p:
        u.AllowSetForegroundWindow(w.DWORD(-1))
        u.PostMessageW(p, GOSTER, 0, 0)
    return bool(p)


class Tepsi:
    def __init__(self, sinif, png, ipucu, menu):
        """menu: (aç, çık) metinlerini veren işlev; dil değişince de doğru kalır."""
        self.olaylar, self.var = collections.deque(maxlen=20), False
        self._sinif, self._png, self._menu, self._ipucu, self._pencere = sinif, png, menu, ipucu, None
        hazir = threading.Event()
        self._is = threading.Thread(target=self._calis, args=(hazir,), daemon=True)
        self._is.start()
        hazir.wait(3)

    def _calis(self, hazir):
        try:
            self._u, self._s = _u(), ctypes.WinDLL("shell32")
            self._s.Shell_NotifyIconW.argtypes = [w.DWORD, ctypes.POINTER(_Veri)]
            k = ctypes.WinDLL("kernel32")
            k.GetModuleHandleW.restype, k.GetModuleHandleW.argtypes = w.HMODULE, [w.LPCWSTR]
            ornek = k.GetModuleHandleW(None)
            self._yeniden = self._u.RegisterWindowMessageW("TaskbarCreated")
            self._islev = _ISLEV(self._mesaj)  # nesnede tutulur; silinirse Windows boşa çağırır
            c = _Sinif(islev=self._islev, ornek=ornek, ad=self._sinif)
            if not self._u.RegisterClassW(ctypes.byref(c)):
                return
            self._pencere = self._u.CreateWindowExW(0, self._sinif, "BetterTogether", 0, 0, 0, 0, 0, None, None, ornek, None)
            self._simge = self._u.CreateIconFromResourceEx(self._png, len(self._png), True, 0x30000, 0, 0, 0)
            self.var = bool(self._pencere and self._simge and self._ekle())
        except (OSError, AttributeError):
            return
        finally:
            hazir.set()
        m = w.MSG()
        while self._u.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
            self._u.DispatchMessageW(ctypes.byref(m))
        self._u.DestroyIcon(self._simge)
        self._u.UnregisterClassW(self._sinif, ornek)

    def _bildir(self, islem, **alanlar):
        v = _Veri(boy=ctypes.sizeof(_Veri), pencere=self._pencere, no=1, mesaj=SIMGE, **alanlar)
        return self._s.Shell_NotifyIconW(islem, ctypes.byref(v))

    def _ekle(self):
        return self._bildir(0, alanlar=7, simge=self._simge, ipucu=self._ipucu)

    def _mesaj(self, pencere, mesaj, wp, lp):
        if mesaj == SIMGE:
            if lp in (SOL, BILDIRIME_TIK):
                self.olaylar.append("ac")
            elif lp == SAG:
                self._menu_ac(pencere)
        elif mesaj == GOSTER:
            self.olaylar.append("ac")
        elif mesaj == KAPAN:
            self._bildir(2)
            self._u.DestroyWindow(pencere)
        elif mesaj == 2:  # WM_DESTROY
            self._u.PostQuitMessage(0)
        elif mesaj == getattr(self, "_yeniden", 0) and self.var:  # görev çubuğu yeniden başladı
            self._ekle()
        else:
            return self._u.DefWindowProcW(pencere, mesaj, wp, lp)
        return 0

    def _menu_ac(self, pencere):
        yer, m = w.POINT(), self._u.CreatePopupMenu()
        for n, metin in enumerate(self._menu(), 1):
            self._u.AppendMenuW(m, 0, n, metin)
        self._u.SetMenuDefaultItem(m, 1, 0)
        self._u.GetCursorPos(ctypes.byref(yer))
        self._u.SetForegroundWindow(pencere)  # yoksa menü başka yere tıklanınca kapanmaz
        secim = self._u.TrackPopupMenu(m, 0x102, yer.x, yer.y, 0, pencere, None)
        self._u.DestroyMenu(m)
        if secim:
            self.olaylar.append("ac" if secim == 1 else "cik")

    # --- pencerenin çağırdıkları ---
    def ipucu(self, metin):
        if self.var and metin != self._ipucu:
            self._ipucu = metin[:127]
            self._bildir(1, alanlar=4, ipucu=self._ipucu)

    def bildir(self, baslik, metin):
        if self.var:
            self._bildir(1, alanlar=16, baslik=baslik[:63], metin=metin[:255], tur=4, buyuk=self._simge)

    def kapat(self):
        if self._pencere:
            self.var = False
            self._u.PostMessageW(self._pencere, KAPAN, 0, 0)
            self._pencere = None
            self._is.join(1)  # simge silinmeden program biterse saatin yanında hayaleti kalır
