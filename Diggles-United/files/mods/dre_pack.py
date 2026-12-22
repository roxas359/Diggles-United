#!/usr/bin/env python3
"""Diggles-RE Modpack-Werkzeug (eigener Code, Kern des eigenen Modmanagers, MODMANAGER_KONZEPT.md).

Ein Modpack ist eine JSON-Datei:
  {"name": "MP-Basis", "version": "1", "mods": ["mp_playerlost", "../out/community/BugFix", ...]}
Mod-Einträge = Ordner mit mod.json, relativ zur Pack-Datei (oder zu --mods ORDNER). Reihenfolge = Einbau-Reihenfolge.
Ein Mod kann enthalten: "aenderungen" (Datei, alt, neu, anzahl – alles-oder-nichts) und "dateien" (ganze
Ersatzdateien: {"datei": Spielpfad, "quelle": Pfad im Mod-Ordner}) und "kopien" ({"datei": neu, "von_original":
Spielpfad} – Kopie der Original-Spieldatei, damit Originale nie im Mod selbst liegen müssen).

Aufruf:  dre_pack.py SPIELORDNER anwenden|pruefen PACKDATEI [--mods ORDNER]
  anwenden – für jede Datei, die ein Mod des Packs berührt: saubere Basis (<datei>.dre_orig bzw. "gibt es nicht"),
             dann alle Mods in Reihenfolge. Passt eine Fundstelle nicht, wird NICHTS geschrieben. Dateien, die das
             zuletzt angewendete Pack berührt hatte und das neue nicht mehr, werden auf das Original zurückgesetzt
             (bzw. gelöscht, wenn sie neu angelegt waren). Merkliste: <SPIELORDNER>/dre_stand.json.
  pruefen  – rechnet nur nach: je Datei passt / weicht ab.
Ausgabe: Pack-Prüfsumme (SHA-256 über Pfad + Inhalt aller berührten Dateien) – gleich auf allen PCs = gleicher Stand."""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dre_mod import lade, zustand  # noqa: E402

FEHLT = None   # Basis "Datei gibt es im Original nicht"


def lade_mod(ordner):
    m = lade(ordner); m["_ordner"] = ordner
    m.setdefault("dateien", []); m.setdefault("kopien", [])
    return m


# 17.12. (Polnisch-Test Steam): Das polnische Steam-Sprachpaket (Depot 1478654) bringt zwei Skripte in einem aelteren Stand mit
# (feste deutsche Ticker-Texte statt lmsg). Darauf passt kein Mod, der diese Dateien aendert - das ganze Pack liess sich nicht anwenden.
# Hier wird die Grundlage auf den Stand der en/de-Fassung angeglichen (nur diese Zeilen; das echte Original bleibt in .dre_orig).
# Damit ist auch die Pack-Pruefsumme dieselbe wie bei en/de.
_TICKER = 'newsticker new [net localid] -text "'
_PL_ANGLEICH = {
    "data/scripts/classes/story/gameobserver.tcl": [
        (b"\t\t\t\t" + (_TICKER + 'Spieler [expr $iPlayer + 1] ist ausgeschieden"').encode() + b"\r\n",
         b"\t\t\t\t" + (_TICKER + '[lmsg player_lost_[expr $iPlayer + 1]]"').encode() + b"\r\n//\t\t\t\t"
         + (_TICKER + 'Spieler [expr $iPlayer + 1] ist ausgeschieden"').encode() + b"\r\n"),
        (b"\t\t\t\t" + (_TICKER + 'Spieler [expr $iPlayer + 1] hat gewonnen"').encode() + b"\r\n",
         b"\t\t\t\t" + (_TICKER + '[lmsg player_won_[expr $iPlayer + 1]]"').encode() + b"\r\n//\t\t\t\t"
         + (_TICKER + 'Spieler [expr $iPlayer + 1] hat gewonnen"').encode() + b"\r\n")],
    "data/scripts/classes/zwerg/z_work_common.tcl": [
        (b'-text "[get_objclass $building] [lmsg wurdeerobert]"', b'-text "[lmsg [get_objclass $building]] [lmsg wurdeerobert]"')],
}


def _angleichen(d, b):
    r = _PL_ANGLEICH.get(d.replace("\\", "/").lower())
    if not r or b is FEHLT: return b
    for alt, neu in r:
        if alt in b and neu not in b: b = b.replace(alt, neu)
    return b


