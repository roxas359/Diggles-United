#!/usr/bin/env python3
"""Diggles-RE (Plan 1312, Frage 11): Starterkarten mit echt gespiegelten rechten Basen in einem Schritt erzeugen.

Aufruf: spiegel_alles.py [--alle-stufen] [--ganz] [--nur-bdb] <data> <Ausgabe> [<karte.tcl> ...]
  --nur-bdb  dateien.json nennt nur die erweiterten BlockDBs (Mod "formen_gespiegelt": fest in jedem Pack, damit Spielstaende
             mit gespiegelten Basen auch ohne die Karten-Mod ladbar bleiben; gleiche Formnummern wie der volle Lauf)
  --ganz     ganze rechte Kartenhaelfte als Spiegelbild der linken (Hoehlen, Gaenge, Monster, Schatztonnen ...), nicht nur die Basen
  --raster   (mit --ganz) gespiegelte Bausteine 1 Zelle weiter links setzen (Spiegelachse mw-1 statt mw). Grund (Nutzer 13.12.,
             Messung get_hmap/is_dig_marked): Das Grabraster sind Zellpaare (ungerade, gerade) in x; ein Spiegel um die gerade
             Kartenbreite macht daraus (gerade, ungerade) -> senkrechte Ausgaenge der rechten Basen lagen 1 Zelle (halber Grabblock)
             rechts neben dem Raster. Ohne den Schalter wie bisher (Pakete bis test_v291).
  <data>     Spiel-Datenordner (liest Templates/, GameScripts/, BlockDB*.BDB bzw. deren .dre_orig)
  <Ausgabe>  bekommt: BlockDB2.BDB (bzw. 0/1/2 mit --alle-stufen), gespiegelte Formen (*_dres.pmp/.ent), Startplaetze
             (multi_<welt>_start_<nr>_dres_<sp>.tcl/.l2m), Gang-Stummel (<welt>_gng_02[34]_<v>_dres.tcl/.l2m), die umgebauten
             Karten und dateien.json (Liste fuer mod.json "dateien").
  Karten     ohne Angabe: alle GameScripts/multi_dm_dre_*.tcl ausser Testkarten (*_test_*), bei denen rechts derselbe
             Startplatz steht wie links.

Je Karte: Startplaetze in der rechten Kartenhaelfte -> <name>_dres_<sp>; die vier 4x4-Stummel um diese Basis werden an die
Spiegelstelle gesetzt (021 <-> 022 tauschen; 023/024 als gespiegelte Stummel, karte_anschluss_spiegeln.py --echt). Die
Formen aller betroffenen Startplaetze und Stummel bekommen in einem Lauf ihre Spiegelformen (bdb_spiegel.py; mit
--alle-stufen auch BlockDB0/1 mit denselben Formnummern).
Alles Erzeugte sind abgeleitete Spieldateien: nur lokal, nie ins Repo oder in ein Release.
"""
import json, os, re, shutil, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bdb_spiegel, start_spiegeln, baustein_spiegeln
import pmp_werkzeug as pw

START = re.compile(r"^(\s*)\{(-?\d+)\s+(-?\d+)\s+(multi_[a-z]+_start_\d+)_([a-z]+)_(\d+)(\s+\d+)?\}(\s*)$")
STUMMEL = re.compile(r"^(\s*)\{(-?\d+)\s+(-?\d+)\s+(([a-z]+)_gng_02([1-4])_[a-z])\}(\s*)$")


def lies(p):
    return open(p, "rb").read().decode("latin-1")


def start_kopf(T, name):
    m = re.search(r"split_template\s+\S+\s+(\S+)\.pmp\s+(\d+)\s+(\d+)", lies(os.path.join(T, "tcl", name + ".tcl")))
    return m[1], int(m[2]), int(m[3])


def form_von(T, baustein):
    return re.search(r"map_template\s+(\S+)\.pmp", lies(os.path.join(T, "tcl", baustein + ".tcl")))[1]


def pmp_pfad(T, form):
    for p in (pw.finde(os.path.join(T, form + ".pmp")), pw.finde(os.path.join(T, "pmp", form + ".pmp"))):
        if os.path.exists(p): return p
    raise FileNotFoundError(form)


