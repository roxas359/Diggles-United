#!/usr/bin/env python3
"""Diggles-RE (eigener Code, Schicht 1312, Frage 6): einen Mehrspieler-Startplatz links/rechts spiegeln.

Aufruf: start_spiegeln.py <data-Ordner> <Startplatz ohne .tcl, z. B. multi_swf_start_010_a_1> <Ausgabe-Ordner> [BlockDB2.BDB]

Ein Startplatz besteht aus Templates/tcl/<name>.tcl (split_template <name>.tcl <form>.pmp W H { {teil.tcl teil.pmp x y} ... }),
den Teil-Skripten Templates/tcl/split/splt_<name>_tXY.tcl (Objekte schon in Startplatz-Koordinaten: jedes Teil zieht seinen
Versatz wieder ab), der Ebene 2 Templates/l2m/<name>.l2m und den Anschlüssen Templates/ent/<form>.ent.
Erzeugt im Ausgabe-Ordner:
  <form>_dres.pmp / <form>_dres.ent   (Form über BlockDB-Spiegelpartner, pmp_werkzeug.spiegeln; Anschlüsse x -> 8W - x)
  <welt>_start_<nr>_dres_<spieler>.tcl / .l2m (ein MapTemplateSet mit map_template + map_setlayer2 + allen Objekten gespiegelt)
Der Name muss multi_<welt>_start_..._<Spieler>.tcl bleiben (dre_startplaetze in multiplayer.tcl erkennt Startplätze daran).
Die Ausgabe ist eine abgeleitete Spieldatei: nur im privaten Arbeitsbereich bzw. lokal beim Spieler erzeugen, nie veröffentlichen.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pmp_werkzeug as pw


def lies(p):
    return open(p, "rb").read().decode("latin-1")


def main(a):
    if len(a) < 3:
        print(__doc__); return 2
    data, name, aus = a[0], a[1], a[2]
    bdb = a[3] if len(a) > 3 else os.path.join(data, "BlockDB2.BDB")
    T = os.path.join(data, "Templates")
    kopf = lies(os.path.join(T, "tcl", name + ".tcl"))
    m = re.search(r"split_template\s+\S+\s+(\S+)\.pmp\s+(\d+)\s+(\d+)\s*\{(.*)\}", kopf, re.S)
    if not m: raise SystemExit("kein split_template in " + name)
    form, w, h = m.group(1), int(m.group(2)), int(m.group(3))
    teile = re.findall(r"\{\s*(\S+\.tcl)\s+(\S+\.pmp)\s+(\d+)\s+(\d+)\s*\}", m.group(4))
    mm = re.match(r"(multi_[a-z]+_start_\d+)_([a-z]+)_(\d+)$", name)
    # Startplaetze: multi_<welt>_start_<nr>_dres_<spieler> (dre_startplaetze erkennt sie am Namen); andere zerlegte Bausteine
    # (Hoehlen, spiegel_alles.py --ganz): <name>_dres
    # 13.12. (Plan 1313 P4): andere Varianten als a -> _dres<Buchstabe>_ (siehe spiegel_alles.dres_name)
    neu = f"{mm.group(1)}_dres{'' if mm.group(2) == 'a' else mm.group(2)}_{mm.group(3)}" if mm else name + "_dres"
    os.makedirs(aus, exist_ok=True)
    # Form + Anschlüsse
    fp = os.path.join(aus, form + "_dres.pmp")
    if not os.path.exists(fp):
        x = pw.Pmp.lesen(pw.finde(os.path.join(T, form + ".pmp")))
        if (x.w, x.h) != (w, h): raise SystemExit(f"Form {form}: {x.w}x{x.h}, Kopf sagt {w}x{h}")
        z, zaehler = pw.spiegeln(x, pw.BlockDB(bdb)); z.schreiben(fp)
        print(f"{fp}: Formen {dict(zaehler)}")
    if True:  # Anschluesse immer schreiben (auch wenn die Form schon von bdb_spiegel.py kommt)
        ent = pw.finde(os.path.join(T, "ent", form + ".ent"))
        if os.path.exists(ent):
            zeilen = []
            for zl in lies(ent).splitlines():
                t = zl.split()
                if len(t) == 4 and t[0] == "map_entry": zeilen.append(f"map_entry {t[1]} {w * 8 - int(t[2])} {t[3]}")
                elif zl.strip(): zeilen.append(zl)
            open(os.path.join(aus, form + "_dres.ent"), "wb").write(("\r\n".join(zeilen) + "\r\n").encode("latin-1"))
    # Ebene 2
    l2 = pw.finde(os.path.join(T, "l2m", name + ".l2m"))
    if os.path.exists(l2):
        open(os.path.join(aus, neu + ".l2m"), "wb").write(pw.l2m_spiegeln(open(l2, "rb").read()))
    # Klassen für _l/_r-Tausch: alle Klassennamen aus den Objekt-Skripten der Startplätze
    klassen = set()
    for f in os.listdir(os.path.join(T, "tcl", "split")):
        if f.startswith("splt_multi_"):
            klassen.update(re.findall(r"new (\w+) \"\"", lies(os.path.join(T, "tcl", "split", f))))
    # Objekte aller Teile
    rumpf = []; n = 0
    for tcl, _pmp, _x, _y in teile:
        t = lies(os.path.join(T, "tcl", "split", tcl)).replace("\r\n", "\n")
        j = t.find("\n", t.find("proc MapTemplateSet")) + 1; k = t.rfind("}")
        weg = re.compile(r"^\s*(map_setlayer2 |set [xy]offset \[expr)")
        stueck = "\n".join(z for z in t[j:k].split("\n") if not weg.match(z)) + "\n"
        n += stueck.count("set objhandle [new ")
        rumpf.append(pw.objekte_spiegeln(stueck, w, klassen).rstrip("\n"))
    text = (f"# Diggles-RE (Schicht 1312, Versuch): Spiegelbild von {name} (Form {form} ueber BlockDB-Spiegelpartner,\n"
            f"# Ebene 2 und Objekte gespiegelt; start_spiegeln.py). Name muss multi_*_start_*_<Spieler>.tcl sein (dre_startplaetze).\n"
            "proc MapTemplateSet {xoffset yoffset} {\n\tloading_objdetail high\n"
            f"\tmap_template {form}_dres.pmp $xoffset $yoffset\n")
    if os.path.exists(l2): text += f"\tmap_setlayer2 $xoffset $yoffset {neu}.l2m\n"
    text += "\n".join(rumpf) + "\n}\n"
    open(os.path.join(aus, neu + ".tcl"), "wb").write(text.replace("\n", "\r\n").encode("latin-1"))
    print(f"{neu}.tcl: {n} Objekte aus {len(teile)} Teilen")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