def _fall(spiel, d):
    """17.12. (Polnisch-Test Steam): Im polnischen Sprachpaket heissen Sprachdateien teils anders gross/klein (data/MESSAGES.TXT).
    Unter Linux (Gross-/Kleinschreibung zaehlt) den echten Namen nehmen - sonst galt die Datei als fehlend bzw. es entstand eine
    zweite Datei daneben. Nur Sprachdateien (nicht in der Pruefsumme), damit die Pack-Pruefsumme gleich bleibt."""
    if not sprachdatei(d): return d
    p = os.path.join(spiel, d)
    if os.path.exists(p) or os.path.exists(p + ".dre_orig") or os.path.exists(p + ".dre_neu"): return d
    teile, ort, echt = d.replace("\\", "/").split("/"), spiel, []
    for t in teile:
        try: k = [x for x in os.listdir(ort) if x.lower() == t.lower()]
        except OSError: return d
        if not k: return d
        k = t if t in k else k[0]; echt.append(k); ort = os.path.join(ort, k)
    return "/".join(echt)


def _pl_meldungen(d, s):
    """17.12.: polnische messages-Datei (jeder Eintrag mit pl-Zeile) - dort passen die Anker der en/de-Textaenderungen nicht."""
    return s is not FEHLT and d.replace("\\", "/").lower().endswith("data/messages.txt") and s.count(b'\npl "') * 2 > s.count(b'## "') > 100


def _pl_ergaenzen(s, neu):
    """17.12.: Neue Eintraege (## "Schluessel") einer Textaenderung, die es in der polnischen Datei noch nicht gibt, hinten anhaengen.
    Ohne eigene pl-Zeile bekommt der Eintrag den englischen (sonst deutschen) Text als pl-Zeile. Bestehende polnische Texte bleiben."""
    import re
    for blk in re.split(rb"\r?\n(?=## \")", neu):
        m = re.match(rb'## "([^"\r\n]+)"', blk.lstrip())
        if not m or re.search(rb'(^|\n)## "' + re.escape(m.group(1)) + rb'"\s*(\r?\n|$)', s): continue
        zeilen = [z for z in blk.strip().replace(b"\r\n", b"\n").split(b"\n") if z.strip()]   # pl-Zeile ergaenzt _pl_auffuellen
        if not s.endswith(b"\n"): s += b"\r\n"
        s += b"\r\n" + b"\r\n".join(zeilen) + b"\r\n"
    return s


# 17.12.: polnische Texte fuer neue Eintraege unserer Mods ohne pl-Zeile (sonst englischer Ersatz). Nur Anzeige.
_PL_TEXTE = {"Enable_1": "Wł.", "Enable_0": "Wył.", "Game_Manager": "Menedżer gry",
             "Generation_Hinweis": "Wył. = brak nowych obszarów, fabuła też się zatrzymuje",
             "Generation_NurHost": "Tylko host może zmienić generowanie.", "Disconnect": "Rozłącz", "Surrender": "Poddaj się",
             "Really surrender?": "Na pewno się poddać?", "transport": "nosi", "fight": "walczy z",
             "DreUndoAll": "Usuń wszystkie oznaczenia", "Host co-op campaign": "Kampania co-op", "enable": "uzbrój",
             "defuse": "rozbrój", "Bombe": "bomba"}
_PL_TEXTE.update({f"player_lost_{i}": f"Gracz {i} odpadł" for i in range(1, 9)})
_PL_TEXTE.update({f"player_won_{i}": f"Gracz {i} wygrał" for i in range(1, 9)})


def _pl_auffuellen(s):
    """17.12.: In der polnischen messages-Datei braucht jeder Eintrag eine pl-Zeile - fehlt sie (neuer Eintrag eines Mods), den englischen
    (sonst deutschen) Text nehmen. pl-Zeilen der Mods stehen teils als UTF-8 drin (z. B. PowerPotion „NapÃ³j mocy“); das Spiel liest
    Windows-1250 -> umkodieren, sonst erscheinen Zeichensalat-Buchstaben."""
    z = s.split(b"\r\n"); aus, i = [], 0
    while i < len(z):
        if not z[i].startswith(b'## "'): aus.append(z[i]); i += 1; continue
        j = i + 1
        while j < len(z) and not z[j].startswith(b'## "'): j += 1
        blk = z[i:j]
        for k, l in enumerate(blk):
            if l.startswith(b'pl "') and any(c > 127 for c in l):
                try: blk[k] = l.decode("utf-8").encode("cp1250", "replace")
                except UnicodeDecodeError: pass
        pli = [k for k, l in enumerate(blk) if l.startswith(b'pl "')]
        en = [l for l in blk if l.startswith(b'en "')]
        if not pli or (en and blk[pli[0]][2:] == en[0][2:]):   # keine pl-Zeile oder nur der englische Platzhalter
            sl = blk[0][4:blk[0].find(b'"', 4)].decode("cp1250", "replace")
            neu = None
            if sl in _PL_TEXTE: neu = b'pl "' + _PL_TEXTE[sl].encode("cp1250", "replace") + b'"'
            elif sl.endswith("_"):   # BetterStorage-Stellvertreter (Holzkiepe_ ...) - polnischer Text des Originals
                import re
                m = re.search(rb'(?:^|\n)## "' + re.escape(sl[:-1].encode("cp1250", "replace")) + rb'"\r\n(?:[a-z]{2} "[^\r\n]*\r\n)*?pl ("[^\r\n]*")', s)
                if m: neu = b"pl " + m.group(1)
            if neu is None and not pli:
                ers = en or [l for l in blk if l.startswith(b'de "')]
                if ers: neu = b"pl" + ers[0][2:]
            if neu is not None:
                if pli: blk[pli[0]] = neu
                else: blk.insert(1, neu)
        aus += blk; i = j
    return b"\r\n".join(aus)


