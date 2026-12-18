#!/usr/bin/env python3
"""Diggles-RE Mod-Werkzeug (eigener Code, Keim für einen eigenen Modmanager).

Ein Mod ist ein Ordner mit mod.json:
  {"name": "...", "beschreibung": "...", "beleg": "...",
   "aenderungen": [{"datei": "data/Scripts/...", "alt": "...", "neu": "...", "anzahl": 1}, ...]}
Texte werden als latin-1 behandelt; Zeilenenden im JSON ausdrücklich ("\\r\\n"), weil die Spielskripte CRLF haben.

Aufruf:  dre_mod.py SPIELORDNER ein|aus|status MODORDNER [MODORDNER ...]
  ein    – prüft zuerst ALLE Änderungen (Fundstelle genau "anzahl"-mal vorhanden), sichert jede Datei einmalig als
           <datei>.dre_orig und schreibt dann. Schon eingebaute Änderungen werden erkannt und übersprungen.
  aus    – stellt das gesicherte Original jeder Datei dieses Mods wieder her und baut danach alle ANDEREN Mods, die
           an derselben Datei eingebaut waren, erneut ein (gesucht in den Nachbarordnern des Mod-Ordners, z. B.
           decomp/testmods/*). Seit 08.11. 09:10; vorher entfernte "aus" auch fremde Mods an derselben Datei.
  status – zeigt je Änderung: eingebaut / original / unbekannt, und SHA-256 (16 Zeichen) jeder Datei.
Grundsatz: Nichts wird geändert, wenn auch nur eine Fundstelle nicht passt (kein stilles Ins-Leere-Laufen wie beim
Community-Modmanager, vgl. decomp/MODS_UEBERSICHT.md)."""
import hashlib, json, os, sys


def sha(b): return hashlib.sha256(b).hexdigest()[:16]


def lade(modordner):
    m = json.load(open(os.path.join(modordner, "mod.json"), encoding="utf-8"))
    for a in m["aenderungen"]:
        a["alt_b"] = a["alt"].encode("latin-1"); a["neu_b"] = a["neu"].encode("latin-1")
        a.setdefault("anzahl", 1)
    return m


def zustand(daten, a):
    if daten.count(a["neu_b"]) == a["anzahl"] and daten.count(a["alt_b"]) == 0: return "eingebaut"
    if daten.count(a["alt_b"]) == a["anzahl"]: return "original"
    return "unbekannt"


def main():
    spiel, aktion, mods = sys.argv[1], sys.argv[2], sys.argv[3:]
    for mo in mods:
        m = lade(mo)
        print(f"== {m['name']}: {m.get('beschreibung', '')}")
        dateien = {}
        for a in m["aenderungen"]:
            p = os.path.join(spiel, a["datei"])
            dateien.setdefault(p, open(p, "rb").read())
        if aktion == "status":
            for a in m["aenderungen"]:
                print(f"   {a['datei']}: {zustand(dateien[os.path.join(spiel, a['datei'])], a)}")
            for p, d in dateien.items(): print(f"   sha {sha(d)}  {os.path.relpath(p, spiel)}")
        elif aktion == "ein":
            for a in m["aenderungen"]:
                z = zustand(dateien[os.path.join(spiel, a["datei"])], a)
                if z == "unbekannt": sys.exit(f"ABBRUCH: Fundstelle passt nicht in {a['datei']} – nichts geändert")
            for p in dateien:
                if not os.path.exists(p + ".dre_orig"): open(p + ".dre_orig", "wb").write(dateien[p])
            for a in m["aenderungen"]:
                p = os.path.join(spiel, a["datei"])
                if zustand(dateien[p], a) == "original": dateien[p] = dateien[p].replace(a["alt_b"], a["neu_b"])
            for p, d in dateien.items():
                open(p, "wb").write(d); print(f"   eingebaut  sha {sha(d)}  {os.path.relpath(p, spiel)}")
        elif aktion == "aus":
            andere = []   # andere Mods (Nachbarordner), die an einer dieser Dateien vollständig eingebaut sind
            eltern = os.path.dirname(os.path.abspath(mo))
            for n in sorted(os.listdir(eltern)):
                o = os.path.join(eltern, n)
                if os.path.abspath(o) == os.path.abspath(mo) or not os.path.isfile(os.path.join(o, "mod.json")): continue
                am = lade(o); betr = [a for a in am["aenderungen"] if os.path.join(spiel, a["datei"]) in dateien]
                if betr and all(zustand(dateien[os.path.join(spiel, a["datei"])], a) == "eingebaut" for a in betr):
                    andere.append(am)
            for p in dateien:
                if os.path.exists(p + ".dre_orig"):
                    d = open(p + ".dre_orig", "rb").read()
                    for am in andere:   # andere Mods auf dem Original erneut anwenden
                        for a in am["aenderungen"]:
                            if os.path.join(spiel, a["datei"]) == p:
                                if zustand(d, a) != "original": sys.exit(f"ABBRUCH: {am['name']} passt nicht mehr auf das Original von {a['datei']} – nichts geändert")
                                d = d.replace(a["alt_b"], a["neu_b"])
                    behalten = any(os.path.join(spiel, a["datei"]) == p for am in andere for a in am["aenderungen"])
                    open(p, "wb").write(d)
                    if not behalten: os.remove(p + ".dre_orig")
                    nb = [am["name"] for am in andere if any(os.path.join(spiel, a["datei"]) == p for a in am["aenderungen"])]
                    print(f"   Original zurück{' + ' + ', '.join(nb) + ' erneut' if nb else ''}  sha {sha(d)}  {os.path.relpath(p, spiel)}")
                else: print(f"   keine Sicherung: {os.path.relpath(p, spiel)}")


if __name__ == "__main__":
    main()