def karte_umbauen(text, T):
    """Gibt (neuer Text, {Startplatz}, {Stummel}) zurueck oder None, wenn nichts zu spiegeln ist."""
    nl = "\r\n" if "\r\n" in text else "\n"
    z = text.split(nl)
    mw = int(re.search(r'map_size\s+"(\d+)\s+\d+"', text)[1])
    starts, links = [], set()
    for i, l in enumerate(z):
        m = START.match(l)
        if not m: continue
        form, w, h = start_kopf(T, f"{m[4]}_{m[5]}_{m[6]}")
        x = int(m[2])
        if m[5] == "dres": return None  # schon umgebaut
        if x + w / 2 > mw / 2: starts.append((i, m, w, h))
        else: links.add((m[4], m[5]))
    starts = [s for s in starts if (s[1][4], s[1][5]) in links]
    if not starts: return None
    neue_starts, stummel = set(), set()
    for i, m, w, h in starts:
        X, Y = int(m[2]), int(m[3])
        z[i] = f"{m[1]}{{{m[2]}\t{m[3]}\t{m[4]}_dres_{m[6]}{m[7] or ''}}}{m[8]}"
        neue_starts.add(f"{m[4]}_{m[5]}_{m[6]}")
        for j, l in enumerate(z):
            s = STUMMEL.match(l)
            if not s: continue
            rx, ry = int(s[2]) - X, int(s[3]) - Y
            if not (-4 <= rx <= w and -4 <= ry <= h) or (0 <= rx < w and 0 <= ry < h): continue
            name, art = s[4], s[6]
            if art in "12":
                name2 = name.replace("_gng_021_", "_gng_02X_").replace("_gng_022_", "_gng_021_").replace("_gng_02X_", "_gng_022_")
                z[j] = f"{s[1]}{{{X + w - rx - 4}\t{s[3]}\t{name2}}}{s[7]}"
            else:
                z[j] = f"{s[1]}{{{X + w - rx - 4}\t{s[3]}\t{name}_dres}}{s[7]}"; stummel.add(name)
    return nl.join(z), neue_starts, stummel


EINTRAG = re.compile(r"^(\s*)\{(-?\d+)\s+(-?\d+)\s+([a-z]\w+)(\s+\d+)?\}(\s*)$")


def baustein_info(T, name):
    """('split'|'einfach', Form, W, H) eines Bausteins."""
    t = lies(os.path.join(T, "tcl", name + ".tcl"))
    m = re.search(r"split_template\s+\S+\s+(\S+)\.pmp\s+(\d+)\s+(\d+)", t)
    if m: return "split", m[1], int(m[2]), int(m[3])
    f = re.search(r"map_template\s+(\S+)\.pmp", t)[1]
    w, h = struct.unpack("<II", open(pmp_pfad(T, f), "rb").read(8))
    return "einfach", f, w, h


def dres_name(n):
    """13.12. (Plan 1313 P4): Variante a -> _dres_<Spieler> (wie bisher, Starterkarten), andere Varianten -> _dres<Buchstabe>_<Spieler>
    (urw_start_010_a und _b hätten sonst denselben Spiegelnamen)."""
    m = re.match(r"(multi_[a-z]+_start_\d+)_([a-z]+)_(\d+)$", n)
    if not m: return n + "_dres"
    return f"{m[1]}_dres{'' if m[2] == 'a' else m[2]}_{m[3]}"


def alle_bausteine(T):
    """13.12. (Plan 1313 P4): alle Editor-Bausteine (wie katalog() im Karteneditor: Templates/tcl/*.tcl mit split_ oder map_template,
    ohne splt_ und ohne schon gespiegelte _dres)."""
    out = []
    for f in sorted(os.listdir(os.path.join(T, "tcl"))):
        if not f.endswith(".tcl") or f.startswith("splt_") or "_dres" in f: continue
        try: t = open(os.path.join(T, "tcl", f), "rb").read(3000).decode("latin-1")
        except OSError: continue
        m = re.search(r"split_template\s+\S+\s+(\S+\.pmp)\s+(\d+)\s+(\d+)", t) or re.search(r"map_template\s+(?:\S*/)?(\S+\.pmp)", t)
        if not m: continue
        try: pmp_pfad(T, m.group(1)[:-4])
        except FileNotFoundError: continue
        out.append(f[:-4])
    return out


