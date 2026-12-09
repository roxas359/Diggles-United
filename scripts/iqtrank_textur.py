#!/usr/bin/env python3
"""Diggles-RE (eigener Code, 29.11.2026, Nutzerwunsch: IQ-Trank in der Welt blau): erzeugt LOKAL eine blaue Fassung der Umgebungs-Textur
des Trank-Modells (enviro_gold in data/Texture/m064 und Gray, Foto-Test 29.11.: der Trank ist golden; das Jungbrunnentrank-Modell steht in 3db/nahrung.3db).
Die abgeleitete Datei ist eine veraenderte Spieldatei: Sie entsteht auf jedem PC aus dem eigenen Original und kommt NICHT ins Git.
Aufruf: iqtrank_textur.py <Spielordner> [<Zielordner>]   (ohne Ziel: direkt in <Spielordner>/data/Texture/<stufe>/enviro_rot_dre_iq.tga)
"""
import os, struct, sys

FAKTOR = (1.35, 0.75, 0.30)   # B, G, R (TGA speichert BGRA) -> kraeftiges Blau
STUFEN = ("m064", "Gray", "m128", "m256")
NAME, NEU = "enviro_gold", "enviro_gold_dre_iq"


def umfaerben(daten):
    idl, typ = daten[0], daten[2]
    w, h = struct.unpack("<HH", daten[12:16]); bpp = daten[16] // 8
    if typ != 2 or bpp not in (3, 4):
        raise SystemExit(f"unerwartetes TGA-Format (Typ {typ}, {bpp * 8} bit)")
    kopf = daten[:18 + idl]; px = bytearray(daten[18 + idl:18 + idl + w * h * bpp]); rest = daten[18 + idl + w * h * bpp:]
    for i in range(0, len(px), bpp):
        b, g, r = px[i], px[i + 1], px[i + 2]
        l = 0.11 * b + 0.59 * g + 0.30 * r
        px[i] = min(255, int(l * FAKTOR[0])); px[i + 1] = min(255, int(l * FAKTOR[1])); px[i + 2] = min(255, int(l * FAKTOR[2]))
    return bytes(kopf) + bytes(px) + rest


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    spiel = sys.argv[1]; ziel = sys.argv[2] if len(sys.argv) > 2 else None
    n = 0
    for s in STUFEN:
        q = os.path.join(spiel, "data", "Texture", s, NAME + ".tga")
        if not os.path.isfile(q):
            continue
        zo = os.path.join(ziel, s) if ziel else os.path.dirname(q)
        os.makedirs(zo, exist_ok=True)
        open(os.path.join(zo, NEU + ".tga"), "wb").write(umfaerben(open(q, "rb").read())); n += 1
        print(f"{s}: {os.path.join(zo, NEU + '.tga')}")
    if not n:
        raise SystemExit("keine Quelle gefunden")


if __name__ == "__main__":
    main()
