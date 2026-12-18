#!/usr/bin/env python3
"""Diggles-RE (eigener Code, 18.11.2026, Nutzerwunsch: Gast-Drachen-Ei gefärbt): erzeugt LOKAL eine dunkle Fassung der Ei-Textur.

Das Drachen-Ei (Modell swf_ei in metalltech.3db) benutzt die Textur gelbneb_saeule1 (Schale unten links). mp_koop meldet in txtinit.tcl
eine Variante an: def_texture gelbneb_saeule1 gelbneb_saeule1.tga gelbneb_saeule1_dre_gast.tga. Das Gast-Ei bekommt set_texturevariation 1.
Die abgeleitete Datei ist eine veränderte Spieldatei: Sie entsteht auf jedem PC aus dem eigenen Original und kommt NICHT ins Git
(decomp/testmods/mp_koop/erzeugt/ ist ignoriert). Färbung wie das dunkle Drachenbaby (Character_Drache_b_dunkel, Mittel-RGB ~74/58/50):
Helligkeit × dunkles Braun. Alpha bleibt.

Aufruf: gastei_textur.py <Spielordner>   (Ordner, der data/ enthält)
Ergebnis: decomp/testmods/mp_koop/erzeugt/{m256,m128,Gray}/gelbneb_saeule1_dre_gast.tga
"""
import os, struct, sys

FAKTOR = (0.36, 0.42, 0.50)   # B, G, R (TGA speichert BGRA) -> dunkles, leicht rötliches Braun
STUFEN = ("m256", "m128", "Gray")


def umfaerben(daten):
    idl, _cmt, typ = daten[0], daten[1], daten[2]
    w, h = struct.unpack("<HH", daten[12:16]); bpp = daten[16] // 8
    if typ != 2 or bpp not in (3, 4):
        raise SystemExit(f"unerwartetes TGA-Format (Typ {typ}, {bpp * 8} bit) - erwartet unkomprimiert 24/32 bit")
    kopf = daten[:18 + idl]; px = bytearray(daten[18 + idl:18 + idl + w * h * bpp]); rest = daten[18 + idl + w * h * bpp:]
    for i in range(0, len(px), bpp):
        b, g, r = px[i], px[i + 1], px[i + 2]
        l = 0.11 * b + 0.59 * g + 0.30 * r
        px[i] = min(255, int(l * FAKTOR[0])); px[i + 1] = min(255, int(l * FAKTOR[1])); px[i + 2] = min(255, int(l * FAKTOR[2]))
    return bytes(kopf) + bytes(px) + rest


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    spiel = sys.argv[1]
    _w = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    ziel = os.path.join(_w, "mods" if os.path.isdir(os.path.join(_w, "mods")) else "testmods", "mp_koop", "erzeugt")   # 17.12. (Plan 13): im Paket mods
    n = 0
    for st in STUFEN:
        q = None
        for kand in (os.path.join(spiel, "data", "Texture", st, "gelbneb_saeule1.tga"), os.path.join(spiel, "Data", "Texture", st, "gelbneb_saeule1.tga")):
            if os.path.isfile(kand):
                q = kand; break
        if not q:
            sys.exit(f"Original fehlt: data/Texture/{st}/gelbneb_saeule1.tga im Spielordner {spiel}")
        os.makedirs(os.path.join(ziel, st), exist_ok=True)
        out = os.path.join(ziel, st, "gelbneb_saeule1_dre_gast.tga")
        open(out, "wb").write(umfaerben(open(q, "rb").read()))
        n += 1
    print(f"gastei_textur: {n} Dateien erzeugt in {os.path.normpath(ziel)}")


if __name__ == "__main__":
    main()