def basis(spiel, d):
    p = os.path.join(spiel, d)
    if os.path.exists(p + ".dre_orig"): return _angleichen(d, open(p + ".dre_orig", "rb").read())
    if os.path.exists(p + ".dre_neu"): return FEHLT
    return _angleichen(d, open(p, "rb").read()) if os.path.exists(p) else FEHLT


WARNUNGEN = []   # 01.12. (MM): Hinweise beim Rechnen (Ersatzdatei ueberschreibt Aenderungen, Unvertraeglichkeit "warnung")


def grundname(n):
    """01.12. (MM): Mod-Name ohne Fassung (mp_koop_v16 / DreLager_1.3 / "Recycling (MP)" -> mp_koop / DreLager / Recycling)."""
    import re
    n = str(n).strip()
    n = re.sub(r"\s*\(MP\)$", "", n)
    n = re.sub(r"(_v\d+[a-z]*|_\d+(\.\d+)*)$", "", n)
    return n.lower()


def abhaengigkeiten_pruefen(mods):
    """01.12. (MM, Idee aus DigglesModManager 1.4.0, eigener Code): "braucht" = Liste von Mod-Namen, die im Pack VOR diesem Mod stehen
    muessen (fehlt/danach -> Abbruch). "nach" = nur Reihenfolge (falls im Pack, dann vorher). "unvertraeglich" = Liste {name, art
    fehler|warnung, grund}; gilt in beide Richtungen, fehler -> Abbruch, warnung -> WARNUNGEN."""
    pos = {}
    for i, m in enumerate(mods): pos.setdefault(grundname(m.get("name", "")), i)
    fehler = []
    for i, m in enumerate(mods):
        n = m.get("name", "?")
        for b in m.get("braucht", []) or []:
            j = pos.get(grundname(b))
            if j is None: fehler.append(f"{n} braucht {b} - fehlt im Pack")
            elif j > i: fehler.append(f"{n} braucht {b} - steht im Pack danach (bitte {b} weiter nach oben schieben)")
        for b in m.get("nach", []) or []:
            j = pos.get(grundname(b))
            if j is not None and j > i: fehler.append(f"{n} soll nach {b} kommen - steht davor")
        for u in m.get("unvertraeglich", []) or []:
            un = u.get("name") if isinstance(u, dict) else u
            if grundname(un) in pos and grundname(un) != grundname(n):
                art = (u.get("art") if isinstance(u, dict) else None) or "fehler"
                grund = (u.get("grund") if isinstance(u, dict) else "") or ""
                t = f"{n} und {un} vertragen sich nicht" + (f" ({grund})" if grund else "")
                if art == "warnung": WARNUNGEN.append(t)
                else: fehler.append(t)
    if fehler: raise ValueError("Voraussetzungen: " + "; ".join(fehler))


def protokoll(spiel, zeilen):
    """01.12. (MM): Anwenden-Protokoll neben dre_stand.json (dre_pack.log, ab 1 MB eine Sicherung .1)."""
    import time
    try:
        p = os.path.join(spiel, "dre_pack.log")
        if os.path.exists(p) and os.path.getsize(p) > 1 << 20:
            if os.path.exists(p + ".1"): os.remove(p + ".1")
            os.rename(p, p + ".1")
        with open(p, "a", encoding="utf-8") as f:
            st = time.strftime("%Y-%m-%d %H:%M:%S")
            for z in zeilen: f.write(f"{st} {z}\n")
    except OSError: pass