def karte_ganz(text, T, versatz=0):
    """--ganz: rechte Kartenhaelfte = Spiegelbild der linken (jeder Baustein links -> gespiegelter Baustein an der Spiegelstelle).
    Nur fuer Karten, die schon spiegelbildlich angelegt sind (jeder rechte Baustein ausser Gang-Stummeln hat links ein Gegenstueck an
    der Spiegelstelle). Spielernummern der rechten Startplaetze bleiben. Rueckgabe (Text, {Baustein}) oder None."""
    if "_dres" in text: return None
    nl = "\r\n" if "\r\n" in text else "\n"
    z = text.split(nl)
    mw = int(re.search(r'map_size\s+"(\d+)\s+\d+"', text)[1])
    e = []
    for i, l in enumerate(z):
        m = EINTRAG.match(l)
        if m: e.append((i, m, int(m[2]), int(m[3]), m[4], baustein_info(T, m[4])[2]))
    rechts = [x for x in e if x[2] + x[5] / 2 > mw / 2]
    links = [x for x in e if x[2] + x[5] / 2 < mw / 2]
    if not rechts or not links: return None
    pos = {(x, y, n) for _, _, x, y, n, _ in e}
    for _, _, x, y, n, w in rechts:
        if re.search(r"_gng_02[1-4]_", n): continue
        if not any((mw - x - w + d, y, n) in pos for d in (0, -1, 1)): return None   # nicht spiegelbildlich angelegt (+-1: Editor-Rasterausgleich)
    spieler = {(x + d, y): m[5] for _, m, x, y, n, w in rechts if m[5] for d in (0, 1, -1)}
    neu, bausteine = [], set()
    for _, m, x, y, n, w in links:
        # --raster: Hohlraeume eines Bausteins liegen auf dem Grabraster [2k+0.5, 2k+2.5]; ein im Baustein gespiegelter Baustein bleibt
        # darauf, wenn xr + x + w ungerade ist (Messung 13.12.). Bei gerader Kartenbreite heisst das: 1 Zelle links der Spiegelstelle.
        xs = mw - x - w; xr = xs - 1 if versatz and (xs + x + w) % 2 == 0 else xs; sp = ""
        if m[5]:
            sp = spieler.get((xs, y))
            if sp is None: return None
        neu.append(f"{m[1]}{{{xr}\t{y}\t{dres_name(n)}{sp}}}{m[6]}"); bausteine.add(n)
    weg = {i for i, *_ in rechts}; erst = min(weg)
    aus = []
    for i, l in enumerate(z):
        if i == erst: aus += neu
        if i not in weg: aus.append(l)
    return nl.join(aus), bausteine


LEITER = re.compile(r'new (Leiter\w*) "" "\[expr \{([-0-9.e]+) \+ \$xoffset\}\] \[expr \{([-0-9.e]+) \+ \$yoffset\}\]')


def leiter_bit7(aus):
    """19.12. (Plan 1919 P9): Die Leiter-Messung der Engine (LadderLogic::MeasureShaft 0x60b1b0) prueft je Schritt nur die Zelle
    RECHTS neben der Leiter auf Material-Bit 7 (pmp-Typ | 0x80) und bricht dort ab (decomp/out/einzeln/20b1b0.c). Im Original liegt
    die Wandzelle mit Bit 7 links der Leiter; im Spiegel landet sie rechts -> alle gespiegelten Baustein-Leitern blieben 0,5 lang
    (nur Fussstueck, Troll Raid 8/8 rechts). Abhilfe: in der gespiegelten Form fuer die Schachtzeilen jeder Leiter Bit 7 der rechten
    Nachbarzelle = Bit 7 der linken (= Original-rechts), bis zur ersten Zeile, an der das Original stoppt. Gibt Zahl der Aenderungen."""
    je_form = {}
    for f in sorted(os.listdir(aus)):
        if not f.endswith(".tcl") or "_dres" not in f: continue
        t = lies(os.path.join(aus, f))
        m = re.search(r"map_template\s+(\S+_dres)\.pmp", t)
        if not m: continue
        for k, x, y in LEITER.findall(t): je_form.setdefault(m[1], set()).add((float(x), float(y)))
    n = 0
    for form, leitern in sorted(je_form.items()):
        fp = os.path.join(aus, form + ".pmp")
        if not os.path.exists(fp): continue
        p = pw.Pmp.lesen(fp); alt = bytes(p.typ)
        for x, y in sorted(leitern):
            c = int(x); r = (int(y * 8) - 2) >> 3
            if c < 1 or c + 1 >= p.w or r < 0 or r >= p.h: continue
            while r >= 0:
                links = p.typ[r * p.w + c - 1] & 0x80
                i = r * p.w + c + 1
                p.typ[i] = (p.typ[i] & 0x7f) | links
                if links or p.typ[r * p.w + c] & 0x80: break
                r -= 1
        if bytes(p.typ) != alt:
            open(fp, "wb").write(p.bytes(p._rl)); n += sum(a != b for a, b in zip(alt, p.typ))
    return n


