#!/usr/bin/env python3
"""Diggles-RE (11.12.2026, Plan PLAN_SOLO_NAECHSTE_1212 „Kartenvorschau“): Vorschaubilder der Mehrspieler-Karten für die Lobby.

Zeichnet jede Karte data/GameScripts/multi_*.tcl aus ihren Bausteinen (Zellen der Vorlagen aus data/Templates, wie der Karteneditor),
Fels-Rechtecken {mat …} und der Friedenswand: Erde je Welt, Fels grau, Höhlen dunkel, Startplätze warm hervorgehoben. Was der Zufalls-
Generator später dazubaut (Füllung > 0), ist unbekannt und bleibt neutrale Erde. Ausgabe im Spielordner (nur lokal, nicht im Release):
  data/GUI/docpix/dre_vorschau/<karte>.tga   32 bit, höchstens GROESSE Pixel auf der langen Seite
  data/GUI/docpix/dre_vorschau/<karte>.pos   je Startposition eine Zeile „k fx fy nummer“ (k = 0..n-1 nach aufsteigender Spielernummer
                                             der Startvorlage wie starter_karten v3; fx/fy = Mitte der Startvorlage, Anteil 0..1)
Die Hülle (ab nacht120) zeigt das Bild in der Lobby rechts neben der Kartenliste und schreibt die Zeilennummern der Spieler an die
Startplätze. Aufruf: kartenvorschau.py SPIELORDNER [--alle] [karte.tcl ...]  (ohne Karten: nur fehlende/veraltete Bilder)."""
import os, re, struct, sys, time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import dre_karteneditor as ke  # noqa: E402

GROESSE = 600
# 11.12. mittags (Nutzer, Lobby-Entwurf C): dunkler und schlichter wie die Wiggles-Menüs, Friedenswand gedämpftes Sandgrau statt Gold
# Test im Spiel (Hülle nacht125): die Lobby hellt die Oberfläche beim Überblenden stark auf -> Farben halb so hell wie im Entwurf.
_SKRIPT_ZEIT = os.path.getmtime(os.path.abspath(__file__))   # Bilder älter als dieses Skript gelten als veraltet (neue Farben nach git pull)
_H, _GRAU = 0.5, 0.35   # halb so hell, 35 % Richtung Grau (sonst Rotstich in der Lobby)
def _d(v):
    g = sum(v) / 3
    return tuple(int((c * (1 - _GRAU) + g * _GRAU) * _H) for c in v)
ERDE = {k: _d(v) for k, v in {"Urwald": (66, 52, 38), "Metall": (58, 57, 60), "Kristall": (50, 54, 72), "Lava": (72, 46, 34)}.items()}
FELS, HOEHLE, RAND, START, START_RAND, WAND = (_d(v) for v in ((100, 97, 92), (22, 18, 14), (46, 36, 26), (92, 76, 46), (120, 100, 60), (140, 130, 105)))
ORDNER = os.path.join("data", "GUI", "docpix", "dre_vorschau")


def ordner(spiel):
    """Zielordner mit der Schreibweise, die im Spielordner schon existiert. WICHTIG (11.12.): Unter Linux/Wine darf es neben data/GUI
    kein zweites data/gui geben - Wine nimmt dann den falschen Ordner und das Spiel findet keine Schriften mehr (Menü ohne Text)."""
    p = spiel
    for teil in ORDNER.split(os.sep):
        treffer = [e for e in (os.listdir(p) if os.path.isdir(p) else []) if e.lower() == teil.lower()]
        p = os.path.join(p, treffer[0] if treffer else teil)
    return p


def tga_schreiben(pfad, w, h, rgb):
    """rgb: bytearray w*h*3 (Zeilen von oben); TGA 32 bit unkomprimiert, Zeilen von unten (Kopf-Merker 0x08)."""
    kopf = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, w, h, 32, 0x08)
    out = bytearray(kopf)
    for y in range(h - 1, -1, -1):
        z = rgb[y * w * 3:(y + 1) * w * 3]
        zeile = bytearray(w * 4)
        zeile[0::4] = z[2::3]; zeile[1::4] = z[1::3]; zeile[2::4] = z[0::3]; zeile[3::4] = b"\xff" * w
        out += zeile
    tmp = pfad + ".neu"
    with open(tmp, "wb") as f: f.write(out)
    os.replace(tmp, pfad)