ALT_ORDNER = "aeltere_fassungen"   # 20.11. (Punkt 8): aeltere Fassungen eines Mods, alte Packs finden sie hier automatisch
AUSGELASSEN = []   # 20.11.: ausgelassene Sprachdatei-Änderungen (andere Sprachfassung)
TEXT_PASST_NICHT = []   # 04.12.: davon Dateien, die es gibt, deren Anker aber nicht passt


def berechne(spiel, mods):
    """Soll-Stand je Datei. Wirft ValueError, wenn ein Mod nicht passt (dann wird nichts geschrieben)."""
    del WARNUNGEN[:]; del TEXT_PASST_NICHT[:]
    abhaengigkeiten_pruefen(mods)
    for m in mods:      # 17.12.: Sprachdateien mit anderer Gross-/Kleinschreibung (polnisches Steam-Paket) unter dem echten Namen
        for k in ("aenderungen", "dateien", "kopien"):
            for x in m.get(k, []): x["datei"] = _fall(spiel, x["datei"])
    for m in mods:      # 12.12. (vorbereitet, Bericht 1312 Frage 8/11): Erzeuger-Mods stellen ihre Dateien lokal her (dre_erzeuger.py)
        if m.get("erzeuger") and not m.get("_erzeugt"):
            import dre_erzeuger
            m["dateien"] = list(m["dateien"]) + dre_erzeuger.erzeugen(spiel, m); m["_erzeugt"] = True
    dateien = sorted({x["datei"] for m in mods for x in m["aenderungen"]} | {x["datei"] for m in mods for x in m["dateien"]}
                     | {x["datei"] for m in mods for x in m["kopien"]})
    b = {d: basis(spiel, d) for d in dateien}
    soll = dict(b)
    geaendert_von = {}   # 01.12. (MM): Datei -> Mods, deren "aenderungen" schon darin stehen
    for m in mods:
        for x in m["kopien"]:       # Kopie einer ORIGINAL-Spieldatei (z. B. _tcl83o.dll = Original-tcl83.dll)
            q = basis(spiel, x["von_original"])
            if q is FEHLT: raise ValueError(f"{m['name']}: Original {x['von_original']} fehlt")
            soll[x["datei"]] = q
        for x in m["dateien"]:
            if geaendert_von.get(x["datei"]):   # 01.12. (MM): Ersatzdatei verwirft fruehere Aenderungen - melden statt still
                WARNUNGEN.append(f"{m['name']}: Ersatzdatei {x['datei']} ueberschreibt die Aenderungen von {', '.join(geaendert_von[x['datei']])}")
                geaendert_von[x["datei"]] = []
            qp = os.path.join(m["_ordner"], x["quelle"])
            if not os.path.exists(qp) and os.path.basename(os.path.dirname(os.path.normpath(m["_ordner"]))) == ALT_ORDNER:
                # 07.12.: Mod liegt eine Ebene tiefer in aeltere_fassungen/ - relative Quelle (../../huelle/...) wie am alten Ort aufloesen
                qp = os.path.normpath(os.path.join(os.path.dirname(os.path.dirname(os.path.normpath(m["_ordner"]))), os.path.basename(os.path.normpath(m["_ordner"])), x["quelle"]))
            soll[x["datei"]] = open(qp, "rb").read()
        for x in m["aenderungen"]:
            s = soll[x["datei"]]
            # 20.11.: Anzeigetexte einer anderen Sprachfassung (z. B. BugFixText_en auf deutschem Steam) still auslassen - nur Anzeige,
            # nicht in der Prüfsumme. So können en- und de-Fassung im selben Pack stehen; jeder PC nimmt, was zu seiner Sprache passt.
            if sprachdatei(x["datei"]) and (s is FEHLT or zustand(s, x) != "original"):
                if _pl_meldungen(x["datei"], s):   # 17.12.: polnische Fassung - neue Texte der Mods (Englisch) anhaengen statt weglassen
                    s2 = _pl_ergaenzen(s, x["neu_b"])
                    if s2 != s:
                        soll[x["datei"]] = s2; l = geaendert_von.setdefault(x["datei"], [])
                        if m["name"] not in l: l.append(m["name"])
                        continue
                AUSGELASSEN.append(f"{m['name']}: {x['datei']}")
                # 04.12. (Koop-Runde 6 W2201): Datei da, aber Anker passt nicht -> kann auch ein echter Fehler sein (Zeilenenden, Fremd-Mod) - melden
                if s is not FEHLT and zustand(s, x) != "neu": TEXT_PASST_NICHT.append(f"{m['name']}: {x['datei']} (Zustand {zustand(s, x)})")
                continue
            if s is FEHLT: raise ValueError(f"{m['name']}: Datei {x['datei']} fehlt")
            z = zustand(s, x)
            if z != "original":
                vor = geaendert_von.get(x["datei"]) or []   # 01.12. (MM): Verursacher nennen
                raise ValueError(f"{m['name']} passt nicht auf {x['datei']} (Zustand {z})" + (f" - die Datei aendern vorher schon: {', '.join(vor)}" if vor else ""))
            soll[x["datei"]] = s.replace(x["alt_b"], x["neu_b"])
            l = geaendert_von.setdefault(x["datei"], [])
            if m["name"] not in l: l.append(m["name"])
    dateien = [d for d in dateien if not (soll[d] is FEHLT and sprachdatei(d))]
    for d in dateien:   # 17.12.: polnische Fassung - jeder Eintrag mit lesbarer pl-Zeile (nur Anzeige, nicht in der Pruefsumme)
        if _pl_meldungen(d, soll[d]): soll[d] = _pl_auffuellen(soll[d])
    letzte = {}                          # 12.12.: Erzeuger mit "pruefsumme": false - nur, wenn die zuletzt wirksame Quelle so markiert ist (Review Punkt 6)
    for m in mods:
        for x in m["dateien"]: letzte[x["datei"]] = bool(x.get("ohne_pruefsumme"))
    ohne_ps = {d for d, o in letzte.items() if o}
    h = hashlib.sha256()
    for d in dateien:
        if d in ohne_ps: continue        # sprachabhaengig lokal erzeugt (z. B. Sprach-Stuecke) -> wie Anzeigetexte nicht vergleichen
        if sprachdatei(d): continue      # Anzeigetexte je Sprache verschieden (Linux en, Windows de) -> nicht in die Prüfsumme
        h.update(d.encode() + b"\0" + ps_inhalt(d, soll[d] or b"") + b"\0")
    return dateien, b, soll, h.hexdigest()[:16]


