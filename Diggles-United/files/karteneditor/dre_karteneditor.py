#!/usr/bin/env python3
"""Diggles-RE Karteneditor (eigener Code). Kleine lokale Web-Oberfläche, nur Python-Standardbibliothek.

Start:  python3 dre_karteneditor.py [--spiel SPIELORDNER] [--port 8766] [--ohne-browser]
Öffnet http://127.0.0.1:8766 (nur dieser Rechner).

Mehrspieler-Karten des Spiels sind Tcl-Dateien data/GameScripts/multi_dm_*.tcl: Kartengröße, Welt (Zone), Dichte der
Zufallsfüllung (TempRatio) und eine Liste fester Bausteine {x y name} (Startplätze multi_<welt>_start_..._<spieler>,
Höhlen, Gänge …) plus Material-Rechtecke ({mat {typ x y b h} …}, z. B. der Felsrahmen). Beim Start legt der Host die
festen Bausteine ab, der Kartengenerator des Spiels füllt die Lücken und schickt die fertige Karte an alle.
Der Editor liest die Bausteine (data/Templates/tcl/*.tcl, Größe und Umriss aus der .pmp-Datei; Spieldaten werden nur
gelesen, nichts davon landet im Repo) und schreibt eigene Karten als data/GameScripts/multi_dm_dre_<name>.tcl
(+ Editor-Fassung als JSON in decomp/karten/). „Im Spiel testen“ lässt den echten Generator über den Befehlskanal der
Hülle (diggles_re_befehl.tcl) laufen – dafür muss Diggles mit der Hülle laufen (Hauptmenü oder Partie)."""
import json, os, re, struct, subprocess, sys, threading, time, webbrowser
# v1.1.6 (Plan 7e, Nutzer 21.12.): unter Windows startet "Diggles-United starten.bat" pythonw.exe (kein Konsolenfenster, das Unerfahrene
# schliessen). Dort sind sys.stdout/sys.stderr None -> Ausgaben und unerwartete Fehler in eine Datei neben dem Skript (beim Start gekuerzt).
if sys.stdout is None or sys.stderr is None:
    try:
        _ausg = os.path.join(os.path.dirname(os.path.abspath(__file__)), "karteneditor_ausgabe.log")
        if os.path.exists(_ausg) and os.path.getsize(_ausg) > 1000000: os.remove(_ausg)
        _ausg_f = open(_ausg, "a", encoding="utf-8", buffering=1)
        if sys.stdout is None: sys.stdout = _ausg_f
        if sys.stderr is None: sys.stderr = _ausg_f
    except Exception: pass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HIER = os.path.dirname(os.path.abspath(__file__))
KARTEN = os.path.normpath(os.path.join(HIER, "..", "karten"))
SICHERUNG = os.path.join(KARTEN, "sicherung")   # 10.12.: JSON-Sicherungen des Editors
def _du_version():   # 18.12. (Nutzer): Version oben rechts im Editor (aus dem Modmanager daneben) - ein alter Editor-Prozess nach dem Update faellt so auf
    try:
        with open(os.path.join(HIER, "..", "modmanager", "dre_modmanager.py"), encoding="utf-8") as f:
            m = re.search(r'^MM_VERSION\s*=\s*"([^"]+)"', f.read(), re.M)
        return m.group(1) if m else "?"
    except OSError: return "?"
VERSION = _du_version()
START_STAND = os.path.getmtime(os.path.abspath(__file__))   # Stand der Editor-Datei beim Start dieses Prozesses
EINST = os.path.join(HIER, "einstellungen.json")
PORT = 8766
WELTEN = {"urw": "Urwald", "swf": "Metall", "kris": "Kristall", "lava": "Lava"}
ZONE_KURZ = {v: k for k, v in WELTEN.items()}
ARTEN = {"gng": "Gang", "gsg": "Gang (breit)", "hol": "Höhle", "caves": "Höhlensystem", "unq": "Besonderes",
         "start": "Startplatz", "sonst": "Sonstiges"}
_kat_cache = {}


def sprache_wahl(q=None):
    """B1 (10.12.): Sprache wie im Modmanager (modmanager/einstellungen.json "sprache"), ?l= in der Adresse geht vor; leer = Browser-Sprache."""
    if q in ("de", "en", "pl"): return q
    try: l = json.load(open(os.path.join(HIER, "..", "modmanager", "einstellungen.json"), encoding="utf-8")).get("sprache", "")
    except (OSError, ValueError): l = ""
    return l if l in ("de", "en", "pl") else ""


def sprachtabelle(l):
    """B1 (10.12.): Texttabelle de -> l aus karteneditor/sprache/<l>.json (ganze Texte + "__teile" fuer zusammengesetzte Meldungen)."""
    if l not in ("en", "pl"): return {}
    try: return json.load(open(os.path.join(HIER, "sprache", l + ".json"), encoding="utf-8"))
    except (OSError, ValueError): return {}


def einstellungen():
    try: return json.load(open(EINST, encoding="utf-8"))
    except Exception: return {"spielordner": ""}


