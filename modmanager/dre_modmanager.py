#!/usr/bin/env python3
"""Diggles-RE Modmanager (eigener Code). Kleine lokale Web-Oberfläche, nur Python-Standardbibliothek.

Start:  python3 dre_modmanager.py [--spiel SPIELORDNER] [--port 8765] [--ohne-browser]
Öffnet http://127.0.0.1:8765 (nur dieser Rechner). Liste aller Mods (eigene MP-Mods und umgewandelte Community-Mods),
Häkchen + Reihenfolge, Modpack speichern/laden, „Prüfen“ (nur rechnen) und „Anwenden“ (schreibt, alles-oder-nichts,
immer von der Original-Basis). Kern: decomp/testmods/dre_pack.py.
Einstellungen: einstellungen.json neben diesem Skript (Spielordner, Mod-Ordner, Pack-Ordner)."""
import re, json, os, subprocess, sys, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HIER = os.path.dirname(os.path.abspath(__file__))
MM_VERSION = "1.0.6"   # B8/B10 (09.12.): Version des Modmanagers (Anzeige oben, 5 Klicks = Entwicklermodus; Update-Knopf vergleicht damit)
sys.path.insert(0, os.path.join(HIER, "..", "testmods"))
import dre_pack  # noqa: E402

STANDARD = {"spielordner": "", "modordner": ["../testmods", "../out/community"], "packordner": "../testmods"}


def einstellungen():
    p = os.path.join(HIER, "einstellungen.json")
    e = dict(STANDARD)
    if os.path.exists(p): e.update(json.load(open(p, encoding="utf-8")))
    return e