def ps_inhalt(d, b):
    """14.12. (GOG): die Original-tcl83.dll (_tcl83o.dll) der GOG-Fassung unterscheidet sich von Steam nur in Zeitstempeln und
    PE-Pruefsumme (0x110, 0x160, Export-Zeitstempel 0x66d6c; Code gleich). Fuer die Pack-Pruefsumme auf die Steam-Werte setzen -
    Steam-Summen bleiben unveraendert, GOG und Steam bekommen dieselbe Summe."""
    if d.replace("\\", "/").lower() == "_tcl83o.dll" and len(b) == 495104 and b[:2] == b"MZ" and b[0x3c:0x40] == b"\x08\x01\x00\x00":
        b = bytearray(b)
        b[0x110:0x114] = bytes.fromhex("6afae45f"); b[0x160:0x164] = bytes.fromhex("29e10700"); b[0x66d6c:0x66d70] = bytes.fromhex("6afae45f")
        b = bytes(b)
    return b


def sprachdatei(d):
    """Nur Anzeige, je Sprachpaket verschieden: messages.txt und Scripts/text/* (W269: Barrow änderte messages.txt)."""
    d = d.replace("\\", "/").lower()
    return d.endswith("data/messages.txt") or "/scripts/text/" in d


def ist_stand(spiel, d):
    p = os.path.join(spiel, d)
    return open(p, "rb").read() if os.path.exists(p) else FEHLT


def stand_datei(spiel): return os.path.join(spiel, "dre_stand.json")


def pruefen(spiel, mods):
    dateien, b, soll, pz = berechne(spiel, mods)
    return [(d, ist_stand(spiel, d) == soll[d]) for d in dateien], pz


# 11.11.: Die Engine kennt nur begrenzt viele Ereignisnamen (def_event). Gezaehlt wie unten (Zeilenanfang): Original 123, mit
# Recycling 125 = geht; 126 (+ evt_dre_buchbonus) -> evt_baby_growup scheiterte (Babys wurden nie erwachsen), 127 -> auch die
# Zwerg-Klasse (evt_fanim_enable). Neue Mods duerfen also keine neuen Ereignisnamen anlegen (vorhandene wiederverwenden).
EREIGNIS_GRENZE = 125


def ereignisse_zaehlen(spiel):
    import re
    namen = set(); wurzel = os.path.join(spiel, "data", "Scripts")
    for d, _, fs in os.walk(wurzel):
        for f in fs:
            if not f.lower().endswith(".tcl"): continue
            try: t = open(os.path.join(d, f), "rb").read().decode("latin-1")
            except OSError: continue
            namen.update(re.findall(r"(?m)^[ \t]*def_event[ \t]+([A-Za-z0-9_]+)", t))
    return len(namen)


