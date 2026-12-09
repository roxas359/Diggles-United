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
import json, os, re, struct, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HIER = os.path.dirname(os.path.abspath(__file__))
KARTEN = os.path.normpath(os.path.join(HIER, "..", "karten"))
EINST = os.path.join(HIER, "einstellungen.json")
PORT = 8766
WELTEN = {"urw": "Urwald", "swf": "Metall", "kris": "Kristall", "lava": "Lava"}
ZONE_KURZ = {v: k for k, v in WELTEN.items()}
ARTEN = {"gng": "Gang", "gsg": "Gang (breit)", "hol": "Höhle", "caves": "Höhlensystem", "unq": "Besonderes",
         "start": "Startplatz", "sonst": "Sonstiges"}
_kat_cache = {}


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
        feuer = True
        if art == "start":   # Original: multi_urw_start_011_a_0 und _012_a_1 haben keine Feuerstelle (Mod mp_karten ergänzt sie)
            feuer = b"new Feuerstelle" in open(os.path.join(tdir, "tcl", f), "rb").read()   # ungeteilte Bausteine
            sd = os.path.join(tdir, "tcl", "split")
            for sf in (os.listdir(sd) if os.path.isdir(sd) else []):
                if sf.startswith("splt_" + name + "_t"):
                    try:
                        if b"new Feuerstelle" in open(os.path.join(sd, sf), "rb").read(): feuer = True; break
                    except OSError: pass
        out.append({"n": name, "w": w, "h": h, "z": z if len(z) == w * h else "", "welt": welt, "art": art, "sp": spieler, "form": form, "feuer": feuer, "e": e})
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