def speichere_einstellungen(e):
    json.dump(e, open(os.path.join(HIER, "einstellungen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def pfad(p): return p if os.path.isabs(p) else os.path.normpath(os.path.join(HIER, p))


# 27.11. (Nutzer, Block 7/6d): ausgeblendete Mods (bleiben fuer alte Packs im Katalog, die Liste zeigt sie nur, wenn sie gewaehlt sind)
AUSGEBLENDET = {"RevisedPlanner": "aus der Liste genommen (ersetzt die Arbeitsplanung, passt nicht zu unseren Mods; Prüfung 27.11.)",
                "x_erdblock": "ersetzt durch „erdblock“ (v2/v3: Alt-Klick, ohne Objektlöschung)",
                "ChangeCampaignClan": "aus der Liste genommen (Nutzer 28.11.: die Koop-Lobby wählt das Volk; nur die Einzelspieler-Kampagne bleibt Wiggles)"}
# 27.11. (Nutzer: "gruppiert anzeigen"): Buendel = zusammengehoerige Mods OHNE eigene Einstellungen, in der Liste als EIN Eintrag mit einem
# Haken (aufklappbar). Nur Darstellung - die Mods bleiben getrennte Ordner, Packs nennen weiter jeden Mod einzeln. Mods mit Einstellungen
# und solche, die hier nicht stehen, bleiben einzeln sichtbar. Schluessel = Mod-NAME (mod.json "name").
# M5 (Nutzer 30.11. 21:55, Schicht 01.12.): Anzeige nach Themen - zuerst alles, was die Koop-Kampagne braucht (mit ihren Fehlerbehebungen),
# dann Mehrspieler allgemein, dann Fehlerbehebungen nach Thema. Nur die Anzeige (Kategorie im Katalog), die mod.json bleibt unveraendert.
THEMEN = {
 "1 · Koop-Kampagne zu zweit": ["mp_koop", "gast_darsteller", "koop_ablage", "koop_baulage", "koop_behaelter", "koop_ei", "koop_inv_lage", "koop_inv_host",
     "koop_lager", "koop_pilze", "koop_gruppen", "koop_netz", "koop_nur_sitzung", "koop_stufe", "koop_klein", "volk_fix", "volk_muetze", "koop_betaeubt",
     "lorelei_gast", "gast_baby_ww", "drachenmama_gastbaby", "kampagne_start", "koop_review4"],
 "2 · Mehrspieler allgemein": ["mp_huelle", "mp_parteien", "mp_verbuendete", "mp_material", "familie_sync", "muetzen_abgleich", "mp_ernte", "mp_pflanzen",
     "mp_schatzbuch", "mp_fallen", "mp_ki_nur_host", "mp_ki_nahrung", "mp_playerlost", "mp_ctf", "mp_cw_cf_meldung", "mp_dm_ende", "mp_karten", "mp_teams",
     "hilfsobjekt_besitz"],
 "3 · Fehlerbehebung: Lager, Material, Arbeit": ["lager_sofort", "lager_ausgang", "lager_liste", "lager_erreichbar", "lager_klassen", "lager_baustelle",
     "lager_teilen", "steine_fix", "steine_fremd", "brocken_frei", "grab_weiter", "ziel_sperre", "vorrat_schutz", "material_wache", "werkstatt_wechsel",
     "bau_fortsetzen", "funde_boden", "pilzhut_frist"],
 "4 · Fehlerbehebung: Bauen, Türen, Aufzüge": ["bau_fix", "aufzug_bauplatz", "aufzug_kabine", "tuer_logik", "tuer_schuss", "wrack_frei", "dimensionstor_fix",
     "kampftrupp_tuer"],
 "5 · Fehlerbehebung: Zwerge, Essen, Freizeit": ["alter_fix", "gespraech_fix", "kiepe_klasse", "bad_wahl", "essen_sperre", "notessen", "freizeit_symbole"],
 "6 · Fehlerbehebung: Farmen und Pflanzen": ["farm_eltern", "farm_eltern_nah", "farm_planer", "pilz_frei", "myzel_wecker", "saat_partikel", "sperre_heilen"],
 "7 · Fehlerbehebung: Kampagne, Geschichte, Kampf": ["elfe_beam", "lorelei_fix", "lorelei_inventar", "geister_schutz", "hoechstzahl_entfuehrt", "drachen_frei",
     "drache_blick", "gen_schutz", "ring_einmal", "fernschuss_abwehr", "schild_fix", "ki_kampagne", "ki_ziel", "fenris_haken", "seq_beam", "story_review5",
     "ki_review7"],
 "8 · Absturz- und Nummernschutz": ["del_sicher", "nummern_schutz", "verweis_objekte", "verweis_schutz", "parteien_review6", "review8"],
}
THEMA_VON = {n: t for t, ns in THEMEN.items() for n in ns}
# Anhaengsel: werden mit dem Haupt-Mod automatisch eingebaut und nicht einzeln gezeigt (M5: blauer IQ-Trank gehoert zu DreIQTrank)
ANHAENGSEL = {"DreIQTrank": ["iqtrank_blau"]}
ANHAENGSEL_VON = {a: h for h, al in ANHAENGSEL.items() for a in al}
BUENDEL = [
 ("1 · Koop-Kampagne zu zweit", "Grundlage und Abgleiche", "Kampagne zu zweit und ihre Abgleiche (Gast-Darsteller, Lager, Bauten, Behälter, Eier, Inventar, Pilze)",
  ["mp_koop", "gast_darsteller", "koop_ablage", "koop_baulage", "koop_behaelter", "koop_ei", "koop_inv_lage", "koop_inv_host", "koop_lager", "koop_pilze"]),
 ("1 · Koop-Kampagne zu zweit", "Fehlerbehebungen zu zweit", "Steuergruppen, Netzzeilen, Koop nur bei offener Sitzung, Volk/Mütze, Schwierigkeit des Hosts, kleine Härtungen, Prüfung",
  ["koop_gruppen", "koop_netz", "koop_nur_sitzung", "koop_stufe", "koop_klein", "volk_fix", "volk_muetze", "koop_review4"]),
 ("1 · Koop-Kampagne zu zweit", "Geschichte zu zweit", "Hamster und Lorelei beim Gast, Drachenbaby des Gasts (Weltwechsel, Drachenmama)",
  ["koop_betaeubt", "lorelei_gast", "gast_baby_ww", "drachenmama_gastbaby"]),
 ("2 · Mehrspieler allgemein", "Abgleich (alle Spielarten)", "Material, Familie, Mützen, Ernte, Pflanzen, Schatzbücher, Fallen, KI nur beim Host, KI-Nahrung, Spieler verlässt",
  ["mp_material", "familie_sync", "muetzen_abgleich", "mp_ernte", "mp_pflanzen", "mp_schatzbuch", "mp_fallen", "mp_ki_nur_host", "mp_ki_nahrung", "mp_playerlost", "hilfsobjekt_besitz"]),
 ("2 · Mehrspieler allgemein", "Spielarten (Deathmatch, CTF, Teams)", "Fahnen-Modus, Meldungen, Spielende, Karten, Teams",
  ["mp_ctf", "mp_cw_cf_meldung", "mp_dm_ende", "mp_karten", "mp_teams"]),
 ("3 · Fehlerbehebung: Lager, Material, Arbeit", "Lager", "Sofort einlagern, Ausgang, Liste, nur Erreichbares, neue Klassen, Baustelle, Teilen",
  ["lager_sofort", "lager_ausgang", "lager_liste", "lager_erreichbar", "lager_klassen", "lager_baustelle", "lager_teilen"]),
 ("3 · Fehlerbehebung: Lager, Material, Arbeit", "Material und Graben", "Steine, Brocken, Grabaufträge, gesperrte Ziele, Vorrat, Werkstattwechsel, Funde",
  ["steine_fix", "steine_fremd", "brocken_frei", "grab_weiter", "ziel_sperre", "vorrat_schutz", "material_wache", "werkstatt_wechsel", "bau_fortsetzen", "funde_boden", "pilzhut_frist"]),
 ("4 · Fehlerbehebung: Bauen, Türen, Aufzüge", "Bauen, Türen, Aufzüge", "Bauplatz/Aufzug/Tür/Wrack/Dimensionstor-Fehler der Engine und der Skripte",
  ["bau_fix", "aufzug_bauplatz", "aufzug_kabine", "tuer_logik", "tuer_schuss", "wrack_frei", "dimensionstor_fix", "kampftrupp_tuer"]),
 ("5 · Fehlerbehebung: Zwerge, Essen, Freizeit", "Zwerge", "Alter, Gespräche, Kiepen, Bad-Wahl, Freizeit-Symbole",
  ["alter_fix", "gespraech_fix", "kiepe_klasse", "bad_wahl", "freizeit_symbole"]),
 ("6 · Fehlerbehebung: Farmen und Pflanzen", "Farmen und Pflanzen", "Farm-Eltern, Farm-Planer, Pilze, Myzel, Saat, verwaiste Sperren",
  ["farm_eltern", "farm_eltern_nah", "farm_planer", "pilz_frei", "myzel_wecker", "saat_partikel", "sperre_heilen"]),
 ("7 · Fehlerbehebung: Kampagne, Geschichte, Kampf", "Kampagne, Geschichte, Kampf", "Elfe, Lorelei, Geister, Entführte, Drachen, Generator, Ringe, Fernschüsse, Schild, KI der Kampagne, Fenris-Haken, Sequenzen",
  ["elfe_beam", "lorelei_fix", "lorelei_inventar", "geister_schutz", "hoechstzahl_entfuehrt", "drachen_frei", "drache_blick", "gen_schutz", "ring_einmal",
   "fernschuss_abwehr", "schild_fix", "ki_kampagne", "ki_ziel", "fenris_haken", "seq_beam", "story_review5", "ki_review7"]),
 ("8 · Absturz- und Nummernschutz", "Absturz- und Nummernschutz", "Löschen, Objekt-Nummern und Verweise absichern, Prüfungen",
  ["del_sicher", "nummern_schutz", "verweis_objekte", "verweis_schutz", "parteien_review6", "review8"]),
]


def lauf_stufe(sp):
    """F4 Schritt 2: Inhalt von diggles_re_stufe.txt (standard/schwer/brutal) oder '' (= Werte der Mod-Einstellungen)."""
    try: w = open(os.path.join(sp, "diggles_re_stufe.txt")).read().strip() if sp else ""
    except Exception: w = ""
    return w if w in ("standard", "schwer", "brutal") else ""


# N7/N12/N14 (Nutzer 07./08.12.): Vorgaben fuer neue Spieler (vorgaben.json neben dem Modmanager, kommt mit dem Verteilpaket):
# abweichende Standardwerte der Mod-Einstellungen (gelten als „Standard“) und Parteien-Werte (fuer Spieler ohne Parteien-Datei und
# fuer den Knopf „Standardwerte wiederherstellen“).
VORGABEN_DATEI = os.path.join(HIER, "vorgaben.json")


def vorgaben():
    try: return json.load(open(VORGABEN_DATEI, encoding="utf-8"))
    except Exception: return {}


def vorgabe_std(mod_name, de):
    """Standardwert einer Mod-Einstellung: vorgaben.json vor der Vorgabe im Mod."""
    return (vorgaben().get("mod_einstellungen") or {}).get(mod_name, {}).get(de["id"], de.get("standard"))


def parteien_vorgabe_schreiben(sp, nur_wenn_fehlt=True):
    """Parteien aus vorgaben.json schreiben (neue Spieler: nur wenn noch keine Datei da ist). Rückgabe: True = geschrieben."""
    v = vorgaben().get("parteien")
    if not v or not sp or not os.path.isdir(sp): return False
    if nur_wenn_fehlt and os.path.exists(os.path.join(sp, "diggles_re_parteien.txt")): return False
    parteien_schreiben(sp, v); return True


def standard_wiederherstellen(e, sp):
    """Knopf „Standardwerte wiederherstellen“: Einstellungen aller Mods im angewendeten Pack auf den Standard (vorgaben.json vor Mod-Vorgabe)
    und die Parteien auf die Vorgabe. Danach wie immer „Anwenden“. Rückgabe: (geänderte Mods, Fehler)."""
    try: aktiv = json.load(open(dre_pack.stand_datei(sp), encoding="utf-8")).get("mods", [])
    except Exception: aktiv = []
    kat = {m["id"]: m for m in katalog() if "fehler" not in m}
    # 08.12. abends (Nutzer: Grenzstein blieb 256): die Stand-Datei fuehrt Mod-NAMEN, der Katalog Ordner-IDs - Community-Mods
    # (id = ../out/community/…) wurden deshalb nie gefunden. Namen ueber den angewendeten Pack (gleicher Name) in IDs uebersetzen.
    try:
        _pn = json.load(open(dre_pack.stand_datei(sp), encoding="utf-8")).get("pack", "")
        _pk = next((p for p in packs() if (_pn.split() or [""])[0] in (p.get("name"), p.get("datei"), p.get("datei", "")[:-5])), None)   # Stand: "<name> v<version>"
    except Exception: _pk = None
    _ids = [i for i in ((_pk or {}).get("mods") or []) if i in kat]
    _nam = {kat[i]["name"]: i for i in _ids}
    aktiv = [mid if mid in kat else _nam.get(mid, mid) for mid in aktiv]
    geaendert, fehler = [], []
    for mid in aktiv:
        m = kat.get(mid)
        if not m or not m.get("einstellungen_def") or not m.get("umwandelbar"): continue
        soll = {de["id"]: de.get("standard") for de in m["einstellungen_def"]}   # katalog() hat die Vorgaben schon eingesetzt
        ist = m.get("einstellungen") or {}
        if all(str(ist.get(k)).lower() == str(w).lower() for k, w in soll.items()): continue
        f = mod_umwandeln(e, sp, mid, soll)
        if not f:   # 08.12. abends: Hat die Neu-Umwandlung die Standardwerte selbst geaendert (Quelle config.json neuer als mod.json,
            try:    # z. B. DreWaffenkammer MIN_*), ein zweites Mal mit den neuen Standardwerten umwandeln - sonst bleibt der Mod "abweichend"
                n = json.load(open(os.path.join(os.path.normpath(os.path.join(pfad(e["packordner"]), mid)), "mod.json"), encoding="utf-8"))
                soll2 = {de["id"]: vorgabe_std(n.get("name", ""), de) for de in n.get("einstellungen_def", [])}
                if any(str(soll2.get(k)).lower() != str(v).lower() for k, v in soll.items()): f = mod_umwandeln(e, sp, mid, soll2)
            except Exception as ex: f = str(ex)
        if f: fehler.append(f"{m['name']}: {f}")
        else: geaendert.append(m["name"])
    parteien_vorgabe_schreiben(sp, nur_wenn_fehlt=False)
    return geaendert, fehler


ORIGINAL_BEHALTEN = {"diggles_re_parteien.txt", "diggles_re_spielername.txt", "diggles_re_stufe_host.txt", "diggles_re_glaetten.txt",
                     "diggles_re_turbo.txt", "diggles_re_autosave.txt", "diggles_re_hosts.txt"}


def originalzustand(sp):
    """N15 (Nutzer 08.12.): Spiel in den Originalzustand – alle Mod-Dateien und die Hülle zurück (wie „Anwenden“ mit leerer Auswahl:
    geänderte Dateien aus .dre_orig, neue Dateien gelöscht), dre_stand.json weg, eigene Einstellungs-/Protokolldateien (diggles_re_*)
    aus dem Spielordner in eine Sicherung neben dem Modmanager verschoben. Spielstände (data/Gamesave) bleiben."""
    import shutil, time
    log, pz = dre_pack.anwenden(sp, [], "Originalzustand")
    try: os.remove(dre_pack.stand_datei(sp))
    except OSError: pass
    ziel = os.path.join(HIER, "sicherung_originalzustand", time.strftime("%Y%m%d_%H%M%S"))
    verschoben = []
    for n in sorted(os.listdir(sp)):
        if n in ORIGINAL_BEHALTEN: continue   # Plan N15: Parteien, Spielername und Einstellungen bleiben im Spielordner
        if (n.startswith("diggles_re_") or n == "dre_pack.log") and os.path.isfile(os.path.join(sp, n)):
            os.makedirs(ziel, exist_ok=True); shutil.move(os.path.join(sp, n), os.path.join(ziel, n)); verschoben.append(n)
    rest = []   # Prüfung: es darf keine Sicherungsdatei (.dre_orig/.dre_neu) mehr liegen – sonst ist etwas nicht zurückgesetzt
    for wurzel, _o, dd in os.walk(sp):
        rest += [os.path.relpath(os.path.join(wurzel, x), sp) for x in dd if x.endswith((".dre_orig", ".dre_neu"))]
    return {"zurueck": sum(1 for w, _ in log if w.startswith("Original")), "geloescht": sum(1 for w, _ in log if w.startswith("gelöscht")),
            "verschoben": len(verschoben), "sicherung": ziel if verschoben else "", "rest": rest}


def katalog():
    """Alle Mod-Ordner (mit mod.json) aus den eingestellten Ordnern. id = Pfad relativ zum Pack-Ordner."""
    e = einstellungen(); pk = pfad(e["packordner"]); out = []
    ordner = []
    for mo in e["modordner"]:
        mo = pfad(mo)
        if not os.path.isdir(mo): continue
        ordner += [(mo, n) for n in sorted(os.listdir(mo))]
        ao = os.path.join(mo, dre_pack.ALT_ORDNER)   # 20.11. (Punkt 8): aeltere Fassungen (fuer alte Packs, in der Liste ausgeblendet)
        if os.path.isdir(ao): ordner += [(ao, n) for n in sorted(os.listdir(ao))]
    for mo, n in ordner:
            j = os.path.join(mo, n, "mod.json")
            if not os.path.isfile(j): continue
            try: m = json.load(open(j, encoding="utf-8"))
            except Exception as ex: out.append({"id": n, "name": n, "fehler": str(ex)}); continue
            out.append({"id": os.path.relpath(os.path.join(mo, n), pk).replace("\\", "/"), "name": m.get("name", n),
                        "version": m.get("version", ""), "beschreibung": m.get("beschreibung", ""),
                        "herkunft": m.get("herkunft", ""), "lizenz": m.get("lizenz", ""),
                        "mp": m.get("mp", "ungetestet"), "mp_beleg": m.get("mp_beleg", ""),
                        "kategorie": m.get("kategorie", "Community" if m.get("lizenz") else "Sonstige"),
                        "aenderungen": len(m.get("aenderungen", [])), "dateien": len(m.get("dateien", [])),
                        "uebersprungen": len(m.get("uebersprungen", [])),
                        "einstellungen": m.get("einstellungen", {}), "einstellungen_def": m.get("einstellungen_def", []),
                        "umwandelbar": os.path.isdir(m.get("quelle", "") or ""),
                        "alt": os.path.basename(mo) == dre_pack.ALT_ORDNER,
                        **({k: m[k] for k in ("dre_tabelle", "dre_zeilen", "dre_max_neu", "braucht", "nach", "unvertraeglich") if k in m})})   # 29.11.: Waffenkammer-Tabelle; 01.12. (MM): Voraussetzungen
    _vme = vorgaben().get("mod_einstellungen") or {}
    for m in out:   # M5: Anzeige nach Themen, Anhaengsel markieren
        if "fehler" in m: continue
        if m["name"] in _vme and m.get("einstellungen_def"):   # N7 (08.12.): Standardwerte aus vorgaben.json
            m["einstellungen_def"] = [dict(de, standard=_vme[m["name"]].get(de["id"], de.get("standard"))) for de in m["einstellungen_def"]]
        _basis = re.sub(r"_v\d+$", "", m["name"])   # z. B. essen_sperre_v4 -> essen_sperre
        if _basis in THEMA_VON: m["kategorie_mod"] = m["kategorie"]; m["kategorie"] = THEMA_VON[_basis]
        if m["name"] in ANHAENGSEL_VON: m["anhaengsel_von"] = ANHAENGSEL_VON[m["name"]]
        if m["name"] in ANHAENGSEL: m["anhaengsel"] = ANHAENGSEL[m["name"]]
    # 20.11. (Punkt 8): je Mod-Name nur die neueste Fassung zeigen (Ordner-Endung _vNN, ohne Endung = Grundfassung 0); aeltere
    # Fassungen bleiben im Katalog (alte Packs, Pack-Codes), die Liste blendet sie aus, solange sie nicht gewaehlt sind.
    import re as _re
    try: _bp = set(json.load(open(os.path.join(pfad(einstellungen()["packordner"]), json.load(open(EINFACH_DATEI, encoding="utf-8"))["basis_pack"]), encoding="utf-8"))["mods"])
    except Exception: _bp = set()
    def _nr(m):   # 08.12.: auch _v237e/_v3c; 08.12. abends: Werte-Anhang (_v1_24) = gleiche Fassung, bei Gleichstand gewinnt die des Basis-Packs
        x = _re.search(r"_v(\d+)([a-z]?)(_[A-Za-z0-9]+)*$", m["id"].rstrip("/")); return ((int(x.group(1)), x.group(2)) if x else (0, "")) + (m["id"] in _bp,)
    beste = {}
    for m in out:
        if "fehler" in m: continue
        _b = _re.sub(r"(_v\d+|[_ -]v?\d+(\.\d+)+)$", "", m["name"])   # 08.12.: nach Grundname (koop_ei = koop_ei_v2), sonst blieb z. B. koop_ei 1 sichtbar
        if _b not in beste or _nr(m) > _nr(beste[_b]): beste[_b] = m
    for m in out: m["veraltet"] = bool(m.get("alt")) or ("fehler" not in m and beste.get(_re.sub(r"(_v\d+|[_ -]v?\d+(\.\d+)+)$", "", m["name"])) is not m)
    for m in out:   # 27.11.: ausgeblendet (RevisedPlanner, x_erdblock) - wie veraltet behandeln, Grund mitgeben
        if m.get("name") in AUSGEBLENDET: m["veraltet"] = True; m["ausgeblendet"] = AUSGEBLENDET[m["name"]]
    return out


def packs():
    pk = pfad(einstellungen()["packordner"]); out = []
    for n in sorted(os.listdir(pk)):
        if n.endswith(".json") and not n.startswith("dre_intern_"):   # (bis 10.11.: "test_" – blendete den Nutzer-Pack „Test B. V01“ aus)
            try:
                p = json.load(open(os.path.join(pk, n), encoding="utf-8"))
                if isinstance(p, dict) and "mods" in p: out.append({"datei": n, **p})
            except Exception: pass
    out.sort(key=lambda p: (0 if p.get("status") == "endstand" else 1 if p.get("status") == "kandidat" else 2))   # 06.12. (Plan G): Endstand/Kandidat oben
    return out


# 04.12. (Einfach-Ansicht, Plan out/e_pakete/VORSCHLAG_MODMANAGER_EINFACH.md §4): Zuordnung Mod -> Gruppe/Art steht in einfach.json
# (nur Anzeige, vorlaeufig - der Nutzer entscheidet die Gruppierung). Mods, Fassungen und REIHENFOLGE kommen in der Einfach-Ansicht
# immer aus dem Basis-Pack der Datei (die Pruefsumme haengt an der Reihenfolge, ein Haken darf nichts ans Ende haengen). Die Seite
# rechnet die Auswahl mit einfachWahl() (Kern zwischen EINFACH-KERN-START/-ENDE, geprueft von decomp/tools/einfach_pruefen.py);
# Pruefen/Anwenden laufen unveraendert ueber /api/pruefen und /api/anwenden.
EINFACH_DATEI = os.path.join(HIER, "einfach.json")
VOREINST_DATEI = os.path.join(HIER, "voreinstellungen.json")
EINFACH_ARTEN = ("fest", "fest_einst", "schalter", "schalter_einst", "anhaengsel", "lokal")   # 09.12.: lokal = immer im Pack, Anzeige-Schalter als Datei (Feld schalter_datei, keine Prüfsumme)
EINFACH_SCHALTER = ("schalter", "schalter_einst", "neu")   # "neu" = im Basis-Pack, aber nicht in einfach.json -> Haken


def einfach_schluessel(mod_id):
    """Schluessel in einfach.json: Ordnername ohne Fassung, klein (community/DreLaune_v145 -> drelaune, erdblock_v9 -> erdblock)."""
    n = os.path.basename(str(mod_id).replace("\\", "/").rstrip("/"))
    n = re.sub(r"_v\d+[a-z]*(_[A-Za-z0-9]+)+$", "", n)   # 08.12.: Fassungen mit Werte-Anhang (DreLaune_v148_tol30_q175, DreGrenzstein_v1_48) -> Grundname
    return dre_pack.grundname(n)


def einfach_daten(kat=None):
    """Basis-Pack + Zuordnung fuer die Einfach-Ansicht: je Mod des Basis-Packs (in dessen Reihenfolge) Gruppe, Art, Titel, Info."""
    try: cfg = json.load(open(EINFACH_DATEI, encoding="utf-8"))
    except FileNotFoundError: return {"ok": False, "fehler": "einfach.json fehlt (neben dre_modmanager.py)"}
    except Exception as ex: return {"ok": False, "fehler": f"einfach.json ist fehlerhaft: {ex}"}
    pk = pfad(einstellungen()["packordner"]); bp = str(cfg.get("basis_pack", ""))
    try: pack = json.load(open(os.path.join(pk, bp), encoding="utf-8"))
    except Exception as ex: return {"ok": False, "fehler": f"Basis-Pack „{bp}“ nicht lesbar: {ex}"}
    kat = katalog() if kat is None else kat
    ids = {m["id"]: m for m in kat if "fehler" not in m}
    zu = cfg.get("mods") or {}
    gruppen = [g for g in cfg.get("gruppen", []) if isinstance(g, dict) and g.get("id")]
    gids = {g["id"] for g in gruppen}
    hinweise, mods = [], []
    for i in pack.get("mods", []):
        k = einfach_schluessel(i); e = zu.get(k)
        d, b = os.path.split(str(i).rstrip("/")); a = (d + "/" if d else "") + dre_pack.ALT_ORDNER + "/" + b
        kid = i if i in ids else a if a in ids else ""
        m = ids.get(kid) or {}
        art = "neu" if e is None else str(e.get("art", ""))
        if e is not None and art not in EINFACH_ARTEN:
            hinweise.append(f"{k}: unbekannte art „{art}“ – als Schalter gezeigt"); art = "schalter"
        gruppe = "neu" if e is None else str(e.get("gruppe", ""))
        if e is not None and gruppe not in gids:
            hinweise.append(f"{k}: unbekannte gruppe „{gruppe}“ – unter „Neu“ gezeigt"); gruppe = "neu"
        n_einst = len(m.get("einstellungen_def") or [])
        if n_einst and art == "fest" and not (e or {}).get("einst_verbergen"): art = "fest_einst"   # 08.12.: einst_verbergen = Einstellungen nur im Entwickler-Modus; hinweise.append(f"{k}: hat {n_einst} Einstellungen – als fest_einst gezeigt (Einstellungen sichtbar)")
        if n_einst and art == "schalter": art = "schalter_einst"; hinweise.append(f"{k}: hat {n_einst} Einstellungen – als schalter_einst gezeigt")
        mods.append({"id": i, "kat_id": kid, "schluessel": k, "gruppe": gruppe, "art": art, "neu": e is None,
                     "titel": (e or {}).get("titel") or m.get("name") or b, "name": m.get("name") or b, "info": (e or {}).get("info", ""),
                     "mp_pflicht": bool((e or {}).get("mp_pflicht")), "von_schluessel": einfach_schluessel((e or {}).get("von", "")) if (e or {}).get("von") else "",
                     "einstellungen": n_einst, "fehlt": not kid, "sprachmod": dre_pack.sprachmod(i),
                     "schalter_datei": (e or {}).get("schalter_datei", "") if art == "lokal" else ""})
    nach_schl = {}
    for m in mods: nach_schl.setdefault(m["schluessel"], m)
    for m in mods:   # Anhaengsel: Haupt-Mod (Schluessel "von") -> dessen id im Basis-Pack
        m["von"] = ""
        if m["art"] == "anhaengsel":
            h = nach_schl.get(m["von_schluessel"])
            if h and h["art"] in EINFACH_SCHALTER: m["von"] = h["id"]
            elif h: m["art"] = "fest"; hinweise.append(f"{m['schluessel']}: Haupt-Mod {m['von_schluessel']} ist kein Schalter – Anhängsel ist fest an")
            else: m["art"] = "fest"; hinweise.append(f"{m['schluessel']}: Haupt-Mod „{m['von_schluessel']}“ fehlt im Basis-Pack – Anhängsel ist fest an")
    if any(m["neu"] for m in mods): gruppen = gruppen + [{"id": "neu", "name": "Neu, noch nicht eingeordnet", "text": "Diese Mods des Basis-Packs stehen noch nicht in einfach.json."}]
    return {"ok": True, "datei": os.path.basename(EINFACH_DATEI), "stand": cfg.get("stand", ""), "basis_pack": bp, "basis_name": pack.get("name", bp),
            "basis_version": pack.get("version", ""), "gruppen": gruppen, "mods": mods, "hinweise": hinweise,
            "unbenutzt": [k for k in zu if k not in nach_schl], "empfohlen_da": os.path.isfile(VOREINST_DATEI)}


def einfach_wahl(ed, aus):
    """Python-Gegenstueck zu einfachWahl() der Seite (gleiche Regel, vom Pruefwerkzeug verglichen): Basis-Pack in seiner Reihenfolge,
    Schalter nur ohne Eintrag in aus, Anhaengsel nur mit ihrem Haupt-Mod, alles andere immer."""
    a = set(aus or [])
    return [m["id"] for m in ed["mods"] if (m["id"] not in a if m["art"] in EINFACH_SCHALTER else
                                            not (m["von"] and m["von"] in a) if m["art"] == "anhaengsel" else True)]


def empfohlen_anwenden(e, sp):
    """„Empfohlen“ (voreinstellungen.json): Schalter-Liste „aus“, abweichende Mod-Einstellungen (mod_umwandeln) und Spiel-Schalter.
    Erst alles pruefen, dann schreiben. Rueckgabe: (aus als ids des Basis-Packs, umgewandelte Mods). Parteien bleiben unberuehrt."""
    ed = einfach_daten()
    if not ed.get("ok"): raise ValueError(ed.get("fehler", "Einfach-Ansicht nicht verfügbar"))
    try: v = json.load(open(VOREINST_DATEI, encoding="utf-8")).get("empfohlen") or {}
    except FileNotFoundError: v = {}
    except Exception as ex: raise ValueError(f"voreinstellungen.json ist fehlerhaft: {ex}")
    if v.get("basis_pack") and v["basis_pack"] != ed["basis_pack"]:
        raise ValueError(f"voreinstellungen.json gehört zu {v['basis_pack']}, einfach.json nutzt {ed['basis_pack']}")
    nach_schl = {}
    for m in ed["mods"]: nach_schl.setdefault(m["schluessel"], m)
    aus = []
    for k in v.get("aus") or []:
        m = nach_schl.get(einfach_schluessel(k))
        if not m: raise ValueError(f"voreinstellungen.json: „{k}“ ist nicht im Basis-Pack")
        if m["art"] not in EINFACH_SCHALTER: raise ValueError(f"voreinstellungen.json: „{k}“ ist kein Schalter (fest an)")
        aus.append(m["id"])
    kat = {m["id"]: m for m in katalog() if "fehler" not in m}; plan = []
    for k, werte in (v.get("einstellungen") or {}).items():
        m = nach_schl.get(einfach_schluessel(k)); km = kat.get(m["kat_id"]) if m else None
        if not km or not km.get("einstellungen_def"): raise ValueError(f"voreinstellungen.json: „{k}“ hat keine Einstellungen im Basis-Pack")
        alt = km.get("einstellungen") or {}; neu = dict(alt); neu.update(werte or {})
        if neu != alt: plan.append((km, neu))
    umgewandelt = []
    for km, neu in plan:
        f = mod_umwandeln(e, sp, km["id"], neu)
        if f: raise ValueError(f"{km['name']}: {f}")
        umgewandelt.append(km["name"])
    if isinstance(v.get("spiel"), dict) and v["spiel"]: spiel_einst_schreiben(sp, v["spiel"])
    return aus, umgewandelt


def mods_laden(ids):
    pk = pfad(einstellungen()["packordner"])
    def _o(i):   # 20.11. (Punkt 8): in aeltere_fassungen verschobene Ordner automatisch finden
        o = os.path.join(pk, i); a = os.path.join(os.path.dirname(o), dre_pack.ALT_ORDNER, os.path.basename(o))
        return a if not os.path.isfile(os.path.join(o, "mod.json")) and os.path.isfile(os.path.join(a, "mod.json")) else o
    try:   # M5 (01.12.): Anhaengsel (z. B. iqtrank_blau zu DreIQTrank) direkt hinter dem Haupt-Mod mit einbauen
        kat = [m for m in katalog() if "fehler" not in m]; namen = {m["id"]: m.get("name") for m in kat}
        vorhanden = {namen.get(i) for i in ids}; neu = []
        for i in ids:
            if namen.get(i) in ANHAENGSEL_VON and namen.get(i) not in ANHAENGSEL: pass
            neu.append(i)
            for a in ANHAENGSEL.get(namen.get(i), []):
                if a in vorhanden: continue
                kand = [m for m in kat if m.get("name") == a and not m.get("veraltet")]
                if kand: neu.append(kand[0]["id"]); vorhanden.add(a)
        ids = neu
    except Exception: pass
    return [dre_pack.lade_mod(_o(i)) for i in ids
            if not (dre_pack.sprachmod(i) and not os.path.isfile(os.path.join(_o(i), "mod.json")))]   # 20.11.: andere Sprachfassung


PARTEI_FELDER = {"stil": ["auto", "ausgewogen", "voodoo", "knocker", "brain", "vampyr"], "haltung": ["normal", "aggressiv", "defensiv"],
                 "ausbreitung": ["normal", "schnell", "sehr_schnell"],
                 "zwerge": [str(i) for i in list(range(0, 11)) + [12, 15, 20, 25]], "werkzeug": ["keine", "einfach", "gut", "profi"], "waffen": ["keine", "einfach", "gut", "profi"],
                 "erfahrung": ["0", "5", "10", "15", "25"],
                 "lebensdauer": ["50", "75", "100", "125", "150", "200", "300", "400", "500", "600", "700", "800", "1000"],
                 "geburten": ["original", "1", "2", "3", "4", "5", "6", "8", "10", "12", "15", "20", "25", "30"],   # 13.11. (Plan 83): Zwerge je Spielstunde, original = wie das Spiel
                 "hoechstzahl": ["original", "5", "8", "10", "12", "15", "20", "25", "30", "40", "50", "60", "80", "100", "120", "150", "200"],   # Hoechstzahl je Platz, original = Ziel des Spiels (7-22)
                 "mindest_laune": ["0", "20", "30", "40", "50", "60", "70", "80"], "mindest_wach": ["0", "20", "30", "40", "50", "60", "70", "80"],
                 "mindest_nahrung": ["0", "20", "30", "40", "50", "60", "70", "80"], "nahrungsdrang": ["normal", "gering", "aus"],
                 "funde": ["zivilisation", "welt"], "fund_kristall": ["5", "10", "15", "20", "25", "30", "40", "50", "60", "80", "100"],   # 24.11. (Nutzer): Funde beim Graben nach Zivilisationsstufe (ohne Laune-Halbierung) oder Welt (Original-Kampagne, Kristallerz-Anteil); fund_stufe v1
                 "baby_klau": ["original", "neu"],   # 24.11. (Nutzer): geklaute Babys beim Erwachsenwerden – Werte behalten (Spiel) oder neu (0, Start-Gehirn); mp_parteien v44
                 "ki_ausbau": ["ziel", "original"], "feuerstellen": ["auto", "1", "2", "3", "4", "5", "6"],
                 "ki_hilfe": ["aus", "leicht", "stark"], "ki_grabhilfe": ["aus", "normal", "stark"], "ki_arbeit": ["1_2", "2_3", "3_4"],
                 "ki_training": ["original", "2", "5", "10", "20"],   # 14.11. (Plan 94): Faktor Kampferfahrung je Dojo-Training
                 # 14.11. (Nutzer, Kampftrupps v1, KI v22): Truppgroesse, Angriffs-Abstand (Spielminuten), gefallene Angreifer ersetzen, Truppauswahl
                 "ki_trupp": ["original", "3", "5", "8", "12", "20"], "ki_angriff": ["original", "nie", "60", "40", "20", "10"],
                 "ki_ersatz": ["aus", "an"], "ki_truppwahl": ["original", "erfahren"], "ki_angriffsgang": ["aus", "an"], "ki_nachsetzen": ["an", "aus"],
                 # 15.11. (Regel „alles Neue im Modmanager abschaltbar“): bisher nur in der Parteien-Datei – Bauplatz-Regeln (v17/v20/v26) und Rückbau (v17)
                 "ki_platz": ["neu", "original"], "ki_rueckbau": ["an", "aus"],
                 # 08.12. (Nutzer, N13): Mindest-Laune/-Wachheit/-Nahrung von KI-Plätzen mindestens 50 % (mp_parteien v45), Standard an
                 "ki_mindest": ["an", "aus"]}
PARTEI_STD = {"lebensdauer": "100", "fund_kristall": "20"}   # sonst ist der erste Listeneintrag der Standard
# Einzelwerte je Platz (Zahl, leer = Spielstandard): Fertigkeiten 0-100 %, Gehirngröße in % (100 = normaler Zwerg). Das Spiel
# begrenzt atr_ExpMax auf 0..2 (misc/genattribs.tcl) – mit Community-Mod ChangeGameSettings auf 0..MAX_EXP – und kürzt beim
# nächsten Lernen alle Fertigkeiten anteilig auf diese Summe. Die Oberfläche begrenzt passend, das Spiel kappt zusätzlich.
PARTEI_ZAHLEN = {"e_holz": 100, "e_stein": 100, "e_metall": 100, "e_nahrung": 100, "e_energie": 100, "e_service": 100,
                 "e_transport": 100, "e_faust": 100, "e_schwert": 100, "e_zweihand": 100, "e_fern": 100, "e_abwehr": 100,
                 "gehirn": 99900, "gehirn_max": 99900}


def parteien_lesen(sp):
    """diggles_re_parteien.txt (Spielordner, gilt beim Host): je Zeile '<platz 0-7> {schluessel wert ...}'."""
    out = {}
    try:
        for z in open(os.path.join(sp, "diggles_re_parteien.txt"), encoding="latin-1"):
            z = z.strip()
            if not z or "{" not in z or not (z[0].isdigit() or re.match(r"^k[0-5] ", z) or re.match(r"^ki[0-7] ", z)): continue   # M1 (08.12.): ki0-ki7 = KI-Profil je Platz   # 23.11.: k0/k5 = Kampagne Host/Gast; 26.11.: k1-k4 = KI-Voelker der Kampagne
            nr, rest = z.split(" ", 1); w = rest.strip()[1:-1].split()
            e = {w[i]: w[i + 1] for i in range(0, len(w) - 1, 2)}
            alt = e.pop("ausruestung", "keine")                      # alte Einstellung (bis 10.11.) -> Pakete Stufe „einfach“
            if alt in ("werkzeug", "alles") and e.get("werkzeug", "keine") == "keine": e["werkzeug"] = "einfach"
            if alt in ("waffen", "alles") and e.get("waffen", "keine") == "keine": e["waffen"] = "einfach"
            # 13.11. (Plan 83, Nutzer): Prozent-Ziel und Geburtentempo entfallen -> Geburtenrate je Spielstunde + Hoechstzahl.
            # Alte feste Zahl (bev_fest) bzw. Prozent ueber 100 ("bis 22 x %") wird zur Hoechstzahl (naechster Listenwert); <= 100 % = Original.
            b = e.pop("bev_fest", ""); proz = e.pop("bevoelkerung", ""); e.pop("tempo_schneller", None)
            zahlen = [int(x) for x in PARTEI_FELDER["hoechstzahl"][1:]]
            if "hoechstzahl" not in e:
                if b.isdigit() and int(b) > 0: e["hoechstzahl"] = str(min(zahlen, key=lambda z: abs(z - int(b))))
                elif proz.isdigit() and int(proz) > 100:   # wie die alte Anzeige "bis 22 x %" (ChangeGameSettings: Maximale Population)
                    e["hoechstzahl"] = str(min(zahlen, key=lambda z: abs(z - 22 * int(proz) / 100)))
            for k in ("gehirn", "gehirn_max"):
                try:
                    if float(e.get(k, "1")) <= 0: e.pop(k)                # 0 = automatisch bzw. keine Grenze (0 hiesse: keine Erfahrung)
                except ValueError: e.pop(k, None)
            out[nr] = e
    except OSError: pass
    # M1 (Nutzer 08.12.): Spieler- und KI-Profil je Platz. Alte Dateien ohne ki-Zeilen: KI-Profil = bisherige Werte des Platzes (Verhalten gleich).
    for i in range(8):
        if f"ki{i}" not in out and str(i) in out: out[f"ki{i}"] = dict(out[str(i)])
    return out


def hirn_grenze(sp):
    """Bisherige Gehirn-Grenze und Startwert (atr_ExpMax) des angewendeten Packs: 2/1 bzw. ChangeGameSettings MAX_EXP/MIN_EXP.
    Der Mod mp_parteien hebt damit die Grenze an, wenn ein Platz mehr will (Zeile 'hirn {alt .. std ..}')."""
    alt, std = 2.0, 1.0
    try:
        aktiv = set(json.load(open(dre_pack.stand_datei(sp), encoding="utf-8")).get("mods", []))
        for m in katalog():
            if "ChangeGameSettings" in (m["id"] + " " + m["name"]) and (m["id"] in aktiv or m["name"] in aktiv):
                e = m.get("einstellungen") or {}
                alt = float(e.get("MAX_EXP", 2)); std = float(e.get("MIN_EXP", 1))
    except Exception: pass
    return alt, std


def parteien_schreiben(sp, d):
    zeilen = []
    # M1 (Nutzer 08.12.): 0-7 = Spieler-Profil (Mensch auf dem Platz), ki0-ki7 = KI-Profil (Host legt eine KI auf den Platz; Mod parteien_ki).
    # Fehlt ein KI-Profil (alte Vorgaben/Packs), gilt das bisherige Platz-Profil auch fuer die KI. KI-Zeilen werden immer geschrieben, damit
    # eine KI nie das Spieler-Profil erbt (das Spiel faellt ohne ki-Zeile auf die Platz-Zeile zurueck).
    for nr in list(range(8)) + [f"ki{i}" for i in range(8)] + ["k0", "k5"]:   # 23.11. (Nutzer): k0/k5 = Werte NUR fuer die Kampagne (Host/Gast), mp_parteien v41 + mp_koop v16zj
        e = d.get(str(nr), {}) or {}
        if str(nr).startswith("ki") and str(nr) not in d: e = d.get(str(nr)[2:], {}) or {}
        std = lambda k: PARTEI_STD.get(k, PARTEI_FELDER[k][0])
        w = {k: str(e.get(k, std(k))) for k in PARTEI_FELDER}
        # 08.12. (Fehler seit 10.11.): Lebensdauer-Werte ausserhalb der Liste (z. B. von Hand gesetzte 600 fuer k0/k5) NICHT auf den
        # Standard 100 zuruecksetzen - jedes "Anwenden" schreibt die Parteien neu, das liess aeltere Zwerge sofort an Altersschwaeche sterben.
        w = {k: (v if v in PARTEI_FELDER[k] or (k == "lebensdauer" and v.isdigit() and 10 <= int(v) <= 5000) else std(k)) for k, v in w.items()}
        for k, hoch in PARTEI_ZAHLEN.items():
            try: w[k] = str(max(0, min(hoch, int(float(str(e.get(k, "")).replace(",", "."))))))
            except ValueError: pass                                           # leer/ungültig = Spielstandard
        for k in ("gehirn", "gehirn_max"):
            if w.get(k) == "0": del w[k]                                      # 0 = automatisch / keine Grenze
        if not str(nr).startswith("ki") and all(w.get(k) == std(k) for k in PARTEI_FELDER) and not any(k in w for k in PARTEI_ZAHLEN): continue
        zeilen.append(f"{nr} {{" + " ".join(f"{k} {v}" for k, v in w.items()) + "}")
    # 26.11. (Nutzer, Solo-Schicht C2): KI-Voelker der Kampagne (Besitzer 1 Voodoos, 2 Knocker, 3 Brains, 4 Vampyre) - nur Geburten je
    # Spielstunde und Hoechstzahl. Das Spiel liest sie in der Kampagne ueber dre_partei_zwergwert (Zeile k<Besitzer>, mp_parteien v41);
    # alle anderen Werte dieser Voelker stellt DreKampagne ein. original = wie das Spiel (Zeile entfaellt).
    for nr in ("k1", "k2", "k3", "k4"):
        e = d.get(nr, {}) or {}
        w = {k: str(e.get(k, "original")) for k in ("geburten", "hoechstzahl")}
        w = {k: v for k, v in w.items() if v in PARTEI_FELDER[k] and v != "original"}
        if w: zeilen.append(f"{nr} {{" + " ".join(f"{k} {v}" for k, v in w.items()) + "}")
    if zeilen:
        alt, std = hirn_grenze(sp); zeilen.append(f"hirn {{alt {alt:g} std {std:g}}}")
    open(os.path.join(sp, "diggles_re_parteien.txt"), "w", encoding="latin-1").write("\n".join(zeilen) + ("\n" if zeilen else ""))


def ordner_oeffnen(was):
    """Spielstände (<Spiel>/data/Gamesave) bzw. Karten des Karteneditors (decomp/karten, *.json) im Dateimanager zeigen."""
    sp = einstellungen().get("spielordner", "")
    if was == "spielstaende": pfad = os.path.join(sp, "data", "Gamesave")
    elif was == "karten": pfad = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "karten"))
    elif was == "fehlerberichte": pfad = os.path.join(HIER, "fehlerberichte")   # A9 (08.12.)
    else: return {"ok": False, "fehler": "unbekannter Ordner"}
    if was == "spielstaende" and not os.path.isdir(os.path.join(sp, "data")): return {"ok": False, "fehler": "Spielordner nicht gefunden"}
    os.makedirs(pfad, exist_ok=True)
    try:
        if sys.platform.startswith("win"): os.startfile(pfad)  # noqa: S606 (nur ein Ordner)
        elif sys.platform == "darwin": subprocess.Popen(["open", pfad])
        else: subprocess.Popen(["xdg-open", pfad], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as e:
        return {"ok": False, "fehler": f"Ordner {pfad} nicht zu öffnen: {e}"}
    return {"ok": True, "pfad": pfad}


def sprachtabelle(l):
    """A7 (08.12.): Texttabelle de -> l aus sprache/<l>.json + sprache/zusatz.json (Einzelwoerter der Auswahllisten, Muster fuer Texte mit Zahlen)."""
    tx = {}
    try: tx.update(json.load(open(os.path.join(HIER, "sprache", l + ".json"), encoding="utf-8")))
    except (OSError, ValueError): pass
    try:
        z = json.load(open(os.path.join(HIER, "sprache", "zusatz.json"), encoding="utf-8"))
        tx.update(z.get("woerter", {}).get(l, {})); tx["__muster"] = z.get("muster", {}).get(l, [])
    except (OSError, ValueError): pass
    return tx


def kontakt():
    """A9 (Nutzer 08.12.): Ziel fuer Fehlerberichte (Discord), aus modmanager/kontakt.json; leer = Platzhalter."""
    try: k = json.load(open(os.path.join(HIER, "kontakt.json"), encoding="utf-8"))
    except (OSError, ValueError): k = {}
    d = str(k.get("discord", "")).strip()
    return {"discord": d if re.match(r"^https://(discord\.gg|discord\.com)/", d) else "", "text": str(k.get("discord_text", ""))}


# A6 (Nutzer 08.12.): "Mitspielen übers Netz" – eigene Adressen, Tailscale-Geräte übernehmen, Verbindung prüfen (TCP 12345).
# Nur lokale Abfragen (Netzwerkkarten, tailscale-Programm) und – auf Knopfdruck – ein Verbindungsversuch zu den eingetragenen Mitspielern.
def _tailscale_prog():
    import shutil
    for k in ("tailscale", r"C:\Program Files\Tailscale\tailscale.exe", "/Applications/Tailscale.app/Contents/MacOS/Tailscale"):
        w = shutil.which(k) if os.sep not in k and "\\" not in k else (k if os.path.exists(k) else None)
        if w: return w
    return None


def netz_info():
    import socket
    heim = []
    try:
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.connect(("192.0.2.1", 9)); heim.append(u.getsockname()[0]); u.close()   # kein Paket wird gesendet
    except OSError: pass
    try:
        for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = a[4][0]
            if not ip.startswith("127.") and ip not in heim: heim.append(ip)
    except OSError: pass
    ts = {"da": False, "ich": "", "name": "", "geraete": []}
    prog = _tailscale_prog()
    if prog:
        ts["da"] = True
        try:
            r = subprocess.run([prog, "status", "--json"], capture_output=True, text=True, timeout=4)
            j = json.loads(r.stdout or "{}")
            se = j.get("Self") or {}
            ts["ich"] = next((x for x in se.get("TailscaleIPs", []) if "." in x), ""); ts["name"] = se.get("HostName", "")
            for pe in (j.get("Peer") or {}).values():
                ip = next((x for x in pe.get("TailscaleIPs", []) if "." in x), "")
                if ip: ts["geraete"].append({"name": re.sub(r"[^A-Za-z0-9_-]", "", pe.get("HostName", ""))[:30], "ip": ip, "online": bool(pe.get("Online")), "os": pe.get("OS", "")})
        except (OSError, ValueError, subprocess.SubprocessError) as ex:
            ts["fehler"] = str(ex)[:120]
    heim = [ip for ip in heim if ip != ts["ich"] and not ip.startswith("100.")] or heim
    return {"heimnetz": heim, "tailscale": ts, "rechner": socket.gethostname()}


def verbindung_pruefen(ziele):
    import socket
    erg = []
    for z in ziele[:8]:
        z = z.strip().split()[0] if z.strip() else ""
        if z.startswith("extern="): z = z[7:]
        if not z or z.startswith("#") or z.startswith("lokal="): continue
        t = {"ziel": z}
        try:
            ip = socket.gethostbyname(z)
        except OSError:
            t.update(ok=False, text="Name unbekannt – Schreibweise prüfen"); erg.append(t); continue
        try:
            c = socket.create_connection((ip, 12345), timeout=3); c.close()
            t.update(ok=True, text="erreichbar – Diggles antwortet auf Port 12345 (Lobby offen? Dann in der Spieleliste „Join“)")
        except ConnectionRefusedError:
            t.update(ok=False, text="PC antwortet, aber kein Diggles-Host offen: beim Host Lobby öffnen (Mehrspieler → Host game)")
        except socket.timeout:
            t.update(ok=False, text="keine Antwort – PC aus, falsche Adresse, Tailscale nicht verbunden oder Firewall blockt Port 12345")
        except OSError as ex:
            t.update(ok=False, text=f"nicht erreichbar ({ex.strerror or ex}) – Adresse/Netz prüfen")
        erg.append(t)
    return erg


def spielername_lobby(n):
    """08.12. (Nutzertest): so zeigt die Hülle (pn_lesen) den Namen in der Lobby – Umlaute ae/oe/ue/ss, nur A-Z a-z 0-9 . _ - und Leerzeichen, 20 Zeichen."""
    ers = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue"}; z = ""
    for c in str(n):
        if len(z) >= 20: break
        if c in ers: z = (z + ers[c])[:20]
        elif c.isascii() and (c.isalnum() or c in "._-"): z += c
        elif c in " \t" and z and z[-1] != " ": z += " "
    return z.rstrip() or "Spieler"


def stand():
    e = einstellungen(); sp = e["spielordner"]
    aktiv = {}
    if sp and os.path.exists(dre_pack.stand_datei(sp)):
        try: aktiv = json.load(open(dre_pack.stand_datei(sp), encoding="utf-8"))
        except Exception: pass
    auto = 0
    try: auto = int(open(os.path.join(sp, "diggles_re_autosave.txt")).read().split()[0])
    except Exception: pass
    abstand = "1.0"
    try: abstand = open(os.path.join(sp, "diggles_re_karte.txt")).read().split()[0]
    except Exception: pass
    sicht = False
    turbo = [0, 4]
    try: turbo = [int(x) for x in open(os.path.join(sp, "diggles_re_turbo.txt")).read().split()[:2]]
    except Exception: pass
    try: sicht = open(os.path.join(sp, "diggles_re_volle_sicht.txt")).read().strip() == "1"
    except Exception: pass
    koop = False
    try: koop = open(os.path.join(sp, "diggles_re_koop.txt")).read().strip() == "1"
    except Exception: pass
    hosts = ""
    try: hosts = open(os.path.join(sp, "diggles_re_hosts.txt"), encoding="utf-8", errors="replace").read()
    except Exception: pass
    spname = ""   # N5 (08.12.): eigener Name in der Lobby (Hülle liest diggles_re_spielername.txt beim Start)
    try: spname = open(os.path.join(sp, "diggles_re_spielername.txt"), encoding="utf-8", errors="replace").read().splitlines()[0].strip()
    except Exception: pass
    kat = katalog()
    try: einfach = einfach_daten(kat)   # 04.12.: Einfach-Ansicht (nur Anzeige)
    except Exception as ex: einfach = {"ok": False, "fehler": f"Einfach-Ansicht: {ex}"}
    return {"koop": koop, "hosts": hosts, "spielername": spname, "spielername_lobby": spielername_lobby(spname) if spname else "", "einstellungen": e, "spiel_ok": bool(sp) and os.path.isdir(os.path.join(sp, "data")),
            "einfach": einfach, "laufzeitstufe": lauf_stufe(sp), "mods": kat, "buendel": [{"kategorie": k, "name": n, "text": t, "mitglieder": g} for k, n, t, g in BUENDEL], "kontakt": kontakt(), "sprache": einstellungen().get("sprache", ""), "packs": packs(), "aktiv": aktiv, "autosave": auto, "abstand": abstand, "volle_sicht": sicht, "turbo": turbo, "glaetten": stand_klein()["glaetten"], "hoehlen": stand_klein()["hoehlen"], "hoehlen_stufen": stand_klein()["hoehlen_stufen"],
            "cw_zeit": stand_klein()["cw_zeit"], "marken": stand_klein()["marken"], "seqkamera": stand_klein()["seqkamera"], "seqton": stand_klein()["seqton"],
            "lokal": lokal_schalter_lesen(sp), "parteien": parteien_lesen(sp) if sp else {}}



# ---- Zwerg-Inspektor (Testhilfe): liest über den Befehlskanal der Hülle (diggles_re_befehl.tcl -> .out) Werte aller Zwerge
# aller Völker. Nur lesend (get_*), außer „Kamera hin“ (set_view, nur Ansicht dieses PCs) – im Mehrspieler ohne Einfluss auf den Gleichlauf.
_befehl_sperre = threading.Lock()


class _DateiSperre:
    """Sperre auch über Prozessgrenzen (Inspektor + Testskripte teilen sich den einen Befehlskanal).
    Linux: fcntl.flock; Windows (11./12.11., W403: Inspektor und Testwerkzeug kamen sich in die Quere): msvcrt.locking auf Byte 0, bis 20 s warten."""
    def __init__(self, sp): self.pfad = os.path.join(sp, "diggles_re_befehl.sperre"); self.f = None; self.win = False
    def __enter__(self):
        _befehl_sperre.acquire()
        try:
            import fcntl
            self.f = open(self.pfad, "w"); fcntl.flock(self.f, fcntl.LOCK_EX)
        except ImportError:
            try:
                import msvcrt, time
                self.f = open(self.pfad, "a+")
                for _ in range(200):
                    try: self.f.seek(0); msvcrt.locking(self.f.fileno(), msvcrt.LK_NBLCK, 1); self.win = True; break
                    except OSError: time.sleep(0.1)
            except Exception: self.f = None
        except Exception: self.f = None
        return self
    def __exit__(self, *a):
        try:
            if self.f:
                if self.win:
                    try:
                        import msvcrt; self.f.seek(0); msvcrt.locking(self.f.fileno(), msvcrt.LK_UNLCK, 1)
                    except Exception: pass
                self.f.close()
        finally: _befehl_sperre.release()


def spiel_befehl(sp, tcl, warte=6.0, ganz=False):
    import time
    with _DateiSperre(sp):
        aus = os.path.join(sp, "diggles_re_befehl.out")
        try: os.remove(aus)
        except OSError: pass
        neu = os.path.join(sp, "diggles_re_befehl.tcl.neu")
        open(neu, "w", encoding="latin-1", errors="replace").write(tcl)
        os.replace(neu, os.path.join(sp, "diggles_re_befehl.tcl"))
        t0 = time.time()
        while time.time() - t0 < warte:
            if os.path.exists(aus):
                time.sleep(0.15)
                t = open(aus, encoding="latin-1").read()
                if ganz:
                    if "\nnr=" not in "\n" + t: time.sleep(0.2); continue   # #alle: Datei wird noch geschrieben
                    return True, t
                kopf, _, rest = t.partition("\n")
                return ("code=0" in kopf), rest.rstrip("\n")
            time.sleep(0.1)
        try: os.remove(os.path.join(sp, "diggles_re_befehl.tcl"))
        except OSError: pass
        return False, "Keine Antwort vom Spiel (läuft es, mit Diggles-RE-Hülle?)"


ZWERGE_TCL = r"""set r [list "#[join [get_expattrib] ,]" "T\t[gettime]\t[join [lrange [get_view] 0 1] { }]"]
foreach o {0 1 2 3 4 5 6 7} {
 set l [obj_query 0 -class Zwerg -owner $o -limit 300]
 if {$l == 0} { continue }
 set b [obj_query 0 -class Baby -owner $o -limit 300]; if {$b == 0} { set b {} }
 lappend r "B\t$o\t[llength $b]"
 foreach z $l {
  set p [get_pos $z]; set e {}; foreach a [get_expattrib] { lappend e [format %.2f [get_attrib $z $a]] }
  set inv {}; foreach i [inv_list $z] { lappend inv [get_objclass $i] }
  set alter 0; catch { set alter [format %.1f [expr {([gettime] - [obj_eval $z {set birthtime}]) / 1800.0}]] }
  lappend r [join [list Z $o $z [get_objname $z] [get_objgender $z] [state_get $z] [format %.0f [lindex $p 0]] [format %.0f [lindex $p 1]] [format %.2f [get_attrib $z atr_Hitpoints]] [format %.2f [get_attrib $z atr_Nutrition]] [format %.2f [get_attrib $z atr_Alertness]] [format %.2f [get_attrib $z atr_Mood]] [format %.2f [get_attrib $z atr_ExpMax]] $alter [join $e ,] [join $inv ,]] "\t"]
 }
}
join $r "\n"
"""


def zwerge_lesen(sp):
    ok, t = spiel_befehl(sp, ZWERGE_TCL)
    if not ok: return {"ok": False, "fehler": t[:300]}
    fert, zw, babys, zeit, ansicht = [], [], {}, 0.0, []
    for z in t.split("\n"):
        if z.startswith("#"): fert = z[1:].split(","); continue
        f = z.split("\t")
        if f[0] == "B" and len(f) >= 3: babys[f[1]] = int(f[2]); continue
        if f[0] == "T" and len(f) >= 2:
            try: zeit = float(f[1]); ansicht = [round(float(v)) for v in f[2].split()][:2] if len(f) > 2 else []
            except ValueError: pass
            continue
        if f[0] != "Z" or len(f) < 16: continue
        zw.append({"besitzer": int(f[1]), "id": f[2], "name": f[3], "geschlecht": f[4], "zustand": f[5], "x": f[6], "y": f[7],
                   "lp": f[8], "nahrung": f[9], "wach": f[10], "laune": f[11], "gehirn": f[12], "alter": f[13],
                   "fert": f[14].split(",") if f[14] else [], "inventar": [i for i in f[15].split(",") if i]})
    return {"ok": True, "fertigkeiten": fert, "zwerge": zw, "babys": babys, "spielzeit": zeit, "ansicht": ansicht}


def mod_umwandeln(e, sp, mod_id, werte):
    """Community-Mod mit neuen Einstellungen neu umwandeln (dre_import.py). Rückgabe: Fehlertext oder ''."""
    import subprocess
    ordner = os.path.normpath(os.path.join(pfad(e["packordner"]), mod_id))
    alt = json.load(open(os.path.join(ordner, "mod.json"), encoding="utf-8"))
    if not os.path.isdir(alt.get("quelle", "") or ""): return "Quelle des Community-Mods fehlt"
    args = []
    for de in alt.get("einstellungen_def", []):
        v = werte.get(de["id"], vorgabe_std(alt.get("name", ""), de))   # N7: Standard aus vorgaben.json
        if de.get("typ") == "bool": v = "true" if v in (True, "true", 1, "1") else "false"
        else:
            v = int(v)
            if de.get("min") is not None: v = max(int(de["min"]), v)
            if de.get("max") is not None: v = min(int(de["max"]), v)
        args.append(f"{de['id']}={v}")
    imp = os.path.join(HIER, "..", "testmods", "dre_import.py")
    r = subprocess.run([sys.executable, imp, alt["quelle"], sp, ordner] + args, capture_output=True, text=True, timeout=120)
    if r.returncode: return (r.stderr or r.stdout)[-300:]
    neu = json.load(open(os.path.join(ordner, "mod.json"), encoding="utf-8"))
    for k in ("mp", "mp_beleg", "kategorie"):        # Test-Status bleibt, nur die Werte ändern sich
        if k in alt: neu[k] = alt[k]
    json.dump(neu, open(os.path.join(ordner, "mod.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return ""


# F4 (Solo 27.11., Nutzerwunsch): Schwierigkeitsstufen der Kampagne. Eine Stufe = Werte fuer DreMonster (nur Kampagne und Bosse),
# DreKampagne (alle Einstellungen) und Geburten/Hoechstzahl der KI-Voelker (Zeilen k1-k4). Datei schwierigkeit.json neben dem Modmanager.
# Standard = Original, Schwer = Werte beim ersten Aufruf (Stand des Nutzers 26.11.), Brutal = aus Schwer abgeleitet. Ein Klick schreibt
# die Werte wie eine normale Einstellungsaenderung (mod_umwandeln) - danach wie immer "Anwenden". Konzept: decomp/vorschlaege/SCHWIERIGKEIT.md
SW_DATEI = os.path.join(HIER, "schwierigkeit.json")
SW_GRUPPEN = {"DreMonster": ("KAMPAGNE_SCHADEN", "KAMPAGNE_ZAEHIGKEIT", "BOSS_SCHADEN", "BOSS_ZAEHIGKEIT"), "DreKampagne": None}
SW_K = ("k1", "k2", "k3", "k4")


def sw_mods(sp):
    """Die Mods jeder Gruppe im angewendeten Pack (Katalog-Eintrag mit Einstellungen)."""
    try: aktiv = json.load(open(dre_pack.stand_datei(sp), encoding="utf-8")).get("mods", [])
    except Exception: aktiv = []
    kat = [m for m in katalog() if "fehler" not in m and m.get("einstellungen_def")]
    out = {}
    for g in SW_GRUPPEN:   # die Stand-Datei nennt Mod-NAMEN; gemeint ist die aktuelle (nicht veraltete) Fassung bzw. eine Fassung mit passender id
        if g not in aktiv and not any(g in str(x) for x in aktiv): continue
        kand = [m for m in kat if m["name"] == g]
        m = next((m for m in kand if m["id"] in aktiv), None) or next((m for m in kand if not m.get("veraltet")), None)
        if m: out[g] = m
    return out


def sw_aktuell(sp):
    st = {"mods": {}, "k": {}}
    for g, m in sw_mods(sp).items():
        defs = {d["id"]: d for d in m["einstellungen_def"]}
        keys = [k for k in (SW_GRUPPEN[g] or defs) if k in defs]
        e = m.get("einstellungen") or {}
        st["mods"][g] = {k: e.get(k, defs[k].get("standard")) for k in keys}
    p = parteien_lesen(sp)
    for k in SW_K: st["k"][k] = {f: (p.get(k) or {}).get(f, "original") for f in ("geburten", "hoechstzahl")}
    return st


def sw_original(sp):
    st = {"mods": {}, "k": {k: {"geburten": "original", "hoechstzahl": "original"} for k in SW_K}}
    for g, m in sw_mods(sp).items():
        defs = {d["id"]: d for d in m["einstellungen_def"]}
        keys = [k for k in (SW_GRUPPEN[g] or defs) if k in defs]
        st["mods"][g] = {k: (100 if g == "DreMonster" else defs[k].get("standard")) for k in keys}   # DreMonster: 100 % = Original
    return st


def sw_brutal(s):
    import copy
    b = copy.deepcopy(s)
    for k, v in b["mods"].get("DreMonster", {}).items():
        b["mods"]["DreMonster"][k] = min(400, int(round(float(v) * 4 / 3 / 5.0)) * 5)        # 150 -> 200
    dk = b["mods"].get("DreKampagne", {})
    for k, v in list(dk.items()):
        if isinstance(v, bool):
            if k.startswith(("TRUPPWAHL_", "NACHSETZEN_")): dk[k] = True
            continue
        if not isinstance(v, (int, float)): continue
        if k.startswith(("WERKZEUG_", "WAFFEN_")): dk[k] = min(3, int(v) + 1)
        elif k.startswith(("ERFAHRUNG_", "KAMPF_")): dk[k] = min(100, int(v * 1.5))
        elif k.startswith(("LAUNE_MIN_", "WACH_MIN_", "NAHRUNG_MIN_")): dk[k] = max(int(v), 60) if v else 0
        elif k.startswith("BEV_"): dk[k] = min(1000, int(v * 1.5))
        elif k.startswith("TRUPP_"): dk[k] = min(20, int(v) + 2) if v else 0
        elif k.startswith("ANGRIFF_"): dk[k] = max(5, int(v * 0.75)) if v else 0
        elif k == "MONSTER_MENGE": dk[k] = 100
    opt = PARTEI_FELDER["geburten"]
    for w in b["k"].values():
        g = w.get("geburten", "original")
        if g != "original":
            ziel = float(g) * 1.5; w["geburten"] = next((o for o in opt[1:] if float(o) >= ziel), opt[-1])
    return b


def sw_laden(sp):
    try: d = json.load(open(SW_DATEI, encoding="utf-8"))
    except Exception: d = {}
    # M3 (Nutzer 30.11. 21:40): nur noch Standard (Original) und Brutal (FEST = Stand des Testlaufs, bisher "Schwer" = Einstellungen vom 26.11.);
    # "Custom" in der Lobby = die Werte aus dem Modmanager. "Schwer" entfaellt (alte .mp/diggles_re_stufe.txt mit "schwer" fallen auf Custom zurueck).
    # 06.12. (Nutzer): "schwer" ist wieder eine FESTE Stufe (eigene Werte, schwer_fest) - nur gueltig mit schwer_fest, sonst (alte Datei,
    # in der "schwer" die heutigen Brutal-Werte meint) wird sie nicht als Schwer benutzt.
    if d.get("schwer") and not d.get("schwer_fest"): d.pop("schwer", None)
    if not d.get("brutal_fest") or "standard" not in d:
        brutal = d.get("schwer") or d.get("brutal") or sw_aktuell(sp)
        d = {"hinweis": "Schwierigkeitsstufen der Kampagne (Modmanager). standard = Original, brutal = fester Stand des Testlaufs (30.11.); Custom = Werte im Modmanager. k1-k4 = KI-Voelker (Geburten/Hoechstzahl).",
             "standard": d.get("standard") or sw_original(sp), "brutal": brutal, "brutal_fest": True,
             "brutal_stand": "Testlauf-Stand (Einstellungen des Nutzers vom 26.11., gespielt bis 30.11.)"}
        json.dump(d, open(SW_DATEI, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return d


def sw_anwenden(e, sp, stufe):
    """Werte der Stufe in die Mod-Einstellungen und die k-Zeilen schreiben. Rueckgabe: Liste der Fehler."""
    d = sw_laden(sp); s = d[stufe]; mods = sw_mods(sp); fehler = []
    for g, werte in s.get("mods", {}).items():
        m = mods.get(g)
        if not m: fehler.append(f"{g} ist nicht im angewendeten Pack"); continue
        neu = dict(m.get("einstellungen") or {}); neu.update(werte)
        f = mod_umwandeln(e, sp, m["id"], neu)
        if f: fehler.append(f"{g}: {f}")
    p = parteien_lesen(sp)
    for k, w in s.get("k", {}).items(): p.setdefault(k, {}); p[k].update(w)
    parteien_schreiben(sp, p)
    return fehler


def sw_speichern(sp, stufe):
    d = sw_laden(sp)
    if stufe in ("standard", "schwer", "brutal"): raise ValueError("Standard, Schwer und Brutal sind fest - Custom = die Werte im Modmanager")
    d[stufe] = sw_aktuell(sp)
    json.dump(d, open(SW_DATEI, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return d


def sw_tabelle_neu(e, sp):
    """29.11. (Plan 13/Antwort 4): Nach dem Speichern einer Stufe die Laufzeit-Tabelle (dre_stufen.tcl im Mod DreKampagne, gilt fuer die
    Lobby-Stufen Standard/Brutal) neu erzeugen und DreKampagne mit seinen aktuellen Einstellungen neu umwandeln - danach wie immer "Anwenden".
    Rueckgabe: Fehlertext oder ''."""
    import subprocess
    r = subprocess.run([sys.executable, os.path.join(HIER, "..", "tools", "stufen_tabelle.py")], capture_output=True, text=True)
    if r.returncode: return "stufen_tabelle.py: " + (r.stderr or r.stdout)[-300:]
    m = sw_mods(sp).get("DreKampagne")
    if not m: return "DreKampagne ist nicht im angewendeten Pack"
    return mod_umwandeln(e, sp, m["id"], m.get("einstellungen") or {})


# Fehlerbericht: ZIP mit Spielstand, Pack + Prüfsumme, Parteien, Hüllen-Log (IP-Adressen unkenntlich) und Notiz – zum Verschicken,
# damit wir Fehler mit demselben Stand nachstellen können. Liegt in modmanager/fehlerberichte/.
def spielstaende(sp):
    gs = os.path.join(sp, "data", "Gamesave")
    try: l = [f for f in os.listdir(gs) if f.lower().endswith(".sav")]
    except OSError: return []
    l.sort(key=lambda f: os.path.getmtime(os.path.join(gs, f)), reverse=True)
    import time
    return [{"datei": f, "name": f[5:-4] if f.startswith("save_") else f[:-4],
             "zeit": time.strftime("%d.%m. %H:%M", time.localtime(os.path.getmtime(os.path.join(gs, f))))} for f in l]


def ladelobby_stand(sp):
    """Nachtschicht 11./12.11. (Plan 48): Mehrspieler-Spielstände mit Begleitdatei <save>.sav.mp (Hülle ab nacht60) + Vormerkung."""
    gs = os.path.join(sp, "data", "Gamesave"); liste = []
    for s in spielstaende(sp):
        mp = os.path.join(gs, s["datei"] + ".mp")
        if not os.path.exists(mp): continue
        e = {**s, "karte": "?", "plaetze": [], "spielzeit": ""}
        try:
            for z in open(mp, encoding="latin-1"):
                w = z.split()
                if len(w) >= 2 and w[0] == "karte": e["karte"] = w[1]
                elif len(w) >= 2 and w[0] == "zeit":
                    try: m = int(float(w[1])) // 60; e["spielzeit"] = f"{m // 60} h {m % 60:02d} min"
                    except ValueError: pass
                elif len(w) >= 4 and w[0] == "platz": e["plaetze"].append({"platz": int(w[1]), "typ": w[2], "ip": w[3], "name": w[4] if len(w) > 4 else "-"})
        except OSError: continue
        liste.append(e)
    vor = ""
    try: vor = open(os.path.join(sp, "diggles_re_ladelobby.txt"), encoding="latin-1").read().strip()
    except OSError: pass
    return {"ok": True, "liste": liste, "vorgemerkt": vor.replace("\\", "/").split("/")[-1] if vor else ""}


def _unkenntlich(t):
    """09.12. (W2500): Text für den Fehlerbericht entschärfen – IP-Adressen, Rechnernamen (eigener und aus gethostbyname(...)-Zeilen,
    z. B. Tailscale-Gerätenamen der Mitspieler) und Benutzernamen in Pfaden (C:\\Users\\<name>, /home/<name>) unkenntlich machen."""
    import re, socket, platform
    t = re.sub(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", "x.x.x.x", t)
    namen = set()
    for f in (socket.gethostname, platform.node, lambda: os.environ.get("COMPUTERNAME", "")):
        try: n = (f() or "").strip()
        except Exception: n = ""
        if len(n) >= 3: namen.add(n); namen.add(n.split(".")[0])
    for n in re.findall(r"gethostbyname\(([^)\s]+)\)", t):
        if n.lower() != "localhost" and len(n) >= 3: namen.add(n)
    for n in sorted(namen, key=len, reverse=True):
        if len(n) >= 3 and n.lower() != "localhost": t = re.sub(re.escape(n), "PC-NAME", t, flags=re.I)
    t = re.sub(r"(?i)([\\/](?:users|benutzer|home|documents and settings)[\\/])[^\\/\r\n\t\"']+", r"\1BENUTZER", t)
    return t


def bericht_packen(sp, notiz, save):
    import zipfile, time, re, platform
    gs = os.path.join(sp, "data", "Gamesave")
    alle = [x["datei"] for x in spielstaende(sp)]
    if save and save not in alle: raise ValueError("Spielstand nicht gefunden")
    if not save and alle: save = alle[0]
    ordner = os.path.join(HIER, "fehlerberichte"); os.makedirs(ordner, exist_ok=True)
    ziel = os.path.join(ordner, time.strftime("fehlerbericht_%Y%m%d_%H%M%S.zip"))
    with zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED) as z:
        if save:
            z.write(os.path.join(gs, save), "spielstand/" + save)
            if os.path.isfile(os.path.join(gs, save + ".mp")): z.write(os.path.join(gs, save + ".mp"), "spielstand/" + save + ".mp")   # 04.12.: Platzliste der Lade-Lobby
        for f in (dre_pack.stand_datei(sp), os.path.join(sp, "diggles_re_parteien.txt"), os.path.join(sp, "dre_pack.log"), os.path.join(sp, "diggles_re_spielername.txt")):   # 01.12. (MM): + Anwenden-Protokoll; A9 (08.12.): + Spielername
            if os.path.isfile(f): z.writestr(os.path.basename(f), _unkenntlich(open(f, encoding="latin-1", errors="replace").read()))   # 09.12.: Text entschärft
        lp = os.path.join(sp, "diggles_re_net.log")
        if os.path.isfile(lp):
            t = open(lp, encoding="latin-1", errors="replace").read()[-3000000:]
            # 04.12. (Hülle ab nacht99): Das Log wird ab 32 MB nach .log.alt verschoben - ist der neue Teil kurz, das Ende des alten davor setzen
            la = lp + ".alt"
            if len(t) < 3000000 and os.path.isfile(la):
                t = open(la, encoding="latin-1", errors="replace").read()[-(3000000 - len(t)):] + "\n(--- Fortsetzung in diggles_re_net.log ---)\n" + t
            t = _unkenntlich(t)     # IP-Adressen, Rechnernamen, Benutzernamen in Pfaden unkenntlich (09.12.: + Rechnernamen, W2500)
            z.writestr("diggles_re_net.log", t)
        # 05.12. (Bestandsliste M9): Tcl-Fehler der Engine (Datei tclerrors.txt im Spielordner, nur vorhanden, wenn ein Fehler auftrat) mitnehmen,
        # mit Änderungszeit, damit man sie dem Hüllen-Log zuordnen kann
        for te in (os.path.join(sp, "tclerrors.txt"), os.path.join(sp, "data", "tclerrors.txt")):
            if os.path.isfile(te):
                t = open(te, encoding="latin-1", errors="replace").read()[-500000:]
                t = _unkenntlich(t)
                kopf = "(tclerrors.txt, zuletzt geändert %s)\n" % time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(te)))
                z.writestr("tclerrors.txt" if te.endswith(os.sep + "tclerrors.txt") and os.path.dirname(te) == sp else "data_tclerrors.txt", kopf + t)
        z.writestr("notiz.txt", notiz or "")
        z.writestr("info.json", json.dumps({"art": "Diggles-RE Fehlerbericht", "version": 1, "zeit": time.strftime("%Y-%m-%d %H:%M:%S"),
                                            "spielstand": save or "", "system": platform.system()}, ensure_ascii=False, indent=1))
    return ziel, save


# B9 (Nutzer 08./09.12.): Knopf „Bericht senden“ – schickt die gepackte ZIP per Discord-Webhook in den (für alle schreibgeschützten) Kanal
# der Entwickler. Die Webhook-Adresse steht nur verschleiert in kontakt.json ("webhook_x"; wer sie missbraucht, bekommt einen neuen Webhook
# und alle ein Update). Bremse: höchstens 1 Bericht je 5 Minuten und 6 je Tag pro PC, höchstens 9,5 MB (Discord-Grenze 10 MB).
_WH_SCHL = b"DigglesUnited-Fehlerbericht"
def _wh_ver(t):
    import base64
    return base64.b64encode(bytes(b ^ _WH_SCHL[i % len(_WH_SCHL)] for i, b in enumerate(t.encode()))).decode()
def webhook_url():
    import base64
    try: k = json.load(open(os.path.join(HIER, "kontakt.json"), encoding="utf-8"))
    except (OSError, ValueError): return ""
    u = str(k.get("webhook", "")).strip()
    if not u and k.get("webhook_x"):
        try: d = base64.b64decode(k["webhook_x"]); u = bytes(b ^ _WH_SCHL[i % len(_WH_SCHL)] for i, b in enumerate(d)).decode()
        except (ValueError, UnicodeDecodeError): u = ""
    return u if re.match(r"^https://(discord\.com|discordapp\.com)/api/webhooks/\d+/[\w-]+$", u) else ""


def bericht_senden(sp, datei):
    import time, zipfile, urllib.request, uuid
    url = webhook_url()
    if not url: raise ValueError("Senden ist in diesem Modmanager nicht eingerichtet – bitte die ZIP-Datei selbst schicken.")
    ordner = os.path.join(HIER, "fehlerberichte"); name = os.path.basename(str(datei))
    pfad = os.path.join(ordner, name)
    if not re.match(r"^fehlerbericht_\d{8}_\d{6}\.zip$", name) or not os.path.isfile(pfad): raise ValueError("Bericht nicht gefunden – bitte neu packen.")
    gr = os.path.getsize(pfad)
    if gr > 9_500_000: raise ValueError(f"Der Bericht ist zu groß zum Senden ({gr // 1_000_000} MB, höchstens 9,5 MB) – bitte die ZIP-Datei selbst schicken.")
    lp = os.path.join(ordner, "gesendet.json")
    try: log = [t for t in json.load(open(lp)) if time.time() - t < 86400]
    except (OSError, ValueError): log = []
    if log and time.time() - max(log) < 300: raise ValueError(f"Bitte kurz warten – der letzte Bericht ging vor {int(time.time() - max(log))} s raus (höchstens einer je 5 Minuten).")
    if len(log) >= 6: raise ValueError("Heute wurden schon 6 Berichte gesendet – bitte die ZIP-Datei selbst schicken.")
    notiz = spieler = ""; pack = {}
    try:
        with zipfile.ZipFile(pfad) as z:
            n = z.namelist()
            if "notiz.txt" in n: notiz = z.read("notiz.txt").decode("utf-8", "replace")
            if "diggles_re_spielername.txt" in n: spieler = z.read("diggles_re_spielername.txt").decode("latin-1", "replace").strip()
            if "dre_stand.json" in n: pack = json.loads(z.read("dre_stand.json").decode("utf-8"))
    except (zipfile.BadZipFile, ValueError): raise ValueError("Die Datei ist kein gültiger Fehlerbericht.")
    text = (f"**Fehlerbericht** von {spieler or 'Spieler'} · Modmanager v{MM_VERSION} · Pack {pack.get('pack', '?')} `{pack.get('pruefsumme', '?')}`\n"
            + (notiz.strip()[:1500] or "(ohne Notiz)"))
    grenze = "----dre" + uuid.uuid4().hex
    teile = [f"--{grenze}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\nContent-Type: application/json\r\n\r\n".encode()
             + json.dumps({"content": text[:1900], "allowed_mentions": {"parse": []}}).encode() + b"\r\n",
             f"--{grenze}\r\nContent-Disposition: form-data; name=\"files[0]\"; filename=\"{name}\"\r\nContent-Type: application/zip\r\n\r\n".encode()
             + open(pfad, "rb").read() + b"\r\n", f"--{grenze}--\r\n".encode()]
    q = urllib.request.Request(url, data=b"".join(teile), method="POST",
                               headers={"Content-Type": "multipart/form-data; boundary=" + grenze, "User-Agent": f"DigglesModmanager/{MM_VERSION}"})
    try:
        with urllib.request.urlopen(q, timeout=60) as r: code = r.status
    except urllib.error.HTTPError as e:
        raise ValueError(f"Discord hat den Bericht abgelehnt (HTTP {e.code}) – bitte die ZIP-Datei selbst schicken.")
    except OSError as e:
        raise ValueError(f"Keine Verbindung zu Discord ({e}) – bitte später nochmal oder die ZIP-Datei selbst schicken.")
    log.append(time.time()); json.dump(log, open(lp, "w"))
    return code


# ---- B10 (Nutzer 08./09.12., Konzept KONZEPT_UPDATE_A8.md): Update-Knopf. Nur im verteilten Paket „Diggles United“ (version.json eine
# Ebene über modmanager/), nie im Entwicklungsordner. Netz nur auf Knopfdruck und erst nach einmaliger Zustimmung (einstellungen.json
# „update_erlaubt“). Fragt nur GitHub (Release-Liste), schickt nichts vom Spieler. Download = Release-Anhang Diggles-United-<tag>.zip + .sha256;
# SHA-256 muss passen. Austausch: nur Dateien des neuen Pakets überschreiben (vorher Sicherung nach alt/<alte Version>/), eigene Dateien
# (einstellungen.json, Fehlerberichte, eigene Packs, Sicherungen) bleiben. Danach startet der Modmanager neu; das Pack neu anwenden.
WURZEL = os.path.normpath(os.path.join(HIER, ".."))
UPD_BEHALTEN = ("modmanager/einstellungen.json", "modmanager/fehlerberichte/", "alt/")


def erzeugte_dateien(sp):
    """B10 (09.12.): abgeleitete Texturen (veraenderte Spieldateien) werden nie verteilt, sondern auf jedem PC aus dem eigenen Original
    erzeugt: Gast-Drachen-Ei (mp_koop, scripts/gastei_textur.py) und blauer IQ-Trank (iqtrank_blau, scripts/iqtrank_textur.py).
    Laeuft vor Pruefen/Anwenden, nur wenn die Datei fehlt."""
    if not sp or not os.path.isdir(os.path.join(sp, "data")): return
    sk = os.path.join(WURZEL, "scripts"); tm = os.path.join(WURZEL, "testmods")
    auf = [("gastei_textur.py", os.path.join(tm, "mp_koop", "erzeugt", "m256", "gelbneb_saeule1_dre_gast.tga"), []),
           ("iqtrank_textur.py", os.path.join(tm, "iqtrank_blau_v1", "erzeugt", "m064", "enviro_gold_dre_iq.tga"), [os.path.join(tm, "iqtrank_blau_v1", "erzeugt")])]
    for skript, ziel, extra in auf:
        if os.path.isfile(ziel) or not os.path.isfile(os.path.join(sk, skript)) or not os.path.isdir(os.path.dirname(os.path.dirname(os.path.dirname(ziel)))): continue
        try: subprocess.run([sys.executable, os.path.join(sk, skript), sp] + extra, check=True, timeout=120, capture_output=True)
        except Exception as ex: print(f"{skript}: {ex}")


def paket_info():
    try: v = json.load(open(os.path.join(WURZEL, "version.json"), encoding="utf-8"))
    except (OSError, ValueError): return None
    return v if isinstance(v, dict) and v.get("repo") and v.get("version") else None


def _vers(t):
    return tuple(int(x) for x in re.findall(r"\d+", str(t))[:4]) or (0,)


def _hole(url, roh=False):
    import urllib.request
    q = urllib.request.Request(url, headers={"User-Agent": f"DigglesUnited-Modmanager/{MM_VERSION}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(q, timeout=60) as r:
        d = r.read(200_000_000)
    return d if roh else json.loads(d.decode("utf-8"))


def update_pruefen():
    pi = paket_info()
    if not pi: return {"ok": False, "hinweis": "Entwickler-Fassung – Updates gibt es nur im Paket „Diggles United“."}   # 09.12. (Nutzer, Testliste 15): freundlicher; Spieler-Paket hat immer version.json
    if not re.match(r"^[\w.-]+/[\w.-]+$", pi["repo"]): return {"ok": False, "fehler": "version.json: ungültiger Ort"}
    try: r = _hole(f"https://api.github.com/repos/{pi['repo']}/releases/latest")
    except Exception as ex:
        if getattr(ex, "code", 0) == 404: return {"ok": False, "fehler": "Es ist noch keine Version veröffentlicht."}
        return {"ok": False, "fehler": f"Keine Verbindung zu GitHub ({ex})."}
    tag = str(r.get("tag_name", "")); anh = {a.get("name"): a.get("browser_download_url") for a in r.get("assets", [])}
    neu = _vers(tag) > _vers(pi["version"])
    return {"ok": True, "eigene": pi["version"], "neueste": tag, "neu": neu, "text": str(r.get("body") or "")[:1500],
            "zip": anh.get(f"Diggles-United-{tag}.zip", ""), "sha": anh.get(f"Diggles-United-{tag}.zip.sha256", "")}


def update_ausfuehren():
    import hashlib, zipfile, io, shutil, time
    u = update_pruefen()
    if not u.get("ok"): return u
    if not u["neu"]: return {"ok": False, "fehler": "Du hast schon die neueste Version."}
    if not (u["zip"].startswith("https://github.com/") and u["sha"].startswith("https://github.com/")):
        return {"ok": False, "fehler": "Das Release hat keine passenden Dateien (ZIP + .sha256)."}
    try: daten = _hole(u["zip"], True); soll = _hole(u["sha"], True).decode("ascii", "replace").split()[0].lower()
    except Exception as ex: return {"ok": False, "fehler": f"Download fehlgeschlagen ({ex})."}
    if hashlib.sha256(daten).hexdigest() != soll: return {"ok": False, "fehler": "Download beschädigt (Prüfsumme passt nicht) – nichts geändert."}
    z = zipfile.ZipFile(io.BytesIO(daten)); dateien = []
    for n in z.namelist():
        if n.endswith("/"): continue
        teile = n.replace("\\", "/").split("/")
        if teile[0] != "Diggles-United" or len(teile) < 2 or any(t in ("", ".", "..") for t in teile[1:]) or ":" in n:
            return {"ok": False, "fehler": f"Unerwarteter Pfad im Paket: {n} – nichts geändert."}
        rel = "/".join(teile[1:])
        if any(rel == b or rel.startswith(b) for b in UPD_BEHALTEN): continue
        dateien.append((n, rel))
    if not any(rel == "version.json" for _, rel in dateien): return {"ok": False, "fehler": "Paket ohne version.json – nichts geändert."}
    alt = os.path.join(WURZEL, "alt", "v" + re.sub(r"[^\w.-]", "_", paket_info()["version"]))
    for n, rel in dateien:   # erst sichern ...
        ziel = os.path.join(WURZEL, *rel.split("/"))
        if os.path.isfile(ziel):
            os.makedirs(os.path.dirname(os.path.join(alt, *rel.split("/"))), exist_ok=True)
            shutil.copy2(ziel, os.path.join(alt, *rel.split("/")))
    for n, rel in dateien:   # ... dann schreiben
        ziel = os.path.join(WURZEL, *rel.split("/"))
        os.makedirs(os.path.dirname(ziel), exist_ok=True)
        tmp = ziel + ".neu"; open(tmp, "wb").write(z.read(n)); os.replace(tmp, ziel)
        if rel.endswith(".sh"): os.chmod(ziel, 0o755)
    threading.Timer(1.0, neu_starten).start()
    return {"ok": True, "version": u["neueste"], "dateien": len(dateien), "sicherung": os.path.relpath(alt, WURZEL)}


def neu_starten():
    """Neuen Modmanager starten; der beendet diesen über /api/beenden (wie beim normalen Doppelstart)."""
    arg = [sys.executable, os.path.join(HIER, "dre_modmanager.py"), "--ohne-browser"] + [a for a in sys.argv[1:] if a != "--ohne-browser"]
    if os.name == "nt": subprocess.Popen(arg, cwd=HIER, creationflags=0x10)   # CREATE_NEW_CONSOLE: eigenes Fenster
    else: subprocess.Popen(arg, cwd=HIER, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def bericht_laden(sp, daten, parteien):
    """ZIP (Bytes) einlesen: Spielstand als save_Bericht-<Name>.sav ablegen, Pack/Prüfsumme und fehlende Mods melden."""
    import zipfile, io
    try: z = zipfile.ZipFile(io.BytesIO(daten))
    except zipfile.BadZipFile: raise ValueError("Die Datei ist kein Fehlerbericht (keine ZIP-Datei).")
    namen = z.namelist()
    if "info.json" not in namen: raise ValueError("Das ist kein Diggles-RE-Fehlerbericht.")
    info = json.loads(z.read("info.json").decode("utf-8"))
    erg = {"zeit": info.get("zeit", ""), "notiz": z.read("notiz.txt").decode("utf-8", "replace") if "notiz.txt" in namen else ""}
    sv = [n for n in namen if n.startswith("spielstand/") and n.lower().endswith(".sav")]
    if sv:
        alt = os.path.basename(sv[0]); kern = alt[5:-4] if alt.startswith("save_") else alt[:-4]
        neu = "save_Bericht-" + "".join(c for c in kern if c.isalnum() or c in "-_ ")[:40] + ".sav"
        open(os.path.join(sp, "data", "Gamesave", neu), "wb").write(z.read(sv[0]))
        if sv[0] + ".mp" in namen:   # 04.12.: Platzliste mitnehmen, damit die Lade-Lobby denselben Koop-/Platzstand bekommt
            open(os.path.join(sp, "data", "Gamesave", neu + ".mp"), "wb").write(z.read(sv[0] + ".mp"))
        erg["spielstand"] = neu[5:-4]
    if "dre_stand.json" in namen:
        st = json.loads(z.read("dre_stand.json").decode("utf-8"))
        erg["pack"] = st.get("pack", ""); erg["pruefsumme"] = st.get("pruefsumme", "")
        kat = {m["name"] for m in katalog()}
        erg["mods"] = st.get("mods", []); erg["fehlt"] = [m for m in erg["mods"] if m not in kat]
    if parteien and "diggles_re_parteien.txt" in namen:
        open(os.path.join(sp, "diggles_re_parteien.txt"), "wb").write(z.read("diggles_re_parteien.txt")); erg["parteien"] = True
    if "diggles_re_net.log" in namen:
        open(os.path.join(HIER, "fehlerberichte", "letzter_bericht_net.log"), "wb").write(z.read("diggles_re_net.log"))
    return erg


# Pack-Code: „DRE1:“ + Base64(zlib(JSON)) mit Mod-Liste (Reihenfolge), Einstellungen der Mods mit Einstellungen, Prüfsumme und auf
# Wunsch den Parteien. Enthält keine Spieldateien – der Empfänger braucht dieselben Mod-Ordner (Modmanager-Paket).
# 11.11. (Nutzer): Spiel-Einstellungen des Modmanagers, die mit „mit Einstellungen“ im Pack-Code reisen (PC-Wechsel, Mitspieler).
# Nicht dabei: Internet-Adressen (gehören zum jeweiligen PC/Netz) und der Spielordner.
SPIEL_EINST = {"koop": "Kampagne zu zweit", "autosave": "Autosave (min)", "cw_zeit": "Rundenzeit Geiselmodus (min)", "abstand": "Startabstand", "volle_sicht": "Volle Sicht", "turbo": "Turbo (Scrollen, höchstens ×)", "glaetten": "Glättung beim Gast", "hoehlen": "Mehr Zufallshöhlen",
               "marken": "Grab-Marken des Mitspielers", "seqkamera": "Host-Sequenzen mitschauen", "seqton": "Ton der Host-Sequenzen", "hoehlen_stufen": "Zufallshöhlen je Zone"}
# Plan 77 (Nutzer 12.11.): die alte Glättung (v1) machte es schlechter und war keine Option mehr. Plan 69 (Nutzer 14.11.): Glättung v2
# (Hülle ab nacht73c) wieder als Haken, Standard AN (ohne Datei = an; Datei diggles_re_glaetten.txt "0" = aus) – wirkt nur beim Gast.


def spiel_einst_lesen():
    s = stand_klein()
    return {k: s[k] for k in SPIEL_EINST}


# N7 (Nachtschicht 18./19.11., Hülle ab nacht79u): Zufallshöhlen-Stufe je Zone (Urwald, Metall/Schwefel, Kristall, Lava):
# 0 keine, 1 Original, 2 großzügig (Standard), 3 viel, 4 sehr viel. Datei alt "0"/"1" = Stufe 1/2 für alle.
# 20.11. (Nutzer, Hülle ab nacht80c): nur noch keine (0) / wenig (5) / Original (2, Standard; die „großzügig“-Regel ist bei allen Stufen an).
# Alte Werte 1/3/4 zeigt der Modmanager als „Original“ (die Hülle behandelt sie genauso).
HOEHLEN_ZONEN = ("urwald", "metall", "kristall", "lava")
def hoehlen_stufen_lesen(t):
    t = t.strip(); st = [2, 2, 2, 2]
    if "=" in t:
        for teil in t.split():
            if "=" not in teil: continue
            k, v = teil.split("=", 1)
            try: v = max(0, min(5, int(v)))
            except ValueError: continue
            if k == "alle": st = [v] * 4
            elif k in HOEHLEN_ZONEN: st[HOEHLEN_ZONEN.index(k)] = v
    elif t:
        try: w = int(t.split()[0])
        except ValueError: w = 1
        st = [1 if w == 0 else 2 if w == 1 else max(0, min(5, w))] * 4
    return st
def hoehlen_stufen_schreiben(sp, st):
    st = [max(0, min(5, int(x))) for x in (list(st) + [2, 2, 2, 2])[:4]]
    open(os.path.join(sp, "diggles_re_hoehlen.txt"), "w").write(" ".join(f"{z}={v}" for z, v in zip(HOEHLEN_ZONEN, st)) + "\n")


def stand_klein():
    """nur die Schalter-Dateien (ohne Mod-Katalog) – wie stand()"""
    sp = einstellungen()["spielordner"]
    def lies(n, f, std):
        try: return f(open(os.path.join(sp, n)).read())
        except Exception: return std
    return {"koop": lies("diggles_re_koop.txt", lambda t: t.strip() == "1", False),
            "autosave": lies("diggles_re_autosave.txt", lambda t: int(t.split()[0]), 0),
            "cw_zeit": lies("diggles_re_cw_zeit.txt", lambda t: int(t.split()[0]), 60),
            "abstand": lies("diggles_re_karte.txt", lambda t: t.split()[0], "1.0"),
            "volle_sicht": lies("diggles_re_volle_sicht.txt", lambda t: t.strip() == "1", False),
            "glaetten": lies("diggles_re_glaetten.txt", lambda t: t.strip() != "0", True),
            "hoehlen": lies("diggles_re_hoehlen.txt", lambda t: t.strip() != "0", True),
            "hoehlen_stufen": lies("diggles_re_hoehlen.txt", hoehlen_stufen_lesen, [2, 2, 2, 2]),
            # 18.11. (Hülle nacht79f/mp_koop v16): Grab-Vorschau 0 aus/1 blau/2 wie eigene; Sequenzen beim Gast (Schalter = Datei vorhanden -> aus)
            "marken": lies("diggles_re_mitspieler_marken.txt", lambda t: max(0, min(2, int(t.split()[0]))), 1),
            "seqkamera": not os.path.exists(os.path.join(sp, "diggles_re_ohne_seqkamera")),
            "seqton": not os.path.exists(os.path.join(sp, "diggles_re_ohne_seqton")),
            "turbo": lies("diggles_re_turbo.txt", lambda t: [int(x) for x in t.split()[:2]], [0, 4])}


def lokal_dateien():
    """09.12. (Nutzer, Freizeit-Symbole): Schalter-Dateien der Einfach-Art „lokal“ (einfach.json, Feld schalter_datei). Nur diese Namen darf die
    Seite schreiben. Die Datei ist kein Teil des Packs -> Prüfsumme gleich, keine Go-Sperre; jeder PC entscheidet für sich."""
    try: cfg = json.load(open(EINFACH_DATEI, encoding="utf-8"))
    except Exception: return []
    return [e["schalter_datei"] for e in (cfg.get("mods") or {}).values()
            if isinstance(e, dict) and e.get("art") == "lokal" and re.match(r"^diggles_re_[a-z0-9_]+\.txt$", e.get("schalter_datei", ""))]


def lokal_schalter_lesen(sp):
    out = {}
    for n in lokal_dateien():
        try: out[n] = open(os.path.join(sp, n)).read().strip() == "1"
        except Exception: out[n] = False
    return out


def schalter_datei(sp, name, da):
    """Aus-Schalter als Datei im Spielordner: da=True legt sie an, sonst wird sie entfernt"""
    p = os.path.join(sp, name)
    if da: open(p, "w").write("1\n")
    elif os.path.exists(p): os.remove(p)


def spiel_einst_schreiben(sp, w):
    """dieselben Prüfungen wie die einzelnen Schalter (/api/koop, /api/autosave, /api/abstand, /api/volle_sicht, /api/turbo)"""
    if "koop" in w: open(os.path.join(sp, "diggles_re_koop.txt"), "w").write("1\n" if w["koop"] else "0\n")
    if "autosave" in w: open(os.path.join(sp, "diggles_re_autosave.txt"), "w").write(f"{max(0, min(10, int(w['autosave'])))}\n")
    if "cw_zeit" in w: open(os.path.join(sp, "diggles_re_cw_zeit.txt"), "w").write(f"{max(0, min(600, int(w['cw_zeit'])))}\n")
    if "abstand" in w: open(os.path.join(sp, "diggles_re_karte.txt"), "w").write({"0.5": "0.5", "0.75": "0.75", "1.0": "1.0"}.get(str(w["abstand"]), "1.0") + "\n")
    if "volle_sicht" in w: open(os.path.join(sp, "diggles_re_volle_sicht.txt"), "w").write("1\n" if w["volle_sicht"] else "0\n")
    if "glaetten" in w: open(os.path.join(sp, "diggles_re_glaetten.txt"), "w").write("1\n" if w["glaetten"] else "0\n")
    if "hoehlen_stufen" in w and isinstance(w["hoehlen_stufen"], list): hoehlen_stufen_schreiben(sp, w["hoehlen_stufen"])
    elif "hoehlen" in w: open(os.path.join(sp, "diggles_re_hoehlen.txt"), "w").write("1\n" if w["hoehlen"] else "0\n")
    if "marken" in w: open(os.path.join(sp, "diggles_re_mitspieler_marken.txt"), "w").write(f"{max(0, min(2, int(w['marken'])))}\n")
    if "seqkamera" in w: schalter_datei(sp, "diggles_re_ohne_seqkamera", not w["seqkamera"])
    if "seqton" in w: schalter_datei(sp, "diggles_re_ohne_seqton", not w["seqton"])
    if "turbo" in w and isinstance(w["turbo"], list) and len(w["turbo"]) >= 2:
        open(os.path.join(sp, "diggles_re_turbo.txt"), "w").write(f"{1 if w['turbo'][0] else 0} {max(1, min(16, int(w['turbo'][1])))}\n")


def pack_code_bauen(sp, mods, name, mit_parteien):
    import base64, zlib
    kat = {m["id"]: m for m in katalog()}
    d = {"v": 1, "name": name, "mods": list(mods),
         "einst": {i: kat[i]["einstellungen"] for i in mods if i in kat and kat[i].get("einstellungen")}}
    # 24.11. (V112-Panne): Neue Fassung als neuer Ordner (…_vXYY) existiert beim Bauen des Codes oft noch nicht -> ihre Einstellungen fehlten,
    # pack_einrichten nahm die Standardwerte (DreMonster_v151 mit 100 % statt 150 %). Jetzt: Einstellungen der neuesten vorhandenen
    # Vorgaenger-Fassung desselben Mods (gleicher Grundname, ohne oder mit kleinerer _vXYY-Endung) uebernehmen.
    import re as _re
    def _grund(i):
        b = os.path.basename(i.rstrip("/")); m = _re.match(r"^(.*)_v(\d)(\d\d)$", b)
        return (m.group(1), int(m.group(2)) * 100 + int(m.group(3))) if m else (b, -1)
    for i in mods:
        if i in d["einst"]: continue
        g, v = _grund(i)
        if v < 0: continue
        best = None
        for k, e in kat.items():
            if not e.get("einstellungen"): continue
            gk, vk = _grund(k)
            if gk == g and vk < v and (best is None or vk > best[0]): best = (vk, k)
        if best: d["einst"][i] = kat[best[1]]["einstellungen"]
    erzeugte_dateien(sp)
    try: d["summe"] = dre_pack.pruefen(sp, mods_laden(mods))[1]
    except Exception: pass
    if mit_parteien: d["parteien"] = parteien_lesen(sp); d["spiel"] = spiel_einst_lesen()
    return "DRE1:" + base64.b64encode(zlib.compress(json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), 9)).decode()


def pack_code_lesen(code):
    import base64, zlib
    code = "".join(str(code).split())
    if not code.startswith("DRE1:"): raise ValueError("Das ist kein Pack-Code (er beginnt mit DRE1:).")
    try: c = json.loads(zlib.decompress(base64.b64decode(code[5:])).decode("utf-8"))
    except Exception: raise ValueError("Pack-Code unvollständig oder beschädigt – bitte ganz kopieren.")
    kat = {m["id"]: m for m in katalog()}
    def _alt(i): d, b = os.path.split(i); return (d + "/" if d else "") + dre_pack.ALT_ORDNER + "/" + b
    c["mods"] = [_alt(i) if i not in kat and _alt(i) in kat else i for i in c.get("mods", [])]   # 20.11. (Punkt 8): verschobene Fassungen
    fehlt = [i for i in c.get("mods", []) if i not in kat and not dre_pack.sprachmod(i)]   # 20.11.: BugFixText_* je Sprache optional
    anders = [i for i, w in c.get("einst", {}).items() if i in kat and kat[i].get("einstellungen") != w]
    return c, fehlt, anders


# KI-Protokoll (Inspektor): Gebäude je Besitzer (Befehlskanal) + Zustand/Protokoll jeder KI (mp_ki_nahrung ab v11, "#alle" =
# in jedem Interpreter; nur die KI-Interpreter haben ::iMyOwner). Nur lesend.
BAUTEN_TCL = r"""set r {}
foreach o {0 1 2 3 4 5 6 7} {
 set l [obj_query 0 -owner $o -type {production store energy protection elevator} -limit 500]
 if {$l == 0} { continue }
 set auf {}; set kiste {}; set bau {}
 foreach x $l { set k [get_objclass $x]; if {[get_boxed $x]} { lappend kiste $k } elseif {![catch {get_buildupstate $x} b] && !$b} { lappend bau $k } else { lappend auf $k } }
 lappend r "A\t$o\t[join $auf ,]\t[join $kiste ,]\t[join $bau ,]"
}
join $r "\n"
"""
KI_TCL = r"""if {![info exists ::iMyOwner] || $::iMyOwner == 0 || ![info exists ::iTickCounter]} { set r - } else {
 set o $::iMyOwner
 set r "K\t$o\t$::iTickCounter\t[expr {[info exists ::dre_prot] ? 1 : 0}]"
 set offen 0; set n 0; set p0 {}
 if {[info exists ::aDigField]} { foreach e $::aDigField { incr n; set p [lindex $e 0]; if {$p0 == {}} { set p0 "[expr {int([lindex $p 0])}],[expr {int([lindex $p 1])}]" }; if {[get_hmap [lindex $p 0] [lindex $p 1]] > [lindex $e 2]} { incr offen } } }
 append r "\nG\t$o\t$offen\t$n\t$p0"
 set fl {}; if {[info exists ::failedbuilduptasks]} { foreach f $::failedbuilduptasks { set k ?; catch { set k [get_objclass [lindex $f 0]] }; lappend fl "$k [lindex $f 1]" } }
 append r "\nF\t$o\t[join $fl ,]"
 if {[info exists ::dre_prot]} { foreach e [lrange $::dre_prot end-79 end] { append r "\nP\t$o\t[lindex $e 0]\t[lindex $e 1]\t[lindex $e 2]" } }
}
set r"""


def ki_lesen(sp):
    import re
    ok, t = spiel_befehl(sp, BAUTEN_TCL)
    if not ok: return {"ok": False, "fehler": t[:300]}
    teile = lambda x: [i for i in x.split(",") if i]
    bauten = {}
    for z in t.split("\n"):
        f = z.split("\t")
        if f[0] == "A" and len(f) >= 5: bauten[f[1]] = {"auf": teile(f[2]), "kiste": teile(f[3]), "im_bau": teile(f[4])}
    ok, t = spiel_befehl(sp, "#alle\n" + KI_TCL, warte=15.0, ganz=True)
    ki = {}
    for z in t.split("\n") if ok else []:
        f = re.sub(r"^interp=\S+ code=0 ", "", z).split("\t")
        if len(f) < 3 or f[0] not in ("K", "G", "F", "P") or not f[1].isdigit(): continue
        e = ki.setdefault(f[1], {"takt": 0, "protokoll": False, "feld": None, "wartet": [], "ereignisse": []})
        try:
            if f[0] == "K": e["takt"] = int(f[2]); e["protokoll"] = f[3] == "1"
            elif f[0] == "G": e["feld"] = {"offen": int(f[2]), "zellen": int(f[3]), "bei": f[4] if len(f) > 4 else ""}
            elif f[0] == "F": e["wartet"] = teile(f[2])
            elif f[0] == "P" and len(f) >= 5: e["ereignisse"].append({"t": int(f[2]), "art": f[3], "text": f[4]})
        except ValueError: pass
    return {"ok": True, "bauten": bauten, "ki": ki}


# Testhilfe (nur Einzelspieler-Test!): Wert aller Zwerge eines Besitzers absenken, um Mindestwerte zu prüfen
TEST_ATTR = {"nahrung": "atr_Nutrition", "wach": "atr_Alertness", "laune": "atr_Mood"}
def zwerg_test(sp, besitzer, was, wert):
    a = TEST_ATTR.get(was)
    if a is None: return {"ok": False, "fehler": "unbekannt"}
    b = max(0, min(7, int(besitzer))); w = max(0.0, min(1.0, float(wert)))
    ok, t = spiel_befehl(sp, f"set n 0; set l [obj_query 0 -class Zwerg -owner {b} -limit 300]; if {{$l != 0}} {{ foreach z $l {{ set_attrib $z {a} {w}; incr n }} }}; set n")
    return {"ok": ok, "anzahl": t}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def antwort(self, obj, code=200, typ="application/json"):
        b = obj.encode("utf-8") if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code); self.send_header("Content-Type", typ + "; charset=utf-8")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        if self.path == "/" or self.path.startswith("/?"):   # A7: Sprache aus ?l= bzw. einstellungen.json, Tabelle gleich in die Seite
            l = self.path.split("l=", 1)[1][:2] if "l=" in self.path else einstellungen().get("sprache", "")
            seite = SEITE.replace("@@MM_VERSION@@", MM_VERSION)
            if l in ("de", "en", "pl"):
                tx = {}
                if l != "de":
                    tx = sprachtabelle(l)
                seite = seite.replace("let SPR='',TX={};", "let SPR=" + json.dumps(l) + ",TX=" + json.dumps(tx, ensure_ascii=False).replace("</", "<\\/") + ";", 1)
            return self.antwort(seite, typ="text/html")
        if self.path == "/api/stand": return self.antwort(stand())
        if self.path == "/inspektor": return self.antwort(INSPEKTOR, typ="text/html")
        if self.path == "/api/zwerge": return self.antwort(zwerge_lesen(einstellungen()["spielordner"]))
        if self.path == "/api/ki": return self.antwort(ki_lesen(einstellungen()["spielordner"]))
        if self.path == "/api/netz": return self.antwort(netz_info())   # A6 (08.12.)
        if self.path.startswith("/api/texte?l="):   # A7 (08.12.): Texttabelle de -> en/pl (modmanager/sprache/<l>.json)
            l = self.path.split("=", 1)[1]
            if l not in ("en", "pl"): return self.antwort({})
            return self.antwort(sprachtabelle(l))
        self.antwort({"fehler": "unbekannt"}, 404)

    def do_POST(self):
        if self.headers.get("Origin") not in (None, f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"):
            return self.antwort({"fehler": "fremde Seite"}, 403)
        n = int(self.headers.get("Content-Length", 0)); d = json.loads(self.rfile.read(n) or b"{}")
        e = einstellungen(); sp = e["spielordner"]
        try:
            if self.path == "/api/beenden":        # ein neu gestarteter Modmanager beendet so die ältere laufende Fassung
                self.antwort({"ok": True}); threading.Thread(target=self.server.shutdown, daemon=True).start(); return
            if self.path == "/api/sprache":   # A7 (08.12.): gewählte Sprache merken (de/en/pl)
                if d.get("sprache") in ("de", "en", "pl"): e["sprache"] = d["sprache"]; speichere_einstellungen(e)
                return self.antwort({"ok": True})
            if self.path == "/api/einstellungen":
                e["spielordner"] = d.get("spielordner", sp); speichere_einstellungen(e); return self.antwort(stand())
            if self.path == "/api/originalzustand":   # N15 (08.12.): alle Mods + Hülle raus, Spielstände bleiben (Spiel vorher beenden)
                return self.antwort({"ok": True, **originalzustand(sp), **stand()})
            if self.path == "/api/standard_wiederherstellen":   # N14 (08.12.): Mod-Einstellungen + Parteien auf die Vorgaben, danach „Anwenden“
                g, f = standard_wiederherstellen(e, sp)
                return self.antwort({"ok": not f, "geaendert": g, "fehler": f, **stand()})
            if self.path == "/api/spielername":    # N5 (08.12.): Name in der Lobby statt „Spieler“ (Hülle prüft/kürzt selbst; wirkt nach Neustart)
                n = re.sub(r"[^A-Za-z0-9ÄÖÜäöüß ._-]", "", str(d.get("name", "")))[:20].strip()
                pfn = os.path.join(sp, "diggles_re_spielername.txt")
                if n: open(pfn, "w", encoding="utf-8").write(n + "\n")
                elif os.path.exists(pfn): os.remove(pfn)
                return self.antwort(stand())
            if self.path == "/api/cw_zeit":        # 09.12. (Mod cw_rundenzeit): Rundenzeit Geiselmodus in Minuten (0 = aus), gilt beim Host
                spiel_einst_schreiben(sp, {"cw_zeit": d.get("minuten", 60)}); return self.antwort(stand())
            if self.path == "/api/autosave":       # Hülle ab nacht28 liest die Minuten alle 30 s (nur Host im Netzspiel)
                m = max(0, min(10, int(d.get("minuten", 0))))
                open(os.path.join(sp, "diggles_re_autosave.txt"), "w").write(f"{m}\n"); return self.antwort(stand())
            if self.path == "/api/abstand":        # Mod mp_karten liest den Faktor beim Erzeugen einer Zufallskarte (Host)
                f = {"0.5": "0.5", "0.75": "0.75", "1.0": "1.0"}.get(str(d.get("faktor")), "1.0")
                open(os.path.join(sp, "diggles_re_karte.txt"), "w").write(f + "\n"); return self.antwort(stand())
            if self.path == "/api/parteien":       # KI-Stil/Haltung (std_ai, Mod mp_ki_nahrung) + Startbedingungen (mp_karten), Host
                parteien_schreiben(sp, d.get("parteien", {})); return self.antwort(stand())
            if self.path == "/api/turbo":          # Hülle ab nacht43 liest die Datei alle 2 s: Scrollen im Turbo, höchstes Tempo
                sc = 1 if d.get("scrollen") else 0; mx = max(1, min(16, int(d.get("max", 4))))
                open(os.path.join(sp, "diggles_re_turbo.txt"), "w").write(f"{sc} {mx}\n"); return self.antwort(stand())
            if self.path == "/api/marken":         # 18.11. (Hülle nacht79f): Grab-Vorschau des Mitspielers 0 aus, 1 blau, 2 wie eigene
                spiel_einst_schreiben(sp, {"marken": d.get("wert", 1)}); return self.antwort(stand())
            if self.path == "/api/lokal":          # 09.12.: lokaler Anzeige-Schalter (Einfach-Art „lokal“), nur Namen aus einfach.json
                n = str(d.get("datei", ""))
                if n not in lokal_dateien(): return self.antwort({"fehler": "unbekannter Schalter"}, 400)
                open(os.path.join(sp, n), "w").write("1\n" if d.get("an") else "0\n"); return self.antwort(stand())
            if self.path == "/api/seqkamera":      # 18.11. (mp_koop v16): Host-Sequenzen beim Gast mitschauen (Kamera, Balken, Untertitel)
                spiel_einst_schreiben(sp, {"seqkamera": bool(d.get("an"))}); return self.antwort(stand())
            if self.path == "/api/seqton":         # 18.11. (mp_koop v16d/e): Sprache/Musik/Geräusche der Host-Sequenzen beim Gast
                spiel_einst_schreiben(sp, {"seqton": bool(d.get("an"))}); return self.antwort(stand())
            if self.path == "/api/hoehlen_stufen":  # N7 (Hülle nacht79u): Stufe je Zone
                hoehlen_stufen_schreiben(sp, d.get("stufen", [2, 2, 2, 2])); return self.antwort(stand())
            if self.path == "/api/hoehlen":        # 18.11. (Hülle nacht79c): großzügige Höhlen-Erzeugung beim Host (Standard an)
                open(os.path.join(sp, "diggles_re_hoehlen.txt"), "w").write("1\n" if d.get("an") else "0\n"); return self.antwort(stand())
            if self.path == "/api/glaetten":       # Plan 69: Glättung v2 beim Gast (Hülle ab nacht75 liest die Datei alle 3 s, Standard an)
                open(os.path.join(sp, "diggles_re_glaetten.txt"), "w").write("1\n" if d.get("an") else "0\n"); return self.antwort(stand())
            if self.path == "/api/volle_sicht":    # Hülle ab nacht29 liest die Datei alle 2 s (auch im laufenden Spiel)
                open(os.path.join(sp, "diggles_re_volle_sicht.txt"), "w").write("1\n" if d.get("an") else "0\n"); return self.antwort(stand())
            if self.path == "/api/zwerg_test":       # Testhilfe Inspektor (verändert das Spiel – nur Einzelspieler)
                return self.antwort(zwerg_test(sp, d.get("besitzer", 0), d.get("was", ""), d.get("wert", 0.05)))
            if self.path == "/api/zwerg_zeigen":     # Kamera dieses PCs zum Zwerg (wie der Klick auf eine Tickermeldung)
                z = int(d["id"])
                ok, t = spiel_befehl(sp, f"if {{[obj_valid {z}]}} {{ set_view [get_posx {z}] [expr {{[get_posy {z}] - 1}}] 0 -0.35 0; set a ok }}")
                return self.antwort({"ok": ok, "erg": t})
            if self.path == "/api/koop":            # Hülle ab nacht50 + Mod mp_koop: Kampagne zu zweit (Host UND Mitspieler einschalten)
                open(os.path.join(sp, "diggles_re_koop.txt"), "w").write("1\n" if d.get("an") else "0\n")
                return self.antwort(stand())
            if self.path == "/api/hosts":           # Hülle liest diggles_re_hosts.txt beim Spielstart (Spielsuche; ab nacht48 auch Internet)
                zeilen = []
                for z in str(d.get("text", "")).replace("\r", "").split("\n")[:20]:
                    z = z.strip()[:120]
                    if z and all(c.isalnum() or c in ".-=:#_ " for c in z): zeilen.append(z)
                open(os.path.join(sp, "diggles_re_hosts.txt"), "w", encoding="utf-8").write("\n".join(zeilen) + ("\n" if zeilen else ""))
                return self.antwort({**stand(), "ok": True})
            if self.path == "/api/verbindung":     # A6 (08.12.): TCP 12345 zu jedem eingetragenen Mitspieler, Ursache in Klartext
                return self.antwort({"ok": True, "erg": verbindung_pruefen([str(x) for x in d.get("ziele", [])])})
            if self.path == "/api/beitreten":       # 04.12. (Hülle ab nacht98f): "#menue beitreten [IP|Name]" - Gast tritt ohne Menü-Klicks bei
                ziel = str(d.get("ziel", "")).strip()[:120]
                if ziel and not all(c.isalnum() or c in ".-:_" for c in ziel): return self.antwort({"ok": False, "erg": "Adresse enthält ungültige Zeichen"})
                ok, t = spiel_befehl(sp, ("#menue beitreten " + ziel).strip(), warte=10.0)
                st = ""
                import time as _bt_zeit   # do_POST importiert time weiter unten lokal -> eigener Name
                for _ in range(8):
                    _bt_zeit.sleep(1)
                    try: st = open(os.path.join(sp, "diggles_re_beitreten.txt"), encoding="utf-8", errors="replace").read().strip()
                    except OSError: st = ""
                    if any(w in st for w in ("BEREIT", "FEHLER", "LOBBY")): break
                return self.antwort({"ok": ok, "erg": t, "stand": st})
            if self.path == "/api/ordner":          # Nutzer 11.11.: Spielstände-/Karten-Ordner im Dateimanager öffnen
                return self.antwort(ordner_oeffnen(d.get("was", "")))
            if self.path == "/api/karteneditor":   # Karteneditor (eigener Prozess, Port 8766) bei Bedarf starten
                import socket, subprocess
                try: socket.create_connection(("127.0.0.1", 8766), timeout=0.5).close(); laeuft = True
                except OSError: laeuft = False
                if not laeuft:
                    ke = os.path.join(HIER, "..", "karteneditor", "dre_karteneditor.py")
                    subprocess.Popen([sys.executable, ke, "--spiel", sp, "--ohne-browser"], cwd=os.path.dirname(ke))
                    import time; time.sleep(1.5)
                return self.antwort({"ok": True, "url": "http://127.0.0.1:8766/"})
            if self.path == "/api/pruefen":
                erzeugte_dateien(sp); erg, pz = dre_pack.pruefen(sp, mods_laden(d["mods"]))
                return self.antwort({"ok": True, "pruefsumme": pz, "dateien": [{"datei": f, "passt": ok} for f, ok in erg],
                                     "warnungen": list(dre_pack.WARNUNGEN)})   # 01.12. (MM)
            if self.path == "/api/anwenden":
                erzeugte_dateien(sp); log, pz = dre_pack.anwenden(sp, mods_laden(d["mods"]), d.get("packname", "eigene Auswahl"))
                try: parteien_schreiben(sp, parteien_lesen(sp))   # Gehirn-Grenze des neuen Packs mitschreiben
                except Exception: pass
                return self.antwort({"ok": True, "pruefsumme": pz, "log": [{"was": w, "datei": f} for w, f in log]})
            if self.path == "/api/laufzeitstufe":   # F4 Schritt 2 (27.11.): Stufe zur Laufzeit (ohne neues Pack), Datei diggles_re_stufe.txt
                st = d.get("stufe", "")
                if st not in ("", "standard", "schwer", "brutal"): return self.antwort({"ok": False, "fehler": "unbekannte Stufe"})   # 06.12.: Schwer wieder da (fest)
                dt = os.path.join(sp, "diggles_re_stufe.txt")
                if st: open(dt, "w").write(st + "\n")
                elif os.path.exists(dt): os.remove(dt)
                return self.antwort(stand())
            if self.path == "/api/schwierigkeit":   # F4 (27.11.): Stufe einstellen, speichern oder nur anzeigen
                st = d.get("stufe", "")
                if st not in ("standard", "schwer", "brutal") and d.get("aktion") != "laden": return self.antwort({"ok": False, "fehler": "unbekannte Stufe"})   # 06.12.: + Schwer
                if d.get("aktion") == "laden": return self.antwort({"ok": True, "stufen": sw_laden(sp)})
                if d.get("aktion") == "speichern":   # M3: Standard/Brutal sind fest
                    return self.antwort({"ok": False, "fehler": "Standard, Schwer und Brutal sind feste Stufen. Custom = die Werte hier im Modmanager (in der Lobby „Custom“ wählen)."})
                if False:
                    stufen = sw_speichern(sp, st); f = sw_tabelle_neu(e, sp)
                    return self.antwort({"ok": True, "stufen": stufen, "hinweis": ("Laufzeit-Tabelle nicht erneuert: " + f) if f else "Laufzeit-Tabelle neu erzeugt - zum Übernehmen „Anwenden“ (neue Prüfsumme, auch beim Mitspieler)."})
                f = sw_anwenden(e, sp, st)
                if f: return self.antwort({"ok": False, "fehler": "; ".join(f)})
                return self.antwort({"ok": True, **stand()})
            if self.path == "/api/mod_einstellung":  # Community-Mod mit neuen Einstellungen neu umwandeln (dre_import.py)
                mk = next((m for m in katalog() if m.get("id") == d.get("id")), None)   # G2 (01.12.): Waffenkammer-Grenze auch serverseitig
                if mk and mk.get("dre_tabelle") == "waffenkammer":
                    neu_an = [z["K"] for z in mk.get("dre_zeilen", []) if not z.get("original_herstellbar") and d["werte"].get("AN_" + z["K"])]
                    if len(neu_an) > int(mk.get("dre_max_neu") or 25):
                        return self.antwort({"ok": False, "fehler": f"Waffenkammer: {len(neu_an)} zusätzliche Gegenstände – höchstens {mk.get('dre_max_neu') or 25} möglich (512 Spielstand-Werte je Objekt, 459 belegt)."})
                f = mod_umwandeln(e, sp, d["id"], d["werte"])
                if f: return self.antwort({"ok": False, "fehler": f})
                return self.antwort({"ok": True, **stand()})
            if self.path == "/api/bericht_packen":    # Fehlerbericht als ZIP (Spielstand, Pack, Parteien, Log ohne IP-Adressen, Notiz)
                ziel, save = bericht_packen(sp, d.get("notiz", ""), d.get("spielstand") or None)
                return self.antwort({"ok": True, "datei": ziel, "spielstand": save or ""})
            if self.path == "/api/update":          # B10 (09.12.): {"aktion": "pruefen"|"ausfuehren", "erlaubt": true beim ersten Mal}
                e = einstellungen()
                if not e.get("update_erlaubt"):
                    if not d.get("erlaubt"): return self.antwort({"ok": True, "frage": True})
                    e["update_erlaubt"] = True; speichere_einstellungen(e)
                return self.antwort(update_ausfuehren() if d.get("aktion") == "ausfuehren" else update_pruefen())
            if self.path == "/api/bericht_senden":    # B9 (09.12.): gepackten Bericht per Discord-Webhook schicken (nur auf Knopfdruck)
                bericht_senden(sp, d.get("datei", ""))
                return self.antwort({"ok": True})
            if self.path == "/api/bericht_laden":     # Fehlerbericht eines Mitspielers einlesen (Spielstand → Lade-Menü „Bericht-…“)
                import base64
                os.makedirs(os.path.join(HIER, "fehlerberichte"), exist_ok=True)
                return self.antwort({"ok": True, **bericht_laden(sp, base64.b64decode(d.get("daten", "")), bool(d.get("parteien")))})
            if self.path == "/api/ladelobby":       # Plan 48: Mehrspieler-Spielstand für die nächste Host-Partie vormerken / aufheben
                f = str(d.get("datei", "")); ziel = os.path.join(sp, "diggles_re_ladelobby.txt")
                if d.get("setzen"):
                    if not f or "/" in f or "\\" in f or not os.path.exists(os.path.join(sp, "data", "Gamesave", f)):
                        return self.antwort({"ok": False, "fehler": "Spielstand nicht gefunden"})
                    open(ziel, "w", encoding="latin-1").write("data\\Gamesave\\" + f + "\n")
                elif d.get("aufheben") and os.path.exists(ziel): os.remove(ziel)
                return self.antwort(ladelobby_stand(sp))
            if self.path == "/api/spielstaende":
                return self.antwort({"ok": True, "liste": spielstaende(sp)})
            if self.path == "/api/pack_code":         # Pack als kopierbaren Text (Mod-Liste, Einstellungen, auf Wunsch Parteien)
                return self.antwort({"ok": True, "code": pack_code_bauen(sp, d.get("mods", []), d.get("name", ""), bool(d.get("parteien")))})
            if self.path == "/api/pack_code_lesen":   # nur anzeigen, was der Code enthält (ändert nichts)
                c, fehlt, anders = pack_code_lesen(d.get("code", ""))
                kat = {m["id"]: m for m in katalog()}
                diff = []
                for i in anders:
                    alt = kat[i].get("einstellungen") or {}; neu = c["einst"][i]
                    diff.append({"mod": kat[i]["name"], "werte": [{"id": k, "jetzt": alt.get(k), "code": neu.get(k)} for k in sorted(set(alt) | set(neu)) if alt.get(k) != neu.get(k)]})
                jetzt = spiel_einst_lesen()
                sdiff = [{"name": SPIEL_EINST[k], "jetzt": jetzt[k], "code": v} for k, v in (c.get("spiel") or {}).items() if k in SPIEL_EINST and jetzt[k] != v]
                return self.antwort({"ok": True, "name": c.get("name", ""), "mods": c["mods"], "fehlt": fehlt, "anders": anders, "diff": diff,
                                     "summe": c.get("summe", ""), "parteien": "parteien" in c, "spiel": "spiel" in c, "spiel_diff": sdiff,
                                     "parteien_anders": "parteien" in c and c["parteien"] != parteien_lesen(sp)})
            if self.path == "/api/pack_code_uebernehmen":  # Einstellungen umwandeln, Pack speichern, auf Wunsch Parteien schreiben
                c, fehlt, anders = pack_code_lesen(d.get("code", ""))
                if fehlt: return self.antwort({"ok": False, "fehler": "Diese Mods fehlen hier: " + ", ".join(fehlt)})
                for i in anders:
                    f = mod_umwandeln(e, sp, i, c["einst"][i])
                    if f: return self.antwort({"ok": False, "fehler": i + ": " + f})
                name = c.get("name") or "Pack aus Code"
                datei = "".join(ch for ch in name if ch.isalnum() or ch in "-_ ").strip().replace(" ", "_").lower() or "pack"
                ziel = os.path.join(pfad(e["packordner"]), datei + ".json")
                try: gleich = json.load(open(ziel, encoding="utf-8")).get("mods") == c["mods"]
                except Exception: gleich = None
                if gleich is False:                            # anderer Pack gleichen Namens: nicht überschreiben
                    name += " (Code)"; ziel = os.path.join(pfad(e["packordner"]), datei + "_code.json")
                if not gleich:
                    json.dump({"name": name, "version": "1", "beschreibung": "aus Pack-Code", "mods": c["mods"]},
                              open(ziel, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                if d.get("parteien") and "parteien" in c: parteien_schreiben(sp, c["parteien"])
                if d.get("parteien") and isinstance(c.get("spiel"), dict): spiel_einst_schreiben(sp, c["spiel"])
                return self.antwort({"ok": True, "name": name, "mods": c["mods"], "umgewandelt": anders, "summe": c.get("summe", ""), **stand()})
            if self.path == "/api/empfohlen":       # 04.12. (Einfach-Ansicht): Voreinstellung „Empfohlen“ (voreinstellungen.json)
                aus, umg = empfohlen_anwenden(e, sp)
                return self.antwort({"ok": True, "aus": aus, "umgewandelt": umg, **stand()})
            if self.path == "/api/pack_speichern":
                name = "".join(c for c in d["name"] if c.isalnum() or c in "-_ ").strip() or "pack"
                datei = name.replace(" ", "_").lower() + ".json"
                json.dump({"name": d["name"], "version": d.get("version", "1"), "beschreibung": d.get("beschreibung", ""),
                           "mods": d["mods"]}, open(os.path.join(pfad(e["packordner"]), datei), "w", encoding="utf-8"),
                          ensure_ascii=False, indent=1)
                return self.antwort({"ok": True, "datei": datei, **stand()})
        except (ValueError, OSError, KeyError, __import__("zipfile").BadZipFile) as ex:
            return self.antwort({"ok": False, "fehler": str(ex)})
        self.antwort({"fehler": "unbekannt"}, 404)


INSPEKTOR = r"""<!doctype html><html lang="de"><head><meta charset="utf-8"><title>Zwerg-Inspektor</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>
:root{--bg:#16181d;--feld:#20232a;--rand:#2e323b;--text:#e4e6ea;--grau:#8b919c;--akzent:#d9a441;--gut:#5fb878;--warn:#d9a441;--schlecht:#d9655b}
body{margin:0;background:var(--bg);color:var(--text);font:14px/1.4 system-ui,sans-serif}
header{display:flex;gap:12px;align-items:center;padding:10px 16px;border-bottom:1px solid var(--rand);flex-wrap:wrap}
h1{font-size:18px;margin:0;color:var(--akzent)}button,select{background:var(--feld);color:var(--text);border:1px solid var(--rand);border-radius:6px;padding:4px 10px;cursor:pointer}
main{padding:12px 16px}table{border-collapse:collapse;width:100%;font-size:13px}th,td{padding:3px 6px;border-bottom:1px solid var(--rand);text-align:left;vertical-align:top}
th{color:var(--grau);font-weight:600;position:sticky;top:0;background:var(--bg)}h2{font-size:15px;margin:18px 0 6px}
.klein{color:var(--grau);font-size:12px}.schlecht{color:var(--schlecht)}.mittel{color:var(--warn)}.gut{color:var(--gut)}.inv{max-width:330px}
.wrap{overflow-x:auto}
</style></head><body><header><h1>Zwerg-Inspektor</h1>
<label class="klein" title="Nur die Zwerge dieses Besitzers (Lobby-Platz − 1) zeigen">Volk <select id="vf" onchange="zeichne()"><option value="">alle</option></select></label>
<label class="klein" title="Zwerg-Tabelle alle 3 Sekunden neu aus dem Spiel lesen"><input type="checkbox" id="auto" checked> alle 3 s neu</label><button onclick="lade()" title="Jetzt neu aus dem Spiel lesen">Neu laden</button>
<span id="uhr" style="font-weight:600;color:var(--akzent)"></span><span id="st" class="klein"></span></header><main>
<p class="klein">So benutzt: Dieses Fenster neben dem Spiel offen lassen (zweiter Bildschirm, oder kurz mit Alt+Tab wechseln) – es liest alle 3 s die Werte ALLER Zwerge aller Völker aus dem laufenden Spiel. Im Spiel selbst muss man nichts anklicken. „Kamera“ springt im Spiel zum Zwerg (nur Ansicht dieses PCs).</p>
<details><summary class="klein" style="cursor:pointer">Legende (Spalten)</summary><div class="klein" style="margin:6px 0 10px;columns:2;max-width:900px">
<b>Pos</b> Kartenposition x/y (wie die Spieluhr „Bildmitte“)<br><b>Zustand</b> aktuelle Tätigkeit (work_* = Arbeit, sparetime_* = Freizeit, prodfill = Material holen, idle = untätig)<br>
<b>LP</b> Lebenspunkte · <b>Nahr.</b> Nahrung/Sättigung · <b>Wach</b> Wachheit (Gegenteil von Müdigkeit) · <b>Laune</b> Stimmung – alle 0–1 (1 = 100 %), rot unter 0,25, gelb unter 0,45<br>
<b>Gehirn</b> Gehirngröße (1 = 100) = wie viel Erfahrung insgesamt behalten wird<br><b>Alter</b> in Tagen (1 Tag = 30 Spielminuten)<br>
<b>Nahr</b> Nahrung herstellen · <b>Holz · Stein · Metall</b> · <b>Trans</b> Transport · <b>Energ</b> Energie · <b>Dienst</b> Dienste<br>
<b>Kampf</b> allgemeine Kampfkunst (Summe der 5 Kampf-Fertigkeiten) · <b>Schw</b> Schwert · <b>2Hand</b> Zweihänder · <b>Abw</b> Abwehr/Schild · <b>Fern</b> Fernkampf · <b>Faust</b> Faust/Kungfu<br>
<b>Summe</b> aller Fertigkeiten ohne „Kampf“ – rot, wenn größer als das Gehirn (dann kürzt das Spiel beim Lernen)<br><b>Inventar</b> Werkzeuge, Waffen, getragene Dinge</div></details>
<details><summary class="klein" style="cursor:pointer">Testhilfe: Werte absenken (nur Einzelspieler-Test – verändert das Spiel!)</summary><div class="klein" style="margin:6px 0 10px">
Setzt Nahrung, Wachheit oder Laune ALLER Zwerge eines Volks auf 5 %. Mit Mindest-Werten (Parteien/Kampagne schwerer) müssen sie innerhalb ~1 s wieder auf den Mindestwert springen; ohne bleiben sie unten (Gegenprobe). Nicht im Spiel mit Mitspielern benutzen.<br>
Besitzer <select id="tb"></select> <button title="Nahrung aller Zwerge dieses Besitzers auf 5 % setzen" onclick="test('nahrung')">Nahrung → 5 %</button> <button title="Wachheit aller Zwerge dieses Besitzers auf 5 % setzen" onclick="test('wach')">Wachheit → 5 %</button> <button title="Laune aller Zwerge dieses Besitzers auf 5 % setzen" onclick="test('laune')">Laune → 5 %</button> <span id="tst"></span></div></details>
<details id="kibox" ontoggle="if(this.open)ladeKI()"><summary style="cursor:pointer;margin:4px 0"><b>KI-Protokoll</b> <span class="klein">– was jede KI aufgebaut, hergestellt, erfunden und gegraben hat (liest alle 10 s neu, solange offen; Ereignisse ab KI-Mod v11, nur Mehrspieler)</span></summary><div id="kiinhalt" class="klein" style="margin:6px 0 14px">–</div></details>
<div id="inhalt"></div></main>
<script>
let D=null;const $=id=>document.getElementById(id);
const VN=['0 (Spieler 1)','1','2','3','4','5','6','7'];
const KURZ={exp_Nahrung:'Nahr',exp_Holz:'Holz',exp_Stein:'Stein',exp_Metall:'Metall',exp_Transport:'Trans',exp_Energie:'Energ',exp_Service:'Dienst',exp_Kampf:'Kampf',exp_F_Sword:'Schw',exp_F_Twohanded:'2Hand',exp_F_Defense:'Abw',exp_F_Ballistic:'Fern',exp_F_Kungfu:'Faust'};
function esc(t){return String(t??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
function farbe(v){v=+v;return v<0.25?'schlecht':v<0.45?'mittel':'gut'}
async function lade(){try{const r=await fetch('/api/zwerge');D=await r.json();$('st').textContent=D.ok?('Stand '+new Date().toLocaleTimeString()+' · '+D.zwerge.length+' Zwerge'):D.fehler}catch(e){$('st').textContent='Modmanager nicht erreichbar'}zeichne()}
async function test(was){const b=$('tb').value;const r=await (await fetch('/api/zwerg_test',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({besitzer:+b,was:was,wert:0.05})})).json();$('tst').textContent=r.ok?(r.anzahl+' Zwerge gesetzt – gleich neu laden'):'Fehler';setTimeout(lade,1500)}
function uhr(t){t=Math.floor(t);return 'Spielzeit '+Math.floor(t/3600)+':'+String(Math.floor(t/60)%60).padStart(2,'0')+':'+String(t%60).padStart(2,'0')}
async function zeige(id){await fetch('/api/zwerg_zeigen',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:id})})}
function zeichne(){if(!D||!D.ok){$('inhalt').innerHTML='';return}
 const vs=[...new Set(D.zwerge.map(z=>z.besitzer))].sort();const sel=$('vf');const alt=sel.value;
 sel.innerHTML='<option value="">alle</option>'+vs.map(v=>'<option value="'+v+'">Besitzer '+v+'</option>').join('');sel.value=alt;
 $('uhr').textContent=(D.spielzeit?uhr(D.spielzeit):'')+(D.ansicht&&D.ansicht.length?'  ·  Bildmitte x '+D.ansicht[0]+' y '+D.ansicht[1]:'');const tb=$('tb');const ta=tb.value;tb.innerHTML=vs.map(v=>'<option>'+v+'</option>').join('');if(ta!=='')tb.value=ta;
 const F=D.fertigkeiten;let h='';
 for(const v of vs){if(alt!==''&&String(v)!==alt)continue;const L=D.zwerge.filter(z=>z.besitzer==v);
  const avg=k=>(L.reduce((s,z)=>s+ +z[k],0)/L.length).toFixed(2);
  h+='<h2>Besitzer '+v+' – '+L.length+' Zwerge, '+(D.babys[v]||0)+' Babys <span class="klein">· Ø LP '+avg('lp')+' · Nahrung '+avg('nahrung')+' · Wach '+avg('wach')+' · Laune '+avg('laune')+'</span></h2><div class="wrap"><table><tr><th>Name</th><th>Pos</th><th>Zustand</th><th>LP</th><th>Nahr.</th><th>Wach</th><th>Laune</th><th>Gehirn</th><th>Alter</th>'
   +F.map(f=>'<th title="'+esc(f)+'">'+esc(KURZ[f]||f)+'</th>').join('')+'<th>Summe</th><th>Inventar</th><th></th></tr>';
  for(const z of L){const sum=z.fert.reduce((s,x,i)=>F[i]=='exp_Kampf'?s:s+ +x,0);
   h+='<tr><td>'+esc(z.name)+' <span class="klein">'+(z.geschlecht=='female'?'♀':'♂')+' #'+esc(z.id)+'</span></td><td class="klein">'+esc(z.x)+'/'+esc(z.y)+'</td><td class="klein">'+esc(z.zustand)+'</td>'
    +['lp','nahrung','wach','laune'].map(k=>'<td class="'+farbe(z[k])+'">'+esc(z[k])+'</td>').join('')
    +'<td>'+esc(z.gehirn)+'</td><td>'+esc(z.alter)+'</td>'+z.fert.map(x=>'<td'+(+x>=0.1?'':' class="klein"')+'>'+esc(x)+'</td>').join('')
    +'<td class="'+(sum>+z.gehirn+0.01?'schlecht':'')+'">'+sum.toFixed(2)+'</td><td class="inv">'+esc(z.inventar.join(', ')||'–')+'</td><td><button title="Kamera im Spiel zu diesem Zwerg (nur Ansicht dieses PCs)" onclick="zeige('+esc(z.id)+')">Kamera</button></td></tr>'}
  h+='</table></div>'}
 $('inhalt').innerHTML=h}
let K=null;
async function ladeKI(){try{K=await (await fetch('/api/ki')).json()}catch(e){K={ok:false,fehler:'Modmanager nicht erreichbar'}}zeichneKI()}
const ART={start:'Start',erfinden:'Erfindung',herstellen:'Herstellung',aufbau:'Aufbau beauftragt',fertig:'aufgebaut ✔',kein_platz:'kein Platz',graben:'Graben',fass:'Fass',dre:'Hinweis',weg:'weg',holz:'Holz',hilfe:'Hilfe (Mogeln)',recycling:'Recycling'};
const ZIEL=['Lichtschwert','Kristallschild','Kristallstrahl','Hoverboard'];
function zaehle(a){const m={};a.forEach(k=>m[k]=(m[k]||0)+1);return Object.keys(m).sort().map(k=>esc(k)+(m[k]>1?' ×'+m[k]:'')).join(', ')||'–'}
function zeichneKI(){const el=$('kiinhalt');if(!K||!K.ok){el.textContent=K?K.fehler:'–';return}
 const os=[...new Set([...Object.keys(K.bauten),...Object.keys(K.ki)])].sort((a,b)=>a-b);let h='';
 for(const o of os){const b=K.bauten[o]||{auf:[],kiste:[],im_bau:[]};const k=K.ki[o];
  h+='<h2>Besitzer '+o+(k?' – KI, Takt '+k.takt:'')+'</h2><div><b>aufgebaut:</b> '+zaehle(b.auf)+'</div><div><b>im Aufbau:</b> '+zaehle(b.im_bau)+'</div><div><b>als Kiste:</b> '+zaehle(b.kiste)+'</div>';
  if(D&&D.ok){const L=D.zwerge.filter(z=>String(z.besitzer)==o);if(L.length)h+='<div><b>Ausrüstung:</b> '+ZIEL.map(g=>g+' '+L.filter(z=>z.inventar.includes(g)).length+'/'+L.length).join(' · ')+'</div>'}
  if(!k)continue;
  h+='<div><b>Grabfeld:</b> '+(k.feld&&k.feld.zellen?k.feld.offen+' von '+k.feld.zellen+' Feldern noch offen (bei '+esc(k.feld.bei)+')':'keins')+'</div>';
  h+='<div><b>wartet auf Bauplatz:</b> '+(k.wartet.length?k.wartet.map(w=>{const t=w.split(' ');return esc(t[0])+' ('+esc(t[1])+'× gescheitert)'}).join(', '):'–')+'</div>';
  if(!k.protokoll){h+='<div class="mittel">Keine Ereignisse: KI-Mod älter als v11 oder kein Mehrspieler-Spiel.</div>';continue}
  h+='<table style="max-width:1000px;margin-top:4px"><tr><th>Spielzeit</th><th>Art</th><th>Was</th></tr>'+k.ereignisse.slice().reverse().slice(0,60).map(e=>'<tr><td>'+uhr(e.t).replace('Spielzeit ','')+'</td><td>'+esc(ART[e.art]||e.art)+'</td><td>'+esc(e.text)+'</td></tr>').join('')+'</table>'}
 el.innerHTML=h||'Keine Daten (läuft ein Spiel?)'}
lade();setInterval(()=>{if($('auto').checked)lade()},3000);setInterval(()=>{if($('kibox').open)ladeKI()},10000);
</script></body></html>"""


SEITE = r"""<!doctype html><html lang="de"><head><meta charset="utf-8"><title>Diggles Modmanager</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{--bg:#16181d;--feld:#20232a;--rand:#2e323b;--text:#e4e6ea;--grau:#8b919c;--akzent:#d9a441;--gut:#5fb878;--warn:#d9a441;--schlecht:#d9655b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.45 system-ui,Segoe UI,sans-serif}
header{padding:14px 20px;border-bottom:1px solid var(--rand);display:flex;gap:16px;align-items:center;flex-wrap:wrap}
h1{font-size:18px;margin:0;color:var(--akzent);font-weight:600}main{display:grid;grid-template-columns:minmax(0,1fr) 360px;gap:16px;padding:16px 20px}
@media(max-width:900px){main{grid-template-columns:1fr}}
.karte{background:var(--feld);border:1px solid var(--rand);border-radius:8px;padding:12px 14px}
h2{font-size:14px;margin:0 0 10px;color:var(--grau);text-transform:uppercase;letter-spacing:.05em;font-weight:600}
.mod{display:grid;grid-template-columns:24px 1fr auto;gap:10px;padding:9px 0;border-top:1px solid var(--rand);align-items:start}
.mod.buendel .name{font-weight:600}.mitglieder{display:flex;flex-wrap:wrap;gap:4px 14px;margin-top:6px}.mitglieder label{display:flex;gap:4px;align-items:center}
.mod:first-of-type{border-top:0}.name{font-weight:600}.klein{color:var(--grau);font-size:13px}
.ampel{font-size:12px;padding:2px 8px;border-radius:10px;white-space:nowrap;border:1px solid}
.getestet{color:var(--gut);border-color:var(--gut)}.ungetestet{color:var(--warn);border-color:var(--warn)}.problem{color:var(--schlecht);border-color:var(--schlecht)}
button,select,input{background:#2a2e36;color:var(--text);border:1px solid var(--rand);border-radius:6px;padding:7px 12px;font:inherit}
button{cursor:pointer}button:hover{border-color:var(--akzent)}button.haupt{background:var(--akzent);color:#1b1b1b;border-color:var(--akzent);font-weight:600}
input[type=checkbox]{width:18px;height:18px;accent-color:var(--akzent);margin-top:2px}
.reihe{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}ol{margin:6px 0;padding-left:22px}li{margin:3px 0}
.pfeile button{padding:0 6px;margin-left:4px}pre{white-space:pre-wrap;font-size:13px;margin:0;color:var(--grau)}
.summary{cursor:pointer}.summe{font-family:ui-monospace,Consolas,monospace;color:var(--akzent)}.fehler{color:var(--schlecht)}.ok{color:var(--gut)}
#busy{position:fixed;top:0;left:0;right:0;height:4px;overflow:hidden;z-index:99;visibility:hidden}#busy.an{visibility:visible}
#busy::before{content:'';position:absolute;top:0;height:100%;width:35%;background:var(--akzent);animation:busy .9s linear infinite}@keyframes busy{from{left:-35%}to{left:100%}}
#toast{position:fixed;bottom:20px;left:50%;transform:translateX(-50%);background:#2a2e36;border:1px solid var(--gut);border-radius:8px;padding:10px 18px;z-index:100;opacity:0;transition:opacity .35s;pointer-events:none;max-width:min(90vw,720px);box-shadow:0 4px 18px rgba(0,0,0,.5)}
#toast.an{opacity:1}#toast.fehler{border-color:var(--schlecht)}
/* 22.11. (Nutzer): Gruppen einklappbar, Beschreibungen eingeklappt (Mods mit Einstellungen offen) */
details.kat{border-top:1px solid var(--rand);margin-top:6px}details.kat>summary{list-style:none;cursor:pointer;display:flex;gap:10px;align-items:center;padding:10px 0 6px}
details.kat>summary::-webkit-details-marker{display:none}details.kat>summary .pfeil{color:var(--akzent);width:14px;display:inline-block;transition:transform .15s}details.kat[open]>summary .pfeil{transform:rotate(90deg)}
details.kat>summary h2{margin:0}.modkopf{cursor:pointer;user-select:none}.modkopf:hover .name{color:var(--akzent)}.modkopf .pfeil{color:var(--grau);display:inline-block;width:14px;transition:transform .15s}.mod.auf .modkopf .pfeil{transform:rotate(90deg)}
#doppelt{border:1px solid var(--schlecht);border-radius:6px;padding:6px 8px;margin:6px 0}
/* 04.12.: Schalter „Einfach / Entwickler“ (Zustand im Browser). Entwickler = die bisherige Seite unveraendert. */
body.einfach .nur-entwickler{display:none!important}body:not(.einfach) .nur-einfach{display:none!important}body.einfach:not(.fein-auf) .fein{display:none!important}
.ansicht{display:inline-flex;border:1px solid var(--rand);border-radius:6px;overflow:hidden}.ansicht button{border:0;border-radius:0;padding:5px 12px}.ansicht button.an{background:var(--akzent);color:#1b1b1b;font-weight:600}
.estart{border:1px solid var(--akzent);border-radius:8px;padding:10px 12px;margin-bottom:10px}.ewarn{border:1px solid var(--schlecht);border-radius:6px;padding:8px 10px;margin:8px 0}
.eschalter{display:grid;grid-template-columns:24px 1fr auto;gap:10px;padding:8px 0;border-top:1px solid var(--rand);align-items:start}.eschalter:first-of-type{border-top:0}
.efest{color:var(--gut);font-size:12px;white-space:nowrap}.epflicht{font-size:12px;color:var(--akzent);white-space:nowrap}
details.einst{margin-top:4px}details.einst>summary{cursor:pointer;color:var(--grau);font-size:13px}details.eliste>summary{cursor:pointer;color:var(--grau);font-size:13px;padding:6px 0}
.eliste ul{margin:4px 0 8px;padding-left:20px;columns:2;column-gap:24px}.eliste li{font-size:13px;break-inside:avoid}
</style></head><body><div id="busy"></div><div id="toast" role="status"></div>
<header><h1>Diggles Modmanager</h1><span class="ansicht" id="ansichtwahl" style="display:none" title="Einfach = Mods nach Gruppen, nur Ein/Aus-Schalter, Reihenfolge fest aus dem Basis-Pack. Entwickler = alle Mods einzeln, Reihenfolge, Packs, Testhilfen."><button id="ans_einfach" onclick="ansicht('einfach')">Einfach</button><button id="ans_entw" onclick="ansicht('entwickler')">Entwickler</button></span><span class="klein" id="mmversion" style="cursor:default;user-select:none;margin-left:8px;opacity:.7" title="Version des Modmanagers" onclick="versionKlick()">v@@MM_VERSION@@</span><button class="klein" id="updknopf" style="margin-left:6px;padding:2px 8px" title="Fragt bei GitHub nach einer neuen Version von Diggles United (schickt nichts von dir)" onclick="updatePruefen()">Nach Update suchen</button><span class="klein" id="spiel"></span>
<span class="klein">Aktiv: <span id="aktiv">–</span></span>
<span style="margin-left:auto"></span><select id="sprwahl" title="Sprache / Language / Język" onchange="spracheSetzen(this.value)" style="padding:2px 4px"><option value="de">Deutsch</option><option value="en">English</option><option value="pl">Polski (niesprawdzone)</option></select><button class="nur-entwickler" onclick="window.open('/inspektor','_blank')" title="Werte und Inventar aller Zwerge aller Völker ansehen (Testhilfe, nur lesend)">Zwerg-Inspektor</button><button title="Eigene Mehrspieler-Karten aus Bausteinen zusammenstellen (öffnet sich in einem neuen Tab)" onclick="api('/api/karteneditor',{}).then(r=>{if(r.ok)window.open(r.url,'_blank')})">Karteneditor</button><button title="Ordner mit den Spielständen (data/Gamesave) im Dateimanager öffnen.&#10;&#10;WICHTIG beim Weitergeben von Mehrspieler-Spielständen: Zu jedem Spielstand gehört eine Begleitdatei mit demselben Namen und der Endung .mp (z. B. save_Koop.sav und save_Koop.sav.mp). Sie liegt im selben Ordner direkt daneben. Darin steht, wer auf welchem Platz saß. Immer beide Dateien zusammen verschicken – sonst bekommt beim Laden eventuell jeder die Zwerge des anderen." onclick="ordner('spielstaende')">Spielstände-Ordner ⓘ</button><button title="Ordner mit den Karten des Karteneditors im Dateimanager öffnen" onclick="ordner('karten')">Karten-Ordner</button></header>
<main><div><details class="karte" id="parteienbox" style="margin-bottom:16px"><summary><h2 style="display:inline">Parteien (gilt beim Host) – Startbedingungen und KI je Lobby-Platz</h2></summary>
<h3 style="margin:10px 0 4px">Spieler-Parteien (gilt, wenn ein Mensch auf dem Platz sitzt)</h3><div id="parteien" style="overflow-x:auto"></div><h3 style="margin:14px 0 4px">KI-Parteien (gilt, wenn der Host eine KI auf den Platz legt – auch im Gefecht allein)</h3><div id="kiparteien" style="overflow-x:auto"></div>
<h3 style="margin:14px 0 4px">Kampagne (gilt NUR in der Kampagne, auch zu zweit)</h3>
<p class="klein" style="margin:0 0 6px">Die Werte oben gelten nur im freien Mehrspieler. Hier stellst du dieselben Werte für die Kampagne ein: <b>Host</b> = dein Volk (Platz 0), <b>Gast</b> = Volk des Mitspielers. Im laufenden Spiel wirken <b>Lebensdauer, Geburten, Höchstzahl, Mindest-Laune/-Wachheit/-Nahrung, Gehirn-Höchstwert, Training und Geklaute Babys</b> (auch rückwirkend für schon lebende Zwerge, ab dem nächsten Laden). Die <b>Startausstattung</b> (Werkzeug, Waffen, Erfahrung, Gehirngröße) bekommen Host und Gast einmal beim <b>Start einer neuen Kampagne</b> (erste Welt, erste 15 Spielminuten; nie nachträglich in einer laufenden Kampagne). Die <b>Startzwerge je Spieler</b> stellst du in der Mehrspieler-Lobby ein (Modus „Koop-Kampagne“, Zeile „Zwerge“). Der Host schickt die Werte dem Gast (Mods mp_parteien ab v41, mp_koop ab v16zj).</p>
<div id="kparteien" style="overflow-x:auto"></div>
<h3 style="margin:14px 0 4px">KI-Völker der Kampagne</h3>
<p class="klein" style="margin:0 0 6px">Gilt NUR in der Kampagne, für die Völker der Story (KI). <b>Geburten</b> = neue Zwerge je Spielstunde (Babys zählen mit), <b>Höchstzahl</b> = feste Obergrenze (Zwerge + Babys + Schwangere; danach keine Kinder mehr). <i>original</i> = wie das Spiel (Ziel je nach Entwicklung, mit DreKampagne „Bevölkerungsziel %“). In derselben Tabelle: Ausrüstung, Erfahrung, Mindestwerte, Bevölkerungsziel, Höchstalter und Angriffe je Volk (technisch im Mod <b>DreKampagne</b>; Änderungen wirken nach „Anwenden“, Geburten/Höchstzahl sofort ab dem nächsten Laden). Diese Werte gelten in der Lobby-Stufe <b>Custom</b>. Wirkt nach dem nächsten Laden des Spielstands (jeder Zwerg liest seine Werte einmal je Sitzung).</p>
<div id="kkiparteien" style="overflow-x:auto"></div>
<h3 style="margin:14px 0 4px">Schwierigkeit der Kampagne</h3>
<p class="klein" style="margin:0 0 6px">Die Stufe wählst du in der <b>Lade-Lobby</b> (Zeile Schwierigkeit): <b>Standard</b> = Original, <b>Schwer</b> = feste Stufe (seltenere, kleinere Wellen, halbe Erfahrung, Monster 125 %), <b>Brutal</b> = fester Stand unseres Testlaufs (Monster der Kampagne und Bosse, KI-Völker, Geburten/Höchstzahl – unten aufklappbar, nicht änderbar), <b>Custom</b> = die Werte hier im Modmanager (Tabelle „KI-Völker der Kampagne“ und DreMonster). Im Koop zählt die Stufe des Hosts.</p>
<details style="margin:0 0 6px" ontoggle="if(this.open)swAnsicht()"><summary class="klein" style="cursor:pointer">Werte von „Schwer“ und „Brutal“ ansehen (fest)</summary><div id="swbrutal" class="klein" style="overflow-x:auto;margin-top:6px">…</div></details>
<div style="margin-bottom:6px" class="klein">Custom-Werte als Ausgangspunkt übernehmen: <button onclick="swStufe('brutal')">wie Brutal</button> <button onclick="swStufe('schwer')">wie Schwer</button> <button onclick="swStufe('standard')">wie Original</button> (danach wie immer „Anwenden“, beide PCs brauchen dieselbe Prüfsumme)
<div style="margin:6px 0"><b>Stufe zur Laufzeit</b> (ohne neues Pack, gilt ab der nächsten Minute im laufenden Spiel; im Koop zählt die Stufe des Hosts, der Gast bekommt sie automatisch): <select id="lstufe" onchange="laufStufe(this.value)"><option value="">Custom (Werte im Modmanager)</option><option value="standard">Standard</option><option value="schwer">Schwer</option><option value="brutal">Brutal</option></select></div></div>
<p class="klein">Platz = Zeile in der Lobby. Fahre mit der Maus über eine Spalte oder Auswahl für Erklärungen (ⓘ). <b>Stil, Haltung, Ausbreitung, KI-Ausbau, KI-Nahrung, KI-Feuerstellen, KI-Hilfe, KI-Arbeit</b> wirken nur bei KI-Spielern („auto“ = nach dem gewählten Volk, Wiggle = ausgewogen). <b>+Zwerge, Werkzeug, Waffen, Erfahrung &amp; Volk</b> gelten für alle (auch Menschen, z. B. als Ausgleich), aber nur im Mehrspieler – nicht in der Kampagne. <b>+Zwerge</b> über 5: jede Startform hat nur 10 Startpunkte, weitere Zwerge entstehen reihum an denselben Punkten. Unter <b>Erfahrung &amp; Volk</b> (Knopf je Platz) auch Lebensdauer, Bevölkerungsziel, Mindest-Laune und Mindest-Wachheit – sie gelten auch für Kinder (Maus über ⓘ für Details).
Pakete je Startzwerg – <b>Werkzeug</b>: <i>einfach</i> = Holzkiepe + Reithamster, <i>gut</i> = große Holzkiepe + Reithamster + Presslufthammer, <i>profi</i> = große Holzkiepe + Hoverboard + Kristallstrahl.
<b>Waffen</b>: <i>einfach</i> = Keule + Schild + Steinschleuder, <i>gut</i> = Schwert + Metallschild + Pfeil und Bogen, <i>profi</i> = Lichtschwert + Kristallschild + Büchse. Was nicht mehr ins Inventar passt, entfällt.
<b>Erfahrung</b> (Knopf je Platz): einzelne Fertigkeiten und Gehirngröße als Zahl, Waffenpakete heben die nötige Mindest-Erfahrung automatisch an.</p></details>
<section class="karte nur-einfach" id="einfachbox"><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><h2 style="margin:0">Mods</h2><span class="klein" style="margin-left:auto">Einfach-Ansicht: nur Ein/Aus, Reihenfolge fest</span><button class="klein" style="padding:3px 10px" onclick="alleKat(true)" title="Alle Gruppen ausklappen">Alle Gruppen auf</button><button class="klein" style="padding:3px 10px" onclick="alleKat(false)" title="Alle Gruppen einklappen">Alle Gruppen zu</button></div><div id="einfach"></div></section>
<section class="karte nur-entwickler"><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><h2 style="margin:0">Mods</h2><span class="klein" style="margin-left:auto">Klick auf einen Mod-Namen zeigt die Beschreibung</span><button class="klein" style="padding:3px 10px" onclick="alleKat(true)" title="Alle Gruppen ausklappen">Alle Gruppen auf</button><button class="klein" style="padding:3px 10px" onclick="alleKat(false)" title="Alle Gruppen einklappen">Alle Gruppen zu</button></div><div id="liste"></div></section></div>
<aside><div class="karte"><h2><span class="nur-entwickler">Auswahl &amp; Reihenfolge</span><span class="nur-einfach">Einbauen</span></h2><ol id="auswahl" class="nur-entwickler"></ol>
<div class="nur-einfach klein" id="einfachaktiv"></div>
<div class="reihe nur-entwickler"><select id="packs" onchange="packSel=(S.packs[this.value]||{}).name"></select><button title="Gespeicherten Pack in die Auswahl übernehmen (noch nicht einbauen)" onclick="packLaden()">Pack laden</button></div>
<div class="reihe nur-entwickler"><input id="packname" placeholder="Pack-Name" style="flex:1"><span id="ungespeichert" class="klein fehler" style="display:none" title="Die Auswahl weicht vom angewendeten Pack ab. „Anwenden“ übernimmt sie, F5 (Seite neu laden) verwirft sie."> ungespeicherte Änderung – F5 verwirft</span><button title="Aktuelle Auswahl und Reihenfolge unter diesem Namen als Pack speichern" onclick="packSpeichern()">Speichern</button></div>
<div class="reihe"><button title="Prüfsumme der Auswahl berechnen und zeigen, was schon eingebaut ist (ändert nichts)" onclick="pruefen()">Prüfen</button><button class="haupt" title="Gewählte Mods ins Spiel einbauen (Spiel vorher beenden). Stellt zuerst die Original-Dateien her." onclick="anwenden()">Anwenden</button><button title="Setzt die Einstellungen aller Mods im angewendeten Pack und die Parteien-Werte auf die Standardwerte (vorgaben.json). Danach „Anwenden“ drücken. Spielstände bleiben unberührt." onclick="standardWerte()">Standardwerte wiederherstellen</button><button title="Entfernt alle Mods und die Hülle aus dem Spielordner (Original-Dateien zurück, hinzugefügte Dateien gelöscht). Schalter- und Protokolldateien (diggles_re_…) wandern in eine Sicherung neben dem Modmanager. Spielstände, Parteien und Einstellungen bleiben. Spiel vorher beenden." onclick="originalZustand()">Originalzustand</button></div>
<div id="anwfrage" class="reihe" style="display:none;align-items:center;padding:8px;border:1px solid var(--akzent);border-radius:6px"><span style="flex-basis:100%">Gewählte Mods jetzt einbauen? Wiggles muss dafür beendet sein.</span><button id="anwfrage_ja" class="haupt" onclick="anwendenJa()">Ja, einbauen</button><button onclick="anwendenNein()">Abbrechen</button></div>
<p class="klein">Anwenden stellt zuerst die Original-Dateien her und baut dann alle gewählten Mods ein. Passt etwas nicht, wird nichts geändert. Alle Mitspieler brauchen dieselbe Prüfsumme.<br>Ein Pack speichert nur Auswahl und Reihenfolge der Mods. Mod-Einstellungen (z. B. Monsterwerte) und Parteien gelten für alle Packs; Parteien wirken ohne Anwenden.</p>
<div class="reihe" style="margin-top:12px"><button title="Die aktuelle Auswahl samt Reihenfolge und den Einstellungen der Mods als Text kopieren – zum Weitergeben an Mitspieler (z. B. per Chat). Enthält keine Spieldateien; der Mitspieler braucht dieselben Mods im Modmanager." onclick="packCode()">Pack-Code kopieren</button>
<button title="Feld zum Einfügen eines Pack-Codes öffnen: erst „Prüfen“ zeigt, was er enthält und welche Einstellungen sich ändern, „Übernehmen“ setzt Auswahl und Einstellungen und speichert ihn als Pack. Danach „Anwenden“." onclick="$('pcein').style.display='block';$('pceinfeld').focus()">Pack-Code einfügen</button>
<label class="klein" title="Auch die Einstellungen mit in den Code nehmen bzw. aus dem Code übernehmen: Parteien (Startbedingungen und KI je Lobby-Platz), Kampagne zu zweit, Autosave, Startabstand, volle Sicht und Turbo – praktisch beim PC-Wechsel. Nicht dabei: Internet-Adressen (gehören zum jeweiligen PC)."><input type="checkbox" id="pcpart"> mit Einstellungen</label></div>
<textarea id="pctext" class="klein" style="display:none;width:100%;height:90px;background:#2a2e36;color:var(--text);border:1px solid var(--rand);border-radius:6px" readonly></textarea>
<div id="pcein" style="display:none;margin-top:8px"><textarea id="pceinfeld" class="klein" placeholder="Pack-Code hier einfügen (Strg+V) – beginnt mit DRE1:" style="width:100%;height:90px;background:#2a2e36;color:var(--text);border:1px solid var(--rand);border-radius:6px"></textarea>
<div class="reihe"><button title="Zeigt, welcher Pack im Code steckt und welche Mod-Einstellungen sich ändern würden (ändert nichts)" onclick="packCodePruefen()">Prüfen</button><button class="haupt" title="Auswahl, Reihenfolge und Einstellungen aus dem Code übernehmen und als Pack speichern (danach „Anwenden“)" onclick="packCodeEin()">Übernehmen</button><button onclick="$('pcein').style.display='none'">Schließen</button></div>
<div id="pcinfo" class="klein"></div></div></div>
<div class="karte" style="margin-top:16px"><h2>Mehrspieler</h2><button class="nur-einfach klein" style="padding:3px 10px;margin-bottom:6px" onclick="document.body.classList.toggle('fein-auf');this.textContent=document.body.classList.contains('fein-auf')?'Feineinstellungen ausblenden':'Feineinstellungen zeigen (Startabstand, Glättung, Höhlen, Grab-Marken, Sequenzen, Turbo)'">Feineinstellungen zeigen (Startabstand, Glättung, Höhlen, Grab-Marken, Sequenzen, Turbo)</button><div class="reihe" title="Nur der Host im Netzspiel: speichert alle N Minuten als „MP-Autosave“ (Laden im Spielmenü, Mitspieler laden mit)"><label for="auto">Autosave (Host)</label>
<select id="auto" onchange="autosave(this.value)"><option value="0">aus</option></select></div>
<div class="reihe" title="Counter Wiggles, Geiselmodus (Mod cw_rundenzeit): Sind nach dieser Spielzeit nicht alle Geiseln gerettet, gewinnen die Terrors. Gilt beim Host."><label for="cwzeit">Rundenzeit Geiselmodus</label><select id="cwzeit" onchange="cwZeit(this.value)"><option value="0">aus</option></select></div>
<div class="reihe" title="Dein Name in der Mehrspieler-Lobby (statt „Spieler“). Buchstaben, Ziffern, Leerzeichen, . _ - (höchstens 20 Zeichen; Umlaute werden ae/oe/ue). Wirkt beim nächsten Start von Diggles."><label for="spname">Spielername</label><input id="spname" maxlength="20" placeholder="Spieler" style="width:12em;background:#2a2e36;color:var(--text);border:1px solid var(--rand);border-radius:6px;padding:3px 6px"><button onclick="spielername()">Speichern</button><span style="margin-left:8px;opacity:.75;font-size:90%">Umlaute werden zu ae/oe/ue/ss · erlaubt: Buchstaben, Ziffern, Leerzeichen . _ - · wirkt nach Neustart von Diggles</span></div>
<div class="reihe fein" title="Nur „Map: generiert“ in der Lobby: wie weit die Startplätze auseinander liegen (beim Host eingestellt)"><label for="abst">Startabstand (Zufallskarte)</label><select id="abst" onchange="abstand(this.value)">
<option value="0.5">nah</option><option value="0.75">mittel</option><option value="1.0">weit (Original)</option></select></div>
<div class="reihe nur-entwickler" title="Ganze Karte sichtbar (kein Nebel) – nur auf diesem PC, wirkt sofort; zum Beobachten der KI"><label><input type="checkbox" id="vsicht" onchange="volleSicht(this.checked)"> Volle Sicht (ganze Karte, nur dieser PC)</label></div>
<p class="klein nur-entwickler">Zum Beobachten (z. B. der KI). Wirkt sofort, auch im laufenden Spiel.</p>
<div class="reihe fein" title="Fremde Zwerge (Host, KI) laufen beim Mitspieler flüssiger: Zwischenbilder zwischen den Netz-Positionen (Glättung v2, Plan 69). Wirkt nur beim Mitspieler (Gast), nach ~3 s, auch im laufenden Spiel – zum Vergleichen an/aus schalten. Standard an."><label><input type="checkbox" id="glatt" onchange="glaetten(this.checked)"> Bewegung fremder Zwerge glätten (nur Mitspieler)</label></div>
<div class="reihe fein" title="Kampagne: Zufallshöhlen je Zone (Hülle ab nacht80c). keine = keine Zufallshöhlen, nur Gänge und Story-Bausteine; wenig = etwa ein Drittel der neuen Bereiche bekommt eine Höhle (gemessen 31 % statt rund 75 %); Original = Höhlenanteil wie im Originalspiel (Standard). Bei allen Stufen genügt eine Grab-Markierung irgendwo im Zielblock, damit ein neuer Bereich entsteht (im Original nur genau die Blockmitte). Wirkt beim Host (bzw. allein), nach ~5 s, auch in alten Spielständen."><label><input type="checkbox" id="hoehlen" onchange="hoehlen(this.checked)" style="display:none"> Zufallshöhlen (Host):</label> <span id="hzst"></span></div>
<div class="reihe fein" title="Kampagne zu zweit/Mehrspieler: Die geplanten Grabungen (Markierungen) des Mitspielers sieht man auf diesem PC – blau oder wie die eigenen. Die eigenen Zwerge graben sie nicht. Wirkt nach ~5 s, auch im laufenden Spiel (Hülle ab nacht79f)."><label for="marken">Grab-Marken des Mitspielers</label><select id="marken" onchange="marken(this.value)"><option value="1">blau (Standard)</option><option value="2">wie eigene</option><option value="0">aus</option></select></div>
<div class="reihe fein" title="Kampagne zu zweit, nur beim Mitspieler (Gast): Spielt der Host eine Zwischensequenz, schaut dieser PC mit – Kinobalken, Kamera des Hosts, Untertitel (für die Dauer der Sequenz auch bei ausgeschalteter Untertitel-Option). Aus = nur Hinweis und Texte im Ticker wie früher. Wirkt sofort."><label><input type="checkbox" id="seqkamera" onchange="seqkamera(this.checked)"> Host-Sequenzen mitschauen (nur Mitspieler)</label></div>
<div class="reihe fein" title="Zu „Host-Sequenzen mitschauen“: Sprache (in der eigenen Spielsprache), Musikwechsel und Geräusche der Sequenz auch auf diesem PC. Wirkt sofort."><label><input type="checkbox" id="seqton" onchange="seqton(this.checked)"> … mit Sprache, Musik und Geräuschen</label></div>
<div class="reihe fein" title="Zeitraffer mit Numpad +/−: im Original ist die Kamera im Turbo fest. An = Kamera lässt sich im Turbo bewegen (nur dieser PC, wirkt nach ~2 s, Hülle ab nacht43)"><label><input type="checkbox" id="tscroll" onchange="turbo()"> Scrollen im Turbo</label>
<label for="tmax" style="margin-left:12px">Turbo bis</label><select id="tmax" onchange="turbo()" title="Höchstes Tempo für Numpad + (verdoppelt je Druck: 2, 4, 8). Original ×4. Höhere Stufen rechnen mehr je Bild – bei vielen Zwergen kann das Spiel ruckeln."><option value="4">×4 (Original)</option><option value="8">×8</option></select></div>
<p class="klein fein">Startabstand gilt für „Map: generiert“ in der Lobby (Mod mp_karten), eingestellt beim Host.</p>
<p class="klein">Speichert beim Host alle paar Minuten als „MP-Autosave“ (der vorige Stand bleibt als „MP-Autosave-vorher“). Laden im Spielmenü – die Mitspieler laden automatisch mit.</p></div>
<!-- 06.12. (Nutzer): veraltete Koop-Karte ausgeblendet - Koop schaltet der Knopf "Koop-Kampagne" im Spiel; Weltwechsel und Zwischensequenzen laufen laengst zu zweit -->
<div class="karte" style="margin-top:16px;display:none"><h2>Kampagne zu zweit (Test, Stufe 1)</h2>
<!-- 18.11. (Nutzer): Haken ausgeblendet - Koop schaltet jetzt der Knopf "Koop-Kampagne" im Spielmenue Neues Spiel (Huelle ab nacht79c) -->
<div class="reihe" style="display:none" title="Beim Host UND beim Mitspieler einschalten (Hülle ab nacht50, Mod mp_koop im Pack). Danach: Host hostet, Mitspieler tritt bei (bekommt Platz 5), Partie starten, Host lädt im Spielmenü einen Kampagnen-Spielstand – der Mitspieler lädt mit und bekommt neben dem Startlager eigene Zwerge."><label><input type="checkbox" id="koop" onchange="koopSetzen(this.checked)"> Kampagne zu zweit (Koop)</label></div>
<p class="klein">Nur für Koop-Partien einschalten, sonst aus lassen. Ablauf: Kampagne einmal allein starten und nach der Startsequenz speichern; dann im Mehrspieler hosten (Mitspieler tritt bei), Partie starten und diesen Spielstand laden. Noch ohne Weltwechsel (bleibt im Urwald), Zwischensequenzen sieht nur der Host.</p></div>
<div class="karte" style="margin-top:16px"><h2>Mitspielen übers Netz</h2>
<p class="klein"><b>Deine Adressen</b> (gibst du deinen Mitspielern, wenn du hostest): <span id="eigeneadr">…</span> <button onclick="netzLaden()" title="Adressen neu ermitteln">↻</button></p>
<p class="klein"><b>Zwei Wege:</b> <b>Im Heimnetz</b> (gleicher Router): Die Spieleliste findet den Host meist von selbst; sonst seine Heimnetz-Adresse unten eintragen. <b>Über Internet</b>: Beide installieren das kostenlose Programm <b>Tailscale</b> und melden sich an; der Host teilt seinen PC mit dem Mitspieler („Share“ in Tailscale). Dann die Tailscale-Adresse des Hosts (100.…) unten eintragen – oder mit „Tailscale-Geräte übernehmen“ auswählen.</p>
<p class="klein"><b>Mitspieler-Liste</b> (Host-Adressen, eine je Zeile; Text hinter # ist nur ein Name): Diggles liest die Liste neu, sobald die Spieleliste offen ist.</p>
<textarea id="hosts" placeholder="z. B. 100.x.y.z # Annas-PC" style="width:100%;height:64px;background:#2a2e36;color:var(--text);border:1px solid var(--rand);border-radius:6px;padding:6px"></textarea>
<div class="reihe"><button onclick="hostsSpeichern()" title="Schreibt diggles_re_hosts.txt im Spielordner">Liste speichern</button><button onclick="tsGeraete()" title="Liest die Geräte aus deinem Tailscale (Programm muss installiert und angemeldet sein)">Tailscale-Geräte übernehmen</button><button onclick="verbindungPruefen()" title="Versucht jede Adresse der Liste auf Port 12345 zu erreichen und sagt in Klartext, woran es hakt">Verbindung prüfen</button><button class="haupt" onclick="beitreten()" title="Diggles muss laufen und im Hauptmenü stehen. Schickt der Hülle '#menue beitreten <erste Adresse>': sie sucht genau diesen Host, tritt bei und meldet sich bereit (Hülle ab nacht98f).">Jetzt beitreten</button></div>
<div id="tsliste" class="klein"></div><div id="vbstand" class="klein"></div>
<div id="btstand" class="klein"></div></div>
<div class="karte" style="margin-top:16px"><h2>Fehlerbericht</h2>
<div class="reihe" title="Welcher Spielstand in den Bericht soll – am besten direkt nach dem Fehler im Spiel speichern"><label for="bsave">Spielstand</label><select id="bsave" style="flex:1" onfocus="spielstaendeLaden()"><option value="">neuester</option></select></div>
<textarea id="bnotiz" placeholder="Was ist passiert? (Spielzeit, welcher Zwerg/Platz, was erwartet)" style="width:100%;height:60px;background:#2a2e36;color:var(--text);border:1px solid var(--rand);border-radius:6px;padding:6px"></textarea>
<div class="reihe"><button title="ZIP mit Spielstand, aktivem Pack + Prüfsumme, Parteien, Hüllen-Log (IP-Adressen, PC- und Benutzernamen werden unkenntlich gemacht) und deiner Notiz – zum Verschicken an uns" onclick="berichtPacken()">Fehlerbericht packen</button>
<button class="nur-entwickler" title="Fehlerbericht eines Mitspielers einlesen: Spielstand erscheint im Lade-Menü als „Bericht-…“; zeigt Pack, Prüfsumme und fehlende Mods" onclick="$('bdatei').click()">Fehlerbericht laden</button>
<input type="file" id="bdatei" accept=".zip" style="display:none" onchange="berichtLaden(this.files[0])">
<label class="klein nur-entwickler" title="Beim Laden auch die Parteien-Einstellungen des Berichts übernehmen (überschreibt deine)"><input type="checkbox" id="bpart"> mit Parteien</label></div>
<p class="klein">Bericht liegt danach im Ordner modmanager/fehlerberichte. Er enthält keine Passwörter oder Konten, aber deinen Spielstand.</p></div>
<div class="karte" style="margin-top:16px"><h2>Ergebnis</h2><div id="erg" class="klein">–</div></div></aside></main>
<script>
let S={},wahl=[];
/* A7 (Nutzer 08.12.): Oberfläche de/en/pl. Die Seite ist deutsch geschrieben; bei en/pl ersetzt uebersetzen() Texte, Tooltips und Platzhalter
   über die Tabelle modmanager/sprache/<l>.json (deutscher Text -> Übersetzung, Leerraum zusammengefasst). Nicht gefundene Texte bleiben deutsch
   (z. B. Mod-Beschreibungen in der Entwickler-Ansicht). Polnisch ist ungeprüft. */
let SPR='',TX={};
function sprNorm(t){return t.replace(/\s+/g,' ').trim()}
let TXM=null;function txt(t){if(SPR=='de'||!SPR||!t)return t;const n=sprNorm(t);let u=TX[n];
 if(!u&&TX.__muster){if(!TXM)TXM=TX.__muster.map(([r,e])=>[new RegExp(r),e]);for(const [r,e] of TXM)if(r.test(n)){u=n.replace(r,e);break}}
 if(!u)return t;return t.match(/^\s*/)[0]+u+t.match(/\s*$/)[0]}
function uebersetzen(root){if(SPR=='de'||!SPR||!root)return;
 if(root.nodeType==3){const v=root.nodeValue,u=txt(v);if(u!==v)root.nodeValue=u;return}
 if(root.nodeType!=1)return;
 const w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);const L=[];let n;while((n=w.nextNode()))if(!/^(SCRIPT|STYLE|TEXTAREA)$/.test(n.parentNode.nodeName))L.push(n);
 for(const n of L){const v=n.nodeValue;if(v&&/[A-Za-zÄÖÜäöüß]/.test(v)){const u=txt(v);if(u!==v)n.nodeValue=u}}
 const els=[root,...root.querySelectorAll('[title],[placeholder]')];for(const el of els)for(const a of ['title','placeholder']){const v=el.getAttribute&&el.getAttribute(a);if(v){const u=txt(v);if(u!==v)el.setAttribute(a,u)}}}
function spracheAn(){if($('sprwahl'))$('sprwahl').value=SPR;document.documentElement.lang=SPR;if(SPR=='de')return;
 uebersetzen(document.body);new MutationObserver(ms=>{for(const m of ms)for(const n of m.addedNodes)uebersetzen(n)}).observe(document.body,{childList:true,subtree:true})}
async function spracheStart(){if(SPR){spracheAn();return}   /* noch nie gewählt: Systemsprache des Browsers */
 const n=(navigator.language||'de').toLowerCase();SPR=n.startsWith('de')?'de':n.startsWith('pl')?'pl':'en';
 if(SPR!='de'){try{TX=await (await fetch('/api/texte?l='+SPR)).json()}catch(e){TX={}}}spracheAn()}
async function spracheSetzen(l){await api('/api/sprache',{sprache:l});location.href='/'}
const $=id=>document.getElementById(id);
// Hinweise zu Community-Einstellungen, die der Bereich „Parteien“ (Mehrspieler) je Platz übersteuert
const CGS_HINW={MIN_EXP:'Mehrspieler: Ein Wert bei Parteien → Gehirn „Start“ ersetzt diesen Wert für den Platz (auch nach unten).',
 MAX_EXP:'Mehrspieler: Parteien → Gehirn „Höchstens“ begrenzt je Platz zusätzlich; ein Start/Höchstens über diesem Wert hebt die Spielgrenze an (nur für diesen Platz, die übrigen behalten diesen Wert).',
 MAX_AGE:'Mehrspieler: Parteien → Lebensdauer % wirkt je Platz auf diesen Wert (z. B. 30 Tage × 150 % = 45 Tage).',
 POP_SOLL:'Mehrspieler: Parteien → „Höchstzahl Original“ ist dieses Ziel; eine gesetzte Höchstzahl bzw. Geburtenrate je Platz ersetzt es.'};
// Einstellungen je Kampagnen-Volk (ID endet auf _VOODOO/_KNOCKER/_BRAIN/_VAMPYR) als Tabelle wie die Parteien (Nutzer 10.11.)
const VOELKER=[['VOODOO','Voodoos'],['KNOCKER','Knockers'],['BRAIN','Brains'],['VAMPYR','Vampyre']];
const PAKET=['keins','einfach','gut','profi'];
function volkTabelle(m,mitK){const id=esc(m.id);const defs=m.einstellungen_def;const sp=[];const P=S.parteien||{};
 defs.forEach(e=>{const t=VOELKER.find(v=>e.id.endsWith('_'+v[0]));if(t){const k=e.id.slice(0,-t[0].length-1);if(!sp.find(x=>x.k==k))sp.push({k:k,name:(e.name||k).replace(/^[^:]*:\s*/,'').replace(/\s*\(.*\)\s*$/,''),text:e.text||''})}});
 if(!sp.length)return '';
 let h='<div style="overflow-x:auto;margin:6px 0"><table class="klein" style="border-collapse:collapse"><tr><th style="text-align:left;padding:2px 6px">Volk</th>'+sp.map(x=>'<th style="text-align:left;padding:2px 6px" title="'+esc(x.text)+'">'+esc(x.name)+(x.text?' ⓘ':'')+'</th>').join('')+(mitK?['geburten','hoechstzahl'].map(k=>'<th style="text-align:left;padding:2px 6px"'+(PT[k]?' title="'+esc(PT[k])+'"':'')+'>'+PN[k]+(PT[k]?' ⓘ':'')+'</th>').join(''):'')+'</tr>';
 VOELKER.forEach(([V,nm],vi)=>{const ki='k'+(vi+1),ke=P[ki]||{};h+='<tr style="border-top:1px solid var(--rand)"><td style="padding:2px 6px">'+nm+'</td>'+sp.map(x=>{const e=defs.find(d=>d.id==x.k+'_'+V);if(!e)return '<td></td>';const v=m.einstellungen[e.id];const dis=m.umwandelbar?'':'disabled';
   if(/^(WERKZEUG|WAFFEN)$/.test(x.k))return '<td style="padding:2px 4px"><select '+dis+' title="'+esc(e.text||'')+'" onchange="modEinst(\''+id+'\',\''+esc(e.id)+'\',+this.value)">'+PAKET.map((p,i)=>'<option value="'+i+'"'+(+v==i?' selected':'')+'>'+p+'</option>').join('')+'</select></td>';
   if(e.typ=='bool')return '<td style="padding:2px 4px"><input type="checkbox" '+(v?'checked':'')+' '+dis+' onchange="modEinst(\''+id+'\',\''+esc(e.id)+'\',this.checked)"></td>';
   return '<td style="padding:2px 4px"><input type="number" style="width:64px;padding:2px 4px" value="'+esc(v)+'" min="'+esc(e.min??'')+'" max="'+esc(e.max??'')+'" '+dis+' title="'+esc(e.text||'')+'" onchange="modEinst(\''+id+'\',\''+esc(e.id)+'\',+this.value)"></td>'}).join('')
   +(mitK?['geburten','hoechstzahl'].map(k=>'<td style="padding:2px 4px"><select style="padding:2px 4px" onchange="parteiSetzen(\''+ki+'\',\''+k+'\',this.value)">'+PF[k].map(v=>'<option value="'+v+'"'+((ke[k]||'original')==v?' selected':'')+'>'+optText(k,v)+'</option>').join('')+'</select></td>').join(''):'')+'</tr>'});
 return h+'</table></div>'}
// 29.11. (Nutzerwunsch T2-17): Waffenkammer - eine Zeile je Gegenstand, Originalwert neben jedem Feld, Knopf "Originalwerte", hoechstens dre_max_neu zusaetzliche
const WK_MAT=[['MP','Pilz'],['MS','Stein'],['ME','Eisen'],['MK','Kohle'],['MG','Gold'],['MX','Kristall'],['MH','Hamster']];
function wkOrig(e){return (e&&e.original!==undefined&&e.original!==null)?e.original:null}
function wkNeuAn(m){return (m.dre_zeilen||[]).filter(z=>!z.original_herstellbar&&m.einstellungen['AN_'+z.K]).length}
function waffenTabelle(m){if(m.dre_tabelle!='waffenkammer')return '';const id=esc(m.id);const defs={};m.einstellungen_def.forEach(e=>defs[e.id]=e);const dis=m.umwandelbar?'':'disabled';
 const o=v=>'<span class="klein" style="opacity:.6">'+(v===null?'–':esc(v))+'</span>';
 const gebName=(e,v)=>{const x=(e.optionen||[]).find(q=>q.wert==v);return x?x.name:'–'};
 let h='<div class="reihe" style="margin:6px 0"><button type="button" class="klein" '+dis+' onclick="wkOriginal(\''+id+'\')" title="Alle Felder auf die Werte des Original-Spiels; Gegenstände, die im Original nicht herstellbar sind, werden ausgeschaltet">Originalwerte</button> <span class="klein">Zusätzlich an: <b>'+wkNeuAn(m)+'</b> von höchstens '+(m.dre_max_neu||25)+' (Platz für Spielstand-Attribute) · grau = Originalwert</span></div>'
  +'<div class="klein" style="margin:4px 0 8px;padding:6px 10px;border:1px solid #c9a227;border-radius:6px">⚠ <b>Vor einer Kampagne festlegen und erst beim Start einer neuen Kampagne ändern.</b> Jeder zusätzlich eingeschaltete Gegenstand bekommt zwei Spielstand-Werte (Bauplan und Erfindungsfortschritt), nummeriert in der Reihenfolge der eingeschalteten Gegenstände. Schaltest du mitten in einer Kampagne etwas ein oder aus, verrutschen diese Nummern: Erfindungsfortschritte werden vertauscht oder gehen verloren. Original-Gegenstände betrifft das nicht. Höchstens '+(m.dre_max_neu||25)+' zusätzliche Gegenstände (512 Werte je Objekt, das Spiel belegt schon 459).</div>';
 h+='<div style="overflow-x:auto;margin:4px 0"><table class="klein" style="border-collapse:collapse"><tr><th style="text-align:left;padding:2px 6px">an</th><th style="text-align:left;padding:2px 6px">Gegenstand</th><th style="text-align:left;padding:2px 6px">Gebäude</th><th style="text-align:left;padding:2px 6px" title="Mindest-Kampffertigkeit in Prozent">Min %</th><th style="text-align:left;padding:2px 6px" title="Angriff bzw. Abwehr ×100 (Schwert 100)">Wert</th>'+WK_MAT.map(x=>'<th style="text-align:left;padding:2px 4px">'+x[1]+'</th>').join('')+'</tr>';
 let gr='';(m.dre_zeilen||[]).forEach(z=>{const K=z.K;if(z.gruppe!=gr){gr=z.gruppe;h+='<tr><td colspan="12" style="padding:6px 6px 2px;font-weight:bold">'+esc(gr)+'</td></tr>'}
  const an=m.einstellungen['AN_'+K];const eg=defs['GEB_'+K];const gv=m.einstellungen['GEB_'+K];
  const num=(k,w)=>{const e=defs[k];if(!e)return '<td></td>';const v=m.einstellungen[k];return '<td style="padding:1px 3px;white-space:nowrap"><input type="number" style="width:'+w+'px;padding:1px 3px" value="'+esc(v)+'" min="'+esc(e.min??'')+'" max="'+esc(e.max??'')+'" '+dis+' onchange="modEinst(\''+id+'\',\''+esc(k)+'\',+this.value)"> '+o(wkOrig(e))+'</td>'};
  h+='<tr style="border-top:1px solid var(--rand)'+(an?'':';opacity:.65')+'"><td style="padding:1px 6px"><input type="checkbox" '+(an?'checked':'')+' '+dis+' onchange="wkAn(\''+id+'\',\''+K+'\',this)"></td><td style="padding:1px 6px" title="'+esc(z.klasse)+'">'+esc(z.name)+(z.original_herstellbar?'':' <span style="opacity:.6">(neu)</span>')+'</td>'
   +'<td style="padding:1px 3px;white-space:nowrap"><select '+dis+' onchange="modEinst(\''+id+'\',\'GEB_'+K+'\',+this.value)">'+(eg.optionen||[]).map(q=>'<option value="'+esc(q.wert)+'"'+(q.wert==gv?' selected':'')+'>'+esc(q.name)+'</option>').join('')+'</select> '+o(wkOrig(eg)===null?null:gebName(eg,wkOrig(eg)))+'</td>'
   +num('MIN_'+K,48)+num('WERT_'+K,58)+WK_MAT.map(x=>num(x[0]+'_'+K,38)).join('')+'</tr>'});
 return h+'</table></div>'}
async function wkAn(id,K,cb){const m=S.mods.find(x=>x.id==id);if(!m)return;const z=(m.dre_zeilen||[]).find(q=>q.K==K);
 if(cb.checked&&z&&!z.original_herstellbar&&wkNeuAn(m)>=(m.dre_max_neu||25)){cb.checked=false;const t='Höchstens '+(m.dre_max_neu||25)+' zusätzliche Gegenstände gleichzeitig – erst einen anderen ausschalten. (Jeder neue Gegenstand braucht 2 der 512 Spielstand-Werte je Objekt; das Spiel belegt schon 459.)';$('erg').innerHTML='<span class="fehler">'+esc(t)+'</span>';alert('Waffenkammer: '+t);return}
 return modEinst(id,'AN_'+K,cb.checked)}
async function wkOriginal(id){const m=S.mods.find(x=>x.id==id);if(!m)return;const w=Object.assign({},m.einstellungen);
 m.einstellungen_def.forEach(e=>{const ov=wkOrig(e);if(e.id.startsWith('AN_'))w[e.id]=!!ov;else if(ov!==null)w[e.id]=ov});
 $('erg').innerHTML='Stelle '+esc(m.name)+' auf die Originalwerte …';const r=await api('/api/mod_einstellung',{id:id,werte:w});if(r.ok){S=r;zeichne();$('erg').innerHTML='<span class="ok">'+esc(m.name)+': Originalwerte übernommen.</span> Zum Einbauen „Anwenden“.'}else $('erg').innerHTML='<span class="fehler">'+esc(r.fehler||'Fehler')+'</span>'}
function einstHtml(m){if(!m.einstellungen_def||!m.einstellungen_def.length)return '';const id=esc(m.id);const istCgs=/ChangeGameSettings/.test(m.id+' '+m.name);
 if(istCgs){const w=m.einstellungen||{};return '<p class="klein" style="margin:4px 0">Werte fest (M5, Nutzer 08.12.) – nicht einstellbar: Alter '+esc(w.MAX_AGE)+', Bevölkerung '+esc(w.POP_SOLL)+', Gehirn '+esc(w.MIN_EXP)+'00/'+esc(w.MAX_EXP)+'00. Das Gehirn stellst du je Platz unter Parteien ein; die Grundwerte bleiben, weil die Zivilisationsstufe (Laune, Kinderwunsch) davon abhängt.</p>'}
 if(m.dre_tabelle=='waffenkammer')return waffenTabelle(m);
 const tab=volkTabelle(m);if(tab){const rest=Object.assign({},m,{einstellungen_def:m.einstellungen_def.filter(e=>!VOELKER.find(v=>e.id.endsWith('_'+v[0])))});return '<p class="klein" style="margin:4px 0">Die Werte je KI-Volk (Ausrüstung, Erfahrung, Mindestwerte, Bevölkerung, Höchstalter, Angriffe) stellst du oben unter <b>Parteien → KI-Völker der Kampagne</b> ein – zusammen mit Geburten und Höchstzahl.</p>'+(rest.einstellungen_def.length?einstHtml(rest):'')}
 return '<div class="reihe" style="margin:4px 0">'+m.einstellungen_def.map(e=>{const v=m.einstellungen[e.id];const t=esc((e.text||'')+(istCgs&&CGS_HINW[e.id]?'\n\n⚠ '+CGS_HINW[e.id]:''));
  if(e.typ=='bool')return `<label class="klein" title="${t}"><input type="checkbox" ${v?'checked':''} ${m.umwandelbar?'':'disabled'} onchange="modEinst('${id}','${esc(e.id)}',this.checked)"> ${esc(e.name||e.id)}</label>`;
  if(e.typ=='select')return `<label class="klein" title="${t}">${esc(e.name||e.id)} <select ${m.umwandelbar?'':'disabled'} onchange="modEinst('${id}','${esc(e.id)}',+this.value)">${e.optionen.map(o=>`<option value="${esc(o.wert)}" ${o.wert==v?'selected':''}>${esc(o.name)}</option>`).join('')}</select></label>`;
  // Nutzer 17.11.: Standardwert immer sichtbar und mit einem Klick wieder einstellbar (bei Mods, deren Standard = Spiel-Original, heißt er „Original“)
  const std=(e.standard===null||e.standard===undefined||e.standard==='')?null:e.standard;const lbl=ORIG_MODS.test(m.id+' '+m.name)?'Original':'Standard';
  const knopf=std===null?'':` <button type="button" class="klein" style="padding:1px 6px${String(v)==String(std)?';opacity:.55':''}" ${m.umwandelbar?'':'disabled'} title="${lbl}wert ${esc(std)} einstellen" onclick="modEinst('${id}','${esc(e.id)}',${+std})">${lbl} ${esc(std)}</button>`;
  return `<label class="klein" title="${t}">${esc(e.name||e.id)} <input type="number" style="width:70px;padding:3px 6px" value="${esc(v)}" min="${esc(e.min??'')}" max="${esc(e.max??'')}" ${m.umwandelbar?'':'disabled'} onchange="modEinst('${id}','${esc(e.id)}',+this.value)">${knopf}</label>`}).join('')+'</div>'}
// Mods, deren Standardwerte die Werte des Original-Spiels sind (Knopf „Original N“ statt „Standard N“)
const ORIG_MODS=/MushroomSettings|ChangeGameSettings|PowerPotion/;
async function modEinst(id,k,v){const m=S.mods.find(x=>x.id==id);if(!m)return;const w=Object.assign({},m.einstellungen,{[k]:v});$('erg').innerHTML='Wandle '+esc(m.name)+' mit neuen Einstellungen um …';
 const r=await api('/api/mod_einstellung',{id:id,werte:w});if(r.ok){S=r;zeichne();$('erg').innerHTML='<span class="ok">'+esc(m.name)+': Einstellungen übernommen.</span> Zum Einbauen „Anwenden“ (alle Mitspieler brauchen dieselben Werte – die Prüfsumme zeigt es).'}else $('erg').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>'}
async function spielstaendeLaden(){const r=await api('/api/spielstaende',{});const s=$('bsave');const a=s.value;s.innerHTML='<option value="">neuester</option>'+(r.liste||[]).map(x=>'<option value="'+esc(x.datei)+'">'+esc(x.name)+' ('+esc(x.zeit)+')</option>').join('');s.value=a}
async function berichtPacken(){$('erg').innerHTML='Packe Fehlerbericht …';const r=await api('/api/bericht_packen',{spielstand:$('bsave').value,notiz:$('bnotiz').value});
 if(!r.ok){$('erg').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>';return}const K=S.kontakt||{};
 $('erg').innerHTML='<span class="ok">Fehlerbericht gepackt</span>'+(r.spielstand?' (Spielstand '+esc(r.spielstand)+')':' (ohne Spielstand)')+':<br><span class="summe">'+esc(r.datei)+'</span>'
  +'<br><button class="haupt" style="margin:6px 6px 6px 0" title="Schickt diese ZIP-Datei an den Fehler-Kanal der Entwickler (Discord). Höchstens ein Bericht je 5 Minuten." onclick="berichtSenden(this)" data-datei="'+esc(r.datei)+'">Bericht senden</button><button style="margin:6px 0" onclick="ordner(\'fehlerberichte\')">Ordner öffnen</button><span id="bsend" class="klein"></span>'
  +'<br><b>So geht es weiter:</b> „Bericht senden“ drücken – oder schick diese ZIP-Datei selbst '+(K.discord?'in unseren <a href="'+esc(K.discord)+'" target="_blank" rel="noopener">Discord</a> (Kanal für Fehler)':'per Discord '+esc(K.text||''))+'.'
  +'<br>Drin sind: dein Spielstand, Pack-Name und Prüfsumme, deine Parteien-Einstellungen, das Hüllen-Protokoll (IP-Adressen, PC- und Benutzernamen unkenntlich), Tcl-Fehlermeldungen, dein Spielername und deine Notiz. Keine Passwörter, keine Konten.'}
async function berichtSenden(b){b.disabled=true;$('bsend').textContent=' Sende …';const r=await api('/api/bericht_senden',{datei:b.dataset.datei});
 if(r.ok)$('bsend').innerHTML=' <span class="ok">Bericht gesendet – danke!</span>';else{$('bsend').innerHTML=' <span class="fehler">'+esc(r.fehler)+'</span>';b.disabled=false}}
async function berichtLaden(f){if(!f)return;$('erg').innerHTML='Lese '+esc(f.name)+' …';const b=new Uint8Array(await f.arrayBuffer());let t='';for(let i=0;i<b.length;i+=0x8000)t+=String.fromCharCode.apply(null,b.subarray(i,i+0x8000));
 const r=await api('/api/bericht_laden',{daten:btoa(t),parteien:$('bpart').checked});$('bdatei').value='';
 if(!r.ok){$('erg').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>';return}
 $('erg').innerHTML='<span class="ok">Bericht vom '+esc(r.zeit)+' eingelesen.</span>'+(r.spielstand?' Spielstand im Lade-Menü: <b>'+esc(r.spielstand)+'</b>.':'')+(r.pack?'<br>Pack „'+esc(r.pack)+'“, Prüfsumme <span class="summe">'+esc(r.pruefsumme)+'</span> – vor dem Laden denselben Pack anwenden.':'')+((r.fehlt||[]).length?'<br><span class="fehler">Fehlt hier: '+esc(r.fehlt.join(', '))+'</span>':'')+(r.parteien?'<br>Parteien übernommen.':'')+(r.notiz?'<br>Notiz: '+esc(r.notiz):'')}
async function packCode(){const r=await api('/api/pack_code',{mods:wahl,name:$('packname').value||(S.aktiv&&S.aktiv.pack)||'Pack',parteien:$('pcpart').checked});if(!r.ok){$('erg').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>';return}
 const t=$('pctext');t.style.display='block';t.value=r.code;t.select();let ok=false;try{await navigator.clipboard.writeText(r.code);ok=true}catch(e){try{ok=document.execCommand('copy')}catch(e2){}}
 $('erg').innerHTML=(ok?'<span class="ok">Pack-Code für „'+esc($('packname').value||(S.aktiv&&S.aktiv.pack)||'Pack')+'“ kopiert</span> ('+r.code.length+' Zeichen, aktuelle Auswahl + Einstellungen)':'Pack-Code steht im Feld unter den Knöpfen – markieren und kopieren (Strg+C).')+(($('pcpart').checked)?' · mit Einstellungen (Parteien, Kampagne zu zweit, Autosave, Startabstand, volle Sicht, Turbo)':'')}
async function packCodePruefen(){const c=$('pceinfeld').value.trim();if(!c){$('pcinfo').textContent='Erst einen Code einfügen.';return}
 const r=await api('/api/pack_code_lesen',{code:c});if(!r.ok){$('pcinfo').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>';return}
 let h='Pack „<b>'+esc(r.name)+'</b>“: '+r.mods.length+' Mods, Prüfsumme beim Absender <span class="summe">'+esc(r.summe||'?')+'</span>'+(r.parteien?', enthält '+(r.spiel?'Einstellungen':'Parteien')+($('pcpart').checked?' (werden übernommen)':' (werden NICHT übernommen – Haken „mit Einstellungen“ setzen)'):'')+'.';
 const ja=v=>v===true?'an':v===false?'aus':Array.isArray(v)?(v[0]?'an':'aus')+', ×'+v[1]:String(v);
 if(r.parteien)h+='<br>Parteien: '+(r.parteien_anders?'<b>anders als hier</b>':'gleich wie hier')+(r.spiel?(r.spiel_diff.length?' · Würde geändert: '+r.spiel_diff.map(d=>esc(d.name)+' '+esc(ja(d.jetzt))+' → <b>'+esc(ja(d.code))+'</b>').join(', '):' · übrige Einstellungen gleich wie hier'):'');
 if(r.fehlt.length)h+='<br><span class="fehler">Fehlt hier: '+esc(r.fehlt.join(', '))+'</span> – Übernehmen geht erst mit diesen Mods.';
 h+=r.diff.length?'<br>Diese Einstellungen würden geändert:'+r.diff.map(d=>'<br>• '+esc(d.mod)+': '+d.werte.map(w=>esc(w.id)+' '+esc(w.jetzt)+' → <b>'+esc(w.code)+'</b>').join(', ')).join(''):'<br>Alle Mod-Einstellungen sind schon gleich.';
 $('pcinfo').innerHTML=h;return r}
async function packCodeEin(){const c=$('pceinfeld').value.trim();const r=await packCodePruefen();if(!r||!r.ok||r.fehlt.length)return;
 $('pcinfo').innerHTML+='<br>Übernehme …';const u=await api('/api/pack_code_uebernehmen',{code:c,parteien:r.parteien&&$('pcpart').checked});
 if(!u.ok){$('pcinfo').innerHTML+='<br><span class="fehler">'+esc(u.fehler)+'</span>';return}
 S=u;wahl=u.mods.slice();$('packname').value=u.name;packSel=u.name;zeichne();
 $('pcinfo').innerHTML='<span class="ok">Übernommen: Auswahl ist jetzt „'+esc(u.name)+'“</span>'+(u.umgewandelt.length?' ('+u.umgewandelt.length+' Mods mit neuen Einstellungen umgewandelt)':'')+(r.parteien&&$('pcpart').checked?', Einstellungen übernommen (wirken sofort)':'')+'. Jetzt rechts oben „Anwenden“ – danach muss die Prüfsumme <span class="summe">'+esc(u.summe||'?')+'</span> lauten.';
 $('erg').innerHTML=$('pcinfo').innerHTML}
/* 11.11.: Arbeitsleiste oben (mind. 0,7 s sichtbar) + kurze Meldung unten für jede Aktion (alles, was in „Ergebnis“ landet) */
let busyN=0,toastT=0,packSel=null;
async function api(p,d){busyN++;$('busy').classList.add('an');const t0=Date.now();
 try{const r=await fetch(p,d?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)}:{});return await r.json()}
 finally{setTimeout(()=>{if(--busyN<=0){busyN=0;$('busy').classList.remove('an')}},Math.max(0,700-(Date.now()-t0)))}}
function toast(h,fehler){const t=$('toast');t.innerHTML=h;t.classList.toggle('fehler',!!fehler);t.classList.add('an');clearTimeout(toastT);toastT=setTimeout(()=>t.classList.remove('an'),fehler?8000:4000)}
function esc(t){return String(t??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
function autoFuellen(){const a=$('auto');if(a.options.length<2)for(let m=2;m<=10;m++)a.add(new Option(m+' min',m));a.value=String(S.autosave||0)
 const c=$('cwzeit');if(c){if(c.options.length<2)for(const m of [10,15,20,30,45,60,90])c.add(new Option(m+' min',m));c.value=String(S.cw_zeit==null?60:S.cw_zeit)}}
async function laufStufe(s){S=await api('/api/laufzeitstufe',{stufe:s});zeichne();$('erg').innerHTML='<span class="ok">Stufe zur Laufzeit: '+(s||'wie die Mod-Einstellungen')+'</span>'}
async function swAnsicht(){const r=await api('/api/schwierigkeit',{aktion:'laden'});if(!r.ok){$('swbrutal').innerHTML=esc(r.fehler||'Fehler');return}let H='';for(const sn of ['schwer','brutal']){if(!(r.stufen||{})[sn])continue;const b=r.stufen[sn];const M=b.mods||{};let h='<h4 style="margin:6px 0 2px">'+(sn=='schwer'?'Schwer':'Brutal')+'</h4><p>'+esc((r.stufen||{})[sn+'_stand']||'')+'</p>';
 const dm=M.DreMonster||{};h+='<table style="border-collapse:collapse;margin-bottom:6px"><tr><th style="text-align:left;padding:2px 6px">Monster</th>'+Object.keys(dm).map(k=>'<th style="text-align:left;padding:2px 6px">'+esc(k.replace(/_/g,' ').toLowerCase())+'</th>').join('')+'</tr><tr><td style="padding:2px 6px">DreMonster</td>'+Object.values(dm).map(v=>'<td style="padding:2px 6px">'+esc(v)+' %</td>').join('')+'</tr></table>';
 const dk=M.DreKampagne||{};const sp=[];Object.keys(dk).forEach(k=>{const t=VOELKER.find(v=>k.endsWith('_'+v[0]));if(t){const kk=k.slice(0,-t[0].length-1);if(!sp.includes(kk))sp.push(kk)}});
 h+='<table style="border-collapse:collapse"><tr><th style="text-align:left;padding:2px 6px">Volk</th>'+sp.map(k=>'<th style="text-align:left;padding:2px 6px">'+esc(k.replace(/_/g,' ').toLowerCase())+'</th>').join('')+'<th style="text-align:left;padding:2px 6px">geburten</th><th style="text-align:left;padding:2px 6px">höchstzahl</th></tr>';
 VOELKER.forEach(([V,nm],vi)=>{const kz=(b.k||{})['k'+(vi+1)]||{};h+='<tr style="border-top:1px solid var(--rand)"><td style="padding:2px 6px">'+nm+'</td>'+sp.map(k=>{const v=dk[k+'_'+V];return '<td style="padding:2px 6px">'+(v===undefined?'':(/^(WERKZEUG|WAFFEN)$/.test(k)?PAKET[+v]||v:(typeof v=='boolean'?(v?'ja':'nein'):esc(v))))+'</td>'}).join('')+'<td style="padding:2px 6px">'+esc(kz.geburten||'original')+'</td><td style="padding:2px 6px">'+esc(kz.hoechstzahl||'original')+'</td></tr>'});
 const rest=Object.keys(dk).filter(k=>!VOELKER.some(v=>k.endsWith('_'+v[0])));if(rest.length)h+='</table><p>Weitere: '+rest.map(k=>esc(k)+' = '+esc(dk[k])).join(', ')+'</p>';else h+='</table>';
 H+=h}
 $('swbrutal').innerHTML=H}
async function swStufe(s){if(!confirm('Custom-Werte im Modmanager auf „'+(s=='brutal'?'wie Brutal':s=='schwer'?'wie Schwer':'wie Original')+'“ setzen? Danach „Anwenden“ drücken (auch beim Mitspieler dieselbe Prüfsumme). In der Lobby dann „Custom“ wählen.'))return;const r=await api('/api/schwierigkeit',{stufe:s});if(r.ok){S=r;zeichne();$('erg').innerHTML='<span class="ok">Schwierigkeit „'+esc(s)+'“ eingestellt.</span> Zum Einbauen „Anwenden“.'}else $('erg').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>'}
async function swSpeichern(s){const r=await api('/api/schwierigkeit',{stufe:s,aktion:'speichern'});toast(r.ok?'Aktuelle Einstellungen als „'+esc(s)+'“ gespeichert. '+esc(r.hinweis||''):esc(r.fehler),!r.ok)}
async function koopSetzen(an){S=await api('/api/koop',{an:an});zeichne();$('erg').innerHTML='<span class="ok">Kampagne zu zweit: '+(an?'an (auch beim Mitspieler einschalten)':'aus')+'</span>'}
async function beitreten(){const z=($('hosts').value.split('\n').map(x=>x.trim()).filter(x=>x&&!x.startsWith('#'))[0]||'').split(/[ =]/)[0];$('btstand').textContent='Beitreten zu '+(z||'(Adressen aus der Datei)')+' …';const r=await api('/api/beitreten',{ziel:z});$('btstand').textContent=(r.ok?'':'Kein Kontakt zum Spiel (läuft Diggles im Hauptmenü?) ')+(r.stand||r.erg||'')}
async function originalZustand(){if(!confirm('Spiel in den Originalzustand setzen?\n\n• Alle Mods und die Hülle werden entfernt (Original-Dateien zurück, hinzugefügte Dateien gelöscht).\n• Schalter- und Protokolldateien (diggles_re_…) kommen in eine Sicherung neben dem Modmanager; Parteien, Spielername und Einstellungen bleiben.\n• Spielstände bleiben erhalten.\n\nDiggles muss beendet sein.'))return;$('erg').textContent='Stelle den Originalzustand her …';const r=await api('/api/originalzustand',{});S=r;zeichne();$('erg').innerHTML='<span class="ok">Originalzustand: '+r.zurueck+' Dateien zurückgesetzt, '+r.geloescht+' hinzugefügte gelöscht, '+r.verschoben+' Schalter-/Protokolldateien gesichert'+(r.rest&&r.rest.length?' – <b>Achtung: '+r.rest.length+' Dateien nicht zurückgesetzt</b>':' – Prüfung ok')+(r.sicherung?' ('+esc(r.sicherung)+')':'')+'. Spielstände sind unverändert.</span><br><span class="klein">Ganz sicher gehen: in Steam Rechtsklick auf Diggles → Eigenschaften → Installierte Dateien → „Dateien auf Fehler überprüfen“.</span>'}
async function standardWerte(){if(!confirm('Alle Mod-Einstellungen des angewendeten Packs und die Parteien-Werte auf die Standardwerte setzen?\n(Danach „Anwenden“; Spielstände bleiben unberührt.)'))return;$('erg').textContent='Setze Standardwerte …';const r=await api('/api/standard_wiederherstellen',{});S=r;zeichne();$('erg').innerHTML=(r.fehler&&r.fehler.length?'<span class="fehler">Fehler: '+esc(r.fehler.join('; '))+'</span><br>':'')+'<span class="ok">Standardwerte gesetzt'+(r.geaendert&&r.geaendert.length?' ('+esc(r.geaendert.join(', '))+')':' (Mods waren schon auf Standard)')+', Parteien auf Vorgabe. Jetzt „Anwenden“.</span>'}
async function spielername(){S=await api('/api/spielername',{name:$('spname').value});zeichne();$('erg').innerHTML='<span class="ok">Spielername gespeichert'+(S.spielername_lobby?' – in der Lobby: „'+esc(S.spielername_lobby)+'“':'')+' – wirkt beim nächsten Start von Diggles</span>'}
async function hostsSpeichern(){S=await api('/api/hosts',{text:$('hosts').value});zeichne();$('erg').innerHTML='<span class="ok">Mitspieler-Liste gespeichert – Diggles liest sie, sobald die Spieleliste offen ist</span>'}
let NETZ=null;
async function netzLaden(){try{const r=await fetch('/api/netz');NETZ=await r.json();const t=[];if(NETZ.heimnetz.length)t.push('Heimnetz '+NETZ.heimnetz.map(esc).join(', '));if(NETZ.tailscale.ich)t.push('Internet (Tailscale) '+esc(NETZ.tailscale.ich)+(NETZ.tailscale.name?' – Gerät „'+esc(NETZ.tailscale.name)+'“':''));else t.push(NETZ.tailscale.da?'Tailscale installiert, aber nicht verbunden':'Tailscale nicht installiert (nur für Internet nötig)');$('eigeneadr').innerHTML=t.join(' · ')}catch(e){$('eigeneadr').textContent='nicht ermittelbar'}}
async function tsGeraete(){await netzLaden();const g=(NETZ&&NETZ.tailscale.geraete)||[];if(!g.length){$('tsliste').innerHTML=NETZ&&NETZ.tailscale.da?'Keine anderen Geräte in deinem Tailscale – der Host muss dir seinen PC freigeben („Share“).':'Tailscale ist hier nicht installiert.';return}
$('tsliste').innerHTML=g.map((x,i)=>'<label style="display:block"><input type="checkbox" id="tsg'+i+'"'+(x.online?' checked':'')+'> '+esc(x.name)+' – '+esc(x.ip)+(x.online?'':' (offline)')+'</label>').join('')+'<button onclick="tsUebernehmen()">Ausgewählte in die Liste</button>'}
function tsUebernehmen(){const g=NETZ.tailscale.geraete;const z=$('hosts').value.split('\n').map(x=>x.trim()).filter(x=>x);g.forEach((x,i)=>{if($('tsg'+i).checked&&!z.some(l=>l.split(/[ #]/)[0]===x.ip))z.push(x.ip+' # '+x.name)});$('hosts').value=z.join('\n');$('tsliste').innerHTML='Übernommen – jetzt „Liste speichern“.'}
async function verbindungPruefen(){const z=$('hosts').value.split('\n').map(x=>x.trim()).filter(x=>x&&!x.startsWith('#'));if(!z.length){$('vbstand').textContent='Liste ist leer.';return}$('vbstand').textContent='Prüfe '+z.length+' Adresse(n) …';const r=await api('/api/verbindung',{ziele:z});$('vbstand').innerHTML=r.erg.map(x=>'<div class="'+(x.ok?'ok':'fehler')+'">'+esc(x.ziel)+': '+esc(x.text)+'</div>').join('')}
async function ordner(w){const r=await api('/api/ordner',{was:w});$('erg').innerHTML=r.ok?'<span class="ok">Geöffnet: '+esc(r.pfad)+'</span>':'<span class="fehler">'+esc(r.fehler)+'</span>'}
async function cwZeit(v){S=await api('/api/cw_zeit',{minuten:+v});zeichne();$('erg').innerHTML='<span class="ok">Rundenzeit Geiselmodus: '+(+v?v+' min':'aus')+'</span>'}
async function autosave(v){S=await api('/api/autosave',{minuten:+v});zeichne();$('erg').innerHTML='<span class="ok">Autosave: '+(+v?v+' min':'aus')+'</span>'}
async function abstand(v){S=await api('/api/abstand',{faktor:v});zeichne();$('erg').innerHTML='<span class="ok">Startabstand gespeichert</span>'}
async function turbo(){S=await api('/api/turbo',{scrollen:$('tscroll').checked,max:+$('tmax').value});zeichne();$('erg').innerHTML='<span class="ok">Turbo: Scrollen '+($('tscroll').checked?'an':'aus')+', bis ×'+$('tmax').value+'</span>'}
async function marken(v){S=await api('/api/marken',{wert:+v});zeichne();$('erg').innerHTML='<span class="ok">Grab-Marken des Mitspielers: '+({0:'aus',1:'blau',2:'wie eigene'}[+v])+'</span>'}
async function lokalSetze(datei,an){S=await api('/api/lokal',{datei:datei,an:an});zeichne();$('erg').innerHTML='<span class="ok">'+esc(an?'Eingeschaltet (nur dieser PC)':'Ausgeschaltet (nur dieser PC)')+'</span>'}
async function seqkamera(an){S=await api('/api/seqkamera',{an:an});zeichne();$('erg').innerHTML='<span class="ok">Host-Sequenzen mitschauen '+(an?'an':'aus')+'</span>'}
async function seqton(an){S=await api('/api/seqton',{an:an});zeichne();$('erg').innerHTML='<span class="ok">Ton der Host-Sequenzen '+(an?'an':'aus')+'</span>'}
async function hoehlen(an){S=await api('/api/hoehlen',{an:an});zeichne();$('erg').innerHTML='<span class="ok">Mehr Zufallshöhlen '+(an?'an':'aus')+'</span>'}
const HZ_NAMEN=['Urwald','Schwefel/Metall','Kristall','Lava'],HZ_STUFEN=['keine','Original','Original','Original','Original','wenig'],HZ_WAHL=[[0,'keine'],[5,'wenig'],[2,'Original']];
function hzZeichnen(){const st=S.hoehlen_stufen||[2,2,2,2];const el=$('hzst');if(!el||document.activeElement&&document.activeElement.className==='hzsel')return;
 el.innerHTML=HZ_NAMEN.map((n,i)=>n+' <select class="hzsel" onchange="hzSetzen()">'+HZ_WAHL.map(([v,t])=>'<option value="'+v+'"'+(((st[i]>=1&&st[i]<=4)?2:st[i])==v?' selected':'')+'>'+t+'</option>').join('')+'</select>').join(' &nbsp; ')}
async function hzSetzen(){const st=[...document.querySelectorAll('.hzsel')].map(e=>+e.value);S=await api('/api/hoehlen_stufen',{stufen:st});zeichne();$('erg').innerHTML='<span class="ok">Zufallshöhlen: '+st.map((v,i)=>HZ_NAMEN[i]+' '+HZ_STUFEN[v]).join(', ')+'</span>'}
async function glaetten(an){S=await api('/api/glaetten',{an:an});zeichne();$('erg').innerHTML='<span class="ok">Glättung '+(an?'an':'aus')+'</span>'}
async function volleSicht(an){S=await api('/api/volle_sicht',{an:an});zeichne();$('erg').innerHTML='<span class="ok">Volle Sicht '+(an?'an':'aus')+'</span>'}
const PF={stil:['auto','ausgewogen','voodoo','knocker','brain','vampyr'],haltung:['normal','aggressiv','defensiv'],ausbreitung:['normal','schnell','sehr_schnell'],ki_ausbau:['ziel','original'],nahrungsdrang:['normal','gering','aus'],feuerstellen:['auto','1','2','3','4','5','6'],ki_hilfe:['aus','leicht','stark'],ki_grabhilfe:['aus','normal','stark'],ki_arbeit:['1_2','2_3','3_4'],ki_training:['original','2','5','10','20'],zwerge:['0','1','2','3','4','5','6','7','8','9','10','12','15','20','25'],werkzeug:['keine','einfach','gut','profi'],waffen:['keine','einfach','gut','profi'],erfahrung:['0','5','10','15','25'],lebensdauer:['50','75','100','125','150','200','300','400','500','1000'],geburten:['original','1','2','3','4','5','6','8','10','12','15','20','25','30'],hoechstzahl:['original','5','8','10','12','15','20','25','30','40','50','60','80','100','120','150','200'],mindest_laune:['0','20','30','40','50','60','70','80'],mindest_wach:['0','20','30','40','50','60','70','80'],mindest_nahrung:['0','20','30','40','50','60','70','80'],baby_klau:['original','neu'],funde:['zivilisation','welt'],fund_kristall:['5','10','15','20','25','30','40','50','60','80','100'],ki_trupp:['original','3','5','8','12','20'],ki_angriff:['original','nie','60','40','20','10'],ki_ersatz:['aus','an'],ki_truppwahl:['original','erfahren'],ki_angriffsgang:['aus','an'],ki_nachsetzen:['an','aus'],ki_platz:['neu','original'],ki_rueckbau:['an','aus']};
const VOLK=['lebensdauer','geburten','hoechstzahl','mindest_laune','mindest_wach','mindest_nahrung','baby_klau','funde','fund_kristall'];const KAMPF=['ki_trupp','ki_angriff','ki_ersatz','ki_truppwahl','ki_angriffsgang','ki_nachsetzen'];
const PSTD={lebensdauer:'100',fund_kristall:'20'};const pstd=k=>PSTD[k]||PF[k][0];
function cgsW(k,d){const m=cgs();return m?+((m.einstellungen||{})[k]||d):d}
function optText(k,v){if(k=='ki_trupp')return v=='original'?'Original':v+' Zwerge';if(k=='ki_angriff')return v=='original'?'Original':v=='nie'?'nie':'alle '+v+' min';if(k=='lebensdauer')return v+'% · '+Math.round(cgsW('MAX_AGE',24)*v/100)+' T.';if(k=='geburten')return v=='original'?'Original':v+' je Std.';if(k=='hoechstzahl')return v=='original'?'Original (7–22)':'höchstens '+v;if(k.startsWith('mindest_'))return v=='0'?'aus':v+' %';if(k=='funde')return v=='welt'?'nach Welt (Original-Kampagne)':'nach Zivilisationsstufe';if(k=='fund_kristall')return v+' % Kristallerz';if(k=='baby_klau')return v=='neu'?'neu anfangen (0, Start-Gehirn)':'Werte behalten (Original)';if(k=='ki_ausbau')return v=='ziel'?'Ziel (Ausrüstung)':'Original';if(k=='ki_arbeit')return {'1_2':'½ (Original)','2_3':'⅔','3_4':'¾'}[v]||v;if(k=='ausbreitung')return v=='sehr_schnell'?'sehr schnell':v;return v}
const PT={nahrungsdrang:'Nur KI: wie stark die KI Nahrung herstellt.\n• normal = Original: Bedarf wächst mit jedem Zwerg; hungern viele, stellt sie NUR noch Nahrung her (große Völker bauen dann kaum).\n• gering = ein Drittel der Nahrungsaufträge, Vorrang höchstens 0,8, kein Nur-Nahrung-Modus.\n• aus = gar keine Nahrungsaufträge (nur 1 Farm für Hamster/Pilze).\n\ngering und aus NUR zusammen mit Mindest-Nahrung (ab 40 % hungert niemand) – sonst verhungert die KI. Mindest-Nahrung: Knopf „Erfahrung & Volk“ rechts in dieser Zeile → Volk. Nur Mehrspieler.',
 feuerstellen:'Nur KI: höchstens so viele Feuerstellen baut die KI. Feuerstellen kochen, stellen aber auch die ersten Gebäude her und kosten Bauplatz.\n• auto = 2 + Zwerge/25 (8 Zwerge: 1, 30: 3, 66: 4; Original: ein Fünftel der Zwerge, bei 61 Zwergen 12).\n• 1 reicht, wenn Mindest-Nahrung hoch genug ist (ab 40 %) – dann zusammen mit KI-Nahrung „gering“ oder „aus“.\nMit einer Küche immer 1. Nur Mehrspieler.',
 ki_ausbau:'Nur KI: was die KI baut.\n• Ziel (Standard) = gezielt zur besten Ausrüstung: jeder Zwerg Lichtschwert, Kristallschild, Kristallstrahl und Hoverboard, dazu 2 Dojos. Nur die dafür nötigen Gebäude, jedes einmal; Farmen und Energie (Laufrad, Dampfmaschine, Reaktor) höchstens 3, in Energie-Reichweite gestellt; Hauklotz und Steinmetz zuerst. Bar, Brauerei, Tischlerei, Theater usw. entfallen – Laune/Nahrung über die Mindestwerte (Volk).\n• Original = Wunschliste des Originals (alle Gebäude, keine Energie – Schmelze, Sägewerk usw. arbeiten dann nie) mit unseren Fehlerkorrekturen.\nNur Mehrspieler; die Kampagnen-KI bleibt beim Original.',
 ki_hilfe:'Nur KI, nur Ziel-Ausbau: Notfall-Hilfe, wenn die KI festhängt.\n• aus (Standard) = keine Hilfe, Erfahrung wächst wie im Original (die KI mogelt dort schon: +0,1 % Erfahrung je ~40 s für eine Erfindung, die sonst niemand kann).\n• leicht = hängt das nächste Gebäude 10 Spielminuten an fehlendem Material, legt die KI dessen Materialliste einmal neben die Werkstatt; Erfahrungs-Mogelei 5× so schnell.\n• stark = schon nach 5 Minuten, Erfahrungs-Mogelei 20× so schnell.\n• Notfall-Kiste: kommt die KI gar nicht weiter (kein Ziel-Gebäude neu), bekommt sie die fertige Kiste des nächsten Gebäudes – leicht nach 20, stark nach 10 Spielminuten.\nJede Hilfe steht im KI-Protokoll des Inspektors. Nur Mehrspieler.',
 ki_platz:'Nur KI: wo neue Gebäude hinkommen.\n• neu (Standard) = an den Höhlenrand, echte Gebäudemaße (nichts ineinander), ein zweites gleiches Gebäude direkt daneben, Energiegebäude verteilt (Reichweite).\n• original = Höhlenrand und „zweites daneben“ aus (Schutz gegen Überlappen und Abstand der Energiegebäude bleiben).',
 ki_rueckbau:'Nur KI: Zwischenstufen (Hauklotz, Schreinerei, Schmiede, Sägewerk, Waffenschmiede) werden verwertet, sobald ihre Folgegebäude stehen; fehlt später etwas, baut die KI es neu.\n• an (Standard) / aus = nichts zurückbauen (auch keine Energiegebäude). Wirkt nur bei KI-Ausbau „Ziel“.',
ki_training:'Faktor für die Kampferfahrung je Trainingseinheit im Dojo (Original: +0,002 je Einheit – ein Zwerg braucht dann Hunderte Einheiten).\n• original = wie das Spiel.\n• 2 / 5 / 10 / 20 = so viel mehr je Einheit.\nGilt für alle Zwerge dieses Platzes (auch Menschen). Die KI schickt seit v20 freie Zwerge selbst ins Dojo. Nur Mehrspieler.',
 ki_trupp:'Nur KI: wie viele Zwerge die KI auf einen Angriff schickt (Kampftrupp).\n• original = nach Volk und Haltung (1–4, aggressiv +2).\n• 3 / 5 / 8 / 12 / 20 Zwerge. Es gehen nur Zwerge mit Waffe/Schild und genug Lebenspunkten mit.',
 ki_angriff:'Nur KI: wie oft die KI einen Kampftrupp losschickt (Spielminuten).\n• original = nach Volk/Haltung (40–120 min; defensiv: nie).\n• nie = keine Angriffe.\n• 60 / 40 / 20 / 10 = alle so viele Spielminuten (schaltet Angriffe auch bei Haltung „defensiv“ ein).',
 ki_ersatz:'Nur KI, Schummelei: fällt ein Angreifer, steht 60 Spielsekunden später zu Hause ein neuer Zwerg mit derselben Ausrüstung und Kampferfahrung.\n• aus = wie das Spiel.\n• an = die KI verliert durch abgewehrte Angriffe keine Zwerge – besiegen kann man sie nur, wenn man ihre Basis angreift.',
 ki_truppwahl:'Nur KI: wer in den Kampftrupp kommt.\n• original = beste Waffe + Schild × Lebenspunkte.\n• erfahren = dieselbe Mindestschwelle, aber die Zwerge mit der meisten Kampferfahrung (Dojo-Training) zuerst.',
 ki_nachsetzen:'Nur KI: was ein Kampftrupp nach dem Sieg tut.\n• an (Standard) = weiter zu den übrigen Zwergen (60 Felder), dann einmal zur Feuerstelle, dann heim – mit Kontrolle des Heimwegs; fremde Türen (Partei im Krieg) im Weg werden angegriffen.\n• aus = wie das Spiel: nur 20 Felder weitersuchen, ein Heimbefehl.',
 ki_angriffsgang:'Nur KI: kommt ein Kampftrupp nicht an (Basen nicht durch Gänge verbunden – der Angriff läuft ins Leere), markiert die KI einen Gang Richtung Ziel (bis 30 Felder, bei Höhenunterschied ein Schacht; an unzerstörbarem Fels sucht sie eine Spalte daneben) und gräbt ihn mit ihren Zwergen.\n• aus (Standard) = wie das Spiel: die KI greift nur an, was sie erreichen kann.\n• an = die KI gräbt sich mit der Zeit zu ihren Gegnern durch (auch zu dir).',
 ki_grabhilfe:'Nur KI, nur Ziel-Ausbau – Schummelei gegen den häufigsten Engpass (kein Bauplatz, Höhle noch nicht fertig gegraben):\n• aus (Standard) = Zwerge graben selbst wie bisher.\n• normal = wartet ein Gebäude länger als 2 Spielminuten auf einen Platz, gräbt die KI ihr laufendes Grabfeld selbst frei (8 Grabschritte je KI-Takt, eine Höhle braucht etwa 150).\n• stark = schon nach 30 s, das ganze Feld auf einmal.\nSteht als „Grabhilfe“ im KI-Protokoll. Nur Mehrspieler.',
 ki_arbeit:'Nur KI: Anteil der Arbeitszeit je Schicht. Original ½ (6 von 12 Stunden), der Rest ist Freizeit (essen, schlafen, Laune, Partnersuche).\n• ⅔ = 8 Stunden, ¾ = 9 Stunden Arbeit.\nMehr Arbeit = schnellerer Aufbau, aber weniger Freizeit: Laune/Wachheit/Nahrung sinken eher (mit Mindestwerten unkritisch) und es gibt vermutlich weniger Kinder (Vermehrung nur in der Freizeit) – ggf. Bevölkerungsziel erhöhen. Wirkt ab der nächsten Schichtplanung (alle ~10 min). Nur Mehrspieler.',
 stil:'Nur KI: Spielweise. „auto“ = nach dem in der Lobby gewählten Volk (Wiggle = ausgewogen). Jeder Stil des Originals legt Lieblingswaffen, Größe und Abstand der Überfälle, Grabtempo und schon erfundene Dinge fest (z. B. knocker gräbt schnell, voodoo langsam).',
 haltung:'Nur KI:\n• aggressiv = Krieg von Beginn an, Überfälle mit 2 Zwergen mehr und öfter (Abstand × 0,6), Rückzug erst bei 25 % Lebenspunkten.\n• defensiv = kein Krieg, Überfälle selten (Abstand × 2) und nur mit 1 Zwerg, Verteidigungsradius +10.\n• normal = wie der Stil.',
 ausbreitung:'Nur KI: wie schnell die KI gräbt. „schnell“/„sehr schnell“ = neue Grabfelder doppelt bzw. dreimal so oft, mehr Helfer am Grabfeld (normal 2, schnell 4, sehr schnell 6), Höhlen stärker bevorzugt (Bauplatz für Gebäude).',
 zwerge:'Zusätzliche Startzwerge zu den Lobby-„Dwarves“ dieses Platzes – für KI und Menschen (z. B. als Ausgleich). Jede Startform hat nur 10 Startpunkte; weitere Zwerge erscheinen daneben. Nur Mehrspieler.',
 werkzeug:'Werkzeugpaket für JEDEN Startzwerg dieses Platzes:\n• einfach = Holzkiepe + Reithamster\n• gut = große Holzkiepe + Reithamster + Presslufthammer\n• profi = große Holzkiepe + Hoverboard + Kristallstrahl\nWas nicht mehr ins Inventar passt, entfällt. Für KI und Menschen, nur Mehrspieler.',
 waffen:'Waffenpaket für JEDEN Startzwerg dieses Platzes:\n• einfach = Keule + Schild + Steinschleuder\n• gut = Schwert + Metallschild + Pfeil und Bogen\n• profi = Lichtschwert + Kristallschild + Büchse\ngut und profi setzen und halten die nötige Kampf-Erfahrung mit 2 Punkten Puffer (gut: Schwert 9, Abwehr 5, Fernkampf 6 %; profi: Zweihänder 14, Abwehr 8, Fernkampf 12 %) – sonst wären die Waffen unbenutzbar. Für KI und Menschen, nur Mehrspieler.',funde:'Welche Rohstoffe Zwerge dieses Volks beim Graben finden (4 % je gegrabener Zelle, Mod DroppingResources):\n• nach Zivilisationsstufe (Standard) = Stufe 0–3 aus der Zivilisationsstufe des Volks (×10): 0 nur Stein · 1 + Eisenerz/Kohle · 2 + Golderz · 3 + Kristallerz (20 %). Ohne die Laune-Halbierung des Laune-Mods – die gilt nur für die Laune.\n• nach Welt = wie die Original-Kampagne: Urwald nur Stein, danach Eisenerz/Kohle, nach der Titanic-Pumpe Golderz, ab der Kristallwelt Kristallerz. Nur in der Kampagne, im freien Spiel gilt immer die Zivilisationsstufe.',fund_kristall:'Nur bei „Funde beim Graben: nach Welt“: Anteil Kristallerz an den Funden in der höchsten Stufe (Kristallwelt). Original 20 %; die übrigen Sorten (Stein 30, Eisenerz 15, Kohle 25, Golderz 10) werden anteilig kleiner.',baby_klau:'Babys, die Zwerge dieses Platzes einem anderen Volk weggenommen haben (Baby anklicken und „mitnehmen“), werden erwachsen mit …\n• Werte behalten (Original) = den geerbten Werten der echten Eltern (Fertigkeiten 40 % der Elternsumme, Gehirn = größeres Elterngehirn + 50). Von starken KI-Völkern (z. B. Knocker in der Kampagne) also sehr gute Werte.\n• neu anfangen = alle Fertigkeiten 0 und Gehirngröße wie ein neuer eigener Zwerg (Spielstandard bzw. ChangeGameSettings „Minimale Erfahrung“, z. B. 300).\nGilt beim Erwachsenwerden; schon erwachsene Zwerge bleiben, wie sie sind. KI-Ausrüstung bekommen geklaute Babys nie. Mehrspieler und Kampagne (Host/Gast).',mindest_nahrung:'Die Nahrung (Sättigung) der Zwerge dieses Platzes fällt nie unter diesen Wert. Unter 40 % verlieren Zwerge Laune und gehen bevorzugt essen, unter 20 % verlieren sie Lebenspunkte (Verhungern). Ab 40 hungern sie nie – sie essen trotzdem, wenn sie Essen finden. Nur Mehrspieler.',
 geburten:'Geburtenrate dieses Platzes: so viele Zwerge kommen je Spielstunde höchstens dazu (ab Spielbeginn bzw. ab der ersten Geburt nach dem Laden gerechnet; gestorbene werden ersetzt), bis die Höchstzahl erreicht ist. „Original“ = wie im Spiel: Kinder je nach Abstand zum Ziel des Spiels. Kinder brauchen weiterhin Paare, Freizeit, Laune, Nahrung und Gesundheit – die Rate ist eine Obergrenze, keine Garantie (bei viel Arbeitszeit kann es langsamer gehen). Nur Mehrspieler.',
 mindest_laune:'Die Laune der Zwerge dieses Platzes (auch Kinder) fällt nie unter diesen Wert. Zwerge streiken, wenn ihre Laune minus ein Zehntel des Volks-Durchschnitts unter 0,2 fällt (etwa 25–30 %) – ab 30 streiken sie praktisch nie. Starker Hebel für eine KI. Nur Mehrspieler (für alle Völker: DreLaune „Mindest-Laune“).',
 mindest_wach:'Die Wachheit (Gegenteil von Müdigkeit) fällt nie unter diesen Wert. Unter 40 % gehen Zwerge schlafen, arbeiten langsamer und verlieren Laune, unter 10 % verlieren sie Lebenspunkte. Ab 40 schlafen sie nur noch freiwillig (in der Freizeit). Nur Mehrspieler.',lebensdauer:'Lebensdauer der Zwerge dieses Platzes (auch Kinder): Für sie läuft das Alter langsamer bzw. schneller – alt werden, Ende der Fruchtbarkeit (2 Tage vor Schluss) und Tod durch Alter verschieben sich mit. Normal 24 Tage (1 Tag = 30 Spielminuten). Mit ChangeGameSettings wirkt der Prozentwert auf dessen „Maximales Alter“ (z. B. 30 Tage × 150 % = 45 Tage). Nur Mehrspieler.',
 hoechstzahl:'Höchstzahl der Zwerge dieses Platzes (inkl. Babys und Schwangerschaften). „Original“ = Ziel des Spiels: 7 bis 22 Zwerge je nach Zivilisationsstufe (mit ChangeGameSettings: × Maximale Population/22). Mit Geburtenrate „Original“ wird eine gesetzte Höchstzahl zum Ziel (das Volk wächst im Tempo des Spiels dorthin). Nur Mehrspieler.'};
const HIRN_TIP='Gehirngröße in % (100 = normaler Zwerg) = wie viel Erfahrung ein Zwerg insgesamt behalten kann.\n\nSTART: Gehirngröße der Startzwerge dieses Platzes.\n• Leer (auto) = Spielstandard 100 bzw. „Minimale Erfahrung“ von ChangeGameSettings (CGS).\n• Eine Zahl ERSETZT diesen Wert (keine Addition, auch nach unten). Gemessen mit CGS 3/5: 200 → 200, leer → 300, 450 → 450, 900 → 500.\n\nWACHSTUM: Die Gehirngröße wächst nur über Generationen (Kind = größere Gehirngröße der Eltern + 20; gemessen: Eltern 200 → Kind 220, auch wenn CGS 300 vorgibt; einstellbar im Mod „Vererbung und Schule“) und durch seltene Bücher (+30).\n\nHÖCHSTENS: eigene Obergrenze für diesen Platz (auch Kinder); leer = die Spielgrenze 200 bzw. CGS „Maximale Erfahrung“.\n\nÜBER DIE SPIELGRENZE: Start oder Höchstens über 200 (bzw. CGS-Maximum) hebt die Grenze im Spiel an – nur für Plätze mit eigenem Wert; alle anderen Plätze behalten die bisherige Grenze. ChangeGameSettings ist dafür nicht nötig.';
let offen={};
const PZ=[['Arbeit',[['e_holz','Holz'],['e_stein','Stein'],['e_metall','Metall'],['e_nahrung','Nahrung'],['e_energie','Energie'],['e_service','Dienste'],['e_transport','Transport']]],['Kampf',[['e_faust','Faust'],['e_schwert','Schwert'],['e_zweihand','Zweihänder'],['e_fern','Fernkampf'],['e_abwehr','Abwehr']]],['Gehirn',[['gehirn','Start'],['gehirn_max','Höchstens']]]];
const WMIN={gut:'Schwert 9, Abwehr 5, Fernkampf 6 (2 Punkte über dem Spielminimum)',profi:'Zweihänder 14, Abwehr 8, Fernkampf 12 (2 Punkte über dem Spielminimum)'};
const PZT={Arbeit:'Arbeits-Fertigkeiten in % (0–100): schneller arbeiten, mehr erfinden können (Erfindungen brauchen Mindestwerte, z. B. Kristallstrahl Stein 70 %). Leer = Spielstandard (kleine Zufallswerte).',Kampf:'Kampf-Fertigkeiten in % (0–100): Faust = ohne Waffe/Kungfu, Schwert = Keule/Schwert, Zweihänder = Streitaxt/Lichtschwert, Fernkampf = Schleuder/Bogen/Büchse, Abwehr = Schilde. Waffen brauchen Mindestwerte: Schwert 7, Bogen 4, Büchse 10, Lichtschwert 12, Metallschild 3, Kristallschild 6 – darunter benutzt der Zwerg sie nicht.'};
const PN={funde:'Funde beim Graben',fund_kristall:'Kristallerz (Welt)',baby_klau:'Geklaute Babys',ki_platz:'KI-Bauplatz',ki_rueckbau:'KI-Rückbau',ki_nachsetzen:'Nachsetzen',ki_angriffsgang:'Gang zum Gegner',ki_trupp:'Truppgröße',ki_angriff:'Angriffe',ki_ersatz:'Gefallene ersetzen',ki_truppwahl:'Truppauswahl',ki_ausbau:'KI-Ausbau',feuerstellen:'KI-Feuerst.',ki_hilfe:'KI-Hilfe',ki_grabhilfe:'KI-Grabhilfe',ki_arbeit:'KI-Arbeit',ki_training:'KI-Training',lebensdauer:'Lebensdauer',mindest_laune:'Mindest-Laune',mindest_wach:'Mindest-Wachheit',mindest_nahrung:'Mindest-Nahrung',nahrungsdrang:'KI-Nahrung',geburten:'Geburtenrate',hoechstzahl:'Höchstzahl',stil:'Stil',haltung:'Haltung',ausbreitung:'Ausbreitung',zwerge:'+Zwerge',werkzeug:'Werkzeug',waffen:'Waffen',erfahrung:'Erfahrung +%'};
function cgs(){return S.mods.find(m=>/ChangeGameSettings/.test(m.id+' '+m.name)&&wahl.includes(m.id))}
function hirnMax(){const m=cgs();return m?Math.round(100*(+(m.einstellungen||{}).MAX_EXP||2)):200}
function hirnNormal(){const m=cgs();return m?Math.round(100*(+(m.einstellungen||{}).MIN_EXP||1)):100}
function summeText(e){const L=PZ[0][1].concat(PZ[1][1]);let s=0,leer=0;L.forEach(([k])=>{const v=e[k]??'';if(v!=='')s+=+v;else leer++});
 const plus=+(e.erfahrung||0);s+=leer*plus;const M=(e.gehirn_max&&+e.gehirn_max>0)?+e.gehirn_max:Math.max(hirnMax(),+e.gehirn||0);const g=e.gehirn!==undefined&&e.gehirn!==''&&+e.gehirn>0?Math.min(M,+e.gehirn):Math.min(M,Math.max(hirnNormal(),s));
 const t='Summe der Fertigkeiten ≈ <b>'+s+' %</b>'+(leer&&!plus?' (+ kleine Zufallswerte)':'')+' · Gehirngröße <b>'+g+' %</b>';
 return s>g?'<span class="fehler">'+t+' → zu viel: das Spiel kürzt beim ersten Lernen alles auf '+g+' % (Faktor '+(g/s).toFixed(2)+'). Waffen mit Mindest-Erfahrung können dann wieder unbenutzbar werden.</span>':'<span class="ok">'+t+' ✔</span>'}
function sumLive(i,k,el){S.parteien=S.parteien||{};S.parteien[i]=Object.assign({},S.parteien[i]||{},{[k]:el.value});el.closest('td').querySelector('.sum').innerHTML=summeText(S.parteien[i])}
function q(i){return typeof i=='number'?i:"'"+i+"'"}
const KIV={k1:'Voodoos',k2:'Knocker',k3:'Brains',k4:'Vampyre'};
const KI_NUR=['stil','haltung','ausbreitung','ki_ausbau','nahrungsdrang','feuerstellen','ki_hilfe','ki_grabhilfe','ki_arbeit','ki_training','ki_platz','ki_rueckbau'];   /* M1 (08.12.) */
function pl(i){return /^ki[0-7]$/.test(String(i))?'KI-Platz '+(+String(i)[2]+1):String(i)=='k0'?'Kampagne Host':String(i)=='k5'?'Kampagne Gast':KIV[String(i)]?'Kampagne '+KIV[String(i)]:'Platz '+(+i+1)}
function kiVoelkerTabelle(){const m=S.mods.find(x=>x.name=='DreKampagne'&&wahl.includes(x.id))||S.mods.find(x=>x.name=='DreKampagne'&&!x.veraltet);
 if(m&&m.einstellungen_def&&m.einstellungen_def.length){const t=volkTabelle(m,true);if(t)return t}
 const P=S.parteien||{};let h='<table class="klein" style="border-collapse:collapse"><tr><th style="text-align:left;padding-right:14px">Volk</th>'+['geburten','hoechstzahl'].map(k=>'<th style="text-align:left;padding-right:14px"'+(PT[k]?' title="'+esc(PT[k])+'"':'')+'>'+PN[k]+(PT[k]?' ⓘ':'')+'</th>').join('')+'</tr>';
 for(const i of ['k1','k2','k3','k4']){const e=P[i]||{};h+='<tr style="border-top:1px solid var(--rand)"><td style="padding-right:14px">'+KIV[i]+'</td>'+['geburten','hoechstzahl'].map(k=>'<td><select style="padding:2px 4px" onchange="parteiSetzen(\''+i+'\',\''+k+'\',this.value)">'+PF[k].map(v=>'<option value="'+v+'"'+((e[k]||'original')==v?' selected':'')+'>'+optText(k,v)+'</option>').join('')+'</select></td>').join('')+'</tr>'}
 return h+'</table><p class="klein">(DreKampagne ist nicht im Pack – nur Geburten und Höchstzahl.)</p>'}
// M1 (Nutzer 30.11. 21:40): Kampagne Host/Gast zeigt nur, was in der Kampagne wirkt - Startausstattung (+Zwerge, Werkzeug, Waffen, Erfahrung; wirkt beim
// Start einer NEUEN Kampagne, Mod kampagne_start), Training und unter "Erfahrung & Volk" die Volk-Werte; keine KI-Spalten, kein Kampftrupp.
const KAMP_F=['werkzeug','waffen','ki_training'];   /* 09.12. (Nutzer): Startzwerge der Koop-Kampagne kommen aus der Lobby (Hülle nacht110, kampagne_start v4) */
function parteiTabelle(KEYS,LAB,kamp,spieler){const P=S.parteien||{};const F=Object.keys(PF).filter(k=>k!='erfahrung'&&k!='ki_mindest'&&!VOLK.includes(k)&&!KAMPF.includes(k)&&(!kamp||KAMP_F.includes(k))&&!(spieler&&KI_NUR.includes(k)));
 let h='<table class="klein" style="width:100%;border-collapse:collapse"><tr><th style="text-align:left">Platz</th>'+F.map(k=>'<th style="text-align:left"'+(PT[k]?' title="'+esc(PT[k])+'"':'')+'>'+PN[k]+(PT[k]?' ⓘ':'')+'</th>').join('')+'<th style="text-align:left">Erfahrung &amp; Volk</th></tr>';
 for(let ii=0;ii<KEYS.length;ii++){const i=KEYS[ii];const e=P[i]||{};const HO={gehirn:'100',gehirn_max:'200'};const n=PZ.flatMap(g=>g[1]).filter(([k])=>(e[k]??'')!==''&&!(HO[k]&&String(e[k])==HO[k])).length+VOLK.filter(k=>(e[k]||pstd(k))!=pstd(k)).length+KAMPF.filter(k=>(e[k]||pstd(k))!=pstd(k)).length;
  const ms=String(e.gehirn)=='100'&&String(e.gehirn_max)=='400';const nn=ms?n-2:n;   /* 08.12.: 100/400 = unser Standard */
  const zus=[(e.erfahrung&&e.erfahrung!='0')?'alle +'+e.erfahrung+' %':'',nn?nn+' custom':''].filter(x=>x).join(', ')||((String(e.gehirn)=='100'&&String(e.gehirn_max)=='200')?'Original':'Standard');
  h+='<tr style="border-top:1px solid var(--rand)"><td>'+LAB[ii]+'</td>'+F.map(k=>'<td><select style="padding:2px 4px"'+(PT[k]?' title="'+esc(PT[k])+'"':'')+' onchange="parteiSetzen('+q(i)+',\''+k+'\',this.value)">'+PF[k].map(v=>'<option value="'+v+'"'+((e[k]||pstd(k))==v?' selected':'')+'>'+optText(k,v)+'</option>').join('')+'</select></td>').join('')
   +'<td style="white-space:nowrap"><button title="Aufklappen: einzelne Fertigkeiten, Gehirngröße, Volk-Werte (Lebensdauer, Bevölkerung, Mindest-Laune/-Wachheit/-Nahrung) und Kampftrupp (KI) dieses Platzes" style="padding:2px 8px;white-space:nowrap" onclick="offen['+q(i)+']=!offen['+q(i)+'];parteienZeichnen()">'+(offen[i]?'▾ ':'▸ ')+esc(zus)+'</button>'
   +(zus!='Original'?' <button title="Erfahrung, Gehirngröße (100/200), Lebensdauer, Bevölkerung und Mindestwerte dieses Platzes auf die Werte des Originalspiels zurücksetzen" style="padding:2px 6px" onclick="parteiStandard('+q(i)+')">↺ Original</button>':'')+'</td></tr>';
  if(offen[i]){h+='<tr><td></td><td colspan="'+(F.length+1)+'" style="padding:6px 0 12px"><div style="display:flex;flex-wrap:wrap;gap:14px">'
   +'<fieldset style="border:1px solid var(--rand);border-radius:6px;padding:4px 10px 8px;flex-basis:100%"><legend>Volk (gilt auch für Kinder)</legend><div style="display:flex;flex-wrap:wrap;gap:6px 14px">'
     +VOLK.map(k=>'<label style="display:flex;flex-direction:column" title="'+esc(PT[k])+'">'+PN[k]+' ⓘ<select style="padding:2px 4px" onchange="parteiSetzen('+q(i)+',\''+k+'\',this.value)">'+PF[k].map(v=>'<option value="'+v+'"'+((e[k]||pstd(k))==v?' selected':'')+'>'+optText(k,v)+'</option>').join('')+'</select></label>').join('')+'</div></fieldset>'
   +(kamp||spieler?'':'<fieldset style="border:1px solid var(--rand);border-radius:6px;padding:4px 10px 8px;flex-basis:100%"><legend title="Nur für KI-Plätze: Angriffe der KI (Kampftrupps)" style="cursor:help">Kampftrupp (nur KI)</legend><div style="display:flex;flex-wrap:wrap;gap:6px 14px">'
     +KAMPF.map(k=>'<label style="display:flex;flex-direction:column" title="'+esc(PT[k])+'">'+PN[k]+' ⓘ<select style="padding:2px 4px" onchange="parteiSetzen('+q(i)+',\''+k+'\',this.value)">'+PF[k].map(v=>'<option value="'+v+'"'+((e[k]||pstd(k))==v?' selected':'')+'>'+optText(k,v)+'</option>').join('')+'</select></label>').join('')
     +'<label style="align-self:center" title="Nur KI-Plätze im freien Spiel: Laune, Wachheit und Nahrung fallen nicht unter 50 % (höhere Mindestwerte des Platzes gelten weiter). Standard an. Braucht mp_parteien ab v45."><input type="checkbox"'+((e.ki_mindest||'an')!='aus'?' checked':'')+' onchange="parteiSetzen('+q(i)+',\'ki_mindest\',this.checked?\'an\':\'aus\')"> Mindestwerte setzen (50 %)</label>'
     +'</div></fieldset>')
   +PZ.map(([t,l],gi)=>(gi==2?'<label style="display:flex;flex-direction:column;align-self:center" title="Erhöht alle Fertigkeiten, bei denen kein eigener Wert eingetragen ist, um diesen Prozentwert (z. B. +10 → jede 0,10 mehr).">Alle übrigen +%<select style="padding:2px 4px" onchange="parteiSetzen('+q(i)+',\'erfahrung\',this.value)">'+PF.erfahrung.map(v=>'<option'+((e.erfahrung||'0')==v?' selected':'')+'>'+v+'</option>').join('')+'</select></label>':'')+'<fieldset style="border:1px solid var(--rand);border-radius:6px;padding:4px 10px 8px'+(gi==2?';margin-left:auto':'')+'"><legend'+(t=='Gehirn'?' title="'+esc(HIRN_TIP)+'" style="cursor:help"':' title="'+esc(PZT[t])+'" style="cursor:help"')+'>'+t+(t=='Gehirn'?' (Originalspiel 100, max 200) ⓘ':' (0–100 %)')+'</legend><div style="display:flex;flex-wrap:wrap;gap:6px 10px">'
     +l.map(([k,nm])=>'<label style="display:flex;flex-direction:column">'+nm+'<input type="number" min="'+(k.startsWith('gehirn')?1:0)+'" max="'+(k.startsWith('gehirn')?2000:100)+'" placeholder="'+(k=='gehirn'?'auto':'–')+'"'+(k.startsWith('gehirn')?' title="'+esc(HIRN_TIP)+'"':'')+' style="width:64px;padding:2px 6px" value="'+esc(e[k]??'')+'" oninput="sumLive('+q(i)+',\''+k+'\',this)" onchange="parteiSetzen('+q(i)+',\''+k+'\',this.value)"></label>').join('')+'</div></fieldset>').join('')+'</div>'
   +'<div style="margin-top:6px">Leer = Spielstandard (neue Zwerge haben kleine Zufallswerte). „Alle übrigen +%“ gilt für die leeren Felder. '
   +(WMIN[e.waffen]?'Waffen <i>'+e.waffen+'</i> hebt automatisch auf mindestens: '+WMIN[e.waffen]+' %. ':'')
   +'<div class="sum" style="margin-top:6px">'+summeText(e)+'</div>'
   +'<div style="margin-top:4px">Gehirngröße = wie viel Erfahrung ein Zwerg insgesamt behalten kann (wächst über Generationen +20 und durch Bücher): normal '+hirnNormal()+', <b>Höchstwert '+hirnMax()+'</b>'+(cgs()?' (aus ChangeGameSettings „Maximale Erfahrung“)':' – mehr geht mit dem Community-Mod ChangeGameSettings („Maximale Erfahrung“, z. B. 8 = 800)')+'. <b>auto</b> (leer) = Spielstandard '+hirnNormal()+(cgs()?' (ChangeGameSettings „Minimale Erfahrung“)':'')+', bei höherer Fertigkeiten-Summe automatisch auf diese angehoben (höchstens '+hirnMax()+'). Eine Zahl <b>ersetzt</b> den Standard, auch nach unten. '
   +'Liegt die Summe aller Fertigkeiten darüber, kürzt das Spiel beim nächsten Lernen alle Werte anteilig auf die Gehirngröße.</div></td></tr>'}}
 return h+'</table>'}
function parteienZeichnen(){$('parteien').innerHTML=parteiTabelle([0,1,2,3,4,5,6,7],[1,2,3,4,5,6,7,8],false,true);if($('kiparteien'))$('kiparteien').innerHTML=parteiTabelle(['ki0','ki1','ki2','ki3','ki4','ki5','ki6','ki7'],[1,2,3,4,5,6,7,8]);if($('kparteien'))$('kparteien').innerHTML=parteiTabelle(['k0','k5'],['Host','Gast'],true);if($('kkiparteien'))$('kkiparteien').innerHTML=kiVoelkerTabelle()}
async function parteiStandard(i){const P=JSON.parse(JSON.stringify(S.parteien||{}));const e=Object.assign({},P[i]||{});PZ.flatMap(g=>g[1]).forEach(([k])=>delete e[k]);VOLK.forEach(k=>delete e[k]);delete e.erfahrung;e.gehirn='100';e.gehirn_max='200';P[i]=e;   /* 08.12. (Nutzer): Originalspiel = Gehirn 100/200 */
 S=await api('/api/parteien',{parteien:P});zeichne();$('erg').innerHTML='<span class="ok">'+pl(i)+': Erfahrung, Gehirngröße (100/200) und Volk-Werte auf Originalspiel zurückgesetzt</span>'}
async function parteiSetzen(i,k,v){const P=JSON.parse(JSON.stringify(S.parteien||{}));P[i]=Object.assign({},P[i]||{},{[k]:v});S=await api('/api/parteien',{parteien:P});zeichne();$('erg').innerHTML='<span class="ok">Parteien gespeichert ('+pl(i)+': '+PN[k]+' = '+esc(v)+')</span>'}
/* 04.12. (Plan VORSCHLAG_MODMANAGER_EINFACH.md §4): Einfach-Ansicht. Nur eine zweite Art, dieselbe Auswahl „wahl“ zu zeichnen; Mods, Fassungen
   und Reihenfolge immer aus dem Basis-Pack (S.einfach, aus einfach.json). Ein Haken nimmt einen Mod heraus bzw. setzt ihn an seinen festen
   Platz zurück – nie hinten anhängen wie setze(). Prüfen/Anwenden/Pack-Code wie in der Entwickler-Ansicht. */
/*EINFACH-KERN-START*/
const EINFACH_SCHALTER=['schalter','schalter_einst','neu'];
function einfachWahl(E,aus){const a=new Set(aus||[]);
 return E.mods.filter(m=>EINFACH_SCHALTER.includes(m.art)?!a.has(m.id):m.art=='anhaengsel'?!(m.von&&a.has(m.von)):true).map(m=>m.id)}
function einfachAus(E,w){const s=new Set(w||[]);return E.mods.filter(m=>EINFACH_SCHALTER.includes(m.art)&&!s.has(m.id)).map(m=>m.id)}
/*EINFACH-KERN-ENDE*/
/* B8 (Nutzer 08./09.12.): Entwickler-Ansicht versteckt – erst nach 5 Klicks (innerhalb 3 s) auf die Versionsnummer oben freigeschaltet
   (localStorage dre_entw_frei; nochmal 5 Klicks sperrt wieder). Standard für neue Nutzer: Einfach. Reine Anzeige-Wahl. */
async function updatePruefen(erlaubt){let r=await api('/api/update',{aktion:'pruefen',erlaubt:!!erlaubt});
 if(r.frage){if(confirm(txt('Darf der Modmanager im Internet nach einer neuen Version suchen? Er fragt nur GitHub und schickt nichts von dir.')))return updatePruefen(true);return}
 if(r.hinweis){$('erg').innerHTML='<span class="klein">'+esc(txt(r.hinweis))+'</span>';return}
 if(!r.ok){$('erg').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>';return}
 if(!r.neu){$('erg').innerHTML='<span class="ok">Du hast die neueste Version ('+esc(r.eigene)+').</span>';return}
 $('erg').innerHTML='<b>Neue Version '+esc(r.neueste)+'</b> (du hast '+esc(r.eigene)+')<br><span class="klein">'+esc(r.text).replace(/\n/g,'<br>')+'</span><br><button class="haupt" style="margin:6px 0" onclick="updateJetzt(this)">Jetzt aktualisieren</button>'}
async function updateJetzt(b){b.disabled=true;$('erg').innerHTML='Lade das Update herunter …';const r=await api('/api/update',{aktion:'ausfuehren'});
 if(!r.ok){$('erg').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>';return}
 $('erg').innerHTML='<span class="ok">Aktualisiert auf '+esc(r.version)+'</span> ('+r.dateien+' Dateien; alte Fassung in '+esc(r.sicherung)+'). Der Modmanager startet neu …<br>Danach bitte „Empfohlen“ bzw. dein Pack wieder <b>anwenden</b> (Spiel vorher schließen).';
 try{localStorage.setItem('dre_upd_msg',$('erg').innerHTML.replace(' Der Modmanager startet neu …',''))}catch(e){}   // 09.12. (W2500): Meldung nach dem Neuladen wieder zeigen
 let n=0;const t=setInterval(async()=>{n++;try{const x=await fetch('/');if(x.ok&&(await x.text()).includes(r.version)){clearInterval(t);location.reload()}}catch(e){}if(n>60){clearInterval(t);location.reload()}},1000)}
setTimeout(()=>{try{const m=localStorage.getItem('dre_upd_msg');if(m){localStorage.removeItem('dre_upd_msg');$('erg').innerHTML=m}}catch(e){}},1500);
function entwFrei(){try{return localStorage.getItem('dre_entw_frei')=='1'}catch(e){return false}}
let ANSICHT=(()=>{try{const a=localStorage.getItem('dre_ansicht')||'einfach';return (a=='entwickler'&&!entwFrei())?'einfach':a}catch(e){return 'einfach'}})();
let VK=[];function versionKlick(){const t=Date.now();VK=VK.filter(x=>t-x<3000);VK.push(t);if(VK.length<5)return;VK=[];const frei=!entwFrei();try{localStorage.setItem('dre_entw_frei',frei?'1':'0')}catch(e){}$('erg').innerHTML='<span class="ok">'+(frei?'Entwicklermodus freigeschaltet':'Entwicklermodus wieder versteckt')+'</span>';ansicht(frei?'entwickler':'einfach')}
const EIN_AUF=lsLesen('dre_einfach_auf');
function ansicht(a){ANSICHT=a;try{localStorage.setItem('dre_ansicht',a)}catch(e){}zeichne()}
function ansichtZeichnen(){const ein=ANSICHT=='einfach';$('ansichtwahl').style.display=entwFrei()?'':'none';   /* 09.12. (Nutzer, Testliste 13): Umschalter erst nach den 5 Klicks sichtbar */document.body.classList.toggle('einfach',ein);$('ans_einfach').classList.toggle('an',ein);$('ans_entw').classList.toggle('an',!ein);if(ein)zeichneEinfach()}
function einfachOK(){return S.einfach&&S.einfach.ok}
function einfachPasst(){const E=S.einfach;return einfachWahl(E,einfachAus(E,wahl)).join('|')==wahl.join('|')}
function einfachPackName(aus){const E=S.einfach;return aus.length?E.basis_name+' – Einfach ohne '+aus.map(i=>{const m=E.mods.find(x=>x.id==i);return m?m.schluessel:i}).join(', '):E.basis_name}
function einfachSetze(id,an){if(!einfachOK()||!einfachPasst())return;const E=S.einfach;const aus=new Set(einfachAus(E,wahl));if(an)aus.delete(id);else aus.add(id);
 wahl=einfachWahl(E,[...aus]);$('packname').value=einfachPackName([...aus]);zeichne();
 const m=E.mods.find(x=>x.id==id);$('erg').innerHTML='<span class="ok">'+esc(m?m.titel:id)+' '+(an?'an':'aus')+'</span> – neue Auswahl ('+wahl.length+' Mods, Reihenfolge wie '+esc(E.basis_name)+'). Zum Einbauen „Anwenden“; die Prüfsumme ändert sich, der Mitspieler braucht dieselbe Auswahl (Pack-Code).'}
function einfachUebernehmen(){if(!einfachOK())return;const E=S.einfach;const aus=einfachAus(E,wahl);wahl=einfachWahl(E,aus);$('packname').value=einfachPackName(aus);packSel=E.basis_name;zeichne();
 $('erg').innerHTML='<span class="ok">Auswahl auf das Basis-Pack '+esc(E.basis_name)+' umgestellt</span>'+(aus.length?' (ohne '+aus.length+' Schalter, wie angezeigt)':' (alle Schalter an)')+' – zum Einbauen „Anwenden“'}
async function einfachEmpfohlen(){if(!einfachOK())return;$('erg').innerHTML='Stelle „Empfohlen“ ein …';const r=await api('/api/empfohlen',{});
 if(!r.ok){$('erg').innerHTML='<span class="fehler">'+esc(r.fehler||'Fehler')+'</span>';return}
 S=r;wahl=einfachWahl(S.einfach,r.aus);$('packname').value=einfachPackName(r.aus);packSel=S.einfach.basis_name;zeichne();
 $('erg').innerHTML='<span class="ok">Empfohlen eingestellt: '+esc(S.einfach.basis_name)+(r.aus.length?' ohne '+r.aus.length+' Schalter':', alle Schalter an')+'</span>'+(r.umgewandelt.length?' · neue Einstellungen: '+esc(r.umgewandelt.join(', ')):'')+' – zum Einbauen „Anwenden“'}
function einfachEinstGeaendert(m){return (m.einstellungen_def||[]).filter(e=>e.standard!==undefined&&e.standard!==null&&e.standard!==''&&String((m.einstellungen||{})[e.id])!=String(e.standard)).length}
function einfachToggle(d){const k=d.dataset.ein;if(d.open)EIN_AUF.add(k);else EIN_AUF.delete(k);lsSchreiben('dre_einfach_auf',EIN_AUF);if(d.open&&d.querySelector('.einst-leer'))zeichneEinfach()}
function einfachEinst(x,km){if(!km||!(km.einstellungen_def||[]).length)return '';const k='einst:'+x.schluessel;const n=km.einstellungen_def.length,g=einfachEinstGeaendert(km);
 return '<details class="einst" data-ein="'+esc(k)+'" '+(EIN_AUF.has(k)?'open':'')+' ontoggle="einfachToggle(this)"><summary>Einstellungen ('+n+')'+(g?' – '+g+' geändert':'')+'</summary>'+(EIN_AUF.has(k)?einstHtml(km)+'<div class="klein">Jede Änderung ergibt eine neue Prüfsumme – danach „Anwenden“ und den Pack-Code an den Mitspieler schicken.</div>':'<div class="einst-leer"></div>')+'</details>'}
function zeichneEinfach(){const el=$('einfach');if(!el)return;
 if(!einfachOK()){el.innerHTML='<div class="ewarn">Einfach-Ansicht nicht verfügbar: '+esc((S.einfach&&S.einfach.fehler)||'keine Daten')+'<br>Bitte die Entwickler-Ansicht benutzen oder decomp/modmanager/einfach.json prüfen.</div>';$('einfachaktiv').innerHTML='';return}
 const E=S.einfach,km=id=>S.mods.find(x=>x.id==id),passt=einfachPasst(),aus=einfachAus(E,wahl),w=new Set(wahl);
 const nSch=E.mods.filter(m=>EINFACH_SCHALTER.includes(m.art)).length;
 let h='<div class="estart"><div><b>Basis-Pack:</b> '+esc(E.basis_name)+' v'+esc(E.basis_version)+' ('+E.mods.length+' Mods, davon '+nSch+' zum Ein-/Ausschalten) · Zuordnung <span class="klein" title="'+esc(E.datei)+'">'+(E.stand?esc(E.stand):'')+'</span></div>'
  +'<div style="margin-top:4px"><b>Eingebaut:</b> '+(S.aktiv&&S.aktiv.pack?esc(S.aktiv.pack)+' · Prüfsumme <span class="summe">'+esc(S.aktiv.pruefsumme)+'</span>':'–')+' <span class="klein">– diese Zahl muss beim Mitspieler gleich sein.</span></div>'
  +(passt?'<div style="margin-top:4px" class="ok">Auswahl: '+(aus.length?esc(E.basis_name)+' ohne '+aus.length+' Schalter':'genau das Basis-Pack (alle Schalter an)')+' – '+wahl.length+' Mods.</div>'
   :'<div class="ewarn"><b>Die aktuelle Auswahl ist eine Entwickler-Auswahl</b> ('+wahl.length+' Mods, anderer Pack, andere Fassungen oder Reihenfolge). Die Haken unten zeigen nur an. <button class="klein" style="padding:2px 10px" onclick="einfachUebernehmen()">Auf das Basis-Pack umstellen (Haken wie angezeigt)</button></div>')
  +'<div class="reihe" style="margin-bottom:0"><button title="Basis-Pack mit den empfohlenen Schaltern und Werten (voreinstellungen.json) – danach „Anwenden“" onclick="einfachEmpfohlen()">Empfohlen</button><button title="Pack-Code des Hosts einfügen (rechts) – danach „Anwenden“" onclick="$(\'pcein\').style.display=\'block\';$(\'pceinfeld\').focus()">Pack-Code vom Host einfügen</button></div>'
  +((E.hinweise||[]).length||(E.unbenutzt||[]).length?'<details class="eliste"><summary>Hinweise zur Zuordnung ('+((E.hinweise||[]).length+(E.unbenutzt||[]).length)+')</summary><div class="klein">'+(E.hinweise||[]).map(esc).join('<br>')+((E.unbenutzt||[]).length?'<br>In einfach.json, aber nicht im Basis-Pack: '+esc(E.unbenutzt.join(', ')):'')+'</div></details>':'')+'</div>';
 for(const g of E.gruppen){const ms=E.mods.filter(m=>m.gruppe==g.id);if(!ms.length&&g.id!='werte')continue;
  const sch=ms.filter(m=>EINFACH_SCHALTER.includes(m.art)),fe=ms.filter(m=>m.art=='fest_einst'),fest=ms.filter(m=>m.art=='fest'||m.art=='anhaengsel'&&!m.von),lok=ms.filter(m=>m.art=='lokal'&&m.schalter_datei);
  const nan=sch.filter(m=>w.has(m.id)).length,kk='e:'+g.id;
  h+='<details class="kat" data-kat="'+esc(kk)+'" '+(KAT_ZU.has(kk)?'':'open')+' ontoggle="katToggle(this)"><summary><span class="pfeil">▸</span><h2>'+esc(g.name)+'</h2><span class="klein">'+(sch.length?nan+' von '+sch.length+' an':'')+(sch.length&&(fe.length+fest.length)?' · ':'')+((fe.length+fest.length)?(fe.length+fest.length)+' immer an':'')+'</span></summary>'
   +(g.text?'<div class="klein" style="margin:0 0 6px">'+esc(g.text)+'</div>':'');
  if(g.id=='werte')h+='<div class="klein" style="margin:0 0 6px">Schwierigkeit der Kampagne, Völker und Startbedingungen: <button class="klein" style="padding:1px 8px" onclick="const b=$(\'parteienbox\');b.open=true;b.scrollIntoView({behavior:\'smooth\'})">Parteien öffnen</button></div>';
  if(g.id=='mp')h+='<div class="klein" style="margin:0 0 6px">Autosave, Lade-Lobby, Host-Adresse und Kampagne zu zweit: rechte Spalte („Mehrspieler“, Feineinstellungen dort aufklappbar).</div>';
  h+=sch.map(x=>{const m=km(x.kat_id),an=w.has(x.id),anh=E.mods.filter(a=>a.art=='anhaengsel'&&a.von==x.id);
   return '<div class="eschalter"><input type="checkbox" '+(an?'checked':'')+' '+(passt&&!x.fehlt?'':'disabled')+' title="'+(passt?(an?'ausschalten':'einschalten'):'Erst „Auf das Basis-Pack umstellen“')+'" onchange="einfachSetze(\''+esc(x.id)+'\',this.checked)">'
    +'<div><span class="name">'+esc(x.titel)+'</span>'+(anh.length?' <span class="klein">+ '+esc(anh.map(a=>a.titel).join(', '))+'</span>':'')+(x.fehlt?' <span class="fehler klein">(Ordner fehlt)</span>':'')
    +(x.info?'<div class="klein">'+esc(x.info)+'</div>':'')+einfachEinst(x,m)+'</div>'
    +(x.mp_pflicht?'<span class="epflicht" title="Ohne diesen Mod laufen Mehrspieler/Koop fehlerhaft">MP-Pflicht</span>':'<span></span>')+'</div>'}).join('');
  h+=lok.map(x=>{const an=!!(S.lokal||{})[x.schalter_datei];return '<div class="eschalter"><input type="checkbox" '+(an?'checked':'')+' title="'+'Nur auf diesem PC – ändert die Prüfsumme nicht, der Mitspieler entscheidet selbst'+'" onchange="lokalSetze(\''+esc(x.schalter_datei)+'\',this.checked)">'
    +'<div><span class="name">'+esc(x.titel)+'</span> <span class="klein">'+'nur dieser PC'+'</span>'+(x.info?'<div class="klein">'+esc(x.info)+'</div>':'')+'</div><span></span></div>'}).join('');
  h+=fe.map(x=>{const m=km(x.kat_id);return '<div class="eschalter"><span class="efest" title="Immer eingebaut – andere Mods bauen darauf auf">✔</span><div><span class="name">'+esc(x.titel)+'</span> <span class="klein">immer an</span>'
    +(x.info?'<div class="klein">'+esc(x.info)+'</div>':'')+einfachEinst(x,m)+'</div>'+(x.mp_pflicht?'<span class="epflicht">MP-Pflicht</span>':'<span></span>')+'</div>'}).join('');
  if(fest.length){const k='fest:'+g.id;h+='<details class="eliste" data-ein="'+esc(k)+'" '+(EIN_AUF.has(k)?'open':'')+' ontoggle="einfachToggle(this)"><summary>Was ist alles drin? '+fest.length+(fest.length==1?' Mod':' Mods')+' immer an'+(fest.some(x=>x.mp_pflicht)?' ('+fest.filter(x=>x.mp_pflicht).length+' davon MP-Pflicht)':'')+'</summary><ul>'
   +fest.map(x=>'<li title="'+esc(x.id)+'"><b>'+esc(x.titel)+'</b>'+(x.info?' – '+esc(x.info):'')+(x.mp_pflicht?' <span class="epflicht">MP</span>':'')+(x.fehlt?(x.sprachmod?' <span class="klein">(andere Sprachfassung, entfällt)</span>':' <span class="fehler">(Ordner fehlt)</span>'):'')+(w.has(x.id)?'':' <span class="fehler">(nicht in der Auswahl)</span>')+'</li>').join('')+'</ul></details>'}
  h+='</details>'}
 el.innerHTML=h;
 $('einfachaktiv').innerHTML=(passt?'Auswahl: '+esc(aus.length?E.basis_name+' ohne '+aus.length+' Schalter':E.basis_name)+' ('+wahl.length+' Mods, Reihenfolge fest).':'<span class="fehler">Entwickler-Auswahl ('+wahl.length+' Mods) – siehe links.</span>')+' „Prüfen“ zeigt die Prüfsumme, „Anwenden“ baut ein.'}
function zeichne(){autoFuellen();try{const ak=(S.aktiv&&S.aktiv.mods)||[];const wn=wahl.map(id=>{const m=(S.mods||[]).find(x=>x.id==id);return m?m.name:id});if($('ungespeichert'))$('ungespeichert').style.display=(ak.length&&wn.join('|')!=ak.join('|'))?'':'none'}catch(e){}/* M8 */if($('spname')&&document.activeElement!==$('spname'))$('spname').value=S.spielername||'';if($('lstufe')&&document.activeElement!==$('lstufe'))$('lstufe').value=S.laufzeitstufe||'';parteienZeichnen();$('koop').checked=!!S.koop;if(document.activeElement!==$('hosts'))$('hosts').value=S.hosts||'';$('vsicht').checked=!!S.volle_sicht;if($('glatt'))$('glatt').checked=S.glaetten!==false;if($('hoehlen'))$('hoehlen').checked=S.hoehlen!==false;hzZeichnen();if($('marken'))$('marken').value=String(S.marken===undefined?1:S.marken);if($('seqkamera'))$('seqkamera').checked=S.seqkamera!==false;if($('seqton')){$('seqton').checked=S.seqton!==false;$('seqton').disabled=S.seqkamera===false}if(S.turbo){$('tscroll').checked=!!S.turbo[0];$('tmax').value=String(S.turbo[1]>=8?8:4)}$('abst').value=S.abstand||'1.0';
  $('spiel').textContent=S.spiel_ok?('Spiel: '+S.einstellungen.spielordner):'Spielordner nicht gesetzt';
  $('aktiv').textContent=S.aktiv&&S.aktiv.pack?(S.aktiv.pack+' · '+S.aktiv.pruefsumme):'–';
  // 22.11. (Nutzer): aeltere Fassungen immer ausblenden (auch wenn gewaehlt - sie stehen dann markiert rechts in der Auswahl);
  // Gruppen als Klappmenue (Zustand je Gruppe gemerkt), Beschreibung je Mod eingeklappt, Mods mit Einstellungen offen
  const kat={};S.mods.filter(m=>!m.veraltet&&!(m.anhaengsel_von&&!wahl.includes(m.id))).forEach(m=>(kat[m.kategorie]=kat[m.kategorie]||[]).push(m));   // M5: Anhaengsel nicht einzeln (ausser schon einzeln gewaehlt)
  $('liste').innerHTML=Object.keys(kat).sort().map(k=>{const alle=kat[k].every(m=>wahl.includes(m.id));const nw=kat[k].filter(m=>wahl.includes(m.id)).length;
   /* 27.11. (Block 7): Buendel - zusammengehoerige Mods ohne Einstellungen als ein Eintrag (Haken = alle Mitglieder), aufklappbar */
   const bl=(S.buendel||[]).filter(b=>b.kategorie==k).map(b=>({b:b,ms:kat[k].filter(m=>b.mitglieder.includes(m.name)&&!(m.einstellungen_def||[]).length)})).filter(x=>x.ms.length>1);
   const inB=new Set();bl.forEach(x=>x.ms.forEach(m=>inB.add(m.id)));
   return `<details class="kat" data-kat="${esc(k)}" ${KAT_ZU.has(k)?'':'open'} ontoggle="katToggle(this)"><summary><span class="pfeil">▸</span><h2>${esc(k)}</h2><span class="klein">${nw} von ${kat[k].length} gewählt</span><label class="klein" title="Alle Mods dieser Gruppe an- bzw. abwählen" style="text-transform:none;letter-spacing:0;display:flex;gap:6px;align-items:center;margin-left:auto" onclick="event.stopPropagation()"><input type="checkbox" ${alle?'checked':''} onchange="gruppe('${esc(k)}',this.checked)">alle ${esc(k=='BugFix'?'Bugfixes':k)}</label></summary>`+bl.map(buendelHtml).join('')+kat[k].filter(m=>!inB.has(m.id)).map(m=>{const auf=modAuf(m);
   const altW=wahl.includes(m.id)?null:S.mods.find(o=>o.veraltet&&o.name==m.name&&wahl.includes(o.id));   // 06.12. (Nutzer): gewaehlte aeltere Fassung sichtbar machen
   return `<div class="mod${auf?' auf':''}"><input type="checkbox" ${wahl.includes(m.id)?'checked':''} ${altW?'data-teil="1" title="Gewählt ist die ältere Fassung '+esc(altW.version)+' (siehe Auswahl rechts). Klick wählt die neueste Fassung."':''} onchange="setze('${esc(m.id)}',this.checked)">
    <div><div class="modkopf" onclick="modToggle('${esc(m.id)}')" title="${auf?'Beschreibung einklappen':'Beschreibung zeigen'}"><span class="pfeil">▸</span><span class="name">${esc(m.name)}</span> <span class="klein">${esc(m.version)}</span>${altW?' <span class="klein" style="color:#d9822b" title="'+esc(altW.id)+'">gewählt: ältere Fassung '+esc(altW.version)+'</span>':''}${(m.anhaengsel||[]).length?' <span class="klein" title="Wird automatisch mit eingebaut">+ '+esc(m.anhaengsel.join(', '))+'</span>':''}${(m.einstellungen_def||[]).length?' <span class="klein" title="Hat Einstellungen">⚙</span>':''}</div>
    ${auf?`<div>${esc(m.beschreibung)}</div>${einstHtml(m)}<div class="klein">${m.aenderungen} Änderungen${m.dateien?', '+m.dateien+' Dateien':''}${m.uebersprungen?', '+m.uebersprungen+' passen nicht auf Steam (übersprungen)':''} · ${esc(m.herkunft)}${m.lizenz?' · '+esc(m.lizenz):''}</div>`:''}</div>
    <span class="ampel ${esc(m.mp)}" title="${esc(m.mp_beleg)}">MP: ${esc(m.mp)}</span></div>`}).join('')+'</details>'}).join('');
  document.querySelectorAll('input[data-teil]').forEach(c=>{c.indeterminate=true});
  const dop=doppelte(),alt=wahl.filter(id=>{const m=S.mods.find(x=>x.id==id);return m&&m.veraltet});
  const vf=vorausFehler();   /* 01.12. (MM) */
  $('auswahl').innerHTML=(vf.length?'<div class="fehler" style="margin:6px 0">Voraussetzungen:<br>'+vf.map(esc).join('<br>')+'<br><button class="klein" style="padding:1px 8px" onclick="reihenfolgeReparieren()">Reihenfolge reparieren</button></div>':'')+(dop.length?'<div id="doppelt" class="fehler">Zwei Fassungen derselben Mod gewählt – bitte je eine abwählen:<br>'+dop.map(d=>esc(d.join(' + '))).join('<br>')+'</div>':'')
   +(alt.length?'<div class="klein" style="margin:6px 0">'+alt.length+' ältere Fassung(en) in der Auswahl (aus einem alten Pack). <button class="klein" style="padding:1px 8px" onclick="neuesteFassungen()">durch die neuesten ersetzen</button></div>':'')
   +(wahl.map((id,i)=>{const m=S.mods.find(x=>x.id==id);return `<li>${esc(m?m.name:id)}${m&&m.veraltet?' <span class="klein fehler" title="'+esc(m.ausgeblendet||m.id)+'">('+(m.ausgeblendet?'ausgeblendet':'ältere Fassung '+esc(m.version))+')</span>':''}<span class="pfeile"><button title="früher einbauen" onclick="schiebe(${i},-1)">↑</button><button title="später einbauen (Ersatzdateien späterer Mods gewinnen; ändern zwei Mods dieselbe Stelle, bricht das Anwenden mit Nennung des früheren Mods ab)" onclick="schiebe(${i},1)">↓</button></span></li>`}).join('')||'<span class="klein">nichts gewählt</span>');
  $('packs').innerHTML=S.packs.map((p,i)=>`<option value="${i}">${p.status=='endstand'?'★ Endstand (getestet) – ':p.status=='kandidat'?'Kandidat (ungetestet) – ':''}${esc(p.name)} v${esc(p.version)}</option>`).join('');   // 06.12. (Plan G): Pack-Feld "status"
  /* 11.11.: gewählten Pack nach dem Neuzeichnen beibehalten (sprang vorher immer auf den ersten zurück) */
  if(packSel===null)packSel=$('packname').value.trim()||(S.aktiv&&S.aktiv.pack)||'';
  const pi=S.packs.findIndex(p=>p.name==packSel);$('packs').value=String(pi>=0?pi:0);
  ansichtZeichnen();   /* 04.12.: Einfach-Ansicht */
}
function buendelHtml(x){const id='b:'+x.b.name,auf=MOD_AUF.has(id),n=x.ms.filter(m=>wahl.includes(m.id)).length,alle=n==x.ms.length,teil=n>0&&!alle;
 const mp=[...new Set(x.ms.map(m=>m.mp))];
 return `<div class="mod buendel${auf?' auf':''}"><input type="checkbox" ${alle?'checked':''} ${teil?'data-teil="1"':''} title="${teil?n+' von '+x.ms.length+' gewählt - Klick wählt alle':'alle '+x.ms.length+' an/aus'}" onchange="buendelSetze('${esc(x.b.name)}',this.checked)">
  <div><div class="modkopf" onclick="buendelToggle('${esc(x.b.name)}')" title="${auf?'einklappen':'einzelne Mods zeigen'}"><span class="pfeil">▸</span><span class="name">${esc(x.b.name)}</span> <span class="klein">${x.ms.length} Mods${teil?' · '+n+' gewählt':''}</span></div>
  <div class="klein">${esc(x.b.text)}</div>${auf?'<div class="mitglieder">'+x.ms.map(m=>`<label class="klein" title="${esc(m.beschreibung)}"><input type="checkbox" ${wahl.includes(m.id)?'checked':''} onchange="setze('${esc(m.id)}',this.checked)"> ${esc(m.name)} <span class="klein">${esc(m.version)}</span></label>`).join('')+'</div>':''}</div>
  <span class="ampel ${esc(mp.length==1?mp[0]:'gemischt')}" title="${esc(mp.join(', '))}">MP: ${esc(mp.length==1?mp[0]:'gemischt')}</span></div>`}
/* M8 (08.12.): Wieder-Anhaken sortiert die Mitglieder an ihren alten Platz (Reihenfolge des gewählten/aktiven Packs, sonst Katalog) statt ans Ende */
function wahlEinfuegen(id){if(wahl.includes(id))return;const pk=(S.packs||[]).find(x=>x.name==packSel);const R=(pk&&pk.mods&&pk.mods.includes(id))?pk.mods:S.mods.map(m=>m.id);const r=R.indexOf(id);if(r<0){wahl.push(id);return}const i=wahl.findIndex(x=>{const k=R.indexOf(x);return k>r});if(i<0)wahl.push(id);else wahl.splice(i,0,id)}
function buendelSetze(name,an){const b=(S.buendel||[]).find(x=>x.name==name);if(!b)return;S.mods.filter(m=>b.mitglieder.includes(m.name)&&!m.veraltet&&!(m.einstellungen_def||[]).length).forEach(m=>{wahl=wahl.filter(x=>x!=m.id);if(an){ohneGeschwister(m);wahlEinfuegen(m.id)}});zeichne()}
function buendelToggle(name){const id='b:'+name;if(MOD_AUF.has(id))MOD_AUF.delete(id);else MOD_AUF.add(id);lsSchreiben('dre_mod_auf',MOD_AUF);zeichne()}
function gruppe(k,an){S.mods.filter(m=>m.kategorie==k&&!m.veraltet).forEach(m=>{wahl=wahl.filter(x=>x!=m.id);if(an){ohneGeschwister(m);wahlEinfuegen(m.id)}});zeichne()}
function setze(id,an){wahl=wahl.filter(x=>x!=id);if(an){const m=S.mods.find(x=>x.id==id);const weg=m?ohneGeschwister(m):[];wahlEinfuegen(id);if(weg.length)toast('Abgewählt: '+esc(weg.join(', '))+' – zwei Fassungen derselben Mod passen nicht zusammen.');if(m)vorausAn(m)}else{const ab=abhaengige(id);if(ab.length)toast('Achtung: '+esc(ab.join(', '))+' braucht diese Mod – bitte ebenfalls abwählen oder diese wieder anhaken.')}zeichne()}
/* 01.12. (MM, Idee aus DigglesModManager 1.4.0, eigener Code): "braucht" = Mod-Namen ohne Fassung; beim Anhaken neueste Fassung davor einfuegen */
function grundN(n){return String(n||'').replace(/\s*\(MP\)\s*$/i,'').replace(/(_v\d+[a-z]*|_\d+(\.\d+)*)$/i,'').trim().toLowerCase()}
function inWahl(name){return wahl.findIndex(i=>{const m=S.mods.find(x=>x.id==i);return m&&grundN(m.name)==grundN(name)})}
function vorausAn(m,tiefe){tiefe=tiefe||0;if(tiefe>8)return;const neu=[];(m.braucht||[]).forEach(b=>{if(inWahl(b)>=0)return;const k=S.mods.filter(x=>!x.veraltet&&grundN(x.name)==grundN(b));if(!k.length){toast('Voraussetzung '+esc(b)+' für '+esc(m.name)+' ist nicht vorhanden.');return}
  const pos=wahl.indexOf(m.id);wahl.splice(pos<0?wahl.length:pos,0,k[0].id);neu.push(k[0].name);vorausAn(k[0],tiefe+1)});
  if(neu.length)toast('Mit angehakt (Voraussetzung von '+esc(m.name)+'): '+esc(neu.join(', ')))}
/* stabile Sortierung: Reihenfolge des Nutzers bleibt, nur Mods mit Voraussetzungen ruecken hinter diese (Kreise bleiben wie sie sind) */
function reihenfolgeReparieren(){const rest=wahl.slice(),neu=[];const gn=i=>{const m=S.mods.find(x=>x.id==i);return m?grundN(m.name):i};
  while(rest.length){let k=rest.findIndex(i=>{const m=S.mods.find(x=>x.id==i);const v=m?[].concat(m.braucht||[],m.nach||[]).map(grundN):[];
      return v.every(b=>!rest.some(r=>r!=i&&gn(r)==b))});if(k<0)k=0;neu.push(rest.splice(k,1)[0])}
  const alt=wahl.join('|');wahl=neu;zeichne();toast(alt==wahl.join('|')?'Reihenfolge passt schon.':'Reihenfolge angepasst: Voraussetzungen stehen jetzt davor.')}
function abhaengige(id){const m=S.mods.find(x=>x.id==id);if(!m)return[];return wahl.map(i=>S.mods.find(x=>x.id==i)).filter(x=>x&&(x.braucht||[]).some(b=>grundN(b)==grundN(m.name))).map(x=>x.name)}
function vorausFehler(){const f=[];wahl.forEach((i,pi)=>{const m=S.mods.find(x=>x.id==i);if(!m)return;(m.braucht||[]).forEach(b=>{const j=inWahl(b);if(j<0)f.push(m.name+' braucht '+b+' (fehlt)');else if(j>pi)f.push(m.name+' braucht '+b+' (steht danach)')});
  (m.unvertraeglich||[]).forEach(u=>{const un=u.name||u;if(inWahl(un)>=0)f.push(m.name+' verträgt sich nicht mit '+un+(u.grund?' ('+u.grund+')':''))})});return f}
/* 22.11.: Fassungen derselben Mod = gleicher Name, oder gleicher Name ohne „ (MP)“/„_mp“ (Einzelspieler- und MP-Fassung aendern dieselben Dateien) */
function modBasis(n){return String(n||'').replace(/\s*\(MP\)\s*$/i,'').replace(/_mp$/i,'').trim().toLowerCase()}
function ohneGeschwister(m){const b=modBasis(m.name),weg=[];wahl=wahl.filter(x=>{const o=S.mods.find(y=>y.id==x);if(o&&o.id!=m.id&&modBasis(o.name)==b){weg.push(o.name+(o.veraltet?' '+o.version:''));return false}return true});return weg}
function doppelte(){const g={};wahl.forEach(id=>{const m=S.mods.find(x=>x.id==id);if(m)(g[modBasis(m.name)]=g[modBasis(m.name)]||[]).push(m.name+(m.veraltet?' (alt '+m.version+')':' '+m.version))});return Object.values(g).filter(l=>l.length>1)}
function neuesteFassungen(){const neu=[];wahl.forEach(id=>{const m=S.mods.find(x=>x.id==id);let n=id;if(m&&m.veraltet){const b=S.mods.find(x=>x.name==m.name&&!x.veraltet);if(b)n=b.id}if(!neu.includes(n))neu.push(n)});wahl=neu;zeichne();$('erg').innerHTML='<span class="ok">Ältere Fassungen ersetzt</span> – zum Einbauen „Anwenden“'}
/* 22.11. (Nutzer): Klappzustand - Gruppen offen ausser den zugeklappten, Mods mit Einstellungen offen ausser den zugeklappten; gemerkt im Browser */
function lsLesen(k){try{return new Set(JSON.parse(localStorage.getItem(k)||'[]'))}catch(e){return new Set()}}
function lsSchreiben(k,v){try{localStorage.setItem(k,JSON.stringify([...v]))}catch(e){}}
const KAT_ZU=lsLesen('dre_kat_zu'),MOD_AUF=lsLesen('dre_mod_auf'),MOD_ZU=lsLesen('dre_mod_zu');
function katToggle(d){const k=d.dataset.kat;if(d.open)KAT_ZU.delete(k);else KAT_ZU.add(k);lsSchreiben('dre_kat_zu',KAT_ZU)}
function alleKat(auf){document.querySelectorAll('details.kat').forEach(d=>{d.open=auf;if(auf)KAT_ZU.delete(d.dataset.kat);else KAT_ZU.add(d.dataset.kat)});lsSchreiben('dre_kat_zu',KAT_ZU)}
function modAuf(m){if(MOD_AUF.has(m.id))return true;if(MOD_ZU.has(m.id))return false;return (m.einstellungen_def||[]).length>0}
function modToggle(id){const m=S.mods.find(x=>x.id==id);if(!m)return;const auf=modAuf(m);MOD_AUF.delete(id);MOD_ZU.delete(id);
 const std=(m.einstellungen_def||[]).length>0;if(auf&&std)MOD_ZU.add(id);if(!auf&&!std)MOD_AUF.add(id);lsSchreiben('dre_mod_auf',MOD_AUF);lsSchreiben('dre_mod_zu',MOD_ZU);zeichne()}
function schiebe(i,r){const j=i+r;if(j<0||j>=wahl.length)return;[wahl[i],wahl[j]]=[wahl[j],wahl[i]];zeichne()}
async function packLaden(){const p=S.packs[$('packs').value];if(!p){$('erg').innerHTML='<span class="fehler">Bitte zuerst einen Pack in der Liste wählen.</span>';return}
  wahl=p.mods.slice();$('packname').value=p.name;packSel=p.name;zeichne();
  let st='';try{const r=await api('/api/pruefen',{mods:wahl});if(r.ok){const n=r.dateien.filter(d=>!d.passt).length;
   st=n?' – noch nicht eingebaut (Prüfsumme <span class="summe">'+esc(r.pruefsumme)+'</span>), zum Einbauen „Anwenden“':' – ist schon so eingebaut (Prüfsumme <span class="summe">'+esc(r.pruefsumme)+'</span>)'}}catch(ex){}
  $('erg').innerHTML='<span class="ok">Pack „'+esc(p.name)+'“ geladen: '+p.mods.length+' Mods in der Auswahl</span>'+st}
async function packSpeichern(){if(doppeltMeldung())return;const n=$('packname').value.trim();if(!n){$('erg').innerHTML='<span class="fehler">Bitte einen Pack-Namen eingeben.</span>';$('packname').focus();return}
  S=await api('/api/pack_speichern',{name:n,mods:wahl});packSel=n;zeichne();const p=S.packs.find(x=>x.name==n);
  $('erg').innerHTML='<span class="ok">Pack „'+esc(n)+'“ gespeichert: '+wahl.length+' Mods'+(p?' (Version '+esc(p.version)+')':'')+'</span> – gespeichert ist die Auswahl, eingebaut wird mit „Anwenden“'}
async function pruefen(){if(doppeltMeldung())return;const r=await api('/api/pruefen',{mods:wahl});const nf=r.ok?r.dateien.filter(d=>!d.passt).length:0;$('erg').innerHTML=r.ok?
  (nf?nf+' von '+r.dateien.length+' Dateien noch nicht eingebaut':'<span class="ok">Alles eingebaut ('+r.dateien.length+' Dateien)</span>')+` · Prüfsumme <span class="summe">${r.pruefsumme}</span><br>`+((r.warnungen||[]).length?'<span class="fehler">Hinweise: '+r.warnungen.map(esc).join('<br>')+'</span><br>':'')+r.dateien.map(d=>`<span class="${d.passt?'ok':'fehler'}">${d.passt?'✓ eingebaut':'○ noch nicht'}</span> ${esc(d.datei)}`).join('<br>'):'<span class="fehler">'+esc(r.fehler)+'</span>'}
/* 11.11.: Rückfrage auf der Seite statt confirm() – Firefox kann Dialoge einer Seite still unterdrücken (dann tat „Anwenden“ nichts) */
function doppeltMeldung(){const d=doppelte();if(!d.length)return false;$('erg').innerHTML='<span class="fehler">Zwei Fassungen derselben Mod gewählt – bitte je eine abwählen: '+esc(d.map(x=>x.join(' + ')).join('; '))+'</span>';return true}
function anwenden(){if(doppeltMeldung())return;{const vf=vorausFehler();if(vf.length){$('erg').innerHTML='<span class="fehler">Voraussetzungen fehlen oder falsche Reihenfolge: '+esc(vf.join('; '))+'</span>';return}}$('anwfrage').style.display='flex';$('anwfrage_ja').focus()}
function anwendenNein(){$('anwfrage').style.display='none'}
async function anwendenJa(){$('anwfrage').style.display='none';$('erg').innerHTML='Baue ein …';let r;
  try{r=await api('/api/anwenden',{mods:wahl,packname:(ANSICHT=='einfach'&&einfachOK()&&einfachPasst())?einfachPackName(einfachAus(S.einfach,wahl)):($('packname').value||'eigene Auswahl')})}
  catch(ex){$('erg').innerHTML='<span class="fehler">Keine Antwort vom Modmanager (läuft er noch?): '+esc(String(ex))+'</span>';return}
  const ng=r.ok?r.log.filter(l=>l.was!='schon richtig').length:0;
  $('erg').innerHTML=r.ok?`<span class="ok">Fertig eingebaut</span> (${ng} Dateien geändert, ${r.log.length-ng} schon richtig) · Prüfsumme <span class="summe">${r.pruefsumme}</span><pre>${r.log.map(l=>l.was+'  '+esc(l.datei)).join('\n')}</pre>`:'<span class="fehler">Abbruch, nichts geändert: '+esc(r.fehler)+'</span>';
  S=await api('/api/stand');zeichne()}
new MutationObserver(()=>{const h=$('erg').innerHTML.split(/<br>|<pre>/)[0];if(h&&h!='–')toast(h,/class="fehler"/.test(h))}).observe($('erg'),{childList:true,subtree:true,characterData:true});
spracheStart();
(async()=>{netzLaden();S=await api('/api/stand');if(S.aktiv&&S.aktiv.mods){/* aktive Auswahl übernehmen, soweit im Katalog */
  // 22.11.: Der Stand kennt nur Namen; alle Fassungen tragen denselben Namen (z. B. jede Huelle „mp_huelle“) -> vorher waren ALLE gewaehlt.
  // Jetzt je Name genau eine Fassung: die aus dem aktiven Pack, sonst die neueste.
  const pkE=(S.einfach&&S.einfach.ok&&String(S.aktiv.pack||'').indexOf(S.einfach.basis_name+' – Einfach')==0)?S.packs.find(p=>p.datei==S.einfach.basis_pack):null;   // 04.12.: in der Einfach-Ansicht eingebaut
  const pk=S.packs.find(p=>S.aktiv.pack==p.name+' v'+p.version)||S.packs.find(p=>S.aktiv.pack==p.name)||pkE;
  wahl=[];S.aktiv.mods.forEach(n=>{const kand=S.mods.filter(m=>m.name==n&&!m.fehler);if(!kand.length)return;
   const m=(pk&&kand.find(x=>pk.mods.includes(x.id)))||kand.find(x=>!x.veraltet)||kand[kand.length-1];if(!wahl.includes(m.id))wahl.push(m.id)});
  if(pk){$('packname').value=(pk===pkE&&S.aktiv.pack!=pk.name)?S.aktiv.pack:pk.name;packSel=pk.name}else if(S.packs.some(p=>p.name==S.aktiv.pack))$('packname').value=S.aktiv.pack}
  if(!S.spiel_ok){const p=prompt('Spielordner (mit Unterordner data):','');if(p){S=await api('/api/einstellungen',{spielordner:p})}}zeichne();})();
</script></body></html>"""

PORT = 8765

if __name__ == "__main__":
    a = sys.argv[1:]
    try:   # N12 (08.12.): neue Spieler bekommen die Parteien-Vorgaben (nur wenn noch keine Parteien-Datei da ist)
        if parteien_vorgabe_schreiben(einstellungen().get("spielordner", "")): print("Parteien-Vorgaben geschrieben (vorgaben.json)")
    except Exception: pass
    if "--port" in a: PORT = int(a[a.index("--port") + 1])
    if "--spiel" in a:
        e = einstellungen(); e["spielordner"] = a[a.index("--spiel") + 1]; speichere_einstellungen(e)
    srv = None
    # 14.11. (W529): unter Windows bindet ThreadingHTTPServer (SO_REUSEADDR) auch auf einen belegten Anschluss -> die ältere Fassung lief
    # weiter und bediente die Anfragen. Darum unter Windows ohne Wiederverwendung binden und eine laufende Fassung vorher immer beenden.
    if os.name == "nt": ThreadingHTTPServer.allow_reuse_address = False
    try:
        import urllib.request, time
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}/", timeout=5)   # Startseite: antwortet immer mit 200
        print("Ein Modmanager läuft schon – beende die ältere Fassung …")
        urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/api/beenden", data=b"{}", method="POST"), timeout=3)
        time.sleep(1.5)
    except Exception: pass
    for versuch in range(2):
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", PORT), H); break
        except OSError:
            if versuch: break
            print("Ein Modmanager läuft schon – beende die ältere Fassung …")
            try:
                import urllib.request, time
                urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/api/beenden", data=b"{}", method="POST"), timeout=3)
                time.sleep(1.5)
            except Exception: pass
    if srv is None:
        print(f"Anschluss {PORT} ist belegt (vermutlich ein älterer Modmanager ohne Beenden-Funktion).\n"
              "Bitte dessen Terminal schließen bzw. dort Strg+C drücken – oder unter Linux: pkill -f dre_modmanager.py")
        sys.exit(1)
    url = f"http://127.0.0.1:{PORT}/"
    # 06.12.: volle Grafikkarte -> Firefox zeigt den Modmanager verzerrt bzw. mit Geisterfenstern (Kernel: NVKMS-Fehler) -> beim Start warnen
    gs = os.path.join(HIER, "..", "scripts", "grafikspeicher.sh")
    if sys.platform.startswith("linux") and os.path.exists(gs):
        try: subprocess.run(["bash", gs], timeout=10)
        except Exception: pass
    print(f"Diggles Modmanager läuft: {url}  (beenden mit Strg+C)")
    if "--ohne-browser" not in a: threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