def ereignisse_soll(spiel, soll):
    """01.12. (N-a, BugFix 1.6.1 #34): Ereignisnamen des SOLL-Stands zaehlen (vor dem Schreiben) - Pack-Dateien aus soll, alle
    anderen .tcl aus dem Spielordner (Original). Ueber EREIGNIS_GRENZE wird nicht geschrieben (Babys wuerden nie erwachsen)."""
    import re
    namen = set(); wurzel = os.path.join(spiel, "data", "Scripts")
    soll_n = {os.path.normcase(os.path.normpath(os.path.join(spiel, d))): v for d, v in soll.items()}
    for d, _, fs in os.walk(wurzel):
        for f in fs:
            if not f.lower().endswith(".tcl"): continue
            pf = os.path.normcase(os.path.normpath(os.path.join(d, f)))
            try: roh = soll_n[pf] if pf in soll_n else open(os.path.join(d, f), "rb").read()
            except OSError: continue
            if roh is None: continue                  # Datei entfaellt im Soll-Stand
            t = roh.decode("latin-1")
            namen.update(re.findall(r"(?m)^[ \t]*def_event[ \t]+([A-Za-z0-9_]+)", t))
    for d, v in soll.items():                     # neue .tcl-Dateien des Packs, die es im Spielordner noch nicht gibt
        pf = os.path.normcase(os.path.normpath(os.path.join(spiel, d)))
        if v is not None and d.lower().endswith(".tcl") and not os.path.exists(pf) and d.replace("\\", "/").lower().startswith("data/scripts/"):
            namen.update(re.findall(r"(?m)^[ \t]*def_event[ \t]+([A-Za-z0-9_]+)", v.decode("latin-1")))
    return len(namen)


# Plan 1414 A3 (14.12.): Dateien aus der Zeit vor der Merkliste dre_stand.json (von Hand in den Spielordner gelegte Testkarten, 07.11.-06.12.).
# Sie zaehlen im Datenstand der Lobby mit und liegen nicht auf jedem PC gleich. Beim Anwenden werden sie - nur wenn kein Pack sie anlegt und sie
# keine Pack-Marken (.dre_neu/.dre_orig) haben - nach <Spielordner>/dre_altlasten/ verschoben (nicht geloescht; zurueckkopieren geht jederzeit).
ALTLASTEN = ("data/GameScripts/multi_dm_test_mitte.tcl", "data/GameScripts/multi_dm_test_nah.tcl",
             "data/GameScripts/multi_dm_dre_pt_wall_test_p2.tcl")


def altlasten_wegraeumen(spiel, dateien, log):
    import shutil
    for d in ALTLASTEN:
        p = os.path.join(spiel, d)
        if d in dateien or not os.path.isfile(p) or os.path.exists(p + ".dre_neu") or os.path.exists(p + ".dre_orig"): continue
        z = os.path.join(spiel, "dre_altlasten", d)
        try:
            os.makedirs(os.path.dirname(z), exist_ok=True)
            if os.path.exists(z): os.remove(z)
            shutil.move(p, z); log.append(("Altlast verschoben nach dre_altlasten", d))
            for e in (".tga", ".pos"):   # Lobby-Vorschau dazu (erzeugt die Huelle bei Bedarf neu)
                v = os.path.join(spiel, "data", "GUI", "docpix", "dre_vorschau", os.path.basename(d)[:-4] + e)
                if os.path.isfile(v): os.remove(v)
        except OSError as f: log.append(("WARNUNG", f"Altlast {d} nicht verschoben: {f}"))


# Plan v1.1.6 Punkt 3 (Mitspieler-Test 21.12.): fremde Reste in data/Scripts - z. B. 37 "*.tcl_copy" (Sicherungen des alten Community-
# Modmanagers). Das Spiel laedt nur *.tcl/*.txt; die Huelle zaehlt ab nacht143 auch nur diese. Der Modmanager zeigt die Reste an und verschiebt
# sie auf Knopfdruck nach <Spielordner>/dre_altlasten/ (nie loeschen). Ausgenommen: Pack-Marken (.dre_orig/.dre_neu) und erzeugte gen_*.
def fremde_reste(spiel, hoechstens=2000):
    r = []
    wurzel = os.path.join(spiel, "data", "Scripts")
    for ordner, _, namen in os.walk(wurzel):
        for n in namen:
            l = n.lower()
            if l.endswith((".tcl", ".txt", ".dre_orig", ".dre_neu")) or l.startswith("gen_"): continue
            r.append(os.path.relpath(os.path.join(ordner, n), spiel).replace(os.sep, "/"))
            if len(r) >= hoechstens: return sorted(r)
    return sorted(r)