def speichere_einstellungen(e):
    json.dump(e, open(EINST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def pmp_lesen(tdir, name):
    for p in (os.path.join(tdir, "pmp", name), os.path.join(tdir, name)):
        if os.path.exists(p):
            b = open(p, "rb").read()
            if len(b) < 8: return None
            w, h = struct.unpack("<II", b[:8])
            if not (0 < w <= 512 and 0 < h <= 512) or len(b) < 8 + w * h: return None
            # Zelltypen: 0 = gehört nicht zum Baustein, 2 = Fels/Rand, 4/0x84 = Hohlraum, sonst Sonderzelle
            z = "".join("0" if t == 0 else "1" if t == 2 else "2" if t in (4, 0x84) else "3" for t in b[8:8 + w * h])
            return w, h, z
    return None


def ent_lesen(tdir, form, w, h):
    """Anschlüsse eines Bausteins aus <form>.ent (Zeilen „map_entry 1 x y“, x/y in Achtel-Feldern, immer auf dem Rand; KARTE.md §.ent)
    -> [[x, y, Seite]] mit Seite L/R/O/U (links, rechts, oben, unten)."""
    for p in (os.path.join(tdir, "ent", form + ".ent"), os.path.join(tdir, form + ".ent")):
        if os.path.exists(p):
            out = []
            for x, y in re.findall(r"map_entry\s+\d+\s+(-?\d+)\s+(-?\d+)", open(p, "rb").read().decode("latin-1")):
                x, y = int(x), int(y)
                s = "L" if x == 0 else "R" if x == w * 8 else "O" if y == 0 else "U" if y == h * 8 else ""
                # Plan 1819 P9 (Nutzer 18.12.): Die .ent gespiegelter Formen (*_dres) ist rein rechnerisch gespiegelt (x -> 8w - x). Die
                # Lauflinie (pmp geh) liegt im Original in Zelle x/8 - 1, im Spiegel aber in Zelle x/8 (geprüft: 396 Original- und 456
                # Spiegel-Ausgänge oben/unten). Das Spiel gräbt das Zellpaar um die Lauflinie frei -> Ausgang oben/unten einer
                # gespiegelten Form 1 Feld weiter rechts zählen, sonst sitzt das Endstück 1 Feld zu weit links (Messung get_hmap 18.12.).
                if s in ("O", "U") and form.endswith("_dres") and 0 < x + 8 < w * 8: x += 8
                if s: out.append([x, y, s])
            return out
    return []


# P (Nutzer 07.12.): Offene Gangenden schliessen. Bausteine enden an ihren Anschluessen offen; ohne Nachbar (Fuellung „keine“) sieht
# man dort ein Loch ins Schwarze/den Himmel. Das Spiel hat dafuer 4×4-Endstuecke mit genau einem Anschluss (Formen gng_021 Anschluss
# rechts, gng_022 links, gng_023 oben, gng_024 unten; je Welt Varianten ohne Gegenstaende). Der Editor haengt sie an jeden Anschluss,
# an dem kein anderer Baustein anschliesst (gleicher Punkt), wenn Platz ist (Karte, andere Bausteine, Fels in Spiel-Lage).
ENDSTUECK = {"L": "021", "R": "022", "O": "024", "U": "023"}


def endstueck_name(welt, seite):
    f = ENDSTUECK[seite]
    return f"{welt}_gng_{f}_{'b' if (welt == 'urw' and f == '023') else 'a'}"   # urw_gng_023_a enthält einen Stein


def gangenden(spiel, k):
    """-> (neue Bausteine [{x, y, n, auto}], Hinweise). Nur sinnvoll bei Füllung „keine“ (der Generator schließt sonst selbst an)."""
    kat = {b["n"]: b for b in katalog(spiel)}
    welt = ZONE_KURZ.get(k.get("zone"), "urw")
    bl = [(b, kat.get(b["n"])) for b in k.get("bausteine", [])]
    punkte = {}
    for b, t in bl:
        for x, y, s in (t or {}).get("e", []): punkte[(b["x"] * 8 + x, b["y"] * 8 + y)] = punkte.get((b["x"] * 8 + x, b["y"] * 8 + y), 0) + 1
    rechtecke = [(b["x"], b["y"], t["w"], t["h"]) for b, t in bl if t]
    fels = []
    for r in k.get("mat") or []:
        if len(r) < 5 or int(r[0]) != 0: continue
        x, y, bb, hh = (int(v) for v in r[1:5])
        if k.get("fels_ausgleich"): fels.append((x, y, bb, hh))
        else: fels.append((x + 16, y + 16, bb + 1, hh + 1))          # Spiel-Lage ohne Ausgleich (siehe FELS_AUSGLEICH_KOMMENTAR)
    def ueber(a, c): return a[0] < c[0] + c[2] and c[0] < a[0] + a[2] and a[1] < c[1] + c[3] and c[1] < a[1] + a[3]
    neu, hinweise = [], []
    for b, t in bl:
        if not t: continue
        for x, y, s in t.get("e", []):
            if punkte.get((b["x"] * 8 + x, b["y"] * 8 + y), 0) > 1: continue          # hier schließt schon ein Baustein an
            cx, cy = b["x"] + x // 8, b["y"] + y // 8
            px, py = {"L": (b["x"] - 4, cy - 2), "R": (b["x"] + t["w"], cy - 2), "O": (cx - 2, b["y"] - 4), "U": (cx - 2, b["y"] + t["h"])}[s]
            n = endstueck_name(welt, s)
            wo = f"{b['n']} @{b['x']},{b['y']} Ausgang {dict(L='links', R='rechts', O='oben', U='unten')[s]}"
            if n not in kat: hinweise.append(f"{wo}: Endstück {n} fehlt im Spiel"); continue
            r = (px, py, 4, 4)
            if px < 0 or py < 0 or px + 4 > int(k["w"]) or py + 4 > int(k["h"]): hinweise.append(f"{wo}: offen (Kartenrand)"); continue
            if any(ueber(r, q) for q in rechtecke): hinweise.append(f"{wo}: offen (anderer Baustein im Weg)"); continue
            if any(ueber(r, q) for q in fels): hinweise.append(f"{wo}: offen (Fels im Weg)"); continue
            neu.append({"x": px, "y": py, "n": n, "auto": True}); rechtecke.append(r)
    return neu, hinweise


START_INHALT = ("Schatztonne", "Feuerstelle", "Grillpilz", "Grillhamster", "Pilz", "Pilzstamm", "Hamster", "Raupe", "Stein", "Grenzstein", "Kampfpuppe", "Trainingspuppe")   # 10.12.: Ausstattung je Startvorlage


# ---- 12.12. (Plan 1312 E2/E3): Objekte eines Bausteins (Baustein-Lupe) ----------------------------------------------------------------
# Jede Baustein-Tcl (Templates/tcl/<name>.tcl, zerlegte: split_template -> Templates/tcl/split/splt_*_tXY.tcl mit Versatz x y) ist eine
# Folge gleich gebauter Bloecke "sel /obj; set objhandle [new Klasse "" "[expr {X + $xoffset}] [expr {Y + $yoffset}] Z" "RX RY RZ"];
# set_owner; set_physic; set_autolight; set_boxed; ?call_method $objhandle Editor_Set_Info {...}?" (alle 33 908 Bloecke der Steam-Fassung
# so lesbar, eigene Pruefung 12.12.). "loading_objdetail high|medium|low" davor legt die Detailstufe der folgenden Objekte fest.
_obj_cache = {}
OBJ_NEU = re.compile(r'set objhandle \[new (\S+) "" "\[expr \{?(-?[\d.e+-]+) \+ \$xoffset\}?\] \[expr \{?(-?[\d.e+-]+) \+ \$yoffset\}?\] (-?[\d.e+-]+)" "([^"]*)"\]')


# 13.12. (Plan 1313 P5, Nutzer): „Kampagnen-Objekte entfernen“ - Story-Auslöser (Klassen aus Scripts/classes/story/Trigger_*.tcl heißen
# alle Trigger_*) und Story-Marker der Sequenzen (Info_Pos_*, Info_Alarm_*, Riesenelfe/Fenris/Drache/Lore-Wegpunkte, Info_Fog_Aufdecker).
# NICHT: Info_Coll_* (Kollisionsflächen, z. B. tourn_2100.tcl set_collision), Info_Fog_* (Nebel-Optik), Story-Gegenstände wie Ringe/Tore.
KAMPAGNE_RE = re.compile(r"^(Trigger_\w+|Info_Pos_\w+|Info_Alarm_\w+|Info_Riesenelfe_\w+|Info_Fenris|Info_Drache_\w+|Info_Lore_\w+|Info_Fog_Aufdecker)$")


def obj_art(k):
    return "deko" if k.startswith("Dummy_") else "licht" if "LightSrc" in k else "info" if k.startswith("Info_") else "start" if k == "GnomeStartPoint" else "spiel"


def baustein_objekte(spiel, name):
    if not re.fullmatch(r"[A-Za-z0-9_\-]+", name or ""): return {"ok": False, "fehler": "ungültiger Name"}
    if (spiel, name) in _obj_cache: return _obj_cache[(spiel, name)]
    tdir = os.path.join(spiel, "data", "Templates", "tcl")
    try: t = open(os.path.join(tdir, name + ".tcl"), "rb").read().decode("latin-1")
    except OSError: return {"ok": False, "fehler": "Baustein nicht gefunden"}
    teile = []
    m = re.search(r"split_template\s+\S+\s+\S+\s+\d+\s+\d+\s*\{(.*)\}", t, re.S)
    if m:
        for f, x, y in re.findall(r"\{\s*(\S+\.tcl)\s+\S+\s+(\d+)\s+(\d+)\s*\}", m.group(1)):
            if not re.fullmatch(r"[A-Za-z0-9_\-]+\.tcl", f): continue
            try: teile.append((open(os.path.join(tdir, "split", f), "rb").read().decode("latin-1"), int(x), int(y)))
            except OSError: pass
    else: teile = [(t, 0, 0)]
    out = []
    for txt, ox, oy in teile:
        # 12.12. (Spieltest test_bs): Teil-Dateien ziehen ihren Versatz selbst wieder ab ("set xoffset [expr {$xoffset - 16}]") -
        # ihre Koordinaten gelten also ab der Ecke des ganzen Bausteins. Nur ein nicht abgezogener Rest zählt dazu.
        mx = re.search(r"set xoffset \[expr \{\$xoffset - (\d+)\}\]", txt); my = re.search(r"set yoffset \[expr \{\$yoffset - (\d+)\}\]", txt)
        ox -= int(mx.group(1)) if mx else 0; oy -= int(my.group(1)) if my else 0
        detail = "high"
        for blk in re.split(r"\bsel /obj\b", txt):
            mo = OBJ_NEU.search(blk)
            if mo:
                o = {"k": mo.group(1), "x": round(float(mo.group(2)) + ox, 3), "y": round(float(mo.group(3)) + oy, 3), "z": round(float(mo.group(4)), 2),
                     "r": mo.group(5), "d": detail, "a": obj_art(mo.group(1))}
                if KAMPAGNE_RE.match(mo.group(1)): o["c"] = 1
                mb = re.search(r"set_owner \$objhandle (-?\d+)", blk); o["b"] = int(mb.group(1)) if mb else -1
                mp = re.search(r"set_physic \$objhandle (\w+)", blk); o["p"] = bool(mp and mp.group(1) == "true")
                mi = re.search(r"Editor_Set_Info\s+(\{.*\})\s*$", blk.split("set_boxed", 1)[-1].strip(), re.M)
                if mi: o["i"] = mi.group(1)
                out.append(o)
            for d in re.findall(r"loading_objdetail\s+(\w+)", blk): detail = d
    r = {"ok": True, "n": name, "objekte": out}
    _obj_cache[(spiel, name)] = r
    return r


_fi_cache = {}
FASS_KL = ("Schatztonne", "Schatzkiste")
def fass_inhalte(spiel):
    """18.12. (Plan 1819 P10): Gegenstaende, die in Original-Bausteinen in Faessern/Kisten liegen (wie takeitems.tcl init_take: Kasten
    +-0,32/+-0,32/+-0,64 um das Fass, ohne Pilz und Schatz*) - Auswahl fuer "Inhalt setzen" in der Lupe, nach Haeufigkeit."""
    if spiel in _fi_cache: return _fi_cache[spiel]
    import collections
    tdir = os.path.join(spiel, "data", "Templates", "tcl"); c = collections.Counter()
    try: dateien = os.listdir(tdir)
    except OSError: dateien = []
    for f in dateien:
        if not f.endswith(".tcl") or f.startswith("splt_") or "_dres" in f: continue
        ob = baustein_objekte(spiel, f[:-4]).get("objekte") or []
        for t in ob:
            if t["k"] not in FASS_KL: continue
            for o in ob:
                if o is t or o["a"] != "spiel" or o["k"] in FASS_KL or o["k"] == "Pilz": continue
                if abs(o["x"] - t["x"]) <= .32 and abs(o["y"] - t["y"]) <= .32 and abs(o["z"] - t["z"]) <= .64: c[o["k"]] += 1
    weg = re.compile(r"Trigger_|Bild\d|Feuerstelle$|Farm$|Spinne$|Wuker$")
    r = {"ok": True, "klassen": [{"k": k, "n": n} for k, n in c.most_common() if not weg.match(k)]}
    _fi_cache[spiel] = r
    return r


_kl_cache = {}
def bs_klassen(spiel, welt):
    """12.12. (E3): Objektklassen, die in Bausteinen dieser Welt vorkommen (zum Hinzufügen in der Lupe): Anzahl, übliche Höhe z,
    Physik, ein Beispiel-Info. Reihenfolge: Spielobjekte, dann Deko/Licht, je nach Häufigkeit."""
    if (spiel, welt) in _kl_cache: return _kl_cache[(spiel, welt)]
    st = {}
    for b in katalog(spiel):
        if b["welt"] not in (welt, "allg"): continue
        for o in baustein_objekte(spiel, b["n"]).get("objekte", []):
            if o["a"] == "info": continue
            e = st.setdefault(o["k"], {"k": o["k"], "a": o["a"], "n": 0, "z": [], "p": 0, "i": ""})
            e["n"] += 1; e["z"].append(o["z"]); e["p"] += 1 if o.get("p") else 0
            if not e["i"] and o.get("i") and re.fullmatch(r"\{(\{[A-Za-z_]+ -?[\d.]+\}\s*)+\}", o["i"]): e["i"] = o["i"]
    out = []
    for e in st.values():
        z = sorted(e["z"]); e["z"] = z[len(z) // 2]; e["p"] = e["p"] * 2 >= e["n"]; out.append(e)
    rang = {"spiel": 0, "start": 0, "licht": 1, "deko": 2}
    out.sort(key=lambda e: (rang.get(e["a"], 3), -e["n"], e["k"]))
    r = {"ok": True, "klassen": out}
    _kl_cache[(spiel, welt)] = r
    return r


def _tcl_liste(t):
    """Kleiner Tcl-Listen-Leser (nur Wörter und {…}-Gruppen, wie der Editor sie schreibt)."""
    out, i, n = [], 0, len(t)
    while i < n:
        while i < n and t[i].isspace(): i += 1
        if i >= n: break
        if t[i] == "{":
            tiefe, j = 1, i + 1
            while j < n and tiefe:
                tiefe += 1 if t[j] == "{" else -1 if t[j] == "}" else 0; j += 1
            out.append(t[i + 1:j - 1]); i = j
        else:
            j = i
            while j < n and not t[j].isspace(): j += 1
            out.append(t[i:j]); i = j
    return out


BS_WORT = re.compile(r"[A-Za-z0-9_]+")
def bs_aend_zeilen(k):
    """Bausteine mit Änderungen (b["aend"]) -> Zeilen für set dre_bs_aend (Mod baustein_aend v1). Nur geprüfte Werte."""
    def zahl(v):
        v = float(v)
        if v != v or abs(v) > 100000: raise ValueError
        return f"{v:g}"
    def info(d):
        if not isinstance(d, dict) or not d: return ""
        teile = []
        for a, w in d.items():
            if BS_WORT.fullmatch(str(a)) and re.fullmatch(r"-?[\d.]+|[A-Za-z_]+", str(w)): teile.append("{" + str(a) + " " + str(w) + "}")
        return "{" + " ".join(teile) + "}" if teile else ""
    out = []
    for b in k.get("bausteine", []):
        for a in b.get("aend") or []:
            try:
                if not (BS_WORT.fullmatch(b["n"]) and BS_WORT.fullmatch(str(a.get("k", "")))): continue
                kopf = f"{b['n']} {int(b['x'])} {int(b['y'])} {a['a']} {a['k']} {zahl(a['x'])} {zahl(a['y'])}"
                wdh = max(1, min(int(a.get("n") or 1), 50))   # 18.12. (P10): gleiche Objekte an derselben Stelle (3 Grillhamster im Fass) - je eine Zeile
                if a["a"] == "del": out += ["{" + kopf + "}"] * wdh
                elif a["a"] == "mov": out += ["{" + kopf + " {" + zahl(a["nx"]) + " " + zahl(a["ny"]) + "}}"] * wdh
                elif a["a"] == "info":
                    v = info(a.get("v"))
                    if v: out.append("{" + kopf + " " + v + "}")
                elif a["a"] == "neu":
                    r = " ".join(zahl(x) for x in (a.get("r") or [0, 0, 0])[:3])
                    out.append("{" + kopf + " {" + zahl(a.get("z", 10)) + " {" + r + "} " + str(int(a.get("b", -1))) + " " + ("true" if a.get("p") else "false") + " " + (info(a.get("v")) or "{}") + "}}")
            except (KeyError, ValueError, TypeError): continue
    return out


# 13.12. (Plan 1313 P5, Nutzer): eigene Bausteine = Grundbaustein + Änderungsliste (wie „nur für diese Karte“). Beim Setzen schreibt der
# Editor Grundbaustein + Änderungen in die Kartendatei (set dre_bs_aend, Mod baustein_aend) - keine neuen Spieldateien, die Karte bleibt
# vollständig (Export/Import, Mitspieler), das Kampagnen-Original wird nie verändert. Ablage: karten/eigene_bausteine.json.
EIGENE = os.path.join(KARTEN, "eigene_bausteine.json")
def eigene_lesen():
    try: d = json.load(open(EIGENE, encoding="utf-8"))
    except (OSError, ValueError): return []
    return [e for e in d if isinstance(e, dict) and BS_WORT.fullmatch(str(e.get("basis", "")))] if isinstance(d, list) else []

def eigene_speichern(spiel, name, basis, aend):
    name = re.sub(r"\s+", " ", str(name or "")).strip()
    if not re.fullmatch(r"[A-Za-z0-9ÄÖÜäöüß _\-]{1,40}", name): return {"ok": False, "fehler": "Name: 1–40 Zeichen, nur Buchstaben, Ziffern, Leerzeichen, - und _"}
    if not any(b["n"] == basis for b in katalog(spiel)): return {"ok": False, "fehler": "Grundbaustein unbekannt"}
    zeilen = bs_aend_zeilen({"bausteine": [{"n": basis, "x": 0, "y": 0, "aend": aend}]})   # nur geprüfte Änderungen übernehmen
    sauber = []
    k = {"bausteine": [{"n": basis, "x": 0, "y": 0}]}
    bs_aend_lesen("set dre_bs_aend {\n" + "\n".join("\t" + z for z in zeilen) + "\n}", k)
    sauber = k["bausteine"][0].get("aend", [])
    l = [e for e in eigene_lesen() if e.get("name") != name]
    l.append({"name": name, "basis": basis, "aend": sauber})
    os.makedirs(KARTEN, exist_ok=True)
    tmp = EIGENE + ".neu"; json.dump(l, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, EIGENE)
    return {"ok": True, "eigene": l, "n": len(sauber)}

def eigene_loeschen(name):
    l = [e for e in eigene_lesen() if e.get("name") != name]
    os.makedirs(KARTEN, exist_ok=True)
    tmp = EIGENE + ".neu"; json.dump(l, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, EIGENE)
    return {"ok": True, "eigene": l}


def bs_aend_lesen(t, k):
    """Gegenstück zu bs_aend_zeilen: set dre_bs_aend {…} aus der Kartendatei an die Bausteine hängen."""
    m = re.search(r"set dre_bs_aend\s*\{(.*?)\n\}", t, re.S)
    if not m: return
    def info(v):
        d = {}
        for p in _tcl_liste(v):
            w = _tcl_liste(p)
            if len(w) == 2: d[w[0]] = w[1]
        return d
    for e in _tcl_liste(m.group(1)):
        w = _tcl_liste(e)
        if len(w) < 7: continue
        try:
            a = {"a": w[3], "k": w[4], "x": float(w[5]), "y": float(w[6])}
            if a["a"] == "mov": a["nx"], a["ny"] = (float(v) for v in _tcl_liste(w[7]))
            elif a["a"] == "info": a["v"] = info(w[7])
            elif a["a"] == "neu":
                z, r, bb, ph, v = _tcl_liste(w[7])
                a.update(z=float(z), r=[float(x) for x in _tcl_liste(r)], b=int(bb), p=ph == "true", v=info(v))
            elif a["a"] != "del": continue
        except (ValueError, IndexError): continue
        for b in k["bausteine"]:
            if b["n"] == w[0] and b["x"] == int(w[1]) and b["y"] == int(w[2]):
                l = b.setdefault("aend", [])
                if a["a"] in ("del", "mov"):   # 18.12. (P10): gleiche Zeilen zaehlen (n), wie bs_aend_zeilen sie schreibt
                    d = next((e for e in l if e["a"] == a["a"] and e["k"] == a["k"] and e["x"] == a["x"] and e["y"] == a["y"] and e.get("nx") == a.get("nx") and e.get("ny") == a.get("ny")), None)
                    if d: d["n"] = int(d.get("n") or 1) + 1; break
                l.append(a); break


def katalog(spiel):
    if spiel in _kat_cache: return _kat_cache[spiel]
    tdir = os.path.join(spiel, "data", "Templates")
    out = []
    for f in sorted(os.listdir(os.path.join(tdir, "tcl"))):
        if not f.endswith(".tcl") or f.startswith("splt_"): continue
        name = f[:-4]
        try: t = open(os.path.join(tdir, "tcl", f), "rb").read(3000).decode("latin-1")
        except OSError: continue
        m = re.search(r"split_template\s+\S+\s+(\S+\.pmp)\s+(\d+)\s+(\d+)", t)
        m2 = None if m else re.search(r"map_template\s+(?:\S*/)?(\S+\.pmp)", t)
        if not (m or m2): continue
        p = pmp_lesen(tdir, (m or m2).group(1))
        if not p: continue
        w, h, z = p
        e = ent_lesen(tdir, (m or m2).group(1)[:-4], *p[:2])
        if m: w, h = int(m.group(2)), int(m.group(3))
        teile = name.split("_")
        spieler = -1
        if teile[0] == "multi" and len(teile) > 2 and teile[2] == "start":
            welt, art = teile[1], "start"
            if teile[-1].isdigit(): spieler = int(teile[-1])
        else:
            welt = teile[0] if teile[0] in WELTEN else ("allg" if len(teile) < 2 else teile[0])
            art = teile[1] if len(teile) > 1 and teile[1] in ARTEN else "sonst"
            if welt == "unq" or (len(teile) > 1 and teile[1] == "unq"): art = "unq"
            if len(teile) > 1 and teile[1] in WELTEN: welt = teile[1]
        if welt not in WELTEN: welt = "allg"
        form = name.rsplit("_", 1)[0] if art == "start" and spieler >= 0 else name   # Startplatz-Form ohne Spielernummer
        feuer = True; inhalt = {}
        if art == "start":   # Original: multi_urw_start_011_a_0 und _012_a_1 haben keine Feuerstelle (Mod mp_karten ergänzt sie)
            texte = [open(os.path.join(tdir, "tcl", f), "rb").read()]   # ungeteilte Bausteine
            sd = os.path.join(tdir, "tcl", "split")
            for sf in (os.listdir(sd) if os.path.isdir(sd) else []):
                if sf.startswith("splt_" + name + "_t"):
                    try: texte.append(open(os.path.join(sd, sf), "rb").read())
                    except OSError: pass
            feuer = any(b"new Feuerstelle" in t for t in texte)
            # 10.12. (W2613): Ausstattung der Startvorlage zählen - urw_start_010_a hat 3 Schatztonnen, _b keine (Fairness-Prüfung)
            for k in START_INHALT:
                n = sum(len(re.findall(rb"\[new " + k.encode() + rb"\s", t)) for t in texte)
                if n: inhalt[k] = n
        out.append({"n": name, "w": w, "h": h, "z": z if len(z) == w * h else "", "welt": welt, "art": art, "sp": spieler, "form": form, "feuer": feuer, "e": e, "inhalt": inhalt})
    _kat_cache[spiel] = out
    return out


def karte_lesen(pfad):
    t = open(pfad, "rb").read().decode("latin-1")
    k = {"datei": os.path.basename(pfad), "titel": "", "spieler": 2, "w": 256, "h": 256, "zone": "Urwald",
         "dichte": 0.31, "bausteine": [], "mat": []}
    m = re.match(r"//\s*(\d)P_(\S+)", t)
    if m: k["spieler"], k["titel"] = int(m.group(1)), m.group(2).replace("_", " ")
    m = re.search(r'set map_size\s+"(\d+)\s+(\d+)"', t)
    if m: k["w"], k["h"] = int(m.group(1)), int(m.group(2))
    m = re.search(r'set Zone\s+"?(\w+)"?', t)
    if m: k["zone"] = m.group(1)
    m = re.search(r"set TempRatio\s+([\d.]+)", t)
    if m: k["dichte"] = float(m.group(1))
    mb = re.search(r"set dre_bs_aend\s*\{(.*?)\n\}", t, re.S)           # 12.12.: Baustein-Änderungen (vor dem Baustein-Suchen entfernen)
    t_bs = t
    if mb: t = t[:mb.start()] + t[mb.end():]
    mo = re.search(r"set dre_objekte\s*\{(.*?)\n\s*\}", t, re.S)          # Objekte (Mod mp_karten)
    k["objekte"] = []
    if mo:
        for z in re.findall(r"\{([^{}]*)\}", mo.group(1)):
            w = z.split()
            if len(w) >= 4:
                try: k["objekte"].append({"k": w[0], "x": float(w[1]), "y": float(w[2]), "b": int(w[3]), "i": w[4] if len(w) > 4 else ""})
                except ValueError: pass
    m = re.search(r"set dre_hoehlen\s+([\d.]+)", t)       # Höhlenanteil des Generators (Mod mp_karten)
    k["hoehlen"] = float(m.group(1)) if m else 0
    m = re.search(r"\nset dre_schonzone\s+(-?\d+)", t)   # 18.12. (Plan 1819 P14): Schonzone der Karte (Mod DreSchonzone 5), -1 = wie in D.U.
    k["schonzone"] = int(m.group(1)) if m else -1
    mm = re.search(r"\{mat((?:\s*\{[^{}]*\})*)\s*\}", t)
    if mm: k["mat"] = [[int(v) for v in r.split()] for r in re.findall(r"\{([^{}]*)\}", mm.group(1))]
    t_ohne = t[:mm.start()] + t[mm.end():] if mm else t
    # 04.12. (pt_wall v1): Friedenswand  set dre_ptwall {MINUTEN {{x y b h} ...}} - die Rechtecke stehen auch in {mat ...}
    mp = re.search(r"set dre_ptwall\s*\{\s*([\d.]+)\s*\{((?:\s*\{[^{}]*\})*)\s*\}\s*\}", t_ohne)
    if mp:
        try:
            k["ptwall"] = {"min": float(mp.group(1)), "r": [[int(v) for v in r.split()] for r in re.findall(r"\{([^{}]*)\}", mp.group(2))]}
            if k["ptwall"]["min"] == int(k["ptwall"]["min"]): k["ptwall"]["min"] = int(k["ptwall"]["min"])
        except ValueError: pass
        t_ohne = t_ohne[:mp.start()] + t_ohne[mp.end():]
    # Option „Fels-Versatz ausgleichen“: Datei enthält umgerechnete Werte -> zurück in die Editor-Lage (+16, +1)
    k["fels_ausgleich"] = FELS_AUSGLEICH_KOMMENTAR in t
    if k["fels_ausgleich"]:
        k["mat"] = [[r[0]] + fels_aus_datei(*r[1:5]) + r[5:] if len(r) >= 5 else r for r in k["mat"]]
        if k.get("ptwall"): k["ptwall"]["r"] = [fels_aus_datei(*r[:4]) if len(r) == 4 else r for r in k["ptwall"]["r"]]
    for x, y, n, sp in re.findall(r"\{\s*(\d+)\s+(\d+)\s+([A-Za-z0-9_]+)(?:\s+(\d))?\s*\}", t_ohne):
        b = {"x": int(x), "y": int(y), "n": n}
        if sp != "": b["sp"] = int(sp)          # gewählter Spieler eines Startplatzes (4. Wert, Mod mp_karten)
        k["bausteine"].append(b)
    bs_aend_lesen(t_bs, k)
    return k


# Option „Fels-Versatz ausgleichen“ (04.12., Vorgabe aus; Kartenfeld k["fels_ausgleich"]):
# Das Spiel zeichnet {typ x y b h} aus {mat …} mit sm_draw_stone -matlist 16 16 -> CStoryMgr::FelsZeichnen 0x5fc9d0 über die Zellen
# x+16 … x+b+16 (b+1 Zellen), gekappt auf 0 … Größe−2 (quellbaum/CTclGlobalMethods.c:66514, CStoryMgr.c:3160 ff.; Tcl_GetIntFromObj,
# also auch negative Werte; Kappung unten auf den Kartenrahmen). Mit der Option schreibt der Editor {typ x−16 y−16 b−1 h−1}, dann
# liegen im Spiel genau die gezeichneten Zellen x … x+b−1 Fels. Der Mod pt_wall rechnet seine Zellen mit derselben Formel
# (testmods/pt_wall_v1/dre_ptwall.tcl, proc dre_ptw_engine_rechteck: x0 = x+16, x1 = min(W, x+b+18) − 2) und erkennt die
# Friedenswand-Rechtecke in mat per exaktem Vergleich {x y b h} (dre_ptw_vor_fels, lsearch -exact) -> dre_ptwall wird genauso
# umgerechnet, dann passen beide weiter zusammen und die gemessenen Wand-Zellen sind die gezeichneten.
FELS_AUSGLEICH_KOMMENTAR = ";# Fels-Versatz ausgeglichen (Editor-Option)"


def fels_in_datei(x, y, b, h):
    """Editor-Lage -> Dateiwerte bei „Fels-Versatz ausgleichen“; None, wenn b oder h ≤ 1 (0 Felder breit im Spiel nicht darstellbar)."""
    if b <= 1 or h <= 1: return None
    return [x - 16, y - 16, b - 1, h - 1]


def fels_aus_datei(x, y, b, h):
    return [x + 16, y + 16, b + 1, h + 1]


def rahmen(w, h):
    """Felsrahmen (Material 0, 8 dick) von 4 bis Größe-4 wie in den Original-Karten."""
    return [[0, 4, 4, w - 8, 8], [0, 4, h - 12, w - 8, 8], [0, 4, 12, 8, h - 24], [0, w - 12, 12, 8, h - 24]]


def slug(t):
    t = t.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")[:40] or "karte"


def ptwall_pruefen(k):
    """04.12. (pt_wall v1): Friedenswand der Editor-Karte bereinigen -> {"min": Minuten, "r": [[x, y, b, h], ...]} oder None (keine)."""
    p = k.get("ptwall") or {}
    r = []
    for x in p.get("r") or []:
        try: v = [int(x[0]), int(x[1]), int(x[2]), int(x[3])]
        except (TypeError, ValueError, IndexError): continue
        if v[2] > 0 and v[3] > 0 and v not in r: r.append(v)
    if not r: return None
    try: m = float(p.get("min", 60))
    except (TypeError, ValueError): m = 60.0
    if not (0 < m <= 1440): raise ValueError("Friedenszeit muss zwischen 1 und 1440 Minuten liegen")
    return {"min": int(m) if m == int(m) else m, "r": r}


def karte_sicher(k):
    """17.12. (Sicherheits-Review 2): Zone und Bausteinnamen landen in Tcl (Kartendatei, Befehlskanal) - nur Wortzeichen zulassen."""
    if not re.fullmatch(r"\w+", str(k.get("zone", ""))): raise ValueError("ungültige Zone")
    for b in k.get("bausteine") or []:
        if not BS_WORT.fullmatch(str(b.get("n", ""))): raise ValueError("ungültiger Bausteinname")


def ausgaenge_neben_raster(spiel, k):
    """19.12. (Plan 2019 P6): Ausgänge 1 Feld neben dem Grabraster (gleiche Regel wie ausgLage() im Browser): Rand = Lage + .ent/8 muss ≡ 2 mod 4
    sein (belegt an allen 14 Original-Mehrspielerkarten, 790 + 2334 Ausgänge; im Spiel gemessen 19.12.). -> Liste von Hinweisen."""
    kat = {b["n"]: b for b in katalog(spiel)}
    out = []
    for b in k.get("bausteine", []):
        t = kat.get(b["n"])
        if not t: continue
        n = sum(1 for x, y, s in t.get("e", []) if not (x % 8 or y % 8) and ((int(b["x"]) + x // 8) if s in "OU" else (int(b["y"]) + y // 8)) % 4 != 2)
        if n: out.append(f"{b['n']} @{b['x']},{b['y']}: {n} Ausgang/Ausgänge neben dem Grabraster – Knopf „Ausrichten“ (Raster)")
    return out


def enden_entfernen(spiel, k):
    """19.12. (Plan 2019 P6): Die Endstücke, die karte_schreiben an freie Ausgänge hängt, stehen in der Kartendatei als normale Bausteine.
    Öffnet man die Karte wieder und verschiebt einen Baustein, blieben seine alten Endstücke an der alten Stelle stehen (Nutzer 19.12.: Startbasis
    von Hand verschoben, Ausgänge trafen das Grabraster trotzdem nicht). Darum beim Öffnen weglassen, was gangenden() beim Speichern genau so neu
    setzt: Endstück-Form der Kartenwelt, genau an der Stelle, die gangenden() für den Ausgang eines anderen Bausteins wählen würde, und nur dieser
    Ausgang hängt daran. Nur bei Füllung „keine“ (sonst schließt der Generator). -> Anzahl entfernter Endstücke."""
    if float(k.get("dichte") or 0) > 0 or k.get("enden", True) is False: return 0
    kat = {b["n"]: b for b in katalog(spiel)}
    welt = ZONE_KURZ.get(k.get("zone"), "urw")
    namen = {endstueck_name(welt, s): s for s in "LROU"}
    bs = k.get("bausteine", [])
    punkte = {}
    for i, b in enumerate(bs):
        for x, y, s in (kat.get(b["n"]) or {}).get("e", []): punkte.setdefault((b["x"] * 8 + x, b["y"] * 8 + y), []).append(i)
    weg = set()
    for i, b in enumerate(bs):
        if b["n"] not in namen: continue
        for x, y, s in (kat.get(b["n"]) or {}).get("e", []):
            l = [j for j in punkte.get((b["x"] * 8 + x, b["y"] * 8 + y), []) if j != i]
            if len(l) != 1 or bs[l[0]]["n"] in namen: continue
            a = bs[l[0]]; ta = kat.get(a["n"])
            for ax, ay, s2 in ta.get("e", []):
                if (a["x"] * 8 + ax, a["y"] * 8 + ay) != (b["x"] * 8 + x, b["y"] * 8 + y) or endstueck_name(welt, s2) != b["n"]: continue
                cx, cy = a["x"] + ax // 8, a["y"] + ay // 8
                soll = {"L": (a["x"] - 4, cy - 2), "R": (a["x"] + ta["w"], cy - 2), "O": (cx - 2, a["y"] - 4), "U": (cx - 2, a["y"] + ta["h"])}[s2]
                if soll == (b["x"], b["y"]): weg.add(i)
    k["bausteine"] = [b for i, b in enumerate(bs) if i not in weg]
    return len(weg)


def karte_schreiben(spiel, k, warnungen=None):
    karte_sicher(k)
    """Schreibt die Karte ins Spiel (+ JSON-Sicherung in KARTEN, immer Editor-Lage). warnungen: Liste, bekommt Hinweise angehängt."""
    if warnungen is None: warnungen = []
    if float(k.get("dichte") or 0) > 0 and max(int(k.get("w", 0) or 0), int(k.get("h", 0) or 0)) > 384:   # 14.12. (Nutzer): Füllung nur bis 384 (Objekt-Grenze 8192)
        k["dichte"] = 0
        warnungen.append("Füllung auf „keine“ gestellt: Über 384 Feldern bringt der Kartengenerator mehr Objekte, als die Engine fassen kann (8192).")
    s = slug(k["titel"])
    titel = re.sub(r"\s+", "_", k["titel"].strip()) or s
    ausgleich = bool(k.get("fels_ausgleich"))
    k["fels_ausgleich"] = ausgleich
    zeilen = [f"// {int(k['spieler'])}P_{titel}", "", ";# Erstellt mit dem Diggles-RE-Karteneditor (eigene Karte)", ""]
    if ausgleich:
        zeilen += [FELS_AUSGLEICH_KOMMENTAR,
                   ";# mat und dre_ptwall: Editor-Lage {x y b h} steht hier als {x-16 y-16 b-1 h-1} - das Spiel zeichnet x+16 .. x+b+16,",
                   ";# also liegt der Fels genau wie im Editor gezeichnet. Der Editor rechnet beim Oeffnen zurueck.", ""]
    zeilen += [f'set map_size "{int(k["w"])} {int(k["h"])}"', "", f'set Zone "{k["zone"]}"', "",
              "adaptive_sound primary cave", "adaptive_sound changetheme cave", "",
              f"set TempRatio {float(k['dichte']):g}", "", "set temp_list {"]
    enden = []
    if float(k.get("dichte") or 0) == 0 and k.get("enden", True) is not False:   # P (07.12.): offene Gangenden schließen
        enden, eh = gangenden(spiel, k)
        if enden: warnungen.append(f"{len(enden)} offene Gangende(n) mit Endstücken geschlossen")
        warnungen.extend(eh)
    warnungen.extend(ausgaenge_neben_raster(spiel, k))   # 19.12. (Plan 2019 P6): speichert trotzdem
    for b in k["bausteine"] + enden:
        sp = f"\t{int(b['sp'])}" if b.get("sp") is not None and "_start_" in b["n"] else ""
        zeilen.append(f"\t\t\t\t{{{int(b['x'])}\t{int(b['y'])}\t{b['n']}{sp}}}")
    pt = ptwall_pruefen(k)
    if pt:   # 04.12. (pt_wall v1): jedes Friedenswand-Rechteck steht auch als Fels in mat (Fels zum Start, auch ohne Mod)
        k["mat"] = list(k.get("mat") or [])
        for r in pt["r"]:
            if not any(int(m[0]) == 0 and [int(v) for v in m[1:5]] == r for m in k["mat"]): k["mat"].append([0] + r)
    mat_datei = [[int(v) for v in r] for r in (k.get("mat") or [])]
    pt_datei = [list(r) for r in pt["r"]] if pt else []
    if ausgleich:   # Editor-Lage -> Dateiwerte (k selbst bleibt in Editor-Lage, auch in der JSON-Sicherung)
        neu = []
        for r in mat_datei:
            if len(r) < 5: continue
            d = fels_in_datei(*r[1:5])
            if d is None:
                warnungen.append(f"Fels @{r[1]},{r[2]} ({r[3]}x{r[4]}): nur 1 Feld breit/hoch – mit „Fels-Versatz ausgleichen“ nicht darstellbar, weggelassen")
                continue
            neu.append([r[0]] + d + r[5:])
        mat_datei = neu
        pt_datei = [d for d in (fels_in_datei(*r) for r in pt_datei) if d is not None]
        if pt and not pt_datei: warnungen.append("Friedenswand: kein Rechteck übrig (alle zu schmal) – keine dre_ptwall-Zeile")
    if mat_datei:
        zeilen.append("\t\t\t\t{mat " + " ".join("{" + " ".join(str(v) for v in r) + "}" for r in mat_datei) + " }")
    zeilen.append("\t\t\t\t}")
    if pt_datei:
        zeilen += ["", ";# Friedenswand (Mod pt_wall): Minuten Spielzeit, dann werden diese Fels-Rechtecke (stehen auch oben in mat) grabbare Erde.",
                   (";# Werte wie in mat umgerechnet (Fels-Versatz ausgeglichen, siehe oben)." if ausgleich else ";# Lage wie im Editor {x y b h}.")
                   + " Ohne den Mod bleibt die Wand fester Fels.",
                   f"set dre_ptwall {{{pt['min']:g} {{" + " ".join("{" + " ".join(str(v) for v in r) + "}" for r in pt_datei) + "}}"]
    if k.get("objekte"):
        zeilen += ["", ";# Objekte (Mod mp_karten erzeugt sie beim Host und setzt sie auf den Boden): {Klasse x y Besitzer ?Inhalt?}", "set dre_objekte {"]
        for o in k["objekte"]:
            if not re.fullmatch(r"[A-Za-z0-9_]+", str(o.get("k", ""))): continue
            inh = str(o.get("i") or "")
            inh = (" " + inh) if re.fullmatch(r"[A-Za-z0-9_]+", inh) else ""
            zeilen.append(f"\t{{{o['k']} {float(o['x']):g} {float(o['y']):g} {int(o.get('b', -1))}{inh}}}")
        zeilen.append("}")
    if float(k.get("dichte") or 0) > 0:   # 13.12.: LevelGen::AddPreset (0x58a510) nimmt feste Bausteine nur mit Lage durch 4 teilbar - sonst still weg
        na = sum(1 for b in k["bausteine"] if int(b["x"]) % 4 or int(b["y"]) % 4)
        if na: warnungen.append(f"{na} Baustein(e) nicht auf dem 4er-Gitter (z. B. gespiegelte) – bei Füllung über 0 plant der Kartengenerator sie versetzt ein und rückt sie danach an ihre Stelle; an ihren Ausgängen kann ein Feld Erde zu graben bleiben (Mod spiegel_fuellung)")
    nd = sum(1 for b in k["bausteine"] if "_dres" in b["n"])
    if nd:   # 13.12. (Plan 1313 P4): echt gespiegelte Bausteine
        warnungen.append(f"{nd} gespiegelte(r) Baustein(e) – braucht die Mod formen_gespiegelt_v3 beim Host und bei allen Mitspielern")
    bsa = bs_aend_zeilen(k)
    if bsa:   # 12.12. (Plan 1312 E3): Objekte in Bausteinen geändert (Baustein-Lupe)
        zeilen += ["", ";# Baustein-Aenderungen (Mod baustein_aend): {baustein x y aktion klasse ox oy ?wert?} - ox/oy = Lage im Baustein;",
                   ";# del = loeschen, mov = verschieben nach {ox oy}, info = Editor_Set_Info, neu = zusaetzlich {z drehung besitzer physik info}",
                   "set dre_bs_aend {"] + ["\t" + e for e in bsa] + ["}"]
        warnungen.append(f"{len(bsa)} Änderung(en) an Baustein-Objekten – braucht die Mod baustein_aend beim Host und bei allen Mitspielern")
    if float(k.get("hoehlen") or 0) > 0:
        zeilen += ["", ";# Höhlenanteil des Kartengenerators (Mod mp_karten; Kampagne: Urwald 0.287)", f"set dre_hoehlen {float(k['hoehlen']):g}"]
    try: sz = int(k.get("schonzone", -1))
    except (TypeError, ValueError): sz = -1
    if sz >= 0:   # 18.12. (Plan 1819 P14): Karte legt die Schonzone fest (Mod DreSchonzone ab 5 liest diese Zeile; ohne Zeile gilt die Einstellung in D.U.)
        zeilen += ["", ";# Schonzone um die Startbasen (Mod DreSchonzone): Umkreis in Feldern, 0 = aus - gilt statt der Einstellung im Modmanager",
                   f"set dre_schonzone {min(sz, 200)}"]
    datei = f"multi_dm_dre_{s}.tcl"
    open(os.path.join(spiel, "data", "GameScripts", datei), "wb").write(("\r\n".join(zeilen) + "\r\n").encode("latin-1", "replace"))
    os.makedirs(SICHERUNG, exist_ok=True)   # 10.12.: Editor-Sicherung (JSON) im Unterordner, der Ordner karten ist das Lager ausgeschalteter Karten
    json.dump({**k, "datei": datei}, open(os.path.join(SICHERUNG, s + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    aus = os.path.join(KARTEN, datei)   # eine gleichnamige ausgeschaltete Karte ist jetzt ueberholt
    if os.path.isfile(aus): os.remove(aus)
    return datei


# ---- 10.12. (Nutzer): „Meine Karten“ - eigene Karten an/aus, endgueltig loeschen, exportieren, importieren --------------------------
# An = data/GameScripts/multi_dm_dre_*.tcl (Lobby-Liste), aus = KARTEN/multi_dm_dre_*.tcl (Lager, nicht in der Lobby).
# Import: nur Karten aus diesem Editor (Kennzeile), und sie werden ueber karte_lesen -> karte_schreiben NEU erzeugt - eine Karte ist ein
# Spielskript; so kommt nur Inhalt ins Spiel, den der Editor selbst schreibt (kein fremder Tcl-Code).
KENNZEILE = ";# Erstellt mit dem Diggles-RE-Karteneditor"
def _eigen(datei): return bool(re.fullmatch(r"multi_dm_dre_[A-Za-z0-9_\-]+\.tcl", datei or ""))
def _kopf(pfad):
    try: t = open(pfad, "rb").read(400).decode("latin-1")
    except OSError: return "", 0
    m = re.match(r"//\s*(\d)P_(\S+)", t)
    return (m.group(2).replace("_", " "), int(m.group(1))) if m else (os.path.basename(pfad)[13:-4], 0)

def _vom_mod(p):   # Karte aus einem Mod-Pack (dre_pack legt neben neuen Dateien <datei>.dre_neu an) - gehoert dem Pack, nicht schalten
    return os.path.isfile(p + ".dre_neu")

def sicherungen_umziehen():
    """Einmalig: alte JSON-Sicherungen aus KARTEN nach KARTEN/sicherung."""
    # 17.12. (Review 3 Fund 8): eigene_bausteine.json ist keine Sicherung - bis v1.0.16 wurde sie bei jedem Start mit weggeraeumt (eigene
    # Bausteine weg). Eine so weggeraeumte Liste zurueckholen und mit der aktuellen zusammenfuehren (aktuelle gewinnt bei gleichem Namen).
    try: wl = sorted(f for f in os.listdir(SICHERUNG) if re.fullmatch(r"eigene_bausteine(_alt\d+)?\.json", f))   # Review 5 Fund 3: alle Listen
    except OSError: wl = []
    for wf in wl:
        weg = os.path.join(SICHERUNG, wf)
        try:
            alt = json.load(open(weg, encoding="utf-8")); alt = alt if isinstance(alt, list) else []
            jetzt = eigene_lesen(); namen = {x.get("name") for x in jetzt}
            neu = jetzt + [x for x in alt if isinstance(x, dict) and x.get("name") not in namen and BS_WORT.fullmatch(str(x.get("basis", "")))]
            os.makedirs(KARTEN, exist_ok=True)
            tmp = EIGENE + ".neu"; json.dump(neu, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, EIGENE)
            os.replace(weg, weg + ".zurueckgeholt")
        except (OSError, ValueError): pass
    try: l = [f for f in os.listdir(KARTEN) if f.endswith(".json") and f != "eigene_bausteine.json"]
    except OSError: return
    if l: os.makedirs(SICHERUNG, exist_ok=True)
    for f in l:
        try: os.replace(os.path.join(KARTEN, f), os.path.join(SICHERUNG, f))
        except OSError: pass

def meine_karten(spiel):
    gs = os.path.join(spiel, "data", "GameScripts"); out = []
    for ordner, an in ((gs, True), (KARTEN, False)):
        try: l = os.listdir(ordner)
        except OSError: continue
        for f in sorted(l):
            if not _eigen(f): continue
            p = os.path.join(ordner, f); titel, sp = _kopf(p)
            out.append({"datei": f, "titel": titel, "spieler": sp, "an": an, "mod": _vom_mod(p), "zeit": time.strftime("%d.%m.%Y", time.localtime(os.path.getmtime(p)))})
    return out

def karten_schalten(spiel, dateien, an):
    gs = os.path.join(spiel, "data", "GameScripts"); os.makedirs(KARTEN, exist_ok=True); n = 0
    von, nach = (KARTEN, gs) if an else (gs, KARTEN)
    for f in dateien:
        f = os.path.basename(f)
        if not _eigen(f) or not os.path.isfile(os.path.join(von, f)) or _vom_mod(os.path.join(von, f)): continue
        os.replace(os.path.join(von, f), os.path.join(nach, f)); n += 1
    return {"ok": True, "anzahl": n}

def karten_loeschen(dateien):
    n = 0
    for f in dateien:
        f = os.path.basename(f)
        if _eigen(f) and os.path.isfile(os.path.join(KARTEN, f)): os.remove(os.path.join(KARTEN, f)); n += 1
    return {"ok": True, "anzahl": n}

def karte_export(spiel, datei):
    f = os.path.basename(datei)
    if not _eigen(f): return {"ok": False, "fehler": "Nur eigene Karten (aus dem Editor) können exportiert werden."}
    for o in (os.path.join(spiel, "data", "GameScripts"), KARTEN):
        if os.path.isfile(os.path.join(o, f)): return {"ok": True, "datei": f, "inhalt": open(os.path.join(o, f), "rb").read().decode("latin-1")}
    return {"ok": False, "fehler": "Karte nicht gefunden."}

def karte_import(spiel, name, inhalt, ueberschreiben=False):
    if not isinstance(inhalt, str) or len(inhalt) > 4_000_000: return {"ok": False, "fehler": "Datei zu groß oder leer."}
    if KENNZEILE not in inhalt[:600] or not re.match(r"//\s*\dP_\S+", inhalt):
        return {"ok": False, "fehler": "Das ist keine Karte aus dem Diggles-Karteneditor (nur solche lassen sich importieren)."}
    import tempfile
    with tempfile.NamedTemporaryFile("wb", suffix=".tcl", delete=False) as t: t.write(inhalt.encode("latin-1", "replace")); tp = t.name
    try: k = karte_lesen(tp)
    finally: os.remove(tp)
    if not k.get("titel"): return {"ok": False, "fehler": "Karte ohne Namen."}
    datei = f"multi_dm_dre_{slug(k['titel'])}.tcl"
    da = [o for o in (os.path.join(spiel, "data", "GameScripts"), KARTEN) if os.path.isfile(os.path.join(o, datei))]
    if da and not ueberschreiben: return {"ok": False, "vorhanden": True, "titel": k["titel"], "fehler": f"Es gibt schon eine Karte „{k['titel']}“."}
    w = []; datei = karte_schreiben(spiel, k, w)
    return {"ok": True, "datei": datei, "titel": k["titel"], "warnungen": w}


def im_spiel_testen(spiel, k, laeufe=10):
    """Echten Kartengenerator laufen lassen (wie multiplayer.tcl): Anzahl erzeugter Bausteine je Lauf (0 = gescheitert)."""
    # wie Mod mp_karten: eigene Karten (absolute Lage) gehen um 16 versetzt an den Generator (Bereichsursprung 16,16)
    karte_sicher(k)
    presets = " ".join("{%d %d %s.tcl}" % (b["x"] - 16, b["y"] - 16, b["n"]) for b in k["bausteine"])
    tcl = ("set ::dre_r {}\n"
           f"for {{set ::dre_k 0}} {{$::dre_k < {int(laeufe)}}} {{incr ::dre_k}} {{\n"
           " lg_tp_clear\n"
           f' lg_tp_addtemplatesets " {k["zone"]}.Std "\n'
           f" lg_set_templateratio 0 {float(k['dichte']):g} 1.0\n"
           f" lg_set_area 16 16 {int(k['w']) - 16} {int(k['h']) - 16}\n"
           f" foreach ::dre_p {{{presets}}} {{ lg_add_preset [lindex $::dre_p 2] [lindex $::dre_p 0] [lindex $::dre_p 1] }}\n"
           " lg_set_leveltype base\n lg_start\n lappend ::dre_r [llength [lg_get_level]]\n}\nset ::dre_r\n")
    for versuch in range(4):           # Befehl kann in einem Interpreter ohne lg_*-Befehle landen -> wiederholen
        aus = os.path.join(spiel, "diggles_re_befehl.out")
        try: os.remove(aus)
        except OSError: pass
        open(os.path.join(spiel, "diggles_re_befehl.tcl.neu"), "w", encoding="latin-1").write(tcl)
        os.replace(os.path.join(spiel, "diggles_re_befehl.tcl.neu"), os.path.join(spiel, "diggles_re_befehl.tcl"))
        ende = time.time() + 40
        while time.time() < ende and not os.path.exists(aus): time.sleep(0.3)
        if not os.path.exists(aus): return {"ok": False, "fehler": "Keine Antwort – läuft Diggles mit der Hülle?"}
        time.sleep(0.2)
        z = open(aus, encoding="latin-1", errors="replace").read().split("\n", 1)
        erg = z[1].strip() if len(z) > 1 else ""
        if re.fullmatch(r"[\d ]+", erg):
            werte = [int(v) for v in erg.split()]
            return {"ok": True, "laeufe": werte, "gut": sum(1 for v in werte if v > 0)}
    return {"ok": False, "fehler": "Spiel antwortete nicht passend: " + erg[:200]}


def _diggles_da(p):
    return bool(p) and os.path.isdir(os.path.join(p, "data", "Templates")) and any(os.path.isfile(os.path.join(p, x)) for x in ("Diggles.exe", "diggles.exe"))


_ORDNER_PS = r"""
Add-Type -AssemblyName System.Windows.Forms
Add-Type -Namespace DreU -Name W -MemberDefinition @'
[DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
[DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, IntPtr p);
[DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
[DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
[DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
[DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
[DllImport("user32.dll")] public static extern void keybd_event(byte k, byte s, uint f, UIntPtr e);
'@
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$o = New-Object System.Windows.Forms.Form
$o.Text = $env:DRE_TITEL; $o.ShowInTaskbar = $true; $o.TopMost = $true; $o.FormBorderStyle = 'None'; $o.Opacity = 0
$o.StartPosition = 'Manual'; $o.Location = New-Object System.Drawing.Point(-3000, -3000); $o.Size = New-Object System.Drawing.Size(1, 1)
$o.Show(); [System.Windows.Forms.Application]::DoEvents()
$fg = [DreU.W]::GetForegroundWindow()
if ($fg -ne $o.Handle) {
  $ft = [DreU.W]::GetWindowThreadProcessId($fg, [IntPtr]::Zero); $mt = [DreU.W]::GetCurrentThreadId()
  if ($ft -and $ft -ne $mt) { [void][DreU.W]::AttachThreadInput($ft, $mt, $true) }
  [void][DreU.W]::BringWindowToTop($o.Handle); [void][DreU.W]::SetForegroundWindow($o.Handle); $o.Activate()
  if ($ft -and $ft -ne $mt) { [void][DreU.W]::AttachThreadInput($ft, $mt, $false) }
  if ([DreU.W]::GetForegroundWindow() -ne $o.Handle) {
    [DreU.W]::keybd_event(0x12, 0, 0, [UIntPtr]::Zero); [DreU.W]::keybd_event(0x12, 0, 2, [UIntPtr]::Zero)
    [void][DreU.W]::SetForegroundWindow($o.Handle); $o.Activate()
  }
}
[System.Windows.Forms.Application]::DoEvents()
$d = New-Object System.Windows.Forms.FolderBrowserDialog
$d.Description = $env:DRE_TITEL; $d.SelectedPath = $env:DRE_START; $d.ShowNewFolderButton = $false
if ($d.ShowDialog($o) -eq [System.Windows.Forms.DialogResult]::OK) { [Console]::Out.Write($d.SelectedPath) }
$o.Close(); $o.Dispose()
"""


_DIALOG_SPERRE = threading.Lock()


def ordner_dialog(start="", titel="Diggles-Spielordner wählen"):
    """21.12. (Plan 2112N V6, Nutzer): „Durchsuchen …“ öffnet das normale Ordner-Fenster des Betriebssystems (Windows: FolderBrowserDialog
    über PowerShell, immer im Vordergrund; Linux: zenity/kdialog; macOS: osascript). Ersetzt die Ordnerliste in der Seite (zeigte die
    eigene Ordnerstruktur im Programm, wirkte fremd). Der Server liest nichts selbst aus, er gibt nur den gewählten Pfad zurück.
    Ergebnis: {"ok": True, "pfad": ...} | {"ok": True, "pfad": ""} (abgebrochen) | {"ok": False, "fehler": ...} (kein Fenster verfügbar)."""
    import shutil as _sh
    start = str(start or "").strip().strip('"')
    if not os.path.isdir(start): start = os.path.dirname(start) if start and os.path.isdir(os.path.dirname(start)) else os.path.expanduser("~")
    if not _DIALOG_SPERRE.acquire(blocking=False): return {"ok": False, "offen": True, "fehler": "Das Ordner-Fenster ist schon offen."}
    try:
        env = dict(os.environ, DRE_START=start, DRE_TITEL=titel); kw = {}
        if os.name == "nt":
            # 21.12. (W3512): Das Fenster lag 1x hinter dem aktiven Fenster und ohne Taskleisten-Eintrag (Vordergrund-Sperre von Windows:
            # der Browser ist vorn, nicht unser Prozess). Jetzt: sichtbares, unsichtbar kleines Besitzer-Formular MIT Taskleisten-Eintrag
            # (Titel = Fenstertitel), per AttachThreadInput an den Vordergrund-Faden nach vorn geholt; reicht das nicht, kurzer Alt-Trick.
            ps = _ORDNER_PS
            cmd = ["powershell", "-NoProfile", "-NonInteractive", "-STA", "-ExecutionPolicy", "Bypass",
                   "-EncodedCommand", __import__("base64").b64encode(ps.encode("utf-16-le")).decode("ascii")]
            kw["creationflags"] = 0x08000000   # CREATE_NO_WINDOW: kein schwarzes Konsolenfenster
        elif sys.platform == "darwin":
            cmd = ["osascript", "-e", 'POSIX path of (choose folder with prompt (system attribute "DRE_TITEL") '
                   'default location (POSIX file (system attribute "DRE_START")))']
        elif _sh.which("zenity"):
            cmd = ["zenity", "--file-selection", "--directory", "--title=" + titel, "--filename=" + start.rstrip("/") + "/"]
        elif _sh.which("kdialog"):
            cmd = ["kdialog", "--title", titel, "--getexistingdirectory", start]
        else:
            return {"ok": False, "fehler": "Kein Ordner-Fenster verfügbar – bitte den Pfad einfügen."}
        try: r = subprocess.run(cmd, capture_output=True, env=env, timeout=900, **kw)
        except (OSError, subprocess.TimeoutExpired) as ex: return {"ok": False, "fehler": "Ordner-Fenster ließ sich nicht öffnen: " + str(ex)[:120]}
        p = r.stdout.decode("utf-8", "replace").strip()
        if sys.platform == "darwin" and p.endswith("/") and len(p) > 1: p = p[:-1]
        return {"ok": True, "pfad": p if r.returncode == 0 and p and os.path.isdir(p) else ""}
    finally:
        _DIALOG_SPERRE.release()

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def antwort(self, obj, code=200, typ="application/json"):
        b = obj.encode("utf-8") if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code); self.send_header("Content-Type", typ + "; charset=utf-8")
        self.send_header("X-Frame-Options", "DENY"); self.send_header("Content-Security-Policy", "frame-ancestors 'none'")   # 17.12. (Sicherheits-Review 4)
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def _host_ok(self):   # 17.12. (Sicherheits-Review 3): DNS-Rebinding
        return (self.headers.get("Host") or "").lower() in (f"127.0.0.1:{PORT}", f"localhost:{PORT}", "127.0.0.1", "localhost")

    def do_GET(self):
        if not self._host_ok(): return self.antwort({"fehler": "fremde Adresse"}, 403)
        # 17.12. (Sicherheits-Review 6): API-Abrufe von fremden Seiten (<img>, fetch) ablehnen - einige GETs belegen den Befehlskanal
        if self.path.startswith("/api/") and (self.headers.get("Sec-Fetch-Site") or "").lower() in ("cross-site", "same-site"):
            return self.antwort({"fehler": "fremde Seite"}, 403)
        sp = einstellungen().get("spielordner", "")
        if self.path == "/api/hier":   # 18.12.: + veraltet (Editor-Datei seit dem Start ersetzt, z. B. durch ein Update) -> der Modmanager startet ihn neu
            try: veraltet = os.path.getmtime(os.path.abspath(__file__)) > START_STAND + 1 or _du_version() != VERSION
            except OSError: veraltet = False
            return self.antwort({"hier": HIER, "version": VERSION, "veraltet": veraltet})   # 17.12. (Review Fund 2): der Modmanager erkennt einen Editor aus einem alten Paketstand
        if self.path == "/" or self.path.startswith("/?"):
            # Vorladen: Katalog (und optional eine Karte) direkt in die Seite -> kein Nachladen, schnellerer Start
            from urllib.parse import urlparse, parse_qs
            q = parse_qs(urlparse(self.path).query); vor = {"kat": katalog(sp) if sp else []}
            if q.get("oeffne"):
                try: vor["karte"] = karte_lesen(os.path.join(sp, "data", "GameScripts", os.path.basename(q["oeffne"][0])))
                except OSError: pass
            if q.get("zoom"): vor["zoom"] = float(q["zoom"][0])
            if q.get("selbsttest"): vor["selbsttest"] = 1
            l = sprache_wahl((q.get("l") or [""])[0])
            seite = SEITE.replace("/*VORLADEN*/", "window.VORLADEN=" + json.dumps(vor, ensure_ascii=False).replace("</", "<\\/") + ";")   # 17.12. (Sicherheits-Review 1): Kartentitel mit </script>
            seite = seite.replace("let SPR='',TX={};", "let SPR=" + json.dumps(l) + ",TX=" + json.dumps(sprachtabelle(l), ensure_ascii=False).replace("</", "<\\/") + ";", 1)
            try: veraltet = os.path.getmtime(os.path.abspath(__file__)) > START_STAND + 1 or _du_version() != VERSION   # Datei seit dem Start ersetzt (Update)
            except OSError: veraltet = False
            seite = seite.replace("<!--VERSION-->", "v" + VERSION + (' <b class="fehler">' + sprachtabelle(l).get("– veraltet, bitte Editor neu starten", "– veraltet, bitte Editor neu starten") + "</b>" if veraltet else ""), 1)
            return self.antwort(seite, typ="text/html")
        if self.path.startswith("/api/texte?l="): return self.antwort(sprachtabelle(self.path.split("=", 1)[1][:2]))
        if self.path == "/api/stand":
            ok = bool(sp) and os.path.isdir(os.path.join(sp, "data", "Templates"))
            karten = sorted(f for f in os.listdir(os.path.join(sp, "data", "GameScripts")) if f.startswith("multi_dm_") and f.endswith(".tcl")) if ok else []
            return self.antwort({"spiel_ok": ok, "spielordner": sp, "karten": karten})
        if self.path == "/api/katalog": return self.antwort(katalog(sp))
        if self.path == "/api/eigene": return self.antwort({"ok": True, "eigene": eigene_lesen()})   # 13.12. P5
        if self.path.startswith("/api/bs_klassen?welt="):   # 12.12. Baustein-Lupe Stufe 2
            w = self.path.split("=", 1)[1]
            return self.antwort(bs_klassen(sp, w if w in WELTEN else "urw"))
        if self.path == "/api/fass_inhalte": return self.antwort(fass_inhalte(sp))   # 18.12. Plan 1819 P10
        if self.path == "/api/deko_mitte":   # 18.12. Plan 1819 P13: Versatz Bezugspunkt->Modellmitte (scripts/deko_mitte.json)
            dm = {}
            for q in (os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "deko_mitte.json"),):
                try: dm = json.load(open(q))["klassen"]; break
                except Exception: pass
            return self.antwort({"klassen": dm})
        if self.path.startswith("/api/baustein?n="):   # 12.12. Baustein-Lupe
            from urllib.parse import unquote
            return self.antwort(baustein_objekte(sp, unquote(self.path.split("=", 1)[1])))
        self.antwort({"fehler": "unbekannt"}, 404)

    def do_POST(self):
        if not self._host_ok(): return self.antwort({"fehler": "fremde Adresse"}, 403)
        if self.headers.get("Origin") not in (None, f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"):
            return self.antwort({"fehler": "fremde Seite"}, 403)
        # 17.12. (Plan 1817 P9, Sicherheits-Review Fund 5): POST ohne Origin bleibt fuer die eigenen Python-Aufrufe erlaubt (urllib schickt
        # weder Origin noch Sec-Fetch-*); ein Browser, der Sec-Fetch-Site mitschickt, muss aber von derselben Seite kommen.
        if (self.headers.get("Sec-Fetch-Site") or "").lower() not in ("", "same-origin", "none"):
            return self.antwort({"fehler": "fremde Seite"}, 403)
        n = int(self.headers.get("Content-Length", 0)); d = json.loads(self.rfile.read(n) or b"{}")
        if self.path == "/api/beenden":   # 17.12. (Review Fund 2): nach einem Update beendet der Modmanager den alten Editor
            threading.Thread(target=self.server.shutdown, daemon=True).start(); return self.antwort({"ok": True})
        e = einstellungen(); sp = e.get("spielordner", "")
        try:
            if self.path == "/api/spielordner":
                e["spielordner"] = d.get("spielordner", ""); speichere_einstellungen(e); return self.antwort({"ok": True})
            if self.path == "/api/ordner_dialog": return self.antwort(ordner_dialog(d.get("start", ""), d.get("titel") or "Diggles-Spielordner wählen"))   # 21.12. (Plan 2112N V6, Nutzer): System-Ordnerfenster statt Ordnerliste
            if self.path == "/api/eigene_speichern": return self.antwort(eigene_speichern(sp, d.get("name"), d.get("basis"), d.get("aend") or []))
            if self.path == "/api/eigene_loeschen": return self.antwort(eigene_loeschen(str(d.get("name", ""))))
            if self.path == "/api/oeffnen":
                datei = os.path.basename(d["datei"])
                if not os.path.isfile(os.path.join(sp, "data", "GameScripts", datei)):   # 21.12. (Review): freundlicher Satz statt "[Errno 2] ..."
                    return self.antwort({"ok": False, "fehler": "Karte nicht gefunden (inzwischen gelöscht oder umbenannt?): " + datei})
                k = karte_lesen(os.path.join(sp, "data", "GameScripts", datei)); enden_entfernen(sp, k)   # 19.12. (Plan 2019 P6)
                return self.antwort({"ok": True, "karte": k})
            if self.path == "/api/speichern":
                # B8 (Nutzer 10.12.): Rueckfrage, wenn der Name eine ANDERE vorhandene Karte (an oder aus) ueberschreiben wuerde;
                # Karten aus einem Mod-Pack (.dre_neu) werden nie ueberschrieben
                k = d["karte"]; ziel = f"multi_dm_dre_{slug(k.get('titel', ''))}.tcl"
                gs_z = os.path.join(sp, "data", "GameScripts", ziel); aus_z = os.path.join(KARTEN, ziel)
                if _vom_mod(gs_z): return self.antwort({"ok": False, "fehler": f"„{k.get('titel', '')}“ gehört zu einem Mod und kann nicht überschrieben werden – bitte einen anderen Namen wählen."})
                if (os.path.isfile(gs_z) or os.path.isfile(aus_z)) and k.get("datei") != ziel and not d.get("ueberschreiben"):
                    return self.antwort({"ok": False, "vorhanden": True, "fehler": f"Es gibt schon eine Karte „{_kopf(gs_z if os.path.isfile(gs_z) else aus_z)[0]}“ ({ziel})" + ("" if os.path.isfile(gs_z) else ", ausgeschaltet") + "."})
                w = []; datei = karte_schreiben(sp, k, w)
                try:   # 11.12.: Lobby-Kartenvorschau gleich mit erneuern (kartenvorschau.py)
                    import kartenvorschau; kartenvorschau.schreiben(sp, datei)
                except Exception as e:  # noqa: BLE001
                    w.append(f"Kartenvorschau nicht erneuert: {e}")
                return self.antwort({"ok": True, "datei": datei, "warnungen": w})
            if self.path == "/api/meine": return self.antwort({"ok": True, "karten": meine_karten(sp)})   # 10.12. „Meine Karten“
            if self.path == "/api/ordner":   # 11.12. (Nutzer): „Zum Ordner“ über der Liste „Meine Karten“ (ersetzt „Karten-Ordner“ im Modmanager)
                os.makedirs(KARTEN, exist_ok=True)
                if sys.platform.startswith("win"): os.startfile(KARTEN)  # noqa: S606 (nur ein Ordner)
                elif sys.platform == "darwin": subprocess.Popen(["open", KARTEN])
                else: subprocess.Popen(["xdg-open", KARTEN], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return self.antwort({"ok": True})
            if self.path == "/api/schalten": return self.antwort(karten_schalten(sp, list(d.get("dateien") or []), bool(d.get("an"))))
            if self.path == "/api/endgueltig": return self.antwort(karten_loeschen(list(d.get("dateien") or [])))
            if self.path == "/api/export": return self.antwort(karte_export(sp, str(d.get("datei", ""))))
            if self.path == "/api/import": return self.antwort(karte_import(sp, str(d.get("name", "")), d.get("inhalt"), bool(d.get("ueberschreiben"))))
            if self.path == "/api/loeschen":       # nur eigene Karten (multi_dm_dre_*)
                datei = os.path.basename(d["datei"])
                if not (datei.startswith("multi_dm_dre_") and datei.endswith(".tcl")): return self.antwort({"ok": False, "fehler": "Nur eigene Karten (multi_dm_dre_…) können gelöscht werden."})
                os.remove(os.path.join(sp, "data", "GameScripts", datei))
                for e in (".tga", ".pos"):   # 13.12.: Lobby-Vorschau (kartenvorschau.py) mit entfernen; die JSON-Sicherung bleibt absichtlich
                    try: os.remove(os.path.join(sp, "data", "GUI", "docpix", "dre_vorschau", datei[:-4] + e))
                    except OSError: pass
                return self.antwort({"ok": True})
            if self.path == "/api/rahmen":
                return self.antwort({"ok": True, "mat": rahmen(int(d["w"]), int(d["h"]))})
            if self.path == "/api/testen":
                return self.antwort(im_spiel_testen(sp, d["karte"]))
        except (ValueError, OSError, KeyError) as ex:
            return self.antwort({"ok": False, "fehler": str(ex)})
        self.antwort({"fehler": "unbekannt"}, 404)


SEITE = r"""<!doctype html><html lang="de"><head><meta charset="utf-8"><title>Diggles Karteneditor</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{--bg:#16181d;--feld:#20232a;--rand:#2e323b;--text:#e4e6ea;--grau:#8b919c;--akzent:#d9a441;--gut:#5fb878;--schlecht:#d9655b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:14px/1.45 system-ui,Segoe UI,sans-serif;height:100vh;display:flex;flex-direction:column}
header{padding:10px 16px;border-bottom:1px solid var(--rand);display:flex;gap:14px;align-items:center;flex-wrap:wrap}
h1{font-size:17px;margin:0;color:var(--akzent);font-weight:600}
main{flex:1;display:grid;grid-template-columns:300px minmax(0,1fr) 300px;gap:12px;padding:12px;min-height:0}
.karte{background:var(--feld);border:1px solid var(--rand);border-radius:8px;padding:10px 12px;min-height:0;display:flex;flex-direction:column}
h2{font-size:12px;margin:0 0 8px;color:var(--grau);text-transform:uppercase;letter-spacing:.05em;font-weight:600}
button,select,input{background:#2a2e37;color:var(--text);border:1px solid var(--rand);border-radius:6px;padding:5px 9px;font:inherit}
button{cursor:pointer}button:hover{border-color:var(--akzent)}button.haupt{background:var(--akzent);color:#16181d;border-color:var(--akzent);font-weight:600}
.reihe{display:flex;gap:6px;align-items:center;margin:5px 0;flex-wrap:wrap}.reihe label{min-width:78px;color:var(--grau)}
#palette{overflow:auto;flex:1;margin-top:6px}
.bs{display:flex;gap:8px;align-items:center;padding:4px;border-radius:6px;cursor:pointer;border:1px solid transparent}
.bs:hover{background:#2a2e37}.bs.an{border-color:var(--akzent);background:#2a2e37}
.bs canvas{background:#111;border-radius:3px;flex:none}.bs .t{font-size:12px}.klein{font-size:12px;color:var(--grau)}
#flaeche{flex:1;overflow:auto;min-width:0;min-height:0;background:#0e0f12;border-radius:6px;position:relative}
#kv{display:block;cursor:crosshair}
.ok{color:var(--gut)}.fehler{color:var(--schlecht)}ul{margin:4px 0;padding-left:18px}
.hilfe{font-size:12px;color:var(--grau);line-height:1.5}
ul.kurz{margin:4px 0;padding-left:16px}ul.kurz li{margin:1px 0}.hilfe details{margin:2px 0}.hilfe summary{cursor:pointer;color:var(--grau)}
#hwerkzeug li{display:list-item}
/* 12.12. (Nutzer): Editor übersichtlicher - Hinweise als ⓘ-Tooltip, Steuerung im Fenster „Anleitung“, Einstellungen in Gruppen */
.tip{position:relative;display:inline-flex;width:17px;height:17px;border-radius:50%;border:1px solid var(--rand);color:var(--grau);font-size:11px;font-weight:700;align-items:center;justify-content:center;cursor:help;flex:none;outline:none}
.tip:hover,.tip:focus{border-color:var(--akzent);color:var(--akzent)}
.tip>.tipbox{display:none;position:fixed;width:270px;z-index:40;background:#262a33;border:1px solid var(--rand);padding:8px 10px;border-radius:8px;font-size:12px;font-weight:400;color:var(--text);line-height:1.45;box-shadow:0 8px 24px rgba(0,0,0,.45);text-align:left;cursor:default}
.tip:hover>.tipbox,.tip:focus>.tipbox,.tip:focus-within>.tipbox{display:block}.tipbox ul{margin:2px 0;padding-left:16px}
.gruppe{border-top:1px solid var(--rand);margin-top:8px;padding-top:6px}.gruppe>h3{font-size:11px;margin:2px 0 4px;color:var(--akzent);text-transform:uppercase;letter-spacing:.05em;font-weight:600;display:flex;align-items:center;gap:6px}
.reihe .tip{margin-left:2px}.karte section .reihe label,.gruppe .reihe>label:first-child{min-width:64px}
#anl .karte{width:min(720px,94vw);max-height:86vh;overflow:auto}#anl h3{font-size:13px;color:var(--akzent);margin:12px 0 4px}#anl ul{font-size:13px;line-height:1.55}
</style></head><body>
<header><h1>Diggles Karteneditor</h1><span class="klein" id="spiel"></span><span class="klein" id="version" translate="no" style="position:fixed;right:8px;bottom:4px;opacity:.6;z-index:50"><!--VERSION--></span>
<span style="margin-left:auto" class="reihe"><button onclick="neu()">Neue Karte</button>
<select id="karten"></select><button onclick="oeffnen()">Öffnen</button><button onclick="$('anl').style.display='flex'" title="Steuerung und Tipps zum Editor">Anleitung</button><button onclick="meineAuf()" title="Eigene Karten an- und ausschalten (aus = nicht in der Lobby-Liste), löschen, exportieren und importieren">Meine Karten</button></span></header>
<div id="mk" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,.6);z-index:50;align-items:center;justify-content:center"><div class="karte" style="width:min(760px,94vw);max-height:86vh">
<div class="reihe"><h2 style="margin:0">Meine Karten</h2><span style="margin-left:auto"></span><button onclick="api('/api/ordner',{})" title="Ordner mit deinen Karten im Dateimanager öffnen (ausgeschaltete Karten und Sicherungen)">Zum Ordner</button><button onclick="$('mkdatei').click()" title="Eine Karte oder ein Kartenpaket, das du bekommen hast (.tcl aus diesem Editor), ins Spiel holen – die Karten sind danach sofort in der Lobby-Liste">Importieren …</button><input type="file" id="mkdatei" accept=".tcl" multiple style="display:none" onchange="mkImport(this.files)"><button onclick="$('mk').style.display='none'">Schließen</button></div>
<p class="hilfe" style="margin:4px 0">An = in der Lobby. Aus = beiseitegelegt, jederzeit wieder einschaltbar; löschen geht nur bei ausgeschalteten Karten. Weitergeben: Exportieren – nur der Host braucht die Karte.</p>
<div class="reihe"><label style="min-width:0"><input type="checkbox" id="mkalle" onchange="document.querySelectorAll('.mkw').forEach(c=>c.checked=this.checked)"> alle</label><button onclick="mkSchalten(true)">Markierte einschalten</button><button onclick="mkSchalten(false)">Markierte ausschalten</button><button onclick="mkPaketExport()" title="Alle markierten Karten als eine Datei (Kartenpaket) speichern – „Importieren“ nimmt auch Pakete an">Markierte als Paket exportieren</button><button onclick="mkLoeschen()" title="Nur ausgeschaltete Karten">Markierte endgültig löschen</button></div>
<div style="overflow:auto;flex:1;min-height:0"><table style="width:100%;border-collapse:collapse;font-size:13px" id="mktab"></table></div><div id="mkmeld" class="klein"></div></div></div>
<div id="anl" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,.6);z-index:50;align-items:center;justify-content:center" onclick="if(event.target==this)this.style.display='none'"><div class="karte">
<div class="reihe"><h2 style="margin:0">Anleitung</h2><span style="margin-left:auto"></span><button onclick="$('anl').style.display='none'">Schließen</button></div>
<h3>Werkzeuge</h3>
<ul id="hwerkzeug">
<li data-w="bau"><b>Bausteine:</b> links wählen, dann auf die Karte klicken.</li>
<li data-w="start"><b>Startplätze:</b> Spieler über das Feld über der Karte oder Taste 1–8 wählen.</li>
<li data-w="obj"><b>Objekte:</b> Fässer, Gegenstände, Monster, Flaggen – klicken = setzen.</li>
<li data-w="fels"><b>Fels zeichnen:</b> ziehen = Felswand, Rechtsklick = löschen.</li>
<li data-w="pt"><b>Friedenswand:</b> ziehen = neue Wand, Klick auf Fels = markieren/aufheben.</li>
</ul>
<h3>Maus und Tasten</h3>
<ul>
<li>Klick = auswählen, ziehen = verschieben</li>
<li>Rechtsklick oder Entf = löschen</li>
<li>Rahmen auf freier Fläche = mehrere auswählen</li>
<li>Strg+Z = rückgängig, Strg+C/V = kopieren/einfügen, Esc = abbrechen</li>
<li>Umschalt beim Setzen = mehrfach setzen.</li>
<li>Doppelklick auf einen gesetzten Baustein = Baustein-Lupe: groß ansehen und die Objekte darin genau setzen, verschieben oder löschen.</li>
</ul>
<h3>Gut zu wissen</h3>
<ul>
<li>Raster 4 Felder. Bausteine dürfen sich nicht überlappen, auch nicht mit ihren Rechtecken (die Original-Karten tun das nie).</li>
<li>Objekte fallen im Spiel auf den Boden.</li>
<li>Gespeichert als <b>multi_dm_dre_&lt;name&gt;.tcl</b>; in der Lobby (Map: fest) heißt sie „&lt;Spieler&gt;P &lt;Name&gt;“.</li>
<li>Nur der Host braucht die Datei.</li>
<li>„Im Spiel testen“ lässt den echten Kartengenerator 10-mal laufen (Diggles muss laufen).</li>
</ul>
</div></div>
<div id="lupe" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,.72);z-index:45;align-items:center;justify-content:center"><div class="karte" style="max-width:97vw;max-height:95vh">
<div class="reihe"><h2 id="lupetitel" style="margin:0;text-transform:none" translate="no"></h2><span style="margin-left:auto"></span>
<button onclick="lupeRueck()" title="Rückgängig (Strg+Z)">↶</button><button onclick="lupeVor()" title="Wiederholen (Strg+Y)">↷</button><button onclick="bsAllesOrig()" title="Alle Änderungen an diesem Baustein auf dieser Karte zurücknehmen (Objekte, Fässer, Kampagnen-Objekte) – lässt sich mit ↶ rückgängig machen">Baustein auf Original</button>
<select id="lupeobj" title="Objekt zum Setzen (wie die Objekte links)"></select>
<label style="min-width:0;color:var(--text)" title="Deko und Lichter des Bausteins zeigen"><input type="checkbox" id="lupedeko" onchange="lupeZeichne()"> Deko</label>
<label style="min-width:0;color:var(--text)" title="Unsichtbare Marker des Bausteins (Kollision, Nebel, Troll-Wege)"><input type="checkbox" id="lupeinfo" onchange="lupeZeichne()"> Marker</label>
<label style="min-width:0;color:var(--akzent)" title="Objekte, die der Baustein mitbringt, verschieben, löschen oder ändern und neue hinzufügen (Mod baustein_aend, auch bei den Mitspielern)"><input type="checkbox" id="lupebs" onchange="LU&&(LU.bsel=-1);lupeZeichne();lupePanel()"> Baustein-Objekte ändern</label>
<button onclick="kampWeg()" title="Story-Auslöser und Story-Marker der Kampagne (Trigger_…, Info_Pos_…, Wegpunkte, Kampagnen-Aufdecker) aus diesem Baustein entfernen – nur auf dieser Karte bzw. im eigenen Baustein, das Kampagnen-Original bleibt unverändert. Kollisionsflächen und Nebel bleiben.">Kampagnen-Objekte entfernen</button>
<button onclick="eigenSpeichern()" title="Diesen Baustein mit allen Änderungen unter eigenem Namen speichern. Er steht dann in der Liste unter „Eigene Bausteine“ und lässt sich auf jeder Karte setzen und weiter ändern. Das Kampagnen-Original wird nie überschrieben.">Als eigenen Baustein speichern …</button>
<select id="lupeneu" title="Objekt wie im Baustein hinzufügen (Pilze, Steine, Deko, Licht …) – entsteht beim Kartenaufbau auf allen PCs" style="display:none;max-width:230px"></select>
<button onclick="lupeZu()">Schließen</button></div>
<div class="klein" id="lupehinw1">Objekt wählen, dann klicken = setzen · ziehen = verschieben · Rechtsklick oder Entf = löschen · Esc = schließen. Grau = was der Baustein selbst mitbringt. Fässer und Kisten lassen sich immer anklicken (Inhalt ändern, löschen, verschieben – Liste rechts). Liegen Objekte übereinander: nochmal klicken = nächstes.</div>
<div class="klein" id="lupehinw2" style="display:none;color:var(--akzent)">Baustein-Objekte: anklicken = auswählen (Werte unten) · ziehen = verschieben · Rechtsklick oder Entf = löschen/wiederherstellen · Objekt oben rechts wählen, dann auf freie Stelle klicken = neu. Grün = neu, Kreuz = gelöscht, gelber Punkt = Wert geändert.</div>
<div style="display:flex;gap:8px;min-height:0;margin-top:6px"><div style="overflow:auto;min-height:0"><canvas id="lc" style="display:block;cursor:crosshair"></canvas></div>
<div id="lupeseite" class="klein" style="width:210px;flex:none;overflow:auto;max-height:72vh"></div></div>
<div class="reihe" style="min-height:22px;margin:4px 0 0"><span class="klein" id="lupepos" translate="no"></span><span id="lupepanel" class="klein" style="margin-left:auto;display:flex;gap:6px;align-items:center"></span></div></div></div>
<main>
<section class="karte"><h2>Bausteine</h2>
<div class="reihe"><select id="fwelt" onchange="palette()"></select><select id="fart" onchange="palette()"></select></div>
<input id="fsuche" placeholder="Suchen …" oninput="palette()">
<div id="palette"></div>
</section>
<section class="karte"><h2 id="ktitel">Karte</h2>
<div class="reihe"><button onclick="zoom(1.25)" title="Vergrößern">＋</button><button onclick="zoom(0.8)" title="Verkleinern">－</button><button onclick="einpassen()" title="Ganze Karte zeigen">⤢</button><button onclick="rueckgaengig()" title="Rückgängig (Strg+Z)">↶</button><button onclick="wiederholen()" title="Wiederholen (Strg+Y)">↷</button><button onclick="startplaetze()" title="Startplätze für alle Spieler gleichmäßig verteilen">Startplätze automatisch</button><button onclick="ctfPruefen()" title="Prüft, ob die Karte alles hat, was Capture The Flag braucht (je Startplatz ein Flaggen- und ein Abgabepunkt), und setzt fehlende Punkte auf Wunsch an den Startplätzen (rückgängig mit ↶). Karten mit Abgabepunkt an jedem Startplatz stehen in der Lobby im Modus Capture The Flag oben.">CTF prüfen</button><select id="spiegel" title="Symmetrie: eine Hälfte auf die andere spiegeln (ersetzt die andere Hälfte; Bausteine behalten ihre Form)" onchange="spiegeln(this.value);this.value=''"><option value="">Spiegeln …</option><option value="lr">links → rechts</option><option value="ou">oben → unten</option><option value="vier">vierfach (oben links)</option></select><label title="Bausteine beim Spiegeln links↔rechts echt spiegeln (gespiegelte Fassung, Ausgänge auf dem Grabraster). Aus: Bausteine behalten ihre Form und werden nur verschoben. Oben↔unten wird immer nur verschoben. Braucht die Mod formen_gespiegelt_v3."><input type="checkbox" id="spgecht" checked>Bausteine mitspiegeln</label><button id="felsknopf" onclick="felsKnopf()" title="Felswände zeichnen: auf der Karte ziehen = Felsrechteck, Rechtsklick = Fels löschen">Fels zeichnen</button><button id="ptknopf" onclick="ptModus()" title="Friedenswand (Mod pt_wall): ziehen = neue Friedenswand, Klick auf vorhandenen Fels = als Friedenswand markieren/aufheben, Rechtsklick = löschen">Friedenswand</button><button onclick="ptAuto('v')" title="Senkrechte Friedenswand (3 Raster = 12 Felder breit) genau in der Mitte, über die ganze Kartenhöhe. Schaltet „Fels-Versatz ausgleichen“ ein, damit sie auch im Spiel mittig liegt.">┃ Mitte</button><button onclick="ptAuto('h')" title="Waagerechte Friedenswand (3 Raster = 12 Felder hoch) genau in der Mitte, über die ganze Kartenbreite. Schaltet „Fels-Versatz ausgleichen“ ein, damit sie auch im Spiel mittig liegt.">━ Mitte</button>
</div>
<!-- 12.12. (Nutzer: Karte sprang beim Anklicken einer Starthöhle): Mausposition, Auswahl und Spielerwahl in eigener Zeile mit fester Höhe, damit die Karte nie verrutscht -->
<div class="reihe" style="height:38px;min-height:38px;box-sizing:border-box;align-items:center;flex-wrap:nowrap;overflow:hidden;white-space:nowrap;padding:2px 0"><span class="klein" id="mauspos" style="overflow:hidden;text-overflow:ellipsis"></span><span class="klein" id="auswahl" style="margin-left:auto;overflow:hidden;text-overflow:ellipsis"></span><select id="selsp" style="display:none" title="Spieler dieses Startplatzes (Tasten 1–8)" onchange="spielerSetzen(+this.value)"></select></div>
<div id="flaeche"><canvas id="kv"></canvas></div></section>
<section class="karte" style="overflow:auto"><h2>Einstellungen</h2>
<div class="reihe"><label>Name</label><input id="titel" style="flex:1" oninput="K.titel=this.value;zeichne()"></div>
<div class="reihe"><label>Spieler</label><select id="spieler" onchange="K.spieler=+this.value;pruefe()"><option>2</option><option>3</option><option>4</option><option>5</option><option>6</option><option>7</option><option>8</option></select></div>
<div class="reihe"><label>Welt</label><select id="zone" onchange="K.zone=this.value;pruefe()"><option value="Urwald">Urwald</option><option value="Metall">Metall</option><option value="Kristall">Kristall</option><option value="Lava">Lava</option></select></div>
<div class="reihe"><label>Größe</label><input id="kw" type="number" step="16" min="96" max="640" style="width:72px"> × <input id="kh" type="number" step="16" min="96" max="640" style="width:72px"><button onclick="groesse()">Setzen</button></div>
<div class="gruppe"><h3>Gelände</h3>
<div class="reihe"><label>Füllung</label><select id="dichte" onchange="K.dichte=+this.value"><option value="0">keine – zuverlässig</option><option value="0.2">wenig</option><option value="0.31">normal (Original)</option><option value="0.4">mehr</option><option value="0.7">viel</option></select><span class="tip" tabindex="0" translate="no">i<span class="tipbox" translate="yes">„keine“ = genau deine Bausteine, der Rest ist Erde – immer zuverlässig.<br>Sonst füllt der Spielgenerator freie Stellen mit Zufallshöhlen. Findet er keine Lösung, nimmt das Spiel „keine“ (Mod mp_karten). „Im Spiel testen“ zeigt, wie oft er es schafft.</span></span></div>
<div class="reihe"><label>Höhlen</label><select id="hoehlen" onchange="K.hoehlen=+this.value" title="Anteil großer Höhlen in der Füllung"><option value="0">wie Original (meist Gänge)</option><option value="0.287">mehr Höhlen (wie Kampagne)</option></select></div>
<div class="reihe"><label>Schonzone</label><select id="schonzone" onchange="merken();K.schonzone=+this.value;zeichne()"><option value="-1">wie D.U.</option><option value="0">aus</option><option value="40">klein (40 Felder)</option></select><span class="tip" tabindex="0" translate="no">i<span class="tipbox" translate="yes">Beim Kartenstart entfernt die Mod „Schonzone“ wilde Monster in diesem Umkreis um jede Startbasis (rot gestrichelter Kreis).<br>„aus“ = Monster nahe den Basen bleiben (z. B. Trolle als Absicht der Karte).<br>„wie D.U.“ = es gilt die Einstellung im Modmanager (Standard klein).</span></span></div></div>
<div class="gruppe"><h3>Fels</h3>
<div class="reihe"><label>Rahmen</label><button onclick="neuerRahmen()">Felsrahmen neu</button><button onclick="K.mat=[];zeichne()">entfernen</button></div>
<div class="reihe"><label style="min-width:0;color:var(--text);cursor:pointer"><input type="checkbox" id="felsaus" onchange="felsAusgleich(this.checked)"> Fels-Versatz ausgleichen</label><span class="tip" tabindex="0" translate="no">i<span class="tipbox" translate="yes">Häkchen = Fels liegt im Spiel genau wie gezeichnet.<br>Ohne Häkchen liegt jeder Fels im Spiel 16 Felder weiter rechts/unten und 1 Feld größer (gestrichelt gezeigt); rechter und unterer Rahmen fallen aus der Karte.</span></span></div>
<div class="reihe"><label style="min-width:0;color:var(--text);cursor:pointer"><input type="checkbox" id="enden" onchange="merken();K.enden=this.checked;zeichne();pruefe(true)"> offene Gangenden schließen</label><span class="tip" tabindex="0" translate="no">i<span class="tipbox" translate="yes">Häkchen = freie Ausgänge bekommen beim Speichern ein Endstück (grün gestrichelt). Nur bei Füllung „keine“.<br>Ohne Endstück sieht man an einem freien Ausgang im Spiel ein Loch (schwarz oder Himmel).</span></span></div></div>
<div class="gruppe"><h3>Friedenswand</h3>
<div class="reihe"><label>Friedenszeit</label><input id="ptmin" type="number" min="1" max="1440" step="1" style="width:72px" oninput="ptMinSetzen(this.value)"> min <span class="klein" id="ptzahl"></span><span class="tip" tabindex="0" translate="no">i<span class="tipbox" translate="yes"><ul><li>Nach der Friedenszeit wird die Wand auf allen PCs grabbare Erde; Rahmen und anderer Fels bleiben.</li><li>Empfohlen: 8 Felder dick, von Fels bis Fels, Füllung „keine“.</li><li>Knopf „Friedenswand“ über der Karte: ziehen = neue Wand, Klick auf vorhandenen Fels = markieren/aufheben.</li><li>Gezählt wird Spielzeit: Pause hält sie an, bei Tempo ×4 vergehen 60 min in 15 echten Minuten.</li><li>Gestrichelt = wo der Fels im Spiel wirklich liegt; alle Prüfungen rechnen mit dieser Lage.</li></ul></span></span></div></div>
<!-- 19.12. (Plan 2019 P6/P6b, Nutzer): Grabraster - Ausgänge prüfen/ausrichten, genaue Ausrichtung (1 Feld) -->
<div class="gruppe"><h3>Raster</h3>
<div class="reihe"><label style="min-width:0;color:var(--text);cursor:pointer"><input type="checkbox" id="genau" onchange="zeichne()"> Genaue Ausrichtung (1 Feld)</label><span class="tip" tabindex="0" translate="no">i<span class="tipbox" translate="yes"><ul><li>Aus (Standard): Bausteine rasten wie bisher alle 4 Felder ein.</li><li>An: Bausteine rasten auf jedes Feld ein; Pfeiltasten schieben den gewählten Baustein um 1 Feld (aus: 4 Felder).</li><li>Am gewählten Baustein zeigen kleine Marken die Ausgänge: grün = auf dem Grabraster, rot = daneben.</li></ul></span></span></div>
<div class="reihe"><button onclick="ausgaengePruefen()" title="Prüft, ob alle Ausgänge der Bausteine auf dem Grabraster liegen (Grabmarken sitzen alle 4 Felder). Liegt ein Ausgang daneben, endet der Gang im Spiel versetzt neben der Grabmarkierung.">Ausgänge prüfen</button><button onclick="ausgaengeAusrichten()" title="Schiebt jeden Baustein mit Ausgängen neben dem Grabraster um 1–2 Felder, wo Platz ist (rückgängig mit ↶).">Ausrichten</button><span class="tip" tabindex="0" translate="no">i<span class="tipbox" translate="yes"><ul><li>Grabmarken sitzen alle 4 Felder (wie in allen Original-Karten). Liegt ein Ausgang oben/unten (oder links/rechts) 1–3 Felder neben diesem Raster, endet der Gang im Spiel versetzt.</li><li>Betroffene Ausgänge sind auf der Karte rot markiert, die Liste steht unter „Prüfung“.</li><li>Passiert vor allem bei gespiegelten Bausteinen, die von Hand gesetzt oder verschoben wurden. Die Original-Karten liegen alle auf dem Raster.</li><li>„Ausrichten“ schiebt betroffene Bausteine um 1–2 Felder; passt kein Endstück mehr dazwischen, den Nachbarn mit „Genaue Ausrichtung“ verschieben.</li></ul></span></span></div></div>
<div id="ausgmeld" class="klein"></div>
<div class="gruppe"><h3>Prüfung</h3><div id="pruef" class="klein">–</div></div>
<div class="reihe" style="margin-top:10px"><button onclick="testen()">Im Spiel testen</button><button class="haupt" onclick="speichern()">Speichern</button><span class="tip" tabindex="0" translate="no">i<span class="tipbox" translate="yes"><ul><li>Gespeichert als <b>multi_dm_dre_&lt;name&gt;.tcl</b>; in der Lobby (Map: fest) heißt sie „&lt;Spieler&gt;P &lt;Name&gt;“.</li><li>Nur der Host braucht die Datei.</li><li>„Im Spiel testen“ lässt den echten Kartengenerator 10-mal laufen (Diggles muss laufen).</li></ul></span></span></div>
<div id="meldung" class="klein"></div>
</section></main>
<script>
const $=id=>document.getElementById(id);
/* ⓘ-Tooltips: Kasten fest am Fenster ausrichten, damit ihn die scrollende Spalte nicht abschneidet */
function tipLage(e){const t=e.target.closest&&e.target.closest('.tip');if(!t)return;const b=t.querySelector('.tipbox');if(!b)return;
 requestAnimationFrame(()=>{const r=t.getBoundingClientRect(),h=b.offsetHeight||120,w=b.offsetWidth||270;
  b.style.left=Math.max(8,Math.min(innerWidth-w-8,r.right-w))+'px';let y=r.bottom+6;if(y+h>innerHeight-8)y=Math.max(8,r.top-6-h);b.style.top=y+'px'})}
document.addEventListener('mouseover',tipLage);document.addEventListener('focusin',tipLage);
/* B1 (Nutzer 10.12.): Oberfläche de/en/pl wie im Modmanager. Die Seite ist deutsch geschrieben; bei en/pl ersetzt uebersetzen() Texte, Tooltips
   und Platzhalter über karteneditor/sprache/<l>.json (ganzer Text, sonst Bruchstücke aus "__teile" für zusammengesetzte Meldungen).
   Polnisch ist ungeprüft. */
let SPR='',TX={};
function sprNorm(t){return t.replace(/\s+/g,' ').trim()}
let TXT=null;function txt(t){if(SPR=='de'||!SPR||!t)return t;const n=sprNorm(t);let u=TX[n];
 if(!u&&TX.__teile){if(!TXT)TXT=Object.keys(TX.__teile).sort((a,b)=>b.length-a.length);let v=n,ok=false;
  for(const k of TXT)if(v.includes(k)){v=v.split(k).join('\u0001'+TXT.indexOf(k)+'\u0002');ok=true}
  if(ok)u=v.replace(/\u0001(\d+)\u0002/g,(m,i)=>TX.__teile[TXT[+i]])}
 if(!u)return t;return t.match(/^\s*/)[0]+u+t.match(/\s*$/)[0]}
/* 21.12.: das naechste Element mit translate-Angabe entscheidet (wie in HTML) - sonst blieben die Hinweis-Kaesten (translate="yes" im "i" mit translate="no") deutsch */
function nichtUebers(e){const c=e.closest('[translate]');return !!c&&c.getAttribute('translate')=='no'}
function uebersetzen(root){if(SPR=='de'||!SPR||!root)return;
 if(root.nodeType==3){if(root.parentNode&&root.parentNode.closest&&nichtUebers(root.parentNode))return;const v=root.nodeValue,u=txt(v);if(u!==v)root.nodeValue=u;return}
 if(root.nodeType!=1)return;
 const w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);const L=[];let n;while((n=w.nextNode()))if(!/^(SCRIPT|STYLE|TEXTAREA)$/.test(n.parentNode.nodeName)&&!nichtUebers(n.parentNode))L.push(n);
 for(const n of L){const v=n.nodeValue;if(v&&/[A-Za-zÄÖÜäöüß]/.test(v)){const u=txt(v);if(u!==v)n.nodeValue=u}}
 const els=[root,...root.querySelectorAll('[title],[placeholder]')];for(const el of els)for(const a of ['title','placeholder']){const v=el.getAttribute&&el.getAttribute(a);if(v){const u=txt(v);if(u!==v)el.setAttribute(a,u)}}}
async function spracheStart(){if(!SPR){const n=(navigator.language||'de').toLowerCase();SPR=n.startsWith('de')?'de':n.startsWith('pl')?'pl':'en';
  if(SPR!='de'){try{TX=await (await fetch('/api/texte?l='+SPR)).json()}catch(e){TX={}}}}
 document.documentElement.lang=SPR;if(SPR=='de')return;document.title=txt(document.title);
 uebersetzen(document.body);new MutationObserver(ms=>{for(const m of ms){if(m.type=='characterData')uebersetzen(m.target);else for(const n of m.addedNodes)uebersetzen(n)}}).observe(document.body,{childList:true,subtree:true,characterData:true})}
spracheStart();
const _confirm=window.confirm.bind(window),_prompt=window.prompt.bind(window),_alert=window.alert.bind(window);
window.confirm=m=>_confirm(txt(m));window.prompt=(m,v)=>_prompt(txt(m),v);window.alert=m=>_alert(txt(m));
const WELT={urw:'Urwald',swf:'Metall',kris:'Kristall',lava:'Lava',allg:'Allgemein'},KURZ={Urwald:'urw',Metall:'swf',Kristall:'kris',Lava:'lava'};
const ART={gng:'Gang',gsg:'Gang (breit)',hol:'Höhle',caves:'Höhlensystem',unq:'Besonderes',start:'Startplatz',eigen:'Eigene Bausteine',obj:'Objekte',sonst:'Sonstiges'};
// Objekte (Mod mp_karten): k = Klasse, i = Inhalt (Fass), sp = Besitzer wählbar, g = Gruppe, f = Farbe
const OBJ=[
 {n:'Flaggenpunkt (CTF)',k:'CF_FlagPoint',sp:1,g:'Spielmodus',f:'#e0c34f'},{n:'Abgabepunkt (CTF)',k:'CF_FlagRescuePoint',sp:1,g:'Spielmodus',f:'#e0c34f'},
 {n:'Bombenplatz (Counter)',k:'CS_BombPlace',sp:1,g:'Spielmodus',f:'#e0c34f'},{n:'Geiselpunkt (Counter)',k:'CS_HostagePoint',sp:1,g:'Spielmodus',f:'#e0c34f'},{n:'Rettungszone (Counter)',k:'CS_RescueZone',sp:1,g:'Spielmodus',f:'#e0c34f'},
 ...['Kleiner_Heiltrank','Heiltrank','Grosser_Heiltrank','Unverwundbarkeitstrank','Unsichtbarkeitstrank','Grillpilz','Grillhamster','Schwert','Steinschleuder','Bombe'].map(i=>({n:'Fass: '+i.replace(/_/g,' '),k:'Schatztonne',i:i,g:'Fässer',f:'#b07a3a'})),
 {n:'Fass (leer)',k:'Schatztonne',g:'Fässer',f:'#b07a3a'},{n:'Schatzkiste',k:'Schatzkiste',g:'Fässer',f:'#b07a3a'},
 /* 14.12. (Nutzer): Kampfpuppe - nur mit Mod DreKampfpuppe (ohne ihn legt das Spiel sie nicht an; Protokoll "DRE spaeter") */
 {n:'Fass: Kampfpuppe (Mod Kampfpuppe)',k:'Schatztonne',i:'Kampfpuppe',g:'Fässer',f:'#b07a3a'},
 {n:'Kampfpuppe (Mod Kampfpuppe)',k:'Kampfpuppe',sp:1,g:'Gebäude',f:'#c9a26b'},
 ...['Pilzhut','Stein','Kohle','Eisenerz','Golderz','Kristallerz','Grillpilz','Grillhamster','Heiltrank','Schwert','Schild','Steinschleuder','Bombe','Leiter'].map(k=>({n:k,k:k,g:'Gegenstände',f:'#7fb0e0'})),
 ...['Hamster','Riesenhamster','Spinne','Troll','Drachenbaby','Drache','Raupe','Fresspflanze'].map(k=>({n:k,k:k,g:'Monster',f:'#d9655b'}))];
let objStempel=null;
function objInfo(o){return OBJ.find(d=>d.k==o.k&&(d.i||'')==(o.i||''))||OBJ.find(d=>d.k==o.k)||{n:o.k,k:o.k,g:'?',f:'#ccc'}}
/* 19.12. (Nutzer-Test 09:25): Karten-Objekte (z. B. Fässer mit Heiltrank), die im Rechteck eines Bausteins liegen, wandern beim Verschieben
   mit (Ziehen, Pfeiltasten, Ausrichten) - sonst stecken sie im Spiel in der Erde. Bausteine überlappen nicht, also gehört jedes Objekt höchstens einem. */
function objImBaustein(i){const b=K.bausteine[i],t=info(b.n),r=[];(K.objekte||[]).forEach((o,j)=>{if(o.x>=b.x&&o.x<b.x+t.w&&o.y>=b.y&&o.y<b.y+t.h)r.push(j)});return r}
function objMit(l,dx,dy){l.forEach(j=>{K.objekte[j].x+=dx;K.objekte[j].y+=dy})}
let objZieh=null;
function objBei(x,y){const l=K.objekte||[];for(let i=l.length-1;i>=0;i--){if(Math.abs(l[i].x-x)<=2&&Math.abs(l[i].y-y)<=2)return i}return -1}
const FARBE=['#e05a4f','#4fa3e0','#5fc76a','#e0c34f','#b06fe0','#4fe0d0','#e08f4f','#cccccc'];
let KAT=[],KM={},K=null,M=3,stempel=null,sel=-1,zieh=null,maus=null,VERLAUF=[],fels=false,felsStart=null;
let hwLetzt='';function hilfeWerkzeug(){const a=$('fart')?$('fart').value:'';const w=pt?'pt':fels?'fels':(a=='start'||a=='obj')?a:'bau';if(w==hwLetzt)return;hwLetzt=w;document.querySelectorAll('#hwerkzeug li').forEach(li=>li.classList.toggle('an',li.dataset.w==w))}
function felsModus(an){fels=an===undefined?!fels:an;felsStart=null;if(fels){stempel=null;sel=-1;palette()}else pt=false;$('felsknopf').classList.toggle('haupt',fels&&!pt);$('ptknopf').classList.toggle('haupt',pt);hilfeWerkzeug();zeichne()}
// Friedenswand (Mod pt_wall, 04.12.): K.ptwall = {min, r:[[x,y,b,h],...]}; jedes Rechteck steht auch als Fels [0,x,y,b,h] in K.mat
let pt=false,ptLuecke=null,trennCache={key:'',erg:null};
function felsKnopf(){if(pt){pt=false;felsModus(true)}else felsModus()}
/* 12.12. (Nutzer): Friedenswand automatisch in die Mitte - 12 Felder (3 Raster) breit, über die ganze Karte. Schaltet „Fels-Versatz ausgleichen“
   ein (dann ist die Editor-Lage = Spiel-Lage, die Wand liegt also auch im Spiel genau mittig). */
function ptAuto(r){if(!K)return;const B=12;
 const q0=r=='v'?[0,Math.round(K.w/2-B/2),0,B,K.h]:[0,0,Math.round(K.h/2-B/2),K.w,B];
 if((K.mat||[]).some(m=>m[1]==q0[1]&&m[2]==q0[2]&&m[3]==q0[3]&&m[4]==q0[4])){$('meldung').textContent=txt('Diese Wand gibt es schon.');return}   /* Review 12.12.: kein Doppel */
 if(!K.fels_ausgleich&&(K.mat||[]).length&&!confirm(txt('Damit die Wand im Spiel mittig liegt, wird „Fels-Versatz ausgleichen“ eingeschaltet. Schon gezeichneter Fels liegt dann im Spiel genau wie gezeichnet statt gestrichelt (16 Felder versetzt). Fortfahren?')))return;
 merken();
 if(!K.fels_ausgleich){K.fels_ausgleich=true;$('felsaus').checked=true}   /* sonst läge die Wand im Spiel 16 Felder versetzt (nicht mehr mittig zwischen den Startplätzen) */
 const q=r=='v'?[0,Math.round(K.w/2-B/2),0,B,K.h]:[0,0,Math.round(K.h/2-B/2),K.w,B];
 (K.mat=K.mat||[]).push(q);K.ptwall=K.ptwall||{min:+$('ptmin').value||60,r:[]};K.ptwall.r.push([q[1],q[2],q[3],q[4]]);zeichne()}
function ptModus(an){pt=an===undefined?!pt:an;felsModus(pt)}
function ptListe(){return (K&&K.ptwall&&K.ptwall.r)||[]}
function istPT(r){return r[0]==0&&ptListe().some(q=>q[0]==r[1]&&q[1]==r[2]&&q[2]==r[3]&&q[3]==r[4])}
function ptUmschalten(r){if(r[0]!=0)return;K.ptwall=K.ptwall||{min:60,r:[]};if(istPT(r))K.ptwall.r=K.ptwall.r.filter(q=>!(q[0]==r[1]&&q[1]==r[2]&&q[2]==r[3]&&q[3]==r[4]));else K.ptwall.r.push([r[1],r[2],r[3],r[4]])}
function ptAufraeumen(){if(K&&K.ptwall&&K.ptwall.r)K.ptwall.r=K.ptwall.r.filter(q=>(K.mat||[]).some(r=>r[0]==0&&q[0]==r[1]&&q[1]==r[2]&&q[2]==r[3]&&q[3]==r[4]))}
function ptMinSetzen(v){K.ptwall=K.ptwall||{min:60,r:[]};K.ptwall.min=+v;pruefe()}
// Zellen, die das Spiel für ein mat-Rechteck zeichnet (sm_draw_stone -matlist 16 16 -> FelsZeichnen: x+16 … x+b+16, gekappt auf 0 … Größe-2).
// Mit „Fels-Versatz ausgleichen“ (K.fels_ausgleich) schreibt der Editor {x-16 y-16 b-1 h-1} -> Spiel-Lage = gezeichnet x … x+b-1 (gekappt);
// b oder h ≤ 1 wird dann nicht geschrieben (null).
function spielRechteck(x,y,b,h){if(K.fels_ausgleich){if(b<=1||h<=1)return null;x-=16;y-=16;b-=1;h-=1}const x0=Math.max(0,x+16),y0=Math.max(0,y+16),x1=Math.min(K.w,x+b+18)-2,y1=Math.min(K.h,y+h+18)-2;return x1<x0||y1<y0?null:[x0,y0,x1,y1]}
// Trennt die Friedenswand die Startplätze? Flutfüllung in Spiel-Lage: undurchlässig = Fels aller mat-Rechtecke (Typ 0) und der Kartenrand
// (Vermutung: am äußersten Feld kann man nicht graben); Baustein-Hohlräume bleiben offen, auch unter Fels.
function trennung(){const key=JSON.stringify([K.w,K.h,!!K.fels_ausgleich,K.mat,K.bausteine.map(b=>[b.x,b.y,b.n,spOf(b)]),ptListe()]);if(trennCache.key==key)return trennCache.erg;
 const W=K.w,H=K.h,N=W*H,fest=new Uint8Array(N);
 (K.mat||[]).forEach(r=>{if(r[0]!=0)return;const e=spielRechteck(r[1],r[2],r[3],r[4]);if(!e)return;for(let y=e[1];y<=e[3];y++)for(let x=e[0];x<=e[2];x++)fest[y*W+x]=1});
 K.bausteine.forEach(b=>{const t=info(b.n);if(!t.z)return;for(let y=0;y<t.h;y++)for(let x=0;x<t.w;x++){if(t.z[y*t.w+x]!='2')continue;const gx=b.x+x,gy=b.y+y;if(gx>=0&&gy>=0&&gx<W&&gy<H)fest[gy*W+gx]=0}});
 for(let x=0;x<W;x++){fest[x]=1;fest[(H-1)*W+x]=1}for(let y=0;y<H;y++){fest[y*W]=1;fest[y*W+W-1]=1}
 const seeds=[];K.bausteine.forEach(b=>{const t=info(b.n);if(t.art!='start')return;let s=-1;
  if(t.z)for(let i=0;i<t.z.length&&s<0;i++)if(t.z[i]=='2'){const gx=b.x+i%t.w,gy=b.y+Math.floor(i/t.w);if(gx>0&&gy>0&&gx<W-1&&gy<H-1)s=gy*W+gx}
  if(s<0){const gx=b.x+(t.w>>1),gy=b.y+(t.h>>1);if(gx>0&&gy>0&&gx<W-1&&gy<H-1)s=gy*W+gx}
  if(s>=0)seeds.push({sp:spOf(b),c:s})});
 const geb=new Int32Array(N).fill(-1),von=new Int32Array(N).fill(-1),q=new Int32Array(N),gebiete=[];
 seeds.forEach(sd=>{if(geb[sd.c]>=0){gebiete[geb[sd.c]].sp.push(sd.sp);gebiete[geb[sd.c]].c.push(sd.c);return}const id=gebiete.length;gebiete.push({sp:[sd.sp],c:[sd.c]});
  let a=0,e=0;q[e++]=sd.c;geb[sd.c]=id;while(a<e){const c=q[a++];for(const n of [c-1,c+1,c-W,c+W]){if(n<0||n>=N||fest[n]||geb[n]>=0)continue;geb[n]=id;von[n]=c;q[e++]=n}}});
 let erg=null;ptLuecke=null;const sps=new Set(seeds.map(s=>s.sp));
 if(sps.size>=2){const name=l=>[...new Set(l)].sort((a,b)=>a-b).map(s=>s+1).join(', ');
  if(gebiete.length==1){const g=gebiete[0];const pte=ptListe().map(r=>spielRechteck(r[0],r[1],r[2],r[3])).filter(e=>e);
   let best=null,bd=1e9;for(let c=g.c[g.c.length-1];c>=0;c=von[c]){const x=c%W,y=Math.floor(c/W);pte.forEach(e=>{const d=Math.max(e[0]-x,0,x-e[2])+Math.max(e[1]-y,0,y-e[3]);if(d<bd){bd=d;best=[x,y]}})}
   ptLuecke=best;erg={warn:true,text:'Friedenswand trennt nicht: Spieler '+name(g.sp)+' sind im Spiel ohne Fels miteinander verbunden'+(best?' – Lücke z. B. bei '+best[0]+','+best[1]+' (Spiel-Lage, roter Kreis)':'')}}
  else erg={warn:false,text:'Friedenswand trennt die Spieler sauber: '+gebiete.map(g=>'Spieler '+name(g.sp)).join(' | ')}}
 trennCache={key:key,erg:erg,luecke:ptLuecke};return erg}
/* B5 (Nutzer 10.12.): Fairness und Erreichbarkeit. Erreichbar = ohne Fels (Typ 0, Spiel-Lage) verbunden; die Friedenswand zählt als später
   offen. Je Spieler: Fässer/Objekte im Umkreis von 64 Feldern um den Startplatz und Abstand zum nächsten Startplatz eines anderen Spielers. */
function startMitten(){return K.bausteine.filter(b=>info(b.n).art=='start').map(b=>{const t=info(b.n);return {sp:spOf(b),x:b.x+t.w/2,y:b.y+t.h/2,b:b}})}
function fairness(){const out=[];const st=startMitten();if(st.length<2)return out;const W=K.w,H=K.h,N=W*H,fest=new Uint8Array(N);
 (K.mat||[]).forEach(r=>{if(r[0]!=0||istPT(r))return;const e=spielRechteck(r[1],r[2],r[3],r[4]);if(!e)return;for(let y=e[1];y<=e[3];y++)for(let x=e[0];x<=e[2];x++)fest[y*W+x]=1});
 K.bausteine.forEach(b=>{const t=info(b.n);if(!t.z)return;for(let y=0;y<t.h;y++)for(let x=0;x<t.w;x++){if(t.z[y*t.w+x]!='2')continue;const gx=b.x+x,gy=b.y+y;if(gx>=0&&gy>=0&&gx<W&&gy<H)fest[gy*W+gx]=0}});
 for(let x=0;x<W;x++){fest[x]=1;fest[(H-1)*W+x]=1}for(let y=0;y<H;y++){fest[y*W]=1;fest[y*W+W-1]=1}
 const geb=new Int32Array(N).fill(-1),q=new Int32Array(N);let id=0;const gebVon=[];
 st.forEach(s=>{const c=Math.max(1,Math.min(H-2,Math.round(s.y)))*W+Math.max(1,Math.min(W-2,Math.round(s.x)));if(fest[c]){s.geb=-2;return}
  if(geb[c]<0){let a=0,e=0;q[e++]=c;geb[c]=id;while(a<e){const z=q[a++];for(const n of [z-1,z+1,z-W,z+W]){if(n<0||n>=N||fest[n]||geb[n]>=0)continue;geb[n]=id;q[e++]=n}}id++}s.geb=geb[c]});
 const sps=new Set(st.map(s=>s.sp));
 st.forEach(s=>{if(s.geb==-2){out.push('Startplatz Spieler '+(s.sp+1)+' liegt in Fels');return}
  const andere=st.filter(o=>o.sp!=s.sp);if(andere.length&&!andere.some(o=>o.geb==s.geb))out.push('Startplatz Spieler '+(s.sp+1)+' ist von Fels eingeschlossen – auch nach der Friedenszeit kein Weg zu einem anderen Spieler')});
 const obj=K.objekte||[],zeilen=[];
 [...sps].sort((a,b)=>a-b).forEach(sp=>{const s=st.find(x=>x.sp==sp);let fa=0,ob=0;obj.forEach(o=>{if(Math.hypot(o.x-s.x,o.y-s.y)<=64){if(/^Schatz/.test(o.k))fa++;else ob++}});
  const inh=info(s.b.n).inhalt||{};fa+=inh.Schatztonne||0;   /* 10.12. (W2613): Fässer der Startvorlage selbst mitzählen */
  let d=1e9;st.forEach(o=>{if(o.sp!=sp)d=Math.min(d,Math.hypot(o.x-s.x,o.y-s.y))});zeilen.push({sp:sp,fa:fa,ob:ob,d:Math.round(d),inh:inh})});
 if(zeilen.length>=2){out.push('Fairness: '+zeilen.map(z=>'Spieler '+(z.sp+1)+': '+z.fa+' Fässer, '+z.ob+' Objekte (64 Felder), Gegner '+z.d+' Felder').join(' | '));
  const fa=zeilen.map(z=>z.fa),ob=zeilen.map(z=>z.ob),d=zeilen.map(z=>z.d);
  if(Math.max(...fa)!=Math.min(...fa)||Math.max(...ob)!=Math.min(...ob))out.push('Ungleich: nicht alle Spieler haben gleich viele Fässer/Objekte in der Nähe');
  if(Math.min(...d)>0&&Math.max(...d)>Math.min(...d)*1.15)out.push('Ungleich: Abstände zum nächsten Gegner unterscheiden sich um mehr als 15 %');
  const inhText=i=>Object.keys(i).sort().map(k=>i[k]+' '+k).join(', ')||'nichts';
  if(new Set(zeilen.map(z=>inhText(z.inh))).size>1)out.push('Ungleich: Startvorlagen verschieden ausgestattet – '+zeilen.map(z=>'Spieler '+(z.sp+1)+': '+inhText(z.inh)).join(' | '))}
 return out}
function felsAusgleich(an){merken();K.fels_ausgleich=!!an;$('felsaus').checked=K.fels_ausgleich;zeichne()}
function felsBei(x,y){const m=K.mat||[];for(let i=m.length-1;i>=0;i--){const r=m[i];if(x>=r[1]&&x<r[1]+r[3]&&y>=r[2]&&y<r[2]+r[4])return i}return -1}
function merken(){VERLAUF.push(JSON.stringify(K));if(VERLAUF.length>100)VERLAUF.shift();VOR=[]}
function rueckgaengig(){if(!VERLAUF.length)return;VOR.push(JSON.stringify(K));K=JSON.parse(VERLAUF.pop());sel=-1;mehrLeer();formular();zeichne()}
// B3 (10.12.): Wiederholen (Strg+Y / Strg+Umschalt+Z) – VOR wird bei jeder neuen Änderung (merken) geleert
let VOR=[];function wiederholen(){if(!VOR.length)return;VERLAUF.push(JSON.stringify(K));K=JSON.parse(VOR.pop());sel=-1;mehrLeer();formular();zeichne()}
// B2 (10.12.): ungespeicherte Änderungen – STAND = Karte beim Öffnen/Speichern; Entwurf alle 5 s im Browser (localStorage)
let STAND='';function standMerken(){STAND=K?JSON.stringify(K):''}function geaendert(){return !!K&&JSON.stringify(K)!==STAND}
function verwerfenOk(){return !geaendert()||confirm('Die Karte hat ungespeicherte Änderungen. Verwerfen?')}
window.addEventListener('beforeunload',e=>{if(geaendert()){e.preventDefault();e.returnValue=''}});
setInterval(()=>{try{if(geaendert())localStorage.setItem('dre_ke_entwurf',JSON.stringify({zeit:Date.now(),karte:K}));else localStorage.removeItem('dre_ke_entwurf')}catch(e){}},5000);
function entwurfAnbieten(){let e=null;try{e=JSON.parse(localStorage.getItem('dre_ke_entwurf')||'null')}catch(x){}if(!e||!e.karte)return;
 const z=new Date(e.zeit);if(confirm(txt('Es gibt einen nicht gespeicherten Entwurf')+' „'+(e.karte.titel||'')+'“ ('+z.toLocaleString()+'). '+txt('Wiederherstellen?'))){merken();K=e.karte;sel=-1;formular();einpassen()}
 else localStorage.removeItem('dre_ke_entwurf')}
async function api(p,d){const r=await fetch(p,d?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)}:{});return r.json()}
function esc(t){return String(t??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
function minibild(b,gr){const c=document.createElement('canvas');const s=Math.min(gr/b.w,gr/b.h);c.width=Math.max(4,Math.round(b.w*s));c.height=Math.max(4,Math.round(b.h*s));
 const g=c.getContext('2d');malUmriss(g,b,0,0,s,'#888');return c}
function malUmriss(g,b,ox,oy,s,farbe,alpha){if(!b.z){g.fillStyle=farbe;g.fillRect(ox,oy,b.w*s,b.h*s);return}
 for(let y=0;y<b.h;y++)for(let x=0;x<b.w;x++){const t=b.z[y*b.w+x];if(t=='0')continue;
  g.fillStyle=t=='1'?'#5b5f68':t=='2'?farbe:'#a07a3a';g.fillRect(ox+x*s,oy+y*s,Math.ceil(s),Math.ceil(s))}}
function spOf(b){return b.sp!=null?b.sp:info(b.n).sp}
function naechsterSpieler(ohne){const belegt=new Set(K.bausteine.filter((b,i)=>i!==ohne&&info(b.n).art=='start').map(spOf));for(let s=0;s<8;s++)if(!belegt.has(s))return s;return 0}
function spielerSetzen(s){if(selObj>=0&&K.objekte[selObj]&&objInfo(K.objekte[selObj]).sp){merken();K.objekte[selObj].b=s;zeichne();return}if(sel<0||info(K.bausteine[sel].n).art!='start')return;merken();K.bausteine[sel].sp=s;zeichne()}
function palette(){hilfeWerkzeug();const w=$('fwelt').value,a=$('fart').value,q=$('fsuche').value.toLowerCase();const p=$('palette');p.innerHTML='';const formen=new Set();
 if(a=='obj'){OBJ.filter(o=>!q||o.n.toLowerCase().includes(q)).forEach(o=>{const d=document.createElement('div');d.className='bs'+(objStempel==o?' an':'');
  const c=document.createElement('canvas');c.width=c.height=20;const g=c.getContext('2d');g.fillStyle=o.f;g.beginPath();g.arc(10,10,8,0,7);g.fill();d.appendChild(c);
  const t=document.createElement('div');t.className='t';t.innerHTML=esc(o.n)+'<br><span class="klein">'+esc(o.g)+(o.sp?' · Spieler wählbar':'')+'</span>';d.appendChild(t);
  d.onclick=()=>{objStempel=objStempel==o?null:o;stempel=null;sel=-1;if(fels)felsModus(false);palette();zeichne()};p.appendChild(d)});return}
 KAT.filter(b=>(w=='*'||b.welt==w)&&(a=='*'||(a=='eigen'?!!b.eig:b.art==a))&&(!q||b.n.toLowerCase().includes(q))).filter(b=>{if(b.eig||b.art!='start')return true;if(formen.has(b.form))return false;const mitF=KAT.find(x=>x.form==b.form&&x.art=='start'&&x.feuer);if(mitF&&!b.feuer)return false;formen.add(b.form);return true}).slice(0,400).forEach(b=>{
  const d=document.createElement('div');d.className='bs'+(stempel==b.n?' an':'');d.appendChild(minibild(b,44));
  const t=document.createElement('div');t.className='t';t.innerHTML=(b.eig?'★ '+esc(b.eig):esc(b.art=='start'?b.form:b.n))+'<br><span class="klein">'+b.w+'×'+b.h+(b.eig?' · '+esc(txt('eigener Baustein aus'))+' '+esc(b.basis)+' · '+esc(txt('Rechtsklick = löschen')):b.art=='start'?' · Startplatz, Spieler frei wählbar':'')+'</span>';if(b.eig)d.oncontextmenu=e=>{e.preventDefault();eigenLoeschen(b.eig)};
  d.appendChild(t);d.onclick=()=>{stempel=stempel==b.n?null:b.n;objStempel=null;sel=-1;if(fels)felsModus(false);palette();zeichne()};p.appendChild(d)})}
function neu(frage){if(frage!==false&&!verwerfenOk())return;K={titel:txt('Neue Karte'),spieler:2,w:256,h:256,zone:'Urwald',dichte:0,bausteine:[],mat:[]};api('/api/rahmen',{w:256,h:256}).then(r=>{K.mat=r.mat;VERLAUF=[];VOR=[];standMerken();formular();einpassen()})}
var FUELL_MAX=384;   /* 14.12.: Füllung nur bis Kartengröße 384 (Objekt-Grenze) */
function formular(){$('titel').value=K.titel;$('spieler').value=K.spieler;$('zone').value=K.zone;$('kw').value=K.w;$('kh').value=K.h;
 const ds=$('dichte');if(![...ds.options].some(o=>+o.value==K.dichte))ds.add(new Option('eigene ('+K.dichte+')',K.dichte));ds.value=K.dichte;[...ds.options].forEach(o=>o.disabled=+o.value>0&&Math.max(K.w,K.h)>FUELL_MAX);ds.title=Math.max(K.w,K.h)>FUELL_MAX?txt('Füllung gibt es nur bis Kartengröße '+FUELL_MAX+' (Objekt-Grenze der Engine)'):'';$('hoehlen').value=K.hoehlen>0?'0.287':'0';$('fwelt').value=KURZ[K.zone]||'*';$('ptmin').value=K.ptwall&&K.ptwall.min?K.ptwall.min:60;$('felsaus').checked=!!K.fels_ausgleich;$('enden').checked=K.enden!==false;$('schonzone').value=String(K.schonzone>=0?K.schonzone:-1);if(!$('schonzone').value){$('schonzone').add(new Option('eigene ('+K.schonzone+')',K.schonzone));$('schonzone').value=String(K.schonzone)}palette()}
async function loeschen(){const f=$('karten').value;if(!f)return;if(!f.startsWith('multi_dm_dre_'))return alert('Nur eigene Karten (aus dem Editor) können gelöscht werden.');
 if(!confirm('Karte '+f+' wirklich löschen?'))return;const r=await api('/api/loeschen',{datei:f});$('meldung').innerHTML=r.ok?'<span class="ok">Gelöscht: '+esc(f)+'</span>':'<span class="fehler">'+esc(r.fehler)+'</span>';lade()}
async function meineAuf(){$('mk').style.display='flex';$('mkalle').checked=false;await mkListe()}
async function mkListe(){const r=await api('/api/meine',{});const l=r.karten||[];
 $('mktab').innerHTML=l.length?'<tr class="klein"><th></th><th style="text-align:left">Name</th><th>Spieler</th><th>Datum</th><th>Status</th><th></th></tr>'+l.map(k=>'<tr style="border-top:1px solid var(--rand)"><td>'+(k.mod?'':'<input type="checkbox" class="mkw" value="'+esc(k.datei)+'" data-an="'+(k.an?1:0)+'">')+'</td><td translate="no">'+esc(k.titel)+'</td><td style="text-align:center">'+(k.spieler||'?')+'</td><td style="text-align:center">'+esc(k.zeit)+'</td><td style="text-align:center">'+(k.mod?'<span class="klein" title="Gehört zu einem Mod – an- und ausschalten über den Modmanager">fest (Mod)</span>':k.an?'<span class="ok">an</span>':'<span class="klein">aus</span>')+'</td><td style="text-align:right">'+(k.mod?'':'<button onclick="mkSchaltenEin(\''+esc(k.datei)+'\','+(!k.an)+')">'+(k.an?'Ausschalten':'Einschalten')+'</button> ')+'<button onclick="mkExport(\''+esc(k.datei)+'\')">Exportieren</button></td></tr>').join(''):'<tr><td class="klein">Noch keine eigenen Karten.</td></tr>'}
function mkMarkiert(){return [...document.querySelectorAll('.mkw:checked')]}
async function mkSchaltenEin(f,an){await api('/api/schalten',{dateien:[f],an:an});await mkListe();lade()}
async function mkSchalten(an){const m=mkMarkiert().map(c=>c.value);if(!m.length)return;const r=await api('/api/schalten',{dateien:m,an:an});$('mkmeld').innerHTML='<span class="ok">'+r.anzahl+' Karte(n) '+(an?'eingeschaltet':'ausgeschaltet')+'</span>';await mkListe();lade()}
async function mkLoeschen(){const m=mkMarkiert().filter(c=>c.dataset.an=='0').map(c=>c.value);if(!m.length)return alert('Endgültig löschen geht nur bei ausgeschalteten Karten – erst ausschalten.');
 if(!confirm(m.length+' ausgeschaltete Karte(n) endgültig löschen?'))return;const r=await api('/api/endgueltig',{dateien:m});$('mkmeld').innerHTML='<span class="ok">'+r.anzahl+' Karte(n) gelöscht</span>';await mkListe()}
async function mkExport(f){const r=await api('/api/export',{datei:f});if(!r.ok)return alert(r.fehler);
 const b=new Uint8Array([...r.inhalt].map(c=>c.charCodeAt(0)&255));const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([b],{type:'application/octet-stream'}));a.download=r.datei;document.body.appendChild(a);a.click();a.remove();
 $('mkmeld').innerHTML='<span class="ok">Exportiert: '+esc(r.datei)+' (im Download-Ordner des Browsers)</span>'}
/* B7 (Nutzer 10.12.): Kartenpaket = mehrere Karten in einer Textdatei (Kopfzeile PAKET_KOPF, je Karte "#### KARTE <datei>" + Inhalt).
   Der Import zerlegt Pakete und holt jede Karte einzeln wie beim Einzelimport (mit eigener Rückfrage bei gleichem Namen). */
const PAKET_KOPF='# Diggles-RE Kartenpaket v1',PAKET_TRENN='#### KARTE ';
async function mkPaketExport(){const m=mkMarkiert().map(c=>c.value);if(!m.length)return alert('Bitte erst Karten markieren.');let s=PAKET_KOPF+'\r\n',n=0;
 for(const f of m){const r=await api('/api/export',{datei:f});if(r.ok){s+=PAKET_TRENN+r.datei+'\r\n'+r.inhalt.replace(/\r?\n?$/,'\r\n');n++}}
 const b=new Uint8Array([...s].map(c=>c.charCodeAt(0)&255));const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([b],{type:'application/octet-stream'}));
 const name='kartenpaket_'+n+'_'+new Date().toISOString().slice(0,10)+'.tcl';a.download=name;document.body.appendChild(a);a.click();a.remove();
 $('mkmeld').innerHTML='<span class="ok">Exportiert: '+esc(name)+' ('+n+') (im Download-Ordner des Browsers)</span>'}
async function mkImport(files){const out=[];for(const f of files){const buf=new Uint8Array(await f.arrayBuffer());let t='';for(const x of buf)t+=String.fromCharCode(x);
  const teile=t.startsWith(PAKET_KOPF)?t.split(PAKET_TRENN).slice(1).map(x=>{const i=x.indexOf('\n');return {name:x.slice(0,i).trim(),inhalt:x.slice(i+1)}}):[{name:f.name,inhalt:t}];
  for(const tl of teile){
  let r=await api('/api/import',{name:tl.name,inhalt:tl.inhalt});if(!r.ok&&r.vorhanden&&confirm(r.fehler+' Überschreiben?'))r=await api('/api/import',{name:tl.name,inhalt:tl.inhalt,ueberschreiben:true});
  out.push(r.ok?'<span class="ok">Importiert: '+esc(r.titel)+'</span>':'<span class="fehler">'+esc(tl.name)+': '+esc(r.fehler)+'</span>')}}
 $('mkmeld').innerHTML=out.join('<br>');$('mkdatei').value='';await mkListe();lade()}
async function oeffnen(){const f=$('karten').value;if(!f)return;if(!verwerfenOk()){$('karten').value='';return}const r=await api('/api/oeffnen',{datei:f});if(!r.ok)return alert(r.fehler);
 K=r.karte;VERLAUF=[];VOR=[];if(!K.titel)K.titel=f.replace(/^multi_dm_|\.tcl$/g,'');if(!f.startsWith('multi_dm_dre_')){K.titel+=' (Kopie)';delete K.datei}else K.datei=f;sel=-1;formular();standMerken();einpassen()}
function groesse(){const w=Math.max(96,Math.min(640,Math.round(+$('kw').value/16)*16)),h=Math.max(96,Math.min(640,Math.round(+$('kh').value/16)*16));
 const alt=K.mat.length&&JSON.stringify(K.mat)==JSON.stringify(rahmenJS(K.w,K.h));K.w=w;K.h=h;if(alt)K.mat=rahmenJS(w,h);
 if(+K.dichte>0&&Math.max(w,h)>FUELL_MAX){K.dichte=0;$('meldung').innerHTML='<span class="fehler">Füllung auf „keine“ gestellt: Über '+FUELL_MAX+' Feldern bringt der Kartengenerator mehr Objekte, als die Engine fassen kann (8192).</span>'}formular();zeichne()}
/* 14.12. (Nutzer): Füllung nur bis Kartengröße 384 – der Generator füllt größere Karten fast ganz (riesig 8 600–11 600 Bausteinobjekte, Engine max. 8192) */
function rahmenJS(w,h){return [[0,4,4,w-8,8],[0,4,h-12,w-8,8],[0,4,12,8,h-24],[0,w-12,12,8,h-24]]}
function neuerRahmen(){K.mat=rahmenJS(K.w,K.h);zeichne()}
function einpassen(){const f=$('flaeche');if(!K||!f.clientWidth)return;M=Math.max(1,Math.min(8,Math.min((f.clientWidth-8)/K.w,(f.clientHeight-8)/K.h)));zeichne()}
function startplaetze(){if(!K)return;merken();const w=KURZ[K.zone]||'urw';
 K.bausteine=K.bausteine.filter(b=>info(b.n).art!='start');
 const n=K.spieler,spalten=Math.ceil(n/2),reihen=n>1?2:1;
 const formen=[];KAT.filter(b=>b.art=='start'&&b.welt==w&&b.feuer!==false).forEach(b=>{if(!formen.some(f=>f.form==b.form))formen.push(b)});
 for(let s=0;s<n;s++){if(!formen.length)break;const t=formen[s%formen.length];
  const sx=s%spalten,sy=Math.floor(s/spalten);
  const zx=(K.w-32)*(sx+0.5)/spalten+16,zy=(K.h-32)*(sy+0.5)/reihen+16;
  K.bausteine.push({x:Math.max(16,Math.min(K.w-16-t.w,snap(zx-t.w/2))),y:Math.max(16,Math.min(K.h-16-t.h,snap(zy-t.h/2))),n:t.n,sp:s})}
 sel=-1;zeichne()}
function zoom(f){M=Math.max(1,Math.min(8,M*f));zeichne()}
// P (07.12.): gleiche Regel wie gangenden() in Python - freie Ausgänge (.ent) bekommen ein 4×4-Endstück (gng_021 rechts, 022 links, 023 oben, 024 unten)
function endName(w,s){const f={L:'021',R:'022',O:'024',U:'023'}[s];return w+'_gng_'+f+'_'+(w=='urw'&&f=='023'?'b':'a')}
function gangenden(){const neu=[],hin=[];if(!K||+K.dichte>0||K.enden===false)return{neu,hin};const w=KURZ[K.zone]||'urw',pk={};
 const bl=K.bausteine.map(b=>[b,KM[b.n]]);bl.forEach(([b,t])=>{if(t&&t.e)t.e.forEach(e=>{const k=(b.x*8+e[0])+','+(b.y*8+e[1]);pk[k]=(pk[k]||0)+1})});
 const re=bl.filter(([b,t])=>t).map(([b,t])=>[b.x,b.y,t.w,t.h]),fe=[];(K.mat||[]).forEach(r=>{if(r[0]!=0)return;const f=spielRechteck(r[1],r[2],r[3],r[4]);if(f)fe.push([f[0],f[1],f[2]-f[0]+1,f[3]-f[1]+1])});
 const ue=(a,c)=>a[0]<c[0]+c[2]&&c[0]<a[0]+a[2]&&a[1]<c[1]+c[3]&&c[1]<a[1]+a[3];
 bl.forEach(([b,t])=>{if(!t||!t.e)return;t.e.forEach(([x,y,s])=>{if((pk[(b.x*8+x)+','+(b.y*8+y)]||0)>1)return;const cx=b.x+Math.floor(x/8),cy=b.y+Math.floor(y/8);
  const p={L:[b.x-4,cy-2],R:[b.x+t.w,cy-2],O:[cx-2,b.y-4],U:[cx-2,b.y+t.h]}[s],n=endName(w,s),wo=b.n+' @'+b.x+','+b.y+' Ausgang '+{L:'links',R:'rechts',O:'oben',U:'unten'}[s];
  if(!KM[n]){hin.push(wo+': Endstück '+n+' fehlt');return}const r=[p[0],p[1],4,4];
  if(p[0]<0||p[1]<0||p[0]+4>K.w||p[1]+4>K.h){hin.push(wo+': bleibt offen (Kartenrand)');return}
  if(re.some(q=>ue(r,q))){hin.push(wo+': bleibt offen (anderer Baustein im Weg)');return}
  if(fe.some(q=>ue(r,q))){hin.push(wo+': bleibt offen (Fels im Weg)');return}neu.push({x:p[0],y:p[1],n:n});re.push(r)})});return{neu,hin}}
/* B4 (Nutzer 10.12.): Symmetrie. 'lr' = linke Hälfte nach rechts spiegeln, 'ou' = obere nach unten, 'vier' = beides (oben links in alle Ecken).
   Alles, was ganz in der Ziel-Hälfte liegt, wird ersetzt; was über die Mittellinie reicht (Rahmen, mittige Friedenswand, Mittelhöhle), bleibt
   unverändert. Bausteine kommen an die gespiegelte Stelle, behalten aber ihre Form (das Spiel kann sie nicht spiegeln). Startplätze und
   Objekte mit Besitzer bekommen auf der neuen Seite die nächsten Spielernummern (Spieler s -> s + Anzahl Startplätze der Quellseite). */
/* 13.12. (Plan 1313 P4, Nutzer): Haken „Bausteine mitspiegeln“. Gespiegelte Fassungen erzeugt die Mod formen_gespiegelt_v3 (Templates
   <Name>_dres; Startplätze multi_<welt>_start_<nr>_dres_<sp>, Variante b: _dresb_). Sie stehen in KM, aber nicht in der Bausteinliste. */
let EIG=[];
function eigeneSetzen(l){EIG=l||[];Object.keys(KM).forEach(k=>{if(k.startsWith('eig:'))delete KM[k]});KAT=KAT.filter(b=>!b.eig);
 EIG.forEach(e=>{const g=KM[e.basis];if(!g)return;const n='eig:'+e.name,b=Object.assign({},g,{n,basis:e.basis,eig:e.name,aend:e.aend||[],art:g.art=='start'?'start':'eigen'});KM[n]=b;KAT.push(b)})}
async function eigeneLaden(){try{const r=await (await fetch('/api/eigene')).json();eigeneSetzen(r.eigene);palette()}catch(e){}}
function kampWeg(){if(!LU)return;const b=K.bausteine[LU.i];let n=0;const l=LU.obj.filter(o=>o.c&&!bsGeloescht(o));if(!l.length){$('meldung').textContent=txt('Keine Kampagnen-Objekte in diesem Baustein.');return}
 merken();l.forEach(o=>{b.aend=(b.aend||[]).filter(a=>!(a.a=='del'&&a.k==o.k&&Math.abs(a.x-o.x)<.02&&Math.abs(a.y-o.y)<.02));b.aend.push({a:'del',k:o.k,x:o.x,y:o.y});n++});LU.b=b;
 $('lupebs').checked=true;$('lupeinfo').checked=true;LU.bsel=-1;lupeZeichne();lupePanel();$('meldung').textContent=n+' '+txt('Kampagnen-Objekt(e) entfernt (nur hier; Strg+Z = rückgängig).')}
async function eigenSpeichern(){if(!LU)return;const b=K.bausteine[LU.i];const name=prompt(txt('Name des eigenen Bausteins (das Kampagnen-Original bleibt unverändert):'),b.eig||b.n+' eigen');if(!name)return;
 const vorh=EIG.find(e=>e.name==name.trim());if(vorh&&(vorh.name!=b.eig||vorh.basis!=b.n)&&!confirm(txt('Es gibt schon einen eigenen Baustein mit diesem Namen. Überschreiben?')))return;
 const r=await api('/api/eigene_speichern',{name,basis:b.n,aend:b.aend||[]});if(!r.ok){$('meldung').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>';return}
 b.eig=name.trim();eigeneSetzen(r.eigene);palette();$('lupetitel').textContent=b.eig+' ('+b.n+') @ '+b.x+','+b.y;$('meldung').innerHTML='<span class="ok">'+esc(txt('Eigener Baustein gespeichert:'))+' '+esc(b.eig)+' ('+r.n+' '+esc(txt('Änderung(en)'))+')</span>'}
async function eigenLoeschen(name){if(!confirm(txt('Eigenen Baustein löschen? (Karten, auf denen er schon steht, behalten ihn.)')+' '+name))return;const r=await api('/api/eigene_loeschen',{name});if(r.ok){eigeneSetzen(r.eigene);if(stempel=='eig:'+name)stempel=null;palette()}}
function katSetzen(kat){KM={};kat.forEach(b=>KM[b.n]=b);return kat.filter(b=>!/_dres/.test(b.n))}
function dresName(n){const m=n.match(/^(multi_[a-z]+_start_\d+)_([a-z]+)_(\d+)$/);if(m)return m[2].startsWith('dres')?null:m[1]+'_dres'+(m[2]=='a'?'':m[2])+'_'+m[3];return /_dres$/.test(n)?null:n+'_dres'}
function dresZurueck(n){let m=n.match(/^(multi_[a-z]+_start_\d+)_dres([a-z]*)_(\d+)$/);if(m)return m[1]+'_'+(m[2]||'a')+'_'+m[3];m=n.match(/^(.*)_dres$/);return m?m[1]:null}
function spiegelPartner(n){const z=dresZurueck(n);if(z)return KM[z]?z:null;const d=dresName(n);return d&&KM[d]?d:null}
let SPG_FEHLT=0;
function spiegelnEinmal(ach){const W=K.w,H=K.h,L=ach=='x'?W:H;const mitte=L/2;
 const lage=(a,l)=>a+l<=mitte?'q':a>=mitte?'z':'m';const spg=(a,l)=>L-a-l;
 /* 13.12. (Nutzer: Ausgaenge immer auf dem Grabraster): Graben geht in 2er-Schritten. Ein Baustein behaelt hier seine Form, also muss die
    neue Lage dieselbe Geradheit haben wie die alte, sonst liegen seine Gaenge 1 Zelle (= halber Grabblock) neben dem Raster
    (passiert bei ungerader Kartenbreite/-hoehe oder ungerader Bausteinbreite). Dann 1 Zelle zur Mitte hin bzw. nach innen. */
 const spgB=(a,l)=>{let r=L-a-l;if(((r-a)%2+2)%2){r+=(r-1>=0&&r-1+l<=L)?-1:1}return r};
 const bs=K.bausteine.filter(b=>{const t=info(b.n);return lage(ach=='x'?b.x:b.y,ach=='x'?t.w:t.h)!='z'});
 const quelle=bs.filter(b=>{const t=info(b.n);return lage(ach=='x'?b.x:b.y,ach=='x'?t.w:t.h)=='q'});
 const n=quelle.filter(b=>info(b.n).art=='start').length,sps=new Set(quelle.filter(b=>info(b.n).art=='start').map(spOf));
 const neuSp=s=>s>=0&&sps.has(s)?s+n:s;
 /* echt gespiegelter Baustein (nur links<->rechts): gleiche Formel wie spiegel_alles.py --raster - neue Lage xr so, dass xr + x + w UNGERADE
    ist (sonst liegen die senkrechten Ausgaenge 1 Zelle neben dem Grabraster, Nutzer 13.12.); passt xr-1 nicht, xr+1. */
 const spgE=(a,l)=>{let r=L-a-l;if(((r+a+l)%2+2)%2==0){r+=(r-1>=0)?-1:1;
   /* Review 13.12.: reicht der Baustein bis an die Mittellinie, ueberlappte der Partner bei -1 das Original um 1 Zelle -> +1 (ebenfalls rasterfest) */
   if(r<a+l&&r+l>a&&r+2+l<=L)r+=2}return r};
 const echt=ach=='x'&&$('spgecht')&&$('spgecht').checked;
 /* 18.12. (P13): Deko mit Bezugspunkt ausserhalb der Modellmitte rueckt beim Spiegeln nach (wie pmp_werkzeug.objekte_spiegeln) */
 quelle.forEach(b=>{const t=info(b.n),c={...b};let p=null;
  if(echt){p=spiegelPartner(b.n);if(!p)SPG_FEHLT++}
  if(ach=='x'){if(p){c.n=p;c.x=spgE(b.x,t.w);delete c.eig;delete c.eigsp;if(b.eig)c.eigsp=b.eig;else if(b.eigsp)c.eig=b.eigsp;/* 19.12. (Plan 1919 P11): gespiegelter eigener Baustein merkt sich seinen eigenen Baustein (eigsp) -> 'Baustein auf Original' setzt auf dessen gespiegelten Stand; zurueckgespiegelt wieder eig */if(b.aend)c.aend=spgAend(b.aend,t.w)}else c.x=spgB(b.x,t.w)}else c.y=spgB(b.y,t.h);
  if(t.art=='start')c.sp=neuSp(spOf(b));bs.push(c)});
 K.bausteine=bs;
 const pt=ptListe(),istP=r=>r[0]==0&&pt.some(q=>q[0]==r[1]&&q[1]==r[2]&&q[2]==r[3]&&q[3]==r[4]);const ptNeu=[];
 const mat=(K.mat||[]).filter(r=>lage(ach=='x'?r[1]:r[2],ach=='x'?r[3]:r[4])!='z');
 mat.slice().forEach(r=>{if(lage(ach=='x'?r[1]:r[2],ach=='x'?r[3]:r[4])!='q')return;const c=r.slice();if(ach=='x')c[1]=spg(r[1],r[3]);else c[2]=spg(r[2],r[4]);mat.push(c);if(istP(r))ptNeu.push([c[1],c[2],c[3],c[4]])});
 K.mat=mat;if(K.ptwall&&K.ptwall.r){K.ptwall.r=K.ptwall.r.concat(ptNeu);ptAufraeumen()}
 const ob=(K.objekte||[]).filter(o=>(ach=='x'?o.x:o.y)<=mitte);
 ob.slice().forEach(o=>{const v=ach=='x'?o.x:o.y;if(v>=mitte)return;const c={...o};if(ach=='x')c.x=W-o.x;else c.y=H-o.y;if(objInfo(o).sp&&o.b>=0)c.b=neuSp(o.b);ob.push(c)});
 if(K.objekte)K.objekte=ob;return n}
function spiegeln(art){if(!K||!art)return;merken();let n=0;SPG_FEHLT=0;if(art=='lr'||art=='vier')n+=spiegelnEinmal('x');if(art=='ou'||art=='vier')n+=spiegelnEinmal('y');
 const st=K.bausteine.filter(b=>info(b.n).art=='start').length;if(st>K.spieler&&st<=8){K.spieler=st;formular()}
 sel=-1;selObj=-1;mehrLeer();zeichne();pruefe();$('meldung').textContent=txt('Gespiegelt (Strg+Z = rückgängig).')+(SPG_FEHLT?' '+SPG_FEHLT+' '+txt('Baustein(e) nur verschoben – gespiegelte Fassung fehlt (Mod formen_gespiegelt_v3 anwenden).'):'')}
function info(n){return KM[n]||{n:n,w:8,h:8,z:'',welt:'allg',art:'sonst',sp:-1}}
var SZ_MITTE={};   /* 18.12. (Plan 1819 P14): Mitte der Zwerg-Startpunkte je Start-Baustein, wie DreSchonzone im Spiel rechnet */
function szMitte(n){if(n in SZ_MITTE)return SZ_MITTE[n];SZ_MITTE[n]=null;fetch('/api/baustein?n='+encodeURIComponent(n)).then(r=>r.json()).then(r=>{const q=(r.objekte||[]).filter(o=>o.k=='GnomeStartPoint');SZ_MITTE[n]=q.length?[q.reduce((a,o)=>a+o.x,0)/q.length,q.reduce((a,o)=>a+o.y,0)/q.length]:false;zeichne()}).catch(e=>{SZ_MITTE[n]=false});return null}
function zeichne(){if(!K)return;if(AUSG_SIG!==null&&AUSG_SIG!==ausgSig()){$('ausgmeld').innerHTML='';AUSG_SIG=null}const c=$('kv'),g=c.getContext('2d');c.width=K.w*M;c.height=K.h*M;$('ktitel').innerHTML=esc(txt('Karte:'))+' <span translate="no">'+esc(K.titel||'')+'</span>';
 g.fillStyle='#24211c';g.fillRect(0,0,c.width,c.height);
 g.strokeStyle='rgba(255,255,255,.04)';g.lineWidth=1;for(let x=0;x<=K.w;x+=16){g.beginPath();g.moveTo(x*M+.5,0);g.lineTo(x*M+.5,c.height);g.stroke()}
 for(let y=0;y<=K.h;y+=16){g.beginPath();g.moveTo(0,y*M+.5);g.lineTo(c.width,y*M+.5);g.stroke()}
 g.strokeStyle='rgba(217,164,65,.35)';g.setLineDash([4,4]);g.strokeRect(16*M,16*M,(K.w-32)*M,(K.h-32)*M);g.setLineDash([]);
 (K.mat||[]).forEach(r=>{const ip=istPT(r);g.fillStyle=r[0]==0?(ip?'#6e5a2a':'#3c3f46'):'#4a3d2e';g.fillRect(r[1]*M,r[2]*M,r[3]*M,r[4]*M);
  if(ip){g.save();g.beginPath();g.rect(r[1]*M,r[2]*M,r[3]*M,r[4]*M);g.clip();g.strokeStyle='rgba(230,200,120,.55)';g.lineWidth=1;for(let s=-r[4]*M;s<r[3]*M;s+=6){g.beginPath();g.moveTo(r[1]*M+s,r[2]*M);g.lineTo(r[1]*M+s+r[4]*M,r[2]*M+r[4]*M);g.stroke()}g.restore();
   if(M>=2){g.fillStyle='#f0d890';g.font='bold '+Math.max(9,M*3)+'px system-ui';g.fillText('PT '+((K.ptwall&&K.ptwall.min)||60)+' min',r[1]*M+2,r[2]*M+Math.max(11,M*4))}}});
 if(ptListe().length){g.setLineDash([3,3]);(K.mat||[]).forEach(r=>{if(r[0]!=0)return;const e=spielRechteck(r[1],r[2],r[3],r[4]);if(!e)return;g.strokeStyle=istPT(r)?'#f0c850':'rgba(200,205,215,.6)';g.lineWidth=1;g.strokeRect(e[0]*M+.5,e[1]*M+.5,(e[2]-e[0]+1)*M,(e[3]-e[1]+1)*M)});g.setLineDash([]);
  if(ptLuecke){g.strokeStyle='#ff4040';g.lineWidth=2;g.beginPath();g.arc((ptLuecke[0]+.5)*M,(ptLuecke[1]+.5)*M,Math.max(6,M*3),0,7);g.stroke()}}
 K.bausteine.forEach((b,i)=>{const t=info(b.n);const f=t.art=='start'?FARBE[spOf(b)]||'#fff':t.art=='unq'?'#c89b5a':'#8a7a63';
  malUmriss(g,t,b.x*M,b.y*M,M,f);g.strokeStyle=i==sel?'#d9a441':problemIdx.has(i)?'#d9655b':'rgba(255,255,255,.25)';g.lineWidth=i==sel||problemIdx.has(i)?2:1;
  g.strokeRect(b.x*M+.5,b.y*M+.5,t.w*M,t.h*M);if(t.art=='start'&&M>=2){g.fillStyle='#fff';g.font='bold '+Math.max(10,M*4)+'px system-ui';g.fillText('S'+(spOf(b)+1),b.x*M+3,b.y*M+Math.max(12,M*5))}});
 {const ge=gangenden();g.setLineDash([3,2]);g.strokeStyle='#7fd07f';g.lineWidth=1;ge.neu.forEach(b=>{g.strokeRect(b.x*M+.5,b.y*M+.5,4*M,4*M)});g.setLineDash([])}
 ausgMarken(g);   /* 19.12. (Plan 2019 P6/P6b): Ausgänge grün/rot */
 {const r=K.schonzone>=0?K.schonzone:40;if(r>0){g.setLineDash([6,4]);g.strokeStyle='rgba(240,90,80,.8)';g.lineWidth=1.5;K.bausteine.forEach(b=>{if(!/_start_/.test(b.n))return;const m=szMitte(b.n);if(!m)return;g.beginPath();g.arc((b.x+m[0])*M,(b.y+m[1])*M,r*M,0,7);g.stroke()});g.setLineDash([])}}   /* 18.12. Plan 1819 P14: Schonzone */
 if(stempel&&maus){const t=info(stempel);g.globalAlpha=.5;malUmriss(g,t,maus.x*M,maus.y*M,M,'#d9a441');g.globalAlpha=1}
 (K.objekte||[]).forEach((o,i)=>{const d=objInfo(o);g.fillStyle=d.f;g.beginPath();g.arc(o.x*M,o.y*M,Math.max(4,M*1.6),0,7);g.fill();g.strokeStyle=i===selObj?'#fff':'#000';g.lineWidth=i===selObj?2:1;g.stroke();
  if(M>=2){g.fillStyle='#fff';g.font=Math.max(9,M*3)+'px system-ui';g.fillText((d.sp?'S'+(o.b+1)+' ':'')+d.n.replace(/^Fass: /,'F:'),o.x*M+M*2,o.y*M-M)}});
 if(objStempel&&maus){g.globalAlpha=.6;g.fillStyle=objStempel.f;g.beginPath();g.arc(maus.ox*M,maus.oy*M,Math.max(4,M*1.6),0,7);g.fill();g.globalAlpha=1}
 if(fels&&felsStart&&maus){const r=felsRechteck(felsStart,maus);g.fillStyle='rgba(120,125,135,.7)';g.fillRect(r[1]*M,r[2]*M,r[3]*M,r[4]*M);g.strokeStyle='#d9a441';g.strokeRect(r[1]*M+.5,r[2]*M+.5,r[3]*M,r[4]*M)}
 if(MEHR.b.length||MEHR.o.length){g.strokeStyle='#4fe0d0';g.lineWidth=2;g.setLineDash([4,3]);MEHR.b.forEach(i=>{const b=K.bausteine[i];if(!b)return;const t=info(b.n);g.strokeRect(b.x*M+1,b.y*M+1,t.w*M-2,t.h*M-2)});
  MEHR.o.forEach(i=>{const o=(K.objekte||[])[i];if(o)g.strokeRect(o.x*M-M*2.5,o.y*M-M*2.5,M*5,M*5)});g.setLineDash([]);g.lineWidth=1}
 if(band&&maus&&maus.bx!=null){g.strokeStyle='#4fe0d0';g.setLineDash([6,4]);g.strokeRect(Math.min(band.x,maus.bx)*M,Math.min(band.y,maus.by)*M,Math.abs(maus.bx-band.x)*M,Math.abs(maus.by-band.y)*M);g.setLineDash([])}
 if(LU)lupeZeichne();
 $('auswahl').textContent=sel>=0?K.bausteine[sel].n+' @ '+K.bausteine[sel].x+','+K.bausteine[sel].y:(stempel?'Setzen: '+(info(stempel).art=='start'?info(stempel).form:stempel):'');
 const ss=$('selsp'),istStart=sel>=0&&info(K.bausteine[sel].n).art=='start',istObj=selObj>=0&&K.objekte&&K.objekte[selObj]&&objInfo(K.objekte[selObj]).sp;ss.style.display=istStart||istObj?'':'none';
 if(istStart||istObj){if(ss.options.length!=8)ss.innerHTML=[0,1,2,3,4,5,6,7].map(s=>'<option value="'+s+'">Spieler '+(s+1)+'</option>').join('');ss.value=istObj?K.objekte[selObj].b:spOf(K.bausteine[sel])}
 if(selObj>=0&&K.objekte[selObj])$('auswahl').textContent=objInfo(K.objekte[selObj]).n+' @ '+K.objekte[selObj].x+','+K.objekte[selObj].y;pruefe(true)}
let problemIdx=new Set(),selObj=-1;
/* 19.12. (Plan 2019 P6, Nutzer): Ausgänge auf dem Grabraster. Zwerge graben in 2er-Schritten (Zellpaare ungerade/gerade). Regel, belegt an allen
   14 Original-Mehrspielerkarten (790 Ausgänge oben/unten und 2334 links/rechts, ausnahmslos): Rand des Ausgangs = Lage + .ent-Wert/8 (bei *_dres
   oben/unten schon +1, siehe ent_lesen in Python) ist ≡ 2 mod 4 (19.12. 09:30 korrigiert: vorher nur „gerade“ geprüft - Nutzer-Grabmarken im Spiel bei x 545/549,
   is_dig_marked; Original-Karten 788 von 788 Ausgängen ≡ 2 mod 4; Troll Raid x 525+23 = 548 ≡ 0 lag 2 Felder neben der Grabmarke). Gleiche Regel in Python (ausgaenge_neben_raster, Warnung beim Speichern). */
function ausgLage(b){const t=info(b.n),r=[];(t.e||[]).forEach(([x,y,s])=>{if(x%8||y%8)return;const ou=s=='O'||s=='U',v=ou?b.x+x/8:b.y+y/8;
 const rr=(((v-2)%4)+4)%4;r.push({s:s,ou:ou,r:rr,ok:rr==0,px:ou?v:(s=='L'?b.x:b.x+t.w),py:ou?(s=='O'?b.y:b.y+t.h):v})});return r}
/* Verschiebung je Rest (Rand-2) mod 4: 1 -> -1 (sonst +3), 2 -> ±2, 3 -> +1 (sonst -3); Ausgänge einer Richtung mit verschiedenem Rest = mix */
const AUSG_SCHUB={0:[0],1:[-1,3],2:[-2,2],3:[1,-3]};
function ausgFalsch(){const l=[];if(!K)return l;K.bausteine.forEach((b,i)=>{const a=ausgLage(b),f=a.filter(e=>!e.ok);if(!f.length)return;
 const rx=new Set(a.filter(e=>e.ou).map(e=>e.r)),ry=new Set(a.filter(e=>!e.ou).map(e=>e.r)),mix=rx.size>1||ry.size>1;
 l.push({i:i,b:b,f:f,x:f.some(e=>e.ou),y:f.some(e=>!e.ou),dxs:rx.size==1?AUSG_SCHUB[[...rx][0]]:[0],dys:ry.size==1?AUSG_SCHUB[[...ry][0]]:[0],mix:mix})});return l}
function ausgMarken(g){const zeig=new Set(ausgFalsch().map(f=>f.i));if(sel>=0)zeig.add(sel);if(zieh)zeig.add(zieh.i);const s=Math.max(3,M*1.5);
 zeig.forEach(i=>{const b=K.bausteine[i];if(!b)return;ausgLage(b).forEach(e=>{if(e.ok&&i!==sel&&!(zieh&&zieh.i===i))return;g.fillStyle=e.ok?'#5fd35f':'#ff4040';
  if(e.ou)g.fillRect((e.px-1)*M,e.py*M-s/2,2*M,s);else g.fillRect(e.px*M-s/2,(e.py-1)*M,s,2*M)})})}
/* 19.12. (Nutzer-Test 09:07): Rückmeldung direkt unter den Knöpfen (grün = alles ok, rot = falsche Ausgänge); verschwindet, sobald sich ein
   Baustein bewegt (ausgSig in zeichne), damit keine veraltete Meldung stehen bleibt. */
let AUSG_SIG=null;function ausgSig(){return K?K.bausteine.map(b=>b.n+'@'+b.x+','+b.y).join('|'):''}
function ausgMeld(gut,text){$('ausgmeld').innerHTML='<span class="'+(gut?'ok':'fehler')+'">'+esc(text)+'</span>';AUSG_SIG=ausgSig()}
function ausgaengePruefen(){if(!K)return;const l=ausgFalsch();let n=0;K.bausteine.forEach(b=>{n+=ausgLage(b).length});
 if(l.length)ausgMeld(false,'✘ '+l.length+' '+txt('Baustein(e) mit Ausgängen neben dem Grabraster (rot markiert):')+' '+l.map(f=>f.b.n+' @'+f.b.x+','+f.b.y).join(', ')+'. '+txt('„Ausrichten“ schiebt sie um 1–2 Felder.'));
 else ausgMeld(true,txt('Alle Ausgänge liegen auf dem Grabraster')+' ('+n+') ✔');zeichne()}
/* Endstücke (gng_021-024), die an einem Ausgang des Bausteins hängen (von Hand gesetzt oder gespiegelt; die automatischen lässt das Öffnen weg),
   wandern mit ihm mit und zählen nicht als Hindernis. */
const ENDST=/_gng_02[1-4]_[ab](_dres)?$/;
function ausgAnhang(i){const b=K.bausteine[i],t=info(b.n),pk=new Set((t.e||[]).map(e=>(b.x*8+e[0])+','+(b.y*8+e[1])));const r=[];
 K.bausteine.forEach((c,j)=>{if(j==i||!ENDST.test(c.n))return;if((info(c.n).e||[]).some(e=>pk.has((c.x*8+e[0])+','+(c.y*8+e[1]))))r.push(j)});return r}
/* Automatische Endstücke als Bausteine (Karte vor dem 19.12. geöffnet, z. B. wiederhergestellter Entwurf): gleiche Regel wie enden_entfernen in
   Python - Endstück-Form der Kartenwelt genau an der Stelle, die gangenden() für einen Ausgang setzen würde. Ausrichten entfernt sie (entstehen
   beim Speichern neu), sonst blockieren sie das Verschieben. */
function endenAuto(){if(!K||+K.dichte>0||K.enden===false)return [];const w=KURZ[K.zone]||'urw',nm={};['L','R','O','U'].forEach(s=>{nm[endName(w,s)]=s});
 const pk={};K.bausteine.forEach((b,i)=>{(info(b.n).e||[]).forEach(e=>{const k=(b.x*8+e[0])+','+(b.y*8+e[1]);(pk[k]=pk[k]||[]).push(i)})});
 const weg=[];K.bausteine.forEach((b,i)=>{if(!(b.n in nm))return;(info(b.n).e||[]).forEach(e=>{const k=(b.x*8+e[0])+','+(b.y*8+e[1]),l=(pk[k]||[]).filter(j=>j!=i);
  if(l.length!=1)return;const a=K.bausteine[l[0]];if(a.n in nm)return;const ta=info(a.n);
  (ta.e||[]).forEach(([ax,ay,s2])=>{if((a.x*8+ax)+','+(a.y*8+ay)!=k||endName(w,s2)!=b.n)return;const cx=a.x+Math.floor(ax/8),cy=a.y+Math.floor(ay/8);
   const p={L:[a.x-4,cy-2],R:[a.x+ta.w,cy-2],O:[cx-2,a.y-4],U:[cx-2,a.y+ta.h]}[s2];if(p[0]==b.x&&p[1]==b.y&&!weg.includes(i))weg.push(i)})})});return weg}
function ausgaengeAusrichten(){if(!K)return;if(!ausgFalsch().length){ausgaengePruefen();return}merken();const ok=[],nein=[];
 const ea=endenAuto();if(ea.length){K.bausteine=K.bausteine.filter((b,i)=>!ea.includes(i));sel=-1;mehrLeer()}
 let l=ausgFalsch();const h0=gangenden().hin.length;
 const haupt=l.filter(f=>!ENDST.test(f.b.n)),anh=new Map(haupt.map(f=>[f.i,ausgAnhang(f.i)])),mit=new Set([].concat(...anh.values()));
 l=haupt.concat(l.filter(f=>ENDST.test(f.b.n)&&!mit.has(f.i)));
 const ue=(i,x,y,frei)=>{const t=info(K.bausteine[i].n);if(x<0||y<0||x+t.w>K.w||y+t.h>K.h)return true;
  return K.bausteine.some((c,j)=>{if(j==i||frei.includes(j))return false;const u=info(c.n);return x<c.x+u.w&&c.x<x+t.w&&y<c.y+u.h&&c.y<y+t.h})};
 const schieb=(l2,dx,dy)=>l2.forEach(j=>{K.bausteine[j].x+=dx;K.bausteine[j].y+=dy});
 l.forEach(f=>{const b=f.b,wo=b.n+' @'+b.x+','+b.y,a=anh.get(f.i)||[];if(f.mix){nein.push(wo);return}let best=null;
  for(const dx of f.dxs)for(const dy of f.dys){if(ue(f.i,b.x+dx,b.y+dy,a)||a.some(j=>ue(j,K.bausteine[j].x+dx,K.bausteine[j].y+dy,[f.i,...a])))continue;
   schieb([f.i,...a],dx,dy);const h=gangenden().hin.length;if(!best||h<best.h)best={dx:dx,dy:dy,h:h};schieb([f.i,...a],-dx,-dy)}
  if(!best){nein.push(wo);return}objMit([...new Set([f.i,...a].reduce((s,j)=>s.concat(objImBaustein(j)),[]))],best.dx,best.dy);schieb([f.i,...a],best.dx,best.dy);ok.push(b.n+' → '+b.x+','+b.y+(a.length?' (+'+a.length+' '+txt('Endstück(e)')+')':''))});
 if(!ok.length&&!ea.length)VERLAUF.pop();
 const rest=ausgFalsch().length,eng=ok.length&&gangenden().hin.length>h0;
 ausgMeld(!nein.length&&!rest&&!eng,(ea.length?ea.length+' '+txt('automatische Endstück(e) entfernt (entstehen beim Speichern neu).')+' ':'')+(ok.length?ok.length+' '+txt('Baustein(e) verschoben (rückgängig mit ↶):')+' '+ok.join(', ')+'. ':'')+(nein.length?nein.length+' '+txt('Baustein(e) nicht verschoben (kein Platz oder Ausgänge in beide Richtungen falsch):')+' '+nein.join(', ')+'. ':'')
  +(eng?txt('Danach bleibt an einem Ausgang kein Platz für das Endstück (siehe Prüfung) – den Nachbarbaustein mit „Genaue Ausrichtung“ wegschieben.'):'')
  +(!nein.length&&!rest&&!eng?txt('Alle Ausgänge liegen auf dem Grabraster')+' ✔':''));
 zeichne()}
/* 19.12. (Nutzer-Test 09:07): Hinweise, die im Spiel einen echten Fehler bedeuten (Gang bleibt offen, Ausgang neben dem Grabraster, Fels
   weggelassen), rot statt grau - die übrigen (Mods nötig, Endstücke gesetzt) bleiben normale Hinweise. */
const WARN_ROT=/offen \((anderer|Kartenrand|Fels)|neben dem Grabraster|fehlt im Spiel$|weggelassen$|kein Rechteck übrig/;
function warnLi(x){return '<li'+(WARN_ROT.test(x)?' class="fehler"':'')+'>'+esc(x)+'</li>'}
function pruefe(still){if(!K)return;const p=[],warn=[],gut=[];problemIdx=new Set();const bs=K.bausteine;
 const starts={};bs.forEach((b,i)=>{const t=info(b.n);if(t.art=='start'){const sp=spOf(b);(starts[sp]=starts[sp]||[]).push(i);if(t.feuer===false)warn.push(b.n+': Diese Startplatz-Variante hat im Original keine Feuerstelle – sie wird im Spiel per Mod (mp_karten) ergänzt');if(t.welt!=KURZ[K.zone])warn.push(b.n+': Startplatz einer anderen Welt')}
  if(!KM[b.n])p.push(b.n+': unbekannter Baustein');
  if(b.x<0||b.y<0||b.x+t.w>K.w||b.y+t.h>K.h){p.push(b.n+' @'+b.x+','+b.y+': ragt über den Kartenrand');problemIdx.add(i)}
  else if(b.x<16||b.y<16||b.x+t.w>K.w-16||b.y+t.h>K.h-16)warn.push(b.n+' @'+b.x+','+b.y+': näher als 16 Felder am Rand (Generator-Bereich)')});
 for(let s=0;s<K.spieler;s++){const l=starts[s]||[];if(!l.length)p.push('Startplatz für Spieler '+(s+1)+' fehlt');if(l.length>1){p.push('Spieler '+(s+1)+' hat '+l.length+' Startplätze');l.forEach(i=>problemIdx.add(i))}}
 Object.keys(starts).forEach(s=>{if(+s>=K.spieler)warn.push('Startplatz für Spieler '+(+s+1)+' – die Karte ist aber für '+K.spieler+' Spieler')});
 (K.objekte||[]).forEach(o=>{if(!bs.some(b=>{const t=info(b.n);return o.x>=b.x&&o.x<b.x+t.w&&o.y>=b.y&&o.y<b.y+t.h}))warn.push(objInfo(o).n+' @'+o.x+','+o.y+': liegt in keinem Baustein (steckt dann in der Erde)')});
 bs.forEach((b,i)=>{const t=info(b.n);(K.mat||[]).forEach(r=>{const f=spielRechteck(r[1],r[2],r[3],r[4]);if(f&&b.x<=f[2]&&f[0]<b.x+t.w&&b.y<=f[3]&&f[1]<b.y+t.h)warn.push(b.n+' @'+b.x+','+b.y+': liegt teilweise unter Fels – die Höhle bleibt offen, nur ihre Erdränder werden Fels')})});
 ptAufraeumen();const ptl=ptListe();ptLuecke=null;$('ptzahl').textContent=ptl.length?ptl.length+' Friedenswand-Rechteck(e)':'keine Friedenswand';
 if(+K.dichte>0&&Math.max(K.w,K.h)>FUELL_MAX)p.push('Füllung gibt es nur bis Kartengröße '+FUELL_MAX+' – größere Karten mit Füllung übersteigen die Objekt-Grenze der Engine (8192). Füllung „keine“ wählen oder die Karte verkleinern');
 if(ptl.length){if(+K.dichte>0)p.push('Friedenswand nur mit Füllung „keine“ – Zufallshöhlen und -gänge des Generators können die Wand durchbrechen');
  const mn=+K.ptwall.min;if(!(mn>=1&&mn<=1440))p.push('Friedenszeit muss zwischen 1 und 1440 Minuten liegen');
  ptl.forEach(q=>{const e=spielRechteck(q[0],q[1],q[2],q[3]),wo='Friedenswand @'+q[0]+','+q[1];if(!e){p.push(wo+': liegt im Spiel außerhalb der Karte');return}
   /* Plan 1212 Punkt 8 (Nutzer 10.12.): rot nur, wenn Höhlenfelder eines Bausteins wirklich unter der Wand liegen (kein Rand mehr – passt zu
      gangenden(), das Endstücke bis an den Fels setzt); nur angrenzend = keine Meldung */
   bs.forEach((b,i)=>{const t=info(b.n);if(!(e[0]<b.x+t.w&&b.x<=e[2]&&e[1]<b.y+t.h&&b.y<=e[3]))return;
    let unter=!t.z;if(t.z)for(let y=Math.max(e[1],b.y);y<=Math.min(e[3],b.y+t.h-1)&&!unter;y++)for(let x=Math.max(e[0],b.x);x<=Math.min(e[2],b.x+t.w-1);x++)if(t.z[(y-b.y)*t.w+(x-b.x)]!='0'){unter=true;break}
    if(unter){p.push(wo+' liegt über '+b.n+' @'+b.x+','+b.y+' – die Höhle darunter bliebe offen');problemIdx.add(i)}});
   /* „berührt anderen Fels“ nicht beim Kartenrahmen (die Wand soll in den Rahmen reichen), nur bei anderem Fels */
   const rahmen=f=>((f[0]<=24||f[2]>=K.w-25)&&f[3]-f[1]>=K.h/2)||((f[1]<=24||f[3]>=K.h-25)&&f[2]-f[0]>=K.w/2);   // Rand-Streifen (auch ohne Fels-Versatz-Ausgleich, dann 16 weiter innen)
   (K.mat||[]).forEach(r=>{if(r[0]!=0||istPT(r))return;const f=spielRechteck(r[1],r[2],r[3],r[4]);if(f&&!rahmen(f)&&f[0]<=e[2]&&e[0]<=f[2]&&f[1]<=e[3]&&e[1]<=f[3])warn.push(wo+' berührt Fels @'+r[1]+','+r[2]+' – der bleibt Fels')});
   if(Math.min(q[2],q[3])<8)warn.push(wo+': nur '+Math.min(q[2],q[3])+' Felder dick – empfohlen 8 (Fernkampf durch dünne Wände ungeprüft)')});
  const tr=trennung();ptLuecke=trennCache.luecke||null;if(tr){if(tr.warn)warn.push(tr.text);else gut.push(tr.text)}
  if(!K.fels_ausgleich)warn.push('Friedenswand: Der Fels liegt im Spiel 16 Felder weiter rechts/unten (gestrichelt) – Abhilfe: Häkchen „Fels-Versatz ausgleichen“.')}
 if(K.fels_ausgleich)(K.mat||[]).forEach(r=>{if(r[3]<=1||r[4]<=1)warn.push('Fels @'+r[1]+','+r[2]+': nur 1 Feld breit/hoch – wird mit „Fels-Versatz ausgleichen“ nicht gespeichert')});
 for(let i=0;i<bs.length;i++){const a=info(bs[i].n);for(let j=i+1;j<bs.length;j++){const b=info(bs[j].n);
  if(bs[i].x<bs[j].x+b.w&&bs[j].x<bs[i].x+a.w&&bs[i].y<bs[j].y+b.h&&bs[j].y<bs[i].y+a.h){p.push(bs[i].n+' und '+bs[j].n+' überlappen');problemIdx.add(i);problemIdx.add(j)}}}
 fairness().forEach(x=>warn.push(x));
 ausgFalsch().forEach(f=>warn.push(f.b.n+' @'+f.b.x+','+f.b.y+': '+f.f.length+' Ausgang/Ausgänge neben dem Grabraster – Knopf „Ausrichten“ (Raster)'));
 {const ge=gangenden();if(ge.neu.length)warn.push(ge.neu.length+' offene Gangende(n) – werden beim Speichern mit Endstücken geschlossen (grün gestrichelt)');ge.hin.forEach(x=>warn.push(x))}
 $('pruef').innerHTML=(gut.length?gut.map(x=>'<div class="ok">✔ '+esc(x)+'</div>').join(''):'')+(p.length?'<span class="fehler">'+p.length+' Problem(e):</span><ul>'+p.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>':'<div class="ok">Keine Probleme gefunden.</div>')+
  (warn.length?'<span class="klein">Hinweise:</span><ul>'+warn.map(warnLi).join('')+'</ul>':'')+'<div class="klein">'+bs.length+' Bausteine, '+(K.objekte||[]).length+' Objekte</div>';
 if(!still)zeichne();return p}
function zellenUeberlapp(pa,a,pb,b){if(!a.z||!b.z)return true;const x0=Math.max(pa.x,pb.x),x1=Math.min(pa.x+a.w,pb.x+b.w),y0=Math.max(pa.y,pb.y),y1=Math.min(pa.y+a.h,pb.y+b.h);
 for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++)if(a.z[(y-pa.y)*a.w+(x-pa.x)]!='0'&&b.z[(y-pb.y)*b.w+(x-pb.x)]!='0')return true;return false}
/* B6 (Nutzer 10.12.): Mehrfachauswahl – auf freier Fläche ein Rahmen ziehen wählt Bausteine (Mitte im Rahmen) und Objekte; gemeinsam ziehen,
   Strg+C / Strg+V (Einfügen an der Maus, Startplätze bekommen freie Spielernummern), Entf löscht, Esc hebt auf. Alles mit Rückgängig. */
let MEHR={b:[],o:[]},band=null,gruppe=null,ABLAGE=null;
function mehrLeer(){MEHR={b:[],o:[]}}
function mehrAus(x0,y0,x1,y1){const a=Math.min(x0,x1),b=Math.max(x0,x1),c=Math.min(y0,y1),d=Math.max(y0,y1);mehrLeer();
 K.bausteine.forEach((bs,i)=>{const t=info(bs.n),mx=bs.x+t.w/2,my=bs.y+t.h/2;if(mx>=a&&mx<=b&&my>=c&&my<=d)MEHR.b.push(i)});
 (K.objekte||[]).forEach((o,i)=>{if(o.x>=a&&o.x<=b&&o.y>=c&&o.y<=d)MEHR.o.push(i)})}
function mehrLoeschen(){if(!MEHR.b.length&&!MEHR.o.length)return false;merken();const sb=new Set(MEHR.b),so=new Set(MEHR.o);
 K.bausteine=K.bausteine.filter((b,i)=>!sb.has(i));if(K.objekte)K.objekte=K.objekte.filter((o,i)=>!so.has(i));mehrLeer();sel=-1;selObj=-1;zeichne();return true}
function mehrKopieren(){if(!MEHR.b.length&&!MEHR.o.length)return false;ABLAGE={b:MEHR.b.map(i=>JSON.parse(JSON.stringify(K.bausteine[i]))),o:MEHR.o.map(i=>JSON.parse(JSON.stringify(K.objekte[i])))};
 $('meldung').textContent=txt('Kopiert:')+' '+ABLAGE.b.length+' / '+ABLAGE.o.length;return true}
function mehrEinfuegen(){if(!ABLAGE)return;merken();const xs=ABLAGE.b.map(b=>b.x).concat(ABLAGE.o.map(o=>o.x)),ys=ABLAGE.b.map(b=>b.y).concat(ABLAGE.o.map(o=>o.y));
 const x0=Math.min(...xs),y0=Math.min(...ys);let dx=16,dy=16;if(maus&&maus.bx!=null){dx=snap(maus.bx-x0);dy=snap(maus.by-y0)}
 mehrLeer();ABLAGE.b.forEach(b=>{const c={...b,x:b.x+dx,y:b.y+dy};if(info(b.n).art=='start')c.sp=naechsterSpieler();K.bausteine.push(c);MEHR.b.push(K.bausteine.length-1)});
 K.objekte=K.objekte||[];ABLAGE.o.forEach(o=>{K.objekte.push({...o,x:o.x+dx,y:o.y+dy});MEHR.o.push(K.objekte.length-1)});sel=-1;selObj=-1;zeichne()}
function trefferBei(x,y){for(let i=K.bausteine.length-1;i>=0;i--){const b=K.bausteine[i],t=info(b.n);if(x>=b.x&&x<b.x+t.w&&y>=b.y&&y<b.y+t.h)return i}return -1}
/* ---- 12.12. (Plan 1312 E2): Baustein-Lupe - Doppelklick auf einen Baustein: groß, mit den Objekten des Bausteins (grau, aus der
   Baustein-Tcl) und den Karten-Objekten (Mod mp_karten), die man hier auf Viertelfelder genau setzt und verschiebt. */
let LU=null;
const OBJ_NAMEN={Kampfpuppe:'Kampfpuppe',Trainingspuppe:'Trainingspuppe',GnomeStartPoint:'Zwerg-Start',CF_FlagPoint:'Flaggenpunkt (CTF)',CF_FlagRescuePoint:'Abgabepunkt (CTF)',Schatztonne:'Fass',Schatzkiste:'Kiste',Pilzstamm:'Pilzstamm',Grillpilz:'Grillpilz',Feuerstelle:'Feuerstelle'};
function objName(k){return txt(OBJ_NAMEN[k]||(OBJ.find(d=>d.k==k&&!d.i)||{}).n||k.replace(/_/g,' '))}
async function lupeAuf(i){const b=K.bausteine[i];if(!b)return;const t=info(b.n);
 LU={i,b,t,R:4,obj:[],zieh:-1,sel:-1,bsel:-1,bzieh:null,S:Math.max(4,Math.floor(Math.min((innerWidth*.94-260)/(t.w+8),(innerHeight*.88-140)/(t.h+8),32)))};
 if(!FASSINH)fetch('/api/fass_inhalte').then(r=>r.json()).then(r=>{FASSINH=r.klassen||[];if(LU)lupePanel()}).catch(e=>{});
 $('lupetitel').textContent=(b.eig?b.eig+' ('+b.n+')':b.n)+' @ '+b.x+','+b.y+' ('+t.w+'×'+t.h+')';
 const s=$('lupeobj');if(!s.options.length){let h='<option value="">'+esc(txt('– Objekt wählen –'))+'</option>',gr='';
  OBJ.forEach((d,j)=>{if(d.g!=gr){if(gr)h+='</optgroup>';gr=d.g;h+='<optgroup label="'+esc(txt(gr))+'">'}h+='<option value="'+j+'">'+esc(txt(d.n))+'</option>'});s.innerHTML=h+'</optgroup>'}
 $('lupe').style.display='flex';lupeZeichne();lupePanel();
 try{const r=await (await fetch('/api/baustein?n='+encodeURIComponent(b.n))).json();if(LU&&LU.b===b){LU.obj=r.objekte||[];lupeZeichne();lupePanel()}}catch(e){}}
function lupeZu(){$('lupe').style.display='none';LU=null;zeichne()}
/* ---- Stufe 2 (E3): Baustein-Objekte ändern. b.aend = [{a:'del'|'mov'|'info'|'neu', k, x, y (Lage im Baustein), nx/ny, v:{schlüssel:wert}, z, r, b, p}]
   -> Kartendatei set dre_bs_aend (Mod baustein_aend v1: während apply_level fängt "new" die Objekte ab, auf Host und Mitspielern gleich). */
let BSKL={};
function bsAn(){return LU&&$('lupebs').checked}
/* Plan 1414 C1: Klassen-Paare _l/_r tauschen wie pmp_werkzeug.PAARE_LR (gleiche Liste) */
const PAARE_LR=['Dummy_Boden_lava_vampy','Dummy_Kris_glassplitter','Dummy_Kris_uv','Dummy_Kris_wand','Dummy_Lava_wand_vampy','Dummy_Multi_Kris_r9_wand','Dummy_Obw_rasen','Dummy_Wand_met_blau','Dummy_Wand_verlies','Info_Coll'];
function spgK(k){const e=k.slice(-2);return (e=='_l'||e=='_r')&&PAARE_LR.includes(k.slice(0,-2))?k.slice(0,-2)+(e=='_l'?'_r':'_l'):k}
function bsAend(o){return (LU.b.aend||[]).filter(a=>a.a!='neu'&&a.k==o.k&&Math.abs(a.x-o.x)<.02&&Math.abs(a.y-o.y)<.02)}
function bsSetz(o,typ,werte,ohne){if(!ohne)merken();const b=K.bausteine[LU.i];b.aend=(b.aend||[]).filter(a=>!(a.a==typ&&a.a!='neu'&&a.k==o.k&&Math.abs(a.x-o.x)<.02&&Math.abs(a.y-o.y)<.02));
 if(werte)b.aend.push(Object.assign({a:typ,k:o.k,x:o.x,y:o.y},werte));if(!b.aend.length)delete b.aend;LU.b=b}
function bsLage(o){const m=bsAend(o).find(a=>a.a=='mov');return m?{x:m.nx,y:m.ny}:{x:o.x,y:o.y}}
function bsGeloescht(o){return bsAend(o).some(a=>a.a=='del')}
function bsInfo(o){const d={};String(o.i||'').replace(/\{([A-Za-z_]+) (-?[\d.]+)\}/g,(m,k,v)=>{d[k]=v});const i=bsAend(o).find(a=>a.a=='info');if(i)Object.assign(d,i.v);return d}
function bsListe(){/* Baustein-Objekte + neue (als Pseudo-Objekte mit neu=Index) */const l=LU.obj.map((o,j)=>Object.assign({},o,{j}));(LU.b.aend||[]).forEach((a,n)=>{if(a.a=='neu')l.push({k:a.k,x:a.x,y:a.y,z:a.z,a:(BSKL[a.k]||{}).a||'spiel',neu:n,i:Object.entries(a.v||{}).map(([k,v])=>'{'+k+' '+v+'}').join(' ')})});return l}
function bsSichtbar(o){return (o.a!='info'||$('lupeinfo').checked)&&((o.a!='deko'&&o.a!='licht')||$('lupedeko').checked)}
/* 18.12. (Plan 1819 P10): Fässer/Kisten immer bearbeitbar; Inhalt = was takeitems.tcl 0,2 s nach dem Aufbau einsammelt (Kasten ±0,32/±0,32/±0,64,
   ohne Pilz). Er wird mit dem Fass gelöscht, ersetzt und verschoben. Übereinanderliegende Objekte: nochmal klicken = nächstes. */
const FASS=new Set(['Schatztonne','Schatzkiste']);let FASSINH=null;let DEKOM={};fetch('/api/deko_mitte').then(r=>r.json()).then(r=>{DEKOM=r.klassen||{}}).catch(e=>{});
function bsBearb(o){return !!o&&(bsAn()||FASS.has(o.k))}
function fassKarte(){const BL=bsListe(),inh=new Set(),f=[];
 BL.forEach((o,n)=>{if(!FASS.has(o.k))return;const q=o.neu!=null?o:bsLage(o),z=o.z||0,orig=[],neu=[];
  BL.forEach((c,m)=>{if(m==n||FASS.has(c.k)||c.k=='Pilz'||(c.a!='spiel'&&c.a!='start'))return;
   if(c.neu==null){if(o.neu==null&&Math.abs(c.x-o.x)<=.32&&Math.abs(c.y-o.y)<=.32&&Math.abs((c.z||0)-z)<=.64){orig.push(m);inh.add(m)}}
   else if(Math.abs(c.x-q.x)<=.32&&Math.abs(c.y-q.y)<=.32&&Math.abs((c.z||0)-z)<=.64){neu.push(m);inh.add(m)}});
  f.push({n,o,q,orig,neu})});return {f,inh}}
function fassGrp(l){const g=[];l.forEach(c=>{const e=g.find(e=>e[0].k==c.k&&Math.abs(e[0].x-c.x)<.02&&Math.abs(e[0].y-c.y)<.02);if(e)e[1]++;else g.push([c,1])});return g}
function fassText(e){const BL=bsListe(),z={};e.orig.forEach(m=>{const c=BL[m];if(!bsGeloescht(c))z[c.k]=(z[c.k]||0)+1});e.neu.forEach(m=>{const c=BL[m];z[c.k]=(z[c.k]||0)+1});
 const t=Object.entries(z).map(([k,n])=>objName(k)+(n>1?' ×'+n:''));return t.length?t.join(', '):txt('leer')}
function fassNeuWeg(e){const BL=bsListe(),b=K.bausteine[LU.i];e.neu.map(m=>BL[m].neu).sort((x,y)=>y-x).forEach(i=>b.aend.splice(i,1));if(b.aend&&!b.aend.length)delete b.aend}
function fassWeg(e){merken();const BL=bsListe(),b=K.bausteine[LU.i];
 if(e.o.neu!=null){[e.o.neu,...e.neu.map(m=>BL[m].neu)].sort((x,y)=>y-x).forEach(i=>b.aend.splice(i,1));if(!b.aend.length)delete b.aend;LU.bsel=-1}
 else{const weg=!bsGeloescht(e.o),og=fassGrp(e.orig.map(m=>BL[m]));if(weg)fassNeuWeg(e);bsSetz(e.o,'del',weg?{}:null,1);og.forEach(([c,n])=>bsSetz(c,'del',weg?{n}:null,1))}
 LU.b=K.bausteine[LU.i];lupeZeichne();lupePanel()}
function fassFuellen(e,kl,anz){merken();const BL=bsListe(),og=fassGrp(e.orig.map(m=>BL[m]));fassNeuWeg(e);og.forEach(([c,n])=>bsSetz(c,'del',{n},1));
 const b=K.bausteine[LU.i];b.aend=b.aend||[];for(let i=0;i<anz;i++)b.aend.push({a:'neu',k:kl,x:e.q.x,y:e.q.y,z:e.o.z||10,r:[0,0,0],b:-1,p:true,v:{lock:'1'}});
 if(!b.aend.length)delete b.aend;LU.b=b;lupeZeichne();lupePanel()}
function fassOrig(e){merken();const BL=bsListe(),og=fassGrp(e.orig.map(m=>BL[m]));fassNeuWeg(e);og.forEach(([c])=>{bsSetz(c,'del',null,1);bsSetz(c,'mov',null,1)});
 if(e.o.neu==null){bsSetz(e.o,'del',null,1);bsSetz(e.o,'mov',null,1)}LU.b=K.bausteine[LU.i];lupeZeichne();lupePanel()}
function fassAkt(){const o=bsListe()[LU.bsel];return o&&FASS.has(o.k)?fassKarte().f.find(e=>e.n==LU.bsel):null}
function fassSetzen(){const e=fassAkt();if(!e)return;const kl=$('fasskl').value,anz=Math.max(0,Math.min(9,parseInt($('fassanz').value)||0));fassFuellen(e,kl,kl?anz:0)}
function fassOptionen(sel){let h='<option value="">'+esc(txt('leer'))+'</option>';(FASSINH||[]).forEach(e=>{h+='<option value="'+esc(e.k)+'"'+(e.k==sel?' selected':'')+'>'+esc(objName(e.k))+(objName(e.k)!=e.k.replace(/_/g,' ')?' ['+esc(e.k)+']':'')+'</option>'});return h}
function fassWahl(n){LU.bsel=n;LU.sel=-1;lupeZeichne();lupePanel()}
function lupeSeite(){const d=$('lupeseite');if(!LU){d.innerHTML='';return}const F=fassKarte().f;
 let h='<b>'+esc(txt('Fässer & Kisten'))+' ('+F.length+')</b>';if(!F.length)h+='<div style="opacity:.8">'+esc(txt('keine in diesem Baustein'))+'</div>';
 F.forEach((e,i)=>{const weg=e.o.neu==null&&bsGeloescht(e.o),an=e.n===LU.bsel;h+='<div onclick="fassWahl('+e.n+')" style="cursor:pointer;padding:3px 5px;margin-top:3px;border-radius:4px;border:1px solid '+(an?'var(--akzent)':'rgba(255,255,255,.12)')+';'+(weg?'text-decoration:line-through;opacity:.55;':'')+'">'
  +(i+1)+'. '+esc(objName(e.o.k))+(e.o.neu!=null?' ('+esc(txt('neu'))+')':'')+'<br><span style="opacity:.85">'+esc(fassText(e))+'</span></div>'});d.innerHTML=h}
function bsKand(p){const lx=p.x-LU.b.x,ly=p.y-LU.b.y,r=Math.max(.5,7/LU.S),L=[],inh=fassKarte().inh;
 bsListe().forEach((o,n)=>{if(!bsSichtbar(o)||!bsBearb(o)||inh.has(n))return;const q=o.neu!=null?o:bsLage(o);if(Math.abs(q.x-lx)<=r&&Math.abs(q.y-ly)<=r)L.push([Math.abs(q.x-lx)+Math.abs(q.y-ly),n])});
 return L.sort((a,b)=>a[0]-b[0]).map(e=>e[1])}
function bsBei(p,zyk){const L=bsKand(p);if(!L.length)return -1;const i=L.indexOf(LU.bsel);
 if(i>=0&&(!zyk||L.length<2))return L[i];if(zyk&&i>=0&&LU.zyk&&Math.abs(LU.zyk.x-p.x)<.6&&Math.abs(LU.zyk.y-p.y)<.6)return L[(i+1)%L.length];return L[0]}
/* Objekt-Aenderungen mitspiegeln: x -> w - x, Drehung 2./3. Wert negiert (pmp_werkzeug.objekte_spiegeln) */
function dekoDx(k,r){const m=DEKOM[k];if(!m)return 0;const b=r?+r[1]||0:0,cc=r?+r[2]||0:0;return 2*m[0]*Math.cos(b)*Math.cos(cc)}
function spgAend(l,w){return l.map(a=>{const q=JSON.parse(JSON.stringify(a));q.x=+(w-a.x-dekoDx(a.k,a.r)).toFixed(4);if(a.k)q.k=spgK(a.k);if(a.nx!=null)q.nx=+(w-a.nx-dekoDx(a.k,a.r)).toFixed(4);if(a.r)q.r=[a.r[0],-a.r[1]||0,-a.r[2]||0];return q})}
function bsAllesOrig(){if(!LU)return;const b=K.bausteine[LU.i],e=b.eig?KM['eig:'+b.eig]:(b.eigsp?KM['eig:'+b.eigsp]:null),ziel=e&&e.aend&&e.aend.length?(b.eig?JSON.parse(JSON.stringify(e.aend)):spgAend(e.aend,LU.t.w)):null;if(JSON.stringify(b.aend||null)==JSON.stringify(ziel)){$('meldung').textContent=txt('Dieser Baustein ist schon im Original.');return}if(!confirm(txt('Alle Änderungen an diesem Baustein zurücksetzen?')))return;merken();if(ziel)b.aend=ziel;else delete b.aend;LU.sel=-1;LU.bsel=-1;LU.b=b;lupeZeichne();lupePanel();$('meldung').textContent=txt('Baustein auf Original zurückgesetzt.')}
function lupeRueck(){rueckgaengig();if(LU){LU.sel=-1;LU.bsel=-1;LU.b=K.bausteine[LU.i]||LU.b;lupeZeichne();lupePanel()}}
function lupeVor(){wiederholen();if(LU){LU.sel=-1;LU.bsel=-1;LU.b=K.bausteine[LU.i]||LU.b;lupeZeichne();lupePanel()}}
async function bsKlassen(){const w=KURZ[K.zone]||'urw';if(BSKL._w==w)return;try{const r=await (await fetch('/api/bs_klassen?welt='+w)).json();BSKL={_w:w};(r.klassen||[]).forEach(e=>BSKL[e.k]=e);
 const s=$('lupeneu');let h='<option value="">'+esc(txt('+ Baustein-Objekt hinzufügen …'))+'</option>',gr='';const G={spiel:'Spielobjekte',start:'Spielobjekte',licht:'Licht',deko:'Deko'};
 (r.klassen||[]).forEach(e=>{const g=G[e.a]||'Deko';if(g!=gr){if(gr)h+='</optgroup>';gr=g;h+='<optgroup label="'+esc(txt(g))+'">'}h+='<option value="'+esc(e.k)+'">'+esc(objName(e.k))+(objName(e.k)!=e.k.replace(/_/g,' ')?' ['+esc(e.k)+']':'')+' ('+e.n+')</option>'});s.innerHTML=h+'</optgroup>'}catch(e){}}
/* 19.12. (Plan 1919 P12): Zusatzwerte lesbar. Schatzbuch (misc_items.tcl Editor_Set_Info): Liste {Schlüssel Punkte}, das Spiel wählt
   zufällig einen Eintrag; Zeichen 4–6 des Schlüssels = Fähigkeit; gültig nur mit Farbe: alle Fähigkeiten positiv, Stimmung auch negativ
   ("Hit" = Gesundheit hat keine Farbe -> ungültig, daher nicht angeboten). Ändern = ein einziger Eintrag (zweites Editor_Set_Info ersetzt alles). */
const INFO_NAMEN={aggr:'Angriffslust (0–1)',age:'Alter'};
const SB_FAEH=[['exp_F_Defense','Verteidigung'],['exp_F_Kungfu','Kung-Fu'],['exp_F_Ballistic','Schusswaffen'],['exp_F_Twohanded','Zweihandkampf'],['exp_F_Sword','Schwertkampf'],['exp_Energie','Alchemie'],['atr_Mood','Stimmung'],['exp_Metall','Metalle'],['atr_ExpMax','Gehirngröße'],['exp_Stein','Steine'],['exp_Transport','Transport'],['exp_Service','Service'],['exp_Holz','Holz'],['exp_Nahrung','Nahrung']];
function sbName(k){const f=SB_FAEH.find(x=>x[0]==k);return f?txt(f[1]):k}
function sbFeld(o,d){const orig={};String(o.i||'').replace(/\{([A-Za-z_]+) (-?[\d.]+)\}/g,(m,k,v)=>{orig[k]=v});
 const ae=o.neu!=null?(LU.b.aend[o.neu].v||{}):((bsAend(o).find(a=>a.a=='info')||{}).v||null);const e=Object.entries(ae||orig);
 const k0=e.length?e[0][0]:'exp_Nahrung',p0=e.length?e[0][1]:'0.05';
 let h=' <label style="min-width:0">'+esc(txt('Fähigkeit'))+' <select id="sbk" onchange="sbSetzen()">'+(!ae&&e.length>1?'<option value="">'+esc(txt('zufällig (Original)'))+'</option>':'')
  +SB_FAEH.map(f=>'<option value="'+f[0]+'"'+((ae||e.length==1)&&f[0]==k0?' selected':'')+'>'+esc(txt(f[1]))+'</option>').join('')+'</select></label>'
  +' <label style="min-width:0" title="'+esc(txt('Erfahrungspunkte, z. B. 0,05; negativ nur bei Stimmung (schlechtes Buch)'))+'">'+esc(txt('Punkte'))+' <input id="sbp" type="number" step="0.01" value="'+esc(p0)+'" style="width:76px" onchange="sbSetzen()"></label>';
 if(!ae&&e.length>1)h+=' <span class="klein">'+esc(txt('zufällig aus:'))+' '+esc(e.map(([k,v])=>sbName(k)+' '+v).join(', '))+'</span>';
 return h}
function sbSetzen(){const o=bsListe()[LU.bsel];if(!o)return;const k=$('sbk').value;let p=+$('sbp').value;if(!k)return;
 if(k!='atr_Mood'&&p<0)p=-p;const v={[k]:String(p)};
 if(o.neu!=null){merken();K.bausteine[LU.i].aend[o.neu].v=v}
 else{const orig={};String(o.i||'').replace(/\{([A-Za-z_]+) (-?[\d.]+)\}/g,(m,kk,vv)=>{orig[kk]=vv});const gleich=Object.keys(orig).length==1&&orig[k]===String(p);bsSetz(o,'info',gleich?null:{v})}
 lupeZeichne();lupePanel()}
function lupePanel(){const P=$('lupepanel');$('lupeneu').style.display=bsAn()?'':'none';$('lupehinw1').style.display=bsAn()?'none':'';$('lupehinw2').style.display=bsAn()?'':'none';if(bsAn())bsKlassen();lupeSeite();
 const o=LU.bsel>=0?bsListe()[LU.bsel]:null;if(!bsBearb(o)){P.innerHTML='';return}
 if(FASS.has(o.k)){const e=fassAkt();if(!e){P.innerHTML='';return}const weg=o.neu==null&&bsGeloescht(o),geae=e.neu.length||e.orig.some(m=>bsAend(bsListe()[m]).length)||(o.neu==null&&bsAend(o).length);
  P.innerHTML='<b translate="no">'+esc(objName(o.k))+' '+(fassKarte().f.findIndex(f=>f.n==e.n)+1)+'</b> · '+esc(txt('Inhalt:'))+' <span translate="no">'+esc(fassText(e))+'</span>'
   +(weg?'':' · <select id="fasskl" style="max-width:190px">'+fassOptionen((bsListe()[(e.neu.concat(e.orig))[0]]||{}).k)+'</select> × <input id="fassanz" type="number" min="1" max="9" value="1" style="width:44px"> <button onclick="fassSetzen()">'+esc(txt('Inhalt setzen'))+'</button>')
   +' <button onclick="fassWeg(fassAkt())">'+esc(txt(weg?'Wiederherstellen':'Löschen (mit Inhalt)'))+'</button>'+(geae&&o.neu==null?' <button onclick="fassOrig(fassAkt())">'+esc(txt('Original'))+'</button>':'');return}
 const d=o.neu!=null?(LU.b.aend[o.neu].v||{}):bsInfo(o);
 let h='<b translate="no">'+esc(objName(o.k))+'</b>';
 if(o.k=='Schatzbuch')h+=sbFeld(o,d);
 else Object.entries(d).forEach(([k,v])=>{if(!/^-?[\d.]+$/.test(v))return;
  if(k=='lock')h+=' <label style="min-width:0" title="'+esc(txt('Zwerge sammeln es nicht automatisch ein'))+'"><input data-k="lock" type="checkbox"'+(+v?' checked':'')+' onchange="bsWert(this)"> '+esc(txt('gesperrt (Zwerge sammeln es nicht automatisch)'))+'</label>';
  else h+=' <label style="min-width:0">'+esc(INFO_NAMEN[k]?txt(INFO_NAMEN[k]):k)+' <input data-k="'+esc(k)+'" type="number" step="any" value="'+esc(v)+'" style="width:64px" onchange="bsWert(this)"></label>'});
 if(o.neu!=null)h+=' <button onclick="bsWeg()">'+esc(txt('Entfernen'))+'</button>';else{h+=' <button onclick="bsWeg()">'+esc(txt(bsGeloescht(o)?'Wiederherstellen':'Löschen'))+'</button>';if(bsAend(o).length)h+=' <button onclick="bsZurueck()">'+esc(txt('Original'))+'</button>'}
 P.innerHTML=h}
function bsWert(inp){const o=bsListe()[LU.bsel];if(!o)return;const k=inp.dataset.k,v=inp.type=='checkbox'?(inp.checked?'1':'0'):String(+inp.value);if(o.neu!=null){merken();const a=K.bausteine[LU.i].aend[o.neu];a.v=Object.assign({},a.v,{[k]:v})}
 else{const alt=bsAend(o).find(a=>a.a=='info'),v0=Object.assign({},alt?alt.v:{},{[k]:v});const orig={};String(o.i||'').replace(/\{([A-Za-z_]+) (-?[\d.]+)\}/g,(m,kk,vv)=>{orig[kk]=vv});Object.keys(v0).forEach(kk=>{if(orig[kk]===v0[kk])delete v0[kk]});bsSetz(o,'info',Object.keys(v0).length?{v:v0}:null)}
 lupeZeichne();lupePanel()}
function bsWeg(){const o=bsListe()[LU.bsel];if(!o)return;if(FASS.has(o.k)){const e=fassAkt();if(e)fassWeg(e);return}
 if(o.neu==null&&!bsGeloescht(o)){const n=LU.obj.filter(c=>c.k==o.k&&Math.abs(c.x-o.x)<.02&&Math.abs(c.y-o.y)<.02).length;bsSetz(o,'del',n>1?{n}:{});lupeZeichne();lupePanel();return}
 if(o.neu!=null){merken();K.bausteine[LU.i].aend.splice(o.neu,1);if(!K.bausteine[LU.i].aend.length)delete K.bausteine[LU.i].aend;LU.bsel=-1}else bsSetz(o,'del',bsGeloescht(o)?null:{});lupeZeichne();lupePanel()}
function bsZurueck(){const o=bsListe()[LU.bsel];if(!o||o.neu!=null)return;merken();const b=K.bausteine[LU.i];b.aend=(b.aend||[]).filter(a=>!(a.a!='neu'&&a.k==o.k&&Math.abs(a.x-o.x)<.02&&Math.abs(a.y-o.y)<.02));if(!b.aend.length)delete b.aend;lupeZeichne();lupePanel()}
function lupeZeichne(){if(!LU)return;LU.b=K.bausteine[LU.i]||LU.b;const b=LU.b,t=LU.t,S=LU.S,R=LU.R,c=$('lc'),g=c.getContext('2d');
 c.width=(t.w+2*R)*S;c.height=(t.h+2*R)*S;g.fillStyle='#24211c';g.fillRect(0,0,c.width,c.height);
 K.bausteine.forEach((o,j)=>{if(j==LU.i)return;const u=info(o.n),ox=(o.x-b.x+R)*S,oy=(o.y-b.y+R)*S;if(ox>c.width||oy>c.height||ox+u.w*S<0||oy+u.h*S<0)return;g.globalAlpha=.35;malUmriss(g,u,ox,oy,S,'#8a7a63');g.globalAlpha=1});
 malUmriss(g,t,R*S,R*S,S,t.art=='start'?FARBE[spOf(b)]||'#fff':'#8a7a63');
 for(let x=0;x<=t.w+2*R;x++){g.strokeStyle=(x-R)%4==0?'rgba(255,255,255,.13)':'rgba(255,255,255,.04)';if(S<8&&(x-R)%4)continue;g.beginPath();g.moveTo(x*S+.5,0);g.lineTo(x*S+.5,c.height);g.stroke()}
 for(let y=0;y<=t.h+2*R;y++){g.strokeStyle=(y-R)%4==0?'rgba(255,255,255,.13)':'rgba(255,255,255,.04)';if(S<8&&(y-R)%4)continue;g.beginPath();g.moveTo(0,y*S+.5);g.lineTo(c.width,y*S+.5);g.stroke()}
 g.strokeStyle='rgba(217,164,65,.85)';g.strokeRect(R*S+.5,R*S+.5,t.w*S,t.h*S);
 const deko=$('lupedeko').checked,mk=$('lupeinfo').checked,fs=Math.max(10,Math.min(13,S*.8));
 const BL=bsListe(),FK=fassKarte();BL.forEach((o,n)=>{if(o.a=='info'&&!mk)return;if((o.a=='deko'||o.a=='licht')&&!deko)return;if(FK.inh.has(n))return;const q=o.neu!=null?o:bsLage(o),x=(q.x+R)*S,y=(q.y+R)*S;
  if(o.neu==null&&(q.x!=o.x||q.y!=o.y)){g.strokeStyle='rgba(255,210,90,.7)';g.setLineDash([3,3]);g.beginPath();g.moveTo((o.x+R)*S,(o.y+R)*S);g.lineTo(x,y);g.stroke();g.setLineDash([])}
  const weg=o.neu==null&&bsGeloescht(o),geaendert=o.neu==null&&bsAend(o).some(a=>a.a=='info');if(weg)g.globalAlpha=.35;
  const gross=o.a=='spiel'||o.a=='start'||bsAn();
  if(gross){const r=Math.max(4,S*(o.a=='spiel'||o.a=='start'?.45:.3));g.fillStyle=o.neu!=null?'rgba(120,220,130,.95)':o.a=='spiel'||o.a=='start'?'rgba(205,205,205,.9)':o.a=='licht'?'rgba(255,220,120,.8)':'rgba(170,170,170,.7)';g.strokeStyle=n===LU.bsel?'#fff':'#000';g.lineWidth=n===LU.bsel?2.5:1;g.beginPath();g.moveTo(x,y-r);g.lineTo(x+r,y);g.lineTo(x,y+r);g.lineTo(x-r,y);g.closePath();g.fill();g.stroke();g.lineWidth=1;
   if(geaendert){g.fillStyle='#ffd25a';g.beginPath();g.arc(x+r,y-r,3,0,7);g.fill()}}
  else{g.fillStyle=o.a=='licht'?'rgba(255,220,120,.6)':o.a=='info'?'rgba(120,200,255,.6)':'rgba(170,170,170,.4)';g.fillRect(x-2,y-2,4,4)}
  if(weg){g.globalAlpha=1;g.beginPath();g.moveTo(x-6,y-6);g.lineTo(x+6,y+6);g.moveTo(x+6,y-6);g.lineTo(x-6,y+6);g.strokeStyle='#000';g.lineWidth=5;g.stroke();g.strokeStyle='#fff';g.lineWidth=2;g.stroke();g.lineWidth=1}});
 /* Beschriftung: nahe Objekte (< 2 Felder) als eine Liste "Klasse ×n" über der Gruppe, mit dunklem Kasten */
 if(S>=6){const gr=[];BL.forEach((o,n)=>{if(o.a!='spiel'&&o.a!='start')return;if(o.neu==null&&bsGeloescht(o))return;if(FK.inh.has(n))return;const q=o.neu!=null?o:bsLage(o);let c=gr.find(c=>Math.abs(c.x-q.x)<2&&Math.abs(c.y-q.y)<2);if(!c){c={x:q.x,y:q.y,n:{}};gr.push(c)}
  const fi=FASS.has(o.k)?FK.f.findIndex(e=>e.n==n):-1,nm=fi>=0?'\u0001'+objName(o.k)+' '+(fi+1)+': '+fassText(FK.f[fi]):o.k;c.n[nm]=(c.n[nm]||0)+1});
  g.font=fs+'px system-ui';const kaesten=[];gr.sort((a,b)=>a.y-b.y||a.x-b.x).forEach(c=>{const z=Object.entries(c.n).map(([k,n])=>k[0]=='\u0001'?k.slice(1):objName(k)+(n>1?' ×'+n:''));const zz=z.length>5?z.slice(0,4).concat(['+'+(z.length-4)]):z;
   const w=Math.max(...zz.map(t=>g.measureText(t).width))+8,h=zz.length*(fs+2)+4,ax=(c.x+R)*S,ay=(c.y+R)*S;let x=Math.max(2,Math.min(ax-w/2,(t.w+2*R)*S-w-2)),y=ay-Math.max(6,S*.6)-h;
   /* Kästen nicht übereinander: so lange nach oben (am oberen Rand: nach unten) schieben, bis frei */
   const ueber=(y)=>kaesten.some(q=>x<q[0]+q[2]&&q[0]<x+w&&y<q[1]+q[3]&&q[1]<y+h),H=(t.h+2*R)*S,ob=y,un=ay+Math.max(6,S*.6);
   for(let d=0;d<80;d++){const a=ob-d*6,b=un+d*6;if(a>=2&&!ueber(a)){y=a;break}if(b+h<=H-2&&!ueber(b)){y=b;break}}
   kaesten.push([x,y,w,h]);if(Math.abs(y+h-ay)>S){g.strokeStyle='rgba(230,230,230,.35)';g.beginPath();g.moveTo(ax,ay);g.lineTo(Math.max(x,Math.min(ax,x+w)),y<ay?y+h:y);g.stroke()}
   g.fillStyle='rgba(15,15,18,.78)';g.fillRect(x,y,w,h);g.fillStyle='rgba(230,230,230,.95)';zz.forEach((t,i)=>g.fillText(t,x+4,y+2+(i+1)*(fs+2)-3))})}
 (K.objekte||[]).forEach((o,j)=>{const x=(o.x-b.x+R)*S,y=(o.y-b.y+R)*S;if(x<-S||y<-S||x>c.width+S||y>c.height+S)return;const d=objInfo(o);
  g.fillStyle=d.f;g.beginPath();g.arc(x,y,Math.max(5,S*.55),0,7);g.fill();g.strokeStyle=j===LU.sel?'#fff':'#000';g.lineWidth=j===LU.sel?2:1;g.stroke();g.lineWidth=1;
  g.fillStyle='#fff';g.font='bold '+Math.max(10,Math.min(14,S*.9))+'px system-ui';g.fillText((d.sp?'S'+(o.b+1)+' ':'')+txt(d.n).replace(/^(Fass|Barrel|Beczka): /,'F:'),x+Math.max(6,S*.7),y+Math.max(10,S*.9))})}
function lupePos(e){const r=$('lc').getBoundingClientRect(),q=v=>Math.round(v*4)/4;return{x:q((e.clientX-r.left)/LU.S-LU.R+LU.b.x),y:q((e.clientY-r.top)/LU.S-LU.R+LU.b.y)}}
function lupeObjBei(p){const l=K.objekte||[],r=Math.max(.6,8/LU.S);for(let j=l.length-1;j>=0;j--)if(Math.abs(l[j].x-p.x)<=r&&Math.abs(l[j].y-p.y)<=r)return j;return -1}
$('lc').addEventListener('mousedown',e=>{if(!LU||e.button!=0)return;const p=lupePos(e),j=lupeObjBei(p);
 if(j>=0){merken();LU.sel=j;LU.zieh=j;LU.bsel=-1;lupeZeichne();lupePanel();return}
 {const n=bsBei(p,true);if(n>=0){LU.bsel=n;LU.zyk={x:p.x,y:p.y};LU.bzieh={n,x:p.x,y:p.y,erst:true};LU.sel=-1;lupeZeichne();lupePanel();return}}
 if(!bsAn()&&LU.bsel>=0){LU.bsel=-1;lupeZeichne();lupePanel()}
 if(bsAn()){
  const kl=$('lupeneu').value;if(kl){const e2=BSKL[kl]||{};merken();const b=K.bausteine[LU.i];(b.aend=b.aend||[]).push({a:'neu',k:kl,x:p.x-b.x,y:p.y-b.y,z:e2.z||10,r:[0,0,0],b:-1,p:!!e2.p,v:(()=>{const d={};String(e2.i||'').replace(/\{([A-Za-z_]+) (-?[\d.]+)\}/g,(m,k,v)=>{d[k]=v});return d})()});LU.b=b;LU.bsel=bsListe().length-1;lupeZeichne();lupePanel();return}
  LU.bsel=-1;lupePanel()}
 const v=$('lupeobj').value;if(v==='')return;const d=OBJ[+v];merken();
 (K.objekte=K.objekte||[]).push({k:d.k,x:p.x,y:p.y,b:d.sp?(LU.t.art=='start'?spOf(LU.b):0):-1,i:d.i||''});LU.sel=K.objekte.length-1;lupeZeichne()});
$('lc').addEventListener('mousemove',e=>{if(!LU)return;const p=lupePos(e);let h='';
 if(LU.zieh>=0&&K.objekte[LU.zieh]){K.objekte[LU.zieh].x=p.x;K.objekte[LU.zieh].y=p.y;lupeZeichne()}
 else if(LU.bzieh&&(p.x!=LU.bzieh.x||p.y!=LU.bzieh.y)){const o=bsListe()[LU.bzieh.n];if(o){const lx=p.x-LU.b.x,ly=p.y-LU.b.y;
  const fe=FASS.has(o.k)?fassKarte().f.find(e=>e.n==LU.bzieh.n):null,BL0=bsListe();   /* 18.12. P10: Inhalt zieht mit */
  if(o.neu!=null){if(LU.bzieh.erst){merken();LU.bzieh.erst=false}const a=K.bausteine[LU.i].aend[o.neu];a.x=lx;a.y=ly}
  else{if(LU.bzieh.erst){LU.bzieh.erst=false;bsSetz(o,'mov',{nx:lx,ny:ly})}else{const m=bsAend(o).find(a=>a.a=='mov');if(m){m.nx=lx;m.ny=ly}}}
  if(fe){const A=K.bausteine[LU.i].aend||[];fe.neu.forEach(m=>{const a=A[BL0[m].neu];if(a){a.x=lx;a.y=ly}});
   if(o.neu==null)fassGrp(fe.orig.map(m=>BL0[m])).forEach(([c,n])=>bsSetz(c,'mov',{nx:c.x+lx-o.x,ny:c.y+ly-o.y,n},1))}
  lupeZeichne();lupeSeite()}}
 else{const lx=p.x-LU.b.x,ly=p.y-LU.b.y,r=Math.max(.5,7/LU.S);{const L=bsKand(p);if(L.length>1)h+=' · '+L.length+' '+txt('Objekte übereinander – Klick wechselt')}const o=LU.obj.find(o=>Math.abs(o.x-lx)<=r&&Math.abs(o.y-ly)<=r&&(o.a!='info'||$('lupeinfo').checked)&&((o.a!='deko'&&o.a!='licht')||$('lupedeko').checked));
  if(o)h=' · '+txt('Baustein-Objekt:')+' '+objName(o.k)+' ['+o.k+']'+(o.i?' '+o.i:'')+(o.b>=0?' ('+txt('Spieler')+' '+(o.b+1)+')':'')}
 $('lupepos').textContent=p.x+', '+p.y+' ('+txt('im Baustein')+' '+(p.x-LU.b.x)+', '+(p.y-LU.b.y)+')'+h});
window.addEventListener('mouseup',()=>{if(LU&&LU.zieh>=0){LU.zieh=-1;zeichne()}if(LU&&LU.bzieh){const o=bsListe()[LU.bzieh.n];LU.bzieh=null;
 if(o&&o.neu==null){const m=bsAend(o).find(a=>a.a=='mov');if(m&&Math.abs(m.nx-o.x)<.01&&Math.abs(m.ny-o.y)<.01){bsSetz(o,'mov',null,1);
  if(FASS.has(o.k)){const fe=fassKarte().f.find(e=>e.o.k==o.k&&e.o.x==o.x&&e.o.y==o.y&&e.o.neu==null);if(fe)fe.orig.forEach(m2=>bsSetz(bsListe()[m2],'mov',null,1))}}}lupeZeichne();lupePanel()}});
$('lc').addEventListener('contextmenu',e=>{e.preventDefault();if(!LU)return;const p=lupePos(e),j=lupeObjBei(p);if(j>=0){merken();K.objekte.splice(j,1);LU.sel=-1;lupeZeichne();return}
 {const n=bsBei(p);if(n>=0){LU.bsel=n;bsWeg()}}});
window.addEventListener('keydown',e=>{if(!LU||e.target.tagName=='INPUT'||e.target.tagName=='SELECT')return;
 if(e.key=='Escape'){lupeZu();e.stopImmediatePropagation();e.preventDefault()}
 else if((e.ctrlKey||e.metaKey)&&(e.key.toLowerCase()=='y'||(e.shiftKey&&e.key.toLowerCase()=='z'))){lupeVor();e.stopImmediatePropagation();e.preventDefault()}
 else if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()=='z'){lupeRueck();e.stopImmediatePropagation();e.preventDefault()}
 else if((e.key=='Delete'||e.key=='Backspace')&&LU.sel>=0&&K.objekte[LU.sel]){merken();K.objekte.splice(LU.sel,1);LU.sel=-1;lupeZeichne();e.stopImmediatePropagation();e.preventDefault()}
 else if((e.key=='Delete'||e.key=='Backspace')&&LU.bsel>=0&&bsBearb(bsListe()[LU.bsel])){bsWeg();e.stopImmediatePropagation();e.preventDefault()}},true);
$('kv').addEventListener('dblclick',e=>{if(!K)return;const p=rasterPos(e),hit=trefferBei(p.x,p.y);if(hit>=0){zieh=null;lupeAuf(hit)}});
function rasterPos(e){const r=$('kv').getBoundingClientRect();return{x:Math.floor((e.clientX-r.left)/M),y:Math.floor((e.clientY-r.top)/M)}}
function snap(v){return $('genau')&&$('genau').checked?Math.round(v):Math.round(v/4)*4}
/* 19.12. (Schicht 2021, Test A3): Fang beim Setzen eines neuen Bausteins nach seinen eigenen Ausgängen - der Ausgangsrand muss ≡ 2 mod 4 liegen
   (Grabraster). Original-Bausteine haben Phase 0 (wie bisher), gespiegelte (_dres) liegen um 1 Feld versetzt und rasteten vorher daneben ein. */
function rasterPhase(n){const t=info(n);let px=null,py=null,mx=false,my=false;(t.e||[]).forEach(([x,y,s])=>{if(x%8||y%8)return;
 if(s=='O'||s=='U'){const p=(((2-x/8)%4)+4)%4;if(px===null)px=p;else if(px!=p)mx=true}else{const p=(((2-y/8)%4)+4)%4;if(py===null)py=p;else if(py!=p)my=true}});
 return{x:(px===null||mx)?0:px,y:(py===null||my)?0:py}}
function snapB(v,ph){return $('genau')&&$('genau').checked?Math.round(v):Math.round((v-ph)/4)*4+ph}   // 19.12. (Plan 2019 P6b): „Genaue Ausrichtung (1 Feld)“
function felsRechteck(a,b){const x0=Math.max(0,Math.min(a.x,b.x)),y0=Math.max(0,Math.min(a.y,b.y)),x1=Math.min(K.w,Math.max(a.x,b.x)+4),y1=Math.min(K.h,Math.max(a.y,b.y)+4);return [0,x0,y0,Math.max(4,x1-x0),Math.max(4,y1-y0)]}
$('kv').addEventListener('mousemove',e=>{if(!K)return;const p=rasterPos(e);if(!fels&&!objStempel&&!stempel){maus=Object.assign(maus||{},{bx:p.x,by:p.y})}
 if(band){zeichne();return}
 if(gruppe){const dx=snap(p.x-gruppe.x),dy=snap(p.y-gruppe.y);MEHR.b.forEach((i,k)=>{K.bausteine[i].x=gruppe.b[k][0]+dx;K.bausteine[i].y=gruppe.b[k][1]+dy});
  MEHR.o.forEach((i,k)=>{K.objekte[i].x=gruppe.o[k][0]+dx;K.objekte[i].y=gruppe.o[k][1]+dy});zeichne();return}if(fels){maus={x:Math.floor(p.x/4)*4,y:Math.floor(p.y/4)*4};$('mauspos').textContent=p.x+', '+p.y;if(felsStart)zeichne();return}
 if(objStempel){maus={ox:p.x+0.5,oy:p.y+0.5};$('mauspos').textContent=p.x+', '+p.y;zeichne();return}const hi=trefferBei(p.x,p.y);$('mauspos').textContent=p.x+', '+p.y+(hi>=0?' · '+K.bausteine[hi].n:'');
 if(stempel){const t=info(stempel),ph=rasterPhase(t.basis||stempel);maus={x:snapB(p.x-t.w/2,ph.x),y:snapB(p.y-t.h/2,ph.y)};zeichne()}
 else if(zieh){const b=K.bausteine[zieh.i];b.x=zieh.x0+snap(p.x-zieh.dx-zieh.x0);b.y=zieh.y0+snap(p.y-zieh.dy-zieh.y0);   /* 19.12. (Review A1): nur die Verschiebung runden - Lage zum Grabraster (z. B. gespiegelt 525/527) bleibt erhalten */
 (zieh.o||[]).forEach(([j,x,y])=>{K.objekte[j].x=x+b.x-zieh.x0;K.objekte[j].y=y+b.y-zieh.y0});zeichne()}
 else if(objZieh){const o=K.objekte[objZieh.i];if(o&&(objZieh.bewegt||p.x!=objZieh.px||p.y!=objZieh.py)){o.x=p.x+0.5;o.y=p.y+0.5;objZieh.bewegt=true;zeichne()}}});   // 19.12. (Review): erst bei Feldwechsel, sonst rutscht ein Viertelfeld-Punkt beim Anklicken
$('kv').addEventListener('mouseleave',()=>{maus=null;zeichne()});
$('kv').addEventListener('mousedown',e=>{if(!K||e.button!=0)return;const p=rasterPos(e);
 if(fels){felsStart={x:Math.floor(p.x/4)*4,y:Math.floor(p.y/4)*4,px:p.x,py:p.y};maus={x:felsStart.x,y:felsStart.y};zeichne();return}
 if(objStempel){merken();(K.objekte=K.objekte||[]).push({k:objStempel.k,x:p.x+0.5,y:p.y+0.5,b:objStempel.sp?0:-1,i:objStempel.i||''});selObj=K.objekte.length-1;sel=-1;if(!e.shiftKey){objStempel=null;palette()}zeichne();return}
 const oi=objBei(p.x+0.5,p.y+0.5);if(oi>=0&&MEHR.o.includes(oi)){const vor=VOR.slice();merken();gruppe={x:p.x,y:p.y,vor,vl:VERLAUF.length,mb:MEHR.b.slice(),mo:MEHR.o.slice(),b:MEHR.b.map(i=>[K.bausteine[i].x,K.bausteine[i].y]),o:MEHR.o.map(i=>[K.objekte[i].x,K.objekte[i].y])};return}
 if(oi>=0){mehrLeer();selObj=oi;sel=-1;const vor=VOR.slice();merken();objZieh={i:oi,bewegt:false,px:p.x,py:p.y,vor:vor};zeichne();return}selObj=-1;
 if(stempel){merken();const t=info(stempel),ph=rasterPhase(t.basis||stempel);const nb={x:snapB(p.x-t.w/2,ph.x),y:snapB(p.y-t.h/2,ph.y),n:stempel};if(t.basis){nb.n=t.basis;nb.eig=t.eig;if(t.aend&&t.aend.length)nb.aend=JSON.parse(JSON.stringify(t.aend))}if(t.art=='start')nb.sp=naechsterSpieler();K.bausteine.push(nb);if(!e.shiftKey&&info(stempel).art=='start'){stempel=null;palette()}zeichne();return}
 const hit=trefferBei(p.x,p.y);
 if(hit>=0&&MEHR.b.includes(hit)){const vor=VOR.slice();merken();gruppe={x:p.x,y:p.y,vor,vl:VERLAUF.length,mb:MEHR.b.slice(),mo:MEHR.o.slice(),b:MEHR.b.map(i=>[K.bausteine[i].x,K.bausteine[i].y]),o:MEHR.o.map(i=>[K.objekte[i].x,K.objekte[i].y])};sel=-1;return}
 mehrLeer();sel=hit;if(sel>=0){const vor=VOR.slice();merken();const b=K.bausteine[sel];zieh={i:sel,vor:vor,dx:p.x-b.x,dy:p.y-b.y,x0:b.x,y0:b.y,o:objImBaustein(sel).map(j=>[j,K.objekte[j].x,K.objekte[j].y])}}else{band={x:p.x,y:p.y};maus=Object.assign(maus||{},{bx:p.x,by:p.y})}zeichne()});
window.addEventListener('mouseup',()=>{if(objZieh){if(!objZieh.bewegt){VERLAUF.pop();VOR=objZieh.vor}objZieh=null}if(zieh){const b=K.bausteine[zieh.i];if(b&&b.x==zieh.x0&&b.y==zieh.y0){VERLAUF.pop();VOR=zieh.vor}}zieh=null;   /* 19.12. (Review A1): Klick ohne Bewegung = kein Rückgängig-Schritt, Wiederholen-Liste bleibt */{const g=gruppe;gruppe=null;if(g&&VERLAUF.length==g.vl&&g.mb.every((i,k)=>K.bausteine[i]&&K.bausteine[i].x==g.b[k][0]&&K.bausteine[i].y==g.b[k][1])&&g.mo.every((i,k)=>K.objekte[i]&&K.objekte[i].x==g.o[k][0]&&K.objekte[i].y==g.o[k][1])){VERLAUF.pop();VOR=g.vor}}   /* 19.12. (Review 2021 Fund 7, Review Abend E1): auch für Mehrfachauswahl; gemerkte Auswahl + Verlaufslänge, gruppe zuerst leeren */if(band){if(maus&&maus.bx!=null&&(Math.abs(maus.bx-band.x)>1||Math.abs(maus.by-band.y)>1))mehrAus(band.x,band.y,maus.bx,maus.by);band=null;zeichne()}if(fels&&felsStart&&maus){merken();
 if(pt&&maus.x==felsStart.x&&maus.y==felsStart.y&&felsBei(felsStart.px,felsStart.py)>=0){ptUmschalten(K.mat[felsBei(felsStart.px,felsStart.py)])}   // Klick auf vorhandenen Fels: Friedenswand an/aus
 else{const r=felsRechteck(felsStart,maus);(K.mat=K.mat||[]).push(r);if(pt){K.ptwall=K.ptwall||{min:+$('ptmin').value||60,r:[]};if(!istPT(r))K.ptwall.r.push([r[1],r[2],r[3],r[4]])}}
 felsStart=null;zeichne()}});
$('kv').addEventListener('contextmenu',e=>{e.preventDefault();if(stempel){stempel=null;palette();zeichne();return}const p=rasterPos(e);
 if(objStempel){objStempel=null;palette();zeichne();return}
 const oi=objBei(p.x+0.5,p.y+0.5);if(oi>=0){merken();K.objekte.splice(oi,1);selObj=-1;zeichne();return}
 if(fels){const fi=felsBei(p.x,p.y);if(fi>=0){merken();K.mat.splice(fi,1);ptAufraeumen();zeichne()}return}const i=trefferBei(p.x,p.y);if(i>=0){merken();K.bausteine.splice(i,1);sel=-1;zeichne()}});
window.addEventListener('keydown',e=>{if(e.target.tagName=='INPUT')return;
 /* 19.12. (Plan 2019 P6b): Pfeiltasten schieben den gewählten Baustein (bzw. die Mehrfachauswahl) um 1 Feld (Genaue Ausrichtung) oder 4 */
 if(/^Arrow(Left|Right|Up|Down)$/.test(e.key)&&K&&!LU&&!/^(SELECT|TEXTAREA)$/.test(e.target.tagName)&&!e.ctrlKey&&!e.altKey&&!e.metaKey&&(sel>=0||selObj>=0||MEHR.b.length||MEHR.o.length)){e.preventDefault();
  const st=$('genau').checked?1:4,dx=e.key=='ArrowLeft'?-st:e.key=='ArrowRight'?st:0,dy=e.key=='ArrowUp'?-st:e.key=='ArrowDown'?st:0;merken();
  if(sel>=0){objMit(objImBaustein(sel),dx,dy);K.bausteine[sel].x+=dx;K.bausteine[sel].y+=dy}else if(selObj>=0){const o=K.objekte[selObj];if(o){o.x+=Math.sign(dx);o.y+=Math.sign(dy)}}else{MEHR.b.forEach(i=>{K.bausteine[i].x+=dx;K.bausteine[i].y+=dy});MEHR.o.forEach(i=>{K.objekte[i].x+=dx;K.objekte[i].y+=dy})}
  zeichne();return}
 if((e.key=='Delete'||e.key=='Backspace')&&mehrLoeschen())return;
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()=='c'&&mehrKopieren()){e.preventDefault();return}
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()=='v'){e.preventDefault();mehrEinfuegen();return}
 if(e.key=='Escape'){mehrLeer()}if((e.key=='Delete'||e.key=='Backspace')&&selObj>=0){merken();K.objekte.splice(selObj,1);selObj=-1;zeichne();return}if((e.key=='Delete'||e.key=='Backspace')&&sel>=0){merken();K.bausteine.splice(sel,1);sel=-1;zeichne()}
 if((e.ctrlKey||e.metaKey)&&(e.key.toLowerCase()=='y'||(e.shiftKey&&e.key.toLowerCase()=='z'))){e.preventDefault();wiederholen();return}
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()=='z'){e.preventDefault();rueckgaengig()}
 if(e.key=='Escape'){stempel=null;sel=-1;if(fels)felsModus(false);palette();zeichne()}
 if(/^[1-8]$/.test(e.key)&&((sel>=0&&info(K.bausteine[sel].n).art=='start')||selObj>=0))spielerSetzen(+e.key-1)});
/* 19.12. (Plan 1919 P13, Nutzer 18.12.): "CTF prüfen" statt Kopie. Normale Karten sind schon CTF-fähig (Original-Startbausteine bringen
   CF_FlagPoint + CF_FlagRescuePoint mit; ohne: urw_start_011/012). Prüft die Karte selbst; fehlende Punkte kommen auf Wunsch als Kartenobjekte
   (Mod mp_karten) an den ersten Zwerg-Startpunkt, Besitzer = Spieler des Startplatzes. Lobby: Karten mit Abgabepunkt an jedem Startplatz stehen
   im Modus Capture The Flag oben (Hülle nacht138). */
async function ctfPruefen(){if(!K)return;
 const ber=[],fehlt=[];K.objekte=K.objekte||[];
 const starts=K.bausteine.filter(b=>info(b.n).art=='start');
 if(starts.length<2)ber.push('⚠ '+txt('Weniger als 2 Startplätze – CTF braucht mindestens 2.'));
 for(const b of starts){const sp=spOf(b);let ob=[];try{ob=(await (await fetch('/api/baustein?n='+encodeURIComponent(b.n))).json()).objekte||[]}catch(e){}
  const weg=k=>(b.aend||[]).some(a=>a.a=='del'&&a.k==k),hat=k=>(ob.some(o=>o.k==k)&&!weg(k))||K.objekte.some(o=>o.k==k&&o.b==sp);
  const g=ob.filter(o=>o.k=='GnomeStartPoint'),t=info(b.n),p=g.length?{x:b.x+g[0].x,y:b.y+g[0].y}:{x:b.x+t.w/2,y:b.y+t.h/2},z=[];
  for(const k of ['CF_FlagPoint','CF_FlagRescuePoint']){if(hat(k))z.push(objName(k)+' ✔');else{fehlt.push({k,x:Math.round(p.x*4)/4,y:Math.round(p.y*4)/4,b:sp,i:''});z.push(objName(k)+' – '+txt('fehlt'))}}
  ber.push(txt('Spieler')+' '+(sp+1)+' ('+b.n+'): '+z.join(', '))}
 if(K.ptwall&&K.ptwall.min>30)ber.push(txt('Hinweis: Friedenswand')+' '+K.ptwall.min+' min – '+txt('bis dahin kann niemand eine Flagge holen.'));
 ber.push(txt('Sieg: eigene Flagge steht am eigenen Abgabepunkt und ein eigener Zwerg bringt die gegnerische Flagge dorthin (Teams gewinnen gemeinsam).'));
 let neu=0;
 if(fehlt.length&&confirm(fehlt.length+' '+txt('CTF-Punkt(e) fehlen. An den Startplätzen setzen? (rückgängig mit ↶, danach speichern)'))){merken();for(const o of fehlt)K.objekte.push(o);neu=fehlt.length;sel=-1;formular();zeichne()}
 const ok=!fehlt.length||neu;
 $('meldung').innerHTML='<b>'+esc(txt('CTF-Prüfung'))+'</b>: '+(ok?'<span class="ok">'+esc(txt('Die Karte ist CTF-fähig.'))+'</span>':'<span class="fehler">'+esc(txt('Es fehlen CTF-Punkte.'))+'</span>')+(neu?' ('+neu+' '+esc(txt('Punkt(e) neu gesetzt'))+' – '+esc(txt('bitte speichern'))+')':'')+'<ul>'+ber.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>'}
async function speichern(){K.titel=$('titel').value.trim();if(!K.titel)return alert('Bitte einen Namen eingeben');const p=pruefe();
 if(p.length&&!confirm('Es gibt '+p.length+' Problem(e). Trotzdem speichern?'))return;let r=await api('/api/speichern',{karte:K});
 if(!r.ok&&r.vorhanden){if(!confirm(r.fehler+' Überschreiben?'))return;r=await api('/api/speichern',{karte:K,ueberschreiben:true})}
 if(r.ok){K.datei=r.datei;standMerken();try{localStorage.removeItem('dre_ke_entwurf')}catch(e){}}
 $('meldung').innerHTML=r.ok?'<span class="ok">Gespeichert: '+esc(r.datei)+'</span>'+(r.warnungen&&r.warnungen.length?'<ul>'+r.warnungen.map(warnLi).join('')+'</ul>':''):'<span class="fehler">'+esc(r.fehler)+'</span>';lade()}
async function testen(){if(!K.dichte){$('meldung').innerHTML='<span class="ok">Füllung „keine“: Das Spiel legt nur deine Bausteine ab – kein Generator, immer zuverlässig.</span>';return}$('meldung').textContent='Generator läuft im Spiel … (bis zu 40 s)';const r=await api('/api/testen',{karte:K});
 $('meldung').innerHTML=r.ok?(r.gut>=8?'<span class="ok">':'<span class="fehler">')+'Generator: '+r.gut+' von '+r.laeufe.length+' Läufen erfolgreich</span> <span class="klein">('+r.laeufe.join(', ')+' Bausteine)</span>'+
  (r.gut<r.laeufe.length&&r.gut>0?'<br><span class="klein">Einzelne Fehlläufe sind normal – das Spiel versucht es bis zu 10-mal und nimmt sonst „keine Füllung“ (Mod mp_karten).</span>':'')+(r.gut==0?'<br><span class="fehler">Mit dieser Anordnung findet der Generator keine Füllung – das Spiel legt dann nur deine Bausteine ab. Tipp: Bausteine um 4–8 Felder verschieben oder „keine“ wählen.</span>':''):'<span class="fehler">'+esc(r.fehler)+'</span>'}
function ordnerBox(alt){let b=$('ordnerbox');if(b)return;b=document.createElement('div');b.id='ordnerbox';b.style.cssText='margin:10px;padding:12px;border:1px solid #c9a227;border-radius:8px';
 const h=document.createElement('b');h.textContent='Spielordner wählen';const p=document.createElement('p');p.className='klein';p.textContent='Ordner, in dem Diggles installiert ist (mit Diggles.exe und dem Unterordner data).';
 const z=document.createElement('div');z.className='reihe';const i=document.createElement('input');i.id='edpfad';i.style.cssText='flex:1;min-width:300px';i.value=alt;i.setAttribute('translate','no');
 const k=(t,fn,cl)=>{const e=document.createElement('button');e.type='button';e.textContent=t;e.onclick=fn;if(cl)e.className=cl;return e};
 const m=document.createElement('span');m.id='edpfadmeld';
 z.append(i,k('Durchsuchen …',function(){ordnerDialog('edpfad',this)}),k('Übernehmen',async()=>{const v=i.value.trim();if(!v)return;await api('/api/spielordner',{spielordner:v});const s=await lade();if(s&&!s.spiel_ok){m.className='fehler';m.textContent='Dort ist kein Diggles (Unterordner data fehlt).'}},'haupt'),m);
 const tp=document.createElement('p');tp.className='klein';tp.textContent='Tipp: In Steam Rechtsklick auf das Spiel → Verwalten → „Lokale Dateien durchsuchen“, dann den Pfad aus der Adresszeile kopieren und hier einfügen. GOG Galaxy: beim Spiel Einstellungen (Zahnrad) → Installation verwalten → Ordner anzeigen.';
 b.append(h,p,z,tp);const hd=document.querySelector('header');if(hd)hd.after(b);else document.body.prepend(b)}
/* 21.12. (Plan 2112N V6, Nutzer): „Durchsuchen …“ öffnet das Ordner-Fenster des Betriebssystems (Server /api/ordner_dialog) statt einer Ordnerliste in der Seite. */
async function ordnerDialog(inp,knopf){const f=$(inp);if(!f)return;const m=$(inp+'meld'),t0=knopf&&knopf.textContent;if(knopf){knopf.disabled=true;knopf.textContent=txt('Ordner-Fenster ist offen …')}
 let r=null;try{r=await api('/api/ordner_dialog',{start:f.value.trim(),titel:txt('Diggles-Spielordner wählen')})}catch(e){}
 if(knopf){knopf.disabled=false;knopf.textContent=t0}
 if(!r||!r.ok){if(m&&!(r&&r.offen)){m.className='fehler';m.textContent=txt('Kein Ordner-Fenster verfügbar – bitte den Pfad einfügen.')}return}
 if(r.pfad){f.value=r.pfad;if(m){m.className='';m.textContent=''}}}
async function lade(){const s=await api('/api/stand');$('spiel').textContent=s.spiel_ok?'Spiel: '+s.spielordner:'Spielordner nicht gesetzt';
 {const ob=$('ordnerbox');if(ob&&s.spiel_ok)ob.remove()}
 if(!s.spiel_ok){ordnerBox(s.spielordner||'');return s}   /* 21.12. (Plan 2112N V6): Auswahl mit „Durchsuchen …“ statt Eingabefenster (das blockierte die Seite) */
 $('karten').innerHTML='<option value="">Karte öffnen …</option>'+s.karten.map(k=>'<option value="'+esc(k)+'">'+esc(k)+'</option>').join('');return s}
/*VORLADEN*/
function selbsttest(){const out=[];const c=$('kv');
 function klick(x,y,art,shift){const r=c.getBoundingClientRect();const o={clientX:r.left+x*M+M/2,clientY:r.top+y*M+M/2,button:art=='rechts'?2:0,shiftKey:!!shift,bubbles:true};
  if(art=='rechts'){c.dispatchEvent(new MouseEvent('contextmenu',o));return}c.dispatchEvent(new MouseEvent('mousemove',o));c.dispatchEvent(new MouseEvent('mousedown',o));window.dispatchEvent(new MouseEvent('mouseup',o))}
 function zieh(x0,y0,x1,y1){const r=c.getBoundingClientRect();const m=(x,y)=>({clientX:r.left+x*M+M/2,clientY:r.top+y*M+M/2,button:0,bubbles:true});
  c.dispatchEvent(new MouseEvent('mousedown',m(x0,y0)));c.dispatchEvent(new MouseEvent('mousemove',m(x1,y1)));window.dispatchEvent(new MouseEvent('mouseup',m(x1,y1)))}
 K={titel:'Selbsttest',spieler:2,w:256,h:192,zone:'Urwald',dichte:0.31,bausteine:[],mat:rahmenJS(256,192)};formular();zeichne();
 stempel='multi_urw_start_010_a_0';klick(60,60);out.push('S1 gesetzt: '+JSON.stringify(K.bausteine[0])+' stempel danach='+stempel);
 stempel='multi_urw_start_010_b_1';klick(190,60);out.push('S2 gesetzt: '+JSON.stringify(K.bausteine[1]));
 stempel='urw_hol_027_d';klick(128,130,'',true);klick(60,140,'',true);out.push('Höhlen: '+K.bausteine.length+' Bausteine, stempel='+stempel);
 stempel=null;zieh(60,140,200,140);out.push('verschoben: '+JSON.stringify(K.bausteine[3]));
 klick(200,140,'rechts');out.push('gelöscht -> '+K.bausteine.length+' Bausteine');
 stempel='urw_gng_014_c';klick(62,62);stempel=null;let p=pruefe();out.push('Überlappungstest: '+p.join(' | '));
 K.bausteine.pop();K.spieler=3;p=pruefe();out.push('3 Spieler: '+p.join(' | '));K.spieler=2;p=pruefe();out.push('2 Spieler: '+(p.join(' | ')||'keine Probleme'));
 const vorher=K.bausteine.length;K.spieler=4;$('spieler').value=4;startplaetze();p=pruefe();out.push('4 Spieler automatisch: '+K.bausteine.length+' Bausteine, '+(p.join(' | ')||'keine Probleme'));
 rueckgaengig();out.push('rückgängig: '+K.bausteine.length+' (vorher '+vorher+'), Spieler '+K.spieler);K.spieler=4;startplaetze();zeichne();
 K.bausteine=K.bausteine.filter(b=>info(b.n).art!='start');sel=-1;
 stempel='multi_urw_start_010_a_0';klick(40,40);stempel='multi_urw_start_010_a_0';klick(190,190);
 out.push('gleiche Form 2x gesetzt: Spieler '+K.bausteine.filter(b=>info(b.n).art=='start').map(b=>spOf(b)+1).join(','));
 sel=K.bausteine.length-1;spielerSetzen(5);zeichne();out.push('Spieler per Auswahl: '+(spOf(K.bausteine[sel])+1)+', Feld sichtbar: '+($('selsp').style.display!='none')+', Feld='+$('selsp').value);
 K.spieler=2;$('spieler').value=2;p=pruefe();out.push('Prüfung 2 Spieler (S1+S6): '+(p.join(' | ')||'keine Probleme'));
 spielerSetzen(1);p=pruefe();out.push('nach Spieler 2: '+(p.join(' | ')||'keine Probleme'));
 $('fart').value='start';$('fwelt').value='urw';$('fsuche').value='';palette();out.push('Palette Startplätze Urwald: '+$('palette').children.length+' Formen ('+[...$('palette').querySelectorAll('.t')].map(t=>t.textContent.split('×')[0]).join(' / ')+')');
 const mvor=K.mat.length;felsModus(true);zieh(100,100,140,104);out.push('Fels gezogen: '+(K.mat.length-mvor)+' neu '+JSON.stringify(K.mat[K.mat.length-1]));
 klick(120,102,'rechts');out.push('Fels Rechtsklick: '+(K.mat.length-mvor)+' übrig');zieh(30,30,30,80);out.push('senkrechte Linie: '+JSON.stringify(K.mat[K.mat.length-1]));
 rueckgaengig();out.push('rückgängig Fels: '+(K.mat.length-mvor));felsModus(false);
 $('fart').value='obj';palette();out.push('Palette Objekte: '+$('palette').children.length);
 objStempel=OBJ.find(o=>o.i=='Heiltrank');klick(120,120);objStempel=OBJ[0];klick(130,120);
 out.push('Objekte gesetzt: '+JSON.stringify(K.objekte));selObj=1;spielerSetzen(3);zeichne();out.push('Flagge Spieler: '+(K.objekte[1].b+1)+', Feld sichtbar: '+($('selsp').style.display!='none'));
 klick(120,120,'rechts');out.push('nach Rechtsklick: '+K.objekte.length+' Objekt(e)');rueckgaengig();out.push('rückgängig: '+(K.objekte||[]).length);
 p=pruefe();out.push('Prüfung Hinweise enthalten Objekt: '+($('pruef').textContent.includes('in keinem Baustein')));
 // Friedenswand (pt_wall v1, 04.12.)
 K={titel:'PT-Selbsttest',spieler:2,w:256,h:192,zone:'Urwald',dichte:0,bausteine:[{x:32,y:48,n:'multi_urw_start_010_a_0',sp:0},{x:180,y:48,n:'multi_urw_start_010_b_1',sp:1}],mat:rahmenJS(256,192)};VERLAUF=[];sel=-1;selObj=-1;formular();zeichne();
 ptModus(true);zieh(108,4,112,160);out.push('PT gezogen: '+JSON.stringify(ptListe())+', mat '+K.mat.length+', letztes '+JSON.stringify(K.mat[K.mat.length-1]));
 p=pruefe();let txt=$('pruef').textContent;out.push('PT ohne Ausgleichsrahmen: trennt nicht='+txt.includes('trennt nicht')+', Probleme: '+(p.join(' | ')||'keine'));
 K.mat.push([0,224,4,8,170],[0,4,156,232,8]);p=pruefe();txt=$('pruef').textContent;out.push('PT mit Ausgleichsrahmen: trennt nicht='+txt.includes('trennt nicht')+', trennt sauber='+txt.includes('trennt die Spieler sauber')+', berührt Rahmen (soll false)='+txt.includes('berührt Fels')+', Probleme: '+(p.join(' | ')||'keine'));
 K.dichte=0.31;p=pruefe();out.push('PT mit Füllung: '+(p.join(' | ')||'keine Probleme'));K.dichte=0;
 klick(6,100);out.push('Klick auf linken Rahmen (PT an): '+ptListe().length);klick(6,100);out.push('noch einmal (PT aus): '+ptListe().length);
 K.bausteine.push({x:120,y:100,n:'urw_hol_027_d'});p=pruefe();out.push('PT über Baustein: '+p.filter(x=>x.includes('liegt über')).length+' Problem(e)');K.bausteine.pop();
 {const t=info('urw_hol_027_d');K.bausteine.push({x:108+16-t.w-0,y:100,n:'urw_hol_027_d'});p=pruefe();out.push('PT angrenzend links (soll 0): '+p.filter(x=>x.includes('liegt über')).length+' Problem(e), Hinweise '+$('pruef').textContent.includes('liegt über'));K.bausteine.pop()}
 K.mat.push([0,150,60,10,10]);p=pruefe();txt=$('pruef').textContent;out.push('anderer Fels weit weg: berührt='+txt.includes('berührt Fels'));K.mat.pop();
 K.mat.push([0,110,60,20,10]);p=pruefe();txt=$('pruef').textContent;out.push('anderer Fels an der Wand (soll true): berührt='+txt.includes('berührt Fels'));K.mat.pop();
 ptMinSetzen(0);p=pruefe();out.push('Friedenszeit 0: '+(p.join(' | ')||'keine Probleme'));$('ptmin').value=2;ptMinSetzen(2);
 klick(110,100,'rechts');out.push('Rechtsklick auf PT: '+ptListe().length+' PT, mat '+K.mat.length);rueckgaengig();out.push('rückgängig: '+ptListe().length+' PT, Minuten '+K.ptwall.min);
 ptModus(false);out.push('PT-Modus aus: fels='+fels+' pt='+pt);
 // Fels-Versatz ausgleichen (04.12.): Spiel-Lage = gezeichnet, Rahmen bleibt im Spiel, Versatz-Hinweis nur ohne Häkchen
 K={titel:'FA-Selbsttest',spieler:2,w:256,h:192,zone:'Urwald',dichte:0,bausteine:[{x:32,y:48,n:'multi_urw_start_010_a_0',sp:0},{x:180,y:48,n:'multi_urw_start_010_b_1',sp:1}],mat:rahmenJS(256,192),ptwall:{min:60,r:[[108,4,8,184]]}};
 K.mat.push([0,108,4,8,184]);VERLAUF=[];formular();zeichne();
 const fa=()=>'Rahmen '+K.mat.slice(0,4).map(r=>JSON.stringify(spielRechteck(r[1],r[2],r[3],r[4]))).join(' ')+' PT '+JSON.stringify(spielRechteck(108,4,8,184));
 p=pruefe();txt=$('pruef').textContent;out.push('FA aus: '+fa()+' | trennt sauber='+txt.includes('trennt die Spieler sauber')+', Versatz-Hinweis='+txt.includes('16 Felder weiter')+', Häkchen='+$('felsaus').checked);
 felsAusgleich(true);p=pruefe();txt=$('pruef').textContent;out.push('FA an: '+fa()+' | trennt sauber='+txt.includes('trennt die Spieler sauber')+', Versatz-Hinweis='+txt.includes('16 Felder weiter')+', Häkchen='+$('felsaus').checked+', Probleme: '+(p.join(' | ')||'keine'));
 K.mat.push([0,60,60,1,8]);p=pruefe();txt=$('pruef').textContent;out.push('FA an, 1 Feld breit: Hinweis='+txt.includes('nur 1 Feld breit')+', spielRechteck='+JSON.stringify(spielRechteck(60,60,1,8)));K.mat.pop();
 rueckgaengig();out.push('rückgängig FA: an='+!!K.fels_ausgleich+', Häkchen='+$('felsaus').checked);
 /* 13.12. (Plan 1313 P4/P5): Haken „Bausteine mitspiegeln“ (Raster: xr + x + w ungerade), eigene Bausteine in der Liste */
 {const alt=JSON.stringify(K);K.w=512;K.bausteine=[{x:40,y:60,n:'multi_urw_start_010_a_0',sp:0},{x:100,y:20,n:'urw_gng_001_a',aend:[{a:'mov',k:'X',x:1,y:2,nx:3,ny:2}]}].filter(b=>KM[b.n]);
  const n0=K.bausteine.length;$('spgecht').checked=true;spiegelnEinmal('x');
  out.push('Spiegeln echt: '+K.bausteine.slice(n0).map((c,i)=>{const b=K.bausteine[i],w=info(b.n).w;return c.n+' x'+c.x+' raster='+(c.n!=b.n?(c.x+b.x+w)%2==1:(c.x-b.x)%2==0)+(c.aend?' aend.x='+c.aend[0].x+'/'+c.aend[0].nx:'')}).join(' | ')+' fehlend='+SPG_FEHLT);
  K=JSON.parse(alt);const e0=EIG.slice();eigeneSetzen([{name:'Selbsttest',basis:'urw_gng_001_a',aend:[]}]);$('fart').value='eigen';palette();
  out.push('Eigene Bausteine in der Liste: '+$('palette').children.length+' ('+[...$('palette').querySelectorAll('.t')].map(t=>t.textContent.split('×')[0]).join(' / ')+')');
  eigeneSetzen(e0);$('fart').value='*';palette();formular();zeichne()}
 const d=document.createElement('pre');d.id='testergebnis';d.style.cssText='position:fixed;left:10px;bottom:10px;background:#000c;color:#9f9;padding:8px;font:12px monospace;z-index:9;max-width:900px;white-space:pre-wrap';
 d.textContent=out.join('\n');document.body.appendChild(d);window.TESTERGEBNIS=out}
function filterFuellen(){$('fwelt').innerHTML='<option value="*">alle Welten</option>'+Object.keys(WELT).map(k=>'<option value="'+k+'">'+WELT[k]+'</option>').join('');
 $('fart').innerHTML='<option value="*">alle Arten</option>'+Object.keys(ART).map(k=>'<option value="'+k+'">'+ART[k]+'</option>').join('')}
if(window.VORLADEN&&VORLADEN.kat.length){KAT=katSetzen(VORLADEN.kat);eigeneLaden();filterFuellen();if(VORLADEN.zoom)M=VORLADEN.zoom;
 if(VORLADEN.karte){K=VORLADEN.karte;if(!K.titel)K.titel=K.datei;formular();zeichne();standMerken()}else{K={titel:txt('Neue Karte'),spieler:2,w:256,h:256,zone:'Urwald',dichte:0,bausteine:[],mat:rahmenJS(256,256)};formular();zeichne();standMerken();if(!VORLADEN.selbsttest)setTimeout(entwurfAnbieten,300)}lade();if(VORLADEN.selbsttest)selbsttest()}
else (async()=>{const s=await lade();if(!s.spiel_ok)return;KAT=katSetzen(await api('/api/katalog'));eigeneLaden();
 filterFuellen();neu(false);setTimeout(entwurfAnbieten,800)})();
</script></body></html>"""


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--port" in a: PORT = int(a[a.index("--port") + 1])
    if "--spiel" in a:
        e = einstellungen(); e["spielordner"] = a[a.index("--spiel") + 1]; speichere_einstellungen(e)
    sicherungen_umziehen()   # 10.12.: alte JSON-Sicherungen nach karten/sicherung
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    url = f"http://127.0.0.1:{PORT}/"
    print(f"Diggles Karteneditor läuft: {url}  (beenden mit Strg+C)")
    if "--ohne-browser" not in a: threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