def bauen(spiel, datei):
    """-> (w, h, rgb, positionen) oder None. positionen = [(k, fx, fy, nummer), ...]"""
    k = ke.karte_lesen(os.path.join(spiel, "data", "GameScripts", datei))
    kat = {e["n"]: e for e in ke.katalog(spiel)}
    W, H = max(8, k["w"]), max(8, k["h"])
    zelle = bytearray(W * H)   # 0 Erde, 1 Fels, 2 Höhle, 3 Startplatz-Höhle, 4 Friedenswand
    starts = []
    for b in k["bausteine"]:
        e = kat.get(b["n"])
        if not e: continue
        bw, bh, z = e["w"], e["h"], e["z"]
        ist_start = e["art"] == "start"
        if z and len(z) == bw * bh:
            for j in range(bh):
                y = b["y"] + j
                if y < 0 or y >= H: continue
                zeile = z[j * bw:(j + 1) * bw]
                for i, c in enumerate(zeile):
                    if c == "0": continue
                    x = b["x"] + i
                    if 0 <= x < W:
                        zelle[y * W + x] = 1 if c == "1" else (3 if ist_start else 2)
        if ist_start:
            nr = b.get("sp", e["sp"] if e["sp"] >= 0 else 0)
            starts.append((nr, (b["x"] + bw / 2) / W, (b["y"] + bh / 2) / H))
    for r in k.get("mat", []):
        if len(r) < 5: continue
        _, x0, y0, bw, bh = r[:5]
        for y in range(max(0, y0), min(H, y0 + bh)):
            for x in range(max(0, x0), min(W, x0 + bw)): zelle[y * W + x] = 1
    for r in (k.get("ptwall") or {}).get("r", []):
        if len(r) < 4: continue
        x0, y0, bw, bh = r[:4]
        for y in range(max(0, y0), min(H, y0 + bh)):
            for x in range(max(0, x0), min(W, x0 + bw)): zelle[y * W + x] = 4
    s = GROESSE / max(W, H)
    w, h = max(1, round(W * s)), max(1, round(H * s))
    erde = ERDE.get(k.get("zone"), ERDE["Urwald"])
    farbe = {0: erde, 1: FELS, 2: HOEHLE, 3: START, 4: WAND}
    rgb = bytearray(w * h * 3)
    for py in range(h):
        cy = min(H - 1, int(py / s))
        for px in range(w):
            cx = min(W - 1, int(px / s))
            t = zelle[cy * W + cx]
            f = farbe[t]
            if t in (2, 3):   # Höhlenrand: Nachbarzelle fest -> dunkler bzw. heller Rand
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < W and 0 <= ny < H and zelle[ny * W + nx] in (0, 1):
                        f = RAND if t == 2 else START_RAND
                        break
            o = (py * w + px) * 3
            rgb[o:o + 3] = bytes(f)
    nummern = sorted({n for n, _, _ in starts})
    pos = sorted(((nummern.index(n), fx, fy, n) for n, fx, fy in starts), key=lambda p: p[0])
    return w, h, rgb, pos


def schreiben(spiel, datei):
    r = bauen(spiel, datei)
    if not r: return False
    w, h, rgb, pos = r
    od = ordner(spiel); os.makedirs(od, exist_ok=True)
    basis = os.path.join(od, datei[:-4])
    tga_schreiben(basis + ".tga", w, h, rgb)
    with open(basis + ".pos.neu", "w", encoding="ascii") as f:
        for k, fx, fy, n in pos: f.write(f"{k} {fx:.4f} {fy:.4f} {n}\n")
    os.replace(basis + ".pos.neu", basis + ".pos")
    return True


def alle(spiel, nur_neue=True, dateien=None):
    gs = os.path.join(spiel, "data", "GameScripts")
    if not os.path.isdir(gs): return {"ok": False, "fehler": "Spielordner ohne data/GameScripts"}
    liste = dateien or sorted(f for f in os.listdir(gs) if re.fullmatch(r"multi_[A-Za-z0-9_\-]+\.tcl", f))
    od = ordner(spiel)
    neu, fehler, t0 = [], [], time.time()
    for f in liste:
        ziel = os.path.join(od, f[:-4] + ".tga")
        try:
            if nur_neue and not dateien and os.path.exists(ziel) and os.path.getmtime(ziel) >= max(os.path.getmtime(os.path.join(gs, f)), _SKRIPT_ZEIT): continue  # 11.12.: auch neu, wenn dieses Skript (Farben) neuer ist
            if schreiben(spiel, f): neu.append(f)
        except Exception as e:  # noqa: BLE001 - eine kaputte Karte soll die anderen nicht aufhalten
            fehler.append(f"{f}: {e}")
    return {"ok": True, "neu": neu, "fehler": fehler, "sekunden": round(time.time() - t0, 1)}


if __name__ == "__main__":
    if len(sys.argv) < 2: print(__doc__); sys.exit(1)
    args = [a for a in sys.argv[2:] if not a.startswith("--")]
    r = alle(sys.argv[1], nur_neue="--alle" not in sys.argv, dateien=args or None)
    print(f"{len(r.get('neu', []))} Vorschaubild(er) in {r.get('sekunden')} s; Fehler: {r.get('fehler') or 'keine'}")
