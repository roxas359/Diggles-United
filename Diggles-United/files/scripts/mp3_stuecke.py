#!/usr/bin/env python3
"""Diggles-RE (eigener Code, Schicht 1312, Frage 8): Sequenz-Sprachdateien an den Marken in Stuecke schneiden – ohne Neukodieren,
an MP3-Rahmengrenzen. Grund: seq_audiostream play a b startet die Wiedergabe neu und spult linear bis a vor (DigglesPort Run, Bericht
1312 §16.1b) – je spaeter die Marke, desto laenger der Haenger. Ein Stueck beginnt bei 0.

Aufruf: mp3_stuecke.py pruefe <Sound/Sequenzen>                       Format aller Dateien
        mp3_stuecke.py schneide <data> <ausgabeordner> [vorlauf_rahmen=2]  Stuecke + Liste dre_stuecke.txt
        mp3_stuecke.py erzeuge <data> <ausgabeordner>                    wie schneide + dateien.json (Erzeuger-Mod, dre_erzeuger.py)
Die Stuecke sind abgeleitete Spieldateien: nur lokal erzeugen (Modmanager/Spieler-PC), NIE ins Repo oder Release.
Ausgabe fuers Spiel: <data>/Sound/Sequenzen (Namen dre_<Clip>_<nr>.mp3, Liste dre_stuecke.txt) - gelesen von misc/dre_audio_stuecke.tcl.
Liste: je Zeile  <soundfile> <start> <stop> <stueckdatei> <versatz_s>   (versatz = Vorlauf vor der Marke im Stueck)
"""
import os, re, sys
BR = {1: [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320], 2: [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160]}
SR = {3: [44100, 48000, 32000], 2: [22050, 24000, 16000], 0: [11025, 12000, 8000]}


def rahmen(d):
    i = 0; out = []
    if d[:3] == b"ID3": i = 10 + ((d[6] & 0x7f) << 21 | (d[7] & 0x7f) << 14 | (d[8] & 0x7f) << 7 | (d[9] & 0x7f))
    while i + 4 <= len(d):
        h = int.from_bytes(d[i:i + 4], "big")
        if h >> 21 != 0x7ff: break
        ver = (h >> 19) & 3; bri = (h >> 12) & 15; sri = (h >> 10) & 3; pad = (h >> 9) & 1
        br = BR[1 if ver == 3 else 2][bri] * 1000; sr = SR[ver][sri]
        L = (144 if ver == 3 else 72) * br // sr + pad
        spf = 1152 if ver == 3 else 576
        out.append((i, L, spf / sr)); i += L
    return out, i


def main(a):
    if len(a) < 2: print(__doc__); return 1
    if a[0] == "pruefe":
        for f in sorted(os.listdir(a[1])):
            if not f.lower().endswith(".mp3"): continue
            d = open(os.path.join(a[1], f), "rb").read(); r, e = rahmen(d)
            if e != len(d) or not r: print(f, "UNVOLLSTAENDIG", e, len(d))
        print("geprueft"); return 0
    if a[0] == "schneide":
        data, aus = a[1], a[2]; vor = int(a[3]) if len(a) > 3 else 2
        os.makedirs(aus, exist_ok=True)
        mk = os.path.join(data, "Scripts", "sequences", "soundmarker"); liste = []; groesse = 0; cache = {}
        for t in sorted(os.listdir(mk)):
            txt = open(os.path.join(mk, t), encoding="latin-1").read().splitlines()
            sf = next((l.split()[1] for l in txt if l.startswith("soundfile")), None)
            if not sf: continue
            pfad = os.path.join(data, "Sound", "Sequenzen", sf)
            if not os.path.exists(pfad):   # 14.12.: GOG hat kleingeschriebene Namen (clip0013.mp3) - Windows/Wine ist das egal, Linux nicht
                if "_klein" not in cache:
                    sq = os.path.join(data, "Sound", "Sequenzen"); cache["_klein"] = {f.lower(): f for f in os.listdir(sq)} if os.path.isdir(sq) else {}
                echt = cache["_klein"].get(sf.lower())
                if not echt: print("fehlt:", sf); continue
                pfad = os.path.join(data, "Sound", "Sequenzen", echt)
            if sf not in cache:
                d = open(pfad, "rb").read(); r, _ = rahmen(d); zeiten = []; z = 0.0
                for (o, L, dt) in r: zeiten.append(z); z += dt
                cache[sf] = (d, r, zeiten)
            d, r, zeiten = cache[sf]
            if not r: print("keine MP3-Rahmen erkannt:", sf); continue   # 14.12.: sonst max() auf leerer Liste
            in_marken = False
            for l in txt:
                if l.strip() == "marker": in_marken = True; continue
                if not in_marken or not l.strip(): continue
                w = l.split()
                for (s, e) in ((w[1], w[2]), (w[3], w[4]) if len(w) > 4 else (None, None)):
                    if s is None: continue
                    s, e = float(s), float(e)
                    if e <= s: continue
                    key = (sf, "%.6f" % s, "%.6f" % e)
                    if any(x[:3] == key for x in liste): continue
                    i0 = max(0, max([k for k in range(len(r)) if zeiten[k] <= s + 1e-9] or [0]) - vor)
                    i1 = min(len(r), next((k for k in range(len(r)) if zeiten[k] >= e), len(r)) + 1)
                    name = "dre_%s_%04d.mp3" % (os.path.splitext(sf)[0], len([x for x in liste if x[0] == sf]))
                    stueck = d[r[i0][0]: r[i1 - 1][0] + r[i1 - 1][1]]
                    open(os.path.join(aus, name), "wb").write(stueck); groesse += len(stueck)
                    liste.append(key + (name, "%.6f" % (s - zeiten[i0])))
        open(os.path.join(aus, "dre_stuecke.txt"), "w", newline="\r\n").write("".join(" ".join(x) + "\n" for x in liste))
        print(len(liste), "Stuecke,", round(groesse / 1e6, 1), "MB"); return 0
    if a[0] == "erzeuge":      # 12.12. abends: fuer Erzeuger-Mods (testmods/dre_erzeuger.py) - Stuecke + dateien.json
        r = main(["schneide", a[1], a[2]] + a[3:])
        if r: return r
        import json
        fs = sorted(f for f in os.listdir(a[2]) if f.startswith("dre_") and (f.endswith(".mp3") or f == "dre_stuecke.txt"))
        json.dump([{"datei": "data/Sound/Sequenzen/" + f, "quelle": f} for f in fs], open(os.path.join(a[2], "dateien.json"), "w", encoding="utf-8"), indent=1)
        return 0
    print(__doc__); return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
