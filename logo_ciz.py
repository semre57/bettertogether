"""BetterTogether logosu: yan yana, birbirine yaslanan iki kişi. Çizer ve logo*.png dosyalarını yazar. Ek paket gerekmez."""
import math
import os
import struct
import zlib

ZEMIN, SOL, SAG, ORTAK = (11, 74, 61), (92, 214, 180), (255, 190, 92), (255, 244, 220)


def kapsul(x, y, x1, y1, x2, y2, r):
    dx, dy = x2 - x1, y2 - y1
    t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - x1 - t * dx, y - y1 - t * dy) <= r


def renk(x, y):
    """0-1 arası noktanın rengi; None saydam."""
    k = 0.22  # köşe yuvarlağı
    if math.hypot(max(abs(x - .5) - (.5 - k), 0), max(abs(y - .5) - (.5 - k), 0)) > k:
        return None
    bas = lambda cx: math.hypot(x - cx, y - .27) <= .098
    sol = kapsul(x, y, .405, .52, .30, .74, .125)
    sag = kapsul(x, y, .595, .52, .70, .74, .125)
    if sol and sag:
        return ORTAK
    if sol or bas(.365):
        return SOL
    if sag or bas(.635):
        return SAG
    return ZEMIN


def ciz(boy, ornek=6):
    satirlar = []
    for py in range(boy):
        s = bytearray(b"\0")
        for px in range(boy):
            n = [renk((px + (i + .5) / ornek) / boy, (py + (j + .5) / ornek) / boy) for i in range(ornek) for j in range(ornek)]
            dolu = [c for c in n if c]
            s += bytes(round(sum(c[i] for c in dolu) / len(dolu)) for i in range(3)) if dolu else b"\0\0\0"
            s.append(round(255 * len(dolu) / len(n)))
        satirlar.append(bytes(s))
    parca = lambda ad, v: struct.pack(">I", len(v)) + ad + v + struct.pack(">I", zlib.crc32(ad + v))
    return (b"\x89PNG\r\n\x1a\n" + parca(b"IHDR", struct.pack(">IIBBBBB", boy, boy, 8, 6, 0, 0, 0))
            + parca(b"IDAT", zlib.compress(b"".join(satirlar), 9)) + parca(b"IEND", b""))


if __name__ == "__main__":
    for boy in (32, 64, 256):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"logo-{boy}.png"), "wb") as f:
            f.write(ciz(boy))
