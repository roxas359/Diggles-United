#!/usr/bin/env python3
"""Diggles-RE: Erzeuger-Mods (eigener Code; vorbereitet 12.12.2026 fuer Bericht 1312 Frage 8 und 11 - noch von keiner Mod benutzt).

Eine Mod kann in mod.json statt fertiger Dateien einen Erzeuger angeben, der die Dateien beim Anwenden LOKAL aus den
eigenen Spieldateien herstellt (abgeleitete Spieldateien gehoeren nie in Pack, Repo oder Release - CLAUDE.md Regel 1):

  "erzeuger": {
    "skript":  "<Pfad zum Python-Skript, relativ zum Mod-Ordner>",
    "code":    ["<weitere Skript-Dateien, relativ zum Mod-Ordner>", ...],   (nur fuer den Zwischenspeicher-Schluessel)
    "args":    ["--ganz", "{data}", "{aus}", "{mods}/starter_karten_v3/karten/x.tcl", ...],
    "eingaben": ["data/BlockDB2.BDB", ...],                                  (Spielpfade; Original .dre_orig bevorzugt)
    "pruefsumme": false                                                     (optional: erzeugte Dateien NICHT in die Pack-
  }                                                                          Pruefsumme, z. B. sprachabhaengige Sprach-Stuecke)

Platzhalter: {data} = Spiel-Datenordner, {aus} = Ausgabeordner, {mods} = Ordner der Mods (testmods), {mod} = Mod-Ordner.
Der Erzeuger schreibt seine Dateien nach {aus} und dort `dateien.json` = Liste {"datei": Spielpfad, "quelle": Pfad in {aus}}.
Ausgabe liegt unter <Spielordner>/dre_erzeugt/<Modname>/ und wird nur neu erzeugt, wenn sich der Schluessel aendert
(Skript-Dateien, Argumente, Groesse/Anfang/Ende der Eingaben). Die erzeugten Dateien gehen wie normale "dateien" in die
Pack-Pruefsumme - zwei PCs mit gleichem Pack und gleichen Original-Spieldateien bekommen damit dieselbe Pruefsumme
(gemessen 12.12.: spiegel_alles.py auf Linux und Windows 157/157 Dateien byte-gleich)."""
import hashlib, json, os, shutil, subprocess, sys, threading

MODS = os.path.dirname(os.path.abspath(__file__))
_SPERRE = threading.Lock()   # der Modmanager bedient Anfragen parallel (pruefen/anwenden) - nie zwei Erzeuger in denselben Ordner


def _pfad(m, p):
    return os.path.normpath(os.path.join(m["_ordner"], p))


def _ersetzen(a, werte):
    for k, v in werte.items(): a = a.replace("{" + k + "}", v)
    return a


def _werte(spiel, m, aus):
    return {"data": os.path.join(spiel, "data"), "aus": aus, "mods": MODS, "mod": os.path.normpath(m["_ordner"])}


def _kurz(q):
    """Groesse + Anfang + Ende statt Zeitstempel: .dre_orig entsteht beim Anwenden neu (neue Zeit, gleicher Inhalt)."""
    n = os.path.getsize(q)
    with open(q, "rb") as f:
        kopf = f.read(1 << 20); f.seek(max(0, n - (1 << 20))); ende = f.read()
    return f"{n}\0".encode() + hashlib.sha256(kopf + ende).digest()


