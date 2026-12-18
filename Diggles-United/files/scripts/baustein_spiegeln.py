#!/usr/bin/env python3
"""Diggles-RE: einfachen Baustein (ohne split_template) links/rechts spiegeln – Plan 1312, Frage 11.

Aufruf: baustein_spiegeln.py <data> <Baustein> <Ausgabe> [<Form_gespiegelt.pmp>]
  <Baustein>  z. B. urw_gng_024_a  (liest data/Templates/tcl/<Baustein>.tcl und data/Templates/l2m/<Baustein>.l2m)
  schreibt    <Ausgabe>/<Baustein>_dres.tcl (map_template -> <Form>_dres.pmp, map_setlayer2 -> <Baustein>_dres.l2m, Objekte
              gespiegelt) und <Ausgabe>/<Baustein>_dres.l2m.
Die gespiegelte Form selbst (pmp + erweiterte BlockDB) erzeugt bdb_spiegel.py; die .ent der Form (Anschluesse) wird mit
geschrieben, wenn die Original-.ent gefunden wird. Alles abgeleitete Spieldateien – nur lokal.
"""
import os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pmp_werkzeug as pw


def main(data, name, aus):
    T = os.path.join(data, "Templates")
    tcl = open(os.path.join(T, "tcl", name + ".tcl"), "rb").read().decode("latin-1")
    if "split_template" in tcl: raise SystemExit("Baustein mit split_template – dafuer start_spiegeln.py nehmen")
    m = re.search(r"map_template\s+(\S+)\.pmp", tcl)
    form = m[1]
    pmp = next(p for p in (pw.finde(os.path.join(T, "pmp", form + ".pmp")), pw.finde(os.path.join(T, form + ".pmp"))) if os.path.exists(p))
    w, h = struct.unpack("<II", open(pmp, "rb").read(8))
    neu = tcl.replace(f"map_template {form}.pmp", f"map_template {form}_dres.pmp")
    l2m_alt = re.search(r"map_setlayer2\s+\S+\s+\S+\s+(\S+)\.l2m", tcl)
    l2m_pfad = pw.finde(os.path.join(T, "l2m", l2m_alt[1] + ".l2m")) if l2m_alt else ""
    if l2m_alt and not os.path.exists(l2m_pfad):
        l2m_alt = None   # 13.12.: Original verweist auf fehlende Ebene 2 (z. B. swf_gng_018_b) - Verweis unveraendert lassen wie im Original
    if l2m_alt:
        neu = neu.replace(f"{l2m_alt[1]}.l2m", f"{name}_dres.l2m")
        roh = open(l2m_pfad, "rb").read()
        open(os.path.join(aus, name + "_dres.l2m"), "wb").write(pw.l2m_spiegeln(roh))
    neu = pw.objekte_spiegeln(neu, w)
    open(os.path.join(aus, name + "_dres.tcl"), "wb").write(neu.encode("latin-1"))
    for ent in (pw.finde(os.path.join(T, "ent", form + ".ent")), pw.finde(os.path.join(T, form + ".ent"))):
        if os.path.exists(ent):
            zeilen = []
            for z in open(ent, "rb").read().decode("latin-1").splitlines():
                t = z.split()
                if len(t) == 4 and t[0] == "map_entry": z = f"map_entry {t[1]} {w * 8 - int(t[2])} {t[3]}"
                zeilen.append(z)
            open(os.path.join(aus, form + "_dres.ent"), "wb").write(("\r\n".join(zeilen) + "\r\n").encode("latin-1"))
            break
    print(f"{name}: Form {form} {w}x{h} -> {name}_dres.tcl" + (f", {name}_dres.l2m" if l2m_alt else ""))


if __name__ == "__main__":
    if len(sys.argv) < 4: print(__doc__); sys.exit(1)
    main(*sys.argv[1:4])
