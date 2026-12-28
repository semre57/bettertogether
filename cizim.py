"""Pencerenin yuvarlak köşeli parçaları. Resimler açılışta hesaplanır; ek paket ve resim dosyası gerekmez."""
import math
import tkinter as tk

YAZI, KALIN = "Segoe UI", "Segoe UI Semibold"


def _rgb(renk):
    return tuple(int(renk[i:i + 2], 16) for i in (1, 3, 5))


def _bgr(renk):
    r, g, b = _rgb(renk)
    return b << 16 | g << 8 | r


def karistir(a, b, oran):
    """a renginin üstüne b'yi verilen oranda (0-1) sürer."""
    return "#" + "".join(f"{round(x + (y - x) * oran):02x}" for x, y in zip(_rgb(a), _rgb(b)))


def _nokta(*renkler):
    """[(renk, örtme)] alttan üste; kenarlar yumuşak görünsün diye karışır."""
    s = (0, 0, 0)
    for renk, o in renkler:
        s = tuple(x + (y - x) * o for x, y in zip(s, renk))
    return bytes(round(x) for x in s)


class Cizer:
    def __init__(self, kok, olcek):
        self._kok, self.olcek, self._hazir = kok, olcek, {}

    def px(self, n):
        return round(n * self.olcek)

    def _resim(self, anahtar, uret):
        if anahtar not in self._hazir:
            en, boy, ham = uret()
            self._hazir[anahtar] = tk.PhotoImage(master=self._kok, data=b"P6 %d %d 255\n" % (en, boy) + ham)
        return self._hazir[anahtar]

    def kutu(self, en, boy, r, dolgu, zemin, cizgi=None, kalin=1):
        """Yuvarlak köşeli dikdörtgen; ölçüler piksel."""
        cizgi = cizgi or dolgu
        r = max(1, min(r, en // 2, boy // 2))

        def uret():
            z, d, c = map(_rgb, (zemin, dolgu, cizgi))
            kirp = lambda v: max(0, min(1, v))
            ust = []
            for y in range(r):
                kose = []
                for x in range(r):
                    u = math.hypot(r - x - .5, r - y - .5)
                    kose.append(_nokta((z, 1), (c, kirp(r - u + .5)), (d, kirp(r - kalin - u + .5))))
                ust.append(b"".join(kose) + bytes(c if y < kalin else d) * (en - 2 * r) + b"".join(reversed(kose)))
            orta = bytes(c) * kalin + bytes(d) * (en - 2 * kalin) + bytes(c) * kalin
            return en, boy, b"".join(ust) + orta * (boy - 2 * r) + b"".join(reversed(ust))
        return self._resim((en, boy, r, dolgu, zemin, cizgi, kalin), uret)

    def durum(self, boy, renk, zemin):
        """Durum işareti: soluk daire içinde dolu nokta."""
        def uret():
            z, d, h = _rgb(zemin), _rgb(renk), _rgb(karistir(zemin, renk, .25))
            ham, m = b"", boy / 2
            for y in range(boy):
                for x in range(boy):
                    u = math.hypot(x + .5 - m, y + .5 - m)
                    ham += _nokta((z, 1), (h, max(0, min(1, m - u))), (d, max(0, min(1, m * .4 - u + .5))))
            return boy, boy, ham
        return self._resim((boy, renk, zemin), uret)


    def cubuk(self, en, boy, oran, dolgu, iz, zemin):
        """Pil göstergesi gibi: soldan oran (0-1) kadarı dolu, uçları yuvarlak."""
        dolu = max(boy, round(en * oran)) if oran > 0 else 0

        def uret():
            z, d, i, m = _rgb(zemin), _rgb(dolgu), _rgb(iz), boy / 2

            def ort(x, y, son):
                u = math.hypot(x + .5 - min(max(x + .5, m), son - m), y + .5 - m)
                return max(0, min(1, m - u + .5))
            return en, boy, b"".join(_nokta((z, 1), (i, ort(x, y, en)), (d, ort(x, y, dolu) if dolu else 0)) for y in range(boy) for x in range(en))
        return self._resim((en, boy, dolu, dolgu, iz, zemin), uret)


class Kutu(tk.Frame):
    """Yuvarlak köşeli zemin; içerik .ic çerçevesine konur."""

    def __init__(self, ust, cizer, dolgu, cizgi=None, ic_bosluk=(18, 16)):
        super().__init__(ust, bg=ust["bg"])
        px = cizer.px
        arka = tk.Label(self, bg=ust["bg"], bd=0)
        arka.place(x=0, y=0)
        self.ic = tk.Frame(self, bg=dolgu)
        self.ic.pack(fill="both", expand=True, padx=px(ic_bosluk[0]), pady=px(ic_bosluk[1]))
        self.bind("<Configure>", lambda o: arka.configure(image=cizer.kutu(o.width, o.height, px(14), dolgu, ust["bg"], cizgi)))


class Dugme(tk.Button):
    """turler: ad -> (dolgu, üstüne gelince, yazı, çizgi, kapalı dolgu, kapalı yazı)"""

    def __init__(self, ust, cizer, metin, islev, tur, en=None, boy=38, kalin=False):
        yazi = (KALIN if kalin else YAZI, 10)
        super().__init__(ust, text=metin, command=islev, font=yazi, compound="center", bd=0, relief="flat", highlightthickness=0,
                         padx=0, pady=0, bg=ust["bg"], activebackground=ust["bg"])
        self._c, self._tur, self._ustunde, self._cizilen = cizer, tur, False, None
        self._boy = cizer.px(boy)
        self._en = cizer.px(en) if en else int(self.tk.call("font", "measure", self["font"], metin)) + cizer.px(16)
        for olay, ustunde in (("<Enter>", True), ("<Leave>", False), ("<FocusIn>", None), ("<FocusOut>", None)):
            self.bind(olay, lambda _, u=ustunde: self._degis(u), add="+")
        self.bind("<Return>", lambda _: self.invoke())
        self._ciz()

    def _degis(self, ustunde):
        if ustunde is not None:
            self._ustunde = ustunde
        self._ciz()

    def ayarla(self, metin=None, tur=None, acik=True):
        self._tur = tur or self._tur
        durum = "normal" if acik else "disabled"
        if metin is not None and self["text"] != metin:
            self["text"] = metin
        if (self["state"] == "disabled") != (not acik):
            self["state"] = durum
        self._ciz()

    def _ciz(self):
        dolgu, ustune, yazi, cizgi, k_dolgu, k_yazi = self._tur
        kapali, odakta = self["state"] == "disabled", self.focus_displayof() is self
        yeni = (k_dolgu if kapali else ustune if self._ustunde else dolgu, yazi if odakta and not kapali else None if kapali else cizgi, yazi, kapali)
        if yeni == self._cizilen:
            return
        self._cizilen, px = yeni, self._c.px
        self.configure(image=self._c.kutu(self._en, self._boy, px(10), yeni[0], self["bg"], yeni[1], px(2) if odakta else 1),
                       fg=yazi, activeforeground=yazi, disabledforeground=k_yazi, cursor="arrow" if kapali else "hand2")


class Alan(tk.Frame):
    """Yuvarlak köşeli yazı kutusu; .giris asıl tk.Entry'dir.

    StringVar kullanılmaz: silinmesi başka iş parçacığına denk gelirse Tcl programı kapatabilir."""

    def __init__(self, ust, cizer, metin, en, renkler, **k):
        dolgu, yazi, cizgi, vurgu = renkler
        px = cizer.px
        super().__init__(ust, bg=ust["bg"], width=px(en), height=px(40))
        self.pack_propagate(False)
        resim = lambda c, n: cizer.kutu(px(en), px(40), px(10), dolgu, ust["bg"], c, n)
        arka = tk.Label(self, bg=ust["bg"], bd=0, image=resim(cizgi, 1))
        arka.place(x=0, y=0)
        self.giris = g = tk.Entry(self, font=(YAZI, 11), relief="flat", bd=0, highlightthickness=0, bg=dolgu,
                                  fg=yazi, insertbackground=yazi, **k)
        g.pack(fill="x", expand=True, padx=px(13))
        self.set(metin)
        g.bind("<FocusIn>", lambda _: arka.configure(image=resim(vurgu, px(2))), add="+")
        g.bind("<FocusOut>", lambda _: arka.configure(image=resim(cizgi, 1)), add="+")
        arka.bind("<Button-1>", lambda _: g.focus_set())

    def get(self):
        return self.giris.get()

    def set(self, metin):
        self.giris.delete(0, "end")
        self.giris.insert(0, metin)


class Kaydirma(tk.Frame):
    """İnce kaydırma çubuğu; tutup sürüklenir."""

    def __init__(self, ust, cizer, hedef, renk, ustune):
        super().__init__(ust, bg=ust["bg"], width=cizer.px(8))
        self._hedef, self._yer = hedef, (0, 1)
        self._tutamak = t = tk.Frame(self, bg=renk, cursor="arrow")
        t.bind("<Button-1>", lambda o: setattr(self, "_bas", o.y))
        t.bind("<B1-Motion>", self._surukle)
        t.bind("<Enter>", lambda _: t.configure(bg=ustune))
        t.bind("<Leave>", lambda _: t.configure(bg=renk))
        self.bind("<Button-1>", lambda o: hedef.yview_moveto(o.y / self.winfo_height() - (self._yer[1] - self._yer[0]) / 2))

    def set(self, ilk, son):
        self._yer = ilk, son = float(ilk), float(son)
        if son - ilk >= 1:
            self._tutamak.place_forget()
        else:
            self._tutamak.place(relx=.25, relwidth=.5, rely=ilk, relheight=max(.06, son - ilk))

    def _surukle(self, o):
        y = self._tutamak.winfo_y() + o.y - self._bas
        self._hedef.yview_moveto(y / self.winfo_height())


def baslik_cubugu(kok, renk, yazi, koyu):
    """Windows 11'de başlık çubuğu pencereyle aynı renk olur; eski Windows'ta etkisizdir."""
    import ctypes
    try:
        kok.update_idletasks()
        u = ctypes.WinDLL("user32")
        u.GetAncestor.restype, u.GetAncestor.argtypes = ctypes.c_void_p, [ctypes.c_void_p, ctypes.c_uint]
        pencere, dwm = ctypes.c_void_p(u.GetAncestor(kok.winfo_id(), 2)), ctypes.WinDLL("dwmapi")
        for ozellik, deger in ((20, int(koyu)), (35, _bgr(renk)), (36, _bgr(yazi))):  # koyu düğmeler, zemin, yazı
            dwm.DwmSetWindowAttribute(pencere, ozellik, ctypes.byref(ctypes.c_int(deger)), 4)
    except OSError:
        pass
