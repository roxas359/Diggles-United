#!/usr/bin/env python3
"""Diggles-RE (eigener Code, Schicht 1312, Frage 6 / Plan 13): echte gespiegelte 3D-Formen an die BlockDB anhängen.

Aufruf: bdb_spiegel.py [--wie <BlockDB2.BDB>] [--reihenfolge <liste.txt>] [--reihenfolge-aus <liste.txt>] <BlockDB.BDB> <aus.BDB> <a.pmp> <a_gespiegelt.pmp> [<b.pmp> <b_gespiegelt.pmp> ...]
  --wie: Spiegelpartner nach den Gittern dieser Bezugs-BlockDB wählen (für BlockDB0/1, damit die Formnummern zu BlockDB2 passen)
  --reihenfolge: feste Liste der Quellformen (eine Nummer je Zeile), deren Spiegel IMMER und in dieser Reihenfolge angehängt
         werden; weitere neue Formen kommen sortiert dahinter. So bleiben die neuen Formnummern über alle Versionen und
         Kartenauswahlen gleich (Spielstände speichern Formnummern; Fund 12.12. 18:05: Stand aus der Basen-BlockDB mit der
         --ganz-BlockDB geladen = Splitter). --reihenfolge-aus schreibt die tatsächlich benutzte Reihenfolge.

Für alle Formen der angegebenen Bausteine und ihre Grab-Kette (Folgeformen +0x40…+0x4c je Ecke) wird ein Spiegelbild gesucht:
gibt es schon eine Form mit gespiegeltem Raster + Ecken UND gespiegeltem 3D-Gitter, wird sie benutzt, sonst wird eine neue Form
angehängt. Neue Form = Raster je Zeile umgedreht, Ecken TL<->TR / BL<->BR, Folgeformen entsprechend getauscht und auf ihre
Spiegelformen umgelenkt, Bytes +0x54…+0x58 übernommen (bei echten Spiegelpaaren gilt das für 0x54…0x56 zu 100 %), Gitter
gespiegelt: Eckpunkte x -> 1 - x (Texturkoordinate u -> 1 - u, wenn sie aus x projiziert ist), Dreiecke mit umgekehrtem
Umlaufsinn (a, b, c) -> (a, c, b). Eckpunkte (Tabelle C) und Dreieckslisten (Tabelle B/A) werden wie im Original geteilt.
Format: KARTE.md §3.1 und Nachträge 12.12. Lader CBlockDB::LoadDB 0x565ab0 reserviert nach der Formzahl im Kopf.

Ergebnis ist eine abgeleitete Spieldatei: nur lokal (Test bzw. später durch den Modmanager auf dem PC des Spielers), nie ins
Repo oder Release. Spielstände mit den neuen Formen brauchen dieselbe erweiterte BlockDB.
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pmp_werkzeug as pw


class Bdb:
    def __init__(self, pfad):
        d = self.d = open(pfad, "rb").read()
        self.kopf = list(struct.unpack_from("<7i", d, 0))
        _, _, n, _, na, nb, nc = self.kopf
        self.n = n
        self.teile = [struct.unpack_from("<HI", d, 28 + i * 6) for i in range(n * 3)]
        self.o_form = 28 + n * 18
        self.o_a = self.o_form + n * 0x59
        self.o_b = self.o_a + na * 2
        self.o_c = self.o_b + nb * 8
        self.o_daten = self.o_c + nc * 20
        self.B = [struct.unpack_from("<II", d, self.o_b + i * 8) for i in range(nb)]
        self.C = [struct.unpack_from("<5f", d, self.o_c + i * 20) for i in range(nc)]
        # Teil-Daten: je Teil Anzahl x uint16 (Eckpunkt in C) + Anzahl x Byte
        self.tdaten = []; pos = self.o_daten
        for cnt, _b in self.teile:
            ec = struct.unpack_from(f"<{cnt}H", d, pos); pos += cnt * 2
            by = d[pos:pos + cnt]; pos += cnt
            self.tdaten.append((ec, by))
        if pos != len(d): raise ValueError(f"{len(d) - pos} Byte Rest")

    def form(self, f):
        return self.d[self.o_form + f * 0x59: self.o_form + (f + 1) * 0x59]

    def A(self, start, cnt):
        return struct.unpack_from(f"<{cnt}H", self.d, self.o_a + start * 2)

    def gitter(self, f):
        s = set()
        for p in range(3):
            ec, _ = self.tdaten[f * 3 + p]
            for c in ec:
                x, y, z, _u, _v = self.C[c]; s.add((round(x, 3), round(y, 3), round(z, 3)))
        return frozenset(s)


def mraster(r):
    return bytes(r[row * 8 + (7 - c)] for row in range(8) for c in range(8))


def main(a):
    ref = None; reihe = None; reihe_aus = None
    while a[:1] and a[0] in ("--wie", "--reihenfolge", "--reihenfolge-aus"):
        if a[0] == "--wie": ref = a[1]
        elif a[0] == "--reihenfolge": reihe = [int(z) for z in open(a[1]).read().split()]
        else: reihe_aus = a[1]
        a = a[2:]
    if len(a) < 4 or len(a) % 2:
        print(__doc__); return 2
    db = Bdb(a[0]); n = db.n
    rdb = Bdb(ref) if ref else db
    if rdb.n != n or any(rdb.form(f) != db.form(f) for f in range(0, n, 997)):
        raise SystemExit("--wie: Formsaetze der Bezugs-BlockDB passen nicht")
    print(f"BlockDB: {n} Formen, A {db.kopf[4]}, B {db.kopf[5]}, C {db.kopf[6]}")
    folge = [struct.unpack_from("<4i", db.d, db.o_form + f * 0x59 + 0x40) for f in range(n)]
    paare = [(pw.Pmp.lesen(a[i]), a[i + 1]) for i in range(2, len(a), 2)]
    # Grab-Kette
    kette = set(); todo = []
    for p, _ in paare:
        for k in p.form:
            if k not in kette: kette.add(k); todo.append(k)
    for k in reihe or []:   # feste Liste: immer mit (samt Grab-Kette), damit die Nummern stabil bleiben
        if k not in kette: kette.add(k); todo.append(k)
    while todo:
        k = todo.pop()
        for f in folge[k]:
            if f >= 0 and f not in kette: kette.add(f); todo.append(f)
    # vorhandene echte Spiegelpartner (Raster + Ecken + Gitter)
    import collections
    idx = collections.defaultdict(list)
    for f in range(n):
        r = db.form(f); idx[r[:64] + r[0x50:0x54]].append(f)
    # Partnerwahl immer nach dem Gitter der Bezugs-BlockDB (--wie, sonst diese selbst): so bekommen BlockDB0/1/2 dieselben
    # neuen Formnummern (ihre Formsaetze sind gleich, nur die Gitter verschieden fein – geprueft 12.12.)
    spiegel = {}
    neu = []
    vorne = list(dict.fromkeys(reihe or []))
    vs = set(vorne)
    for k in vorne + [k for k in sorted(kette) if k not in vs]:
        r = db.form(k); e = r[0x50:0x54]
        sch = mraster(r[:64]) + bytes([e[1], e[0], e[3], e[2]])
        mg = frozenset((round(1 - x, 3), y, z) for x, y, z in rdb.gitter(k))
        tr = [j for j in idx.get(sch, []) if rdb.gitter(j) == mg]
        if tr: spiegel[k] = min(tr)
        else: spiegel[k] = n + len(neu); neu.append(k)
    print(f"Grab-Kette {len(kette)} Formen, davon {len(kette) - len(neu)} mit vorhandenem Spiegel, {len(neu)} neu")
    if reihe is not None:
        falsch = [k for k in vorne if spiegel[k] < n]
        if falsch: raise SystemExit(f"--reihenfolge: {len(falsch)} Formen der Liste haben schon einen Spiegel (z. B. {falsch[:3]}) - Liste passt nicht zu dieser BlockDB")
        extra = [k for k in neu if k not in vs]
        if extra:
            print(f"WARNUNG --reihenfolge: {len(extra)} neue Formen stehen nicht in der Liste (z. B. {extra[:3]}). "
                  "Sie bekommen Nummern hinter der Liste; sobald die Liste spaeter waechst, verschieben sie sich (Splitter in alten Spielstaenden). "
                  "Liste mit --reihenfolge-aus neu schreiben und nur AM ENDE ergaenzen.")
    if reihe_aus: open(reihe_aus, "w").write("".join(f"{k}\n" for k in neu))
    # Eckpunkte spiegeln
    cidx = {tuple(round(v, 5) for v in c): i for i, c in enumerate(db.C)}
    neueC = []; cmap = {}
    def c_spiegel(c):
        if c in cmap: return cmap[c]
        x, y, z, u, v = db.C[c]
        zseite = abs(u - (z - 7)) < 1e-4 and abs(v - y) < 1e-4
        uu = 1 - u if (abs(u - x) < 1e-4 and not zseite) else u
        t = (1 - x, y, z, uu, v); key = tuple(round(q, 5) for q in t)
        j = cidx.get(key)
        if j is None:
            j = len(db.C) + len(neueC); neueC.append(t); cidx[key] = j
        cmap[c] = j; return j
    # Dreieckslisten mit umgekehrtem Umlaufsinn
    neueA = []; neueB = []; bmap = {}; na0 = db.kopf[4]; nb0 = db.kopf[5]
    def b_spiegel(b):
        if b in bmap: return bmap[b]
        s, cnt = db.B[b]; t = db.A(s, cnt); r = []
        for i in range(0, cnt, 3): r += [t[i], t[i + 2], t[i + 1]]
        j = nb0 + len(neueB); neueB.append((na0 + len(neueA), cnt)); neueA.extend(r); bmap[b] = j; return j
    neueTeile = []; neueDaten = []; neueFormen = []
    for k in neu:
        r = bytearray(db.form(k))
        out = bytearray(r)
        out[:64] = mraster(r[:64])
        f0, f1, f2, f3 = folge[k]
        m = lambda f: -1 if f < 0 else spiegel[f]
        struct.pack_into("<4i", out, 0x40, m(f1), m(f0), m(f3), m(f2))
        e = r[0x50:0x54]; out[0x50:0x54] = bytes([e[1], e[0], e[3], e[2]])
        neueFormen.append(bytes(out))
        for p in range(3):
            cnt, b = db.teile[k * 3 + p]; ec, by = db.tdaten[k * 3 + p]
            nbi = b_spiegel(b) if cnt else b
            neueTeile.append((cnt, nbi)); neueDaten.append(([c_spiegel(c) for c in ec], by))
    print(f"neu: {len(neueFormen)} Formen, {len(neueA)} A, {len(neueB)} B, {len(neueC)} C")
    # schreiben
    kopf = list(db.kopf); kopf[2] = n + len(neu); kopf[4] += len(neueA); kopf[5] += len(neueB); kopf[6] += len(neueC)
    with open(a[1], "wb") as o:
        o.write(struct.pack("<7i", *kopf))
        o.write(db.d[28:db.o_form])
        for cnt, b in neueTeile: o.write(struct.pack("<HI", cnt, b))
        o.write(db.d[db.o_form:db.o_a]); o.write(b"".join(neueFormen))
        o.write(db.d[db.o_a:db.o_b]); o.write(struct.pack(f"<{len(neueA)}H", *neueA))
        o.write(db.d[db.o_b:db.o_c]); o.write(b"".join(struct.pack("<II", *x) for x in neueB))
        o.write(db.d[db.o_c:db.o_daten]); o.write(b"".join(struct.pack("<5f", *x) for x in neueC))
        o.write(db.d[db.o_daten:])
        for ec, by in neueDaten: o.write(struct.pack(f"<{len(ec)}H", *ec)); o.write(by)
    print(f"{a[1]}: {os.path.getsize(a[1])} Byte, {kopf[2]} Formen")
    # gespiegelte Bausteine
    for p, ziel in paare:
        w, h = p.w, p.h
        def rev(feld, b):
            o = []
            for y in range(len(feld) // b): o += list(feld[y * b:(y + 1) * b])[::-1]
            return o
        pw.Pmp(w, h, rev(p.typ, w), [spiegel[k] for k in rev(p.form, w)], rev(p.geh, w * 8), rev(p.licht, w)).schreiben(ziel)
        print(f"{ziel}: {w} x {h}")
    # Selbstprüfung: neue Datei lesen, Gitter der neuen Formen = gespiegeltes Gitter
    t = Bdb(a[1]); fehl = 0
    for i, k in enumerate(neu):
        mg = frozenset((round(1 - x, 3), y, z) for x, y, z in db.gitter(k))
        if t.gitter(n + i) != mg: fehl += 1
    print(f"Pruefung: {len(neu) - fehl} von {len(neu)} neuen Formen mit exakt gespiegeltem Gitter")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
