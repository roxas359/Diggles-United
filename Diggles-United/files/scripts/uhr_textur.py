#!/usr/bin/env python3
"""Diggles-RE (eigener Code, 21.12.2026, Nutzer-Wahl „Uhr V3“): glaettet die Spieluhr unten rechts LOKAL aus dem eigenen Original.
Entfernt die dunklen Flecken an den inneren Enden der Ziffern (XII, XI, X, IX, VIII), glaettet den unregelmaessigen dunklen Saum um die
Mittelscheibe und hellt den Rand der Scheibe etwas auf; 50 % der hellen Struktur bleibt erhalten (Entwurf „U3“). Die Ergebnisse sind veraenderte Spieldateien: Sie entstehen auf jedem PC aus dem eigenen Original und werden nie verteilt
(B10, 09.12.). Reines Python ohne Zusatzpakete; feste Rechenreihenfolge -> auf allen PCs byte-gleich.

Aufruf (Erzeuger-Mod, dre_erzeuger.py): uhr_textur.py <data-Ordner> <Ausgabeordner>
Liest data/GUI/buttons/Uhr_normal.tga und Uhr_gehov.tga (bzw. deren .dre_orig), schreibt sie nach <aus>/ und <aus>/dateien.json."""
import json, math, os, struct, sys

NAMEN = ("Uhr_normal.tga", "Uhr_gehov.tga")


def tga_lesen(daten):
    idl, cmt, typ = daten[0], daten[1], daten[2]
    w, h = struct.unpack("<HH", daten[12:16]); bpp = daten[16] // 8; desc = daten[17]
    if typ != 2 or cmt != 0 or bpp != 4:
        raise SystemExit(f"unerwartetes TGA-Format (Typ {typ}, Palette {cmt}, {bpp * 8} bit)")
    start = 18 + idl
    roh = daten[start:start + w * h * 4]
    if len(roh) != w * h * 4:
        raise SystemExit("TGA zu kurz")
    oben = bool(desc & 0x20)          # Bit 5: Zeilen von oben nach unten
    pix = []                           # [y][x] = [b, g, r, a] in Bild-Koordinaten (y nach unten)
    for y in range(h):
        zy = y if oben else h - 1 - y
        z = roh[zy * w * 4:(zy + 1) * w * 4]
        pix.append([[float(z[i]), float(z[i + 1]), float(z[i + 2]), float(z[i + 3])] for i in range(0, w * 4, 4)])
    return w, h, oben, daten[:start], daten[start + w * h * 4:], pix


def tga_schreiben(kopf, rest, w, h, oben, pix):
    out = bytearray()
    for zy in range(h):
        y = zy if oben else h - 1 - zy
        for p in pix[y]:
            out += bytes(p)
    return bytes(kopf) + bytes(out) + bytes(rest)


def median(werte):
    s = sorted(werte); n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0


def mittel(werte):
    return math.fsum(werte) / len(werte)