def karte_schreiben(spiel, k, warnungen=None):
    """Schreibt die Karte ins Spiel (+ JSON-Sicherung in KARTEN, immer Editor-Lage). warnungen: Liste, bekommt Hinweise angehängt."""
    if warnungen is None: warnungen = []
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
    if float(k.get("hoehlen") or 0) > 0:
        zeilen += ["", ";# Höhlenanteil des Kartengenerators (Mod mp_karten; Kampagne: Urwald 0.287)", f"set dre_hoehlen {float(k['hoehlen']):g}"]
    datei = f"multi_dm_dre_{s}.tcl"
    open(os.path.join(spiel, "data", "GameScripts", datei), "wb").write(("\r\n".join(zeilen) + "\r\n").encode("latin-1", "replace"))
    os.makedirs(KARTEN, exist_ok=True)
    json.dump({**k, "datei": datei}, open(os.path.join(KARTEN, s + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return datei


def im_spiel_testen(spiel, k, laeufe=10):
    """Echten Kartengenerator laufen lassen (wie multiplayer.tcl): Anzahl erzeugter Bausteine je Lauf (0 = gescheitert)."""
    # wie Mod mp_karten: eigene Karten (absolute Lage) gehen um 16 versetzt an den Generator (Bereichsursprung 16,16)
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


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def antwort(self, obj, code=200, typ="application/json"):
        b = obj.encode("utf-8") if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code); self.send_header("Content-Type", typ + "; charset=utf-8")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        sp = einstellungen().get("spielordner", "")
        if self.path == "/" or self.path.startswith("/?"):
            # Vorladen: Katalog (und optional eine Karte) direkt in die Seite -> kein Nachladen, schnellerer Start
            from urllib.parse import urlparse, parse_qs
            q = parse_qs(urlparse(self.path).query); vor = {"kat": katalog(sp) if sp else []}
            if q.get("oeffne"):
                try: vor["karte"] = karte_lesen(os.path.join(sp, "data", "GameScripts", os.path.basename(q["oeffne"][0])))
                except OSError: pass
            if q.get("zoom"): vor["zoom"] = float(q["zoom"][0])
            if q.get("selbsttest"): vor["selbsttest"] = 1
            return self.antwort(SEITE.replace("/*VORLADEN*/", "window.VORLADEN=" + json.dumps(vor, ensure_ascii=False) + ";"), typ="text/html")
        if self.path == "/api/stand":
            ok = bool(sp) and os.path.isdir(os.path.join(sp, "data", "Templates"))
            karten = sorted(f for f in os.listdir(os.path.join(sp, "data", "GameScripts")) if f.startswith("multi_dm_") and f.endswith(".tcl")) if ok else []
            return self.antwort({"spiel_ok": ok, "spielordner": sp, "karten": karten})
        if self.path == "/api/katalog": return self.antwort(katalog(sp))
        self.antwort({"fehler": "unbekannt"}, 404)

    def do_POST(self):
        if self.headers.get("Origin") not in (None, f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"):
            return self.antwort({"fehler": "fremde Seite"}, 403)
        n = int(self.headers.get("Content-Length", 0)); d = json.loads(self.rfile.read(n) or b"{}")
        e = einstellungen(); sp = e.get("spielordner", "")
        try:
            if self.path == "/api/spielordner":
                e["spielordner"] = d.get("spielordner", ""); speichere_einstellungen(e); return self.antwort({"ok": True})
            if self.path == "/api/oeffnen":
                datei = os.path.basename(d["datei"])
                return self.antwort({"ok": True, "karte": karte_lesen(os.path.join(sp, "data", "GameScripts", datei))})
            if self.path == "/api/speichern":
                w = []
                return self.antwort({"ok": True, "datei": karte_schreiben(sp, d["karte"], w), "warnungen": w})
            if self.path == "/api/loeschen":       # nur eigene Karten (multi_dm_dre_*)
                datei = os.path.basename(d["datei"])
                if not (datei.startswith("multi_dm_dre_") and datei.endswith(".tcl")): return self.antwort({"ok": False, "fehler": "Nur eigene Karten (multi_dm_dre_…) können gelöscht werden."})
                os.remove(os.path.join(sp, "data", "GameScripts", datei)); return self.antwort({"ok": True})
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
</style></head><body>
<header><h1>Diggles Karteneditor</h1><span class="klein" id="spiel"></span>
<span style="margin-left:auto" class="reihe"><button onclick="neu()">Neue Karte</button>
<select id="karten"></select><button onclick="oeffnen()">Öffnen</button><button onclick="loeschen()" title="Eigene Karte aus dem Spielordner löschen">Löschen</button></span></header>
<main>
<section class="karte"><h2>Bausteine</h2>
<div class="reihe"><select id="fwelt" onchange="palette()"></select><select id="fart" onchange="palette()"></select></div>
<input id="fsuche" placeholder="Suchen …" oninput="palette()">
<div id="palette"></div>
<p class="hilfe">Baustein anklicken, dann auf die Karte klicken. Auf der Karte: anklicken = auswählen, ziehen = verschieben,
Rechtsklick oder Entf = löschen, Strg+Z = rückgängig, Esc = abbrechen. Umschalt beim Setzen = mehrfach setzen. Startplätze: Spieler wählen über das Feld über der Karte oder Taste 1–8 (Startplatz ausgewählt). „Fels zeichnen“: auf der Karte ziehen = undurchdringbare Felswand, Rechtsklick = Fels löschen. Art „Objekte“: Fässer, Gegenstände, Monster, Flaggen setzen (fallen im Spiel auf den Boden; Rechtsklick löscht). Raster 4 Felder. Bausteine dürfen sich nicht überlappen (auch nicht mit ihren Rechtecken – die Original-Karten tun das nie).</p></section>
<section class="karte"><h2 id="ktitel">Karte</h2>
<div class="reihe"><button onclick="zoom(1.25)" title="Vergrößern">＋</button><button onclick="zoom(0.8)" title="Verkleinern">－</button><button onclick="einpassen()" title="Ganze Karte zeigen">⤢</button><button onclick="rueckgaengig()" title="Rückgängig (Strg+Z)">↶</button><button onclick="startplaetze()" title="Startplätze für alle Spieler gleichmäßig verteilen">Startplätze automatisch</button><button id="felsknopf" onclick="felsKnopf()" title="Felswände zeichnen: auf der Karte ziehen = Felsrechteck, Rechtsklick = Fels löschen">Fels zeichnen</button><button id="ptknopf" onclick="ptModus()" title="Friedenswand (Mod pt_wall): ziehen = neue Friedenswand, Klick auf vorhandenen Fels = als Friedenswand markieren/aufheben, Rechtsklick = löschen">Friedenswand</button>
<span class="klein" id="mauspos"></span><span class="klein" id="auswahl" style="margin-left:auto"></span><select id="selsp" style="display:none" title="Spieler dieses Startplatzes (Tasten 1–8)" onchange="spielerSetzen(+this.value)"></select></div>
<div id="flaeche"><canvas id="kv"></canvas></div></section>
<section class="karte" style="overflow:auto"><h2>Einstellungen</h2>
<div class="reihe"><label>Name</label><input id="titel" style="flex:1" oninput="K.titel=this.value;zeichne()"></div>
<div class="reihe"><label>Spieler</label><select id="spieler" onchange="K.spieler=+this.value;pruefe()"><option>2</option><option>3</option><option>4</option><option>5</option><option>6</option><option>7</option><option>8</option></select></div>
<div class="reihe"><label>Welt</label><select id="zone" onchange="K.zone=this.value;pruefe()"><option>Urwald</option><option>Metall</option><option>Kristall</option><option>Lava</option></select></div>
<div class="reihe"><label>Größe</label><input id="kw" type="number" step="16" min="96" max="640" style="width:72px"> × <input id="kh" type="number" step="16" min="96" max="640" style="width:72px"><button onclick="groesse()">Setzen</button></div>
<div class="reihe"><label>Füllung</label><select id="dichte" onchange="K.dichte=+this.value"><option value="0">keine – zuverlässig</option><option value="0.2">wenig</option><option value="0.31">normal (Original)</option><option value="0.4">mehr</option><option value="0.7">viel</option></select></div>
<div class="reihe"><label>Höhlen</label><select id="hoehlen" onchange="K.hoehlen=+this.value" title="Anteil großer Höhlen in der Füllung"><option value="0">wie Original (meist Gänge)</option><option value="0.287">mehr Höhlen (wie Kampagne)</option></select></div>
<p class="hilfe">Füllung: Bei „keine“ legt das Spiel genau deine Bausteine ab, der Rest ist massive Erde zum Graben – immer zuverlässig. Sonst füllt der Spielgenerator freie Stellen mit zufälligen Höhlen und Gängen; je nach Lücken zwischen den Bausteinen findet er manchmal keine Lösung – dann nimmt das Spiel automatisch „keine“ (Mod mp_karten). Mit „Im Spiel testen“ siehst du vorher, wie oft er es schafft.</p>
<div class="reihe"><label>Rahmen</label><button onclick="neuerRahmen()">Felsrahmen neu</button><button onclick="K.mat=[];zeichne()">entfernen</button></div>
<div class="reihe"><label>Fels-Lage</label><label style="min-width:0;color:var(--text);cursor:pointer"><input type="checkbox" id="felsaus" onchange="felsAusgleich(this.checked)"> Fels-Versatz ausgleichen</label></div>
<div class="reihe"><label>Gangenden</label><label style="min-width:0;color:var(--text);cursor:pointer"><input type="checkbox" id="enden" onchange="merken();K.enden=this.checked;zeichne();pruefe(true)"> offene Gangenden schließen</label></div>
<p class="hilfe">Bausteine enden an ihren Ausgängen offen – ohne Nachbar sieht man dort im Spiel ein Loch (schwarz oder Himmel). Mit Häkchen hängt der Editor beim Speichern an jeden freien Ausgang ein kurzes Endstück der Welt (gestrichelt grün gezeigt). Nur bei Füllung „keine“ (sonst schließt der Generator an).</p>
<p class="hilfe">Fels liegt im Spiel genau wie gezeichnet (Editor rechnet −16 und −1 Feld um). Ändert die Lage in dieser Karte. Ohne Häkchen liegt jeder Fels im Spiel 16 Felder weiter rechts/unten und 1 Feld größer (bei Friedenswand gestrichelt gezeigt), rechter und unterer Rahmen fallen aus der Karte.</p>
<div class="reihe"><label>Friedenszeit</label><input id="ptmin" type="number" min="1" max="1440" step="1" style="width:72px" oninput="ptMinSetzen(this.value)"> min <span class="klein" id="ptzahl"></span></div>
<p class="hilfe">Friedenswand (Mod pt_wall): Knopf „Friedenswand“ über der Karte – ziehen = neue Friedenswand, Klick auf vorhandenen Fels = als Friedenswand markieren bzw. aufheben. Nach der Friedenszeit wird genau diese Wand im Spiel auf allen PCs grabbare Erde; Rahmen und anderer Fels bleiben. Gezählt wird <b>Spielzeit</b>: Pause hält sie an, bei Tempo ×4 vergehen 60 min in 15 echten Minuten. Nur mit Füllung „keine“ (Zufallshöhlen können die Wand durchbrechen). Gestrichelt = wo der Fels im Spiel wirklich liegt (ohne „Fels-Versatz ausgleichen“ 16 Felder weiter rechts/unten, 1 Feld größer; mit Häkchen genau wie gezeichnet) – alle Prüfungen rechnen mit dieser Lage. Empfohlen: Wand 8 Felder dick, von Fels bis Fels.</p>
<h2 style="margin-top:12px">Prüfung</h2><div id="pruef" class="klein">–</div>
<div class="reihe" style="margin-top:8px"><button onclick="testen()">Im Spiel testen</button><button class="haupt" onclick="speichern()">Speichern</button></div>
<div id="meldung" class="klein"></div>
<p class="hilfe">Gespeichert wird als <b>multi_dm_dre_&lt;name&gt;.tcl</b> im Spielordner; in der Lobby (Map: fest) erscheint die Karte
als „&lt;Spieler&gt;P &lt;Name&gt;“. Nur der Host braucht die Datei – die fertige Karte geht beim Start an alle.<br>
„Im Spiel testen“ lässt den echten Kartengenerator 10-mal laufen (Diggles mit Hülle muss laufen).</p>
</section></main>
<script>
const $=id=>document.getElementById(id);
const WELT={urw:'Urwald',swf:'Metall',kris:'Kristall',lava:'Lava',allg:'Allgemein'},KURZ={Urwald:'urw',Metall:'swf',Kristall:'kris',Lava:'lava'};
const ART={gng:'Gang',gsg:'Gang (breit)',hol:'Höhle',caves:'Höhlensystem',unq:'Besonderes',start:'Startplatz',obj:'Objekte',sonst:'Sonstiges'};
// Objekte (Mod mp_karten): k = Klasse, i = Inhalt (Fass), sp = Besitzer wählbar, g = Gruppe, f = Farbe
const OBJ=[
 {n:'Flaggenpunkt (CTF)',k:'CF_FlagPoint',sp:1,g:'Spielmodus',f:'#e0c34f'},{n:'Abgabepunkt (CTF)',k:'CF_FlagRescuePoint',sp:1,g:'Spielmodus',f:'#e0c34f'},
 {n:'Bombenplatz (Counter)',k:'CS_BombPlace',sp:1,g:'Spielmodus',f:'#e0c34f'},{n:'Geiselpunkt (Counter)',k:'CS_HostagePoint',sp:1,g:'Spielmodus',f:'#e0c34f'},{n:'Rettungszone (Counter)',k:'CS_RescueZone',sp:1,g:'Spielmodus',f:'#e0c34f'},
 ...['Kleiner_Heiltrank','Heiltrank','Grosser_Heiltrank','Unverwundbarkeitstrank','Unsichtbarkeitstrank','Grillpilz','Grillhamster','Schwert','Steinschleuder','Bombe'].map(i=>({n:'Fass: '+i.replace(/_/g,' '),k:'Schatztonne',i:i,g:'Fässer',f:'#b07a3a'})),
 {n:'Fass (leer)',k:'Schatztonne',g:'Fässer',f:'#b07a3a'},{n:'Schatzkiste',k:'Schatzkiste',g:'Fässer',f:'#b07a3a'},
 ...['Pilzhut','Stein','Kohle','Eisenerz','Golderz','Kristallerz','Grillpilz','Grillhamster','Heiltrank','Schwert','Schild','Steinschleuder','Bombe','Leiter'].map(k=>({n:k,k:k,g:'Gegenstände',f:'#7fb0e0'})),
 ...['Hamster','Riesenhamster','Spinne','Troll','Drachenbaby','Drache','Raupe','Fresspflanze'].map(k=>({n:k,k:k,g:'Monster',f:'#d9655b'}))];
let objStempel=null;
function objInfo(o){return OBJ.find(d=>d.k==o.k&&(d.i||'')==(o.i||''))||OBJ.find(d=>d.k==o.k)||{n:o.k,k:o.k,g:'?',f:'#ccc'}}
function objBei(x,y){const l=K.objekte||[];for(let i=l.length-1;i>=0;i--){if(Math.abs(l[i].x-x)<=2&&Math.abs(l[i].y-y)<=2)return i}return -1}
const FARBE=['#e05a4f','#4fa3e0','#5fc76a','#e0c34f','#b06fe0','#4fe0d0','#e08f4f','#cccccc'];
let KAT=[],KM={},K=null,M=3,stempel=null,sel=-1,zieh=null,maus=null,VERLAUF=[],fels=false,felsStart=null;
function felsModus(an){fels=an===undefined?!fels:an;felsStart=null;if(fels){stempel=null;sel=-1;palette()}else pt=false;$('felsknopf').classList.toggle('haupt',fels&&!pt);$('ptknopf').classList.toggle('haupt',pt);zeichne()}
// Friedenswand (Mod pt_wall, 04.12.): K.ptwall = {min, r:[[x,y,b,h],...]}; jedes Rechteck steht auch als Fels [0,x,y,b,h] in K.mat
let pt=false,ptLuecke=null,trennCache={key:'',erg:null};
function felsKnopf(){if(pt){pt=false;felsModus(true)}else felsModus()}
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
  else erg={warn:false,text:'Friedenswand trennt '+gebiete.length+' Gebiete: '+gebiete.map((g,i)=>'Gebiet '+(i+1)+': Spieler '+name(g.sp)).join(' | ')}}
 trennCache={key:key,erg:erg,luecke:ptLuecke};return erg}
function felsAusgleich(an){merken();K.fels_ausgleich=!!an;$('felsaus').checked=K.fels_ausgleich;zeichne()}
function felsBei(x,y){const m=K.mat||[];for(let i=m.length-1;i>=0;i--){const r=m[i];if(x>=r[1]&&x<r[1]+r[3]&&y>=r[2]&&y<r[2]+r[4])return i}return -1}
function merken(){VERLAUF.push(JSON.stringify(K));if(VERLAUF.length>100)VERLAUF.shift()}
function rueckgaengig(){if(!VERLAUF.length)return;K=JSON.parse(VERLAUF.pop());sel=-1;formular();zeichne()}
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
function palette(){const w=$('fwelt').value,a=$('fart').value,q=$('fsuche').value.toLowerCase();const p=$('palette');p.innerHTML='';const formen=new Set();
 if(a=='obj'){OBJ.filter(o=>!q||o.n.toLowerCase().includes(q)).forEach(o=>{const d=document.createElement('div');d.className='bs'+(objStempel==o?' an':'');
  const c=document.createElement('canvas');c.width=c.height=20;const g=c.getContext('2d');g.fillStyle=o.f;g.beginPath();g.arc(10,10,8,0,7);g.fill();d.appendChild(c);
  const t=document.createElement('div');t.className='t';t.innerHTML=esc(o.n)+'<br><span class="klein">'+esc(o.g)+(o.sp?' · Spieler wählbar':'')+'</span>';d.appendChild(t);
  d.onclick=()=>{objStempel=objStempel==o?null:o;stempel=null;sel=-1;if(fels)felsModus(false);palette();zeichne()};p.appendChild(d)});return}
 KAT.filter(b=>(w=='*'||b.welt==w)&&(a=='*'||b.art==a)&&(!q||b.n.includes(q))).filter(b=>{if(b.art!='start')return true;if(formen.has(b.form))return false;const mitF=KAT.find(x=>x.form==b.form&&x.art=='start'&&x.feuer);if(mitF&&!b.feuer)return false;formen.add(b.form);return true}).slice(0,400).forEach(b=>{
  const d=document.createElement('div');d.className='bs'+(stempel==b.n?' an':'');d.appendChild(minibild(b,44));
  const t=document.createElement('div');t.className='t';t.innerHTML=esc(b.art=='start'?b.form:b.n)+'<br><span class="klein">'+b.w+'×'+b.h+(b.art=='start'?' · Startplatz, Spieler frei wählbar':'')+'</span>';
  d.appendChild(t);d.onclick=()=>{stempel=stempel==b.n?null:b.n;objStempel=null;sel=-1;if(fels)felsModus(false);palette();zeichne()};p.appendChild(d)})}
function neu(){K={titel:'Neue Karte',spieler:2,w:256,h:256,zone:'Urwald',dichte:0,bausteine:[],mat:[]};api('/api/rahmen',{w:256,h:256}).then(r=>{K.mat=r.mat;VERLAUF=[];formular();einpassen()})}
function formular(){$('titel').value=K.titel;$('spieler').value=K.spieler;$('zone').value=K.zone;$('kw').value=K.w;$('kh').value=K.h;
 const ds=$('dichte');if(![...ds.options].some(o=>+o.value==K.dichte))ds.add(new Option('eigene ('+K.dichte+')',K.dichte));ds.value=K.dichte;$('hoehlen').value=K.hoehlen>0?'0.287':'0';$('fwelt').value=KURZ[K.zone]||'*';$('ptmin').value=K.ptwall&&K.ptwall.min?K.ptwall.min:60;$('felsaus').checked=!!K.fels_ausgleich;$('enden').checked=K.enden!==false;palette()}
async function loeschen(){const f=$('karten').value;if(!f)return;if(!f.startsWith('multi_dm_dre_'))return alert('Nur eigene Karten (aus dem Editor) können gelöscht werden.');
 if(!confirm('Karte '+f+' wirklich löschen?'))return;const r=await api('/api/loeschen',{datei:f});$('meldung').innerHTML=r.ok?'<span class="ok">Gelöscht: '+esc(f)+'</span>':'<span class="fehler">'+esc(r.fehler)+'</span>';lade()}
async function oeffnen(){const f=$('karten').value;if(!f)return;const r=await api('/api/oeffnen',{datei:f});if(!r.ok)return alert(r.fehler);
 K=r.karte;VERLAUF=[];if(!K.titel)K.titel=f.replace(/^multi_dm_|\.tcl$/g,'');if(!f.startsWith('multi_dm_dre_'))K.titel+=' (Kopie)';sel=-1;formular();einpassen()}
function groesse(){const w=Math.max(96,Math.min(640,Math.round(+$('kw').value/16)*16)),h=Math.max(96,Math.min(640,Math.round(+$('kh').value/16)*16));
 const alt=K.mat.length&&JSON.stringify(K.mat)==JSON.stringify(rahmenJS(K.w,K.h));K.w=w;K.h=h;if(alt)K.mat=rahmenJS(w,h);formular();zeichne()}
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
function info(n){return KM[n]||{n:n,w:8,h:8,z:'',welt:'allg',art:'sonst',sp:-1}}
function zeichne(){if(!K)return;const c=$('kv'),g=c.getContext('2d');c.width=K.w*M;c.height=K.h*M;$('ktitel').textContent='Karte: '+(K.titel||'');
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
 if(stempel&&maus){const t=info(stempel);g.globalAlpha=.5;malUmriss(g,t,maus.x*M,maus.y*M,M,'#d9a441');g.globalAlpha=1}
 (K.objekte||[]).forEach((o,i)=>{const d=objInfo(o);g.fillStyle=d.f;g.beginPath();g.arc(o.x*M,o.y*M,Math.max(4,M*1.6),0,7);g.fill();g.strokeStyle=i===selObj?'#fff':'#000';g.lineWidth=i===selObj?2:1;g.stroke();
  if(M>=2){g.fillStyle='#fff';g.font=Math.max(9,M*3)+'px system-ui';g.fillText((d.sp?'S'+(o.b+1)+' ':'')+d.n.replace(/^Fass: /,'F:'),o.x*M+M*2,o.y*M-M)}});
 if(objStempel&&maus){g.globalAlpha=.6;g.fillStyle=objStempel.f;g.beginPath();g.arc(maus.ox*M,maus.oy*M,Math.max(4,M*1.6),0,7);g.fill();g.globalAlpha=1}
 if(fels&&felsStart&&maus){const r=felsRechteck(felsStart,maus);g.fillStyle='rgba(120,125,135,.7)';g.fillRect(r[1]*M,r[2]*M,r[3]*M,r[4]*M);g.strokeStyle='#d9a441';g.strokeRect(r[1]*M+.5,r[2]*M+.5,r[3]*M,r[4]*M)}
 $('auswahl').textContent=sel>=0?K.bausteine[sel].n+' @ '+K.bausteine[sel].x+','+K.bausteine[sel].y:(stempel?'Setzen: '+(info(stempel).art=='start'?info(stempel).form:stempel):'');
 const ss=$('selsp'),istStart=sel>=0&&info(K.bausteine[sel].n).art=='start',istObj=selObj>=0&&K.objekte&&K.objekte[selObj]&&objInfo(K.objekte[selObj]).sp;ss.style.display=istStart||istObj?'':'none';
 if(istStart||istObj){if(ss.options.length!=8)ss.innerHTML=[0,1,2,3,4,5,6,7].map(s=>'<option value="'+s+'">Spieler '+(s+1)+'</option>').join('');ss.value=istObj?K.objekte[selObj].b:spOf(K.bausteine[sel])}
 if(selObj>=0&&K.objekte[selObj])$('auswahl').textContent=objInfo(K.objekte[selObj]).n+' @ '+K.objekte[selObj].x+','+K.objekte[selObj].y;pruefe(true)}
let problemIdx=new Set(),selObj=-1;
function pruefe(still){if(!K)return;const p=[],warn=[];problemIdx=new Set();const bs=K.bausteine;
 const starts={};bs.forEach((b,i)=>{const t=info(b.n);if(t.art=='start'){const sp=spOf(b);(starts[sp]=starts[sp]||[]).push(i);if(t.feuer===false)warn.push(b.n+': Diese Startplatz-Variante hat im Original keine Feuerstelle – sie wird im Spiel per Mod (mp_karten) ergänzt');if(t.welt!=KURZ[K.zone])warn.push(b.n+': Startplatz einer anderen Welt')}
  if(!KM[b.n])p.push(b.n+': unbekannter Baustein');
  if(b.x<0||b.y<0||b.x+t.w>K.w||b.y+t.h>K.h){p.push(b.n+' @'+b.x+','+b.y+': ragt über den Kartenrand');problemIdx.add(i)}
  else if(b.x<16||b.y<16||b.x+t.w>K.w-16||b.y+t.h>K.h-16)warn.push(b.n+' @'+b.x+','+b.y+': näher als 16 Felder am Rand (Generator-Bereich)')});
 for(let s=0;s<K.spieler;s++){const l=starts[s]||[];if(!l.length)p.push('Startplatz für Spieler '+(s+1)+' fehlt');if(l.length>1){p.push('Spieler '+(s+1)+' hat '+l.length+' Startplätze');l.forEach(i=>problemIdx.add(i))}}
 Object.keys(starts).forEach(s=>{if(+s>=K.spieler)warn.push('Startplatz für Spieler '+(+s+1)+' – die Karte ist aber für '+K.spieler+' Spieler')});
 (K.objekte||[]).forEach(o=>{if(!bs.some(b=>{const t=info(b.n);return o.x>=b.x&&o.x<b.x+t.w&&o.y>=b.y&&o.y<b.y+t.h}))warn.push(objInfo(o).n+' @'+o.x+','+o.y+': liegt in keinem Baustein (steckt dann in der Erde)')});
 bs.forEach((b,i)=>{const t=info(b.n);(K.mat||[]).forEach(r=>{const f=spielRechteck(r[1],r[2],r[3],r[4]);if(f&&b.x<=f[2]&&f[0]<b.x+t.w&&b.y<=f[3]&&f[1]<b.y+t.h)warn.push(b.n+' @'+b.x+','+b.y+': liegt teilweise unter Fels (Fels füllt keine Hohlräume – die Höhle bleibt offen, nur ihre Erdränder werden Fels)')})});
 ptAufraeumen();const ptl=ptListe();ptLuecke=null;$('ptzahl').textContent=ptl.length?ptl.length+' Friedenswand-Rechteck(e)':'keine Friedenswand';
 if(ptl.length){if(+K.dichte>0)p.push('Friedenswand nur mit Füllung „keine“ – Zufallshöhlen und -gänge des Generators können die Wand durchbrechen');
  const mn=+K.ptwall.min;if(!(mn>=1&&mn<=1440))p.push('Friedenszeit muss zwischen 1 und 1440 Minuten liegen');
  ptl.forEach(q=>{const e=spielRechteck(q[0],q[1],q[2],q[3]),wo='Friedenswand @'+q[0]+','+q[1];if(!e){p.push(wo+': liegt im Spiel außerhalb der Karte');return}
   bs.forEach((b,i)=>{const t=info(b.n);if(e[0]-1<b.x+t.w&&b.x<=e[2]+1&&e[1]-1<b.y+t.h&&b.y<=e[3]+1){p.push(wo+' (im Spiel x '+e[0]+'–'+e[2]+', y '+e[1]+'–'+e[3]+') überdeckt '+b.n+' @'+b.x+','+b.y+' (mit 1 Feld Rand) – die Höhle darunter bliebe offen');problemIdx.add(i)}});
   (K.mat||[]).forEach(r=>{if(r[0]!=0||istPT(r))return;const f=spielRechteck(r[1],r[2],r[3],r[4]);if(f&&f[0]<=e[2]&&e[0]<=f[2]&&f[1]<=e[3]&&e[1]<=f[3])warn.push(wo+' berührt anderen Fels @'+r[1]+','+r[2]+' – diese Felder bleiben Fels')});
   if(Math.min(q[2],q[3])<8)warn.push(wo+': nur '+Math.min(q[2],q[3])+' Felder dick – empfohlen 8 (Fernkampf durch dünne Wände ungeprüft)')});
  const tr=trennung();ptLuecke=trennCache.luecke||null;if(tr)warn.push(tr.text);
  if(!K.fels_ausgleich)warn.push('Friedenswand: Im Spiel liegt der Fels 16 Felder weiter rechts/unten und 1 Feld größer als die Rechtecke (gestrichelt gezeigt) – die Prüfungen rechnen mit der Spiel-Lage. Abhilfe: „Fels-Versatz ausgleichen“.')}
 if(K.fels_ausgleich)(K.mat||[]).forEach(r=>{if(r[3]<=1||r[4]<=1)warn.push('Fels @'+r[1]+','+r[2]+': nur 1 Feld breit/hoch – wird mit „Fels-Versatz ausgleichen“ nicht gespeichert')});
 for(let i=0;i<bs.length;i++){const a=info(bs[i].n);for(let j=i+1;j<bs.length;j++){const b=info(bs[j].n);
  if(bs[i].x<bs[j].x+b.w&&bs[j].x<bs[i].x+a.w&&bs[i].y<bs[j].y+b.h&&bs[j].y<bs[i].y+a.h){p.push(bs[i].n+' und '+bs[j].n+' überlappen');problemIdx.add(i);problemIdx.add(j)}}}
 {const ge=gangenden();if(ge.neu.length)warn.push(ge.neu.length+' offene Gangende(n) – werden beim Speichern mit Endstücken geschlossen (grün gestrichelt)');ge.hin.forEach(x=>warn.push(x))}
 $('pruef').innerHTML=(p.length?'<span class="fehler">'+p.length+' Problem(e):</span><ul>'+p.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>':'<span class="ok">Keine Probleme gefunden.</span>')+
  (warn.length?'<span class="klein">Hinweise:</span><ul>'+warn.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>':'')+'<div class="klein">'+bs.length+' Bausteine, '+(K.objekte||[]).length+' Objekte</div>';
 if(!still)zeichne();return p}
function zellenUeberlapp(pa,a,pb,b){if(!a.z||!b.z)return true;const x0=Math.max(pa.x,pb.x),x1=Math.min(pa.x+a.w,pb.x+b.w),y0=Math.max(pa.y,pb.y),y1=Math.min(pa.y+a.h,pb.y+b.h);
 for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++)if(a.z[(y-pa.y)*a.w+(x-pa.x)]!='0'&&b.z[(y-pb.y)*b.w+(x-pb.x)]!='0')return true;return false}
function trefferBei(x,y){for(let i=K.bausteine.length-1;i>=0;i--){const b=K.bausteine[i],t=info(b.n);if(x>=b.x&&x<b.x+t.w&&y>=b.y&&y<b.y+t.h)return i}return -1}
function rasterPos(e){const r=$('kv').getBoundingClientRect();return{x:Math.floor((e.clientX-r.left)/M),y:Math.floor((e.clientY-r.top)/M)}}
function snap(v){return Math.round(v/4)*4}
function felsRechteck(a,b){const x0=Math.max(0,Math.min(a.x,b.x)),y0=Math.max(0,Math.min(a.y,b.y)),x1=Math.min(K.w,Math.max(a.x,b.x)+4),y1=Math.min(K.h,Math.max(a.y,b.y)+4);return [0,x0,y0,Math.max(4,x1-x0),Math.max(4,y1-y0)]}
$('kv').addEventListener('mousemove',e=>{if(!K)return;const p=rasterPos(e);if(fels){maus={x:Math.floor(p.x/4)*4,y:Math.floor(p.y/4)*4};$('mauspos').textContent=p.x+', '+p.y;if(felsStart)zeichne();return}
 if(objStempel){maus={ox:p.x+0.5,oy:p.y+0.5};$('mauspos').textContent=p.x+', '+p.y;zeichne();return}const hi=trefferBei(p.x,p.y);$('mauspos').textContent=p.x+', '+p.y+(hi>=0?' · '+K.bausteine[hi].n:'');
 if(stempel){const t=info(stempel);maus={x:snap(p.x-t.w/2),y:snap(p.y-t.h/2)};zeichne()}
 else if(zieh){const b=K.bausteine[zieh.i];b.x=snap(p.x-zieh.dx);b.y=snap(p.y-zieh.dy);zeichne()}});
$('kv').addEventListener('mouseleave',()=>{maus=null;zeichne()});
$('kv').addEventListener('mousedown',e=>{if(!K||e.button!=0)return;const p=rasterPos(e);
 if(fels){felsStart={x:Math.floor(p.x/4)*4,y:Math.floor(p.y/4)*4,px:p.x,py:p.y};maus={x:felsStart.x,y:felsStart.y};zeichne();return}
 if(objStempel){merken();(K.objekte=K.objekte||[]).push({k:objStempel.k,x:p.x+0.5,y:p.y+0.5,b:objStempel.sp?0:-1,i:objStempel.i||''});selObj=K.objekte.length-1;sel=-1;if(!e.shiftKey){objStempel=null;palette()}zeichne();return}
 const oi=objBei(p.x+0.5,p.y+0.5);if(oi>=0){selObj=oi;sel=-1;zeichne();return}selObj=-1;
 if(stempel){merken();const t=info(stempel);const nb={x:snap(p.x-t.w/2),y:snap(p.y-t.h/2),n:stempel};if(t.art=='start')nb.sp=naechsterSpieler();K.bausteine.push(nb);if(!e.shiftKey&&info(stempel).art=='start'){stempel=null;palette()}zeichne();return}
 sel=trefferBei(p.x,p.y);if(sel>=0){merken();const b=K.bausteine[sel];zieh={i:sel,dx:p.x-b.x,dy:p.y-b.y}}zeichne()});
window.addEventListener('mouseup',()=>{zieh=null;if(fels&&felsStart&&maus){merken();
 if(pt&&maus.x==felsStart.x&&maus.y==felsStart.y&&felsBei(felsStart.px,felsStart.py)>=0){ptUmschalten(K.mat[felsBei(felsStart.px,felsStart.py)])}   // Klick auf vorhandenen Fels: Friedenswand an/aus
 else{const r=felsRechteck(felsStart,maus);(K.mat=K.mat||[]).push(r);if(pt){K.ptwall=K.ptwall||{min:+$('ptmin').value||60,r:[]};if(!istPT(r))K.ptwall.r.push([r[1],r[2],r[3],r[4]])}}
 felsStart=null;zeichne()}});
$('kv').addEventListener('contextmenu',e=>{e.preventDefault();if(stempel){stempel=null;palette();zeichne();return}const p=rasterPos(e);
 if(objStempel){objStempel=null;palette();zeichne();return}
 const oi=objBei(p.x+0.5,p.y+0.5);if(oi>=0){merken();K.objekte.splice(oi,1);selObj=-1;zeichne();return}
 if(fels){const fi=felsBei(p.x,p.y);if(fi>=0){merken();K.mat.splice(fi,1);ptAufraeumen();zeichne()}return}const i=trefferBei(p.x,p.y);if(i>=0){merken();K.bausteine.splice(i,1);sel=-1;zeichne()}});
window.addEventListener('keydown',e=>{if(e.target.tagName=='INPUT')return;if((e.key=='Delete'||e.key=='Backspace')&&selObj>=0){merken();K.objekte.splice(selObj,1);selObj=-1;zeichne();return}if((e.key=='Delete'||e.key=='Backspace')&&sel>=0){merken();K.bausteine.splice(sel,1);sel=-1;zeichne()}
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()=='z'){e.preventDefault();rueckgaengig()}
 if(e.key=='Escape'){stempel=null;sel=-1;if(fels)felsModus(false);palette();zeichne()}
 if(/^[1-8]$/.test(e.key)&&((sel>=0&&info(K.bausteine[sel].n).art=='start')||selObj>=0))spielerSetzen(+e.key-1)});
async function speichern(){K.titel=$('titel').value.trim();if(!K.titel)return alert('Bitte einen Namen eingeben');const p=pruefe();
 if(p.length&&!confirm('Es gibt '+p.length+' Problem(e). Trotzdem speichern?'))return;const r=await api('/api/speichern',{karte:K});
 $('meldung').innerHTML=r.ok?'<span class="ok">Gespeichert: '+esc(r.datei)+'</span>'+(r.warnungen&&r.warnungen.length?'<ul>'+r.warnungen.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>':''):'<span class="fehler">'+esc(r.fehler)+'</span>';lade()}
async function testen(){if(!K.dichte){$('meldung').innerHTML='<span class="ok">Füllung „keine“: Das Spiel legt nur deine Bausteine ab – kein Generator, immer zuverlässig.</span>';return}$('meldung').textContent='Generator läuft im Spiel … (bis zu 40 s)';const r=await api('/api/testen',{karte:K});
 $('meldung').innerHTML=r.ok?(r.gut>=8?'<span class="ok">':'<span class="fehler">')+'Generator: '+r.gut+' von '+r.laeufe.length+' Läufen erfolgreich</span> <span class="klein">('+r.laeufe.join(', ')+' Bausteine)</span>'+
  (r.gut<r.laeufe.length&&r.gut>0?'<br><span class="klein">Einzelne Fehlläufe sind normal – das Spiel versucht es bis zu 10-mal und nimmt sonst „keine Füllung“ (Mod mp_karten).</span>':'')+(r.gut==0?'<br><span class="fehler">Mit dieser Anordnung findet der Generator keine Füllung – das Spiel legt dann nur deine Bausteine ab. Tipp: Bausteine um 4–8 Felder verschieben oder „keine“ wählen.</span>':''):'<span class="fehler">'+esc(r.fehler)+'</span>'}
async function lade(){const s=await api('/api/stand');$('spiel').textContent=s.spiel_ok?'Spiel: '+s.spielordner:'Spielordner nicht gesetzt';
 if(!s.spiel_ok){const p=prompt('Spielordner (mit Unterordner data):','');if(p){await api('/api/spielordner',{spielordner:p});return lade()}}
 $('karten').innerHTML='<option value="">Karte öffnen …</option>'+s.karten.map(k=>'<option>'+esc(k)+'</option>').join('');return s}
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
 K.mat.push([0,224,4,8,170],[0,4,156,232,8]);p=pruefe();txt=$('pruef').textContent;out.push('PT mit Ausgleichsrahmen: trennt nicht='+txt.includes('trennt nicht')+', trennt 2 Gebiete='+txt.includes('trennt 2 Gebiete')+', berührt Rahmen='+txt.includes('berührt anderen Fels')+', Probleme: '+(p.join(' | ')||'keine'));
 K.dichte=0.31;p=pruefe();out.push('PT mit Füllung: '+(p.join(' | ')||'keine Probleme'));K.dichte=0;
 klick(6,100);out.push('Klick auf linken Rahmen (PT an): '+ptListe().length);klick(6,100);out.push('noch einmal (PT aus): '+ptListe().length);
 K.bausteine.push({x:120,y:100,n:'urw_hol_027_d'});p=pruefe();out.push('PT über Baustein: '+p.filter(x=>x.includes('überdeckt')).length+' Problem(e)');K.bausteine.pop();
 ptMinSetzen(0);p=pruefe();out.push('Friedenszeit 0: '+(p.join(' | ')||'keine Probleme'));$('ptmin').value=2;ptMinSetzen(2);
 klick(110,100,'rechts');out.push('Rechtsklick auf PT: '+ptListe().length+' PT, mat '+K.mat.length);rueckgaengig();out.push('rückgängig: '+ptListe().length+' PT, Minuten '+K.ptwall.min);
 ptModus(false);out.push('PT-Modus aus: fels='+fels+' pt='+pt);
 // Fels-Versatz ausgleichen (04.12.): Spiel-Lage = gezeichnet, Rahmen bleibt im Spiel, Versatz-Hinweis nur ohne Häkchen
 K={titel:'FA-Selbsttest',spieler:2,w:256,h:192,zone:'Urwald',dichte:0,bausteine:[{x:32,y:48,n:'multi_urw_start_010_a_0',sp:0},{x:180,y:48,n:'multi_urw_start_010_b_1',sp:1}],mat:rahmenJS(256,192),ptwall:{min:60,r:[[108,4,8,184]]}};
 K.mat.push([0,108,4,8,184]);VERLAUF=[];formular();zeichne();
 const fa=()=>'Rahmen '+K.mat.slice(0,4).map(r=>JSON.stringify(spielRechteck(r[1],r[2],r[3],r[4]))).join(' ')+' PT '+JSON.stringify(spielRechteck(108,4,8,184));
 p=pruefe();txt=$('pruef').textContent;out.push('FA aus: '+fa()+' | trennt 2 Gebiete='+txt.includes('trennt 2 Gebiete')+', Versatz-Hinweis='+txt.includes('16 Felder weiter')+', Häkchen='+$('felsaus').checked);
 felsAusgleich(true);p=pruefe();txt=$('pruef').textContent;out.push('FA an: '+fa()+' | trennt 2 Gebiete='+txt.includes('trennt 2 Gebiete')+', Versatz-Hinweis='+txt.includes('16 Felder weiter')+', Häkchen='+$('felsaus').checked+', Probleme: '+(p.join(' | ')||'keine'));
 K.mat.push([0,60,60,1,8]);p=pruefe();txt=$('pruef').textContent;out.push('FA an, 1 Feld breit: Hinweis='+txt.includes('nur 1 Feld breit')+', spielRechteck='+JSON.stringify(spielRechteck(60,60,1,8)));K.mat.pop();
 rueckgaengig();out.push('rückgängig FA: an='+!!K.fels_ausgleich+', Häkchen='+$('felsaus').checked);
 const d=document.createElement('pre');d.id='testergebnis';d.style.cssText='position:fixed;left:10px;bottom:10px;background:#000c;color:#9f9;padding:8px;font:12px monospace;z-index:9;max-width:900px;white-space:pre-wrap';
 d.textContent=out.join('\n');document.body.appendChild(d);window.TESTERGEBNIS=out}
function filterFuellen(){$('fwelt').innerHTML='<option value="*">alle Welten</option>'+Object.keys(WELT).map(k=>'<option value="'+k+'">'+WELT[k]+'</option>').join('');
 $('fart').innerHTML='<option value="*">alle Arten</option>'+Object.keys(ART).map(k=>'<option value="'+k+'">'+ART[k]+'</option>').join('')}
if(window.VORLADEN&&VORLADEN.kat.length){KAT=VORLADEN.kat;KAT.forEach(b=>KM[b.n]=b);filterFuellen();if(VORLADEN.zoom)M=VORLADEN.zoom;
 if(VORLADEN.karte){K=VORLADEN.karte;if(!K.titel)K.titel=K.datei;formular();zeichne()}else{K={titel:'Neue Karte',spieler:2,w:256,h:256,zone:'Urwald',dichte:0,bausteine:[],mat:rahmenJS(256,256)};formular();zeichne()}lade();if(VORLADEN.selbsttest)selbsttest()}
else (async()=>{const s=await lade();if(!s.spiel_ok)return;KAT=await api('/api/katalog');KAT.forEach(b=>KM[b.n]=b);
 filterFuellen();neu()})();
</script></body></html>"""


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--port" in a: PORT = int(a[a.index("--port") + 1])
    if "--spiel" in a:
        e = einstellungen(); e["spielordner"] = a[a.index("--spiel") + 1]; speichere_einstellungen(e)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    url = f"http://127.0.0.1:{PORT}/"
    print(f"Diggles Karteneditor läuft: {url}  (beenden mit Strg+C)")
    if "--ohne-browser" not in a: threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