def reste_wegraeumen(spiel):
    import shutil
    ok, fehler = [], []
    for d in fremde_reste(spiel):
        p = os.path.join(spiel, *d.split("/")); z = os.path.join(spiel, "dre_altlasten", *d.split("/"))
        try:
            os.makedirs(os.path.dirname(z), exist_ok=True)
            if os.path.exists(z): os.remove(z)
            shutil.move(p, z); ok.append(d)
        except OSError as f: fehler.append(f"{d}: {f}")
    return ok, fehler


def anwenden(spiel, mods, packname="", melde=None):
    """melde(i, n): 16.12. (Plan 14, Nutzer: erster Einbau auf dem Laptop dauerte >5 min ohne Anzeige) - Fortschritt je Datei."""
    if melde: melde(0, 0)
    dateien, b, soll, pz = berechne(spiel, mods)
    log = []
    try: n_soll = ereignisse_soll(spiel, soll)
    except Exception: n_soll = 0
    if n_soll > EREIGNIS_GRENZE:
        raise SystemExit(f"ABBRUCH: Der Pack haette {n_soll} Ereignisnamen (def_event), erlaubt sind hoechstens {EREIGNIS_GRENZE} – "
                         "das Spiel wuerde die letzten Klassen verwerfen (z. B. Babys werden nie erwachsen). Nichts geschrieben.")
    try: alt = json.load(open(stand_datei(spiel), encoding="utf-8")).get("dateien", [])
    except Exception: alt = []
    for k, d in enumerate(dateien):
        if melde and k % 10 == 0: melde(k, len(dateien))
        p = os.path.join(spiel, d); ist = ist_stand(spiel, d)
        if b[d] is FEHLT:
            os.makedirs(os.path.dirname(p), exist_ok=True)   # neue Datei evtl. in neuem Ordner (z. B. text/doc/cz)
            if not os.path.exists(p + ".dre_neu"): open(p + ".dre_neu", "wb").close()
        elif not os.path.exists(p + ".dre_orig"):
            open(p + ".dre_orig", "wb").write(b[d])
        if ist != soll[d]:
            os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(soll[d]); log.append(("geschrieben", d))
        else: log.append(("schon richtig", d))
    for d in alt:                                   # vom letzten Pack berührt, jetzt nicht mehr -> Original
        if d in dateien: continue
        p = os.path.join(spiel, d)
        if os.path.exists(p + ".dre_orig"):
            open(p, "wb").write(open(p + ".dre_orig", "rb").read()); os.remove(p + ".dre_orig"); log.append(("Original zurück", d))
        elif os.path.exists(p + ".dre_neu"):
            if os.path.exists(p): os.remove(p)
            os.remove(p + ".dre_neu"); log.append(("gelöscht (war neu)", d))
            o = os.path.dirname(p)                  # dabei angelegte, jetzt leere Ordner wieder entfernen
            while o.startswith(os.path.join(spiel, "data") + os.sep) and os.path.isdir(o) and not os.listdir(o):
                os.rmdir(o); o = os.path.dirname(o)
    if melde: melde(len(dateien), len(dateien))
    altlasten_wegraeumen(spiel, dateien, log)
    try:
        n_ev = ereignisse_zaehlen(spiel)
        if n_ev > EREIGNIS_GRENZE:
            log.append(("WARNUNG", f"{n_ev} Ereignisnamen (def_event) – mehr als {EREIGNIS_GRENZE}: das Spiel verwirft die letzten (z. B. Babys werden nie erwachsen)"))
    except Exception: pass
    for w in WARNUNGEN: log.append(("WARNUNG", w))   # 01.12. (MM)
    protokoll(spiel, [f"Anwenden {packname}: Pruefsumme {pz}, {len(mods)} Mods: " + ", ".join(m["name"] for m in mods)]
              + [f"  {was}: {d}" for was, d in log if was not in ("schon richtig",)]
              + [f"  ausgelassen (andere Sprachfassung): {a}" for a in sorted(set(AUSGELASSEN))])
    json.dump({"pack": packname, "mods": [m["name"] for m in mods], "dateien": dateien, "pruefsumme": pz},
              open(stand_datei(spiel), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return log, pz


def sprachmod(name):
    """20.11.: reine Anzeigetext-Mods einer Sprachfassung (BugFixText_en/_de ...). Fehlt der Ordner (andere Sprache), wird er übersprungen."""
    return os.path.basename(str(name).rstrip("/")).startswith("BugFixText_")


def lade_pack(packdatei, modordner=None):
    pack = json.load(open(packdatei, encoding="utf-8"))
    modordner = modordner or os.path.dirname(os.path.abspath(packdatei))
    mods = []
    for n in pack["mods"]:
        o = os.path.join(modordner, n)
        alt = os.path.join(modordner, ALT_ORDNER, os.path.basename(n.rstrip("/")))
        if not os.path.isfile(os.path.join(o, "mod.json")) and os.path.isfile(os.path.join(alt, "mod.json")): o = alt   # 20.11.: verschoben
        ent = o.replace(os.sep.join(["out", "community", ""]), os.sep.join(["out", "community_entfernt", ""]))   # z. B. ElfPatch (N5b, 18.11.) fuer V04
        if not os.path.isfile(os.path.join(o, "mod.json")) and os.path.isfile(os.path.join(ent, "mod.json")): o = ent
        if sprachmod(n) and not os.path.isfile(os.path.join(o, "mod.json")):
            AUSGELASSEN.append(f"{n}: Ordner fehlt (andere Sprachfassung)"); continue
        mods.append(lade_mod(o))
    return pack, mods


def packcode_schreiben(spiel, packdatei):
    """21.12. (Plan 2112N V2): nach "anwenden" von der Befehlszeile gleich diggles_re_packcode.txt auffrischen (wie der Modmanager),
    sonst schickt die Huelle als Host den alten Pack-Code und das DU des Gasts meldet einen falschen Host-Stand. Nur wenn das
    Hilfsskript daneben liegt (privates Repo); der Modmanager ruft anwenden() direkt und schreibt den Code selbst."""
    skript = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "packcode_auffrischen.py"))
    if not os.path.exists(skript):
        return
    import subprocess
    r = subprocess.run([sys.executable, skript, spiel, packdatei], capture_output=True, text=True)
    zeile = (r.stdout.strip() or r.stderr.strip()).splitlines()[-1:] or ["?"]
    print(f"   Pack-Code {'aufgefrischt' if r.returncode == 0 else 'NICHT aufgefrischt'}: {zeile[0][:200]}")