def vorstufe(px, w, h):
    """Erste Stufe (Entwurf vom 21.12. 12:10, „U2“): Mitte = Bildmitte, dunkle Ausreisser der Scheibe auf das radiale Profil anheben,
    Saum r 14,5-21,5 glaetten, gleichmaessiger schmaler dunkler Ring um die Nabe (r 16). Die gewaehlte Uhr V3 ist die zweite Stufe
    (glaetten) angewendet auf dieses Ergebnis (nachgerechnet 21.12.: 0 Abweichungen zu den Entwurfsdateien). Ergebnis ganzzahlig wie
    die damals gespeicherte Datei."""
    cy, cx = (h - 1) / 2.0, (w - 1) / 2.0
    R = [[math.sqrt((y - cy) ** 2 + (x - cx) ** 2) for x in range(w)] for y in range(h)]
    RGB = [[[px[y][x][2], px[y][x][1], px[y][x][0]] for x in range(w)] for y in range(h)]
    A = [[px[y][x][3] for x in range(w)] for y in range(h)]
    LUM = [[(RGB[y][x][0] + RGB[y][x][1] + RGB[y][x][2]) / 3.0 for x in range(w)] for y in range(h)]
    BIN = [[int(round(R[y][x] * 2)) for x in range(w)] for y in range(h)]
    nb = max(max(z) for z in BIN) + 1
    sammel = [[] for _ in range(nb)]
    for y in range(h):
        for x in range(w):
            if A[y][x] > 20: sammel[BIN[y][x]].append((y, x))
    prof = [[0.0, 0.0, 0.0] for _ in range(nb)]; plum = [0.0] * nb
    for bi in range(nb):
        m = sammel[bi]
        if len(m) > 3:
            prof[bi] = [median([RGB[y][x][k] for y, x in m]) for k in range(3)]
            plum[bi] = median([LUM[y][x] for y, x in m])
    m = [(y, x) for y in range(h) for x in range(w) if 22 < R[y][x] < 30 and A[y][x] > 20]
    ref = [median([RGB[y][x][k] for y, x in m]) for k in range(3)]
    dunkelton = [ref[k] * 0.62 for k in range(3)]
    for y in range(h):
        for x in range(w):
            r = R[y][x]; rgb = RGB[y][x]; P = prof[BIN[y][x]]; PL = plum[BIN[y][x]]; lum = LUM[y][x]
            scheibe = 14.5 < r < 38.5
            if not (scheibe or r < 18): continue          # ausserhalb bleibt das Original
            u = list(rgb)
            if scheibe and lum < PL - 6:
                f = (PL - 6) / max(lum, 1.0); u = [rgb[k] * f for k in range(3)]
            if 14.5 <= r <= 21.5:
                wt = min(1.0, max(0.0, (r - 14.5) / 3.0)); u = [P[k] * (1 - wt) + ref[k] * wt for k in range(3)]
            ring = min(1.0, max(0.0, 1 - abs(r - 16.0) / 1.4))
            u = [u[k] * (1 - ring * 0.85) + dunkelton[k] * ring * 0.85 for k in range(3)]
            r_, g_, b_ = (float(int(min(255.0, max(0.0, v)))) for v in u)
            px[y][x] = [b_, g_, r_, px[y][x][3]]