def schluessel(spiel, m):
    e = m["erzeuger"]; h = hashlib.sha256()
    h.update(json.dumps({k: e.get(k) for k in ("skript", "code", "args", "eingaben", "pruefsumme")}, sort_keys=True).encode())
    for p in [e["skript"]] + list(e.get("code", [])):
        q = _pfad(m, p)
        if not os.path.isfile(q): raise ValueError(f"{m['name']}: Erzeuger-Datei fehlt: {p}")
        h.update(p.encode() + b"\0" + open(q, "rb").read().replace(b"\r\n", b"\n") + b"\0")   # CRLF egal (git unter Windows)
    # Review 13.12. Fund 11 (14.12.): "eingaben_liste" = {"liste": <Datei relativ zur Mod>, "muster": ["data/Templates/tcl/{n}.tcl", ...]} -
    # Spieldateien je Listeneintrag (z. B. die gelesenen Bausteinvorlagen) mit in den Schluessel; aendert eine Mod eine Vorlage, wird neu erzeugt.
    el = e.get("eingaben_liste")
    if el:
        lq = _pfad(m, el["liste"])
        namen = [z.strip() for z in open(lq, encoding="utf-8", errors="replace").read().splitlines() if z.strip() and not z.startswith("#")]
        extra = [mu.replace("{n}", n) for n in namen for mu in el.get("muster", [])]
        h.update(json.dumps(el, sort_keys=True).encode())
    else: extra = []
    for d in list(e.get("eingaben", [])) + extra:
        q = os.path.join(spiel, d)
        if os.path.exists(q + ".dre_orig"): q += ".dre_orig"
        if not os.path.exists(q): h.update(f"{d}:fehlt\0".encode()); continue
        h.update(f"{d}:".encode() + _kurz(q))
    # Review 12.12. 20:30 (Punkt 3): Argumente, die auf vorhandene Dateien zeigen (z. B. {mods}/…/karte.tcl), mit Inhalt in den Schluessel -
    # sonst wuerde eine geaenderte Karte nicht neu erzeugt. Ordner-Argumente ({data}) gehen nicht ein: was der Erzeuger dort liest, gehoert in "eingaben".
    for a in e.get("args", []):
        q = _ersetzen(a, _werte(spiel, m, "<aus>"))
        if "<aus>" not in q and os.path.isfile(q): h.update(a.encode() + b"\0" + open(q, "rb").read().replace(b"\r\n", b"\n") + b"\0")
    return h.hexdigest()


def erzeugen(spiel, m, protokoll=None):
    """Liefert die erzeugten Dateien als Liste {"datei", "quelle" (absolut)}; wirft ValueError, wenn der Erzeuger scheitert."""
    with _SPERRE:
        return _erzeugen(spiel, m, protokoll)


def _erzeugen(spiel, m, protokoll):
    e = m["erzeuger"]
    aus = os.path.join(spiel, "dre_erzeugt", m["name"])
    sch = schluessel(spiel, m)
    merk = os.path.join(aus, "dre_schluessel.txt"); liste = os.path.join(aus, "dateien.json")
    alt = open(merk, encoding="ascii").read().strip() if os.path.isfile(merk) else ""
    if alt != sch or not os.path.isfile(liste):
        if os.path.isdir(aus): shutil.rmtree(aus)
        os.makedirs(aus)
        werte = _werte(spiel, m, aus)
        cmd = [sys.executable, _pfad(m, e["skript"])] + [_ersetzen(a, werte) for a in e.get("args", [])]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        except Exception as ex:
            shutil.rmtree(aus, ignore_errors=True); raise ValueError(f"{m['name']}: Erzeuger nicht gestartet: {ex}")
        if r.returncode != 0 or not os.path.isfile(liste):
            shutil.rmtree(aus, ignore_errors=True)
            rest = ((r.stderr or "") + (r.stdout or "")).strip().splitlines()[-3:]
            raise ValueError(f"{m['name']}: Erzeuger gescheitert (Code {r.returncode}): " + " | ".join(rest))
        try: out = _pruefen(m, e, aus, liste)   # Review Punkt 4: erst pruefen, dann den Schluessel merken
        except ValueError: shutil.rmtree(aus, ignore_errors=True); raise
        open(merk, "w", encoding="ascii").write(sch + "\n")
        if protokoll is not None: protokoll.append(f"{m['name']}: Dateien lokal erzeugt ({len(out)})")
        return out
    return _pruefen(m, e, aus, liste)


def _pruefen(m, e, aus, liste):
    out = []
    for x in json.load(open(liste, encoding="utf-8")):
        q = os.path.normpath(os.path.join(aus, x["quelle"]))
        if not q.startswith(os.path.normpath(aus) + os.sep) or not os.path.isfile(q):
            raise ValueError(f"{m['name']}: erzeugte Datei fehlt oder liegt ausserhalb: {x['quelle']}")
        d = str(x["datei"]).replace("\\", "/")     # Review Punkt 5: Ziel nur relativ unter data/
        if not d.startswith("data/") or ".." in d.split("/") or ":" in d:
            raise ValueError(f"{m['name']}: Zielpfad nicht erlaubt (nur data/...): {x['datei']}")
        out.append({"datei": d, "quelle": q, "ohne_pruefsumme": e.get("pruefsumme", True) is False})
    return out


if __name__ == "__main__":   # Test: dre_erzeuger.py SPIELORDNER MODORDNER
    sys.path.insert(0, MODS)
    from dre_pack import lade_mod
    mm = lade_mod(sys.argv[2]); p = []
    print(len(erzeugen(sys.argv[1], mm, p)), "Dateien;", *p)