def main():
    a = sys.argv[1:]
    modordner = None
    if "--mods" in a:
        i = a.index("--mods"); modordner = a[i + 1]; del a[i:i + 2]
    spiel, aktion, packdatei = a
    pack, mods = lade_pack(packdatei, modordner)
    print(f"== Pack {pack['name']} v{pack.get('version', '?')}: {', '.join(m['name'] for m in mods)}")
    try:
        if aktion == "anwenden":
            log, pz = anwenden(spiel, mods, f"{pack['name']} v{pack.get('version', '?')}")
            for was, d in log: print(f"   {was}  {d}")
            print(f"   Pack-Prüfsumme {pz}")
            if AUSGELASSEN: print(f"   ({len(set(AUSGELASSEN))} Textänderung(en) anderer Sprachfassung ausgelassen, nur Anzeige)")
            for t in sorted(set(TEXT_PASST_NICHT)): print(f"   ACHTUNG Anzeigetext passt nicht (Datei vorhanden): {t}")
            packcode_schreiben(spiel, packdatei)
        else:
            erg, pz = pruefen(spiel, mods)
            for d, ok in erg: print(f"   {'passt' if ok else 'WEICHT AB'}  {d}")
            abw = sum(not ok for _, ok in erg)
            print(f"   Pack-Prüfsumme {pz}  ({abw} Datei(en) weichen ab)")
            for w in WARNUNGEN: print(f"   WARNUNG {w}")
            try:
                _, _, soll_p, _ = berechne(spiel, mods); n_ev = ereignisse_soll(spiel, soll_p)
                print(f"   Ereignisnamen (def_event) im Pack-Stand: {n_ev} (erlaubt höchstens {EREIGNIS_GRENZE}){'  ⚠ ZU VIELE' if n_ev > EREIGNIS_GRENZE else ''}")
            except Exception: pass
            if AUSGELASSEN: print(f"   ({len(set(AUSGELASSEN))} Textänderung(en) anderer Sprachfassung ausgelassen, nur Anzeige)")
            for t in sorted(set(TEXT_PASST_NICHT)): print(f"   ACHTUNG Anzeigetext passt nicht (Datei vorhanden): {t}")
            sys.exit(1 if abw else 0)
    except ValueError as e:
        protokoll(spiel, [f"ABBRUCH ({aktion} {pack.get('name', '?')}): {e}"])   # 01.12. (MM)
        sys.exit(f"ABBRUCH: {e} – nichts geändert")


if __name__ == "__main__":
    main()