def glaetten(daten):
    w, h, oben, kopf, rest, px = tga_lesen(daten)
    vorstufe(px, w, h)
    # Mitte: helle Pixel nahe (65, 63)
    sx = []; sy = []
    for y in range(h):
        for x in range(w):
            b, g, r, a = px[y][x]
            if math.sqrt((y - 63) ** 2 + (x - 65) ** 2) < 13 and (r + g + b) / 3.0 > 100:
                sx.append(float(x)); sy.append(float(y))
    cy, cx = mittel(sy), mittel(sx)
    R = [[math.sqrt((y - cy) ** 2 + (x - cx) ** 2) for x in range(w)] for y in range(h)]
    RGB = [[[px[y][x][2], px[y][x][1], px[y][x][0]] for x in range(w)] for y in range(h)]   # r, g, b
    A = [[px[y][x][3] for x in range(w)] for y in range(h)]
    LUM = [[(RGB[y][x][0] + RGB[y][x][1] + RGB[y][x][2]) / 3.0 for x in range(w)] for y in range(h)]
    # radiales Profil (Median je 0,5-px-Ring, nur Scheibe)
    BIN = [[int(round(R[y][x] * 2)) for x in range(w)] for y in range(h)]
    nb = max(max(z) for z in BIN) + 1
    sammel = [[] for _ in range(nb)]
    for y in range(h):
        for x in range(w):
            if A[y][x] > 20: sammel[BIN[y][x]].append((y, x))
    prof = [[0.0, 0.0, 0.0] for _ in range(nb)]; plum = [0.0] * nb
    for bi in range(nb):
        m = sammel[bi]
        if len(m) > 3:
            prof[bi] = [median([RGB[y][x][k] for y, x in m]) for k in range(3)]
            plum[bi] = median([LUM[y][x] for y, x in m])

    def med_rgb(bed):
        m = [(y, x) for y in range(h) for x in range(w) if bed(y, x)]
        return [median([RGB[y][x][k] for y, x in m]) for k in range(3)]
    ref = med_rgb(lambda y, x: 22 < R[y][x] < 30 and A[y][x] > 20)
    koerper = med_rgb(lambda y, x: 24 < R[y][x] < 31 and A[y][x] > 100)
    kl = (koerper[0] + koerper[1] + koerper[2]) / 3.0

    def rand_fix(rgb, y, x, ziel):
        L = (rgb[0] + rgb[1] + rgb[2]) / 3.0
        if not (L < kl * ziel): return rgb
        wt = min(1.0, max(0.0, (kl * ziel - L) / 12.0))
        return [rgb[k] * (1 - wt) + koerper[k] * ziel * wt for k in range(3)]

    neu = [[None] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            r = R[y][x]; rgb = RGB[y][x]; P = prof[BIN[y][x]]; PL = plum[BIN[y][x]]; lum = LUM[y][x]
            scheibe = 14.5 < r < 38.5
            rand = 33 <= r <= 40.5 and A[y][x] > 60
            u1 = list(rgb)
            if scheibe and lum < PL - 6:
                f = (PL - 6) / max(lum, 1.0); u1 = [rgb[k] * f for k in range(3)]
            if 14.5 <= r <= 21.5:
                wt = min(1.0, max(0.0, (r - 14.5) / 3.0)); u1 = [P[k] * (1 - wt) + ref[k] * wt for k in range(3)]
            if rand: u1 = rand_fix(u1, y, x, 1.0)
            u3 = rand_fix(u1, y, x, 1.12) if rand else u1
            if scheibe and not rand:
                u3 = [u3[k] + (max(0.0, rgb[k] - P[k]) * 0.5) for k in range(3)]
            neu[y][x] = u3
    for y in range(h):
        for x in range(w):
            r_, g_, b_ = (int(min(255.0, max(0.0, v))) for v in neu[y][x])
            px[y][x] = [b_, g_, r_, int(px[y][x][3])]
    return tga_schreiben(kopf, rest, w, h, oben, px)


def finden(ordner, name):
    """Datei ohne Ruecksicht auf Gross-/Kleinschreibung (andere Sprachfassungen schreiben Namen anders); None, wenn es sie nicht gibt."""
    try: namen = os.listdir(ordner)
    except OSError: return None
    for n in namen:
        if n.lower() == name.lower(): return n
    return None


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    data, aus = sys.argv[1], sys.argv[2]
    os.makedirs(aus, exist_ok=True); liste = []
    bo = finden(data, "GUI"); bo = os.path.join(data, bo, finden(os.path.join(data, bo), "buttons") or "buttons") if bo else None
    for n in NAMEN:
        echt = finden(bo, n) if bo else None
        if not echt:   # Original fehlt: nichts erzeugen, das Pack wird trotzdem angewendet (Uhr bleibt dann wie sie ist)
            print("Original fehlt:", n); continue
        q = os.path.join(bo, echt)
        if os.path.isfile(q + ".dre_orig"): q += ".dre_orig"
        try: neu = glaetten(open(q, "rb").read())
        except SystemExit as ex:
            print(f"{echt}: {ex}"); continue
        open(os.path.join(aus, n), "wb").write(neu)
        rel = os.path.relpath(os.path.join(bo, echt), os.path.dirname(os.path.normpath(data))).replace(os.sep, "/")
        liste.append({"datei": rel, "quelle": n})
    json.dump(liste, open(os.path.join(aus, "dateien.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ok", len(liste))


if __name__ == "__main__":
    main()