def main(a):
    stufen = "--alle-stufen" in a; ganz = "--ganz" in a; nur_bdb = "--nur-bdb" in a; versatz = 1 if "--raster" in a else 0
    alle = "--alle-bausteine" in a   # 13.12. (Plan 1313 P4): alle Editor-Bausteine spiegeln (Editor-Haken „Bausteine mitspiegeln“)
    a = [x for x in a if x not in ("--alle-stufen", "--ganz", "--nur-bdb", "--raster", "--alle-bausteine")]
    if len(a) < 2: print(__doc__); return 2
    data, aus = a[0], a[1]
    T = os.path.join(data, "Templates"); GS = os.path.join(data, "GameScripts")
    karten = [] if alle else a[2:] or sorted(os.path.join(GS, f) for f in os.listdir(GS)
                             if re.match(r"multi_dm_dre_.*\.tcl$", f) and "_test_" not in f)
    os.makedirs(aus, exist_ok=True)
    dateien, starts, stummel = [], set(), set()
    zerlegt, einfach = set(), set()
    for k in karten:
        if ganz:
            r = karte_ganz(lies(k), T, versatz)
            if not r: print(f"{os.path.basename(k)}: nicht spiegelbildlich angelegt - uebersprungen"); continue
            text, bs = r
            for b in bs: (zerlegt if baustein_info(T, b)[0] == "split" else einfach).add(b)
            s1, s2 = {b for b in bs if "_start_" in b}, set()
        else:
            r = karte_umbauen(lies(k), T)
            if not r: print(f"{os.path.basename(k)}: nichts zu spiegeln"); continue
            text, s1, s2 = r
            zerlegt |= s1; einfach |= s2
        starts |= s1; stummel |= s2
        ziel = os.path.join(aus, os.path.basename(k))
        open(ziel, "wb").write(text.encode("latin-1"))
        dateien.append(("data/GameScripts/" + os.path.basename(k), os.path.basename(k)))
        print(f"{os.path.basename(k)}: {len(s1)} Startplatz-Art(en), Stummel {sorted(s2)}")
    if alle:
        # feste Liste (Original-Bausteine, 13.12.): eigene Bausteine aus Editor/Mods kaemen sonst je PC unterschiedlich dazu -> andere Pruefsumme
        bl = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spiegel_bausteine_liste.txt")
        liste = [z.strip() for z in open(bl) if z.strip()] if os.path.exists(bl) else alle_bausteine(T)
        for b in liste:
            # Review 13.12.: nicht still ueberspringen - sonst erzeugt ein PC mit abweichender Installation andere Dateien (andere Pruefsumme)
            if not os.path.exists(os.path.join(T, "tcl", b + ".tcl")): raise SystemExit(f"{b}: Original-Baustein fehlt - Spieldateien pruefen (Steam: Dateien ueberpruefen)")
            try: (zerlegt if baustein_info(T, b)[0] == "split" else einfach).add(b)
            except (FileNotFoundError, TypeError, struct.error) as e: raise SystemExit(f"{b}: nicht lesbar ({e}) - Spieldateien pruefen")
        print(f"--alle-bausteine: {len(zerlegt)} zerlegte + {len(einfach)} einfache Bausteine")
    if not (zerlegt or einfach): print("nichts zu tun"); return 0
    # Formen aller zu spiegelnden Bausteine
    formen = sorted({baustein_info(T, b)[1] for b in zerlegt | einfach})
    paare = []
    for f in formen: paare += [pmp_pfad(T, f), os.path.join(aus, f + "_dres.pmp")]
    def quelle(n):
        o = os.path.join(data, n + ".dre_orig")
        p = o if os.path.exists(o) else os.path.join(data, n)
        if struct.unpack_from("<7i", open(p, "rb").read(28))[2] != 118688:
            raise SystemExit(f"{p}: nicht die Original-BlockDB (Formzahl) – erst Original wiederherstellen")
        return p
    b2 = quelle("BlockDB2.BDB")
    # 12.12. 18:10: feste Reihenfolge der neuen Formen (Datei im Repo, eigene Daten = nur Formnummern) -> stabile Nummern
    rf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spiegel_formen_reihenfolge.txt")
    ro = (["--reihenfolge", rf] if os.path.exists(rf) else []) + (["--reihenfolge-aus", os.environ["DRE_REIHE_AUS"]] if os.environ.get("DRE_REIHE_AUS") else [])
    bdb_spiegel.main(ro + [b2, os.path.join(aus, "BlockDB2.BDB")] + paare)
    dateien.append(("data/BlockDB2.BDB", "BlockDB2.BDB"))
    if stufen:
        for q in (0, 1):
            tmp = os.path.join(aus, f".stufe{q}"); os.makedirs(tmp, exist_ok=True)
            p2 = []
            for i in range(0, len(paare), 2): p2 += [paare[i], os.path.join(tmp, os.path.basename(paare[i + 1]))]
            bdb_spiegel.main(["--wie", b2] + (ro[:2] if ro[:1] == ["--reihenfolge"] else []) + [quelle(f"BlockDB{q}.BDB"), os.path.join(aus, f"BlockDB{q}.BDB")] + p2)
            for i in range(1, len(p2), 2):
                if open(p2[i], "rb").read() != open(paare[i], "rb").read(): raise SystemExit(f"Stufe {q}: {p2[i]} weicht ab")
            shutil.rmtree(tmp)
            dateien.append((f"data/BlockDB{q}.BDB", f"BlockDB{q}.BDB"))
    if nur_bdb:             # 12.12. abends: nur die BlockDBs listen (Karten/Bausteine macht die Karten-Mod)
        dateien = [(d, q) for d, q in dateien if d.startswith("data/BlockDB")]
        liste = [{"datei": d, "quelle": q} for d, q in dateien]
        json.dump(liste, open(os.path.join(aus, "dateien.json"), "w"), indent=1)
        print(f"{len(liste)} Dateien (nur BlockDB) -> {os.path.join(aus, 'dateien.json')}")
        return 0
    for f in formen: dateien.append((f"data/Templates/pmp/{f}_dres.pmp", f"{f}_dres.pmp"))
    for s in sorted(zerlegt):
        start_spiegeln.main([data, s, aus])
        neu = dres_name(s)
        dateien.append((f"data/Templates/tcl/{neu}.tcl", neu + ".tcl"))
        if os.path.exists(os.path.join(aus, neu + ".l2m")): dateien.append((f"data/Templates/l2m/{neu}.l2m", neu + ".l2m"))
    for b in sorted(einfach):
        baustein_spiegeln.main(data, b, aus)
        dateien.append((f"data/Templates/tcl/{b}_dres.tcl", b + "_dres.tcl"))
        if os.path.exists(os.path.join(aus, b + "_dres.l2m")): dateien.append((f"data/Templates/l2m/{b}_dres.l2m", b + "_dres.l2m"))
    print(f"Leitern: Bit 7 neben {leiter_bit7(aus)} Zelle(n) angeglichen (Engine prueft nur rechts)")
    for f in formen:
        if os.path.exists(os.path.join(aus, f + "_dres.ent")): dateien.append((f"data/Templates/ent/{f}_dres.ent", f + "_dres.ent"))
    liste = [{"datei": d, "quelle": q} for d, q in dict(dateien).items()]
    json.dump(liste, open(os.path.join(aus, "dateien.json"), "w"), indent=1)
    print(f"{len(liste)} Dateien -> {os.path.join(aus, 'dateien.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
