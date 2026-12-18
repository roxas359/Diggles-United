#!/usr/bin/env python3
"""Diggles-RE: Baustein-Formen (.pmp) lesen, schreiben und zusammensetzen (Schicht 1312, Block C).

Format (KARTE.md §3.2, gelesen von MapGen 0x5992b0):
  W, H (je uint32) | Typ-Raster W*H Byte | Form-Raster W*H uint32 | n (uint32) + n*uint16 Begehbarkeit (Lauflaenge:
  untere 2 Bit Wert, obere 14 Bit Laenge, 0 = 16384; ausgepackt (W*8)*(H*8) Byte) | Licht-Raster W*H Byte.
Zellen zeilenweise (y aussen, x innen) - Annahme, durch Rundlauf aller Dateien und Testkarte geprueft.

Aufruf:
  pmp_werkzeug.py pruefe <ordner>                 Rundlauf lesen->schreiben fuer alle .pmp (muss bytegleich sein)
  pmp_werkzeug.py info <datei.pmp>                Groesse, Typen, Anschluesse (.ent daneben)
  pmp_werkzeug.py neben <a.pmp> <b.pmp> <aus.pmp> b rechts an a setzen (gleiche Hoehe)
  pmp_werkzeug.py unter <a.pmp> <b.pmp> <aus.pmp> b unter a setzen (gleiche Breite)
  pmp_werkzeug.py spiegeln <a.pmp> <aus.pmp> <BlockDB2.BDB>   links/rechts spiegeln (Formen ueber Spiegel-Partner der BlockDB,
                                                 siehe KARTE.md Nachtrag 12.12. abends; Ausgabe nennt exakte/angenaeherte Zellen)
"""
import os, struct, sys

_ORDNER = {}


def finde(p):
    """13.12. (W2870): Datei wie unter Windows ohne Ruecksicht auf Gross-/Kleinschreibung finden. Einige Originale verweisen auf
    multi_… statt Multi_… (z. B. Multi_kris_start_010_a_6 -> multi_kris_start_010_a_6.l2m). Windows fand sie, Linux nicht,
    darum bauten die Erzeuger verschiedene Dateien. Gibt den echten Pfad oder p (nicht vorhanden) zurueck."""
    if os.path.exists(p): return p
    d, n = os.path.split(p)
    if d not in _ORDNER:
        try: _ORDNER[d] = {}; [_ORDNER[d].setdefault(f.lower(), f) for f in sorted(os.listdir(d))]
        except OSError: pass
    f = _ORDNER[d].get(n.lower())
    return os.path.join(d, f) if f else p


def rle_aus(daten, anzahl):
    out = bytearray()
    for v in daten:
        n = v >> 2 or 16384
        out += bytes([v & 3]) * n
    if len(out) != anzahl: raise ValueError(f"Begehbarkeit: {len(out)} statt {anzahl} Unterfelder")
    return out


def rle_ein(roh):
    out = []
    i = 0
    while i < len(roh):
        v = roh[i]; n = 1
        while i + n < len(roh) and roh[i + n] == v and n < 16384: n += 1
        out.append(((n & 16383) << 2) | v)
        i += n
    return out


class Pmp:
    def __init__(self, w, h, typ, form, geh, licht):
        self.w, self.h, self.typ, self.form, self.geh, self.licht = w, h, bytearray(typ), list(form), bytearray(geh), bytearray(licht)

    @classmethod
    def lesen(cls, pfad):
        b = open(pfad, "rb").read()
        w, h = struct.unpack_from("<II", b, 0); o = 8
        typ = b[o:o + w * h]; o += w * h
        form = struct.unpack_from(f"<{w * h}I", b, o); o += 4 * w * h
        n, = struct.unpack_from("<I", b, o); o += 4
        rl = struct.unpack_from(f"<{n}H", b, o); o += 2 * n
        licht = b[o:o + w * h]; o += w * h
        if o != len(b): raise ValueError(f"{pfad}: {len(b) - o} Byte Rest")
        p = cls(w, h, typ, form, rle_aus(rl, w * 8 * h * 8), licht)
        p._rl = list(rl)
        return p

    def bytes(self, rl=None):
        rl = rl if rl is not None else rle_ein(self.geh)
        return (struct.pack("<II", self.w, self.h) + bytes(self.typ) + struct.pack(f"<{self.w * self.h}I", *self.form)
                + struct.pack("<I", len(rl)) + struct.pack(f"<{len(rl)}H", *rl) + bytes(self.licht))

    def schreiben(self, pfad):
        open(pfad, "wb").write(self.bytes())

    # Raster-Hilfen
    def zeilen(self, feld, breite):
        hh = len(feld) // breite
        return [feld[y * breite:(y + 1) * breite] for y in range(hh)]


def neben(a, b):
    if a.h != b.h: raise ValueError(f"Hoehe ungleich ({a.h} / {b.h})")
    w = a.w + b.w
    def zs(fa, fb, wa, wb):
        out = []
        for y in range(len(fa) // wa): out += list(fa[y * wa:(y + 1) * wa]) + list(fb[y * wb:(y + 1) * wb])
        return out
    return Pmp(w, a.h, zs(a.typ, b.typ, a.w, b.w), zs(a.form, b.form, a.w, b.w), zs(a.geh, b.geh, a.w * 8, b.w * 8), zs(a.licht, b.licht, a.w, b.w))


def unter(a, b):
    if a.w != b.w: raise ValueError(f"Breite ungleich ({a.w} / {b.w})")
    return Pmp(a.w, a.h + b.h, list(a.typ) + list(b.typ), a.form + b.form, list(a.geh) + list(b.geh), list(a.licht) + list(b.licht))


# --- Spiegeln (Schicht 1312, Versuch): Form B' ist Spiegel von B, wenn ihr 8x8-Tiefenraster seitenverkehrt gleich ist und die
# Ecken (0 oben links, 1 oben rechts, 2 unten links, 3 unten rechts; Formsatz +0x50..+0x53) als 1,0,3,2 passen.
class BlockDB:
    def __init__(self, pfad):
        import collections
        d = open(pfad, "rb").read(); self.n = struct.unpack_from("<7i", d, 0)[2]; off = 28 + self.n * 18
        self.g = []; self.e = []; self.exakt = collections.defaultdict(list); self.rand = collections.defaultdict(list); self.ecke = collections.defaultdict(list)
        self.RAND = [r * 8 + c for r in range(8) for c in range(8) if r in (0, 7) or c in (0, 7)]
        for i in range(self.n):
            r = d[off + i * 0x59: off + (i + 1) * 0x59]; g = r[:64]; e = bytes(r[0x50:0x54])
            self.g.append(g); self.e.append(e)
            self.exakt[g + e].append(i); self.rand[bytes(g[j] for j in self.RAND) + e].append(i); self.ecke[e].append(i)
        self.cache = {}
        # 3D-Gitter je Form (Eckpunkt-Mengen, KARTE.md Nachtrag 12.12.): Teil-Tabelle N*3*(uint16 Anzahl, uint32 B-Index), danach A, B, C
        # (C = 20 Byte x,y,z,u,v), danach je Teil Anzahl*uint16 C-Nummern + Anzahl*Byte. Zur Wahl unter mehreren Raster-Kandidaten.
        _, _, n, _, na, nb, nc = struct.unpack_from("<7i", d, 0)
        oa = off + n * 0x59; oc = oa + na * 2 + nb * 8; pos = oc + nc * 20
        cv = [tuple(round(v, 2) for v in struct.unpack_from("<3f", d, oc + i * 20)) for i in range(nc)]
        self.gitter = []
        for f in range(n):
            vv = set()
            for p in range(3):
                c, _b = struct.unpack_from("<HI", d, 28 + (f * 3 + p) * 6)
                vv.update(struct.unpack_from(f"<{c}H", d, pos)); pos += c * 3
            self.gitter.append(frozenset(cv[v] for v in vv))

    def kanten(self, f):
        """3D-Kantenprofile einer Form: (links {(y,z) bei x=0}, rechts {(y,z) bei x=1}, oben {(x,z) bei y=0}, unten {(x,z) bei y=1})."""
        if not hasattr(self, "_kc"): self._kc = {}
        r = self._kc.get(f)
        if r is None:
            G = self.gitter[f]
            r = (frozenset((y, z) for x, y, z in G if x == 0.0), frozenset((y, z) for x, y, z in G if x == 1.0),
                 frozenset((x, z) for x, y, z in G if y == 0.0), frozenset((x, z) for x, y, z in G if y == 1.0))
            self._kc[f] = r
        return r

    def gitter_naehe(self, k, j):
        m = frozenset((round(1 - x, 2), y, z) for x, y, z in self.gitter[k]); g = self.gitter[j]
        return len(m & g) / max(1, len(m | g))

    def partner(self, k):
        if k in self.cache: return self.cache[k]
        g = self.g[k]; e = self.e[k]
        m = bytes(g[row * 8 + (7 - c)] for row in range(8) for c in range(8)); me = bytes([e[1], e[0], e[3], e[2]])
        l1 = lambda j: sum(abs(a - b) for a, b in zip(m, self.g[j]))
        bevorzugt = lambda c: sorted(c, key=lambda j: (l1(j), -self.gitter_naehe(k, j), j >= 34502, j))[0]
        c = self.exakt.get(m + me)
        if c: res = (bevorzugt(c), "exakt")
        else:
            c = self.rand.get(bytes(m[j] for j in self.RAND) + me)
            if c: res = (bevorzugt(c), "rand")
            else:
                c = self.ecke.get(me)
                if c: res = (bevorzugt(c), "ecken")
                else:
                    best = min(range(min(self.n, 34502)), key=lambda j: (sum(abs(a - b) for a, b in zip(me, self.e[j])), l1(j)))
                    res = (best, "naeherung")
        self.cache[k] = res
        return res


def spiegeln(a, db):
    from collections import Counter
    w, h = a.w, a.h; zaehler = Counter()
    def rev(feld, breite):
        out = []
        for y in range(len(feld) // breite): out += list(feld[y * breite:(y + 1) * breite])[::-1]
        return out
    form = []
    for k in rev(a.form, w):
        p, art = db.partner(k); zaehler[art] += 1; form.append(p)
    arten = [db.partner(k)[1] for k in rev(a.form, w)]
    # Nachbesserung (v2, 12.12. nachmittags): alle Zellen gemeinsam neu wählen. Exakte Zellen nur unter Formen mit genau dem gespiegelten
    # Raster + Ecken, angenäherte unter Formen mit gleichen Ecken (die 1500 mit dem kleinsten Rasterabstand). Ziel = 2 x Raster-Sprünge zu
    # den Nachbarn + Abstand zum gespiegelten Raster + 10 x abweichende 3D-Kantenpunkte zu den Nachbarn (BlockDB.kanten). Grund:
    # sichtbare dunkle Fugen in der Felswand (Bericht 1312 §16.5) liegen fast nur zwischen zwei angenäherten Zellen.
    # multi_start_013: 3D-Kantensumme 1312 -> 942, grosse Raster-Sprünge 58 -> 56 (Original 371 / 28).
    quelle = rev(a.form, w)
    def ziel(k):
        g = db.g[k]; return bytes(g[row * 8 + (7 - c)] for row in range(8) for c in range(8))
    # Stufe 1 (v1): nicht exakte Zellen nach Raster-Nahtgüte (Kandidaten mit passenden Ecken, 3 Durchgänge).
    def naht(x, y, k):
        g = db.g[k]; t = 0
        if x > 0: n = db.g[form[y * w + x - 1]]; t += sum(abs(n[r * 8 + 7] - g[r * 8]) for r in range(8))
        if x + 1 < w: n = db.g[form[y * w + x + 1]]; t += sum(abs(g[r * 8 + 7] - n[r * 8]) for r in range(8))
        if y > 0: n = db.g[form[(y - 1) * w + x]]; t += sum(abs(n[56 + c] - g[c]) for c in range(8))
        if y + 1 < h: n = db.g[form[(y + 1) * w + x]]; t += sum(abs(g[56 + c] - n[c]) for c in range(8))
        return t
    for _ in range(3):
        for i, art in enumerate(arten):
            if art == "exakt": continue
            x, y = i % w, i // w; m = ziel(quelle[i]); e = db.e[form[i]]
            kd = db.ecke.get(e, [form[i]])
            if len(kd) > 4000:
                kd = sorted(kd, key=lambda j: sum(abs(u - v) for u, v in zip(m, db.g[j])))[:4000]
            form[i] = min(kd, key=lambda j: 2 * naht(x, y, j) + sum(abs(u - v) for u, v in zip(m, db.g[j])))
    # Stufe 2 (v2): siehe oben.
    zl = [ziel(k) for k in quelle]
    kand = []
    for i, k in enumerate(quelle):
        e = db.e[k]; me = bytes([e[1], e[0], e[3], e[2]])
        c = db.exakt.get(zl[i] + me)
        if not c:
            c = db.ecke.get(me) or [form[i]]
            if len(c) > 1500: c = sorted(c, key=lambda j: sum(abs(u - v) for u, v in zip(zl[i], db.g[j])))[:1500]
        kand.append(c)
    def kosten(i, j):
        x, y = i % w, i // w; g = db.g[j]; kt = db.kanten(j); r = 0; t = 0
        if x > 0: n = form[i - 1]; ng = db.g[n]; r += sum(abs(ng[q * 8 + 7] - g[q * 8]) for q in range(8)); t += len(db.kanten(n)[1] ^ kt[0])
        if x + 1 < w: n = form[i + 1]; ng = db.g[n]; r += sum(abs(g[q * 8 + 7] - ng[q * 8]) for q in range(8)); t += len(kt[1] ^ db.kanten(n)[0])
        if y > 0: n = form[i - w]; ng = db.g[n]; r += sum(abs(ng[56 + c] - g[c]) for c in range(8)); t += len(db.kanten(n)[3] ^ kt[2])
        if y + 1 < h: n = form[i + w]; ng = db.g[n]; r += sum(abs(g[56 + c] - ng[c]) for c in range(8)); t += len(kt[3] ^ db.kanten(n)[2])
        return 2 * r + sum(abs(u - v) for u, v in zip(zl[i], g)) + 10 * t
    for durchgang in range(8):
        geaendert = 0
        for i in (range(len(form)) if durchgang % 2 == 0 else range(len(form) - 1, -1, -1)):
            b = min(kand[i], key=lambda j: (kosten(i, j), j >= 34502, j))
            if b != form[i]: form[i] = b; geaendert += 1
        if not geaendert: break
    return Pmp(w, h, rev(a.typ, w), form, rev(a.geh, w * 8), rev(a.licht, w)), zaehler


def l2m_spiegeln(daten):
    """.l2m (Kopf M2L\0, W, H, je Zelle uint16) links/rechts spiegeln. Oberes Byte = 4 Eckwerte je 2 Bit (Bits 6-7 oben links,
    4-5 oben rechts, 2-3 unten links, 0-1 unten rechts; Nachbarzellen teilen ihre Ecken in allen Original-Bausteinen zu 100 %,
    KARTE.md Nachtrag 12.12.) -> beim Spiegeln links/rechts tauschen. Unteres Byte bleibt (Art<<5 | Variante, Bedeutung offen)."""
    if daten[:4] != b"M2L\0": raise ValueError("kein M2L")
    w, h = struct.unpack_from("<II", daten, 4); v = struct.unpack_from(f"<{w * h}H", daten, 12)
    def tausch(x):
        hb = x >> 8; hb = ((hb & 0x30) << 2) | ((hb & 0xc0) >> 2) | ((hb & 0x03) << 2) | ((hb & 0x0c) >> 2)
        return (hb << 8) | (x & 0xff)
    out = []
    for y in range(h): out += [tausch(x) for x in v[y * w:(y + 1) * w][::-1]]
    return daten[:12] + struct.pack(f"<{w * h}H", *out)


# Plan 1414 C1 (Nutzer 14.12.: "ja, tauschen"): feste Liste der Klassen-Paare <Name>_l/<Name>_r - fuer Startplaetze UND einfache Bausteine
# gleich und auf allen PCs gleich (nicht aus den Spieldateien gelesen). Ermittelt 14.12. aus data/me_classinfo.txt (2831 Klassen) und allen
# Objekten in data/Templates/tcl: genau diese 10 Namen haben beide Seiten. Klassen nur mit einer Seite bleiben, wie sie sind.
PAARE_LR = ("Dummy_Boden_lava_vampy", "Dummy_Kris_glassplitter", "Dummy_Kris_uv", "Dummy_Kris_wand", "Dummy_Lava_wand_vampy",
            "Dummy_Multi_Kris_r9_wand", "Dummy_Obw_rasen", "Dummy_Wand_met_blau", "Dummy_Wand_verlies", "Info_Coll")


def objekte_spiegeln(text, w, klassen=()):
    """Objektzeilen eines Baustein-Tcl links/rechts spiegeln: x -> W - x; Drehung um die Hochachse (2. Wert) und in der Bildebene
    (3. Wert) negieren, Neigung (1. Wert) bleibt; Klassen-Paare *_l/*_r aus PAARE_LR tauschen (`klassen` wird seit 14.12. nicht mehr
    gebraucht - vorher tauschten nur Startplaetze, und nur Paare, die in deren Objekt-Skripten beide vorkamen).
    Belege: 0 0 0 = zur Kamera (25 000 Objekte so), Seitenblick +-1.5708 (KARTE.md Nachtrag 12.12.)."""
    import re
    muster = re.compile(r'new (\w+) "" "\[expr \{([-0-9.e]+) \+ \$xoffset\}\] (\[expr \{[-0-9.e]+ \+ \$yoffset\}\]) ([-0-9.e]+)" "([-0-9.e]+) ([-0-9.e]+) ([-0-9.e]+)"\]')
    import math
    dm = deko_mitte()
    def neu(m):
        k, x, yy, z, ra, rb, rc = m.groups()
        f = lambda v: "%g" % (-float(v)) if float(v) != 0 else "0"
        nx = w - float(x)
        if k in dm:
            # 18.12. (Plan 1819 P13): Das Spiel spiegelt Modelle nicht. Liegt der Bezugspunkt nicht in der Modellmitte
            # (Multi-Deko: Bezug am linken Rand), stuende das Modell sonst um 2*Versatz daneben. Gemessen im Spiel: Drehung
            # +c in der Bildebene dreht Modell-x nach oben (-y), +b um die Hochachse zur Kamera (-z).
            cx = dm[k][0]; b = float(rb); c = float(rc)
            nx -= 2 * cx * math.cos(b) * math.cos(c)
            if abs(math.sin(c)) > 1e-3:
                ym = re.match(r"\[expr \{([-0-9.e]+) \+ \$yoffset\}\]", yy)
                if ym: yy = "[expr {%g + $yoffset}]" % round(float(ym[1]) - 2 * math.sin(c) * cx * math.cos(b), 4)
            if abs(math.sin(b)) > 1e-3:
                z = "%g" % round(float(z) - 2 * math.sin(b) * math.cos(c) * cx * 2, 4)
        if k[-2:] in ("_l", "_r") and k[:-2] in PAARE_LR: k = k[:-2] + ("_r" if k.endswith("_l") else "_l")
        return 'new %s "" "[expr {%g + $xoffset}] %s %s" "%s %s %s"]' % (k, round(nx, 4), yy, z, ra, f(rb), f(rc))
    return muster.sub(neu, text)


_DM = None
def deko_mitte():
    """Versatz Bezugspunkt -> Modellmitte je Deko-Klasse (scripts/deko_mitte.json, im Spiel gemessen 18.12.)."""
    global _DM
    if _DM is None:
        import json
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "deko_mitte.json")
        _DM = json.load(open(p))["klassen"] if os.path.exists(p) else {}
    return _DM


def ent_lesen(pfad):
    import re
    if not os.path.exists(pfad): return []
    return [(int(x), int(y)) for x, y in re.findall(r"map_entry\s+\d+\s+(-?\d+)\s+(-?\d+)", open(pfad, "rb").read().decode("latin-1"))]


def main(a):
    if not a: print(__doc__); return 1
    if a[0] == "pruefe":
        n = gut = 0; schlecht = []
        for wurzel, _, dateien in os.walk(a[1]):
            for d in dateien:
                if not d.lower().endswith(".pmp"): continue
                p = os.path.join(wurzel, d); n += 1
                try:
                    q = Pmp.lesen(p); orig = open(p, "rb").read()
                    if q.bytes(q._rl) != orig: schlecht.append((d, "Rundlauf (alte Laeufe)"))
                    elif Pmp.lesen.__func__ and rle_aus(rle_ein(q.geh), len(q.geh)) != q.geh: schlecht.append((d, "eigene Kodierung"))
                    else: gut += 1
                except Exception as ex: schlecht.append((d, str(ex)))
        print(f"{gut}/{n} ok"); [print(" ", s) for s in schlecht[:20]]
        return 0 if not schlecht else 2
    if a[0] == "info":
        p = Pmp.lesen(a[1]); from collections import Counter
        print(f"{a[1]}: {p.w} x {p.h} Zellen, Typen {dict(Counter(p.typ))}, Licht {dict(Counter(p.licht))}, Begehbarkeit {dict(Counter(p.geh))}")
        e = ent_lesen(os.path.splitext(a[1])[0].replace(os.sep + "pmp" + os.sep, os.sep + "ent" + os.sep) + ".ent")
        print("Anschluesse (Unterfelder):", e)
        for y in range(p.h): print("  " + "".join(".#~o "[min(t & 0x7f, 4)] if (t & 0x7f) != 5 else "_" for t in p.typ[y * p.w:(y + 1) * p.w]))
        return 0
    if a[0] in ("neben", "unter"):
        x, y = Pmp.lesen(a[1]), Pmp.lesen(a[2])
        z = neben(x, y) if a[0] == "neben" else unter(x, y)
        z.schreiben(a[3]); print(f"{a[3]}: {z.w} x {z.h}"); return 0
    if a[0] == "spiegeln":
        x = Pmp.lesen(a[1]); db = BlockDB(a[3])
        z, zaehler = spiegeln(x, db); z.schreiben(a[2]); print(f"{a[2]}: {z.w} x {z.h}, Formen: {dict(zaehler)}"); return 0
    print(__doc__); return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
