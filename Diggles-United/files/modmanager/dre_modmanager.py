#!/usr/bin/env python3
"""Diggles-RE Modmanager (eigener Code). Kleine lokale Web-Oberfläche, nur Python-Standardbibliothek.

Start:  python3 dre_modmanager.py [--spiel SPIELORDNER] [--port 8765] [--ohne-browser]
Öffnet http://127.0.0.1:8765 (nur dieser Rechner). Liste aller Mods (eigene MP-Mods und umgewandelte Community-Mods),
Häkchen + Reihenfolge, Modpack speichern/laden, „Prüfen“ (nur rechnen) und „Anwenden“ (schreibt, alles-oder-nichts,
immer von der Original-Basis). Kern: decomp/testmods/dre_pack.py.
Einstellungen: einstellungen.json neben diesem Skript (Spielordner, Mod-Ordner, Pack-Ordner)."""
import re, json, os, shutil, subprocess, sys, threading, webbrowser
# v1.1.6 (Plan 7e, Nutzer 21.12.): unter Windows startet "Diggles-United starten.bat" pythonw.exe (kein Konsolenfenster, das Unerfahrene
# schliessen). Dort sind sys.stdout/sys.stderr None -> Ausgaben und unerwartete Fehler in eine Datei neben dem Skript (beim Start gekuerzt).
if sys.stdout is None or sys.stderr is None:
    try:
        _ausg = os.path.join(os.path.dirname(os.path.abspath(__file__)), "modmanager_ausgabe.log")
        if os.path.exists(_ausg) and os.path.getsize(_ausg) > 1000000: os.remove(_ausg)
        _ausg_f = open(_ausg, "a", encoding="utf-8", buffering=1)
        if sys.stdout is None: sys.stdout = _ausg_f
        if sys.stderr is None: sys.stderr = _ausg_f
    except Exception: pass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HIER = os.path.dirname(os.path.abspath(__file__))
MM_VERSION = "1.1.8"   # B8/B10 (09.12.): Version des Modmanagers (Anzeige oben, 5 Klicks = Entwicklermodus; Update-Knopf vergleicht damit)
# 17.12. (Plan 13): Im Paket liegt alles ausser Startdateien/README/LICENSE in files/ (OBEN = Paketordner), und testmods heisst dort mods.
WURZEL = os.path.normpath(os.path.join(HIER, ".."))
OBEN = os.path.dirname(WURZEL) if os.path.basename(WURZEL).lower() == "files" else WURZEL   # 17.12. (Review): auch „Files“
MODS = "mods" if os.path.isdir(os.path.join(WURZEL, "mods")) else "testmods"
sys.path.insert(0, os.path.join(WURZEL, MODS))
import dre_pack  # noqa: E402
import dre_eigene  # noqa: E402  (13.12.: Eigene Mods)

STANDARD = {"spielordner": "", "modordner": ["../" + MODS, "../out/community"], "packordner": "../" + MODS}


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


def standard_wiederherstellen(e, sp, ids=None):
    """Einstellungen von Mods auf den Standard (vorgaben.json vor Mod-Vorgabe) und die Parteien auf die Vorgabe. Danach wie immer „Anwenden“.
    ids=None: alle Mods im angewendeten Pack (früherer Knopf „Standardwerte wiederherstellen“); sonst diese Katalog-IDs (A5 „Release-Zustand“:
    die Mods des Basis-Packs). Rückgabe: (geänderte Mods, Fehler)."""
    try: aktiv = json.load(open(dre_pack.stand_datei(sp), encoding="utf-8")).get("mods", []) if ids is None else list(ids)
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
                     "diggles_re_turbo.txt", "diggles_re_autosave.txt", "diggles_re_hosts.txt", "diggles_re_mp_regeln.txt",
                     "diggles_re_laa.txt", "diggles_re_laa_appid"}


# 20.12. (Nutzer, PC eines Mitspielers): Reste anderer Modmanager erkennen. Der Community-DigglesModManager sichert jede Datei, die er
# aendert, als <datei>_copy und laesst die geaenderte Fassung im Spielordner. DU hielt sie fuer das Original -> "BugFix 01 passt nicht auf
# classinit.tcl (Zustand eingebaut)". Rest = <datei>_copy liegt daneben und weicht von unserer Grundlage ab (.dre_orig, sonst die Datei).
# Nach Steam "Spieldateien auf Fehler ueberpruefen" ist die Datei wieder gleich der _copy -> keine Warnung mehr. Nur Anzeige, aendert nichts.
_FREMD = {"zeit": 0.0, "sp": None, "liste": []}


def fremdreste(sp, neu=False):
    import time
    if not sp or not os.path.isdir(os.path.join(sp, "data")): return []
    if not neu and _FREMD["sp"] == sp and time.time() - _FREMD["zeit"] < 5: return _FREMD["liste"]
    liste = []
    for wurzel, _o, namen in os.walk(os.path.join(sp, "data")):
        for n in namen:
            if not n.lower().endswith("_copy"): continue
            kopie = os.path.join(wurzel, n); datei = kopie[:-5]
            g = datei + ".dre_orig" if os.path.exists(datei + ".dre_orig") else datei
            try:
                if not os.path.isfile(g): continue
                if os.path.getsize(g) == os.path.getsize(kopie):
                    with open(g, "rb") as a, open(kopie, "rb") as b:
                        if a.read() == b.read(): continue
            except OSError: continue
            liste.append(os.path.relpath(datei, sp).replace("\\", "/"))
    liste.sort(); _FREMD.update(zeit=time.time(), sp=sp, liste=liste)
    return liste


def originalzustand(sp):
    """N15 (Nutzer 08.12.): Spiel in den Originalzustand – alle Mod-Dateien und die Hülle zurück (wie „Anwenden“ mit leerer Auswahl:
    geänderte Dateien aus .dre_orig, neue Dateien gelöscht), dre_stand.json weg, eigene Einstellungs-/Protokolldateien (diggles_re_*)
    aus dem Spielordner in eine Sicherung neben dem Modmanager verschoben. Spielstände (data/Gamesave) bleiben."""
    import shutil, time
    log, pz = dre_pack.anwenden(sp, [], "Originalzustand")
    try: minsleep_registry_zurueck()   # Review 2412 Fund 1: 0 ms aus „Mehr Bilder pro Sekunde“ nicht in der Registry zurücklassen
    except Exception: pass
    try: kompression_registry_zurueck()   # Schicht 2412: speichern_schnell (gzip 3) bleibt sonst über PersistOptions in der Registry
    except Exception: pass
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
            "verschoben": len(verschoben), "sicherung": ziel if verschoben else "", "rest": rest, "fremd": len(fremdreste(sp, True))}


def mp_stufe(m, im_basis):
    """21.12. (Plan 2112N V11, Nutzer): Das Feld „mp“ wurde beim Anlegen gesetzt und kaum nachgetragen (135× „ungetestet“, obwohl alle Mods
    des Release-Packs in Koop-Kampagne und Langläufen ohne Fehler mitliefen). Etikett jetzt in drei Stufen (Original-Text als Tooltip):
    gezielt = gezielt mit zwei PCs getestet · mitgelaufen = im Release-Pack mitgelaufen · lokal = wirkt nur lokal / nur Anzeige / nur allein;
    problem = als fehlerhaft markiert; ungetestet = nicht im Release-Pack und ohne Test."""
    t = str(m.get("mp", "ungetestet")).strip(); tl = t.lower(); bel = str(m.get("mp_beleg", ""))
    if tl.startswith(("fehlerhaft", "problem")): return "problem"
    if re.match(r"(egal|nur anzeige|kein einfluss|nur gefecht allein)\b", tl) or "(lokal" in tl or tl.startswith("alle (nur anzeige"): return "lokal"
    if (re.match(r"(getestet|teilgetestet|test\b|koop-test|foto-test|linux-probelauf|v\d+[a-z]*: test)", tl) or re.search(r"\bgetestet\b", tl)
            or re.search(r"\bTests? \d", bel) or re.search(r"\bW\d{3,4}\b", t + " " + bel)):
        return "gezielt"
    return "mitgelaufen" if im_basis else "ungetestet"


def katalog():
    """Alle Mod-Ordner (mit mod.json) aus den eingestellten Ordnern. id = Pfad relativ zum Pack-Ordner."""
    e = einstellungen(); pk = pfad(e["packordner"]); out = []
    ordner = []
    try:   # 21.12. (Plan 2112N V11): Mods des Basis-Packs (Release) liefen in Koop-Kampagne und Langläufen mit
        basis = {str(x).replace("\\", "/") for x in json.load(open(os.path.join(pk, str(json.load(open(EINFACH_DATEI, encoding="utf-8")).get("basis_pack", ""))),
                                                              encoding="utf-8")).get("mods", [])}
    except Exception: basis = set()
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
                        "mp": mp_stufe(m, os.path.relpath(os.path.join(mo, n), pk).replace("\\", "/") in basis),
                        "mp_beleg": " · ".join(x for x in (str(m.get("mp", "ungetestet")), str(m.get("mp_beleg", ""))) if x),
                        "kategorie": m.get("kategorie", "Community" if m.get("lizenz") else "Sonstige"),
                        "aenderungen": len(m.get("aenderungen", [])), "dateien": len(m.get("dateien", [])),
                        "uebersprungen": len(m.get("uebersprungen", [])),
                        "einstellungen": m.get("einstellungen", {}), "einstellungen_def": m.get("einstellungen_def", []),
                        "umwandelbar": bool(quelle_finden(os.path.join(mo, n), m)),   # 16.12. (W3166): auch Windows/Paket
                        "alt": os.path.basename(mo) == dre_pack.ALT_ORDNER,
                        **({k: m[k] for k in ("dre_tabelle", "dre_zeilen", "dre_max_neu", "braucht", "nach", "unvertraeglich") if k in m})})   # 29.11.: Waffenkammer-Tabelle; 01.12. (MM): Voraussetzungen
    _vme = vorgaben().get("mod_einstellungen") or {}
    for m in out:   # M5: Anzeige nach Themen, Anhaengsel markieren
        if "fehler" in m: continue
        if m["name"] in _vme and m.get("einstellungen_def"):   # N7 (08.12.): Standardwerte aus vorgaben.json
            m["einstellungen_def"] = [dict(de, standard=_vme[m["name"]].get(de["id"], de.get("standard"))) for de in m["einstellungen_def"]]
        _basis = re.sub(r"_v\d+$", "", m["name"])   # z. B. essen_sperre_v4 -> essen_sperre
        if _basis in THEMA_VON: m["kategorie_mod"] = m["kategorie"]; m["kategorie"] = THEMA_VON[_basis]
        if _basis == "DreWaffenkammer": m["kategorie_mod"] = m["kategorie"]; m["kategorie"] = "Waffenkammer"   # 18.12. (Nutzer): eigene Gruppe, ganz unten (unter Extras)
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


def _release_aus(ed):
    """IDs des Basis-Packs, die im Release-Zustand aus sind (voreinstellungen.json „release“/„aus“, nur Schalter)."""
    try: v = json.load(open(VOREINST_DATEI, encoding="utf-8"))
    except Exception: v = {}
    v = v.get("release") or v.get("empfohlen") or {}
    nach_schl = {}
    for m in ed["mods"]: nach_schl.setdefault(m["schluessel"], m)
    aus = []
    for k in v.get("aus") or []:
        m = nach_schl.get(einfach_schluessel(k))
        if m and m["art"] in EINFACH_SCHALTER: aus.append(m["id"])
    return aus


def _stand_daten(sp, mods, kat=None):
    """Vergleichsdaten eines Stands: sortierte Mods, Einstellungen (nur Mods mit Einstellungen), Parteien."""
    kat = kat or {m["id"]: m for m in katalog() if "fehler" not in m}
    mods = sorted(str(i) for i in mods)
    einst = {i: {k: str(v).lower() for k, v in (kat[i].get("einstellungen") or {}).items()} for i in mods if i in kat and kat[i].get("einstellungen")}
    try: part = {str(k): {kk: str(vv) for kk, vv in (v or {}).items()} for k, v in (parteien_lesen(sp) or {}).items()}
    except Exception: part = {}
    return mods, einst, part


def _parteien_passen(ist, soll):
    """soll (Vorgabe/gespeichert) ist in ist enthalten – fehlende neue Schlüssel der Vorgabe zählen nicht."""
    for pl, w in (soll or {}).items():
        for k, v in (w or {}).items():
            if str(ist.get(str(pl), {}).get(k, v)) != str(v): return False
    return True


def pack_anzeigename(e, sp, mods, einst_roh=None):
    """16.12. (Plan 15, Nutzer): Name des Stands für „Anwenden“ in der Einfach-Ansicht – „Standard“ (Release-Zustand: Mods, Mod-Werte, Parteien),
    der Name eines gespeicherten eigenen Zustands (Meine Zustände, ohne automatische Sicherungen), sonst „Custom_<Datum der Änderung>“.
    Das Datum bleibt, solange sich der Stand nicht ändert (einstellungen.json „custom_stand“)."""
    import hashlib, time
    kat = {m["id"]: m for m in katalog() if "fehler" not in m}
    ms, einst, part = _stand_daten(sp, mods, kat)
    if isinstance(einst_roh, dict):   # 18.12. (Review Host-Pack Fund 6): Werte beim letzten Anwenden statt der (evtl. schon geaenderten) mod.json
        einst = {str(i): {k: str(v).lower() for k, v in (w or {}).items()} for i, w in einst_roh.items() if w and str(i) in ms}
    folge = [str(i) for i in mods]   # 17.12. (Plan 1817 P4, Review Host-Pack Fund 7): Reihenfolge zaehlt (Pruefsumme haengt daran)
    try:
        ed = einfach_daten(kat=None)
        if ed.get("ok") and [str(i) for i in einfach_wahl(ed, _release_aus(ed))] == folge:   # 17.12. (Fund 7): mit Reihenfolge (Pruefsumme)
            std = True
            for i in ms:
                m = kat.get(i)
                for de in (m or {}).get("einstellungen_def") or []:
                    if str(einst.get(i, {}).get(de["id"], (m.get("einstellungen") or {}).get(de["id"]))).lower() != str(de.get("standard")).lower(): std = False; break
                if not std: break
            if std and _parteien_passen(part, vorgaben().get("parteien") or {}): return "Standard"
    except Exception as ex: mm_fehler(f"pack_anzeigename (Standard): {type(ex).__name__}: {ex}")
    for z in zustaende_lesen():
        if z.get("auto"): continue
        d = _code_daten(z.get("code", "")) or {}
        if [str(i) for i in d.get("mods") or []] != folge: continue   # 17.12. (Fund 7): mit Reihenfolge
        ze = {i: {k: str(v).lower() for k, v in (w or {}).items()} for i, w in (d.get("einst") or {}).items()}
        if any(ze.get(i, {}) != einst.get(i, {}) for i in set(ze) | set(einst)): continue
        if z.get("mit_parteien") and isinstance(d.get("parteien"), dict) and not _parteien_passen(part, d["parteien"]): continue
        return z["name"]
    sig = hashlib.sha1(json.dumps([folge, einst, part], sort_keys=True).encode("utf-8")).hexdigest()[:16]
    cs = e.get("custom_stand") or {}
    if cs.get("sig") != sig or not cs.get("datum"):
        cs = {"sig": sig, "datum": time.strftime("%d.%m.%Y")}
        e2 = einstellungen()
        hn = _host_name_fuer_stand(sp, e2.get("custom_name_naechst"))   # 21.12. (Plan 2112N V1): nach Übernahme vom Host „<Host>_TT.MM.JJ“
        if hn: cs["name"] = hn; e2.pop("custom_name_naechst", None)
        e2["custom_stand"] = cs; speichere_einstellungen(e2)
    return cs.get("name") or "Custom_" + cs["datum"]


def _host_name_fuer_stand(sp, m):
    """21.12. (Plan 2112N V1, Nutzer): Wurde gerade vom Host übernommen (Merker aus /api/zustand_sicherung) und ist der Stand seitdem neu
    angewendet bzw. sind die Parteien neu geschrieben, heißt der neue Stand „<Spielername des Hosts>_TT.MM.JJ“ statt „Custom_<Datum>“.
    Merker höchstens 3 h alt; ohne bekannten Namen (nur Adresse) bleibt es bei Custom_…"""
    import time
    if not isinstance(m, dict) or not m.get("name") or time.time() - float(m.get("zeit") or 0) > 3 * 3600: return ""
    neuer = False
    for f in (dre_pack.stand_datei(sp), os.path.join(sp, "diggles_re_parteien.txt")):
        try: neuer = neuer or os.path.getmtime(f) >= float(m["zeit"]) - 1
        except OSError: pass
    return m["name"] if neuer else ""


def host_name_merken(wer):
    """wer = „Name (IP)“, nur IP oder leer (_host_name). Merkt „Name_TT.MM.JJ“ für den Stand nach der Übernahme."""
    import time
    nm = str(wer or "").split(" (")[0].strip()
    nm = re.sub(r"[^A-Za-z0-9_\-]", "", nm)[:24]   # nur ASCII (Name reist im Pack-Code und im Stand mit)
    e = einstellungen()
    if not nm or re.fullmatch(r"[\d.]+", str(wer or "").strip()): e.pop("custom_name_naechst", None)
    else: e["custom_name_naechst"] = {"name": f"{nm}_{time.strftime('%d.%m.%y')}", "zeit": time.time()}
    speichere_einstellungen(e)


def release_zustand(e, sp):
    """A5 (Nutzer 10.12.): einziger Rücksetz-Knopf „Release-Zustand“ (ersetzt „Empfohlen“ und „Standardwerte wiederherstellen“).
    - Schalter wie im Release: Basis-Pack aus einfach.json, alle Schalter an außer der Liste „aus“ in voreinstellungen.json
      (z. B. Freizeit-Symbole = Art „lokal“, nur dieser PC -> Schalter-Datei auf 0).
    - Mod-Werte: alle Mods des Basis-Packs auf den Standard (vorgaben.json vor Mod-Vorgabe) - voreinstellungen.json hat keine eigenen Werte mehr.
    - Parteien auf die Vorgabe (vorgaben.json), Spiel-Schalter aus voreinstellungen.json „spiel“ (leer = nichts).
    - Persönliches bleibt (Spielername, Host-Adressen, Sprache, Autosave, volle Sicht, Turbo …).
    Kein Abbruch bei anderem Basis-Pack-Namen in voreinstellungen.json (v1.0.6-Fehler): unbekannte Schlüssel werden nur gemeldet.
    Rückgabe: dict(aus=ids des Basis-Packs, lokal_aus=Dateien, geaendert=Mods mit neuen Werten, fehler, hinweise)."""
    ed = einfach_daten()
    if not ed.get("ok"): raise ValueError(ed.get("fehler", "Einfach-Ansicht nicht verfügbar"))
    try: v = json.load(open(VOREINST_DATEI, encoding="utf-8"))
    except FileNotFoundError: v = {}
    except Exception as ex: raise ValueError(f"voreinstellungen.json ist fehlerhaft: {ex}")
    v = v.get("release") or v.get("empfohlen") or {}
    nach_schl = {}
    for m in ed["mods"]: nach_schl.setdefault(m["schluessel"], m)
    aus, lokal_aus, hinweise = [], [], []
    for k in v.get("aus") or []:
        m = nach_schl.get(einfach_schluessel(k))
        if not m: hinweise.append(f"voreinstellungen.json: „{k}“ ist nicht im Basis-Pack – übersprungen"); continue
        if m["art"] in EINFACH_SCHALTER: aus.append(m["id"])
        elif m["art"] == "lokal" and m.get("schalter_datei") in lokal_dateien(): lokal_aus.append(m["schalter_datei"])
        else: hinweise.append(f"voreinstellungen.json: „{k}“ ist kein Schalter (immer an) – übersprungen")
    for n in lokal_dateien():   # lokale Schalter: an, außer in „aus“
        try: open(os.path.join(sp, n), "w").write("0\n" if n in lokal_aus else "1\n")
        except OSError as ex: hinweise.append(f"{n}: {ex}")
    ids = [m["kat_id"] for m in ed["mods"] if m.get("kat_id")]
    geaendert, fehler = standard_wiederherstellen(e, sp, ids)   # schreibt auch die Parteien-Vorgabe
    if isinstance(v.get("spiel"), dict) and v["spiel"]: spiel_einst_schreiben(sp, v["spiel"])
    return {"aus": aus, "lokal_aus": lokal_aus, "geaendert": geaendert, "fehler": fehler, "hinweise": hinweise}


class ModFehlt(Exception):   # Schicht 2021 (W3333): lesbare Meldung statt "Interner Fehler" + Traceback
    pass


def mods_laden(ids):
    if not isinstance(ids, (list, tuple)): raise ModFehlt("Die Mod-Liste ist noch nicht geladen – bitte die Seite neu laden und noch einmal klicken. Es wurde nichts geändert.")
    ids = list(ids)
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
    # 18.12. (Sicherheits-Review 1717 Fund 7, Rest): nur Mod-Ordner innerhalb des Modmanager-Baums (WURZEL) - Pack-Dateien von aussen
    # koennten sonst mit "../../.." beliebige Ordner als Mod laden
    w = os.path.realpath(WURZEL) + os.sep
    def _innen(i): return isinstance(i, str) and not os.path.isabs(i) and os.path.realpath(_o(i)).startswith(w)
    fremd = [i for i in ids if not _innen(i)]
    if fremd: mm_fehler(f"mods_laden: Mod-Pfade ausserhalb ignoriert: {fremd[:5]}")
    fehlt = [i for i in ids if _innen(i) and not os.path.isfile(os.path.join(_o(i), "mod.json"))
             and not dre_pack.sprachmod(i)]   # W3333: z. B. altes Pack mit "tuerfix_an" (heute tuerfix_an_v2)
    if fehlt:
        vorschlag = []
        for i in fehlt[:5]:
            # 19.12. (Review 2021 Fund 5): nur echte Versionsordner name_vN… mit mod.json, nach Zahl sortiert (v10 nach v2)
            d = os.path.dirname(os.path.join(pk, i)); muster = re.escape(os.path.basename(i)) + r"_v\d+[a-z0-9]*"
            kand = sorted((x for x in (os.listdir(d) if os.path.isdir(d) else [])
                           if re.fullmatch(muster, x) and os.path.isfile(os.path.join(d, x, "mod.json"))),
                          key=lambda s: [int(k) if k.isdigit() else k for k in re.split(r"(\d+)", s)])
            vorschlag.append(f"{i} (heute: {kand[-1]})" if kand else i)
        raise ModFehlt("Mod nicht gefunden (umbenannt oder gelöscht?): " + ", ".join(vorschlag) + ". Es wurde nichts geändert.")
    return [dre_pack.lade_mod(_o(i)) for i in ids if _innen(i)
            and not (dre_pack.sprachmod(i) and not os.path.isfile(os.path.join(_o(i), "mod.json")))]   # 20.11.: andere Sprachfassung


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
                 "ki_ersatz": ["aus", "an"], "ki_truppwahl": ["original", "erfahren"], "ki_nachsetzen": ["an", "aus"],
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


def _parteien_zeilen(d):
    """Zeilen der Parteien-Datei (ohne 'hirn'-Zeile) – auch zum Vergleichen zweier Parteien-Stände in derselben Form (13.12.: Host/Gast)."""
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
    return zeilen


def parteien_gleich(a, b):
    """13.12. (Nutzer, Host-Wechsel): gleiche Parteien? Verglichen wird die geschriebene Form (Standardwerte ergänzt, ki-Zeilen wie beim Schreiben)."""
    try: return _parteien_zeilen(a or {}) == _parteien_zeilen(b or {})
    except Exception: return a == b


def parteien_schreiben(sp, d):
    zeilen = _parteien_zeilen(d)
    if zeilen:
        alt, std = hirn_grenze(sp); zeilen.append(f"hirn {{alt {alt:g} std {std:g}}}")
    open(os.path.join(sp, "diggles_re_parteien.txt"), "w", encoding="latin-1").write("\n".join(zeilen) + ("\n" if zeilen else ""))
    packcode_parteien_auffrischen(sp)   # 13.12.: Pack-Code für Mitspieler mit den neuen Parteien


def ordner_oeffnen(was):
    """Spielstände (<Spiel>/data/Gamesave) bzw. Karten des Karteneditors (decomp/karten, *.json) im Dateimanager zeigen."""
    sp = einstellungen().get("spielordner", "")
    if was == "spielstaende": pfad = os.path.join(sp, "data", "Gamesave")
    elif was == "karten": pfad = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "karten"))
    elif was == "fehlerberichte": pfad = os.path.join(HIER, "fehlerberichte")   # A9 (08.12.)
    elif was == "archiv": pfad = archiv_ordner(sp)   # A1 (10.12.): Archiv ausserhalb von data/Gamesave
    elif was == "eigene": pfad = os.path.join(dre_eigene.ordner(HIER, einstellungen()), "_neu")   # 13.12.: Eigene Mods zum Einlesen
    else: return {"ok": False, "fehler": "unbekannter Ordner"}
    if was in ("spielstaende", "archiv") and not os.path.isdir(os.path.join(sp, "data")): return {"ok": False, "fehler": "Spielordner nicht gefunden"}
    os.makedirs(pfad, exist_ok=True)
    try:
        if sys.platform.startswith("win"): os.startfile(pfad)  # noqa: S606 (nur ein Ordner)
        elif sys.platform == "darwin": subprocess.Popen(["open", pfad])
        else: subprocess.Popen(["xdg-open", pfad], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as e:
        return {"ok": False, "fehler": f"Ordner {pfad} nicht zu öffnen: {e}"}
    return {"ok": True, "pfad": pfad}



BAT_NAME = "Diggles-United starten.bat"   # 16.12. (Nutzer): vorher "Modmanager starten.bat"
VK_NAME = "Diggles United"
VK_HINWEIS_WIN = "Auch im Startmenü zu finden. Für die Taskleiste: im Startmenü Rechtsklick auf „Diggles United“ → „An Taskleiste anheften“."
VK_HINWEIS_LINUX = "Auch im Anwendungsmenü zu finden. Falls das Symbol auf dem Schreibtisch nicht startet: Rechtsklick → „Start erlauben“ bzw. „Als vertrauenswürdig markieren“."


def verknuepfung_anlegen():
    r"""16.12. (Nutzer): Verknuepfung zum Modmanager auf dem Desktop (+ Startmenue bzw. Anwendungsmenue) mit Diggles-United-Symbol.
    Windows: eine .bat laesst sich nicht an die Taskleiste heften -> Ziel cmd.exe /c ""...\Diggles-United starten.bat"" (doppelte Anfuehrungszeichen:
    cmd entfernt nur das aeussere Paar, Pfade mit Leerzeichen und Klammern wie "(x86)" bleiben heil), angelegt per WScript.Shell in PowerShell.
    Pfade gehen ueber Umgebungsvariablen an PowerShell (kein Zusammenbau von Befehlstext). Linux: .desktop-Dateien."""
    import subprocess, base64
    wurzel = OBEN   # 17.12. (Plan 13): Startdateien oben im Paket, Modmanager in files/
    if sys.platform.startswith("win"):
        bat = os.path.join(wurzel, BAT_NAME)
        if not os.path.exists(bat): bat = os.path.join(wurzel, "Modmanager starten.bat")   # Pakete bis v1.0.11
        if os.path.exists(bat): ziel, arg, ordner = os.environ.get("ComSpec", "cmd.exe"), '/c ""' + bat + '""', wurzel
        else: ziel, arg, ordner = sys.executable, '"' + os.path.join(HIER, "dre_modmanager.py") + '"', HIER   # 16.12.: ohne .bat (Start aus dem Repo) direkt Python
        ps = ("$ErrorActionPreference='Stop'; $s=New-Object -ComObject WScript.Shell; "
              "foreach($o in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'))){ if(-not $o){continue}; "
              "$p=Join-Path $o ($env:DU_NAME+'.lnk'); $l=$s.CreateShortcut($p); $l.TargetPath=$env:DU_ZIEL; "
              "$l.Arguments=$env:DU_ARG; $l.WorkingDirectory=$env:DU_DIR; $l.IconLocation=$env:DU_ICO+',0'; "
              "$l.Description=$env:DU_NAME; $l.WindowStyle=7; $l.Save(); Write-Output $p }")   # v1.1.6: cmd-Fenster der .bat nur minimiert (pythonw laeuft ohne Fenster)
        env = dict(os.environ, DU_NAME=VK_NAME, DU_ZIEL=ziel, DU_ARG=arg, DU_DIR=ordner, DU_ICO=os.path.join(HIER, "diggles_united.ico"))
        try:
            r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand",
                                base64.b64encode(ps.encode("utf-16-le")).decode("ascii")], capture_output=True, timeout=60, env=env,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.TimeoutExpired) as e:
            return {"ok": False, "fehler": f"Verknüpfung nicht angelegt (PowerShell): {e}"}
        aus = r.stdout.decode("utf-8", "replace") if r.stdout else ""
        pfade = [z.strip() for z in aus.splitlines() if z.strip().lower().endswith(".lnk")]
        if r.returncode != 0 or not pfade:
            f = (r.stderr or b"").decode("utf-8", "replace").strip().splitlines()
            return {"ok": False, "fehler": "Verknüpfung nicht angelegt: " + (f[0] if f else f"PowerShell-Code {r.returncode}")}
        return {"ok": True, "pfade": pfade, "hinweis": VK_HINWEIS_WIN}
    if sys.platform.startswith("linux"):
        def q(x):   # Exec-Argument der Desktop-Spezifikation: in "..." mit \ vor " ` $ \ ; danach Escape der Zeichenkette (\ -> \\)
            return '"' + "".join("\\" + c if c in '"`$\\' else c for c in x) + '"'
        sh = os.path.join(wurzel, "Diggles-United starten.sh")
        if not os.path.exists(sh): sh = os.path.join(wurzel, "modmanager_starten.sh")   # Pakete bis v1.0.14
        exe = q(sh) if os.path.exists(sh) else "python3 " + q(os.path.join(HIER, "dre_modmanager.py"))
        inhalt = ("[Desktop Entry]\nType=Application\nName=" + VK_NAME + "\nComment=Diggles United – Modmanager\n"
                  "Exec=" + exe.replace("\\", "\\\\").replace("%", "%%") + "\nPath=" + HIER + "\nIcon=" + os.path.join(HIER, "diggles_united.png") + "\nTerminal=true\nCategories=Game;\n")
        ziele = [os.path.join(os.path.expanduser("~"), ".local", "share", "applications")]
        try:
            d = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True, timeout=5).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            d = ""
        if not d or d == os.path.expanduser("~"): d = os.path.join(os.path.expanduser("~"), "Desktop")
        if os.path.isdir(d): ziele.insert(0, d)
        pfade = []
        for o in ziele:
            try:
                os.makedirs(o, exist_ok=True); p = os.path.join(o, "diggles-united-modmanager.desktop")
                open(p, "w", encoding="utf-8").write(inhalt); os.chmod(p, 0o755); pfade.append(p)
            except OSError:
                pass
        if not pfade: return {"ok": False, "fehler": "Verknüpfung nicht angelegt (kein Schreibzugriff)."}
        return {"ok": True, "pfade": pfade, "hinweis": VK_HINWEIS_LINUX}
    return {"ok": False, "fehler": "Verknüpfungen gibt es nur unter Windows und Linux."}


SPIEL_VK_NAME = {"de": "Diggles United - Spiel", "en": "Diggles United - Game", "pl": "Diggles United - Gra"}
SPIEL_VK_HINWEIS = "Startet Wiggles direkt mit allen eingebauten Mods – der Modmanager muss dafür nicht laufen."


def spiel_verknuepfung_anlegen(sp):
    r"""22.12. (Nutzer): Zweite Verknuepfung „Diggles United - Spiel“ (Desktop + Startmenue/Anwendungsmenue): startet Wiggles direkt, ohne
    Modmanager-Seite. Ziel ist der Starter „dre_modmanager.py --spiel-starten“ (pythonw, kein Fenster): dieselbe Logik wie der Knopf
    „Spiel starten“ (Steam/GOG, Großer Speicher = Diggles_laa.exe, die nach einem Steam-Update erneuert wird), danach beendet er sich.
    So bleibt die Verknuepfung richtig, auch wenn LAA spaeter ein- oder ausgeschaltet wird."""
    import subprocess, base64
    if not spielordner_ok(sp): return {"ok": False, "fehler": "Spielordner nicht gefunden (Diggles.exe fehlt)"}
    steam = "steamapps" in sp.replace("\\", "/").lower()
    l = einstellungen().get("sprache") or "de"
    name = SPIEL_VK_NAME.get(l, SPIEL_VK_NAME["de"])
    skript = os.path.join(HIER, "dre_modmanager.py")
    if sys.platform.startswith("win"):
        py = os.path.join(WURZEL, "python", "pythonw.exe")
        if not os.path.isfile(py):   # Start aus dem Repo: pythonw neben dem laufenden Python
            py = os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "pythonw.exe")
            if not os.path.isfile(py): py = sys.executable
        ps = ("$ErrorActionPreference='Stop'; $s=New-Object -ComObject WScript.Shell; "
              "foreach($o in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'))){ if(-not $o){continue}; "
              "$p=Join-Path $o ($env:DU_NAME+'.lnk'); $l=$s.CreateShortcut($p); $l.TargetPath=$env:DU_ZIEL; "
              "$l.Arguments=$env:DU_ARG; $l.WorkingDirectory=$env:DU_DIR; $l.IconLocation=$env:DU_ICO+',0'; "
              "$l.Description=$env:DU_NAME; $l.Save(); Write-Output $p }")
        env = dict(os.environ, DU_NAME=name, DU_ZIEL=py, DU_ARG='"' + skript + '" --spiel-starten', DU_DIR=HIER, DU_ICO=os.path.join(HIER, "diggles_united.ico"))
        try:
            r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand",
                                base64.b64encode(ps.encode("utf-16-le")).decode("ascii")], capture_output=True, timeout=60, env=env,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.TimeoutExpired) as e:
            return {"ok": False, "fehler": f"Verknüpfung nicht angelegt (PowerShell): {e}"}
        aus = r.stdout.decode("utf-8", "replace") if r.stdout else ""
        pfade = [z.strip() for z in aus.splitlines() if z.strip().lower().endswith(".lnk")]
        if r.returncode != 0 or not pfade:
            f = (r.stderr or b"").decode("utf-8", "replace").strip().splitlines()
            return {"ok": False, "fehler": "Verknüpfung nicht angelegt: " + (f[0] if f else f"PowerShell-Code {r.returncode}")}
        return {"ok": True, "pfade": pfade, "hinweis": SPIEL_VK_HINWEIS}
    if sys.platform.startswith("linux"):
        if not steam: return {"ok": False, "fehler": "Die GOG-Fassung bitte unter Linux über Lutris, Heroic oder Wine starten."}
        def q(x):
            return '"' + "".join("\\" + c if c in '"`$\\' else c for c in x) + '"'
        exe = "python3 " + q(skript) + " --spiel-starten"
        inhalt = ("[Desktop Entry]\nType=Application\nName=" + name + "\nComment=Diggles United – Wiggles mit Mods starten\n"
                  "Exec=" + exe.replace("\\", "\\\\").replace("%", "%%") + "\nPath=" + HIER + "\nIcon=" + os.path.join(HIER, "diggles_united.png") + "\nTerminal=false\nCategories=Game;\n")
        ziele = [os.path.join(os.path.expanduser("~"), ".local", "share", "applications")]
        try:
            d = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True, timeout=5).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            d = ""
        if not d or d == os.path.expanduser("~"): d = os.path.join(os.path.expanduser("~"), "Desktop")
        if os.path.isdir(d): ziele.insert(0, d)
        pfade = []
        for o in ziele:
            try:
                os.makedirs(o, exist_ok=True); p = os.path.join(o, "diggles-united-spiel.desktop")
                open(p, "w", encoding="utf-8").write(inhalt); os.chmod(p, 0o755); pfade.append(p)
            except OSError:
                pass
        if not pfade: return {"ok": False, "fehler": "Verknüpfung nicht angelegt (kein Schreibzugriff)."}
        return {"ok": True, "pfade": pfade, "hinweis": SPIEL_VK_HINWEIS}
    return {"ok": False, "fehler": "Verknüpfungen gibt es nur unter Windows und Linux."}


def spiel_starten_allein():
    """22.12.: Starter der Spiel-Verknuepfung (--spiel-starten): Wiggles starten wie der Knopf, Fehler als Meldungsfenster, dann Ende."""
    sp = einstellungen().get("spielordner", "")
    try: r = spiel_starten(sp)
    except Exception as ex: r = {"ok": False, "fehler": f"{type(ex).__name__}: {ex}"}
    if r.get("ok"):
        vorschau_auffrischen(sp, warten=True)   # neue Editor-Karten bekommen ihr Lobby-Vorschaubild (wie beim Knopf), dauert meist < 1 s
        return 0
    t = "Diggles United: " + str(r.get("fehler") or "Start nicht möglich")
    mm_fehler("Spiel-Verknüpfung: " + t)
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, t, "Diggles United", 0x30)
        except Exception: pass
    else:
        import subprocess
        try: subprocess.run(["notify-send", "Diggles United", t], timeout=5)
        except Exception: print(t)
    return 1

SPIEL_LAEUFT_TEXT = "Wiggles läuft noch – bitte Wiggles beenden und dann noch einmal klicken. Es wurde nichts geändert."   # W2740
ZUGRIFF_TEXT = "Zugriff verweigert – der Spielordner ist schreibgeschützt oder eine Datei ist von einem anderen Programm geöffnet. Modmanager einmal als Administrator starten oder den Ordner freigeben."   # Review 12.12.


def spiel_offen():
    """10.12.: Laeuft Diggles gerade? (Windows: tasklist, sonst pgrep -x) - None = unbekannt."""
    import subprocess
    try:
        if sys.platform.startswith("win"):
            # W2628 (10.12.): tasklist schreibt in der OEM-Codepage (cp850); "keine Aufgaben ... ausgefuehrt" enthaelt ein ue (0x81), das mit
            # text=True (cp1252) nicht dekodierbar war -> stdout None -> AttributeError, der Knopf blieb auf "Wiggles laeuft". Jetzt Bytes lesen.
            # W2740 (11.12.): auch Diggles_laa.exe (4-GB-Fassung) - vorher nur Diggles.exe, dann hielt "Uebernehmen und anwenden" Wiggles fuer beendet -> Errno 13
            r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Diggles*", "/NH"], capture_output=True, timeout=10,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            o = (r.stdout or b"").lower()
            return b"diggles.exe" in o or b"diggles_laa.exe" in o
        r = subprocess.run(["pgrep", "-x", "-i", "diggles(_laa)?\\.exe"], capture_output=True, text=True, timeout=10)
        return r.returncode == 0
    except Exception:
        return None


def spielstand_dateien(gs):
    """Spielstaende im Ordner Gamesave: *.sav und ihre Begleitdateien *.sav.mp (andere Dateien, z. B. steam_autocloud.vdf, bleiben)."""
    try: return sorted(f for f in os.listdir(gs) if os.path.isfile(os.path.join(gs, f)) and f.lower().endswith((".sav", ".sav.mp", ".sav.stat", ".sav.formen")))   # C9: .stat = Partie-Statistik; 12.12.: .formen (Huelle 127o, Formsperre)
    except OSError: return []


def archiv_ordner(sp):
    """A1 (Nutzer 10.12.): Archiv liegt in <Spielordner>/Gamesave-Archiv - NICHT in data/Gamesave, denn das Spiel listet auch Unterordner von
    Gamesave im Lade-Fenster (Befund 10.12. 03:30), und Gamesave gehoert zur Steam-Cloud."""
    return os.path.join(sp, "Gamesave-Archiv")


def archiv_altort_umziehen(sp):
    """A1: Archiv-Ordner der Fassung v1.0.6 (data/Gamesave/Archiv/<Datum>) an den neuen Ort verschieben - nur bei beendetem Spiel.
    Rueckgabe: Anzahl umgezogener Datums-Ordner."""
    alt = os.path.join(sp, "data", "Gamesave", "Archiv")
    if not os.path.isdir(alt) or spiel_offen(): return 0
    neu = archiv_ordner(sp); n = 0
    try:
        os.makedirs(neu, exist_ok=True)
        for x in sorted(os.listdir(alt)):
            q = os.path.join(alt, x); z = os.path.join(neu, x)
            if os.path.exists(z): z += "-alt"
            if os.path.exists(z): continue
            os.replace(q, z); n += 1
        if not os.listdir(alt): os.rmdir(alt)
    except OSError: pass
    return n


def spielstaende_info(sp):
    """10.12. (Nutzer): Anzahl/Groesse der Spielstaende und der Archiv-Ordner fuer den Bereich „Speicherstände“."""
    gs = os.path.join(sp, "data", "Gamesave")
    umgezogen = archiv_altort_umziehen(sp)
    d = spielstand_dateien(gs)
    n = sum(1 for f in d if f.lower().endswith(".sav"))
    mb = sum(os.path.getsize(os.path.join(gs, f)) for f in d) / 1048576
    ar = archiv_ordner(sp); archive = []
    try: archive = sorted((x for x in os.listdir(ar) if os.path.isdir(os.path.join(ar, x))), reverse=True)
    except OSError: pass
    return {"ok": True, "anzahl": n, "mb": round(mb, 1), "archive": archive, "umgezogen": umgezogen,
            "alt_offen": os.path.isdir(os.path.join(gs, "Archiv"))}


# A1b (Windows-Test W2597, 10.12.): Steam-Cloud gleicht data/Gamesave/*.sav ab. Fehlt eine .sav beim naechsten STEAM-START, holt Steam sie aus
# der Cloud zurueck (ohne .mp-Begleitdatei); vergessen wird sie erst, wenn sie beim BEENDEN des Spiels fehlt. Darum merkt sich der Modmanager die
# archivierten Namen (Gamesave-Archiv/steam_cloud_offen.json) und raeumt zurueckgeholte Kopien weg, waehrend Wiggles laeuft (nur wenn sie
# byte-gleich mit der Archiv-Kopie sind - die liegt ja schon im Archiv, verloren geht nichts). Nach einem Spiel-Lauf ohne die Datei ist der
# Eintrag erledigt. Ohne Steam-Cloud (GOG, Offline) passiert nichts weiter.
def _cloud_liste(sp):
    try: return json.load(open(os.path.join(archiv_ordner(sp), "steam_cloud_offen.json"), encoding="utf-8"))
    except (OSError, ValueError): return {}


def _cloud_liste_schreiben(sp, l):
    f = os.path.join(archiv_ordner(sp), "steam_cloud_offen.json")
    try:
        if l: os.makedirs(archiv_ordner(sp), exist_ok=True); json.dump(l, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        elif os.path.exists(f): os.remove(f)
    except OSError: pass


def _md5(p):
    import hashlib
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def cloud_rueckkehrer_pflegen(sp, laeuft=None):
    """A1b: einmal pruefen (vom Waechter-Faden jede Minute). Rueckgabe: Anzahl weggeraeumter Rueckkehrer."""
    l = _cloud_liste(sp)
    if not l: return 0
    if laeuft is None: laeuft = spiel_offen()
    gs = os.path.join(sp, "data", "Gamesave"); n = 0; geaendert = False
    for name, e in list(l.items()):
        p = os.path.join(gs, name)
        if laeuft:
            if os.path.isfile(p):
                try: gleich = _md5(p) == e.get("md5")
                except OSError: gleich = False
                if gleich:
                    try: os.remove(p); n += 1; e["ohne"] = True; geaendert = True
                    except OSError: pass
                else: del l[name]; geaendert = True   # andere Datei gleichen Namens (neu gespeichert) - nicht anfassen, Eintrag erledigt
            elif not e.get("ohne"): e["ohne"] = True; geaendert = True
        elif e.get("ohne") and not os.path.isfile(p): del l[name]; geaendert = True   # Lauf ohne die Datei beendet -> Cloud hat sie vergessen
    if geaendert: _cloud_liste_schreiben(sp, l)
    return n


def cloud_waechter_starten():
    import threading, time
    def lauf():
        while True:
            time.sleep(60)
            try:
                sp = einstellungen().get("spielordner", "")
                if sp: cloud_rueckkehrer_pflegen(sp)
            except Exception: pass
    threading.Thread(target=lauf, daemon=True).start()


# C2 (Nutzer 10.12.): Absturz-Erkennung. Die Huelle schreibt bei einem Absturz "UNBEHANDELTE AUSNAHME ..." ins Protokoll. Der Modmanager
# fragt je Absturz einmal, ob ein Fehlerbericht gemacht werden soll (Schluessel: Startzeile des Laufs + Absturzzeile, gemerkt in einstellungen.json).
def absturz_info(sp):
    lp = os.path.join(sp, "diggles_re_net.log")
    try:
        n = os.path.getsize(lp)
        with open(lp, "rb") as f: f.seek(max(0, n - 4000000)); t = f.read().decode("latin-1", "replace")
    except OSError: return {"neu": False}
    i = t.rfind("UNBEHANDELTE AUSNAHME")
    if i < 0: return {"neu": False}
    zs = t.rfind("\n", 0, i) + 1; ze = t.find("\n", i); zeile = t[zs:ze if ze > 0 else len(t)].strip()
    s = t.rfind(" aktiv (Lauscher", 0, i); start = t[t.rfind("\n", 0, s) + 1:s].strip() if s >= 0 else ""
    import hashlib
    schl = hashlib.md5((start + "|" + zeile).encode("latin-1", "replace")).hexdigest()[:16]
    if schl in (einstellungen().get("absturz_gesehen") or []): return {"neu": False}
    m = re.search(r"VA ([0-9a-f]{8})", zeile)
    return {"neu": True, "schluessel": schl, "zeit": zeile[:8], "adresse": m.group(1) if m else "", "zeile": zeile[:200],
            "danach_gestartet": t.find(" aktiv (Lauscher", i) >= 0}


# C3 (Nutzer 10.12.): Steam-Update-Waechter. Ein Steam-Update oder "Dateien ueberpruefen" setzt die Spieldateien zurueck (dann fehlt auch die
# Huelle). Beim Oeffnen und vor "Spiel starten" vergleicht der Modmanager die eingebauten Dateien mit dem zuletzt angewendeten Pack (dre_stand.json).
def einbau_pruefen(sp):
    try: a = json.load(open(dre_pack.stand_datei(sp), encoding="utf-8"))
    except (OSError, ValueError): return {"ok": True, "pack": ""}
    # dre_stand.json fuehrt Mod-NAMEN (je Name kann es mehrere Fassungen geben). Kandidaten fuer die genauen Ordner: 1. was dieser Modmanager
    # zuletzt angewendet hat (zuletzt_angewendet.json), 2. eine Pack-Datei gleichen Namens im Pack-Ordner, 3. je Name die neueste Fassung.
    # Genommen wird der erste Kandidat, dessen Pruefsumme zur gespeicherten passt - sonst keine Warnung (Zuordnung unsicher).
    kand = []
    try:
        z = json.load(open(os.path.join(HIER, "zuletzt_angewendet.json"), encoding="utf-8"))
        if z.get("pruefsumme") == a.get("pruefsumme"): kand.append(z.get("ids") or [])
    except (OSError, ValueError): pass
    try:
        pk = pfad(einstellungen()["packordner"])
        for f in sorted(os.listdir(pk)):
            if not f.endswith(".json"): continue
            try: pj = json.load(open(os.path.join(pk, f), encoding="utf-8"))
            except (OSError, ValueError): continue
            if isinstance(pj, dict) and isinstance(pj.get("mods"), list) and a.get("pack") in (pj.get("name"), f"{pj.get('name')} {pj.get('version')}", f"{pj.get('name')} v{pj.get('version')}"): kand.append(pj["mods"])
    except (OSError, KeyError): pass
    try:
        kat = [m for m in katalog() if "fehler" not in m]; ids = []
        for n in a.get("mods") or []:
            k = [m for m in kat if m.get("name") == n or m.get("id") == n]
            k.sort(key=lambda m: ("/" in m["id"], -int(str(m.get("version") or 0).split(".")[0]) if str(m.get("version") or 0).split(".")[0].isdigit() else 0))
            if not k: ids = None; break
            ids.append(k[0]["id"])
        if ids: kand.append(ids)
    except Exception: pass
    erg = None
    for ids in kand:
        try: e2, pz = dre_pack.pruefen(sp, mods_laden(ids))
        except Exception: continue
        if not a.get("pruefsumme") or pz == a.get("pruefsumme"): erg = e2; break
    if erg is None: return {"ok": False, "pack": a.get("pack", ""), "fehler": "Zuordnung unsicher"}
    falsch = [f for f, ok in erg if not ok]
    return {"ok": True, "pack": a.get("pack", ""), "mods": ids, "falsch": len(falsch), "beispiele": falsch[:5],
            "huelle": not any(f.lower().endswith("tcl83.dll") for f in falsch)}


# C4 (Nutzer 10.12.): Pack-Code, den die Huelle beim Beitritt vom Host bekommen hat (diggles_re_host_packcode.txt) - einmal je Datei-Zeitstempel
# fragen, ob er uebernommen werden soll. Gleicher Stand wie hier -> keine Frage.
# 13.12. (Nutzer, Hülle ab nacht127s): Der Host schickt den Code bei JEDEM Beitritt (auch bei gleichem Stand) und er enthält die Parteien des
# Hosts. Gefragt wird, wenn die Pack-Prüfsumme anders ist (pack_anders: „Übernehmen und anwenden“, Parteien kommen mit) ODER nur die Parteien
# anders sind (parteien_anders: „Übernehmen“ schreibt nur die Parteien, ohne Anwenden). Je Fall ein eigener „gesehen“-Zeitstempel.
# 13.12. abends (Nutzer, Hülle ab nacht128h): Editor-Karte des Hosts übernehmen wie den Stand. Fehlt dem Gast die Lobby-Karte des Hosts
# (multi_dm_dre_*.tcl aus dem Karteneditor) oder ist sie anders, holt die Hülle sie über die Spielverbindung (Syst 78) und legt sie als
# diggles_re_host_karte.tcl (+ .txt: Name, Hash) ab. Übernehmen: Karte wird wie beim Import im Editor gelesen und neu geschrieben (nur
# Inhalt, den der Editor selbst schreibt - eine Karte ist ein Spielskript, kein fremder Tcl-Code). Ist die Neufassung bytegleich, kommt die
# Datei des Hosts unverändert ins Spiel (gleicher Hash -> keine erneute Anfrage). Eine vorhandene eigene Fassung wird vorher gesichert.
def _karteneditor():
    p = os.path.join(HIER, "..", "karteneditor")
    if p not in sys.path: sys.path.insert(0, p)
    import dre_karteneditor
    return dre_karteneditor

def _host_karte_lesen(sp):
    import time as _t
    ft, fi = os.path.join(sp, "diggles_re_host_karte.tcl"), os.path.join(sp, "diggles_re_host_karte.txt")
    try:
        name = open(fi, encoding="ascii", errors="replace").read().split()[0]
        inhalt = open(ft, "rb").read(); zeit = int(os.path.getmtime(ft))
    except (OSError, IndexError): return None
    if _t.time() - zeit > 30 * 60: return None   # 16.12. (Nutzer: Meldung kam Stunden nach der Lobby, Host gar nicht mehr da): 12 h -> 30 min
    ke = _karteneditor()
    if not ke._eigen(name) or ke.KENNZEILE.encode("latin-1") not in inhalt[:600]: return None
    titel, spieler = name[13:-4].replace("_", " "), 0
    m = re.match(rb"//\s*(\d)P_(\S+)", inhalt)
    if m: spieler, titel = int(m.group(1)), m.group(2).decode("latin-1").replace("_", " ")
    return {"name": name, "inhalt": inhalt, "zeit": zeit, "titel": titel, "spieler": spieler}

def host_karte(sp):
    h = _host_karte_lesen(sp)
    if not h or einstellungen().get("host_karte_gesehen") == h["zeit"]: return {"neu": False}
    if spiel_offen() is False: return {"neu": False}   # 16.12.: nur solange Wiggles läuft (die Karte gilt für die offene Lobby)
    ziel = os.path.join(sp, "data", "GameScripts", h["name"])
    if _karteneditor()._vom_mod(ziel): return {"neu": False}   # Karte aus dem Mod-Pack: dafür gibt es „Stand übernehmen“
    try:
        if open(ziel, "rb").read() == h["inhalt"]: return {"neu": False}
    except OSError: pass
    return {"neu": True, "zeit": h["zeit"], "name": h["name"], "titel": h["titel"], "spieler": h["spieler"], "vorhanden": os.path.isfile(ziel)}

def host_karte_uebernehmen(sp):
    import tempfile, shutil, time as _t
    h = _host_karte_lesen(sp)
    if not h: return {"ok": False, "fehler": "Keine Karte vom Host da."}
    ke = _karteneditor(); w = []
    if ke._vom_mod(os.path.join(sp, "data", "GameScripts", h["name"])): return {"ok": False, "fehler": "Diese Karte gehört zum Mod-Pack – bitte den Stand des Hosts übernehmen."}
    gs = os.path.join(sp, "data", "GameScripts"); ziel = os.path.join(gs, h["name"])
    stempel = _t.strftime("%Y%m%d_%H%M%S"); sich = {}
    with tempfile.TemporaryDirectory() as td:
        tp = os.path.join(td, h["name"]); open(tp, "wb").write(h["inhalt"])
        try: k = ke.karte_lesen(tp)
        except Exception as ex: return {"ok": False, "fehler": "Karte nicht lesbar: " + str(ex)[:150]}
        if not k.get("titel") or not k.get("bausteine"): return {"ok": False, "fehler": "Karte ohne Namen oder Bausteine."}
        slug_datei = f"multi_dm_dre_{ke.slug(k['titel'])}.tcl"
        for f in {h["name"], slug_datei}:   # vorhandene eigene Fassungen sichern (der Editor schreibt nach data/GameScripts/<slug>)
            q = os.path.join(gs, f)
            if os.path.isfile(q): sich[f] = open(q, "rb").read()
        alt_k, alt_s = ke.KARTEN, ke.SICHERUNG
        ke.KARTEN, ke.SICHERUNG = os.path.join(td, "k"), os.path.join(td, "k", "s")   # eigene Editor-Sicherungen/ausgeschaltete Karten nicht anfassen
        try: datei = ke.karte_schreiben(sp, k, w)
        finally: ke.KARTEN, ke.SICHERUNG = alt_k, alt_s
        neu = open(os.path.join(gs, datei), "rb").read()
    if datei != h["name"]:   # Titel ergibt einen anderen Dateinamen -> dortige Datei wiederherstellen bzw. entfernen
        if datei in sich: open(os.path.join(gs, datei), "wb").write(sich[datei])
        else: os.remove(os.path.join(gs, datei))
    genau = neu == h["inhalt"]
    if h["name"] in sich:
        os.makedirs(ke.SICHERUNG, exist_ok=True)
        open(os.path.join(ke.SICHERUNG, h["name"][:-4] + ".vor_host_" + stempel + ".tcl"), "wb").write(sich[h["name"]])
    open(ziel, "wb").write(h["inhalt"] if genau else neu)
    aus = os.path.join(ke.KARTEN, h["name"])   # gleichnamige ausgeschaltete Karte ist überholt
    if os.path.isfile(aus): os.remove(aus)
    for end in (".tga", ".pos"):
        try: os.remove(os.path.join(sp, "data", "GUI", "docpix", "dre_vorschau", h["name"][:-4] + end))
        except OSError: pass
    vorschau_auffrischen(sp)
    e = einstellungen(); e["host_karte_gesehen"] = h["zeit"]; speichere_einstellungen(e)
    for _f in ("diggles_re_host_karte.tcl", "diggles_re_host_karte.txt"):   # W2897: Übergabedateien nach dem Übernehmen wegräumen
        try: os.remove(os.path.join(sp, _f))
        except OSError: pass
    return {"ok": True, "titel": h["titel"], "datei": h["name"], "genau": genau, "gesichert": h["name"] in sich, "warnungen": w}

def host_pack(sp):
    import time as _t
    f = os.path.join(sp, "diggles_re_host_packcode.txt")
    try: code = open(f, encoding="ascii", errors="replace").read().strip(); zeit = int(os.path.getmtime(f))
    except OSError: return {"neu": False}
    if _t.time() - zeit > 12 * 3600: return {"neu": False}   # Code älter als 12 h = alte Sitzung
    e = einstellungen()
    # 11.12. (W2719): Pack-Frage veraltet, wenn seit dem Beitritt hier ein Pack angewendet wurde (Stand-Datei jünger) - vorher blieb die Frage
    # nach V261 stehen, obwohl Host und Gast längst gemeinsam auf V264 waren. Parteien: veraltet, wenn die eigene Parteien-Datei seit dem
    # Beitritt geschrieben wurde (übernommen oder bewusst selbst geändert - sonst käme die Frage bei jeder eigenen Änderung wieder).
    try: stand_neuer = os.path.getmtime(dre_pack.stand_datei(sp)) > zeit
    except OSError: stand_neuer = False
    try: parteien_neuer = os.path.getmtime(os.path.join(sp, "diggles_re_parteien.txt")) > zeit
    except OSError: parteien_neuer = False
    pack_aus = e.get("host_pack_gesehen") == zeit or stand_neuer
    parteien_aus = e.get("host_parteien_gesehen") == zeit or parteien_neuer
    if pack_aus and parteien_aus: return {"neu": False}
    try: c, fehlt, anders = pack_code_lesen(code)
    except Exception as ex: return {"neu": False, "fehler": str(ex)[:200]}
    hier = ""
    try: hier = json.load(open(dre_pack.stand_datei(sp), encoding="utf-8")).get("pruefsumme", "")
    except (OSError, ValueError): pass
    pack_anders = not pack_aus and not (c.get("summe") and c.get("summe") == hier)
    parteien_anders = not parteien_aus and isinstance(c.get("parteien"), dict) and not parteien_gleich(c["parteien"], parteien_lesen(sp))
    if not pack_anders and not parteien_anders: return {"neu": False}
    return {"neu": True, "zeit": zeit, "code": code, "name": c.get("name", ""), "summe": c.get("summe", ""), "fehlt": fehlt if pack_anders else [],
            "pack_anders": pack_anders, "parteien_anders": parteien_anders, "mit_parteien": isinstance(c.get("parteien"), dict),
            "host": _host_name(sp, zeit)}


def _host_name(sp, zeit):
    """13.12.: Wer ist der Host? Die Hülle legt nur den Code ab (ohne Absender). Bekannt ist die Adresse nur, wenn über den Modmanager bzw.
    „#menue beitreten“ beigetreten wurde (diggles_re_beitreten.txt „… Host <IP>“, höchstens 30 min vom Code entfernt); der Name kommt dann aus
    freunde_gesehen.json bzw. der Freundesliste. Leer = unbekannt (die Seite schreibt dann „vom Host“)."""
    p = os.path.join(sp, "diggles_re_beitreten.txt")
    try:
        if abs(os.path.getmtime(p) - zeit) > 1800: return ""
        bt = open(p, encoding="utf-8", errors="replace").read()
        m = re.search(r"\bHost (\d{1,3}(?:\.\d{1,3}){3})\b", bt)
    except OSError: return ""
    titel = ""
    if not m and re.search(r"\bUNGLEICH\b", bt):
        # 21.12. (Plan 2112N V1, Test mit Windows): Bei anderen Mods schreibt die Hülle nur „UNGLEICH …“ ohne Host-Adresse – gerade dann wird
        # übernommen. Adresse und Lobby-Titel (= Spielername des Hosts) stehen in der letzten Zeile „Beitreten: LOBBY beigetreten: '<Titel>' <IP>“.
        try:
            with open(os.path.join(sp, "diggles_re_net.log"), "rb") as f:
                f.seek(0, 2); f.seek(max(0, f.tell() - 400000))
                treffer = re.findall(rb"Beitreten: LOBBY beigetreten: '([^'\r\n]{0,80})' (\d{1,3}(?:\.\d{1,3}){3}),", f.read())
            if treffer:
                titel = treffer[-1][0].decode("latin-1").split(" (")[0].strip()
                m = re.match(r"(.*)", treffer[-1][1].decode("ascii"))
        except OSError: pass
    if not m: return ""
    ip, nm = m.group(1), ""
    try: nm = str((json.load(open(os.path.join(HIER, "freunde_gesehen.json"), encoding="utf-8")).get(ip) or {}).get("name", ""))
    except (OSError, ValueError, AttributeError): pass
    if not nm:
        try:
            for z in open(os.path.join(sp, "diggles_re_hosts.txt"), encoding="utf-8", errors="replace"):
                a, _, n = z.partition("#")
                if n.strip() and ip in a.replace("=", " ").split(): nm = n.strip(); break
        except OSError: pass
    if not nm: nm = titel
    return f"{nm[:24]} ({ip})" if nm else ip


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

# C5 (Nutzer 10.12.): Einrichtungs-Assistent beim ersten Start - Spielordner suchen (Steam-Bibliotheken, GOG-Standardorte; nur lokal).
def spielordner_ok(p):
    return bool(p) and os.path.isdir(os.path.join(p, "data")) and any(os.path.isfile(os.path.join(p, x)) for x in ("Diggles.exe", "diggles.exe"))


def spielordner_suchen():
    kand = []; name = "Diggles The Myth of Fenris"; home = os.path.expanduser("~")
    steam = [os.path.join(home, ".steam", "steam"), os.path.join(home, ".local", "share", "Steam"),
             os.path.join(home, ".var", "app", "com.valvesoftware.Steam", ".local", "share", "Steam")]
    if os.name == "nt":
        steam += [r"C:\Program Files (x86)\Steam", r"C:\Program Files\Steam"]
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k: steam.insert(0, winreg.QueryValueEx(k, "SteamPath")[0].replace("/", "\\"))
        except Exception: pass
    bib = []
    for s in steam:
        bib.append(s)
        try:
            for m in re.finditer(r'"path"\s+"([^"]+)"', open(os.path.join(s, "steamapps", "libraryfolders.vdf"), encoding="utf-8", errors="replace").read()):
                bib.append(m.group(1).replace("\\\\", "\\"))
        except OSError: pass
    for b in bib: kand.append(os.path.join(b, "steamapps", "common", name))
    if os.name == "nt":
        for b in (r"C:\GOG Games", r"C:\Program Files (x86)\GOG Galaxy\Games", r"C:\Program Files\GOG Galaxy\Games", r"D:\GOG Games"):
            kand += [os.path.join(b, x) for x in ("Diggles", "Diggles - The Myth of Fenris", name)]
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\GOG.com\Games") as k:
                for i in range(winreg.QueryInfoKey(k)[0]):
                    try:
                        with winreg.OpenKey(k, winreg.EnumKey(k, i)) as g:
                            if "diggles" in str(winreg.QueryValueEx(g, "gameName")[0]).lower(): kand.insert(0, winreg.QueryValueEx(g, "path")[0])
                    except OSError: pass
        except Exception: pass
    else:
        for b in (os.path.join(home, "Games"), os.path.join(home, "Games", "Heroic"), os.path.join(home, "GOG Games")):
            try: kand += [os.path.join(b, x) for x in os.listdir(b) if "diggles" in x.lower()]
            except OSError: pass
        kand = [os.path.join(k, "drive_c", "GOG Games", "Diggles") if os.path.isdir(os.path.join(k, "drive_c")) else k for k in kand]
    out = []
    for k in kand:
        r = os.path.realpath(k)
        if spielordner_ok(k) and r not in [os.path.realpath(x["pfad"]) for x in out]: out.append({"pfad": k, "art": "Steam" if "steamapps" in k.replace("\\", "/").lower() else "GOG"})
    return out


def absturz_gesehen(schl):
    e = einstellungen(); l = [x for x in (e.get("absturz_gesehen") or []) if x != schl][-19:] + [str(schl)[:16]]
    e["absturz_gesehen"] = l; speichere_einstellungen(e); return {"ok": True}


def spielstaende_archivieren(sp, behalten=0):
    """10.12. (Nutzer): alle Spielstaende (*.sav + Begleitdateien) nach <Spielordner>/Gamesave-Archiv/<Datum_Uhrzeit>/ verschieben - das Lade-Menue wird
    wieder uebersichtlich, nichts wird geloescht (zurueck: Dateien aus dem Archiv-Ordner zurueck nach Gamesave schieben). Seit A1b auch bei
    laufendem Spiel (dann vergisst die Steam-Cloud die Staende beim Beenden; sonst raeumt cloud_rueckkehrer_pflegen zurueckgeholte Kopien weg)."""
    gs = os.path.join(sp, "data", "Gamesave")
    if not os.path.isdir(gs): return {"ok": False, "fehler": "Spielstand-Ordner nicht gefunden (Spielordner prüfen)"}
    d = spielstand_dateien(gs)
    if behalten > 0:   # 10.12. (Nutzer): Haken „die 20 neuesten behalten“ - die neuesten *.sav samt Begleitdatei bleiben im Spiel
        savs = sorted((f for f in d if f.lower().endswith(".sav")), key=lambda f: os.path.getmtime(os.path.join(gs, f)), reverse=True)
        bleibt = {f.lower() + e for f in savs[:behalten] for e in ("", ".mp", ".stat", ".formen")}   # 12.12.: + .formen
        d = [f for f in d if f.lower() not in bleibt]
    if not any(f.lower().endswith(".sav") for f in d): return {"ok": False, "fehler": "Keine Spielstände zum Archivieren."}
    import time
    archiv_altort_umziehen(sp)
    ziel = os.path.join(archiv_ordner(sp), time.strftime("%Y-%m-%d_%H-%M"))
    if os.path.exists(ziel): ziel += time.strftime("-%S")
    os.makedirs(ziel)
    n = 0; fehler = []; cl = _cloud_liste(sp)
    for f in d:
        try:
            if f.lower().endswith(".sav"): cl[f] = {"md5": _md5(os.path.join(gs, f)), "ohne": False}
            os.replace(os.path.join(gs, f), os.path.join(ziel, f)); n += f.lower().endswith(".sav")
        except OSError as e: fehler.append(f"{f}: {e}"); cl.pop(f, None)
    _cloud_liste_schreiben(sp, cl)
    return {"ok": not fehler, "anzahl": n, "pfad": ziel, "fehler": "; ".join(fehler[:5])}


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
            r = subprocess.run([prog, "status", "--json"], capture_output=True, text=True, timeout=4,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))   # Review 2412 Fund 4: unter pythonw sonst kurzes Konsolenfenster
            j = json.loads(r.stdout or "{}")
            se = j.get("Self") or {}
            ts["ich"] = next((x for x in se.get("TailscaleIPs", []) if "." in x), ""); ts["name"] = se.get("HostName", "")
            for pe in (j.get("Peer") or {}).values():
                ip = next((x for x in pe.get("TailscaleIPs", []) if "." in x), "")
                if ip: ts["geraete"].append({"name": re.sub(r"[^A-Za-z0-9_-]", "", pe.get("HostName", ""))[:30], "ip": ip, "online": bool(pe.get("Online")), "os": pe.get("OS", "")})
        except (OSError, ValueError, subprocess.SubprocessError) as ex:
            ts["fehler"] = str(ex)[:120]
    heim = [ip for ip in heim if ip != ts["ich"] and not ip.startswith("100.")] or heim
    # 12.12. (Radmin-Test W2733): Radmin VPN (26.x) und Hamachi (25.x) eigens zeigen, nicht als "Heimnetz"
    vpn = [{"ip": ip, "art": "Radmin VPN" if ip.startswith("26.") else "Hamachi"} for ip in heim if ip.startswith(("26.", "25."))]
    heim = [ip for ip in heim if not ip.startswith(("26.", "25."))]
    return {"heimnetz": heim, "vpn": vpn, "tailscale": ts, "rechner": socket.gethostname()}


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
            t.update(ok=False, text="PC antwortet, aber kein Diggles-Host offen: beim Host eine Lobby öffnen (Mehrspieler → Freies Spiel oder Koop-Kampagne)")
        except socket.timeout:
            t.update(ok=False, text="keine Antwort – PC aus, falsche Adresse, Tailscale nicht verbunden oder Firewall blockt Port 12345")
        except OSError as ex:
            t.update(ok=False, text=f"nicht erreichbar ({ex.strerror or ex}) – Adresse/Netz prüfen")
        erg.append(t)
    return erg


# Plan 1212 Punkt 6 (Nutzer 10.12. 17:53): Offene Spiele - die Huelle des Hosts (ab nacht123) beantwortet auf UDP 12346 "DRE?status"
# (Zustand, Modus, Karte, Spieler, Regeln, Pack). Gefragt werden die Adressen aus der Mitspieler-Liste und (ab 11.12.) per Rundsendung das Heimnetz; kein Beitreten ueber diesen Weg.
OS_PORT = 12346
_os_cache = {"zeit": 0, "erg": None}


def _os_ziele(sp):
    import socket
    ziele = []
    try: zeilen = open(os.path.join(sp, "diggles_re_hosts.txt"), encoding="utf-8", errors="replace").read().splitlines()
    except OSError: zeilen = []
    for z in zeilen[:16]:
        roh = z.split("#")[0].strip()
        if not roh or roh.startswith("lokal="): continue
        if roh.startswith("extern="): roh = roh[7:]
        name = z.split("#", 1)[1].strip() if "#" in z else ""
        try: ip = socket.gethostbyname(roh.split()[0])
        except OSError: continue
        if ip not in [x[0] for x in ziele]: ziele.append((ip, name or roh))
    return ziele


def _os_eigene_adressen():
    """IPv4-Adressen dieses PCs (eigene Antwort auf die Rundsendung nicht als „offenes Spiel“ zeigen)."""
    import socket
    a = {"127.0.0.1"}
    try: a.update(i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET))
    except OSError: pass
    try:
        so = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); so.connect(("192.0.2.1", 9)); a.add(so.getsockname()[0]); so.close()
    except OSError: pass
    return a


def _netz_karten():
    """Schicht 11.12. (Plan Punkt 6): IPv4-Adresse + Netzmaske je Netzwerkkarte. Windows: GetIpAddrTable (iphlpapi), sonst „ip -4 -o addr“.
    Rückgabe [(ip, maske)], ohne 127.x; leer, wenn nichts ermittelbar."""
    import socket, struct
    erg = []
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes
            class ROW(ctypes.Structure):
                _fields_ = [("addr", wintypes.DWORD), ("index", wintypes.DWORD), ("mask", wintypes.DWORD), ("bcast", wintypes.DWORD),
                            ("reasm", wintypes.DWORD), ("unused", ctypes.c_ushort), ("typ", ctypes.c_ushort)]
            groesse = wintypes.ULONG(0)
            ctypes.windll.iphlpapi.GetIpAddrTable(None, ctypes.byref(groesse), False)
            puf = ctypes.create_string_buffer(groesse.value + 64)
            if ctypes.windll.iphlpapi.GetIpAddrTable(puf, ctypes.byref(groesse), False) == 0:
                anz = struct.unpack_from("<I", puf.raw, 0)[0]
                for i in range(min(anz, 64)):
                    r = ROW.from_buffer_copy(puf.raw, 4 + i * ctypes.sizeof(ROW))
                    ip = socket.inet_ntoa(struct.pack("<I", r.addr)); m = socket.inet_ntoa(struct.pack("<I", r.mask))
                    if not ip.startswith("127.") and ip != "0.0.0.0": erg.append((ip, m))
        except Exception: pass
    else:
        try:
            import subprocess
            aus = subprocess.run(["ip", "-4", "-o", "addr", "show"], capture_output=True, text=True, timeout=3).stdout
            for z in aus.splitlines():
                t = z.split()
                if "inet" in t:
                    ip, _, bits = t[t.index("inet") + 1].partition("/")
                    if ip.startswith("127."): continue
                    b = int(bits or 24); m = socket.inet_ntoa(struct.pack(">I", (0xffffffff << (32 - b)) & 0xffffffff if b else 0))
                    erg.append((ip, m))
        except Exception: pass
    return erg


def _os_rundsende_ziele(eigene):
    """255.255.255.255 und die Rundsendeadresse JEDER Netzwerkkarte (Adresse | ~Maske) – so erreichen Rundsendungen auch VPN-Netze wie
    Radmin VPN (26.x/8) oder Hamachi (25.x/8); Tailscale (100.64/10) leitet keine Rundsendungen weiter und bleibt außen vor.
    Ohne ermittelbare Masken wie bisher /24 je privater Adresse (Windows schickt 255.255.255.255 sonst nur über eine Karte)."""
    import socket, struct
    z = ["255.255.255.255"]
    karten = _netz_karten()
    for ip, m in karten:
        try:
            a = struct.unpack(">I", socket.inet_aton(ip))[0]; mm = struct.unpack(">I", socket.inet_aton(m))[0]
        except OSError: continue
        if (a >> 22) == (0x64400000 >> 22) or mm == 0xffffffff or mm == 0: continue   # Tailscale 100.64/10, Punkt-zu-Punkt
        b = socket.inet_ntoa(struct.pack(">I", (a & mm) | (~mm & 0xffffffff)))
        if b not in z: z.append(b)
    if len(z) == 1:
        for ip in eigene:
            t = ip.split(".")
            if len(t) == 4 and (t[0] == "10" or ip.startswith("192.168.") or (t[0] == "172" and 16 <= int(t[1]) <= 31) or t[0] in ("25", "26")):
                b = ".".join(t[:3] + ["255"]) if t[0] not in ("25", "26") else t[0] + ".255.255.255"
                if b not in z: z.append(b)
    return z


def _os_saeubern(j):
    """Review 12.12.: Statusantwort eines fremden Rechners auf einfache Werte zuruechtstutzen (Text <= 64 Zeichen, Zahlen als int);
    Listen/Objekte und das nur lokal gebildete Feld "auch" fallen weg."""
    r = {}
    for k, v in j.items():
        if not isinstance(k, str) or k in ("auch", "ip", "name_liste", "heimnetz", "gleich", "in_liste"): continue
        if isinstance(v, bool) or v is None: r[k] = bool(v)
        elif isinstance(v, (int, float)): r[k] = int(v) if v == v and abs(v) < 1e12 else 0
        elif isinstance(v, str): r[k] = v[:64]
    for k in ("plaetze", "belegt", "gast", "seit"):
        try: r[k] = int(r.get(k, 0))
        except (TypeError, ValueError): r[k] = 0
    for k in ("id", "host", "zustand", "huelle", "name", "pack", "summe", "karte"):
        if k in r and not isinstance(r[k], str): r[k] = str(r[k])
    return r


_FR_GES = {"daten": None, "geschrieben": 0, "sperre": None}
def _fr_gesehen(antw):
    """12.12. (Nutzer, Freundesliste F1): je Adresse den zuletzt gemeldeten Spielernamen und die Uhrzeit merken (freunde_gesehen.json neben dem
    Modmanager) - so steht der Name auch da, wenn der Freund offline ist. Geschrieben hoechstens alle 5 min oder wenn ein Name neu ist."""
    import time, threading
    if _FR_GES["sperre"] is None: _FR_GES["sperre"] = threading.Lock()
    with _FR_GES["sperre"]:   # Review 12.12.: ThreadingHTTPServer - zwei Anfragen gleichzeitig
        return dict(_fr_gesehen_innen(antw))


def _fr_gesehen_innen(antw):
    import time
    fn = os.path.join(HIER, "freunde_gesehen.json")
    if _FR_GES["daten"] is None:
        try: _FR_GES["daten"] = json.load(open(fn, encoding="utf-8"))
        except (OSError, ValueError): _FR_GES["daten"] = {}
        if not isinstance(_FR_GES["daten"], dict): _FR_GES["daten"] = {}
        _FR_GES["daten"] = {str(k): {"name": str(v.get("name", ""))[:24], "zeit": int(v.get("zeit", 0) or 0)}
                            for k, v in _FR_GES["daten"].items() if isinstance(v, dict)}
    d = _FR_GES["daten"]; jetzt = int(time.time()); neu = False
    for a in antw:
        for ip in [a["ip"]] + list(a.get("auch", [])):
            alt = d.get(ip, {}); nm = str(a.get("name") or a.get("host") or alt.get("name", ""))[:24]
            if nm != alt.get("name"): neu = True
            d[ip] = {"name": nm, "zeit": jetzt}
    if neu or jetzt - _FR_GES["geschrieben"] > 300:
        try:
            json.dump(d, open(fn + ".neu", "w", encoding="utf-8"), ensure_ascii=False); os.replace(fn + ".neu", fn); _FR_GES["geschrieben"] = jetzt
        except OSError: pass
    return d


def _karten_titel(sp, k):   # 16.12. (W3074): Name wie in der Spiel-Lobby aus der ersten Zeile "// cw_Digital_Veins" der eigenen Kartendatei
    k = str(k or "")
    if not re.fullmatch(r"[A-Za-z0-9_.\-]{1,80}\.tcl", k): return ""
    try:
        with open(os.path.join(sp, "data", "GameScripts", k), encoding="latin-1", errors="replace") as f: z = f.readline().strip()
    except OSError: return ""
    m = re.match(r"//\s*([A-Za-z0-9][A-Za-z0-9_ .\-]{0,50})$", z)
    return m.group(1).replace("_", " ").strip() if m else ""


def offene_spiele(sp, frage=b"DRE?status", warten=1.2):
    import socket, time
    if frage == b"DRE?status" and _os_cache["erg"] is not None and time.time() - _os_cache["zeit"] < 4: return _os_cache["erg"]
    ziele = _os_ziele(sp); erg = []
    eigene = _os_eigene_adressen()
    so = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); so.settimeout(0.2)
    try:
        for ip, _ in ziele:
            try: so.sendto(frage, (ip, OS_PORT))
            except OSError: pass
        # 11.12. (Test 10, W2699): zusätzlich Rundsendung ins Heimnetz - wie die Spieleliste in Wiggles; ohne Mitspieler-Liste sah man
        # sonst nie ein Heimnetz-Spiel. Die Hülle (ab nacht123) beantwortet auch Rundsendungen.
        try:
            so.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            for z in _os_rundsende_ziele(eigene):
                try: so.sendto(frage, (z, OS_PORT))
                except OSError: pass
        except OSError: pass
        ende = time.time() + warten; gesehen = set()
        while time.time() < ende:
            try: d, (ip, _p) = so.recvfrom(65535)
            except socket.timeout: continue
            except OSError: continue
            if ip in gesehen or ip in eigene or not d.startswith(b"DRE!status "): continue
            gesehen.add(ip)
            try: j = json.loads(d[11:].decode("ascii", "replace"))
            except ValueError: continue
            if not isinstance(j, dict): continue
            j = _os_saeubern(j)   # Review 12.12.: Antworten kommen von fremden Rechnern - nur einfache Werte, Zahlen als Zahl, kein "auch"
            j["ip"] = ip; j["name_liste"] = next((n for i, n in ziele if i == ip), "")
            if not j["name_liste"]: j["name_liste"] = (j.get("host") or ip) + " (Heimnetz)"; j["heimnetz"] = True
            erg.append(j)
    finally: so.close()
    hier = ""
    try: hier = json.load(open(dre_pack.stand_datei(sp), encoding="utf-8")).get("pruefsumme", "")
    except (OSError, ValueError): pass
    for j in erg: j["gleich"] = bool(hier) and str(j.get("summe", ""))[:16] == hier[:16]
    # Schicht 11.12. (Plan Punkt 6): derselbe Host über zwei Wege (Heimnetz-Rundsendung + Tailscale-Adresse aus der Liste) -> ein Eintrag.
    # Sicher erkannt nur über die Kennung "id" der Hülle (ab nacht126b, je Spielstart zufällig) - gleicher Name allein reicht nicht
    # (zwei Hosts hinter demselben Router). Bevorzugt wird die direkte Heimnetz-Adresse; die andere steht in "auch".
    def _privat(ip):
        t = ip.split(".")
        return len(t) == 4 and (t[0] == "10" or ip.startswith("192.168.") or (t[0] == "172" and 16 <= int(t[1]) <= 31))
    nach_id = {}; zusammen = []
    for j in erg:
        k = j.get("id")
        if not k: zusammen.append(j); continue
        if k in nach_id:
            alt = nach_id[k]
            besser = _privat(j["ip"]) and not _privat(alt["ip"])
            if besser:
                j.setdefault("auch", []).extend([alt["ip"]] + alt.get("auch", []))
                if alt.get("name_liste") and not alt.get("heimnetz"): j["name_liste"] = alt["name_liste"]
                zusammen[zusammen.index(alt)] = j; nach_id[k] = j
            else: alt.setdefault("auch", []).append(j["ip"])
            continue
        nach_id[k] = j; zusammen.append(j)
    for j in zusammen: j["heimnetz"] = _privat(j["ip"]); j["karte_name"] = _karten_titel(sp, j.get("karte", ""))   # Abzeichen: Heimnetz (private Adresse) / Internet (Tailscale, VPN, Router)
    antw = [{"ip": j["ip"], "auch": j.get("auch", []), "host": j.get("host", ""), "zustand": j.get("zustand", ""), "huelle": j.get("huelle", ""),
             "name": str(j.get("name", ""))[:24], "gast": j.get("gast", 0), "pack": j.get("pack", ""), "summe": j.get("summe", ""), "gleich": j.get("gleich", False),
             "karte": j.get("karte", ""), "karte_name": j.get("karte_name", ""), "plaetze": j.get("plaetze", 0), "belegt": j.get("belegt", 0), "seit": j.get("seit", 0), "heimnetz": j.get("heimnetz", False),
             "in_liste": any(i == j["ip"] or i in j.get("auch", []) for i, _ in ziele)} for j in zusammen]   # 12.12.: + Felder fuer die Freundesliste (F1)
    gesehen = _fr_gesehen(antw) if frage == b"DRE?status" else {}
    r = {"ok": True, "spiele": [j for j in zusammen if j.get("zustand") in ("lobby", "laeuft")], "gefragt": len(ziele), "antworten": len(erg), "hier": hier, "antwortende": antw, "gesehen": gesehen}
    _os_cache.update(zeit=time.time(), erg=r)
    return r


def host_packcode_holen(ip):
    import socket, time
    so = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); so.settimeout(0.5)
    try:
        for _ in range(3):
            so.sendto(b"DRE?packcode", (ip, OS_PORT)); ende = time.time() + 1.5
            while time.time() < ende:
                try: d, (q, _p) = so.recvfrom(65535)
                except (socket.timeout, OSError): continue
                if q == ip and d.startswith(b"DRE!packcode "):
                    c = d[13:].decode("ascii", "replace").strip()
                    return {"ok": c != "-" and c.startswith("DRE1:"), "code": c if c.startswith("DRE1:") else "", "fehler": "" if c.startswith("DRE1:") else "Der Host hat keinen Pack-Code (Modmanager dort einmal „Anwenden“)."}
    finally: so.close()
    return {"ok": False, "fehler": "Keine Antwort vom Host (Wiggles dort aus oder Hülle zu alt)."}


def spielername_lobby(n):
    """08.12. (Nutzertest): so zeigt die Hülle (pn_lesen) den Namen in der Lobby – Umlaute ae/oe/ue/ss, nur A-Z a-z 0-9 . _ - und Leerzeichen, 20 Zeichen."""
    ers = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue"}; z = ""
    for c in str(n):
        if len(z) >= 20: break
        if c in ers: z = (z + ers[c])[:20]
        elif c.isascii() and (c.isalnum() or c in "._-"): z += c
        elif c in " \t" and z and z[-1] != " ": z += " "
    return z.rstrip() or "Spieler"


STEAM_APP = "1478650"


def vorschau_auffrischen(sp, warten=False):
    """11.12. (Plan 1212 Punkt 3): Lobby-Kartenvorschau - fehlende/veraltete Bilder data/GUI/docpix/dre_vorschau/<karte>.tga/.pos aus den
    Mehrspieler-Karten erzeugen (karteneditor/kartenvorschau.py; die Hülle zeigt sie rechts neben der Lobby). Läuft im Hintergrund."""
    def lauf():
        try:
            sys.path.insert(0, os.path.join(HIER, "..", "karteneditor"))
            import kartenvorschau
            r = kartenvorschau.alle(sp)
            if r.get("neu") or r.get("fehler"): print(f"Kartenvorschau: {len(r.get('neu', []))} neu, Fehler: {r.get('fehler') or 'keine'}")
        except Exception as e:  # noqa: BLE001
            print("Kartenvorschau: Fehler", e)
    if not sp or not os.path.isdir(os.path.join(sp, "data", "GameScripts")): return
    if warten: lauf()
    else: threading.Thread(target=lauf, daemon=True).start()


def spiel_starten(sp):
    """A4 (Nutzer 10.12.): Knopf „Spiel starten“. Steam-Fassung (Pfad mit steamapps) über Steam (steam://rungameid, damit Overlay/Konto
    stimmen), sonst (GOG) Diggles.exe direkt im Spielordner. Nicht, wenn Wiggles schon läuft."""
    import subprocess
    if not sp or not os.path.isfile(os.path.join(sp, "Diggles.exe")): return {"ok": False, "fehler": "Spielordner nicht gefunden (Diggles.exe fehlt)"}
    if spiel_offen(): return {"ok": False, "fehler": "Wiggles läuft schon."}
    vorschau_auffrischen(sp)   # 11.12.: fehlende Lobby-Kartenvorschauen (z. B. neue Karten aus dem Editor) im Hintergrund nachziehen
    steam = "steamapps" in sp.replace("\\", "/").lower()
    url = "steam://rungameid/" + STEAM_APP
    try:
        if sys.platform.startswith("win"):
            # 10.12. (Nutzer, W2596): Laeuft Diggles unter demselben Steam-Konto schon auf einem anderen PC, startet steam://rungameid nicht,
            # sondern bietet "Steam Remote Play: streamen vom Computer ..." an. Liegt steam_appid.txt im Spielordner (Start ohne Steam-Knopf
            # eingerichtet), Diggles.exe direkt starten - das laeuft auch parallel zum zweiten PC.
            exe = "Diggles.exe"
            if laa_stand(sp)["an"]:   # 18.12.: Großer Speicher (LAA) - Kopie erneuern (Steam-Update) und direkt starten
                try:
                    if laa_kopie(sp)[0]: exe = LAA_EXE
                except OSError: pass
                if exe == LAA_EXE and steam and not os.path.isfile(os.path.join(sp, "steam_appid.txt")): open(os.path.join(sp, "steam_appid.txt"), "w").write(STEAM_APP + "\n")
            if steam and exe == "Diggles.exe" and not os.path.isfile(os.path.join(sp, "steam_appid.txt")): os.startfile(url)  # noqa: S606
            else: subprocess.Popen([os.path.join(sp, exe)], cwd=sp, creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
        elif steam:
            import shutil
            prog = shutil.which("steam")
            # 11.12.: steam://rungameid startet unter Linux ebenfalls nicht, wenn ein anderer PC mit demselben Konto spielt (Steam meldet
            # "streaming client started" -> Zeitueberschreitung). "steam -applaunch" startet immer lokal (Startoptionen aus Steam gelten weiter).
            subprocess.Popen([prog, "-applaunch", STEAM_APP] if prog else ["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        else:
            return {"ok": False, "fehler": "Die GOG-Fassung bitte unter Linux über Lutris, Heroic oder Wine starten."}
    except OSError as ex:
        return {"ok": False, "fehler": f"Start nicht möglich: {ex}"}
    return {"ok": True, "steam": steam}


# 18.12. (Plan 1818 B, Nutzer): „Großer Speicher (LAA)“ - Diggles.exe ist 32 Bit ohne LARGE_ADDRESS_AWARE (2 GB unter Windows; Proton setzt
# WINE_LARGE_ADDRESS_AWARE, dort ~4 GB). An = Kopie Diggles_laa.exe mit gesetztem Flag (Original bleibt unberührt), „Spiel starten“ startet die
# Kopie direkt (Steam: mit steam_appid.txt, sonst startet Steam die Original-exe neu). Standard aus.
LAA_EXE = "Diggles_laa.exe"


def laa_kopie(sp):
    """Diggles_laa.exe aus Diggles.exe erzeugen bzw. erneuern (Steam-Update). Liefert (ok, text)."""
    import struct
    q, z = os.path.join(sp, "Diggles.exe"), os.path.join(sp, LAA_EXE)
    if os.path.isfile(z) and os.path.getmtime(z) >= os.path.getmtime(q) and os.path.getsize(z) == os.path.getsize(q): return True, "vorhanden"
    b = bytearray(open(q, "rb").read())
    if b[:2] != b"MZ": return False, "Diggles.exe ist keine Windows-exe"
    pe = struct.unpack_from("<I", b, 0x3c)[0]
    if b[pe:pe + 4] != b"PE\0\0": return False, "PE-Kopf nicht gefunden"
    ch = struct.unpack_from("<H", b, pe + 22)[0]
    struct.pack_into("<H", b, pe + 22, ch | 0x20)   # IMAGE_FILE_LARGE_ADDRESS_AWARE
    tmp = z + ".neu"; open(tmp, "wb").write(bytes(b)); os.replace(tmp, z)
    return True, "erstellt"


def laa_stand(sp):
    an = False; wert = None
    try: wert = open(os.path.join(sp, "diggles_re_laa.txt")).read().strip(); an = wert == "1"
    except Exception: pass
    # 19.12. (Plan 1919 P5): beim Ausschalten bei offenem Spiel blieb die Kopie liegen -> aufräumen, sobald das Spiel zu ist.
    # W3313 (Schicht 2021): nur wenn der Modmanager-Schalter ausdrücklich "0" ist - fehlt die Datei, ist die Kopie nicht von uns (selbst angelegt).
    if sp and wert == "0" and os.path.isfile(os.path.join(sp, LAA_EXE)):
        try:
            if spiel_offen() is False: os.remove(os.path.join(sp, LAA_EXE))   # 19.12. (Review A1): None = unbekannt -> nicht löschen
        except Exception: pass
    return {"an": an, "windows": sys.platform.startswith("win"), "kopie": bool(sp) and os.path.isfile(os.path.join(sp, LAA_EXE))}


def laa_schalten(sp, an):
    if not sp or not os.path.isfile(os.path.join(sp, "Diggles.exe")): return {"ok": False, "fehler": "Spielordner nicht gefunden (Diggles.exe fehlt)"}
    if an:
        try: ok, t = laa_kopie(sp)
        except OSError as ex: return {"ok": False, "fehler": f"LAA-Kopie nicht möglich: {ex}"}
        if not ok: return {"ok": False, "fehler": t}
        if "steamapps" in sp.replace("\\", "/").lower() and not os.path.isfile(os.path.join(sp, "steam_appid.txt")):
            open(os.path.join(sp, "steam_appid.txt"), "w").write(STEAM_APP + "\n")   # Start der Kopie ohne Umweg über Steam
            open(os.path.join(sp, "diggles_re_laa_appid"), "w").write("1\n")        # von uns angelegt -> beim Ausschalten wieder weg
    else:
        # 19.12. (Review 2021 Fund 6): None (tasklist fehlgeschlagen) = unbekannt -> Kopie nicht löschen (räumt laa_stand später weg);
        # das Aufräumen der appid ist davon getrennt, damit ein Fehler beim Löschen der exe es nicht überspringt
        try:
            if os.path.isfile(os.path.join(sp, LAA_EXE)) and spiel_offen() is False: os.remove(os.path.join(sp, LAA_EXE))
        except OSError: pass
        try:
            if os.path.isfile(os.path.join(sp, "diggles_re_laa_appid")):
                os.remove(os.path.join(sp, "diggles_re_laa_appid"))
                if os.path.isfile(os.path.join(sp, "steam_appid.txt")): os.remove(os.path.join(sp, "steam_appid.txt"))
        except OSError: pass
    open(os.path.join(sp, "diggles_re_laa.txt"), "w").write("1\n" if an else "0\n")
    return {"ok": True}


def mp_regeln_lesen(sp):
    """18.12. (Hülle nacht136): diggles_re_mp_regeln.txt = "<pause 0 sofort/1 abstimmung> <turbo 1 erlaubt/0 aus>", gilt beim Host"""
    try:
        w = [int(x) for x in open(os.path.join(sp, "diggles_re_mp_regeln.txt")).read().split()[:2]]
        return [1 if w[0] else 0, 1 if w[1] else 0]
    except Exception: return [0, 1]


def mp_regeln_schreiben(sp, w):
    open(os.path.join(sp, "diggles_re_mp_regeln.txt"), "w").write(f"{1 if w[0] else 0} {1 if w[1] else 0}\n")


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
    turbo = [1, 4]   # v1.1.6 (Nutzer 21.12.): ohne Datei Scrollen im Turbo an (Hülle ab nacht144 ebenso)
    try: turbo = [int(x) for x in open(os.path.join(sp, "diggles_re_turbo.txt")).read().split()[:2]]
    except Exception: pass
    try: sicht = open(os.path.join(sp, "diggles_re_volle_sicht.txt")).read().strip() == "1"
    except Exception: pass
    mpr = mp_regeln_lesen(sp)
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
            "einfach": einfach, "laufzeitstufe": lauf_stufe(sp), "mods": kat, "buendel": [{"kategorie": k, "name": n, "text": t, "mitglieder": g} for k, n, t, g in BUENDEL], "kontakt": kontakt(), "sprache": einstellungen().get("sprache", ""), "packs": packs(), "aktiv": aktiv, "autosave": auto, "abstand": abstand, "volle_sicht": sicht, "turbo": turbo, "mp_regeln": mpr, "laa": laa_stand(sp) if sp else {}, "minsleep": minsleep_stand(sp) if sp else {}, "glaetten": stand_klein()["glaetten"], "hoehlen": stand_klein()["hoehlen"], "hoehlen_stufen": stand_klein()["hoehlen_stufen"],
            "cw_zeit": stand_klein()["cw_zeit"], "marken": stand_klein()["marken"], "seqkamera": stand_klein()["seqkamera"], "seqton": stand_klein()["seqton"],
            "lokal": lokal_schalter_lesen(sp), "parteien": parteien_lesen(sp) if sp else {}, "fremdreste": fremd_kurz(sp), "reste": reste_kurz(sp)}


_RESTE = {"zeit": 0.0, "sp": None, "wert": None}


def reste_kurz(sp):
    """Plan v1.1.6 Punkt 3 (Mitspieler-Test 21.12.): harmlose Hilfsdateien in data/Scripts (z. B. *.tcl_copy des alten Community-Modmanagers),
    die das Spiel nicht laedt; Anzeige + Knopf „Aufräumen“ (nach dre_altlasten verschieben). Zwischenspeicher 10 s (stand() kommt oft)."""
    import time
    if not sp or not os.path.isdir(os.path.join(sp, "data")): return {"anzahl": 0, "beispiele": []}
    if _RESTE["sp"] == sp and _RESTE["wert"] is not None and time.time() - _RESTE["zeit"] < 10: return _RESTE["wert"]
    try: l = dre_pack.fremde_reste(sp)
    except Exception as ex: mm_fehler(f"reste: {type(ex).__name__}: {ex}"); l = []
    w = {"anzahl": len(l), "beispiele": l[:3]}
    _RESTE.update(zeit=time.time(), sp=sp, wert=w)
    return w


def fremd_kurz(sp):
    try: l = fremdreste(sp)
    except Exception as ex: mm_fehler(f"fremdreste: {type(ex).__name__}: {ex}"); return {"anzahl": 0, "beispiele": []}
    return {"anzahl": len(l), "beispiele": l[:5]}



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


# C9 v2 (Nutzer 10.12. 13:05: Stil „Menü-Höhle“ mit Spielgrafik): Das Statistik-Bild nutzt Fels, Symbole und Menüschrift aus dem
# Spielordner des Spielers (nur Lesen, feste Liste, nichts davon liegt im Release). Der Browser dekodiert TGA/KFT selbst.
SPIELGRAFIK = {
    "fels": "data/Texture/m256/Urwald_stein_256.tga", "deco": "data/GUI/deco/deco_line_r_kachel.tga",
    "zw": "data/GUI/docpix/mann_wiggles.tga", "zwmax": "data/GUI/docpix/frau_wiggles.tga", "geb": "data/GUI/docpix/baby_wiggles.tga",
    "tod": "data/GUI/icons/Grabstein.tga", "pst": "data/GUI/icons/Pilzstamm.tga", "eis": "data/GUI/icons/Eisenerz.tga",
    "gold": "data/GUI/icons/Golderz.tga", "kri": "data/GUI/icons/Kristallerz.tga", "baumax": "data/GUI/icons/Aufbau.tga", "erf": "data/GUI/icons/Labor.tga",
    "s21": "data/GUI/Fonts/Percolator_Expert_21.kft", "s24": "data/GUI/Fonts/Percolator_Expert_24.kft", "s35": "data/GUI/Fonts/Percolator_Expert_35.kft",
    # 12.12. (Nutzer): Startknopf im Wiggles-Stil (Entwuerfe) - weitere Spielgrafik, nur Lesen
    "muetze": "data/GUI/icons/Zipfelmuetze.tga", "hacke": "data/GUI/icons/Spitzhacke.tga", "kiste": "data/GUI/icons/Schatzkiste.tga",
    "flagge": "data/GUI/icons/Flagge.tga", "buddeln": "data/GUI/icons/BuddelnH1.tga", "logo": "data/GUI/menu_logo.tga",
    "tonne": "data/GUI/icons/Schatztonne.tga", "kristall": "data/GUI/icons/Kristall.tga", "hamster": "data/GUI/icons/Hamster.tga", "laufrad": "data/GUI/icons/Laufrad.tga",
    "lo_main": "data/GUI/buttons/LO_Main.tga", "frame": "data/GUI/frame.tga", "mnubg": "data/GUI/mnubg_map.tga",
}
def spielgrafik(sp, k):
    rel = SPIELGRAFIK.get(k)
    if not rel or not sp or not os.path.isdir(sp): return None
    p = sp
    for teil in rel.split("/"):   # Gross-/Kleinschreibung egal (Linux/Proton)
        try: n = next((e for e in os.listdir(p) if e.lower() == teil.lower()), None)
        except OSError: return None
        if n is None: return None
        p = os.path.join(p, n)
    try:
        if not os.path.isfile(p) or os.path.getsize(p) > 4_000_000: return None
        with open(p, "rb") as f: return f.read()
    except OSError: return None

# C9 (Nutzer 10.12.): „Letzte Partien“ - die Huelle/der Mod partie_statistik schreibt diggles_re_statistik.json (laufende Partie);
# der Modmanager sammelt jede Partie (nach id) in partien.json (hoechstens 10, neueste zuerst; Nutzer 11.12.).
def partien(sp):
    p = os.path.join(HIER, "partien.json")
    try: alle = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): alle = []
    try:
        akt = json.load(open(os.path.join(sp, "diggles_re_statistik.json"), encoding="utf-8"))
        if isinstance(akt, dict) and akt.get("id"):
            # 11.12. abends: Spielernamen dazu (Huelle schreibt diggles_re_partie_namen.txt "Zeile Typ Name" beim Partiestart; Typ 2 = KI -> Nummer)
            alt_e = next((x for x in alle if x.get("id") == akt["id"]), {})
            if alt_e.get("namen"): akt["namen"] = alt_e["namen"]
            else:
                try:
                    fn = os.path.join(sp, "diggles_re_partie_namen.txt")
                    if akt["id"] - 900 <= os.path.getmtime(fn) <= akt.get("stand", akt["id"]) + 60:
                        nm = {}
                        for z in open(fn, encoding="latin-1"):
                            t = z.split(None, 2)
                            if len(t) == 3 and t[0].isdigit():
                                nm[t[0]] = t[2].strip() + (f" {int(t[0]) + 1}" if t[1] == "2" else "")
                        if nm: akt["namen"] = nm
                except (OSError, ValueError, TypeError): pass
            alle = [x for x in alle if x.get("id") != akt["id"]]
            alle.insert(0, akt)
            alle = sorted(alle, key=lambda x: x.get("stand", 0), reverse=True)[:10]   # 11.12. abends (Nutzer): 10 behalten, 3 anzeigen
            json.dump(alle, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    except (OSError, ValueError): pass
    import time
    return {"ok": True, "partien": alle, "jetzt": int(time.time())}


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


def quelle_finden(ordner, md):
    """Quellordner eines umwandelbaren Mods fuer dre_import.py. 16.12. (W3166): "quelle" ist ein absoluter Pfad aus der Entwicklung
    (Linux) - auf Windows und im Paket fehlt er, "Host-Pack uebernehmen" brach mit "Quelle des Community-Mods fehlt" ab.
    Reihenfolge: Pfad wie angegeben; derselbe Pfad unter dem eigenen decomp/ bzw. repos/; "quelle_rel" relativ zum Mod-Ordner
    (Paket: out/quellen/<Herkunftsordner>/<Name>, paket_bauen.py)."""
    q = (md.get("quelle", "") or "").strip()
    if q and os.path.isdir(q): return q
    if q:
        n = q.replace("\\", "/")
        w = re.match(r"^/mnt/([a-zA-Z])/(.*)$", n)   # W3167: WSL-Pfad (/mnt/d/...) -> D:/... fuer das Windows-Python
        if w and os.name == "nt" and os.path.isdir(w.group(1).upper() + ":/" + w.group(2)): return w.group(1).upper() + ":/" + w.group(2)
        for marke, basen in (("/decomp/", [os.path.join(HIER, "..")]), ("/repos/", [os.path.join(HIER, "..", "..", "repos")]),
                             ("/DigglesMods/", [os.path.join(HIER, "..", "..", "repos", "DigglesMods"), os.path.join(HIER, "..", "..", "..", "DigglesMods")])):
            i = n.rfind(marke)
            if i < 0: continue
            for basis in basen:
                k = os.path.normpath(os.path.join(basis, *n[i + len(marke):].split("/")))
                if os.path.isdir(k): return k
    r = (md.get("quelle_rel", "") or "").strip()
    if r and ordner:
        k = os.path.normpath(os.path.join(ordner, *r.replace("\\", "/").split("/")))
        if os.path.isdir(k): return k
    return ""


def nachbearbeiten(alt, neu):
    """17.12. (Review Host-Pack Fund 1): Mods, die nach dem Umwandeln noch angepasst wurden (z. B. Recycling (MP): MP-Korrektur per
    vorschlaege/v13/recycling_mp_anpassen.py), tragen in mod.json "nachbearbeitung" = [[alt, neu], ...]. Nach jeder Neu-Umwandlung aus der
    Quelle die Ersetzungen in den "neu"-Texten wiederholen und Name/Version/Beschreibung behalten - sonst wurde aus Recycling (MP) still das
    normale Recycling (andere Pruefsumme, MP-Korrektur weg). Rueckgabe: Fehlertext oder ''."""
    nb = alt.get("nachbearbeitung")
    if not nb: return ""
    for a_txt, n_txt in nb:
        k = 0
        for a in neu.get("aenderungen", []):
            t = a.get("neu", "")
            if a_txt in t: k += t.count(a_txt); a["neu"] = t.replace(a_txt, n_txt)
        if not k: return f"Nachbearbeitung passt nicht mehr: {a_txt[:60]}"
    for k in ("name", "version", "beschreibung", "nachbearbeitung"):
        if k in alt: neu[k] = alt[k]
    return ""


_UMW_SPERRE = threading.RLock()   # 17.12. (Review Host-Pack Fund 2b): nie zwei Umwandlungen gleichzeitig (gemischter Mod-Ordner)


def aktive_mod_namen(e):
    """18.12. (Plan 1819 P3): Namen der zuletzt angewendeten Mods (mod.json "name" und Ordnername ohne _mp/_vNNN) fuer dre_import --mods.
    Recycling ist immer dabei: die recycle-Methoden aus BetterStorage stoeren ohne Recycling nicht (nur dessen Menue ruft sie auf)."""
    namen = {"Recycling"}
    try: ids = json.load(open(os.path.join(HIER, "zuletzt_angewendet.json"), encoding="utf-8")).get("ids") or []
    except (OSError, ValueError): ids = []
    for mid in ids:
        b = os.path.basename(os.path.normpath(str(mid)))
        namen.add(re.sub(r"(_mp|_v\d+)$", "", b))
        try: namen.add(json.load(open(os.path.join(pfad(e["packordner"]), mid, "mod.json"), encoding="utf-8")).get("name") or b)
        except (OSError, ValueError, KeyError, TypeError): pass
    return sorted(n for n in namen if re.fullmatch(r"[A-Za-z0-9_\-]+", n or ""))


def mod_umwandeln(e, sp, mod_id, werte, _zweiter=False):
    """Community-Mod mit neuen Einstellungen neu umwandeln (dre_import.py). Rückgabe: Fehlertext oder ''."""
    with _UMW_SPERRE: return _mod_umwandeln(e, sp, mod_id, werte, _zweiter)


def _mod_umwandeln(e, sp, mod_id, werte, _zweiter=False):
    import subprocess
    ordner = os.path.normpath(os.path.join(pfad(e["packordner"]), mod_id))
    alt = json.load(open(os.path.join(ordner, "mod.json"), encoding="utf-8"))
    alt_ids = {de["id"] for de in alt.get("einstellungen_def", [])}
    quelle = quelle_finden(ordner, alt)
    if not quelle: return "Quelle des Community-Mods fehlt"
    args = []
    for de in alt.get("einstellungen_def", []):
        v = werte.get(de["id"], vorgabe_std(alt.get("name", ""), de))   # N7: Standard aus vorgaben.json
        if de.get("typ") == "bool": v = "true" if v in (True, "true", 1, "1") else "false"
        else:
            v = int(v)
            if de.get("min") is not None: v = max(int(de["min"]), v)
            if de.get("max") is not None: v = min(int(de["max"]), v)
        args.append(f"{de['id']}={v}")
    imp = os.path.join(WURZEL, MODS, "dre_import.py")
    akt = aktive_mod_namen(e)   # 18.12. (Plan 1819 P3): $if:mod:NAME-Bloecke (z. B. BetterStorage + Recycling) brauchen die Liste der aktiven Mods
    if akt: args += ["--mods", ",".join(akt)]
    r = subprocess.run([sys.executable, imp, quelle, sp, ordner] + args, capture_output=True, text=True, timeout=120)
    if r.returncode: return (r.stderr or r.stdout)[-300:]
    neu = json.load(open(os.path.join(ordner, "mod.json"), encoding="utf-8"))
    for k in ("mp", "mp_beleg", "kategorie", "quelle_rel"):        # Test-Status bleibt, nur die Werte ändern sich (16.12.: auch der Paket-Quellverweis)
        if k in alt: neu[k] = alt[k]
    f_nb = nachbearbeiten(alt, neu)
    if f_nb:   # alte mod.json zurueck - lieber nicht umgewandelt als ein still veraenderter Mod
        json.dump(alt, open(os.path.join(ordner, "mod.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); return f_nb
    json.dump(neu, open(os.path.join(ordner, "mod.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # 17.12.: Hat die Quelle eine NEUE Einstellung (z. B. DreKampfpuppe 1.4 BAUBAR), kannte die alte mod.json sie nicht -> der gewuenschte
    # Wert wurde uebergangen (Standard). Dann ein zweites Mal mit der neuen Einstellungsliste umwandeln.
    if not _zweiter and any(de["id"] not in alt_ids and de["id"] in werte for de in neu.get("einstellungen_def", [])):
        return mod_umwandeln(e, sp, mod_id, werte, _zweiter=True)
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
    hat = formen_vorhanden(sp)
    def braucht(f):     # 12.12. (Huelle 127o): <stand>.formen = hoechste benutzte Formnummer + 1 (nur bei gespiegelten Karten-Formen)
        try:
            w = open(os.path.join(gs, f + ".formen"), encoding="latin-1").read().split()
            if "groesse" in w and int(w[w.index("groesse") + 1]) not in (-1, os.path.getsize(os.path.join(gs, f))): return 0   # veraltet (wie Huelle)
            return int(w[1])
        except (OSError, ValueError, IndexError): return 0
    return [{"datei": f, "name": f[5:-4] if f.startswith("save_") else f[:-4],
             "zeit": time.strftime("%d.%m. %H:%M", time.localtime(os.path.getmtime(os.path.join(gs, f)))),
             **({"formen_fehlen": True} if hat and braucht(f) > hat else {})} for f in l]


def formen_vorhanden(sp):
    """12.12.: Formzahl der installierten BlockDB (Kopf +8 von data/BlockDB2.BDB); 0 = unbekannt."""
    try:
        import struct
        with open(os.path.join(sp, "data", "BlockDB2.BDB"), "rb") as f: return struct.unpack("<3i", f.read(12))[2]
    except (OSError, struct.error): return 0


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


# 10.12. (Nutzer, Fehlerbericht v2): eigenes Fehlerprotokoll des Modmanagers (unerwartete Fehler mit Ablauf, erwartete als eine Zeile).
FEHLER_LOG = os.path.join(HIER, "modmanager_fehler.log")


def mm_fehler(text):
    import time
    try:
        if os.path.isfile(FEHLER_LOG) and os.path.getsize(FEHLER_LOG) > 512000: os.replace(FEHLER_LOG, FEHLER_LOG + ".alt")
        with open(FEHLER_LOG, "a", encoding="utf-8") as f: f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text.rstrip() + "\n")
    except OSError: pass


def _ende_lesen(p, n):
    try:
        g = os.path.getsize(p)
        with open(p, "rb") as f: f.seek(max(0, g - n)); return f.read().decode("latin-1", "replace")
    except OSError: return ""


# Fehlerbericht v2: Dateien mit Adressen/Rechnernamen bleiben draussen; der eigene Pack-Code steht schon in dre_stand.json
BERICHT_OHNE = {"diggles_re_hosts.txt", "diggles_re_beitreten.txt", "diggles_re_packcode.txt", "diggles_re_spielername.txt"}


def system_info(sp):
    """Fehlerbericht v2: Versionen von Modmanager, System, Spiel (Steam-Build/GOG, Proton) und Prüfsummen von exe und Hülle."""
    import platform, glob
    i = {"modmanager": MM_VERSION, "betriebssystem": platform.platform(), "python": platform.python_version()}
    for n in ("Diggles.exe", "Diggles_laa.exe", "tcl83.dll", "_tcl83o.dll"):
        q = os.path.join(sp, n)
        if os.path.isfile(q):
            try: i["md5 " + n] = _md5(q)[:16]
            except OSError: pass
    norm = sp.replace("\\", "/")
    if "/steamapps/" in norm.lower():
        i["fassung"] = "Steam"
        sa = norm[:norm.lower().index("/steamapps/") + len("/steamapps")]
        try:
            m = re.search(r'"buildid"\s+"(\d+)"', open(os.path.join(sa, "appmanifest_" + STEAM_APP + ".acf"), encoding="utf-8", errors="replace").read())
            if m: i["steam_build"] = m.group(1)
        except OSError: pass
        try: i["proton"] = open(os.path.join(sa, "compatdata", STEAM_APP, "version"), encoding="utf-8", errors="replace").read().strip()[:80]
        except OSError: pass
    else:
        gi = glob.glob(os.path.join(sp, "goggame-*.info"))
        i["fassung"] = "GOG" if gi else "unbekannt"
        if gi:
            try: g = json.load(open(gi[0], encoding="utf-8", errors="replace")); i["gog"] = {k: g.get(k) for k in ("buildId", "version", "name") if g.get(k)}
            except (OSError, ValueError): pass
    i["steam_appid.txt"] = os.path.isfile(os.path.join(sp, "steam_appid.txt"))
    return i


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
            if os.path.isfile(os.path.join(gs, save + ".stat")): z.write(os.path.join(gs, save + ".stat"), "spielstand/" + save + ".stat")   # C9
            if os.path.isfile(os.path.join(gs, save + ".mp")): z.write(os.path.join(gs, save + ".mp"), "spielstand/" + save + ".mp")   # 04.12.: Platzliste der Lade-Lobby
            if os.path.isfile(os.path.join(gs, save + ".formen")): z.write(os.path.join(gs, save + ".formen"), "spielstand/" + save + ".formen")   # 12.12.: Formsperre
        try:   # 13.12. (Eigene Mods): im Bericht vermerken, welche eigenen Mods aktiv waren (Name, Prüfsumme der Quelle)
            _eg = dre_eigene.zusammenfassung(HIER, einstellungen())
            if _eg: z.writestr("eigene_mods.json", json.dumps(_eg, ensure_ascii=False, indent=1))
        except Exception: pass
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
        # Fehlerbericht v2 (Nutzer 10.12.): Schalter-Dateien, weitere Huellen-Logs, Einbau-Pruefung, Modmanager-Fehlerlog, Versionen
        import glob
        for f in sorted(glob.glob(os.path.join(sp, "diggles_re_*.txt"))):
            try:
                if os.path.basename(f).lower() in BERICHT_OHNE or os.path.getsize(f) > 65536: continue
                z.writestr("einstellungen/" + os.path.basename(f), _unkenntlich(open(f, encoding="latin-1", errors="replace").read()))
            except OSError: pass
        for f in sorted(glob.glob(os.path.join(sp, "diggles_re_*.log"))):
            if os.path.basename(f).lower() == "diggles_re_net.log": continue
            t = _ende_lesen(f, 300000)
            if t: z.writestr("logs/" + os.path.basename(f), _unkenntlich(t))
        # Schicht 11.12. (Plan 1312 Antwort 1): Minidump der Hülle (diggles_re_absturz.dmp, ab nacht124) mitnehmen - nur, wenn jünger als
        # 14 Tage und kleiner als 16 MB. Benutzer- und Rechnername werden in der Binärdatei (ASCII und UTF-16) durch X gleicher Länge ersetzt.
        dmp = os.path.join(sp, "diggles_re_absturz.dmp")
        try:
            if os.path.isfile(dmp) and os.path.getsize(dmp) < 16 * 1024 * 1024 and time.time() - os.path.getmtime(dmp) < 14 * 86400:
                b = open(dmp, "rb").read()
                namen = set()
                for v in ("USERNAME", "USER", "COMPUTERNAME", "HOSTNAME"):
                    if os.environ.get(v): namen.add(os.environ[v])
                try: namen.add(os.path.basename(os.path.expanduser("~")))
                except Exception: pass
                try: namen.add(platform.node())
                except Exception: pass
                for n in sorted((n for n in namen if n and len(n) >= 3), key=len, reverse=True):
                    for kod in ("latin-1", "utf-16-le"):
                        try: nb = n.encode(kod)
                        except UnicodeEncodeError: continue
                        for v in (nb, n.upper().encode(kod, "ignore"), n.lower().encode(kod, "ignore")):
                            if v: b = b.replace(v, ("X" * len(n)).encode(kod))
                z.writestr("absturz/diggles_re_absturz.dmp", b)
                z.writestr("absturz/info.txt", "Minidump der Hülle, geschrieben %s (Benutzer-/Rechnername unkenntlich)\n" % time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(dmp))))
        except OSError: pass
        try: z.writestr("einbau.json", json.dumps(einbau_pruefen(sp), ensure_ascii=False, indent=1))
        except Exception as ex: z.writestr("einbau.json", json.dumps({"fehler": str(ex)[:300]}, ensure_ascii=False))
        for f in (FEHLER_LOG + ".alt", FEHLER_LOG):
            t = _ende_lesen(f, 200000)
            if t: z.writestr("modmanager/" + os.path.basename(f), _unkenntlich(t))
        try: si = system_info(sp)
        except Exception as ex: si = {"fehler": str(ex)[:200]}
        z.writestr("notiz.txt", notiz or "")
        z.writestr("info.json", json.dumps({"art": "Diggles-RE Fehlerbericht", "version": 2, "zeit": time.strftime("%Y-%m-%d %H:%M:%S"),
                                            "spielstand": save or "", "system": platform.system(), "versionen": si}, ensure_ascii=False, indent=1))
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
    # 10.12. (Nutzer): Zu groß für eine Discord-Nachricht (9,5 MB) -> automatisch aufteilen: Teil 1 = alles außer dem Spielstand, Teil 2 = der
    # Spielstand (mit info.json, notiz.txt, dre_stand.json - allein ladbar). Ist ein Teil dann immer noch zu groß, wird er in Stücke zu 9 MB
    # geschnitten (zusammensetzen: cat x.zip.001 x.zip.002 > x.zip bzw. copy /b x.zip.001+x.zip.002 x.zip). Jeder Teil = eine Nachricht.
    import io
    roh = open(pfad, "rb").read(); GRENZE = 9_500_000; STUECK = 9_000_000
    stuecke = []
    if len(roh) <= GRENZE: stuecke = [(name, roh)]
    else:
        t1, t2 = io.BytesIO(), io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(roh)) as zq, zipfile.ZipFile(t1, "w", zipfile.ZIP_DEFLATED) as z1, zipfile.ZipFile(t2, "w", zipfile.ZIP_DEFLATED) as z2:
            for it in zq.infolist():
                b = zq.read(it.filename)
                if it.filename.startswith("spielstand/"): z2.writestr(it, b); continue
                z1.writestr(it, b)
                if it.filename in ("info.json", "notiz.txt", "dre_stand.json"): z2.writestr(it, b)
        for nm, b in ((name[:-4] + "_teil1.zip", t1.getvalue()), (name[:-4] + "_teil2_spielstand.zip", t2.getvalue())):
            if len(b) <= GRENZE: stuecke.append((nm, b))
            else: stuecke += [(f"{nm}.{k // STUECK + 1:03d}", b[k:k + STUECK]) for k in range(0, len(b), STUECK)]
    if len(stuecke) > 6: raise ValueError(f"Der Bericht ist zu groß zum Senden ({len(roh) // 1_000_000} MB) – bitte die ZIP-Datei selbst schicken.")
    code = 0
    for nr, (nm, b) in enumerate(stuecke, 1):
        kopf = text if nr == 1 else f"**Fehlerbericht** von {spieler or 'Spieler'} – Fortsetzung"
        if len(stuecke) > 1:
            kopf = f"[Teil {nr}/{len(stuecke)}] " + kopf
            if re.search(r"\.\d{3}$", nm): kopf += "\n(Stücke .001, .002 … vor dem Öffnen zusammensetzen: cat bzw. copy /b)"
        grenze = "----dre" + uuid.uuid4().hex
        teile = [f"--{grenze}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\nContent-Type: application/json\r\n\r\n".encode()
                 + json.dumps({"content": kopf[:1900], "allowed_mentions": {"parse": []}}).encode() + b"\r\n",
                 f"--{grenze}\r\nContent-Disposition: form-data; name=\"files[0]\"; filename=\"{nm}\"\r\nContent-Type: {'application/zip' if nm.endswith('.zip') else 'application/octet-stream'}\r\n\r\n".encode()
                 + b + b"\r\n", f"--{grenze}--\r\n".encode()]
        q = urllib.request.Request(url, data=b"".join(teile), method="POST",
                                   headers={"Content-Type": "multipart/form-data; boundary=" + grenze, "User-Agent": f"DigglesModmanager/{MM_VERSION}"})
        wo = f" (Teil {nr} von {len(stuecke)})" if len(stuecke) > 1 else ""
        try:
            with urllib.request.urlopen(q, timeout=90) as r: code = r.status
        except urllib.error.HTTPError as e:
            raise ValueError(f"Discord hat den Bericht abgelehnt{wo} (HTTP {e.code}) – bitte die ZIP-Datei selbst schicken.")
        except OSError as e:
            raise ValueError(f"Keine Verbindung zu Discord{wo} ({e}) – bitte später nochmal oder die ZIP-Datei selbst schicken.")
        if nr < len(stuecke): time.sleep(1.5)
    log.append(time.time()); json.dump(log, open(lp, "w"))
    return code


# ---- B10 (Nutzer 08./09.12., Konzept KONZEPT_UPDATE_A8.md): Update-Knopf. Nur im verteilten Paket „Diggles United“ (version.json eine
# Ebene über modmanager/), nie im Entwicklungsordner. Netz nur auf Knopfdruck und erst nach einmaliger Zustimmung (einstellungen.json
# „update_erlaubt“). Fragt nur GitHub (Release-Liste), schickt nichts vom Spieler. Download = Release-Anhang Diggles-United-<tag>.zip + .sha256;
# SHA-256 muss passen. Austausch: nur Dateien des neuen Pakets überschreiben (vorher Sicherung nach alt/<alte Version>/), eigene Dateien
# (einstellungen.json, Fehlerberichte, eigene Packs, Sicherungen) bleiben. Danach startet der Modmanager neu; das Pack neu anwenden.
_UP = "files/" if OBEN != WURZEL else ""   # 17.12. (Plan 13): Pfade in der ZIP sind relativ zum Paketordner OBEN
UPD_BEHALTEN = (_UP + "modmanager/einstellungen.json", _UP + "modmanager/zustaende.json", _UP + "modmanager/fehlerberichte/", "alt/")   # 13.12.: + „Meine Zustände“


def erzeugte_dateien(sp):
    """B10 (09.12.): abgeleitete Texturen (veraenderte Spieldateien) werden nie verteilt, sondern auf jedem PC aus dem eigenen Original
    erzeugt: Gast-Drachen-Ei (mp_koop, scripts/gastei_textur.py) und blauer IQ-Trank (iqtrank_blau, scripts/iqtrank_textur.py).
    Laeuft vor Pruefen/Anwenden, nur wenn die Datei fehlt."""
    if not sp or not os.path.isdir(os.path.join(sp, "data")): return
    sk = os.path.join(WURZEL, "scripts"); tm = os.path.join(WURZEL, MODS)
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


_UPD_CACHE = {}


def _upd_text(body):
    """16.12. (W3092): Release-Text fuer das Update-Fenster - frueher hart nach 1500 Zeichen abgeschnitten (v1.0.13: Teil „Correction“ fehlte)."""
    t = str(body or "")
    return t if len(t) <= 4000 else t[:4000].rstrip() + "\n…"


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
    return {"ok": True, "eigene": pi["version"], "neueste": tag, "neu": neu, "text": _upd_text(r.get("body")),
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
    z = zipfile.ZipFile(io.BytesIO(daten)); dateien = []; py_spaeter = []
    for n in z.namelist():
        if n.endswith("/"): continue
        teile = n.replace("\\", "/").split("/")
        if teile[0] != "Diggles-United" or len(teile) < 2 or any(t in ("", ".", "..") for t in teile[1:]) or ":" in n:
            return {"ok": False, "fehler": f"Unerwarteter Pfad im Paket: {n} – nichts geändert."}
        rel = "/".join(teile[1:])
        if any(rel == b or rel.startswith(b) for b in UPD_BEHALTEN): continue
        ziel = os.path.join(OBEN, *rel.split("/"))
        if os.path.isfile(ziel) and os.path.getsize(ziel) == z.getinfo(n).file_size and open(ziel, "rb").read() == z.read(n): continue   # 15.12. (v1.0.8): unveraendert -> nicht anfassen
        if (rel.startswith("python/") or rel.startswith("files/python/")) and _py_mitgeliefert(): py_spaeter.append(rel); continue   # 15.12.: laufendes Python sperrt seine Dateien (Windows)
        dateien.append((n, rel))
    if not any(n.endswith("/version.json") and n.count("/") <= 2 for n in z.namelist()): return {"ok": False, "fehler": "Paket ohne version.json – nichts geändert."}
    alt = os.path.join(OBEN, "alt", "v" + re.sub(r"[^\w.-]", "_", paket_info()["version"]))
    try: os.remove(os.path.join(alt, "werte_zurueck.json"))   # 17.12. (Review 3 Fund 3): neue Sicherung im selben Ordner -> Werte wieder zurueckholen
    except OSError: pass
    for n, rel in dateien:   # erst sichern ...
        ziel = os.path.join(OBEN, *rel.split("/"))
        if os.path.isfile(ziel):
            os.makedirs(os.path.dirname(os.path.join(alt, *rel.split("/"))), exist_ok=True)
            shutil.copy2(ziel, os.path.join(alt, *rel.split("/")))
    dateien.sort(key=lambda d: d[1].endswith("version.json"))   # 17.12. (Review Fund 4): version.json zuletzt - bricht das Schreiben ab, bietet der Knopf das Update erneut an
    for n, rel in dateien:   # ... dann schreiben
        ziel = os.path.join(OBEN, *rel.split("/"))
        os.makedirs(os.path.dirname(ziel), exist_ok=True)
        tmp = ziel + ".neu"; open(tmp, "wb").write(z.read(n)); os.replace(tmp, ziel)
        if rel.endswith(".sh"): os.chmod(ziel, 0o755)
    # 16.12. (Nutzer): "Modmanager starten.bat" heisst jetzt "Diggles-United starten.bat" - die alte (gesichert in alt/) entfernen
    alte_bat = os.path.join(OBEN, "Modmanager starten.bat")
    if os.path.isfile(alte_bat) and "Diggles-United/" + BAT_NAME in z.namelist():
        try:
            os.makedirs(alt, exist_ok=True); shutil.copy2(alte_bat, os.path.join(alt, "Modmanager starten.bat")); os.remove(alte_bat)
        except OSError: pass
    threading.Timer(1.0, neu_starten).start()
    erg = {"ok": True, "version": u["neueste"], "dateien": len(dateien), "sicherung": os.path.relpath(alt, OBEN)}
    if py_spaeter: erg["hinweis"] = f"{len(py_spaeter)} Dateien des mitgelieferten Python wurden nicht ersetzt (laufen gerade). Für das neue Python die ZIP von der Release-Seite neu entpacken."
    return erg


UMZUG_DATEN = ("einstellungen.json", "zustaende.json", "freunde_gesehen.json", "partien.json", "zuletzt_angewendet.json", "schwierigkeit.json")
UMZUG_ORDNER = ("fehlerberichte", "sicherung_originalzustand")
UMZUG_ALT = ("modmanager", "karten", "testmods", "karteneditor", "scripts", "huelle", "out", "python", "KARTENEDITOR.md", "LIESMICH.txt", "GETTING_STARTED.txt",
             "MAP_EDITOR.md", "MIT_FREUNDEN_SPIELEN.txt", "PLAY_WITH_FRIENDS.txt", "README.md", "modmanager_starten.sh", "version.json", "Modmanager starten.bat")


def _umzug_alt_da():
    return OBEN != WURZEL and os.path.isdir(os.path.join(OBEN, "modmanager"))


def umzug_daten():
    import time
    """17.12. (Plan 13): Paket mit files/ - beim ersten Start nach dem Update aus v1.0.14 (oder neu entpackt ueber den alten Ordner) die eigenen
    Daten aus dem alten Aufbau (modmanager/, testmods/, meine_mods/) nach files/ holen. Nur kopieren (das Verschieben der alten Ordner macht
    umzug_aufraeumen, wenn der alte Modmanager beendet ist). Gibt eine Liste der uebernommenen Dinge zurueck."""
    import shutil
    if not _umzug_alt_da(): return []
    alt_mm, alt_tm, gemacht = os.path.join(OBEN, "modmanager"), os.path.join(OBEN, "testmods"), []
    marke = os.path.join(HIER, "umzug_v1015.json")
    if os.path.isfile(marke): return []
    for f in UMZUG_DATEN:
        q = os.path.join(alt_mm, f)
        if not os.path.isfile(q): continue
        if f == "einstellungen.json":   # Mod-/Packordner auf den neuen Aufbau, alles andere (Spielordner, Freunde, Sprache ...) bleibt
            try:
                e = json.load(open(q, encoding="utf-8"))
                e["modordner"] = [("../mods" if str(m).replace("\\", "/").rstrip("/") == "../testmods" else m) for m in (e.get("modordner") or STANDARD["modordner"])]
                if str(e.get("packordner", "")).replace("\\", "/").rstrip("/") in ("", "../testmods"): e["packordner"] = "../mods"
                json.dump(e, open(os.path.join(HIER, f), "w", encoding="utf-8"), ensure_ascii=False, indent=1); gemacht.append(f)
            except (OSError, ValueError) as ex: mm_fehler(f"Umzug {f}: {ex}")
            continue
        if f == "schwierigkeit.json" and os.path.isfile(os.path.join(HIER, f)): continue   # Teil des Pakets
        try: shutil.copy2(q, os.path.join(HIER, f)); gemacht.append(f)
        except OSError as ex: mm_fehler(f"Umzug {f}: {ex}")
    for d in UMZUG_ORDNER:
        q, z = os.path.join(alt_mm, d), os.path.join(HIER, d)
        if os.path.isdir(q):
            try: shutil.copytree(q, z, dirs_exist_ok=True); gemacht.append(d + "/")
            except OSError as ex: mm_fehler(f"Umzug {d}: {ex}")
    if os.path.isdir(alt_tm):   # eigene Packs (nicht im neuen Paket)
        nz = os.path.join(WURZEL, "mods")
        for f in os.listdir(alt_tm):
            if f.endswith(".json") and not os.path.exists(os.path.join(nz, f)):
                try: shutil.copy2(os.path.join(alt_tm, f), os.path.join(nz, f)); gemacht.append("mods/" + f)
                except OSError: pass
    q = os.path.join(OBEN, "meine_mods")   # Eigene Mods (dre_eigene, Standard ../meine_mods)
    if os.path.isdir(q) and not os.path.exists(os.path.join(WURZEL, "meine_mods")):
        try: shutil.move(q, os.path.join(WURZEL, "meine_mods")); gemacht.append("meine_mods/")
        except OSError as ex: mm_fehler(f"Umzug meine_mods: {ex}")
    try: json.dump({"zeit": time.strftime("%d.%m.%Y %H:%M"), "uebernommen": gemacht}, open(marke, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except OSError: pass
    return gemacht


def umzug_aufraeumen():
    import time
    """17.12. (Plan 13): alte Ordner/Dateien oben im Paket nach alt/vor_files/ verschieben (gesperrte - z. B. das laufende alte Python - beim
    naechsten Start). Nur die Uebergangs-Datei modmanager/dre_modmanager.py allein (frisch entpackt) wird einfach entfernt."""
    import shutil
    if not _umzug_alt_da() and not any(os.path.exists(os.path.join(OBEN, n)) for n in UMZUG_ALT if n != "modmanager"): return []
    if OBEN == WURZEL: return []
    # 17.12. (Review Fund 8): nur, wenn hier ein altes Paket lag - sonst (Paketinhalt in einen vorhandenen Ordner entpackt) keine fremden
    # Ordner wie scripts/out/python verschieben
    vo, vn = os.path.join(OBEN, "version.json"), os.path.join(WURZEL, "version.json")   # Kopie fuer den Update-Knopf bis v1.0.14
    try:
        if os.path.isfile(vo) and os.path.isfile(vn) and json.load(open(vo, encoding="utf-8")).get("version") == json.load(open(vn, encoding="utf-8")).get("version"): os.remove(vo)
    except (OSError, ValueError): pass
    mm = os.path.join(OBEN, "modmanager")
    try: nur_stub = os.path.isdir(mm) and os.listdir(mm) == ["dre_modmanager.py"] and "Uebergang (v1.0.15)" in open(os.path.join(mm, "dre_modmanager.py"), encoding="utf-8").read(300)
    except OSError: nur_stub = False
    # Review 3 Fund 5: die Uebergangs-Datei liefert jedes Paket mit - sie allein zeigt kein altes Paket an
    altes_paket = (os.path.isdir(mm) and not nur_stub) or os.path.isfile(os.path.join(OBEN, "testmods", "dre_pack.py")) or os.path.isdir(os.path.join(OBEN, "alt", "vor_files"))
    if not altes_paket:
        if nur_stub:
            try: shutil.rmtree(mm); return ["modmanager/ (Uebergang)"]
            except OSError: pass
        return []
    _karten_umzug()
    mm = os.path.join(OBEN, "modmanager")
    try: nur_stub = os.path.isdir(mm) and os.listdir(mm) == ["dre_modmanager.py"] and "Uebergang (v1.0.15)" in open(os.path.join(mm, "dre_modmanager.py"), encoding="utf-8").read(300)
    except OSError: nur_stub = False
    if nur_stub and not any(os.path.exists(os.path.join(OBEN, n)) for n in UMZUG_ALT if n != "modmanager"):
        try: shutil.rmtree(mm)
        except OSError: pass
        return ["modmanager/ (Uebergang)"]
    weg = _umzug_verschieben(melden=True)
    if any(os.path.exists(os.path.join(OBEN, n)) for n in UMZUG_ALT):
        # 17.12. (Nutzer): unter Windows hielt der gerade beendete alte Modmanager modmanager\ noch kurz fest (blieb leer bis zum 2. Start) ->
        # im Hintergrund ein paar Mal nachfassen, damit nach dem ersten Start alles aufgeraeumt ist
        def _nachfassen():
            for _ in range(20):
                time.sleep(3)
                w2 = _umzug_verschieben(melden=False)
                if w2: _umzug_verknuepfung(w2)
                if not any(os.path.exists(os.path.join(OBEN, n)) for n in UMZUG_ALT): return
            for n in UMZUG_ALT:
                if os.path.exists(os.path.join(OBEN, n)): mm_fehler(f"Umzug: {n} bleibt bis zum naechsten Start")
        threading.Thread(target=_nachfassen, daemon=True).start()
    _umzug_verknuepfung(weg)
    return weg


def _karten_umzug():
    """17.12. (Review Fund 1): Der Karteneditor legt ausgeschaltete Karten, eigene Bausteine und Sicherungen in <editor>/../karten ab -
    im alten Aufbau OBEN/karten, jetzt files/karten. Fehlendes nach files/karten kopieren (nichts ueberschreiben); den alten Ordner
    raeumt danach _umzug_verschieben nach alt/vor_files/ (karten steht in UMZUG_ALT)."""
    import shutil
    q, z = os.path.join(OBEN, "karten"), os.path.join(WURZEL, "karten")
    if not os.path.isdir(q): return
    gs = os.path.join(einstellungen().get("spielordner", "") or "-", "data", "GameScripts")
    for wurzel, _, dateien in os.walk(q):
        for f in dateien:
            zq = os.path.join(wurzel, f); zz = os.path.join(z, os.path.relpath(zq, q))
            # Review 5 Fund 5: ausgeschaltete Karte, die es inzwischen eingeschaltet gibt (neu gespeichert) -> nicht zurueckholen, sonst
            # stuende sie doppelt in „Meine Karten“ und „Einschalten“ ueberschriebe die neuere (bleibt in alt/vor_files/karten)
            if wurzel == q and f.lower().endswith(".tcl") and os.path.isfile(os.path.join(gs, f)): continue
            if f == "eigene_bausteine.json" and os.path.exists(zz):   # Review 3 Fund 8 / Review 5 Fund 3: jede weitere Liste (auch aus sicherung/)
                i = 1                                                  # unter eigenem Namen - der Editor fuehrt alle eigene_bausteine*.json zusammen
                while os.path.exists(os.path.join(z, "sicherung", f"eigene_bausteine_alt{i}.json")): i += 1
                zz = os.path.join(z, "sicherung", f"eigene_bausteine_alt{i}.json")
            if os.path.exists(zz): continue
            try: os.makedirs(os.path.dirname(zz), exist_ok=True); shutil.copy2(zq, zz)
            except OSError as ex: mm_fehler(f"Umzug karten: {ex}")


def _umzug_verschieben(melden):
    import shutil, time
    ziel = os.path.join(OBEN, "alt", "vor_files"); weg = []
    for n in UMZUG_ALT:
        q = os.path.join(OBEN, n)
        if not os.path.exists(q): continue
        try:   # leer gebliebener Ordner (Inhalt schon verschoben, Ordner war noch belegt): einfach entfernen
            if os.path.isdir(q) and not os.listdir(q): os.rmdir(q); weg.append(n); continue
        except OSError: pass
        z = os.path.join(ziel, n)
        if os.path.exists(z): z = z + time.strftime("_%Y%m%d_%H%M%S")
        try:
            os.makedirs(ziel, exist_ok=True)
            # 17.12. (Review Fund 3): Ordner nur umbenennen - shutil.move kopiert bei einem gesperrten Ordner (Windows: laufendes Python)
            # alles und scheitert dann beim Loeschen; mit dem Nachfassen entstanden so bis zu 20 Kopien
            if os.path.isdir(q): os.rename(q, z)
            else: shutil.move(q, z)
            weg.append(n)
        except OSError as ex:
            if melden: mm_fehler(f"Umzug: {n} bleibt vorerst ({ex})")
    return weg


def _vk_zeigt_hierher(pfad):
    """17.12. (Nutzer: Verknuepfung kaputt): nur eine Verknuepfung erneuern, die auf DIESES Paket zeigt - sonst ueberschreibt ein zweites
    Paket (Testordner, zweite Kopie) beim Umzug die Verknuepfung der eigentlichen Installation. .lnk speichert den Pfad je nach Feld als
    ANSI oder UTF-16 - beides pruefen."""
    try: b = open(pfad, "rb").read()
    except OSError: return False
    o = os.path.normpath(OBEN) + os.sep   # 17.12. (Review Fund 6): mit Trennzeichen - sonst passt D:\\Diggles-United auch zu „D:\\Diggles-United (2)“
    if sys.platform.startswith("win"):   # Review Fund 7: als Text vergleichen (Bytes.lower() passt nicht zu Umlauten/ł)
        o = o.lower()
        for k, bb in (("utf-16-le", b), ("utf-16-le", b[1:]), ("utf-8", b), ("mbcs", b)):   # UTF-16-Felder auch ab ungerader Stelle (Review 3 Fund 7)
            try: t = bb.decode(k, "ignore").lower()
            except LookupError: continue
            if o in t or o in t.replace("\x00", ""): return True
        return False
    return o.encode("utf-8") in b


def _umzug_verknuepfung(weg):
    dt = os.path.join(os.path.expanduser("~"), ".local", "share", "applications", "diggles-united-modmanager.desktop")
    if weg and sys.platform.startswith("linux") and os.path.isfile(dt) and _vk_zeigt_hierher(dt):
        try: verknuepfung_anlegen()   # .desktop zeigte auf modmanager_starten.sh
        except Exception: pass
    # 17.12. (Review): Windows-Verknuepfung (v1.0.14) trug das Symbol aus modmanager\diggles_united.ico, das jetzt in alt\vor_files liegt ->
    # neu anlegen, aber nur, wenn es sie gab (Startmenue-Eintrag, den verknuepfung_anlegen immer mit anlegt)
    lnk = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs", VK_NAME + ".lnk")
    if "modmanager" in weg and sys.platform.startswith("win") and os.path.isfile(lnk) and _vk_zeigt_hierher(lnk):
        try: verknuepfung_anlegen()
        except Exception: pass


def update_werte_zurueck():
    with _UMW_SPERRE: return _update_werte_zurueck()   # 17.12. (Review 5 Fund 1): Lesen und Umwandeln unter der Sperre (laeuft im Hintergrund)


def _update_werte_zurueck():
    """17.12. (Review Fund 5): Ein Update (und der Umzug aus v1.0.14) ersetzt mod.json der Mods durch die Paketfassung mit Standardwerten -
    eigene Mod-Einstellungen (z. B. DreKampagne, DreMonster) gingen still verloren. Die alten mod.json liegen aber in der Sicherung
    (alt/v<alte Version>/ bzw. alt/vor_files/). Beim ersten Start danach: jeden Mod, dessen alter Wert vom damaligen Standard abwich
    (also vom Spieler eingestellt war), mit diesem Wert neu umwandeln. Je Sicherung nur einmal (Marke werte_zurueck.json).
    Rueckgabe: Liste der Mod-Namen."""
    import time
    if OBEN == WURZEL: return []
    e = einstellungen(); sp = e.get("spielordner", "")
    if not sp or not os.path.isdir(os.path.join(sp, "data")): return []   # ohne Spielordner kein Umwandeln - beim naechsten Start
    altd = os.path.join(OBEN, "alt")
    if not os.path.isdir(altd): return []
    quellen = [os.path.join(altd, d) for d in os.listdir(altd) if (d.startswith("v") or d == "vor_files") and os.path.isdir(os.path.join(altd, d))
               and not os.path.isfile(os.path.join(altd, d, "werte_zurueck.json"))]
    if not quellen: return []
    quellen.sort(key=os.path.getmtime)   # aeltere zuerst, juengere ueberschreiben
    alt_o, alt_n, alt_ordner = {}, {}, set()   # 17.12. (Review 3 Fund 6): nach Ordnername zuordnen, Mod-Name nur fuer neue Ordner
    for q in quellen:
        # Erst ab v1.0.15 setzt der Paketbau die Standardwerte (standard_umwandeln); bis v1.0.14 lagen im Paket teils andere Werte (z. B.
        # DreKampfpuppe START/FASS an), und Mod-Einstellungen liessen sich dort nicht aendern (Quelle fehlte) -> nichts zurueckholen,
        # sonst haette ein Spieler nach dem Update aus v1.0.14 eine andere Pruefsumme als eine frische Installation
        bn = os.path.basename(q)
        if bn == "vor_files" or _vers(bn[1:]) < (1, 0, 15): continue
        try: vg_alt = json.load(open(os.path.join(q, "files", "modmanager", "vorgaben.json"), encoding="utf-8"))
        except (OSError, ValueError):
            try: vg_alt = json.load(open(os.path.join(q, "modmanager", "vorgaben.json"), encoding="utf-8"))
            except (OSError, ValueError): vg_alt = vorgaben()
        vme = vg_alt.get("mod_einstellungen") or {}
        for unter in (("files", "mods"), ("files", "out", "community"), ("testmods",), ("out", "community")):
            d = os.path.join(q, *unter)
            if not os.path.isdir(d): continue
            for m in os.listdir(d):
                try: md = json.load(open(os.path.join(d, m, "mod.json"), encoding="utf-8"))
                except (OSError, ValueError): continue
                name, ist = md.get("name", ""), md.get("einstellungen") or {}
                eigen = {de["id"]: ist[de["id"]] for de in md.get("einstellungen_def") or []
                         if de["id"] in ist and str(ist[de["id"]]).lower() != str(vme.get(name, {}).get(de["id"], de.get("standard"))).lower()}
                alt_ordner.add(m)
                if eigen: alt_o.setdefault(m, {}).update(eigen)
                if name and eigen: alt_n.setdefault(name, {}).update(eigen)
    erg, fehler_da, fehlgeschlagen = [], False, []
    if alt_o or alt_n:
        po = pfad(e["packordner"])
        for basis in (os.path.join(WURZEL, MODS), os.path.join(WURZEL, "out", "community")):
            if not os.path.isdir(basis): continue
            for m in sorted(os.listdir(basis)):
                ordner = os.path.join(basis, m)
                try: md = json.load(open(os.path.join(ordner, "mod.json"), encoding="utf-8"))
                except (OSError, ValueError): continue
                name, ist = md.get("name", ""), md.get("einstellungen") or {}
                ids = {de["id"] for de in md.get("einstellungen_def") or []}
                w = {k: v for k, v in (alt_o.get(m, {}) if m in alt_ordner else alt_n.get(name, {})).items() if k in ids}
                if not w or all(str(ist.get(k)).lower() == str(v).lower() for k, v in w.items()): continue
                werte = dict(ist); werte.update(w)
                try: f = mod_umwandeln(e, sp, os.path.relpath(ordner, po), werte)
                except Exception as ex: f = f"{type(ex).__name__}: {ex}"
                if f: mm_fehler(f"Update: Werte von {name} nicht zurueckgeholt: {f}"); fehler_da = True; fehlgeschlagen.append(name)
                else: erg.append(name)
    # Marke immer (Review 5 Fund 2): ein Wiederholen bei jedem Start wuerde spaetere eigene Aenderungen wieder ueberschreiben; Fehlschlaege
    # stehen in modmanager_fehler.log und in der Marke
    for q in quellen:
        try: json.dump({"zeit": time.strftime("%d.%m.%Y %H:%M"), "mods": erg, "fehlgeschlagen": fehlgeschlagen}, open(os.path.join(q, "werte_zurueck.json"), "w", encoding="utf-8"), ensure_ascii=False)
        except OSError: pass
    return erg


def _py_mitgeliefert():
    """15.12. (v1.0.8): läuft der Modmanager mit dem mitgelieferten Python (Ordner python/ im Paket)?"""
    try: return os.path.normcase(os.path.dirname(os.path.abspath(sys.executable))) == os.path.normcase(os.path.join(WURZEL, "python"))
    except Exception: return False


def neu_starten():
    """Neuen Modmanager starten; der beendet diesen über /api/beenden (wie beim normalen Doppelstart)."""
    arg = [sys.executable, os.path.join(HIER, "dre_modmanager.py"), "--ohne-browser"] + [a for a in sys.argv[1:] if a != "--ohne-browser"]
    if os.name == "nt":   # v1.1.6 (Plan 7e): mit pythonw.exe ohne Konsolenfenster (Ausgaben -> modmanager_ausgabe.log); ohne pythonw wie bisher eigenes Fenster
        pw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        if os.path.isfile(pw): arg[0] = pw; subprocess.Popen(arg, cwd=HIER, creationflags=0x00000008)   # DETACHED_PROCESS
        else: subprocess.Popen(arg, cwd=HIER, creationflags=0x10)   # CREATE_NEW_CONSOLE: eigenes Fenster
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
        fz = os.path.join(sp, "data", "Gamesave", neu + ".formen")   # 12.12. (Review Punkt 1): Formsperre-Datei mitnehmen bzw. alte entfernen
        if sv[0] + ".formen" in namen: open(fz, "wb").write(z.read(sv[0] + ".formen"))
        elif os.path.isfile(fz): os.remove(fz)
        erg["spielstand"] = neu[5:-4]
    if "dre_stand.json" in namen:
        st = json.loads(z.read("dre_stand.json").decode("utf-8"))
        erg["pack"] = st.get("pack", ""); erg["pruefsumme"] = st.get("pruefsumme", "")
        kat = {m["name"] for m in katalog()}
        erg["mods"] = st.get("mods", []); erg["fehlt"] = [m for m in erg["mods"] if m not in kat]
    if parteien and "diggles_re_parteien.txt" in namen:
        open(os.path.join(sp, "diggles_re_parteien.txt"), "wb").write(z.read("diggles_re_parteien.txt")); erg["parteien"] = True
        packcode_parteien_auffrischen(sp)   # 13.12.
    if "diggles_re_net.log" in namen:
        open(os.path.join(HIER, "fehlerberichte", "letzter_bericht_net.log"), "wb").write(z.read("diggles_re_net.log"))
    return erg


# Pack-Code: „DRE1:“ + Base64(zlib(JSON)) mit Mod-Liste (Reihenfolge), Einstellungen der Mods mit Einstellungen, Prüfsumme und auf
# Wunsch den Parteien. Enthält keine Spieldateien – der Empfänger braucht dieselben Mod-Ordner (Modmanager-Paket).
# 11.11. (Nutzer): Spiel-Einstellungen des Modmanagers, die mit „mit Einstellungen“ im Pack-Code reisen (PC-Wechsel, Mitspieler).
# Nicht dabei: Internet-Adressen (gehören zum jeweiligen PC/Netz) und der Spielordner.
SPIEL_EINST = {"koop": "Kampagne zu zweit", "autosave": "Autosave (min)", "cw_zeit": "Rundenzeit Geiselmodus (min)", "abstand": "Startabstand", "volle_sicht": "Volle Sicht", "turbo": "Turbo (Scrollen, höchstens ×)", "mp_regeln": "Pause/Turbo im Mehrspieler", "glaetten": "Glättung beim Gast", "hoehlen": "Mehr Zufallshöhlen",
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
            "turbo": lies("diggles_re_turbo.txt", lambda t: [int(x) for x in t.split()[:2]], [1, 4]),
            "mp_regeln": mp_regeln_lesen(sp)}


def lokal_dateien():
    """09.12. (Nutzer, Freizeit-Symbole): Schalter-Dateien der Einfach-Art „lokal“ (einfach.json, Feld schalter_datei). Nur diese Namen darf die
    Seite schreiben. Die Datei ist kein Teil des Packs -> Prüfsumme gleich, keine Go-Sperre; jeder PC entscheidet für sich."""
    try: cfg = json.load(open(EINFACH_DATEI, encoding="utf-8"))
    except Exception: return []
    return [e["schalter_datei"] for e in (cfg.get("mods") or {}).values()
            if isinstance(e, dict) and e.get("art") == "lokal" and re.match(r"^diggles_re_[a-z0-9_]+\.txt$", e.get("schalter_datei", ""))]


# Plan 2412 (Nutzer 22.12.): „Mehr Bilder pro Sekunde (Windows)“ – die Engine schläft nach jedem Bild mindestens MinThreadSleep = 2 ms
# (CGameThread::Cycle 0x6b3fc9). Hülle ab nacht145h liest diggles_re_minsleep.txt (0..2) alle 5 s und setzt 0x7683cc; ohne Datei bleibt 2.
# An = Datei mit 0 (Windows-Host gemessen ~+8 % Bilder, ~+13 % CPU), aus = Datei weg. Standard aus. Nur pro PC, reist nicht im Pack-Code.
MINSLEEP_DATEI = "diggles_re_minsleep.txt"


def minsleep_stand(sp):
    wert = None
    try: wert = open(os.path.join(sp, MINSLEEP_DATEI)).read().split()[0]
    except Exception: pass
    return {"an": wert == "0", "wert": wert, "windows": sys.platform.startswith("win")}


def minsleep_registry_zurueck():
    """Review 2412 Fund 1: Mit PersistOptions speichert das Spiel beim Beenden MinThreadSleep in die Registry (HKCU\\Software\\SekOst\\Diggles\\Misc),
    das Laden klemmt nicht. Werte unter 2 stammen nur von diesem Schalter -> beim Ausschalten/Originalzustand auf 2 (Original-Standard).
    Die Hülle ab nacht145j setzt ohne Datei ebenfalls 2. Nur Windows (unter Linux liegt der Wert im Proton-Prefix und die Hülle genügt)."""
    if not sys.platform.startswith("win"): return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\SekOst\Diggles\Misc", 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as k:
            w, typ = winreg.QueryValueEx(k, "MinThreadSleep")
            try: zahl = int(str(w).strip())
            except ValueError: return None
            if 0 <= zahl < 2:
                winreg.SetValueEx(k, "MinThreadSleep", 0, typ if typ in (winreg.REG_SZ, winreg.REG_DWORD) else winreg.REG_SZ, 2 if typ == winreg.REG_DWORD else "2")
                return zahl
    except OSError: pass
    return None


def kompression_registry_zurueck():
    """Mod speichern_schnell setzt beim Start „perfoptions gamesavecompression 3“; mit PersistOptions schreibt das Spiel 3 beim Beenden in die
    Registry. Beim Originalzustand (nur Windows) wieder auf den Original-Standard 7, aber nur wenn dort genau 3 steht."""
    if not sys.platform.startswith("win"): return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\SekOst\Diggles\Misc", 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as k:
            w, typ = winreg.QueryValueEx(k, "GameSaveCompression")
            if str(w).strip() == "3":
                winreg.SetValueEx(k, "GameSaveCompression", 0, typ if typ in (winreg.REG_SZ, winreg.REG_DWORD) else winreg.REG_SZ, 7 if typ == winreg.REG_DWORD else "7")
                return 3
    except OSError: pass
    return None


def minsleep_schalten(sp, an):
    if not sp or not os.path.isfile(os.path.join(sp, "Diggles.exe")): return {"ok": False, "fehler": "Spielordner nicht gefunden (Diggles.exe fehlt)"}
    p = os.path.join(sp, MINSLEEP_DATEI)
    if an: open(p, "w").write("0\n")
    else:
        if os.path.exists(p): os.remove(p)
        try: minsleep_registry_zurueck()
        except Exception as ex: mm_fehler(f"MinThreadSleep zurücksetzen: {ex}")
    return {"ok": True}


def lokal_schalter_lesen(sp):
    """21.12. (uhrzeiger_eisen): fehlt die Datei, gilt „standard_an“ aus einfach.json (die Hülle zeigt dann ebenfalls die neue Fassung),
    außer die alte Aus-Datei („alt_aus_datei“) liegt im Spielordner."""
    out = {}
    try: cfg = {e.get("schalter_datei"): e for e in (json.load(open(EINFACH_DATEI, encoding="utf-8")).get("mods") or {}).values() if isinstance(e, dict)}
    except Exception: cfg = {}
    for n in lokal_dateien():
        try: out[n] = open(os.path.join(sp, n)).read().strip() == "1"
        except Exception:
            e = cfg.get(n) or {}; a = e.get("alt_aus_datei", "")
            out[n] = bool(e.get("standard_an")) and not (sp and a and os.path.exists(os.path.join(sp, a)))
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
    if "mp_regeln" in w and isinstance(w["mp_regeln"], list) and len(w["mp_regeln"]) >= 2: mp_regeln_schreiben(sp, w["mp_regeln"])
    if "turbo" in w and isinstance(w["turbo"], list) and len(w["turbo"]) >= 2:
        open(os.path.join(sp, "diggles_re_turbo.txt"), "w").write(f"{1 if w['turbo'][0] else 0} {max(1, min(16, int(w['turbo'][1])))}\n")


def pack_code_bauen(sp, mods, name, mit_parteien, summe=None, einst=None):
    """mit_parteien: False = nur Mods + Einstellungen, True = zusätzlich Parteien UND Spiel-Schalter (PC-Wechsel, „Meine Zustände“),
    "nur_parteien" = zusätzlich nur die Parteien (13.12.: diggles_re_packcode.txt des Hosts - Spiel-Schalter gehören zum jeweiligen PC).
    summe: bekannte Prüfsumme (z. B. gerade angewendet) - dann wird nicht neu gerechnet (~0,5 s)."""
    kat = {m["id"]: m for m in katalog()}
    d = {"v": 1, "name": name, "mods": list(mods),
         "einst": {i: kat[i]["einstellungen"] for i in mods if i in kat and kat[i].get("einstellungen")}}
    if isinstance(einst, dict): d["einst"] = {i: w for i, w in einst.items() if i in mods}   # 18.12. (Review Host-Pack Fund 6): Werte beim Anwenden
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
    if summe: d["summe"] = str(summe)
    else:
        erzeugte_dateien(sp)
        try: d["summe"] = dre_pack.pruefen(sp, mods_laden(mods))[1]
        except Exception: pass
    if mit_parteien: d["parteien"] = parteien_lesen(sp)
    if mit_parteien is True: d["spiel"] = spiel_einst_lesen()
    try:   # 13.12. (Eigene Mods): nur die Namen - Code wird nie mit dem Pack-Code übertragen (Mitspieler importiert die ZIP selbst)
        _eg = dre_eigene.zusammenfassung(HIER, einstellungen())
        if _eg: d["eigene"] = [x["name"] for x in _eg]
    except Exception: pass
    return _code_text(d)


def _code_text(d):
    import base64, zlib
    return "DRE1:" + base64.b64encode(zlib.compress(json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), 9)).decode()


def _code_daten(code):
    """Pack-Code nur entpacken (ohne Katalog-Abgleich wie pack_code_lesen); None = kein/kaputter Code."""
    import base64, zlib
    code = "".join(str(code).split())
    if not code.startswith("DRE1:"): return None
    try: d = json.loads(zlib.decompress(base64.b64decode(code[5:])).decode("utf-8"))
    except Exception: return None
    return d if isinstance(d, dict) else None


def packcode_parteien_auffrischen(sp):
    """13.12. (Nutzer, Host-Wechsel): diggles_re_packcode.txt (schickt die Hülle als Host an jeden Gast) nach jeder Parteien-Änderung mit den
    neuen Parteien neu schreiben - Mods, Einstellungen, Pack-Name und Prüfsumme bleiben die des letzten „Anwenden“ (nichts neu gerechnet).
    Nur wenn die Datei schon existiert (= hier wurde schon einmal angewendet). Fehler nie nach außen (Parteien sind trotzdem gespeichert)."""
    try:
        f = os.path.join(sp, "diggles_re_packcode.txt")
        if not os.path.isfile(f): return False
        d = _code_daten(open(f, encoding="ascii", errors="replace").read())
        if d is not None:
            d.pop("spiel", None); d["parteien"] = parteien_lesen(sp); code = _code_text(d)
        else:   # unlesbar: aus dem letzten Anwenden neu bauen (bekannte Prüfsumme)
            za = json.load(open(os.path.join(HIER, "zuletzt_angewendet.json"), encoding="utf-8"))
            st = json.load(open(dre_pack.stand_datei(sp), encoding="utf-8"))
            if not za.get("ids") or za.get("pruefsumme") != st.get("pruefsumme"): return False
            code = pack_code_bauen(sp, za["ids"], st.get("pack") or "Pack", "nur_parteien", summe=st.get("pruefsumme"))
        open(f, "w", encoding="ascii").write(code)
        return True
    except Exception as ex:
        mm_fehler(f"Pack-Code (Parteien) nicht aufgefrischt: {type(ex).__name__}: {ex}")
        return False


# 16.12. (Plan 14): Fortschritt fuer die Balken (Assistent, Mods-Reiter, Host-Pack uebernehmen) - /api/fortschritt fragt ihn ab
FORTSCHRITT = {"aktiv": 0, "schritt": "", "mod": "", "i": 0, "n": 0}


def fortschritt(schritt="", i=0, n=0, mod=""):
    FORTSCHRITT.update(schritt=schritt, i=int(i), n=int(n), mod=mod)


def pack_code_uebernehmen(e, sp, code, parteien=False, spiel=False, pack_datei=True):
    """Pack-Code übernehmen: Mod-Einstellungen umwandeln, (pack_datei) als Pack speichern, auf Wunsch Parteien bzw. Spiel-Schalter schreiben.
    Rückgabe dict wie /api/pack_code_uebernehmen; fehlende Mods -> ValueError."""
    c, fehlt, anders = pack_code_lesen(code)
    if fehlt: raise ValueError("Diese Mods fehlen hier: " + ", ".join(fehlt))
    # 17.12. (Plan 1817 P4, Review Host-Pack Fund 5): alles oder nichts - vorher die Ordner der umzuwandelnden Mods sichern; scheitert
    # einer, kommen alle schon umgewandelten zurueck (sonst blieb ein halb uebernommener Stand mit neuer Pruefsumme stehen).
    import shutil, tempfile
    sich = tempfile.mkdtemp(prefix="dre_uebernahme_"); gesichert = []
    try:
        for i in anders:
            o = os.path.normpath(os.path.join(pfad(e["packordner"]), i))
            if os.path.isdir(o): shutil.copytree(o, os.path.join(sich, str(len(gesichert)))); gesichert.append(o)
        def _zurueck():
            for n, o in enumerate(gesichert):
                shutil.rmtree(o, ignore_errors=True); shutil.copytree(os.path.join(sich, str(n)), o, dirs_exist_ok=True)
        for k, i in enumerate(anders):
            fortschritt("umwandeln", k, len(anders), os.path.basename(os.path.normpath(i)))
            try: f = mod_umwandeln(e, sp, i, c["einst"][i])
            except Exception as ex: f = f"{type(ex).__name__}: {ex}"   # 18.12. (Review): auch Ausnahmen (Zeitueberschreitung, kaputte Werte) -> alles zurueck
            if f:
                _zurueck()
                raise ValueError(i + ": " + f + " – nichts übernommen")
    finally: shutil.rmtree(sich, ignore_errors=True)
    fortschritt("umwandeln", len(anders), len(anders))
    name = c.get("name") or "Pack aus Code"
    if pack_datei:
        datei = "".join(ch for ch in name if ch.isalnum() or ch in "-_ ").strip().replace(" ", "_").lower() or "pack"
        ziel = os.path.join(pfad(e["packordner"]), datei + ".json")
        try: gleich = json.load(open(ziel, encoding="utf-8")).get("mods") == c["mods"]
        except Exception: gleich = None
        if gleich is False:                            # anderer Pack gleichen Namens: nicht überschreiben
            name += " (Code)"; ziel = os.path.join(pfad(e["packordner"]), datei + "_code.json")
        if not gleich:
            json.dump({"name": name, "version": "1", "beschreibung": "aus Pack-Code", "mods": c["mods"]},
                      open(ziel, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    p = bool(parteien and isinstance(c.get("parteien"), dict))
    if p: parteien_schreiben(sp, c["parteien"])
    s = bool(spiel and isinstance(c.get("spiel"), dict))
    if s: spiel_einst_schreiben(sp, c["spiel"])
    return {"ok": True, "name": name, "wahl": c["mods"], "umgewandelt": anders, "summe": c.get("summe", ""), "parteien_geschrieben": p, "spiel_geschrieben": s}


# 13.12. (Nutzer): „Meine Zustände“ (Reiter Mods, rechts) - Mod-Auswahl, Mod-Einstellungen und auf Wunsch Parteien + Spiel-Schalter unter eigenem
# Namen. Gespeichert als Pack-Code (dieselbe Übernahme wie „Pack-Code einfügen“) in zustaende.json neben dem Modmanager:
# Liste von {name, zeit (lokal, Text), t (Sekunden), code, summe, mit_parteien, auto, pack, mods (Anzahl)}, neueste zuerst.
# auto = automatische Sicherung vor einer Übernahme vom Host - davon bleiben höchstens ZUSTAND_AUTO_MAX, eigene werden nie automatisch gelöscht.
ZUSTAENDE_DATEI = os.path.join(HIER, "zustaende.json")
ZUSTAND_AUTO_MAX = 5


def zustaende_lesen():
    try: l = json.load(open(ZUSTAENDE_DATEI, encoding="utf-8"))
    except (OSError, ValueError): return []
    if not isinstance(l, list): return []
    l = [z for z in l if isinstance(z, dict) and z.get("name") and str(z.get("code", "")).startswith("DRE1:")]
    return sorted(l, key=lambda z: -int(z.get("t") or 0))


def zustaende_liste():
    """für die Seite: ohne den (langen) Code"""
    return [{k: z.get(k) for k in ("name", "zeit", "t", "summe", "mit_parteien", "auto", "pack", "mods")} for z in zustaende_lesen()]


def _zustaende_schreiben(l):
    json.dump(l, open(ZUSTAENDE_DATEI + ".neu", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(ZUSTAENDE_DATEI + ".neu", ZUSTAENDE_DATEI)


def zustand_speichern(sp, mods, name, mit_parteien, pack="", auto=False, ueberschreiben=False, summe=None, einst=None):
    import time
    name = " ".join(str(name or "").split())[:80]
    if not name: raise ValueError("Bitte einen Namen eingeben.")
    mods = [str(i) for i in (mods or [])]
    if not mods: raise ValueError("Die Auswahl ist leer – nichts zu speichern.")
    l = zustaende_lesen()
    if not ueberschreiben and not auto and any(z["name"] == name for z in l): return {"ok": False, "existiert": True, "name": name}
    code = pack_code_bauen(sp, mods, str(pack or name)[:200], bool(mit_parteien), summe=summe, einst=einst)   # 16.12.: bekannte Prüfsumme spart das Neurechnen (W3175: 12 s)
    jetzt = time.time()
    z = {"name": name, "zeit": time.strftime("%d.%m.%Y %H:%M", time.localtime(jetzt)), "t": int(jetzt), "code": code,
         "summe": (_code_daten(code) or {}).get("summe", ""), "mit_parteien": bool(mit_parteien), "auto": bool(auto),
         "pack": str(pack or name)[:200], "mods": len(mods)}
    l = [z] + [x for x in l if x["name"] != name]
    autos = [x for x in l if x.get("auto")]
    weg = {id(x) for x in autos[ZUSTAND_AUTO_MAX:]}   # Liste ist neueste zuerst
    l = [x for x in l if id(x) not in weg]
    _zustaende_schreiben(l)
    return {"ok": True, "zustand": {k: v for k, v in z.items() if k != "code"}, "liste": zustaende_liste()}


def zustand_sicherung(sp, titel, mods_seite, pack_seite=""):
    """13.12. (Nutzer): vor jeder Übernahme vom Host den eigenen Stand sichern (auto, mit Parteien). Mods = zuletzt angewendete (passt die
    Prüfsumme zu dre_stand.json), sonst die Auswahl der Seite. Name: „<titel> <Datum Uhrzeit>“."""
    import time
    mods, pack, summe, einst = list(mods_seite or []), pack_seite, None, None
    try:
        za = json.load(open(os.path.join(HIER, "zuletzt_angewendet.json"), encoding="utf-8"))
        st = json.load(open(dre_pack.stand_datei(sp), encoding="utf-8"))
        if za.get("ids") and za.get("pruefsumme") and za.get("pruefsumme") == st.get("pruefsumme"):
            mods, pack, summe = za["ids"], st.get("pack") or pack, za["pruefsumme"]
            einst = za.get("einst") if isinstance(za.get("einst"), dict) else None   # 18.12. (Review Host-Pack Fund 6): angewendete Werte, nicht die der Seite
    except (OSError, ValueError, AttributeError): pass
    titel = " ".join(str(titel or "vor Übernahme vom Host").split())[:60]
    return zustand_speichern(sp, mods, f"{titel} {time.strftime('%d.%m.%Y %H:%M')}", True, pack=pack, auto=True, summe=summe, einst=einst)


def zustand_loeschen(name):
    l = zustaende_lesen(); n = [z for z in l if z["name"] != name]
    if len(n) == len(l): raise ValueError("Zustand nicht gefunden.")
    _zustaende_schreiben(n)
    return {"ok": True, "liste": zustaende_liste()}


def pack_code_lesen(code):
    import base64, zlib
    code = "".join(str(code).split())
    if not code.startswith("DRE1:"): raise ValueError("Das ist kein Pack-Code (er beginnt mit DRE1:).")
    try: c = json.loads(zlib.decompress(base64.b64decode(code[5:])).decode("utf-8"))
    except Exception: raise ValueError("Pack-Code unvollständig oder beschädigt – bitte ganz kopieren.")
    kat = {m["id"]: m for m in katalog()}
    def _alt(i): d, b = os.path.split(i); return (d + "/" if d else "") + dre_pack.ALT_ORDNER + "/" + b
    c["mods"] = [_alt(i) if i not in kat and _alt(i) in kat else i for i in c.get("mods", [])]   # 20.11. (Punkt 8): verschobene Fassungen
    # 17.12. (Plan 1817 P4, Review Host-Pack Fund 4): die Werte der verschobenen Fassungen mitnehmen - sonst fehlte ihr Schluessel im Katalog
    # und die Host-Werte wurden still nicht uebernommen
    if isinstance(c.get("einst"), dict): c["einst"] = {(_alt(i) if i not in kat and _alt(i) in kat else i): w for i, w in c["einst"].items()}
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


def eigene_api(pfad_, d, e, sp):
    """13.12. (Nutzer: Reiter „Eigene Mods“, nur im Entwicklermodus): Liste/Prüfen/Hinzufügen/Schalten/Entfernen. d["mods"] = aktuelle
    Auswahl der Seite (Prüfstand)."""
    import base64
    def _basis(): return mods_laden(d.get("mods") or [])
    if pfad_ == "/api/eigene":
        return {"ok": True, "an": bool(e.get("eigene_an")), "mods": dre_eigene.liste(HIER, e), "ordner": dre_eigene.ordner(HIER, e)}
    if pfad_ == "/api/eigene_hauptschalter":
        e["eigene_an"] = bool(d.get("an")); speichere_einstellungen(e); return {"ok": True, "an": e["eigene_an"]}
    if pfad_ == "/api/eigene_hinzufuegen":
        roh = base64.b64decode(d.get("zip") or "")
        i = dre_eigene.hinzufuegen(HIER, e, sp, str(d.get("name") or "")[:60].rsplit(".", 1)[0], zip_roh=roh)
        return {"ok": True, "id": i, "pruefung": dre_eigene.pruefen(HIER, e, sp, _basis(), i)}
    if pfad_ == "/api/eigene_einlesen":
        return {"ok": True, "erg": dre_eigene.einlesen(HIER, e, sp)}
    if pfad_ == "/api/eigene_pruefen":   # alle (oder eine) gegen die aktuelle Auswahl; aktive in Reihenfolge, wie sie eingebaut würden
        b = _basis(); out = []; davor = []
        for it in dre_eigene.liste(HIER, e):
            if d.get("id") and it["id"] != d["id"]: continue
            try: p = dre_eigene.pruefen(HIER, e, sp, b, it["id"], davor if it.get("aktiv") else ())
            except Exception as ex: p = {"id": it["id"], "ampel": "rot", "rot": [f"Prüfung fehlgeschlagen: {ex}"], "gelb": [], "gruen": [], "dateien": [], "stand": ""}
            p["bestaetigt"] = bool(it.get("rot_ok")) and it.get("rot_ok") == p.get("stand")
            out.append(p)
            if it.get("aktiv") and p["ampel"] != "rot":
                try: davor.append(dre_eigene.lade_fertig(HIER, e, it["id"], b))
                except Exception: pass
        return {"ok": True, "pruefungen": out}
    if pfad_ == "/api/eigene_schalten":
        i = str(d.get("id", "")); an = bool(d.get("aktiv"))
        if an:
            p = dre_eigene.pruefen(HIER, e, sp, _basis(), i)
            _pn = [r for r in p["rot"] if r.startswith("passt nicht auf den aktuellen Stand")]
            if _pn: raise ValueError(_pn[0])
            if p["ampel"] == "rot" and not d.get("rot_bestaetigt"): return {"ok": False, "rot": True, "pruefung": p}
            dre_eigene.schalten(HIER, e, i, aktiv=True, rot_ok=p["stand"] if p["ampel"] == "rot" else "")
        else: dre_eigene.schalten(HIER, e, i, aktiv=False, rot_ok="")
        return {"ok": True}
    if pfad_ == "/api/eigene_entfernen":
        dre_eigene.entfernen(HIER, e, str(d.get("id", ""))); return {"ok": True}
    if pfad_ == "/api/eigene_ordner":
        return ordner_oeffnen("eigene")
    raise ValueError("unbekannt")


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def antwort(self, obj, code=200, typ="application/json"):
        b = obj.encode("utf-8") if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code); self.send_header("Content-Type", typ + "; charset=utf-8")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def end_headers(self):   # 17.12. (Sicherheits-Review Fund 4): nicht in fremde Seiten einbetten (Clickjacking)
        self.send_header("X-Frame-Options", "DENY"); self.send_header("Content-Security-Policy", "frame-ancestors 'none'")
        super().end_headers()

    def _host_ok(self):   # 17.12. (Sicherheits-Review Fund 3): DNS-Rebinding - nur Anfragen an 127.0.0.1/localhost beantworten
        return (self.headers.get("Host") or "").lower() in (f"127.0.0.1:{PORT}", f"localhost:{PORT}", "127.0.0.1", "localhost")

    # Fehlerbericht v2 (Nutzer 10.12.): unerwartete Fehler (z. B. W2628 AttributeError) ins modmanager_fehler.log statt still abzubrechen
    def do_GET(self):
        if not self._host_ok(): return self.antwort({"fehler": "fremde Adresse"}, 403)
        # 17.12. (Sicherheits-Review 6): API-Abrufe von fremden Seiten (<img>, fetch) ablehnen - einige GETs belegen den Befehlskanal
        if self.path.startswith("/api/") and (self.headers.get("Sec-Fetch-Site") or "").lower() in ("cross-site", "same-site"):
            return self.antwort({"fehler": "fremde Seite"}, 403)
        try: self._get()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError): pass
        except Exception: self._fehler()

    def do_POST(self):
        if not self._host_ok(): return self.antwort({"fehler": "fremde Adresse"}, 403)
        try: self._post()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError): pass
        except ModFehlt as ex:
            try: self.antwort({"ok": False, "fehler": str(ex)}, 400)
            except Exception: pass
        except Exception: self._fehler()

    def _fehler(self):
        import traceback
        t = traceback.format_exc(); mm_fehler(f"{self.command} {self.path.split('?')[0]}\n{t}"); print(t, file=sys.stderr)
        try: self.antwort({"ok": False, "fehler": "Interner Fehler im Modmanager (steht in modmanager_fehler.log – bitte Fehlerbericht senden)"}, 500)
        except Exception: pass

    def _get(self):
        if self.path == "/" or self.path.startswith("/?") or self.path == "/alt" or self.path.startswith("/alt?"):   # A7: Sprache aus ?l= bzw. einstellungen.json, Tabelle gleich in die Seite
            l = self.path.split("l=", 1)[1][:2] if "l=" in self.path else einstellungen().get("sprache", "")
            seite = (SEITE_ALT if self.path.startswith("/alt") else SEITE).replace("@@MM_VERSION@@", MM_VERSION)   # 11.12.: /alt = Seite vor Entwurf 2
            if l in ("de", "en", "pl"):
                tx = {}
                if l != "de":
                    tx = sprachtabelle(l)
                seite = seite.replace("let SPR='',TX={};", "let SPR=" + json.dumps(l) + ",TX=" + json.dumps(tx, ensure_ascii=False).replace("</", "<\\/") + ";", 1)
            return self.antwort(seite, typ="text/html")
        if self.path == "/api/stand": return self.antwort(stand())
        if self.path == "/api/absturz": return self.antwort(absturz_info(einstellungen().get("spielordner", "")))   # C2
        if self.path == "/inspektor": return self.antwort(INSPEKTOR, typ="text/html")
        if self.path == "/api/partien": return self.antwort(partien(einstellungen().get("spielordner", "")))   # C9
        if self.path.startswith("/api/spielgrafik/"):   # C9 v2: Spielgrafik fuers Statistik-Bild (feste Liste, nur Lesen)
            b = spielgrafik(einstellungen().get("spielordner", ""), self.path.rsplit("/", 1)[1])
            if b is None: return self.antwort({"fehler": "fehlt"}, 404)
            self.send_response(200); self.send_header("Content-Type", "application/octet-stream"); self.send_header("Cache-Control", "max-age=3600")
            self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b); return
        if self.path.startswith("/api/eigene_export?"):   # 13.12.: Eigene Mods als ZIP (Original-Quellen) zum Weitergeben
            from urllib.parse import parse_qs
            ids = [i for i in (parse_qs(self.path.split("?", 1)[1]).get("id") or [""])[0].split(",") if i]
            b = dre_eigene.export_zip(HIER, einstellungen(), ids)
            self.send_response(200); self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", 'attachment; filename="eigene_mods.zip"')
            self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b); return
        if self.path == "/api/zwerge": return self.antwort(zwerge_lesen(einstellungen()["spielordner"]))
        if self.path == "/api/ki": return self.antwort(ki_lesen(einstellungen()["spielordner"]))
        if self.path == "/api/netz": return self.antwort(netz_info())   # A6 (08.12.)
        if self.path.startswith("/api/texte?l="):   # A7 (08.12.): Texttabelle de -> en/pl (modmanager/sprache/<l>.json)
            l = self.path.split("=", 1)[1]
            if l not in ("en", "pl"): return self.antwort({})
            return self.antwort(sprachtabelle(l))
        self.antwort({"fehler": "unbekannt"}, 404)

    def _post(self):
        if self.headers.get("Origin") not in (None, f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"):
            return self.antwort({"fehler": "fremde Seite"}, 403)
        # 17.12. (Plan 1817 P9, Sicherheits-Review Fund 5): POST ohne Origin bleibt fuer die eigenen Python-Aufrufe erlaubt (urllib schickt
        # weder Origin noch Sec-Fetch-*); ein Browser, der Sec-Fetch-Site mitschickt, muss aber von derselben Seite kommen.
        if (self.headers.get("Sec-Fetch-Site") or "").lower() not in ("", "same-origin", "none"):
            return self.antwort({"fehler": "fremde Seite"}, 403)
        n = int(self.headers.get("Content-Length", 0)); d = json.loads(self.rfile.read(n) or b"{}")
        e = einstellungen(); sp = e["spielordner"]
        try:
            if self.path == "/api/mm_beenden":     # v1.1.6 (Plan 7e): Knopf „Modmanager beenden“ (läuft unter Windows ohne Fenster) - auch den Karteneditor
                try:
                    import urllib.request
                    urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8766/api/beenden", data=b"{}", method="POST"), timeout=2)
                except Exception: pass
                self.antwort({"ok": True}); threading.Thread(target=self.server.shutdown, daemon=True).start(); return
            if self.path == "/api/beenden":        # ein neu gestarteter Modmanager beendet so die ältere laufende Fassung
                self.antwort({"ok": True}); threading.Thread(target=self.server.shutdown, daemon=True).start(); return
            if self.path == "/api/sprache":   # A7 (08.12.): gewählte Sprache merken (de/en/pl)
                if d.get("sprache") in ("de", "en", "pl"): e["sprache"] = d["sprache"]; speichere_einstellungen(e)
                return self.antwort({"ok": True})
            if self.path == "/api/ordner_dialog": return self.antwort(ordner_dialog(d.get("start", ""), d.get("titel") or "Diggles-Spielordner wählen"))   # 21.12. (Plan 2112N V6, Nutzer): System-Ordnerfenster statt Ordnerliste
            if self.path == "/api/assistent":   # C5: erster Start? (noch nie eingerichtet und kein gueltiger Spielordner) + gefundene Ordner
                gef = spielordner_suchen()
                for x in gef:   # 11.12. abends: gleicher Ordner ueber Verknuepfung (z. B. Steam-Ordner ueber Verknuepfung) = aktueller Ordner
                    try: x["gleich"] = bool(sp) and os.path.realpath(x["pfad"]) == os.path.realpath(sp)
                    except (OSError, KeyError, TypeError): x["gleich"] = False
                return self.antwort({"zeigen": not e.get("eingerichtet") and not spielordner_ok(sp), "gefunden": gef, "spielordner": sp})
            if self.path == "/api/eingerichtet":
                e["eingerichtet"] = True; speichere_einstellungen(e); return self.antwort({"ok": True})
            if self.path == "/api/einstellungen":
                neu_sp = d.get("spielordner", sp)
                if neu_sp and not spielordner_ok(neu_sp):   # 18.12. (Sicherheits-Review 1717 Fund 7, Rest): nur echte Spielordner (data + Diggles.exe)
                    return self.antwort({**stand(), "spiel_ok": False, "ok": False, "fehler": "Kein Diggles-Spielordner (Unterordner data und Diggles.exe fehlen)"})
                # 14.12. (Plan 1414 D): Host-Einstellungen, die nicht im Pack stehen, beim Ordnerwechsel mitnehmen, falls sie im neuen Ordner fehlen
                # (GOG-Test: diggles_re_karte.txt fehlte -> Startplatz-Abstand 1.0 statt der Wahl des Nutzers)
                if sp and neu_sp and os.path.isdir(neu_sp) and os.path.realpath(neu_sp) != os.path.realpath(sp):
                    for n in ("diggles_re_karte.txt",):
                        q, z = os.path.join(sp, n), os.path.join(neu_sp, n)
                        try:
                            if os.path.isfile(q) and not os.path.exists(z): shutil.copyfile(q, z)
                        except OSError: pass
                e["spielordner"] = neu_sp; speichere_einstellungen(e)
                if not sp and neu_sp:   # 18.12. (Plan 1818 Punkt 14, W3234): Update ohne Spielordner - eigene Mod-Werte gleich jetzt zurueckholen, nicht erst beim naechsten Start
                    def _wz_spaeter():
                        try:
                            _wz = update_werte_zurueck()
                            if _wz: print("Eigene Mod-Einstellungen nach dem Update uebernommen: " + ", ".join(_wz))
                        except Exception as ex: mm_fehler(f"Werte zurueck: {type(ex).__name__}: {ex}")
                    threading.Thread(target=_wz_spaeter, daemon=True).start()
                return self.antwort(stand())
            if self.path == "/api/reste_aufraeumen":   # Plan v1.1.6 Punkt 3: harmlose Hilfsdateien nach dre_altlasten verschieben (nie loeschen)
                ok, fehler = dre_pack.reste_wegraeumen(sp); _RESTE["wert"] = None
                for f in fehler: mm_fehler(f"Reste aufraeumen: {f}")
                return self.antwort({**stand(), "ok": not fehler, "verschoben": len(ok), "fehler": fehler[:5]})
            if self.path == "/api/originalzustand":   # N15 (08.12.): alle Mods + Hülle raus, Spielstände bleiben (Spiel vorher beenden)
                return self.antwort({**stand(), "ok": True, **originalzustand(sp)})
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
            if self.path == "/api/minsleep":       # Plan 2412: Mehr Bilder pro Sekunde (Mindest-Schlaf 0 ms), Hülle ab nacht145h
                r = minsleep_schalten(sp, bool(d.get("an")))
                if not r.get("ok"): return self.antwort(r)
                return self.antwort(stand())
            if self.path == "/api/laa":            # 18.12.: Großer Speicher (LAA), nur Windows
                r = laa_schalten(sp, bool(d.get("an")))
                if not r.get("ok"): return self.antwort(r)
                return self.antwort(stand())
            if self.path == "/api/mp_regeln":      # 18.12. (Hülle nacht136): Pause sofort/Abstimmung, Turbo erlaubt (gilt beim Host, alle 2 s gelesen)
                mp_regeln_schreiben(sp, [d.get("pause", 0), d.get("turbo", 1)]); return self.antwort(stand())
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
                    if "#" in z:   # Review 12.12.: unzulaessige Zeichen im Spitznamen entfernen statt die ganze Zeile (= den Freund) zu verwerfen
                        a, _, n = z.partition("#"); n = " ".join("".join(c if (c.isalnum() or c in ".-_ ") else " " for c in n).split())   # W2757: Zeichen durch Leerzeichen ersetzen (sonst "<b>" -> "b" klebt an)
                        z = a.strip() + (" # " + n if n else "")
                    if z and all(c.isalnum() or c in ".-=:#_ " for c in z): zeilen.append(z)
                open(os.path.join(sp, "diggles_re_hosts.txt"), "w", encoding="utf-8").write("\n".join(zeilen) + ("\n" if zeilen else ""))
                return self.antwort({**stand(), "ok": True})
            if self.path == "/api/offene_spiele":   # Plan 1212 Punkt 6 (Huelle ab nacht123)
                return self.antwort(offene_spiele(sp))
            if self.path == "/api/host_packcode":
                ip = str(d.get("ip", ""))
                if not re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", ip): return self.antwort({"ok": False, "fehler": "Adresse ungültig"})
                return self.antwort(host_packcode_holen(ip))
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
            if self.path == "/api/speicher_info":   # 10.12.: Bereich „Speicherstände“
                return self.antwort(spielstaende_info(sp))
            if self.path == "/api/speicher_archiv":  # 10.12.: alle Spielstände ins Archiv verschieben
                return self.antwort(spielstaende_archivieren(sp, 20 if d.get("behalten") else 0))
            if self.path == "/api/verknuepfung":    # 16.12. (Nutzer): Desktop-Verknüpfung mit Symbol
                return self.antwort(verknuepfung_anlegen())
            if self.path == "/api/spiel_verknuepfung":    # 22.12. (Nutzer): Verknüpfung, die Wiggles direkt startet
                return self.antwort(spiel_verknuepfung_anlegen(sp))
            if self.path == "/api/ordner":          # Nutzer 11.11.: Spielstände-/Karten-Ordner im Dateimanager öffnen
                return self.antwort(ordner_oeffnen(d.get("was", "")))
            if self.path == "/api/karteneditor":   # Karteneditor (eigener Prozess, Port 8766) bei Bedarf starten
                import socket, subprocess
                try: socket.create_connection(("127.0.0.1", 8766), timeout=0.5).close(); laeuft = True
                except OSError: laeuft = False
                alt_ed = False
                if laeuft:   # 17.12. (Review Fund 2): laeuft noch ein Editor aus einem anderen (alten) Paketordner, ihn beenden (ab v1.0.16)
                    try:
                        import urllib.request, urllib.error, time
                        ed = json.loads(urllib.request.urlopen("http://127.0.0.1:8766/api/hier", timeout=2).read().decode("utf-8")); hier_ed = ed.get("hier", "")
                        if ed.get("veraltet") or ed.get("version") != MM_VERSION or os.path.normcase(os.path.normpath(hier_ed)) != os.path.normcase(os.path.normpath(os.path.join(HIER, "..", "karteneditor"))):   # 18.12.: auch nach einem Update im selben Ordner; 19.12.: Version != MM_VERSION (Editor aus v1.1.0 ohne "veraltet"/"version")
                            urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8766/api/beenden", data=b"{}", method="POST"), timeout=3)
                            time.sleep(1.5); laeuft = False
                    except urllib.error.HTTPError as ex: alt_ed = ex.code == 404   # alter Editor ohne /api/hier (bis v1.0.15): laesst sich nicht beenden -> Hinweis (Plan 1817 P10)
                    except Exception: pass   # Zeitueberschreitung o. ae.: nichts tun
                if not laeuft and not spielordner_ok(sp):   # 21.12. (W3493): ohne Spielordner fragte der Editor per Browser-Eingabefeld nach dem Pfad (wirkt eingefroren) -> Hinweis statt Editor
                    return self.antwort({"ok": True, "url": "", "hinweis": "Kein Spielordner eingestellt. Bitte zuerst im Reiter „Einstellungen“ den Diggles-Spielordner wählen (mit Unterordner data und Diggles.exe), dann den Karteneditor öffnen."})
                if not laeuft:
                    ke = os.path.join(HIER, "..", "karteneditor", "dre_karteneditor.py")
                    subprocess.Popen([sys.executable, ke, "--spiel", sp, "--ohne-browser"], cwd=os.path.dirname(ke))
                    import time; time.sleep(1.5)
                if alt_ed: return self.antwort({"ok": True, "url": "http://127.0.0.1:8766/", "hinweis": "Es läuft noch ein Karteneditor aus einer alten Version (vor dem Update). Bitte sein Fenster schließen und dann erneut auf „Karteneditor“ klicken – sonst findet er deine Karten nicht."})
                return self.antwort({"ok": True, "url": "http://127.0.0.1:8766/"})
            if self.path == "/api/pruefen":
                erzeugte_dateien(sp); _bm = mods_laden(d["mods"]); _em, _ea = dre_eigene.aktive_mods(HIER, e, sp, _bm)   # 13.12.: Eigene Mods obendrauf
                erg, pz = dre_pack.pruefen(sp, _bm + _em)
                return self.antwort({"ok": True, "pruefsumme": pz, "dateien": [{"datei": f, "passt": ok} for f, ok in erg],
                                     "warnungen": list(dre_pack.WARNUNGEN), "eigene": [m["name"] for m in _em], "eigene_aus": _ea})   # 01.12. (MM)
            if self.path == "/api/anwenden":
                if spiel_offen(): return self.antwort({"ok": False, "spiel_laeuft": True, "fehler": SPIEL_LAEUFT_TEXT})   # W2740
                fortschritt("vorbereiten")
                with _UMW_SPERRE: pass   # 17.12. (Review 5 Fund 1): erst warten, bis eine laufende Umwandlung (z. B. Werte nach dem Update) fertig ist
                erzeugte_dateien(sp); _bm = mods_laden(d["mods"]); _em, _ea = dre_eigene.aktive_mods(HIER, e, sp, _bm)   # 13.12.: Eigene Mods obendrauf
                _pn = d.get("packname", "eigene Auswahl")
                if d.get("einfach") or not str(_pn).strip():   # 16.12. (Plan 15): Standard / Zustandsname / Custom_<Datum>
                    try: _pn = pack_anzeigename(e, sp, d["mods"])
                    except Exception as ex: mm_fehler(f"pack_anzeigename: {type(ex).__name__}: {ex}")
                _pn += (f" + {len(_em)} eigene Mod(s)" if _em else "")
                log, pz = dre_pack.anwenden(sp, _bm + _em, _pn, melde=lambda i, n: fortschritt("pruefen" if not n else "schreiben", i, n))
                _FREMD["zeit"] = 0.0   # 20.12.: Fremd-Reste neu pruefen
                try:   # C3; 18.12. (Review Host-Pack Fund 6): + angewendete Mod-Werte (Name/Sicherung lesen sonst schon geaenderte, nicht angewendete Werte)
                    _ka = {m["id"]: m for m in katalog() if "fehler" not in m}
                    _ein = {i: _ka[i]["einstellungen"] for i in d["mods"] if i in _ka and _ka[i].get("einstellungen")}
                    json.dump({"ids": list(d["mods"]), "pruefsumme": pz, "einst": _ein}, open(os.path.join(HIER, "zuletzt_angewendet.json"), "w", encoding="utf-8"))
                except OSError: pass
                try: open(os.path.join(sp, "diggles_re_packcode.txt"), "w", encoding="ascii").write(pack_code_bauen(sp, list(d["mods"]), d.get("packname", "Pack"), "nur_parteien", summe=pz))   # C4; 13.12.: + Parteien des Hosts
                except Exception: pass
                try: parteien_schreiben(sp, parteien_lesen(sp))   # Gehirn-Grenze des neuen Packs mitschreiben
                except Exception: pass
                vorschau_auffrischen(sp)   # 11.12.: Lobby-Kartenvorschau
                return self.antwort({"ok": True, "pruefsumme": pz, "log": [{"was": w, "datei": f} for w, f in log], "eigene": [m["name"] for m in _em], "eigene_aus": _ea})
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
                    return self.antwort({"ok": True, "stufen": stufen, "hinweis": ("Laufzeit-Tabelle nicht erneuert: " + f) if f else "Laufzeit-Tabelle neu erzeugt – damit sie wirkt: „Anwenden“ (neue Prüfsumme, auch beim Mitspieler)."})
                f = sw_anwenden(e, sp, st)
                if f: return self.antwort({"ok": False, "fehler": "; ".join(f)})
                return self.antwort({**stand(), "ok": True})
            if self.path == "/api/mod_einstellung":  # Community-Mod mit neuen Einstellungen neu umwandeln (dre_import.py)
                with _UMW_SPERRE:   # 17.12. (Review 3 Fund 2): Lesen von der Platte und Umwandeln zusammen gesperrt - sonst las eine zweite Aenderung die alte mod.json
                    mk = next((m for m in katalog() if m.get("id") == d.get("id")), None)   # G2 (01.12.): Waffenkammer-Grenze auch serverseitig
                    if not mk: return self.antwort({"ok": False, "fehler": "unbekannter Mod"})   # 17.12. (Sicherheits-Review 7): nur Mods aus dem Katalog
                    if mk and "k" in d and "fehler" not in mk:   # 17.12. (Review Host-Pack Fund 2a): nur der geaenderte Wert kommt von der Seite, der Rest von der Platte - sonst
                        d["werte"] = dict(mk.get("einstellungen") or {}); d["werte"][d["k"]] = d.get("v")   # setzte eine zweite schnelle Aenderung die erste zurueck
                    if mk and mk.get("dre_tabelle") == "waffenkammer":
                        neu_an = [z["K"] for z in mk.get("dre_zeilen", []) if not z.get("original_herstellbar") and d["werte"].get("AN_" + z["K"])]
                        wk_max = min(int(mk.get("dre_max_neu") or 25), 22)   # 14.12. (Review): 5 Plätze für DreKampfpuppe frei halten (459 + 2·22 + 5 = 508 ≤ 512)
                        if len(neu_an) > wk_max:
                            return self.antwort({"ok": False, "fehler": f"Waffenkammer: {len(neu_an)} zusätzliche Gegenstände – höchstens {wk_max} möglich (512 Spielstand-Werte je Objekt, 459 belegt, 5 für die Kampfpuppe frei)."})
                    f = mod_umwandeln(e, sp, d["id"], d["werte"])
                if f: return self.antwort({"ok": False, "fehler": f})
                return self.antwort({**stand(), "ok": True})
            if self.path == "/api/bericht_packen":    # Fehlerbericht als ZIP (Spielstand, Pack, Parteien, Log ohne IP-Adressen, Notiz)
                ziel, save = bericht_packen(sp, d.get("notiz", ""), d.get("spielstand") or None)
                return self.antwort({"ok": True, "datei": ziel, "spielstand": save or ""})
            if self.path == "/api/update":          # B10 (09.12.): {"aktion": "pruefen"|"ausfuehren", "erlaubt": true beim ersten Mal}
                e = einstellungen()
                if d.get("aktion") == "still":   # 12.12.: Hinweis unter dem Logo - nie fragen, nur wenn schon erlaubt, Ergebnis 6 h merken
                    if not e.get("update_erlaubt"): return self.antwort({"ok": False})
                    import time
                    if not _UPD_CACHE.get("r") or time.time() - _UPD_CACHE.get("t", 0) > 6 * 3600:
                        _UPD_CACHE.update(r=update_pruefen(), t=time.time())
                    return self.antwort(_UPD_CACHE["r"])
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
                                     "parteien_anders": "parteien" in c and not parteien_gleich(c["parteien"], parteien_lesen(sp))})
            if self.path == "/api/pack_code_uebernehmen":  # Einstellungen umwandeln, Pack speichern, auf Wunsch Parteien schreiben
                # 13.12.: "spiel" getrennt schaltbar (Übernahme vom Host: nur Parteien, keine PC-eigenen Schalter); fehlt es, gilt "parteien" wie bisher
                r = pack_code_uebernehmen(e, sp, d.get("code", ""), parteien=bool(d.get("parteien")), spiel=bool(d.get("spiel", d.get("parteien"))))
                return self.antwort({**stand(), **r})
            if self.path == "/api/host_parteien_uebernehmen":   # 13.12.: nur die Parteien aus dem Code des Hosts (ohne Anwenden, auch bei laufendem Spiel)
                c = _code_daten(d.get("code", ""))
                if not c or not isinstance(c.get("parteien"), dict): return self.antwort({"ok": False, "fehler": "Der Code des Hosts enthält keine Parteien."})
                parteien_schreiben(sp, c["parteien"])
                return self.antwort({**stand(), "ok": True})
            if self.path == "/api/zustaende":       # 13.12. (Nutzer): „Meine Zustände“ - Liste (ohne Code)
                return self.antwort({"ok": True, "liste": zustaende_liste()})
            if self.path == "/api/zustand_speichern":
                return self.antwort(zustand_speichern(sp, d.get("mods") or [], d.get("name", ""), bool(d.get("parteien")), pack=d.get("pack", ""),
                                                      ueberschreiben=bool(d.get("ueberschreiben"))))
            if self.path == "/api/zustand_sicherung":   # automatisch vor einer Übernahme vom Host (auto, mit Parteien, höchstens 5)
                try: host_name_merken(d.get("host", ""))   # 21.12. (Plan 2112N V1): Name des neuen Stands nach der Übernahme
                except Exception as ex: mm_fehler(f"host_name_merken: {type(ex).__name__}: {ex}")
                return self.antwort(zustand_sicherung(sp, d.get("titel", ""), d.get("mods") or [], d.get("pack", "")))
            if self.path == "/api/zustand_loeschen":
                return self.antwort(zustand_loeschen(str(d.get("name", ""))))
            if self.path == "/api/zustand_laden":   # wie „Pack-Code übernehmen“, aber ohne Pack-Datei; Parteien + Spiel-Schalter nur, wenn mitgespeichert
                z = next((x for x in zustaende_lesen() if x["name"] == str(d.get("name", ""))), None)
                if not z: return self.antwort({"ok": False, "fehler": "Zustand nicht gefunden."})
                mp = bool(z.get("mit_parteien"))
                r = pack_code_uebernehmen(e, sp, z["code"], parteien=mp, spiel=mp, pack_datei=False)
                return self.antwort({**stand(), **r, "zustand": z["name"]})
            if self.path == "/api/spiel_starten":   # A4 (Nutzer 10.12.)
                return self.antwort(spiel_starten(sp))
            if self.path == "/api/einbau_pruefen": return self.antwort(einbau_pruefen(sp))   # C3
            if self.path == "/api/host_pack": return self.antwort(host_pack(sp))   # C4
            if self.path == "/api/pack_anzeige":   # 16.12. (Plan 15): Standard / Zustandsname / Custom_<Datum> für den Mehrspieler-Reiter
                try:
                    za = json.load(open(os.path.join(HIER, "zuletzt_angewendet.json"), encoding="utf-8"))
                    st = json.load(open(dre_pack.stand_datei(sp), encoding="utf-8"))
                    if not za.get("ids") or za.get("pruefsumme") != st.get("pruefsumme"): return self.antwort({"ok": False, "fehler": "anderer Stand"})
                    return self.antwort({"ok": True, "name": pack_anzeigename(e, sp, za.get("ids") or [], za.get("einst"))})
                except Exception as ex: return self.antwort({"ok": False, "fehler": f"{type(ex).__name__}: {ex}"})
            if self.path.startswith("/api/eigene"):   # 13.12. (Nutzer): Eigene Mods (nur Entwicklermodus), Kern in dre_eigene.py
                try: return self.antwort(eigene_api(self.path, d, e, sp))
                except ValueError as ex: return self.antwort({"ok": False, "fehler": str(ex)[:400]})
            if self.path == "/api/host_karte": return self.antwort(host_karte(sp))   # 13.12. abends (Hülle 128h)
            if self.path == "/api/host_karte_uebernehmen":
                try: return self.antwort(host_karte_uebernehmen(sp))
                except Exception as ex: return self.antwort({"ok": False, "fehler": str(ex)[:200]})
            if self.path == "/api/host_karte_gesehen":
                e2 = einstellungen(); e2["host_karte_gesehen"] = int(d.get("zeit") or 0); speichere_einstellungen(e2); return self.antwort({"ok": True})
            if self.path == "/api/host_pack_gesehen":   # 13.12.: was = pack | parteien | beide (Standard beide)
                e2 = einstellungen(); w = d.get("was", "beide"); z = int(d.get("zeit") or 0)
                if w in ("pack", "beide"): e2["host_pack_gesehen"] = z
                if w in ("parteien", "beide"): e2["host_parteien_gesehen"] = z
                speichere_einstellungen(e2); return self.antwort({"ok": True})
            if self.path == "/api/absturz_gesehen": return self.antwort(absturz_gesehen(d.get("schluessel", "")))   # C2
            if self.path == "/api/fortschritt":   # 16.12. (Plan 14); {"neu": 1} = Balken beginnt, alten Stand vergessen
                if d.get("neu"): fortschritt("")
                return self.antwort({"ok": True, **FORTSCHRITT})
            if self.path == "/api/spiel_laeuft":    # A4: Knopf ausgrauen, solange Wiggles läuft
                return self.antwort({"ok": True, "laeuft": bool(spiel_offen())})
            if self.path == "/api/release_zustand":  # A5 (Nutzer 10.12.): Schalter, Mod-Werte und Parteien wie im Release
                r = release_zustand(e, sp)
                return self.antwort({**stand(), "ok": not r["fehler"], **r})
            if self.path == "/api/pack_speichern":
                name = "".join(c for c in d["name"] if c.isalnum() or c in "-_ ").strip() or "pack"
                datei = name.replace(" ", "_").lower() + ".json"
                json.dump({"name": d["name"], "version": d.get("version", "1"), "beschreibung": d.get("beschreibung", ""),
                           "mods": d["mods"]}, open(os.path.join(pfad(e["packordner"]), datei), "w", encoding="utf-8"),
                          ensure_ascii=False, indent=1)
                return self.antwort({**stand(), "ok": True, "datei": datei})
        except (ValueError, OSError, KeyError, __import__("zipfile").BadZipFile) as ex:
            if isinstance(ex, (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)): raise   # 15.12.: Browser hat abgebrochen - kein Fehler (do_POST)
            # W2740 (Nutzer 11.12.): gesperrte Datei im Spielordner (Errno 13 / WinError 32) = Wiggles laeuft noch -> verstaendlicher Text statt Python-Meldung
            if isinstance(ex, PermissionError) or getattr(ex, "winerror", None) in (5, 32, 33):
                mm_fehler(f"POST {self.path}: gesperrte Datei ({type(ex).__name__}: {ex})")
                if spiel_offen() is False:   # Review 12.12.: Spiel laeuft nicht -> Ordner schreibgeschuetzt o. ae., nicht "Wiggles laeuft noch"
                    return self.antwort({"ok": False, "fehler": ZUGRIFF_TEXT})
                return self.antwort({"ok": False, "spiel_laeuft": True, "fehler": SPIEL_LAEUFT_TEXT})
            if not isinstance(ex, ValueError): mm_fehler(f"POST {self.path}: {type(ex).__name__}: {ex}")   # Fehlerbericht v2
            if isinstance(ex, ValueError) and " passt nicht auf " in str(ex):   # 20.12.: vermutlich Fremd-Mods im Spiel -> Hinweis in der Oberflaeche
                return self.antwort({"ok": False, "fehler": str(ex), "fremd_hinweis": True, "fremdreste": fremd_kurz(sp)})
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


SEITE = r"""<!doctype html><html lang="de"><head><meta charset="utf-8"><title>Diggles United</title><link rel="icon" type="image/png" href="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAj2ElEQVR42u2dWZBc13nff+ecu3Tf3mbpwQwGGIAAiIUUxRWUtZCibImyY0d2EitVluMHl0uJnKqkkqc82H5JquKnJE9Olf2SlMupyLHsSslLaFm0LJImLYoQQVIkSIIACA6AwQCz9vR2t3NPHs693T1YxK1BgBJP1cU0ZrrvPf39z7d/3zmCMYyjn34UQAB1YJ8Q4g4MdyJYAGaBJuCN41kf4IiBVeCSMeacEOKEMeZV4E1gCzDHnvn2+36IeK8ffPAzX8QYA5bo9wGPCiEeBg4C03z4CP52IwbWgDeMMU8B3waOA1tCCJ57+m/e003fNQBHP/0oSgm0NnPALwohvgIcBaoAWabRaUqqU3SakmlNZjKwYH14hhBIIZFKoRwHRzkox0FKVbyjAxwzxnwd+KYS6pI2mnfLFe8YgAc+9XmkVBhjGsCXhRC/iV35SmtNEkeEYY84CtFpQpZlBYd86IcQAiklynHx/BKlUoDr+SilALSB4xjz+8CfCiFaOtM8/w9/+87u/U7elMt4CXwC+G0hxBcBL00Ser0OYa9DkiaYLLvm5D/M41qLSEiJ67iUgipBUMVxXYDYGPM3wH8Gvg9k74Qb1Nu9ISd+GfiqEOL3hBBHtdaq227R2lyl3+ugtQZjEEJcdX3Yx7W+kzEGrTVR2CcMexhjcBxPSSkPCSH+EdADXplfOJAunTvz3gF48DNfBJgA/pMQ4neAqTDs0dpYpddtk2m9bZI/KWP0+2ZZRhyFxHFodYXj1oUQn8caJ8/u2nN7uHTu9HXvdV0A8pXfBP6LEOJfmSzzuu0WrY01kiS+aiI/iWMbR6QpUdgHwHM9R0j5CWAOeHp+4UDvepxwTQCOfuZREExgif/rWZbJrdY67a0Nsiy7KYQflcW3GugFPSw39DHG4PklKaW8F5hB8MT8ngPhtUC4CoB85ZewYudrWZbJ1uYavc4WJpfzN3JcU+ldcQGYK/7OLQBKwQ1JHJFlGb5fFlLKezCUgCeupRO2AXD004/yjx/4CicvvvwvhRC/Y4xx260Nup3WjSW+MQOCbiO2MQOCjxJ/2/vyORluDSAKENIkBgN+qSyEEPcBlz9/15eORX7KKAiD2Y54tp8UQnwD2N1pt2htrN4w4herXQx/se3/4kdZySLnggK8USBuAW4oaNaYbFKtNQDOG2P+OfC9Uc9ZXkGMBvDbwO4o7NNubdwQ4htj7H0LYhuDMAYpBJLhJQTIwWUGr4UAYUAaC5IUYnif4rvcZCew4IR2a6NQzrtz2jZGxawCK3pyIv+aEOLfaa3V5sYKSRKPl/j5ai3ESzHRAcEpCGyQEqTMiX3FVYBQfH54UzHwR24FTigUs9YppXIFKeU+4E0hxPH5hf0snTuzjQPmhBBfA9xet00chWOdzDZxkxNJIuwqHhDdXkqBkpbQSpirLiksOEqBlAYhDMJYrhAFCHDLhELiKKTXbQO4QoivGWPmir+pkdX/q0KIr6ZpIrc21tBaj2cFjaz6AeHFdsKrfLUPRA0F8e01+BsjnMCIEh78ruCGISdY1G8eJxSiKNMppXKAlGoOOCWE+MH8wn7LAcaYuhDiVwDV73UGjtY4xpXEH65UgxR2tVviFiscHAmOMPaS5qrXauS9EnsfK67MQD+MWke3wkiSmH6vA6CEEL9ijKkDyHx13A8c1VoXbxrL6i8U7Tbis13GSyxBtxFdgCMlrlQ4wsEVCie/yqWAZnOGWrVmPyNBCWG5RloOElilfquIooKW/W7Xxs1s+P5+hMARgIEvALU4DkniZDxPLb70KPELESMtEHb15uKG3AoSMrdqxEDkuJ5PtT7B1MwOJptNykGFrfYWr750nDAK0Qi0NqQG0ixDpwadGcgyssF0hkr/Zo0kiYnjkHK5UgO+IOC7jjGmIYR4CCDq9zAmG8/q52oPVlAQ38p5VXCAECihkEKisCvZdz2q9TpTzR1M75il2qjjuN4A21LJZ312ntbmOpqMNINUG9IsI0kNSapJtSZJU1KtyXLT92YBYXVBRtTvUS5XEEI8ZIxpOMA+4FCWaeI4Gs/TRlY/o6t/sPIt8dUI8ZUQeI6iWqsxPTNDc8ccjclJfL+ElDJXtkP70wC75ndSrwSkRhNrTZxqojglSlLCKCVOEpI0JU5SkjQhSVK0Trcliz5oIOI4Iss0UqpDwD5HCHEHMKXTFJ2OR/wMFO/oz0JBMqo8wZEOQTlgujnNjtk5pqabBJUA13FtFkpKC4CUCFkQ39r5e/fuoewoUgNhGtOPIrr9mE4vpN3t0e706HZ7dPt9wjgijhOSOCKOY5I0xdwEIHSaoNMU6akpIcQdDnAn4KepXRnjHIWTNEr8wtT0PY+JxhQzO2aZmZmhVqvhex6uo3CUg+M4OEqhlAVAjnhlBkFmDI3qBB87sIBwPDIhScnoRwmb7R4r65tcXlljZXWdtY1NNjY32Wq36fV6RFFIFEXEUUTxvT+IQCPY/EGaprie7wN3OsACgNbpeK2FQvyw3XaXwMRkk7379jPRmKBc8vFdF8917OW4uI6D4ygcx8kBUJYDBgBYLtjY3OR//o/HyQx4QYXG1BQzczuY372HOw7t556772Kz1WXx/AXeOneBi5eWWVlZZWNjg263S+j2iUILxgcFgs2mpcV/Fxxs3Q5Z/stxTOBK8VO8FoCUgubMDiYnJvEcB1c5uI6D53r4roPrunhOzgGOQimFlGqEAyAzVsxFjstbZ99ifX2NxEgSA5kAx/eZbM5w+8HD3P/AAxy5407uuOMIZxfPcfLUac6dO8/y8jIbGxv0HAelHMKwT5qmNxSEoVOmi1/Nql17Dvx7YL7ftxUN43y4KAJqsvB4BSWvkPkz+J6L57n4nmdfu67lhvy157q4ruUIJRVSirxCIQ/CScnFt87SbW8hpAQEGVbRbWxscvLUGZ79/nM8//wLpGnCXXce4cjhQ5QrlUF5idbZgFuNMR8IJ7i+T6kcAGyqXXsO/BtgNux3ieNo7AAUgTMlBSXfoxKUKXkejUaDSqUyJLo7BGGU+I5SuSLOQxi5j4AAqRRrly6ycXl58MxhjNUSMU01q2trvPDCSzz//HFc1+UTD97Prt27rCgzhlH9lxkzUM43CgTP8ymVKwCrateeA//aAtC7IQBYrzcnfqVMvVJlZqrJzPQkfrmM6xRccPXKd9Rw1QsxDDsXMSDX90ijkKUzp3K9YP8xCIx1wS0gUoKB9Y1Njr/wIqdPn+bI4UPcc/fHkVKRppokSUjTFLBckGl9w0Dw/FIBwKUbDIAllO+7VIKAWrXCjmaT/fv2ce9dd1KtBPTDCM/1LOFHAFBSDj3jkdUvlcIvlwiqVSq1OrWJCc6dPkmv3cbaWSY3U/PXonBLLHRZlnH+whLPP/8CkxMNPvWpT+L7PlEUW/M0SSAXRTdKHN1wAIbheYHrOASVgFqlwkyzyf59e7n/3ns4tH8PJ156kTg1BEElt4Jy4ivrmEkhUFKgpMJxXDzfJ6hWqE9N4/k+UkrKlQrGGM6fem2gnI0Z+gqGjIE5kH83gaDd6fDiSy8hgEc++xClcoleLyQMQ5IkITMZOueCcYPwgXCAlfuKcrlMtVphenqKfbft5YF77ubQgX385Tf/gr/568fw/RI7d+/GdZxc7NiVr5TCdR0836cUlPBLJRzPcka5UsXzfTKdYoDGdJPL5xfZWlvBGrpFjrkAwQx0Q/F7IQRxnHDi1ddIdcJPP/JZXNel2+3R7/dJkgSTmYFlBONz1j4QAKSQlEolKkGFiYkGe/fu4Z677+LjHzvEY3/1GI899teYNCbt95jfcxvVWg3XUbiui+97lMol/HIZ3/fzolgLjI39CyqNCZRyyNIUx/PwywGLr79CmiYYpF25kEedzIAzBrkBY6OAWmtOvnEKpSSPfPZhtM7odLr0ej3SvMZVj1kf3FAAiom6jkMQBNRqNXbNz3PnHUf4qaP38f3v/QPf+JM/QycxrhSYJCIol9l7+0Eq1SqNyUk8z8t9AImSRcqySF+CyTI8v0S5EiAdB52mVBsTbK2vs3ZhccRZy+eU6wNG9IHJQRCiAOE0O3Y0+cQnjrLV7tDpdOj1+mhtq73HqQ9GAXDGAukVQ0hpRUepzOTkBAsLC9x7z8e5uLTE//nGn9Hr9yk5yooGA5cvLCKFwPN9KrUajpQkUYiOY0SWh7OL5Glur8f9HqWgTKlsg3VSKe576HNcOPU6q2srZFKSYcgMZEKQCYkxGpODIyWYjDxUIuh1u/zR//o6e/fu4f777mF9fYN2uz1QzKnWmKEDNbYh3/8thmN09ft+iUqlwuzsHIcPH6JWrfD1P/4Gly+v5B4hFLK439ki6vdtEjtNcX2PSr1OtTGBH5SRjswT9tYqUlKSRhE6SVBC4pd8qvU6Cwdu566feghfKTwJnpC4ssiw2c8VgcAiNlUUCEgpuXTpEn/0v/439WrAHUcOMTc3R6VSwfd9XMcZeLK3LAAAUko8z8cvlZiYnGT3wm4OH7qdJ598ihdefGkgHkZHHEV0t1oox7G2eL4qPd+jUm9YIMpl6w3n1hFZRtzv519C4HkutUaDBz73MyzsP4QyGkdkuELgCjMAocg1F7kJBrlku3iOH3+Rv/vuExw5fJCFhd1M5iFxz/NsOGTc9BrXjYrVr5SD63kEQcDMzAwHD95O2O/z/x77FkmSMhohKmyVTGs21y7jep6VtyYbxpOkxPVLBI0JgkYDr+TnChnSMMTo1IooBMpRzO5e4Of+xa9z/8M/w/zCHmrVKq5SSJOhELl5a1XzdrvIXkmS8Jd/9Rj9fo9DB29nZmaGICgaMsbPBWPVAUIIazp6HvV6nZ0757ht7wKPf+tbLJ47jxzE882I12rB27x8CSklGjA6A+WQBx3yaKpElUq4vk8aR8T9PmmSkoQhpZqbVxdY42bPwUPM7r2NdqvF6soKS+fPc+KHL/GDY8+R9qNBkVdW3NsMFbYQgsXFczz55FN88Wd/lp0751heXqbT6eC6jrWyxgjAWDigmJCUMjcjfSYmJ9izZ4FMa5586ukiGV18YDtwQGttlTRJcD3XvvfKYlCKaKrELwdUJiYIajXbg5bafjSdpugkJY1jjNaUymV27l7grvsf4OMPHCUolXIdkMeoCl0gzLYySK01TzzxFFmasmfPAhOTE1YPuO5ADI0LhLFxgMidJ8d1KQcBU5NT7FnYzauvvspbby0ihLXHhyAUgTNACHpbm/TaW1TmdtpWpzxCedVzsDJbKRdVde19DKR5gqXIAessQxu4vLTEs999nNdOnCDsbOFIgTYCbTKkEGSjdCxyGEJw9q1FTrz6Krft28/U5BRLwUW63Q5KqYFfMI4xVq2Sd4hQqQQ0m9NMNOo8d+wHhFF0NS3FiPwVgqjfY2t9DTWwNraDay87XamkvaT9KQQ4rotTxJCktIvBcXjj+HO8/v2niTqtvISFQeXFNQu98meGUcRzzx1jolGn2ZymUglwHBfljNdyH9vdpJQ4ynqy1UqVHTtmiKKQ1157/aoa52HF2vCHThM2Ll+yf5PCihYAaWylBjZULJXCaE0ShTZimRnbBitsoZGUEldKtM7QxjA9O4fveehUkxiGBV1C5CWNZlBdN8qgAnjttdeJwpAdO2aoVqojEVq5XaTeCgCIPFLpui6VSoWZ5jTLF5cHdv8IvRkWntuEjaWuLdlI05Q07BOm7UHBVaGIlRAEExMox0XHic0JOA5okK6HyR2vgoMyrVk4eJjJ5g6i5QvWFyhqS5FIUmSexLE+gdimjC9dXmF5eZmZ5jSVSsXqAKXGGph73yJoVAErpXA9l6AS0KjXWTx3jn6/P2BxGIbHRgExmSFoTLJjYS/9bpeo3yfuh8RRSBrH6LwFtsgLSykp1aqU6w0cz0M5js0tuF5e8qIGIq8xNc1tRz6Wl7+M1JsOxNq2apdtBkK/32fx3DkajYat1PDcPEU6PkU8Fh1gQwU5+zsuQblMuVzi4tLSNVlVjNocxlAKKtzz2S8wPbfLckGSr24pUa6LWyrhBQFuqTTQA7biIiNL06H/4VszVTmKLEnIkgQlJfs/djdBUBmpvisKga+0hrbrAa01S0sXKZd8gjx5NCiRGVfQcix3If8yUuK4DqVSCSUlK6trwxW17csVMtfglcrc/dBPs+fQEXRmZbpUCsdz8YMALyjj+D5SqUEcaBDZJFeoecWXchS1ZpPpXbtozMyglI0pzczvZseuPcMqPBiYo4NwBEMxNFwbhtXVVZRSlEolHHckKjumMT6VnrO0klYPIKDb6RZ/yvu3BlgMXuy/825uO3QEpRw8z8d1HYQxthxFORQhTCMKpy0Dk9nXGSBz3VPyKdXquKUyynUp1+r4QYXFN06iHEVzfhdvnjwxQnyGWbYRpwyTN4/kRO507XdwXTcXbeKa5vFNB6DI1ha6QCBseu/ab86BkUzvmCWoVnF9f8ja+SrPiupmgAyMhDRJyFJtdUnOBsHUFEFjAuW6FI6BEILa1CS1iUlaGxu4jmtXvykIb7abooNO/+1+YhIn1gAYyP5tAvTWAeD6wFw9TK6Hi2xVpjO7w0qSQKaRQuAoNcxmGSsqTAaZyDBGD8ggpcQPKugkJe73EUrhlQMc38Zu6pOTdNttW4oyIPxow4dEjtxvIIY+oD6zsQFQ5J9GM0ie616nQcKmCJXj4vpl4iS2kUmToYTA9708E+bayGVeDSFhoGDtxiDCErxSwS2VCdtbpFGMThK8oIJUilK1yuzCHh760j+h1+vx7JPfIeyF2xRx0Xc2Ghsqqvpc18EYq5CzPIFguBWDcXnyWmd6IHoqlcqVdM9leW6v53vwJDlBEwG+5yHzVKHWGqGULeRVDn5QxvN9eq1N0n4IwiCkRDkOynUoVatEvR5hr0e8sY7jl/DKZWpTk5SqFX7xN75GKiTffewvrQ6AbR2ZRaemEXaiAqgGFcgykjhGp3rsHZhjAyDLSznSJCUMQ7TWNJvT21qFippOYwwZBum4GCGI4xijHITnkOqMJElJ05Q4isiUolwJKFeruL5ni72Us00/6FTjZBnk4ki5LlGvTxSFNr8gBP1ejygMqU9N5xw1YnoKgTQZMq8nkhKyzIIx05xG64wwDAc54uxWA8Dk1WRZlpGkCb1+n34YMT+/E6VUbrkwsGRsqjAHwEAUJwhfcOG1N5Am4+Bdd3Pq5RcxccR9j/wM1ckplJIIYZW08qzXazJrHYXdDiKPDRUEcnyfKIpora0RRRFhGBEnMW+eeBmybFuxcNEie6UydpRi1845+v0+/V7fGgBabytrv+kADApOc9mfxAm9bo9Wa4uFPQuUy2V63e621W9ByJCOS6o1cRLT77R58dmnUVlKe32Ny6dOINOIiWaT5vwuEBKRlyk6fgmd2c5DlaR0NjaIej38oIJ0HTBs64jpbm0RJymnX32Ft15/ZdhFOfIdRK6UM1OYzIagVGZhYTetVotet0sSWwCKMsZxOGNjzYhl2sr/brfLyuoqc3Nz7NgxkxMjX/0GMmw4WChFkmqiKGHx7Ju0Nlu02x1eO/4snW6Hfpxw6ocv0NnaIgr7+WXFSqo1cRSTpilhv0+n1WL90jJbq6t0tlpsrqywdukSnXabzJi8QyahOtnE8ctDn4K8xzh3ymTuIGIMs7NN5nbMsLaySrfbJUkSa2CMsY9ifDogy2xPVpLQ6Xa4vLLKfXffxeEjhzlz+s2BVZcJu8kagDaGJE3Z3NzkzBsniXSCUYqintAYuLS0xMbaGhNTkwOvVwA6y4iThKrrkubJGEPu/An79zRNR+o+NbN79/GZiSkuL19k6fx5lpYusLq2TrvbhUQPiktdKal7gk9+/Dbqsk+0fh4ZtzH6FgYAsLZ8mtDt9lhdXWNzq82DRx/gO3/7dyRxbEEQtrtFCMHGxjqn3jjJ1voardVVHCERgwyJICMjUw5brZYtdfG8QTg4zTLiNCWzMQiiXo9MZxgMWmdkJiPLDGFkW5NSbXvFkJJGcwa/WmdmYS+bm5usrq6xsnKZ9Y11on6HmptRLbs8eO/H6HRadDbX8HWXKS9l0+ihEXqdpNFNAaDYRy1NEvq9Husb6yyeO88dd97Bnr17eOPkGwiTV6zlmah2u82rL7+IFOBKhRlYTBnGSIxSTOzaSz+M0Gtrtpzd83EcZa0lrYmiCKkkBkGUJIOi2jRNiaKIfr9PqjWptoAlSUIUJ0R5vY9yrLPmlso0ppuoeAsTta3xgGDpwhKtrRZhGOIKTcMzdPvjawAfCwCjijhJEqIoYnNjk8XF89x5x2Ee+ezDnD51On8Pwz0HckvCYBCZBqkgyyubRYZXDqjPzNHr94miiDTVRL0O5147QblapTm/Gy+o2Hqi3G9I05T1y5d487VXiKMEr1pja3MDp1SmOjmNdF17nyQhimKiOCaMY8IwAp1Q8STGqSIkrF48xZ2HdrF/vsJbZ1PSJKXkGDwFYWoX0vtVw2MVQcYYkiQljmO2tra4uLzM2bcW+exnH+bbj3+Hs2fPopBkmRmAYIxB5Ra9yTRGKkxm7fFIZ/TCkDCKkEKSJCmvPPsUp49/H9d1mNl9G/c8/HlqE5P28wYW33iNl5/9e9ob62gERjnEcUImBF6lSm1qB/XpJl45IDMQxbE1U6MYlcUY33q8M40qD969m2rgEdy1k+M/fIPV1XUk4CpBmI6HB8ZWGzpaL2PzsipP0HgcOXwIz3U5/sKLds+50bDo4HnDkhU7ZA5mxNTMLEIpm+J88TjtdhttDJ12m2BiGq9UJk4SLl1c4tgT32Fzc53USJLMEKeaBEOaGXr9iPX1dS4vX2J9bY1ur2cbulNNnKYIk1FyLJCuqzi0bwdB2WWz1ePZ46fZbHXIMLQjQ6yHCfx3Oz6Q6mi7q6zAcRyCSoUHj97P6TOnOX9haViNxtBLzozJzdUsd6asQ9Xa2CSMImoTEyRxwpmTr9PtddBIMqmYnNuFcj36YciJ48dYvnCOODPEOiPSGbE2JNqQZHYrA51BojW9sEurtc7m5ga9bg+de9IlZT3gKNZcWt1idb3DM8dO8ubiZSviMtjo24qLcQAw9sIsk5uWURTR7XZZXl7m1ddOsmt+J7/2a7/K2bcWuXhx2YaGpcRVDr7vEgQlqnkXTaNmr3q1Sq1SpVGv45arrK5v8M++/MvUAlur2QtDXjq1yFany77d83zpF36OMHyEONX0+xGdXo9Or0+73WGr06Hd6dDpduh0u/TD0IqfOKIXhpiNdXbtXuDwJz7F2tJbtLbanFlc5cTJ8/S7NktnjGErykiyYQvu+x03JBxtsowoDHGUw/r6GouLi7z08gk+98hDfPWrv8FTTz1Ds9lkbnaGmekm01NTNBo16rUKlUoZ33XxXQffteXpSkiiKGZjY5M983OU8jrNXr9H7ZnnqFUrfOzIQSpBYDfr0FleF5TlnnaaEzum1+/T7nTZ2mqztr7B6toaly+vsLq6zqc//UmOHr2fp7/7OCdfeZFer0sSRSRpQppltMKMzX62fSuAWwGAQvaPJuh932dmpsn+Awc4ePAQ+/bvRzkev/ClX+JzP/15oijCURInL7i1rUgCqQSOyl/LostSUPE8JibqSAFGKpCSykSDn//5L2Aya/trnVpPTwjIBMLkeWrlIFwPr2wIag2mmoZU5+ZqHkLxPJ9KtcpGq8WeI/dinArn3zzFucWzrHWXWW1HdKLUFnKNcSOo9wzAlcEo13Wp1xvsmN3BzvmdzO+cZ3Z2lubMDI1Gg0a9Dgh0mtJoNOh0O2y1WoMwb6YTkijO3f2ETKdonZDGMUkc5U0SGpPZJH8Ry4eh/igyckKqQZGw69qqCZWHvl3XtZUUynbhO/m8K5UqURSDkUxOTCMPeUzN7mb+9lWWL11i6eJFLl68yOXLl9na2rJ7TYxhM9l3DcDoQx3HoVKtMj3dZHbW7vlQr9cpB7a1SGvN6soK62trgyq2IAiYndnB/v17ee3VE/zJn/wZKysrxHGEToZnDtikjsaGUUfOHyjSaSMLcDilYfK5yN0KUVTRWatMKQfHdfFdj+ZMky//8j/l6NGjvPTiy1xeWaXXswq5iKrqLGNyaoqgWmF+125aWy1WV1a5dPkSa6s2RvR++sjeMQCjDyhW+9T0NPVG3W4pI2Bl5TIXzp8njMI8hGsb3owxuJ5HuVym2ZzhwIH93H//fRw5fIhmc5pjP/jBsAd4tBeY7dwuCuIWAvgKU3xQcZ2/sHPOhtiNoKWzjEOHD3Pw0CG+f+x43j98hrW1VXr9PkkcI6TtcysHAaVymVKphOf7OK7DzvldTE1Ns7XVYm1tjfbWlk0svUsg3hEARe2/4zgEQYWgUsFxHDqdNutra4RRSJK79tc6uEFKied7+arOwxZZxsnXT/LDl18e7gc0CnYRljCDCpZt9aTXnesIOOaqvzEsCJCSl15+hb/4q2/Rarc5++ZZVldX6XQ79Hpd4ii232Xk8yJvhXIdW4Lvl0r4vk8lsCGSbrdjOehd7DnxtgAM2o7y4tckiVld7Q0a1641bB/AdoImcUKPXr5CDf1+n0vLF9nY2Bh2nhQ7LBZNdqNVEfnGT+YdmB+jOdvRXXVzMuY/BBeXl/m/3/wmc3M76XQ6dLtd+v0ecWxXshjpiCnmkWlNlMeg2u32YIE5eWGy53kkQgzM1rcDwcEeTnNNjV7cwO65kG5jscHE3gHKw53FI8jzxutrq3nZohh942CTv6sJt52w13nQdiLzNkEzKdlstYjiGNf1iMI+cfEdR0ThsMH7GmDnMbA4tp32Vx5ecU0Qhv+PHexRTUhxdW5m9JCCd0Pw64FgjCGO422bY1zzflcCccXEr0mIH/HcHzWMMYRhSBzH76kV9cr3Xrkv3bXuNULrVQe4BHbnkeIGV35ofN3zw+M/3tF9r+NtXpWPfR9e6bue0zu43/XGwE9Sg03rLznAOeCGNKC92wl+kPe4kfd7u2cpNVC95yRwAoicfDuAj8aNHYXCBiLghMyP51tXjoNy3Js9vx/7oYZtTuvGmFcl9mzEk1IqPM+/2fP7sR+e5xfbpZ0E3pRCiJYx5u8B/FKAEPKm77X84ziscWNbbPP//70QoiVzA+5xoO35JVzvx+0MzltnuJ6H55UA2liaI/PF/jxwTClFObAFtR9xwfhGQctyUCnOnzwGPG+M3TIBIcSWMeaPAV0OqrjuR1ww7uG6HuWgCqCNMX8shNgCkMee+XaB0J8DzzuOS1CtfyA+wU/CKBzboFrHsVbm88CfG2M49sy3h7WhQohlY8wfAElQqeH5pZs99x+b4fklgkoNIDHG/IEQYrDRqQQY4YI/NcZ8SylFvTGJUs5HXPA+hjHGtkk1pvIyffMtLI0HBz+PcgBAC3se7nm/FFCrT3wkit7jKERPrT6BXyoDnMfStjUa+hgAUJzs9vm7vvQ9Y8zvAmGlVqdaa3wEwrscBfGrtQaVWh0gNMb87lc+9x+/B2w7f37bWZJL584Q+SnAy0BDCPlTnl8SJstIkvgD22P/wzwKGlWqdeoT00gpM2PM7wH/9eWz302vPGX7qtNUl86dYX7PgRTBsxjmpJT3en5ZYCCJo49A+BFjuPInqE9MIaU0xpg/RPBbCDrXOuL8mucJL507w/zCgRB4GpiRUt7tl8pSKkWSJy7ggw3j3spjUBOrHOoT09TqE0gptTHmD4H/AKxf73z5656ovXTuDLv23N4DngBKQoj7PL/keJ5vD8IZ2TXqJxWI0e/vl8pMTM0QVKoIIUJjzH8XQvyWEOK6xIe3OVN+6dzpghOeBC4JIe51HLdeKtsmaHsi0XA3lJ8UILbVRrketfok9YnpIo52wRjzO8B/g2uLndHxIwGAgThKsR7c08CclPI23y+pUjmw+zdn2TVbN4s6ng/3MFydARV4nk+1NkFjYppyUEFKGRtjHgP+LTaqkLwd8d8VdR741BeQUmKMaQBfFkL8JnAfoLS2TdVhv0sSR6Q6HWsv7c0exX5IjnJw89MvvHwvCkADx40xvw/8qRCilZmMHzzz+Du797udzMjJ27PALwkhvoI9G7E67BfOt5DMdUU2Wlr4YRn5NskyL2dUjoOjnNHNmjrAMWPM14E/R7AsENts/Hf0mPc6vxEg6lhOeFQI8TBwEJgGftxCqjGwBrxhjHkK+DZwHNgaPaL83Y6xCOijn360uFcd2CeEuMMYcyewIISYBZp8+ACJgVVjzCXgnBDiRJ4/fxPYAsw7kfFvN/4//0Ph/l2/hr8AAAAASUVORK5CYII=">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{--bg:#16181d;--feld:#20232a;--rand:#2e323b;--text:#e4e6ea;--grau:#8b919c;--akzent:#d9a441;--gut:#5fb878;--warn:#d9a441;--schlecht:#d9655b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.45 system-ui,Segoe UI,sans-serif}
header{padding:14px 20px;border-bottom:1px solid var(--rand);display:flex;gap:16px;align-items:center;flex-wrap:wrap}
h1{font-size:18px;margin:0;color:var(--akzent);font-weight:600}main{display:grid;grid-template-columns:minmax(0,1fr) 360px;gap:16px;padding:16px 20px}
@media(max-width:900px){main{grid-template-columns:1fr}}
.karte{background:var(--feld);border:1px solid var(--rand);border-radius:8px;padding:12px 14px}
h2{font-size:14px;margin:0 0 10px;color:var(--grau);text-transform:uppercase;letter-spacing:.05em;font-weight:600}
.mod{display:grid;grid-template-columns:24px minmax(0,1fr) auto;gap:10px;padding:9px 0;border-top:1px solid var(--rand);align-items:start}.mod>*,.eschalter>*{min-width:0}/* 17.12. (Plan 22): Waffenkammer-Tabelle lag unter der rechten Spalte */
.mod.buendel .name{font-weight:600}.mitglieder{display:flex;flex-wrap:wrap;gap:4px 14px;margin-top:6px}.mitglieder label{display:flex;gap:4px;align-items:center}
.mod:first-of-type{border-top:0}.name{font-weight:600}.klein{color:var(--grau);font-size:13px}
.ampel{font-size:12px;padding:2px 8px;border-radius:10px;white-space:nowrap;border:1px solid}
.obrowser{border:1px solid var(--rand);border-radius:6px;padding:8px;margin:6px 0}.oliste{max-height:260px;overflow:auto;display:flex;flex-direction:column;align-items:flex-start;gap:2px}.oliste button{text-align:left}
.getestet,.ampel.gezielt{color:var(--gut);border-color:var(--gut)}.ampel.mitgelaufen{color:#8fbf8f;border-color:#8fbf8f}.ampel.lokal{color:var(--grau);border-color:var(--grau)}.ungetestet{color:var(--warn);border-color:var(--warn)}.problem{color:var(--schlecht);border-color:var(--schlecht)}
button,select,input{background:#2a2e36;color:var(--text);border:1px solid var(--rand);border-radius:6px;padding:7px 12px;font:inherit}
button{cursor:pointer}button:hover{border-color:var(--akzent)}button.haupt{background:var(--akzent);color:#1b1b1b;border-color:var(--akzent);font-weight:600}
input[type=checkbox]{width:18px;height:18px;accent-color:var(--akzent);margin-top:2px}
.reihe{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0;align-items:center}ol{margin:6px 0;padding-left:22px}li{margin:3px 0}
.pfeile button{padding:0 6px;margin-left:4px}pre{white-space:pre-wrap;font-size:13px;margin:0;color:var(--grau)}
.summary{cursor:pointer}.summe{font-family:ui-monospace,Consolas,monospace;color:var(--akzent)}.fehler{color:var(--schlecht)}.ok{color:var(--gut)}
#busy{position:fixed;top:0;left:0;right:0;height:4px;overflow:hidden;z-index:99;visibility:hidden}#busy.an{visibility:visible}
.fbalken{display:inline-block;margin-left:.5em;white-space:nowrap}.fbalken progress{width:12em;height:.8em;vertical-align:middle;accent-color:var(--akzent)}.fbalken small{margin-left:.4em;opacity:.85}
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
.eschritt{margin:12px 0 4px;font-size:.95em;color:var(--akzent)}.estart{border:1px solid var(--akzent);border-radius:8px;padding:10px 12px;margin-bottom:10px}.ewarn{border:1px solid var(--schlecht);border-radius:6px;padding:8px 10px;margin:8px 0}
.eschalter{display:grid;grid-template-columns:24px minmax(0,1fr) auto;gap:10px;padding:8px 0;border-top:1px solid var(--rand);align-items:start}.eschalter:first-of-type{border-top:0}
.efest{color:var(--gut);font-size:12px;white-space:nowrap}.epflicht{font-size:12px;color:var(--akzent);white-space:nowrap}
details.einst{margin-top:4px}details.einst>summary{cursor:pointer;color:var(--grau);font-size:13px}details.eliste>summary{cursor:pointer;color:var(--grau);font-size:13px;padding:6px 0}
.eliste ul{margin:4px 0 8px;padding-left:20px;columns:2;column-gap:24px}.eliste li{font-size:13px;break-inside:avoid}
/* 11.12. (Nutzer): Entwurf 2 – Reiter links, dunkles Thema, Kacheln; Haupt-Knöpfe Stil C (ruhig, Symbol im gelben Kreis) */
:root{--bg:#0f1115;--leiste:#14171c;--feld:#191c22;--feld2:#1f232b;--hover:#262b34;--rand:#272c35;--rand2:#343a45;--text:#e8eaee;--grau:#8e95a1;--grau2:#666d79;
 --akzent:#f0b44c;--akzent-t:#1e1505;--akzent-weich:rgba(240,180,76,.12);--gut:#5fc48a;--gut-weich:rgba(95,196,138,.12);--warn:#f0b44c;--schlecht:#ef6f64;--blau:#6ea8ff;--blau-weich:rgba(110,168,255,.12);
 --held:radial-gradient(1200px 300px at 85% -40%,rgba(240,180,76,.16),transparent 60%),linear-gradient(160deg,#1d2028,#16191f);--schatten:0 10px 30px rgba(0,0,0,.35)}
body.reiterseite{background:linear-gradient(to right,var(--leiste) 231px,var(--rand) 231px,var(--rand) 232px,var(--bg) 232px);font:14.5px/1.5 system-ui,"Segoe UI",Ubuntu,sans-serif;display:grid;grid-template-columns:232px minmax(0,1fr);min-height:100vh}
.sym{width:18px;height:18px;flex:none}
.seitenleiste{padding:18px 14px;display:flex;flex-direction:column;gap:4px;position:sticky;top:0;height:100vh;overflow:auto}
.marke{display:flex;align-items:center;gap:11px;padding:4px 8px 16px}
.reiter .extern{margin-left:auto;color:var(--grau2);font-size:12px}
.marke .logo{width:52px;height:52px;border-radius:11px;display:block;flex:none;box-shadow:0 3px 12px rgba(255,106,58,.18)}.logo img{width:52px;height:52px;display:block}   /* 12.12. (Nutzer): Logo 52 px */
.marke .logo .sym{width:22px;height:22px}.marke b{display:block;font-size:16px;line-height:1.25;white-space:nowrap}
.updhinweis{display:block;margin:-8px 8px 12px;padding:6px 10px;border-radius:9px;background:var(--akzent-weich);border:1px solid var(--akzent);color:var(--akzent);font-size:12.5px;font-weight:600;text-align:left;width:calc(100% - 16px);cursor:pointer}.updhinweis:hover{filter:brightness(1.2)}.marke small{color:var(--grau2);font-size:12px}
.ansichtplatz{padding:0 8px 10px}.ansichtplatz .ansicht{width:100%}.ansichtplatz .ansicht button{flex:1}
.seitenleiste button.reiter.discord:hover{color:#8f9bff}
.reiter{display:flex;align-items:center;gap:12px;padding:10px 12px;border-radius:9px;color:var(--grau);font-weight:550;border:0;background:none;text-align:left;width:100%}
.seitenleiste button.reiter:hover{background:var(--hover);color:var(--text);border:0}
.seitenleiste button.reiter.an{background:var(--akzent-weich);color:var(--akzent)}
.reiter .zahl{margin-left:auto;font-size:11.5px;padding:1px 8px;border-radius:9px;background:var(--feld2);color:var(--grau);font-weight:600}
.reiter.an .zahl{background:var(--akzent);color:var(--akzent-t)}
.nleer{flex:1;min-height:12px}
.nstatus{font-size:12.5px;color:var(--grau);padding:10px 12px 0;border-top:1px solid var(--rand);display:grid;gap:6px;min-width:0}
.versteckt{display:none}.einzeilig{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
*{scrollbar-color:#3a404b transparent}
.punkt{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--gut);margin-right:7px;box-shadow:0 0 0 3px var(--gut-weich)}.punkt.aus{background:var(--schlecht);box-shadow:0 0 0 3px rgba(239,111,100,.12)}
.inhalt{padding:26px 32px 48px;max-width:1320px;width:100%;min-width:0}.inhalt.breit{max-width:none}
.titel{display:flex;align-items:center;gap:12px;margin-bottom:18px}.titel h1{margin:0;font-size:24px;font-weight:700;color:var(--text)}.unter{color:var(--grau);font-size:13px}
.panel{display:none}.panel.an{display:block}
.raster{display:grid;gap:18px;align-items:start}.r2{grid-template-columns:repeat(2,minmax(0,1fr))}.rstart{grid-template-columns:minmax(0,1.15fr) minmax(0,1fr)}.rmods{grid-template-columns:minmax(0,1fr) 380px}
.spalte{display:grid;gap:18px;min-width:0}
@media(max-width:1100px){.r2,.rstart,.rmods{grid-template-columns:1fr}}
/* Karten wie Kacheln im Entwurf */
.karte{background:var(--feld);border:1px solid var(--rand);border-radius:14px;padding:18px 18px 16px;box-shadow:var(--schatten)}
.karte h2,details.kat>summary h2{font-size:15px;text-transform:none;letter-spacing:0;color:var(--text);font-weight:650;margin:0 0 12px}
.karte h3{font-size:14px;color:var(--text)}
details.kat>summary h2{margin:0}
#einbauwarn,#hostpack,#absturz{margin:0 0 16px!important;border-radius:12px!important}
/* Eingaben und Knöpfe */
button,select,input,textarea{background:var(--feld2);color:var(--text);border:1px solid var(--rand2);border-radius:9px;font:inherit}
button{padding:7px 13px;transition:border-color .15s,color .15s,background .15s}button:hover{border-color:var(--akzent);color:var(--akzent)}
button:disabled{opacity:.45;cursor:not-allowed}button:disabled:hover{border-color:var(--rand2);color:var(--text)}
select,input{padding:7px 10px}textarea{background:var(--feld2)!important;border-color:var(--rand2)!important;border-radius:9px!important}
.ansicht{border-color:var(--rand2);border-radius:9px}.ansicht button{border-radius:0}.ansicht button.an{background:var(--akzent-weich);color:var(--akzent)}
/* Stil C: Hauptknopf neutral-hell, fett, Symbol im gelben Kreis, Rand gelb beim Daraufzeigen */
button.haupt{display:inline-flex;align-items:center;gap:9px;background:#2a2f39;border:1px solid #3d4452;color:#fff;font-weight:650;padding:6px 14px 6px 7px}
button.haupt::before{content:'';flex:none;width:22px;height:22px;border-radius:50%;background:var(--akzent) center/12px no-repeat url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%231e1505' stroke-width='2.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M9 5.5l6.5 6.5L9 18.5'/%3E%3C/svg%3E")}
button.haupt:hover{border-color:var(--akzent);background:#30353f;color:#fff}
button.haupt:disabled:hover{border-color:#3d4452;background:#2a2f39}
#spielstart::before{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M8 5v14l11-7z' fill='%231e1505'/%3E%3C/svg%3E")}
button.haupt[onclick^="anwenden"]::before,button.haupt[onclick^="packCodeEin"]::before,button.haupt[id$="_ja"]::before{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%231e1505' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5 12.5l4.5 4.5L19 7.5'/%3E%3C/svg%3E")}
#hostpack button.haupt::before,#osliste button.haupt::before{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%231e1505' stroke-width='2.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M19.5 12a7.5 7.5 0 1 1-2.2-5.3'/%3E%3Cpath d='M19.5 4.5v4h-4'/%3E%3C/svg%3E")}
/* Startseite */
.held{background:var(--held);border:1px solid var(--rand);border-radius:18px;padding:24px 28px;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:24px;align-items:center;margin-bottom:18px;box-shadow:var(--schatten)}
/* 11.12. abends (Nutzer, Entwurf A): Reiter Mehrspieler = Startleiste + Offene Spiele | Freunde + die 3 letzten Partien */
.startleiste{grid-template-columns:auto minmax(0,1fr);padding:16px 22px}.startleiste .heldknoepfe{order:-1}.standzeile .summe{margin:0 6px}
#pkarten_karte{margin-top:18px}
.anlknopf{border:1.5px solid var(--akzent);color:var(--akzent);background:var(--akzent-weich);font-weight:650;padding:7px 16px}.anlknopf:hover{background:var(--akzent);color:var(--akzent-t)}   /* 12.12. (Nutzer): Anleitung besser sichtbar */   /* 12.12. (Nutzer-Foto): Block klebte an Freunde */
.pkarten{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin-top:10px}.pkarte{border:1px solid var(--rand);border-radius:12px;padding:10px 12px;background:rgba(0,0,0,.15)}
.pkarte .pkopf{display:flex;justify-content:space-between;gap:8px;color:var(--text)}.pkarte table{width:100%;border-collapse:collapse;margin:6px 0}.pkarte th{font-weight:600;color:var(--leise,#9aa0aa);text-align:center;padding:2px 3px}.pkarte td{text-align:center;padding:2px 3px}.pkarte th:first-child,.pkarte td:first-child{text-align:left}
@media (max-width:1100px){.pkarten{grid-template-columns:1fr}}
.held .oberzeile{font-size:12px;text-transform:uppercase;letter-spacing:.09em;color:var(--grau);font-weight:600}
.held .pack{font-size:28px;font-weight:750;margin:2px 0 8px;word-break:break-word}
.hreihe{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.held .summe{display:inline-flex;padding:4px 10px;border-radius:8px;background:var(--feld2);border:1px solid var(--rand);font-size:14px;letter-spacing:.03em}
.pill{display:inline-flex;align-items:center;gap:6px;padding:4px 11px;border-radius:20px;font-size:13px;font-weight:600;background:var(--blau-weich);color:var(--blau)}
.heldknoepfe .startreihe{flex-direction:column;align-items:stretch;margin:0}
#spielstart{font-size:18px;padding:13px 30px 13px 13px;border-radius:14px;gap:14px}#spielstart::before{width:34px;height:34px;background-size:17px}
#spielstand_hinweis{text-align:center;max-width:280px}
/* 12.12. (Nutzer, Startknopf-Entwurf 2 mit DU-Logo): Felsknopf aus der Spielgrafik, Schrift Percolator aus dem Spielordner; fehlt beides, bleibt der alte Knopf */
#spielstart.wstil{padding:6px 28px 6px 10px;border-radius:14px;border:1px solid #6b5a3a;gap:14px;background-size:180px;background-position:center;box-shadow:inset 0 1px 0 rgba(255,230,170,.15),0 6px 18px rgba(0,0,0,.45)}
#spielstart.wstil::before{display:none}#spielstart.wstil img{width:64px;height:64px;margin:-4px -2px;display:block;filter:drop-shadow(0 2px 4px rgba(0,0,0,.7))}#spielstart.wstil canvas{display:block}
#spielstart.wstil:hover{border-color:var(--akzent);filter:brightness(1.12)}#spielstart.wstil:disabled{filter:grayscale(.7) brightness(.7)}#spielstart.wstil:disabled:hover{border-color:#6b5a3a}
@media(max-width:800px){.held{grid-template-columns:1fr}}
#start_links #auswahl{max-height:300px;overflow:auto;padding-right:6px}
.zsliste{max-height:230px;overflow:auto;margin-top:8px}.zs{display:flex;gap:6px;align-items:center;padding:6px 0;border-top:1px solid var(--rand)}.zs .zsk{flex:1;min-width:0}.zs .zsn{overflow-wrap:anywhere;font-weight:600}.zs.auto .zsn{font-weight:500;color:var(--grau)}.zsauto{font-size:11px;padding:0 6px;border-radius:6px;background:var(--feld2);color:var(--grau);font-weight:600}.zs button{padding:2px 9px;font-size:12.5px}
#mods_rechts{position:sticky;top:20px;max-height:calc(100vh - 40px);overflow-y:auto}#mods_rechts #auswahl{max-height:42vh;overflow:auto;padding-right:6px}

section.panel[data-p="start"]{--akzent:#d9b46e;--akzent-weich:rgba(217,180,110,.10)}   /* 21.12. (Nutzer B2): Gelb im Reiter Mehrspieler sanfter (vorher #f0b44c) */
.os-schalterreihe{display:flex;gap:10px;flex-wrap:wrap;margin:6px 0 10px}.os-schalter{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--rand2);border-radius:8px;background:transparent;color:var(--grau);padding:6px 12px;margin:0;font-weight:600}.os-schalter{border-width:1.5px;padding:7px 14px;transition:border-color .15s,color .15s}.os-schalter.an{color:var(--text);border-color:var(--akzent)}.os-schalter:not(.an){border-color:#4a4f59;color:var(--grau)}.os-schalter:not(.an):hover{border-color:#6b7180;color:var(--text)}.os-schalter.an:hover{color:var(--text)}.os-schalter:not(.an) .zahl{opacity:.6}   /* 21.12. (Nutzer B1): kein An-Aus-Schalter mehr - gelber Rahmen = an, grauer Rahmen = aus */.os-sw{display:inline-block;width:30px;height:16px;border-radius:8px;background:var(--rand2);position:relative;flex:none}.os-sw::after{content:"";position:absolute;top:2px;left:2px;width:12px;height:12px;border-radius:50%;background:var(--grau);transition:left .15s}.os-schalter.an .os-sw{background:var(--akzent)}.os-schalter.an .os-sw::after{left:16px;background:var(--akzent-t)}.os-schalter .zahl{display:inline-block;min-width:18px;padding:0 5px;border-radius:9px;background:var(--rand2);color:var(--text);font-size:12px;text-align:center}.segment{display:inline-flex;border:1px solid var(--rand2);border-radius:8px;overflow:hidden;margin:6px 0 10px}.segment button{border:0;border-radius:0;background:transparent;color:var(--grau);padding:7px 14px;margin:0;font-weight:600}.segment button+button{border-left:1px solid var(--rand2)}.segment button.an{background:var(--akzent-weich);color:var(--akzent)}.segment .zahl{display:inline-block;min-width:18px;padding:0 5px;margin-left:6px;border-radius:9px;background:var(--rand2);color:var(--text);font-size:12px;text-align:center}.segment button.an .zahl{background:var(--akzent);color:var(--akzent-t)}
.oskarte{border:1px solid var(--rand);border-radius:10px;padding:12px 14px;margin:10px 0;background:var(--feld2)}.oskarte.offen{border-color:rgba(95,196,138,.55)}.oskarte .kopf{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.oskarte .host{font-size:17px;font-weight:700;color:var(--text)}.abz{font-size:12px;padding:2px 8px;border-radius:6px;background:var(--rand);color:var(--grau)}.plak{margin-left:auto;font-size:12px;font-weight:600;padding:3px 10px;border-radius:12px}.plak.offen{background:var(--gut-weich);color:var(--gut)}.plak.laeuft{background:var(--akzent-weich);color:var(--akzent)}.plak::before{content:'';display:inline-block;width:7px;height:7px;border-radius:50%;background:currentColor;margin-right:6px;vertical-align:1px}.oskarte .modus{margin:6px 0;color:var(--text)}.chips{display:flex;gap:6px;flex-wrap:wrap}.chip{font-size:12px;padding:3px 8px;border-radius:6px;background:var(--rand);color:var(--grau)}.oskarte .fuss{display:flex;align-items:center;gap:10px;flex-wrap:wrap;border-top:1px solid var(--rand);margin-top:10px;padding-top:8px;font-size:12.5px}.oskarte .fuss .rechts{margin-left:auto;color:var(--grau)}
.freund{display:flex;align-items:center;gap:8px;padding:7px 0;border-top:1px solid var(--rand)}
/* 12.12. (Nutzer, Entwurf F1): Freundesliste wie bei Steam/Discord */
.fl-kopf{display:flex;align-items:center;gap:10px}.fl-kopf h2{margin:0}.fl-zahl{color:var(--grau);font-size:13px}
.fl-gr{font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--grau2);margin:14px 0 4px}
.fl{display:flex;align-items:center;gap:12px;padding:8px 10px;border-radius:12px}.fl:hover{background:rgba(255,255,255,.04)}
.av{position:relative;width:40px;height:40px;border-radius:50%;display:grid;place-items:center;font-weight:700;color:#111;flex:none;font-size:16px}
.av i{position:absolute;right:-1px;bottom:-1px;width:13px;height:13px;border-radius:50%;border:3px solid var(--flaeche,#1b1e24);background:#666}
.av i.on{background:var(--gut)}.av i.lob{background:var(--akzent)}.av i.spiel{background:#5b8cff}
.fl .nm{font-weight:650;color:var(--text);font-size:15px}.fl .nm small{font-weight:400;color:var(--grau2);font-size:12px;margin-left:6px}
.fl .zs{display:block;font-size:12.5px;color:var(--grau)}.fl .zs.lob{color:var(--akzent)}.fl .zs.ok{color:var(--gut)}.fl .zs .warn{color:#ff8a5c}.fl .zs .gl{color:var(--gut)}
.fl .rechts{margin-left:auto;display:flex;gap:6px;align-items:center;position:relative}.fl .rechts button{white-space:nowrap}.fl .mehr{padding:3px 9px;font-size:16px;line-height:1}
.fl.off{opacity:.6}.fl.vor{border:1px dashed var(--akzent);margin-top:4px}
.flmenue{position:absolute;right:0;top:34px;z-index:20;background:#22262e;border:1px solid var(--rand);border-radius:10px;padding:6px;min-width:210px;display:flex;flex-direction:column;gap:2px;box-shadow:0 8px 24px rgba(0,0,0,.45)}
.flmenue button{background:none;border:0;text-align:left;padding:6px 9px;font-size:13px;border-radius:7px}.flmenue button:hover{background:rgba(255,255,255,.06)}.flmenue .rot{color:#ff8a5c}
.flfuss{display:flex;gap:10px;align-items:center;border-top:1px solid var(--rand);margin-top:12px;padding-top:10px;font-size:12.5px;color:var(--grau)}
.flform{flex-direction:column;gap:8px;margin-top:10px;padding:10px;border:1px dashed var(--rand);border-radius:12px}.freund:first-child{border-top:0}.freund .fp{width:8px;height:8px;border-radius:50%;background:var(--grau2);flex:none}.freund .fp.an{background:var(--gut)}.freund .fn{font-weight:600;color:var(--text)}.freund .fa{color:var(--grau);font-size:12.5px}.freund .fz{margin-left:auto;display:flex;gap:4px}.freund button{padding:3px 9px;font-size:12.5px}
.anl{padding-left:20px;line-height:1.5}.anl li{margin:8px 0;color:var(--text)}
.ampel:empty{display:inline-block;width:11px;height:11px;padding:0;border-radius:50%;vertical-align:-1px;margin:0 3px}.ampel.gruen:empty{background:#4caf50}.ampel.gelb:empty{background:#e0b030}.ampel.rot:empty{background:#e05040}
.eigzeile{border:1px solid var(--rand);border-radius:6px;padding:7px 9px;margin:7px 0}.eigzeile ul{margin:4px 0 0 0;padding-left:18px}
</style></head><body class="reiterseite"><script>/* 11.12.: Ansicht sofort setzen (sonst blitzt beim Laden kurz die Entwickler-Ansicht auf) */try{const a=localStorage.getItem('dre_ansicht')||'einfach';if(!(a=='entwickler'&&localStorage.getItem('dre_entw_frei')=='1'))document.body.classList.add('einfach')}catch(e){document.body.classList.add('einfach')}</script><div id="busy"></div><div id="toast" role="status"></div>
<div id="partienfenster" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,.65);z-index:70;align-items:center;justify-content:center"><div class="karte" style="width:min(1000px,96vw);max-height:92vh;overflow:auto">
<div class="reihe"><h2 style="margin:0">Letzte Partien</h2><span style="margin-left:auto"></span><button class="haupt" onclick="partieBild()">Als Bild kopieren</button><button onclick="partienZu()">Schließen</button></div>
<div id="partieninhalt" class="klein">…</div></div></div>
<div id="assi" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,.65);z-index:80;align-items:center;justify-content:center"><div class="karte" style="width:min(640px,94vw);max-height:90vh;overflow:auto">
<h2 id="assititel">Einrichtung</h2><div id="assiinhalt"></div><div class="reihe" style="margin-top:12px"><span class="klein" id="assischritt"></span><span style="margin-left:auto"></span><button id="assizu" onclick="assiFertig()">Überspringen</button></div></div></div>
<nav class="seitenleiste"><div class="marke"><span class="logo"><img alt="" src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAj2ElEQVR42u2dWZBc13nff+ecu3Tf3mbpwQwGGIAAiIUUxRWUtZCibImyY0d2EitVluMHl0uJnKqkkqc82H5JquKnJE9Olf2SlMupyLHsSslLaFm0LJImLYoQQVIkSIIACA6AwQCz9vR2t3NPHs693T1YxK1BgBJP1cU0ZrrvPf39z7d/3zmCMYyjn34UQAB1YJ8Q4g4MdyJYAGaBJuCN41kf4IiBVeCSMeacEOKEMeZV4E1gCzDHnvn2+36IeK8ffPAzX8QYA5bo9wGPCiEeBg4C03z4CP52IwbWgDeMMU8B3waOA1tCCJ57+m/e003fNQBHP/0oSgm0NnPALwohvgIcBaoAWabRaUqqU3SakmlNZjKwYH14hhBIIZFKoRwHRzkox0FKVbyjAxwzxnwd+KYS6pI2mnfLFe8YgAc+9XmkVBhjGsCXhRC/iV35SmtNEkeEYY84CtFpQpZlBYd86IcQAiklynHx/BKlUoDr+SilALSB4xjz+8CfCiFaOtM8/w9/+87u/U7elMt4CXwC+G0hxBcBL00Ser0OYa9DkiaYLLvm5D/M41qLSEiJ67iUgipBUMVxXYDYGPM3wH8Gvg9k74Qb1Nu9ISd+GfiqEOL3hBBHtdaq227R2lyl3+ugtQZjEEJcdX3Yx7W+kzEGrTVR2CcMexhjcBxPSSkPCSH+EdADXplfOJAunTvz3gF48DNfBJgA/pMQ4neAqTDs0dpYpddtk2m9bZI/KWP0+2ZZRhyFxHFodYXj1oUQn8caJ8/u2nN7uHTu9HXvdV0A8pXfBP6LEOJfmSzzuu0WrY01kiS+aiI/iWMbR6QpUdgHwHM9R0j5CWAOeHp+4UDvepxwTQCOfuZREExgif/rWZbJrdY67a0Nsiy7KYQflcW3GugFPSw39DHG4PklKaW8F5hB8MT8ngPhtUC4CoB85ZewYudrWZbJ1uYavc4WJpfzN3JcU+ldcQGYK/7OLQBKwQ1JHJFlGb5fFlLKezCUgCeupRO2AXD004/yjx/4CicvvvwvhRC/Y4xx260Nup3WjSW+MQOCbiO2MQOCjxJ/2/vyORluDSAKENIkBgN+qSyEEPcBlz9/15eORX7KKAiD2Y54tp8UQnwD2N1pt2htrN4w4herXQx/se3/4kdZySLnggK8USBuAW4oaNaYbFKtNQDOG2P+OfC9Uc9ZXkGMBvDbwO4o7NNubdwQ4htj7H0LYhuDMAYpBJLhJQTIwWUGr4UAYUAaC5IUYnif4rvcZCew4IR2a6NQzrtz2jZGxawCK3pyIv+aEOLfaa3V5sYKSRKPl/j5ai3ESzHRAcEpCGyQEqTMiX3FVYBQfH54UzHwR24FTigUs9YppXIFKeU+4E0hxPH5hf0snTuzjQPmhBBfA9xet00chWOdzDZxkxNJIuwqHhDdXkqBkpbQSpirLiksOEqBlAYhDMJYrhAFCHDLhELiKKTXbQO4QoivGWPmir+pkdX/q0KIr6ZpIrc21tBaj2cFjaz6AeHFdsKrfLUPRA0F8e01+BsjnMCIEh78ruCGISdY1G8eJxSiKNMppXKAlGoOOCWE+MH8wn7LAcaYuhDiVwDV73UGjtY4xpXEH65UgxR2tVviFiscHAmOMPaS5qrXauS9EnsfK67MQD+MWke3wkiSmH6vA6CEEL9ijKkDyHx13A8c1VoXbxrL6i8U7Tbis13GSyxBtxFdgCMlrlQ4wsEVCie/yqWAZnOGWrVmPyNBCWG5RloOElilfquIooKW/W7Xxs1s+P5+hMARgIEvALU4DkniZDxPLb70KPELESMtEHb15uKG3AoSMrdqxEDkuJ5PtT7B1MwOJptNykGFrfYWr750nDAK0Qi0NqQG0ixDpwadGcgyssF0hkr/Zo0kiYnjkHK5UgO+IOC7jjGmIYR4CCDq9zAmG8/q52oPVlAQ38p5VXCAECihkEKisCvZdz2q9TpTzR1M75il2qjjuN4A21LJZ312ntbmOpqMNINUG9IsI0kNSapJtSZJU1KtyXLT92YBYXVBRtTvUS5XEEI8ZIxpOMA+4FCWaeI4Gs/TRlY/o6t/sPIt8dUI8ZUQeI6iWqsxPTNDc8ccjclJfL+ElDJXtkP70wC75ndSrwSkRhNrTZxqojglSlLCKCVOEpI0JU5SkjQhSVK0Trcliz5oIOI4Iss0UqpDwD5HCHEHMKXTFJ2OR/wMFO/oz0JBMqo8wZEOQTlgujnNjtk5pqabBJUA13FtFkpKC4CUCFkQ39r5e/fuoewoUgNhGtOPIrr9mE4vpN3t0e706HZ7dPt9wjgijhOSOCKOY5I0xdwEIHSaoNMU6akpIcQdDnAn4KepXRnjHIWTNEr8wtT0PY+JxhQzO2aZmZmhVqvhex6uo3CUg+M4OEqhlAVAjnhlBkFmDI3qBB87sIBwPDIhScnoRwmb7R4r65tcXlljZXWdtY1NNjY32Wq36fV6RFFIFEXEUUTxvT+IQCPY/EGaprie7wN3OsACgNbpeK2FQvyw3XaXwMRkk7379jPRmKBc8vFdF8917OW4uI6D4ygcx8kBUJYDBgBYLtjY3OR//o/HyQx4QYXG1BQzczuY372HOw7t556772Kz1WXx/AXeOneBi5eWWVlZZWNjg263S+j2iUILxgcFgs2mpcV/Fxxs3Q5Z/stxTOBK8VO8FoCUgubMDiYnJvEcB1c5uI6D53r4roPrunhOzgGOQimFlGqEAyAzVsxFjstbZ99ifX2NxEgSA5kAx/eZbM5w+8HD3P/AAxy5407uuOMIZxfPcfLUac6dO8/y8jIbGxv0HAelHMKwT5qmNxSEoVOmi1/Nql17Dvx7YL7ftxUN43y4KAJqsvB4BSWvkPkz+J6L57n4nmdfu67lhvy157q4ruUIJRVSirxCIQ/CScnFt87SbW8hpAQEGVbRbWxscvLUGZ79/nM8//wLpGnCXXce4cjhQ5QrlUF5idbZgFuNMR8IJ7i+T6kcAGyqXXsO/BtgNux3ieNo7AAUgTMlBSXfoxKUKXkejUaDSqUyJLo7BGGU+I5SuSLOQxi5j4AAqRRrly6ycXl58MxhjNUSMU01q2trvPDCSzz//HFc1+UTD97Prt27rCgzhlH9lxkzUM43CgTP8ymVKwCrateeA//aAtC7IQBYrzcnfqVMvVJlZqrJzPQkfrmM6xRccPXKd9Rw1QsxDDsXMSDX90ijkKUzp3K9YP8xCIx1wS0gUoKB9Y1Njr/wIqdPn+bI4UPcc/fHkVKRppokSUjTFLBckGl9w0Dw/FIBwKUbDIAllO+7VIKAWrXCjmaT/fv2ce9dd1KtBPTDCM/1LOFHAFBSDj3jkdUvlcIvlwiqVSq1OrWJCc6dPkmv3cbaWSY3U/PXonBLLHRZlnH+whLPP/8CkxMNPvWpT+L7PlEUW/M0SSAXRTdKHN1wAIbheYHrOASVgFqlwkyzyf59e7n/3ns4tH8PJ156kTg1BEElt4Jy4ivrmEkhUFKgpMJxXDzfJ6hWqE9N4/k+UkrKlQrGGM6fem2gnI0Z+gqGjIE5kH83gaDd6fDiSy8hgEc++xClcoleLyQMQ5IkITMZOueCcYPwgXCAlfuKcrlMtVphenqKfbft5YF77ubQgX385Tf/gr/568fw/RI7d+/GdZxc7NiVr5TCdR0836cUlPBLJRzPcka5UsXzfTKdYoDGdJPL5xfZWlvBGrpFjrkAwQx0Q/F7IQRxnHDi1ddIdcJPP/JZXNel2+3R7/dJkgSTmYFlBONz1j4QAKSQlEolKkGFiYkGe/fu4Z677+LjHzvEY3/1GI899teYNCbt95jfcxvVWg3XUbiui+97lMol/HIZ3/fzolgLjI39CyqNCZRyyNIUx/PwywGLr79CmiYYpF25kEedzIAzBrkBY6OAWmtOvnEKpSSPfPZhtM7odLr0ej3SvMZVj1kf3FAAiom6jkMQBNRqNXbNz3PnHUf4qaP38f3v/QPf+JM/QycxrhSYJCIol9l7+0Eq1SqNyUk8z8t9AImSRcqySF+CyTI8v0S5EiAdB52mVBsTbK2vs3ZhccRZy+eU6wNG9IHJQRCiAOE0O3Y0+cQnjrLV7tDpdOj1+mhtq73HqQ9GAXDGAukVQ0hpRUepzOTkBAsLC9x7z8e5uLTE//nGn9Hr9yk5yooGA5cvLCKFwPN9KrUajpQkUYiOY0SWh7OL5Glur8f9HqWgTKlsg3VSKe576HNcOPU6q2srZFKSYcgMZEKQCYkxGpODIyWYjDxUIuh1u/zR//o6e/fu4f777mF9fYN2uz1QzKnWmKEDNbYh3/8thmN09ft+iUqlwuzsHIcPH6JWrfD1P/4Gly+v5B4hFLK439ki6vdtEjtNcX2PSr1OtTGBH5SRjswT9tYqUlKSRhE6SVBC4pd8qvU6Cwdu566feghfKTwJnpC4ssiw2c8VgcAiNlUUCEgpuXTpEn/0v/439WrAHUcOMTc3R6VSwfd9XMcZeLK3LAAAUko8z8cvlZiYnGT3wm4OH7qdJ598ihdefGkgHkZHHEV0t1oox7G2eL4qPd+jUm9YIMpl6w3n1hFZRtzv519C4HkutUaDBz73MyzsP4QyGkdkuELgCjMAocg1F7kJBrlku3iOH3+Rv/vuExw5fJCFhd1M5iFxz/NsOGTc9BrXjYrVr5SD63kEQcDMzAwHD95O2O/z/x77FkmSMhohKmyVTGs21y7jep6VtyYbxpOkxPVLBI0JgkYDr+TnChnSMMTo1IooBMpRzO5e4Of+xa9z/8M/w/zCHmrVKq5SSJOhELl5a1XzdrvIXkmS8Jd/9Rj9fo9DB29nZmaGICgaMsbPBWPVAUIIazp6HvV6nZ0757ht7wKPf+tbLJ47jxzE882I12rB27x8CSklGjA6A+WQBx3yaKpElUq4vk8aR8T9PmmSkoQhpZqbVxdY42bPwUPM7r2NdqvF6soKS+fPc+KHL/GDY8+R9qNBkVdW3NsMFbYQgsXFczz55FN88Wd/lp0751heXqbT6eC6jrWyxgjAWDigmJCUMjcjfSYmJ9izZ4FMa5586ukiGV18YDtwQGttlTRJcD3XvvfKYlCKaKrELwdUJiYIajXbg5bafjSdpugkJY1jjNaUymV27l7grvsf4OMPHCUolXIdkMeoCl0gzLYySK01TzzxFFmasmfPAhOTE1YPuO5ADI0LhLFxgMidJ8d1KQcBU5NT7FnYzauvvspbby0ihLXHhyAUgTNACHpbm/TaW1TmdtpWpzxCedVzsDJbKRdVde19DKR5gqXIAessQxu4vLTEs999nNdOnCDsbOFIgTYCbTKkEGSjdCxyGEJw9q1FTrz6Krft28/U5BRLwUW63Q5KqYFfMI4xVq2Sd4hQqQQ0m9NMNOo8d+wHhFF0NS3FiPwVgqjfY2t9DTWwNraDay87XamkvaT9KQQ4rotTxJCktIvBcXjj+HO8/v2niTqtvISFQeXFNQu98meGUcRzzx1jolGn2ZymUglwHBfljNdyH9vdpJQ4ynqy1UqVHTtmiKKQ1157/aoa52HF2vCHThM2Ll+yf5PCihYAaWylBjZULJXCaE0ShTZimRnbBitsoZGUEldKtM7QxjA9O4fveehUkxiGBV1C5CWNZlBdN8qgAnjttdeJwpAdO2aoVqojEVq5XaTeCgCIPFLpui6VSoWZ5jTLF5cHdv8IvRkWntuEjaWuLdlI05Q07BOm7UHBVaGIlRAEExMox0XHic0JOA5okK6HyR2vgoMyrVk4eJjJ5g6i5QvWFyhqS5FIUmSexLE+gdimjC9dXmF5eZmZ5jSVSsXqAKXGGph73yJoVAErpXA9l6AS0KjXWTx3jn6/P2BxGIbHRgExmSFoTLJjYS/9bpeo3yfuh8RRSBrH6LwFtsgLSykp1aqU6w0cz0M5js0tuF5e8qIGIq8xNc1tRz6Wl7+M1JsOxNq2apdtBkK/32fx3DkajYat1PDcPEU6PkU8Fh1gQwU5+zsuQblMuVzi4tLSNVlVjNocxlAKKtzz2S8wPbfLckGSr24pUa6LWyrhBQFuqTTQA7biIiNL06H/4VszVTmKLEnIkgQlJfs/djdBUBmpvisKga+0hrbrAa01S0sXKZd8gjx5NCiRGVfQcix3If8yUuK4DqVSCSUlK6trwxW17csVMtfglcrc/dBPs+fQEXRmZbpUCsdz8YMALyjj+D5SqUEcaBDZJFeoecWXchS1ZpPpXbtozMyglI0pzczvZseuPcMqPBiYo4NwBEMxNFwbhtXVVZRSlEolHHckKjumMT6VnrO0klYPIKDb6RZ/yvu3BlgMXuy/825uO3QEpRw8z8d1HYQxthxFORQhTCMKpy0Dk9nXGSBz3VPyKdXquKUyynUp1+r4QYXFN06iHEVzfhdvnjwxQnyGWbYRpwyTN4/kRO507XdwXTcXbeKa5vFNB6DI1ha6QCBseu/ab86BkUzvmCWoVnF9f8ja+SrPiupmgAyMhDRJyFJtdUnOBsHUFEFjAuW6FI6BEILa1CS1iUlaGxu4jmtXvykIb7abooNO/+1+YhIn1gAYyP5tAvTWAeD6wFw9TK6Hi2xVpjO7w0qSQKaRQuAoNcxmGSsqTAaZyDBGD8ggpcQPKugkJe73EUrhlQMc38Zu6pOTdNttW4oyIPxow4dEjtxvIIY+oD6zsQFQ5J9GM0ie616nQcKmCJXj4vpl4iS2kUmToYTA9708E+bayGVeDSFhoGDtxiDCErxSwS2VCdtbpFGMThK8oIJUilK1yuzCHh760j+h1+vx7JPfIeyF2xRx0Xc2Ghsqqvpc18EYq5CzPIFguBWDcXnyWmd6IHoqlcqVdM9leW6v53vwJDlBEwG+5yHzVKHWGqGULeRVDn5QxvN9eq1N0n4IwiCkRDkOynUoVatEvR5hr0e8sY7jl/DKZWpTk5SqFX7xN75GKiTffewvrQ6AbR2ZRaemEXaiAqgGFcgykjhGp3rsHZhjAyDLSznSJCUMQ7TWNJvT21qFippOYwwZBum4GCGI4xijHITnkOqMJElJ05Q4isiUolwJKFeruL5ni72Us00/6FTjZBnk4ki5LlGvTxSFNr8gBP1ejygMqU9N5xw1YnoKgTQZMq8nkhKyzIIx05xG64wwDAc54uxWA8Dk1WRZlpGkCb1+n34YMT+/E6VUbrkwsGRsqjAHwEAUJwhfcOG1N5Am4+Bdd3Pq5RcxccR9j/wM1ckplJIIYZW08qzXazJrHYXdDiKPDRUEcnyfKIpora0RRRFhGBEnMW+eeBmybFuxcNEie6UydpRi1845+v0+/V7fGgBabytrv+kADApOc9mfxAm9bo9Wa4uFPQuUy2V63e621W9ByJCOS6o1cRLT77R58dmnUVlKe32Ny6dOINOIiWaT5vwuEBKRlyk6fgmd2c5DlaR0NjaIej38oIJ0HTBs64jpbm0RJymnX32Ft15/ZdhFOfIdRK6UM1OYzIagVGZhYTetVotet0sSWwCKMsZxOGNjzYhl2sr/brfLyuoqc3Nz7NgxkxMjX/0GMmw4WChFkmqiKGHx7Ju0Nlu02x1eO/4snW6Hfpxw6ocv0NnaIgr7+WXFSqo1cRSTpilhv0+n1WL90jJbq6t0tlpsrqywdukSnXabzJi8QyahOtnE8ctDn4K8xzh3ymTuIGIMs7NN5nbMsLaySrfbJUkSa2CMsY9ifDogy2xPVpLQ6Xa4vLLKfXffxeEjhzlz+s2BVZcJu8kagDaGJE3Z3NzkzBsniXSCUYqintAYuLS0xMbaGhNTkwOvVwA6y4iThKrrkubJGEPu/An79zRNR+o+NbN79/GZiSkuL19k6fx5lpYusLq2TrvbhUQPiktdKal7gk9+/Dbqsk+0fh4ZtzH6FgYAsLZ8mtDt9lhdXWNzq82DRx/gO3/7dyRxbEEQtrtFCMHGxjqn3jjJ1voardVVHCERgwyJICMjUw5brZYtdfG8QTg4zTLiNCWzMQiiXo9MZxgMWmdkJiPLDGFkW5NSbXvFkJJGcwa/WmdmYS+bm5usrq6xsnKZ9Y11on6HmptRLbs8eO/H6HRadDbX8HWXKS9l0+ihEXqdpNFNAaDYRy1NEvq9Husb6yyeO88dd97Bnr17eOPkGwiTV6zlmah2u82rL7+IFOBKhRlYTBnGSIxSTOzaSz+M0Gtrtpzd83EcZa0lrYmiCKkkBkGUJIOi2jRNiaKIfr9PqjWptoAlSUIUJ0R5vY9yrLPmlso0ppuoeAsTta3xgGDpwhKtrRZhGOIKTcMzdPvjawAfCwCjijhJEqIoYnNjk8XF89x5x2Ee+ezDnD51On8Pwz0HckvCYBCZBqkgyyubRYZXDqjPzNHr94miiDTVRL0O5147QblapTm/Gy+o2Hqi3G9I05T1y5d487VXiKMEr1pja3MDp1SmOjmNdF17nyQhimKiOCaMY8IwAp1Q8STGqSIkrF48xZ2HdrF/vsJbZ1PSJKXkGDwFYWoX0vtVw2MVQcYYkiQljmO2tra4uLzM2bcW+exnH+bbj3+Hs2fPopBkmRmAYIxB5Ra9yTRGKkxm7fFIZ/TCkDCKkEKSJCmvPPsUp49/H9d1mNl9G/c8/HlqE5P28wYW33iNl5/9e9ob62gERjnEcUImBF6lSm1qB/XpJl45IDMQxbE1U6MYlcUY33q8M40qD969m2rgEdy1k+M/fIPV1XUk4CpBmI6HB8ZWGzpaL2PzsipP0HgcOXwIz3U5/sKLds+50bDo4HnDkhU7ZA5mxNTMLEIpm+J88TjtdhttDJ12m2BiGq9UJk4SLl1c4tgT32Fzc53USJLMEKeaBEOaGXr9iPX1dS4vX2J9bY1ur2cbulNNnKYIk1FyLJCuqzi0bwdB2WWz1ePZ46fZbHXIMLQjQ6yHCfx3Oz6Q6mi7q6zAcRyCSoUHj97P6TOnOX9haViNxtBLzozJzdUsd6asQ9Xa2CSMImoTEyRxwpmTr9PtddBIMqmYnNuFcj36YciJ48dYvnCOODPEOiPSGbE2JNqQZHYrA51BojW9sEurtc7m5ga9bg+de9IlZT3gKNZcWt1idb3DM8dO8ubiZSviMtjo24qLcQAw9sIsk5uWURTR7XZZXl7m1ddOsmt+J7/2a7/K2bcWuXhx2YaGpcRVDr7vEgQlqnkXTaNmr3q1Sq1SpVGv45arrK5v8M++/MvUAlur2QtDXjq1yFany77d83zpF36OMHyEONX0+xGdXo9Or0+73WGr06Hd6dDpduh0u/TD0IqfOKIXhpiNdXbtXuDwJz7F2tJbtLbanFlc5cTJ8/S7NktnjGErykiyYQvu+x03JBxtsowoDHGUw/r6GouLi7z08gk+98hDfPWrv8FTTz1Ds9lkbnaGmekm01NTNBo16rUKlUoZ33XxXQffteXpSkiiKGZjY5M983OU8jrNXr9H7ZnnqFUrfOzIQSpBYDfr0FleF5TlnnaaEzum1+/T7nTZ2mqztr7B6toaly+vsLq6zqc//UmOHr2fp7/7OCdfeZFer0sSRSRpQppltMKMzX62fSuAWwGAQvaPJuh932dmpsn+Awc4ePAQ+/bvRzkev/ClX+JzP/15oijCURInL7i1rUgCqQSOyl/LostSUPE8JibqSAFGKpCSykSDn//5L2Aya/trnVpPTwjIBMLkeWrlIFwPr2wIag2mmoZU5+ZqHkLxPJ9KtcpGq8WeI/dinArn3zzFucWzrHWXWW1HdKLUFnKNcSOo9wzAlcEo13Wp1xvsmN3BzvmdzO+cZ3Z2lubMDI1Gg0a9Dgh0mtJoNOh0O2y1WoMwb6YTkijO3f2ETKdonZDGMUkc5U0SGpPZJH8Ry4eh/igyckKqQZGw69qqCZWHvl3XtZUUynbhO/m8K5UqURSDkUxOTCMPeUzN7mb+9lWWL11i6eJFLl68yOXLl9na2rJ7TYxhM9l3DcDoQx3HoVKtMj3dZHbW7vlQr9cpB7a1SGvN6soK62trgyq2IAiYndnB/v17ee3VE/zJn/wZKysrxHGEToZnDtikjsaGUUfOHyjSaSMLcDilYfK5yN0KUVTRWatMKQfHdfFdj+ZMky//8j/l6NGjvPTiy1xeWaXXswq5iKrqLGNyaoqgWmF+125aWy1WV1a5dPkSa6s2RvR++sjeMQCjDyhW+9T0NPVG3W4pI2Bl5TIXzp8njMI8hGsb3owxuJ5HuVym2ZzhwIH93H//fRw5fIhmc5pjP/jBsAd4tBeY7dwuCuIWAvgKU3xQcZ2/sHPOhtiNoKWzjEOHD3Pw0CG+f+x43j98hrW1VXr9PkkcI6TtcysHAaVymVKphOf7OK7DzvldTE1Ns7XVYm1tjfbWlk0svUsg3hEARe2/4zgEQYWgUsFxHDqdNutra4RRSJK79tc6uEFKied7+arOwxZZxsnXT/LDl18e7gc0CnYRljCDCpZt9aTXnesIOOaqvzEsCJCSl15+hb/4q2/Rarc5++ZZVldX6XQ79Hpd4ii232Xk8yJvhXIdW4Lvl0r4vk8lsCGSbrdjOehd7DnxtgAM2o7y4tckiVld7Q0a1641bB/AdoImcUKPXr5CDf1+n0vLF9nY2Bh2nhQ7LBZNdqNVEfnGT+YdmB+jOdvRXXVzMuY/BBeXl/m/3/wmc3M76XQ6dLtd+v0ecWxXshjpiCnmkWlNlMeg2u32YIE5eWGy53kkQgzM1rcDwcEeTnNNjV7cwO65kG5jscHE3gHKw53FI8jzxutrq3nZohh942CTv6sJt52w13nQdiLzNkEzKdlstYjiGNf1iMI+cfEdR0ThsMH7GmDnMbA4tp32Vx5ecU0Qhv+PHexRTUhxdW5m9JCCd0Pw64FgjCGO422bY1zzflcCccXEr0mIH/HcHzWMMYRhSBzH76kV9cr3Xrkv3bXuNULrVQe4BHbnkeIGV35ofN3zw+M/3tF9r+NtXpWPfR9e6bue0zu43/XGwE9Sg03rLznAOeCGNKC92wl+kPe4kfd7u2cpNVC95yRwAoicfDuAj8aNHYXCBiLghMyP51tXjoNy3Js9vx/7oYZtTuvGmFcl9mzEk1IqPM+/2fP7sR+e5xfbpZ0E3pRCiJYx5u8B/FKAEPKm77X84ziscWNbbPP//70QoiVzA+5xoO35JVzvx+0MzltnuJ6H55UA2liaI/PF/jxwTClFObAFtR9xwfhGQctyUCnOnzwGPG+M3TIBIcSWMeaPAV0OqrjuR1ww7uG6HuWgCqCNMX8shNgCkMee+XaB0J8DzzuOS1CtfyA+wU/CKBzboFrHsVbm88CfG2M49sy3h7WhQohlY8wfAElQqeH5pZs99x+b4fklgkoNIDHG/IEQYrDRqQQY4YI/NcZ8SylFvTGJUs5HXPA+hjHGtkk1pvIyffMtLI0HBz+PcgBAC3se7nm/FFCrT3wkit7jKERPrT6BXyoDnMfStjUa+hgAUJzs9vm7vvQ9Y8zvAmGlVqdaa3wEwrscBfGrtQaVWh0gNMb87lc+9x+/B2w7f37bWZJL584Q+SnAy0BDCPlTnl8SJstIkvgD22P/wzwKGlWqdeoT00gpM2PM7wH/9eWz302vPGX7qtNUl86dYX7PgRTBsxjmpJT3en5ZYCCJo49A+BFjuPInqE9MIaU0xpg/RPBbCDrXOuL8mucJL507w/zCgRB4GpiRUt7tl8pSKkWSJy7ggw3j3spjUBOrHOoT09TqE0gptTHmD4H/AKxf73z5656ovXTuDLv23N4DngBKQoj7PL/keJ5vD8IZ2TXqJxWI0e/vl8pMTM0QVKoIIUJjzH8XQvyWEOK6xIe3OVN+6dzpghOeBC4JIe51HLdeKtsmaHsi0XA3lJ8UILbVRrketfok9YnpIo52wRjzO8B/g2uLndHxIwGAgThKsR7c08CclPI23y+pUjmw+zdn2TVbN4s6ng/3MFydARV4nk+1NkFjYppyUEFKGRtjHgP+LTaqkLwd8d8VdR741BeQUmKMaQBfFkL8JnAfoLS2TdVhv0sSR6Q6HWsv7c0exX5IjnJw89MvvHwvCkADx40xvw/8qRCilZmMHzzz+Du797udzMjJ27PALwkhvoI9G7E67BfOt5DMdUU2Wlr4YRn5NskyL2dUjoOjnNHNmjrAMWPM14E/R7AsENts/Hf0mPc6vxEg6lhOeFQI8TBwEJgGftxCqjGwBrxhjHkK+DZwHNgaPaL83Y6xCOijn360uFcd2CeEuMMYcyewIISYBZp8+ACJgVVjzCXgnBDiRJ4/fxPYAsw7kfFvN/4//0Ph/l2/hr8AAAAASUVORK5CYII="></span><div><b>Diggles United</b><small><span class="klein" id="mmversion" style="cursor:default;user-select:none" title="Version des Modmanagers" onclick="versionKlick()">v@@MM_VERSION@@</span></small></div></div>
<button id="updhinweis" class="updhinweis" style="display:none" onclick="updHinweisKlick()" title="Neue Version von Diggles United – Klick zeigt, was neu ist"></button>
<div class="ansichtplatz"><span class="ansicht" id="ansichtwahl" style="display:none" title="Einfach = Mods nach Gruppen, nur Ein/Aus-Schalter, Reihenfolge fest aus dem Basis-Pack. Entwickler = alle Mods einzeln, Reihenfolge, Packs, Testhilfen."><button id="ans_einfach" onclick="ansicht('einfach')">Einfach</button><button id="ans_entw" onclick="ansicht('entwickler')">Entwickler</button></span></div>
<button class="reiter" data-p="start" onclick="reiterZeigen('start')"><svg class="sym" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="8.5" r="3.2"/><path d="M3 19.5c.6-3.4 3-5.3 6-5.3s5.4 1.9 6 5.3"/><circle cx="17" cy="9.5" r="2.4"/><path d="M16.5 14.3c2.4.2 4 1.8 4.5 4.6"/></svg><span>Mehrspieler</span><span class="zahl" id="n_mp" style="display:none"></span></button>
<button class="reiter" data-p="mods" onclick="reiterZeigen('mods')"><svg class="sym" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 8h3.5a2 2 0 1 1 4 0H16v3.5a2 2 0 1 1 0 4V19H12.5a2 2 0 1 0-4 0H5v-3.5a2 2 0 1 0 0-4z"/></svg><span>Mods</span><span class="zahl" id="n_mods" style="display:none"></span></button>
<button class="reiter nur-entwickler" data-p="eigene" onclick="reiterZeigen('eigene')" title="Eigene Mods – Mods, die du selbst mitbringst, prüfen und auf eigenes Risiko zusätzlich einbauen (nur im Entwicklermodus)"><svg class="sym" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 8h3.5a2 2 0 1 1 4 0H16v3.5a2 2 0 1 1 0 4V19H12.5a2 2 0 1 0-4 0H5v-3.5a2 2 0 1 0 0-4z"/><path d="M18 3v4M16 5h4"/></svg><span>Eigene Mods</span><span class="zahl" id="n_eigene" style="display:none"></span></button>
<button class="reiter" data-p="parteien" onclick="reiterZeigen('parteien')"><svg class="sym" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 21V4"/><path d="M5 4.5h11l-2 3.5 2 3.5H5"/></svg><span>Parteien</span></button>
<button class="reiter" title="Eigene Mehrspieler-Karten aus Bausteinen zusammenstellen (öffnet sich in einem neuen Tab)" onclick="api('/api/karteneditor',{}).then(r=>{if(r.ok){if(r.hinweis){alert(txt(r.hinweis));return}window.open(r.url+(SPR?'?l='+SPR:''),'_blank')}})"><svg class="sym" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3.5 6.5l5.5-2 6 2 5.5-2v13l-5.5 2-6-2-5.5 2z"/><path d="M9 4.5v13M15 6.5v13"/></svg><span>Karteneditor</span><span class="extern">↗</span></button>
<button class="reiter" data-p="einst" onclick="reiterZeigen('einst')"><svg class="sym" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M12 2.8l1.5 2.4 2.7-.9.5 2.8 2.8.5-.9 2.7 2.4 1.5-2.4 1.5.9 2.7-2.8.5-.5 2.8-2.7-.9-1.5 2.4-1.5-2.4-2.7.9-.5-2.8-2.8-.5.9-2.7L2.8 12l2.4-1.5-.9-2.7 2.8-.5.5-2.8 2.7.9z"/></svg><span>Einstellungen</span></button>
<button class="reiter" data-p="bericht" onclick="reiterZeigen('bericht')"><svg class="sym" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="7.5" y="8" width="9" height="11.5" rx="4.5"/><path d="M12 8v11.5M9.5 5.5l1.2 2.3M14.5 5.5l-1.2 2.3M3.5 12h4M16.5 12h4M4 17.5l3.6-1.5M20 17.5l-3.6-1.5M4.5 7.5l3.3 2M19.5 7.5l-3.3 2"/></svg><span>Fehlerbericht</span></button>
<button class="reiter discord" onclick="discordOeffnen()" title="Diggles-Community auf Discord (öffnet sich im Browser)"><svg class="sym" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M20.317 4.3698a19.7913 19.7913 0 00-4.8851-1.5152.0741.0741 0 00-.0785.0371c-.211.3753-.4447.8648-.6083 1.2495-1.8447-.2762-3.68-.2762-5.4868 0-.1636-.3933-.4058-.8742-.6177-1.2495a.077.077 0 00-.0785-.037 19.7363 19.7363 0 00-4.8852 1.515.0699.0699 0 00-.0321.0277C.5334 9.0458-.319 13.5799.0992 18.0578a.0824.0824 0 00.0312.0561c2.0528 1.5076 4.0413 2.4228 5.9929 3.0294a.0777.0777 0 00.0842-.0276c.4616-.6304.8731-1.2952 1.226-1.9942a.076.076 0 00-.0416-.1057c-.6528-.2476-1.2743-.5495-1.8722-.8923a.077.077 0 01-.0076-.1277c.1258-.0943.2517-.1923.3718-.2914a.0743.0743 0 01.0776-.0105c3.9278 1.7933 8.18 1.7933 12.0614 0a.0739.0739 0 01.0785.0095c.1202.099.246.1981.3728.2924a.077.077 0 01-.0066.1276 12.2986 12.2986 0 01-1.873.8914.0766.0766 0 00-.0407.1067c.3604.698.7719 1.3628 1.225 1.9932a.076.076 0 00.0842.0286c1.961-.6067 3.9495-1.5219 6.0023-3.0294a.077.077 0 00.0313-.0552c.5004-5.177-.8382-9.6739-3.5485-13.6604a.061.061 0 00-.0312-.0286zM8.02 15.3312c-1.1825 0-2.1569-1.0857-2.1569-2.419 0-1.3332.9555-2.4189 2.157-2.4189 1.2108 0 2.1757 1.0952 2.1568 2.419 0 1.3332-.9555 2.4189-2.1569 2.4189zm7.9748 0c-1.1825 0-2.1569-1.0857-2.1569-2.419 0-1.3332.9554-2.4189 2.1569-2.4189 1.2108 0 2.1757 1.0952 2.1568 2.419 0 1.3332-.946 2.4189-2.1568 2.4189Z"/></svg><span>Discord</span><span style="margin-left:auto;font-size:11px;opacity:.7">↗</span></button>
<span class="nleer"></span>
<div class="nstatus"><div><span class="punkt" id="st_punkt"></span><span id="st_spielkurz">lädt …</span><span class="versteckt"><span class="klein" id="spiel"></span></span></div><div class="klein einzeilig">Aktiv: <span id="aktiv">lädt …</span></div><button class="klein" style="margin-top:6px;padding:3px 10px" title="Der Modmanager läuft im Hintergrund weiter, auch wenn der Browser-Tab geschlossen ist. Hier beendest du ihn (und den Karteneditor). Neu starten: „Diggles-United starten“ doppelklicken." onclick="mmBeenden()">Modmanager beenden</button></div></nav>
<div class="inhalt">
<div id="einbauwarn" style="display:none;margin:10px 16px 0;padding:10px 14px;border:1px solid var(--akzent,#d9a441);border-radius:8px;background:#3a3220"></div>
<div id="hostpack" style="display:none;margin:10px 16px 0;padding:10px 14px;border:1px solid var(--akzent,#d9a441);border-radius:8px;background:#20303a"></div>
<div id="hostkarte" style="display:none;margin:10px 16px 0;padding:10px 14px;border:1px solid var(--akzent,#d9a441);border-radius:8px;background:#20303a"></div>
<div id="absturz" style="display:none;margin:10px 16px 0;padding:10px 14px;border:1px solid var(--schlecht,#d9655b);border-radius:8px;background:#3a2020"></div>
<section class="panel" data-p="start"><div class="titel"><div><h1>Mehrspieler</h1></div><button class="anlknopf" style="margin-left:auto" onclick="anleitungZeigen()" title="Schritt für Schritt: im Heimnetz, übers Internet mit Tailscale, andere VPN-Programme, Router-Weiterleitung">Anleitung</button></div>
<div class="held startleiste"><div class="heldknoepfe"><div class="reihe startreihe"><button id="spielstart" class="haupt" title="Wiggles starten (Steam-Fassung über Steam, sonst Diggles.exe direkt)" onclick="spielStarten()">Spiel starten</button><span id="spielstand_hinweis" class="klein"></span></div></div><div class="standzeile"><span class="klein">Stand</span> <b id="st_pack">lädt …</b> <span class="summe" id="st_summe" style="display:none"></span><span class="pill" id="st_mods" style="display:none"></span><div class="klein">Mods ändern: Reiter „Mods“</div></div></div>
<div class="raster r2"><div class="spalte">
<div class="karte"><h2>Offene Spiele</h2>
<p class="klein">Lobbys und laufende Partien im Heimnetz und deiner Freunde, alle 10 s neu. Beitreten im Spiel (Spieleliste → „Join“).</p>
<div class="os-schalterreihe"><button class="os-schalter" id="oslobby" role="switch" aria-checked="true" onclick="osUmschalten('l')" title="Offene Lobbys zeigen/ausblenden">Offene Lobbys <span class="zahl" id="osn_l">0</span></button><button class="os-schalter" id="oslauf" role="switch" aria-checked="true" onclick="osUmschalten('r')" title="Laufende Spiele zeigen/ausblenden">Laufende Spiele <span class="zahl" id="osn_r">0</span></button></div>
<div id="osliste" class="klein">…</div></div>
</div><div class="spalte">
<div class="karte" id="frkarte"><div class="fl-kopf"><h2>Freunde</h2><span class="fl-zahl" id="fr_zahl"></span><button class="haupt" style="margin-left:auto" id="fr_neu_knopf" onclick="frFormular()">＋ Freund hinzufügen</button></div>
<div id="fr_form" class="flform" style="display:none"><b>Freund hinzufügen</b><div style="display:flex;gap:8px"><input id="fr_adr" placeholder="Adresse, z. B. 100.x.y.z oder 192.168.…" style="flex:1;min-width:10em" onkeydown="if(event.key=='Enter')freundDazu()"><button class="haupt" onclick="freundDazu()">Hinzufügen</button></div><input id="fr_name" type="hidden">
<div class="klein">Den Namen musst du nicht eintragen: Sobald dein Freund Wiggles gestartet hat, erscheint sein Spielername von selbst. Einen eigenen Spitznamen kannst du später über ⋯ vergeben.</div>
<div class="klein"><b>Oder übernehmen:</b> <button class="klein" onclick="tsGeraete()" title="Liest die Geräte aus deinem Tailscale (Programm muss installiert und angemeldet sein)">Tailscale-Geräte</button></div><div id="tsliste" class="klein"></div></div>
<div id="freunde"></div>
<div id="fr_gefunden"></div>
<div id="vbstand" class="klein"></div><div id="btstand" class="klein"></div>
<div class="flfuss"><div style="flex:1;min-width:0"><div style="display:flex;align-items:center;gap:8px"><b>Deine Adressen für Freunde</b><button class="klein" style="padding:2px 9px" onclick="netzLaden()" title="Adressen neu ermitteln">↻</button></div><div id="eigeneadr" style="margin-top:2px;line-height:1.6">…</div></div>
<div style="display:flex;flex-direction:column;gap:6px;align-self:flex-start"><button class="klein" onclick="adrKopieren(this)" title="Deine Internet-Adresse (sonst Heimnetz-Adresse) kopieren – zum Weitergeben an Freunde">Kopieren</button><button class="klein" onclick="verbindungPruefen()" title="Versucht jede Adresse der Liste auf Port 12345 zu erreichen und sagt in Klartext, woran es hakt">Verbindung prüfen</button></div></div>
<textarea id="hosts" style="display:none"></textarea></div>
<!-- 06.12. (Nutzer): veraltete Koop-Karte ausgeblendet - Koop schaltet der Knopf "Koop-Kampagne" im Spiel; Weltwechsel und Zwischensequenzen laufen laengst zu zweit -->
<div class="karte" style="display:none"><h2>Kampagne zu zweit (Test, Stufe 1)</h2>
<!-- 18.11. (Nutzer): Haken ausgeblendet - Koop schaltet jetzt der Knopf "Koop-Kampagne" im Spielmenue Neues Spiel (Huelle ab nacht79c) -->
<div class="reihe" style="display:none" title="Beim Host UND beim Mitspieler einschalten (Hülle ab nacht50, Mod mp_koop im Pack). Danach: Host hostet, Mitspieler tritt bei (bekommt Platz 5), Partie starten, Host lädt im Spielmenü einen Kampagnen-Spielstand – der Mitspieler lädt mit und bekommt neben dem Startlager eigene Zwerge."><label><input type="checkbox" id="koop" onchange="koopSetzen(this.checked)"> Kampagne zu zweit (Koop)</label></div>
<p class="klein">Nur für Koop-Partien einschalten, sonst aus lassen. Ablauf: Kampagne einmal allein starten und nach der Startsequenz speichern; dann im Mehrspieler hosten (Mitspieler tritt bei), Partie starten und diesen Spielstand laden. Noch ohne Weltwechsel (bleibt im Urwald), Zwischensequenzen sieht nur der Host.</p></div>
</div></div>
<div class="karte" id="pkarten_karte"><div class="reihe" style="align-items:center"><h2 style="margin:0">Letzte Partien</h2><span class="klein">die letzten 3, aktualisiert sich selbst</span><button style="margin-left:auto" onclick="partienAuf()" title="Alle gespeicherten Partien (bis zu 10) mit allen Werten">Ältere Partien</button></div><div id="pkarten" class="pkarten klein">…</div></div>
<div id="anleitung" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,.65);z-index:80;align-items:center;justify-content:center" onclick="if(event.target===this)this.style.display='none'">
<div class="karte" style="max-width:640px;max-height:86vh;overflow:auto;margin:16px"><div style="display:flex;align-items:center"><h2 style="margin:0">Mehrspieler – Anleitung</h2><button style="margin-left:auto" onclick="$('anleitung').style.display='none'">Schließen</button></div>
<ol class="anl">
<li><b>Gleicher Stand:</b> Alle brauchen dieselben Mods. Der Host wählt sie, die anderen übernehmen sie in „Offene Spiele“ mit „Übernehmen und anwenden“ (Wiggles vorher beenden).</li>
<li><b>Im Heimnetz</b> (gleicher Router): Der Host klickt im Spiel „Mehrspieler“ → „Freies Spiel“ (oder „Koop-Kampagne“). Die anderen öffnen „Mehrspieler“ – der Host erscheint in der Liste von selbst („Join …“). Wenn nicht: seine Heimnetz-Adresse (192.168.…) bei „Freunde“ eintragen.</li>
<li><b>Übers Internet mit Tailscale</b> (kostenlos, empfohlen): Beide installieren das Tailscale-Programm (tailscale.com/download) und melden sich darin an – nur auf der Webseite anmelden reicht nicht. Der Host gibt seinen PC frei („Share“ in Tailscale), der Mitspieler nimmt die Einladung an. Dann die Tailscale-Adresse des Hosts (100.…) bei „Freunde“ eintragen – oder „Tailscale-Geräte übernehmen“.</li><li><b>Tailscale: verschiedene Konten</b> – Melden sich beide mit verschiedenen Konten an (z. B. einer über Google, einer über GitHub), sind das zwei getrennte Tailscale-Netze. Darum braucht es das „Share“. Beim Gast steht danach „Shared in“ unter dem PC des Hosts: Das ist nur ein Hinweis, kein Fehler. Der Host sieht den Gast erst nach dem ersten Kontakt in seiner Liste.</li>
<li><b>Andere VPN-Programme</b> wie Radmin VPN oder Hamachi: Einer legt im VPN-Programm ein Netz an (Name und Passwort), die anderen treten ihm bei. Anders als bei Tailscale findet die Spieleliste den Host dort meist von selbst; sonst seine Adresse aus dem VPN-Programm (26.… bei Radmin, 25.… bei Hamachi) bei „Freunde“ eintragen. Fragt Windows beim ersten Spiel nach der Firewall: „Zugriff zulassen“ – stuft Windows das VPN-Netz als „öffentlich“ ein, auch dort anhaken. Radmin VPN gibt es nur für Windows (Linux/Steam Deck: Tailscale).</li>
<li><b>Ohne VPN (Router):</b> Der Host leitet im Router <b>TCP 12345</b> und <b>UDP 12346</b> an seinen PC weiter; die anderen tragen seine öffentliche Adresse ein.</li>
<li><b>Beitreten:</b> Im Spiel Mehrspieler → Spieleliste → Host wählen → „Join“, dann „Bereit“. Der Host drückt „Bereit“ und „Start“.</li>
<li><b>Steam „Remote Play“</b> ist kein Mehrspieler: Läuft Diggles mit demselben Steam-Konto schon auf einem anderen PC, braucht jeder Mitspieler ein eigenes Konto.</li>
<li><b>Klappt es nicht?</b> „Verbindung prüfen“ bei „Freunde“ sagt, woran es hakt (Firewall, falsche Adresse, Host nicht im Spiel).</li></ol></div></div>
</section>
<section class="panel" data-p="mods"><div class="titel"><div><h1>Mods</h1></div></div>
<div class="raster rmods"><div><section class="karte nur-einfach" id="einfachbox"><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><h2 style="margin:0">Mods</h2><span style="margin-left:auto"></span><button class="klein" style="padding:3px 10px" onclick="alleKat(true)" title="Alle Gruppen ausklappen">Alle Gruppen auf</button><button class="klein" style="padding:3px 10px" onclick="alleKat(false)" title="Alle Gruppen einklappen">Alle Gruppen zu</button></div><div id="einfach"></div></section>
<section class="karte nur-entwickler"><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><h2 style="margin:0">Mods</h2><span class="klein" style="margin-left:auto">Klick auf einen Mod-Namen zeigt die Beschreibung</span><button class="klein" style="padding:3px 10px" onclick="alleKat(true)" title="Alle Gruppen ausklappen">Alle Gruppen auf</button><button class="klein" style="padding:3px 10px" onclick="alleKat(false)" title="Alle Gruppen einklappen">Alle Gruppen zu</button></div><div id="liste"></div></section></div><div id="mods_rechts"><div class="karte" id="einbaukarte"><h2><span class="nur-entwickler">Auswahl &amp; Reihenfolge</span><span class="nur-einfach">Einbauen</span></h2><ol id="auswahl" class="nur-entwickler"></ol>
<div class="nur-einfach" id="ebkopf"></div>
<div class="nur-einfach klein" id="einfachaktiv"></div>
<h3 class="nur-einfach eschritt">1 Auswahl</h3>
<div class="reihe nur-einfach"><button title="Mods, Mod-Werte und Parteien wie im Release: alle Schalter an außer Freizeit-Symbole, Werte und Parteien auf die Standardwerte. Spielername, Freunde-Liste, Sprache, Autosave und Spielstände bleiben. Danach „Anwenden“." onclick="releaseZustand()">Release-Zustand</button><button title="Pack-Code des Hosts einfügen – erst „Prüfen“, dann „Übernehmen“, danach „Anwenden“" onclick="pcEinOeffnen()">Pack-Code vom Host einfügen</button></div>
<div id="pcein_platz"></div>
<div class="reihe nur-entwickler"><select id="packs" onchange="packSel=(S.packs[this.value]||{}).name"></select><button title="Gespeicherten Pack in die Auswahl übernehmen (noch nicht einbauen)" onclick="packLaden()">Pack laden</button></div>
<div class="reihe nur-entwickler"><input id="packname" placeholder="Pack-Name" style="flex:1"><span id="ungespeichert" class="klein fehler" style="display:none" title="Die Auswahl weicht vom angewendeten Pack ab. „Anwenden“ übernimmt sie, F5 (Seite neu laden) verwirft sie."> ungespeicherte Änderung – F5 verwirft</span><button title="Aktuelle Auswahl und Reihenfolge unter diesem Namen als Pack speichern" onclick="packSpeichern()">Speichern</button></div>
<h3 class="nur-einfach eschritt">2 Einbauen</h3>
<div class="fremdwarn"></div>
<div class="reihe"><button class="haupt" title="Gewählte Mods ins Spiel einbauen (Spiel vorher beenden). Stellt zuerst die Original-Dateien her." onclick="anwenden()">Anwenden</button><button title="Prüfsumme der Auswahl berechnen und zeigen, was schon eingebaut ist (ändert nichts)" onclick="pruefen()">Prüfen</button><button class="nur-entwickler" title="Mods, Mod-Werte und Parteien wie im Release: Basis-Pack der Einfach-Ansicht, alle Schalter an außer Freizeit-Symbole, Werte und Parteien auf die Standardwerte. Spielername, Freunde-Liste, Sprache, Autosave und Spielstände bleiben. Danach „Anwenden“." onclick="releaseZustand()">Release-Zustand</button><button class="nur-entwickler" title="Entfernt alle Mods und die Hülle aus dem Spielordner (Original-Dateien zurück, hinzugefügte Dateien gelöscht). Schalter- und Protokolldateien (diggles_re_…) wandern in eine Sicherung neben dem Modmanager. Spielstände, Parteien und Einstellungen bleiben. Spiel vorher beenden." onclick="originalZustand()">Originalzustand</button></div>
<div id="anwfrage" class="reihe" style="display:none;align-items:center;padding:8px;border:1px solid var(--akzent);border-radius:6px"><span style="flex-basis:100%">Gewählte Mods jetzt einbauen? Wiggles muss dafür beendet sein.</span><button id="anwfrage_ja" class="haupt" onclick="anwendenJa()">Ja, einbauen</button><button onclick="anwendenNein()">Abbrechen</button></div>
<p class="klein nur-entwickler">Anwenden stellt zuerst die Original-Dateien her und baut dann alle gewählten Mods ein. Passt etwas nicht, wird nichts geändert. Alle Mitspieler brauchen dieselbe Prüfsumme.<br>Ein Pack speichert nur Auswahl und Reihenfolge der Mods. Mod-Einstellungen (z. B. Monsterwerte) und Parteien gelten für alle Packs; Parteien wirken ohne Anwenden.</p>
<p class="klein nur-einfach" style="margin-top:0">Wiggles muss beendet sein. Alle Mitspieler brauchen dieselbe Prüfsumme.</p>
<h3 class="nur-einfach eschritt">Weitergeben</h3>
<div class="reihe" style="margin-top:12px"><button title="Die aktuelle Auswahl samt Reihenfolge und den Einstellungen der Mods als Text kopieren – zum Weitergeben an Mitspieler (z. B. per Chat). Enthält keine Spieldateien; der Mitspieler braucht dieselben Mods im Modmanager." onclick="packCode()">Pack-Code kopieren</button>
<button class="nur-entwickler" title="Feld zum Einfügen eines Pack-Codes öffnen: erst „Prüfen“ zeigt, was er enthält und welche Einstellungen sich ändern, „Übernehmen“ setzt Auswahl und Einstellungen und speichert ihn als Pack. Danach „Anwenden“." onclick="pcEinOeffnen()">Pack-Code einfügen</button>
<label class="klein" title="Auch die Einstellungen mit in den Code nehmen bzw. aus dem Code übernehmen: Parteien (Startbedingungen und KI je Lobby-Platz), Kampagne zu zweit, Autosave, Startabstand, volle Sicht und Turbo – praktisch beim PC-Wechsel. Nicht dabei: Internet-Adressen (gehören zum jeweiligen PC)."><input type="checkbox" id="pcpart"> mit Einstellungen</label></div>
<textarea id="pctext" class="klein" style="display:none;width:100%;height:90px;background:#2a2e36;color:var(--text);border:1px solid var(--rand);border-radius:6px" readonly></textarea>
<div id="pcinfo_platz"></div><div id="pcein" style="display:none;margin-top:8px"><textarea id="pceinfeld" class="klein" placeholder="Pack-Code hier einfügen (Strg+V) – beginnt mit DRE1:" style="width:100%;height:90px;background:#2a2e36;color:var(--text);border:1px solid var(--rand);border-radius:6px"></textarea>
<div class="reihe"><button title="Zeigt, welcher Pack im Code steckt und welche Mod-Einstellungen sich ändern würden (ändert nichts)" onclick="packCodePruefen()">Prüfen</button><button class="haupt" title="Auswahl, Reihenfolge und Einstellungen aus dem Code übernehmen und als Pack speichern (danach „Anwenden“)" onclick="packCodeEin()">Übernehmen</button><button onclick="$('pcein').style.display='none'">Schließen</button></div>
<div id="pcinfo" class="klein"></div></div>
<h3 class="nur-einfach eschritt">Zurücksetzen</h3>
<div class="reihe nur-einfach"><button title="Entfernt alle Mods und die Hülle aus dem Spielordner (Original-Dateien zurück, hinzugefügte Dateien gelöscht). Schalter- und Protokolldateien (diggles_re_…) wandern in eine Sicherung neben dem Modmanager. Spielstände, Parteien und Einstellungen bleiben. Spiel vorher beenden." onclick="originalZustand()">Originalzustand</button></div></div>
<div class="karte" id="zustandkarte" style="margin-top:16px"><h2>Meine Zustände</h2>
<p class="klein" style="margin-top:0">Speichert die aktuelle Mod-Auswahl mit den Mod-Einstellungen (und auf Wunsch die Parteien) unter einem eigenen Namen – zum späteren Zurückholen.</p>
<div class="reihe"><input id="zsname" maxlength="80" placeholder="Name des Zustands" style="flex:1" onkeydown="if(event.key=='Enter')zustandSpeichern()"><button title="Aktuelle Auswahl, Reihenfolge und Mod-Einstellungen unter diesem Namen speichern (gleicher Name: Rückfrage, dann überschreiben)" onclick="zustandSpeichern()">Speichern</button></div>
<label class="klein" title="Auch die Parteien (Startbedingungen und KI je Lobby-Platz) und die Spiel-Schalter dieses PCs (Kampagne zu zweit, Autosave, Startabstand, volle Sicht, Turbo …) mitspeichern – beim Laden werden sie wieder gesetzt."><input type="checkbox" id="zspart" checked> mit Parteien</label>
<div id="zsfrage" class="reihe" style="display:none;align-items:center;padding:8px;margin-top:8px;border:1px solid var(--akzent);border-radius:6px"></div>
<div id="zsliste" class="zsliste"></div></div>
<div class="karte" style="margin-top:16px"><h2>Ergebnis</h2><div id="erg" class="klein">–</div></div></div></div></section>
<section class="panel" data-p="parteien"><div class="titel"><div><h1>Parteien</h1></div></div>
<div class="karte" id="parteienbox"><h2>Parteien (gilt beim Host) – Startbedingungen und KI je Lobby-Platz</h2>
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
<b>Erfahrung</b> (Knopf je Platz): einzelne Fertigkeiten und Gehirngröße als Zahl, Waffenpakete heben die nötige Mindest-Erfahrung automatisch an.</p></div></section>
<section class="panel" data-p="eigene"><div class="titel"><div><h1>Eigene Mods</h1></div></div>
<div class="raster r2"><div>
<div class="karte"><h2>Eigene Mods – auf eigenes Risiko</h2>
<p class="klein">Hier kannst du Mods, die du selbst mitbringst (z. B. im DigglesModManager-Format mit <code>config.json</code> + <code>Data/</code>), zusätzlich zu Diggles United einbauen. Sie kommen <b>obendrauf</b>, nach allen Diggles-United-Mods, und landen nie in einem Pack. Der Modmanager prüft jeden Mod gegen deinen aktuellen Stand:
<span class="ampel gruen"></span> verträgt sich, <span class="ampel gelb"></span> baut ein, berührt aber dieselben Dateien, <span class="ampel rot"></span> passt nicht oder kann etwas kaputtmachen (nur mit Bestätigung).</p>
<p class="klein fehler">Achtung: Eigene Mods sind nicht von uns getestet. Sie können Abstürze, Fehler im Spielstand oder Unterschiede im Mehrspieler verursachen. Fehlerberichte vermerken, welche eigenen Mods aktiv waren. Im Mehrspieler brauchen alle dieselben eigenen Mods (die Prüfsumme weicht sonst ab) – gib sie mit „Exportieren“ weiter.</p>
<div class="reihe"><label title="Aus = kein eigener Mod wird eingebaut (beim nächsten „Anwenden“), egal was unten eingeschaltet ist"><input type="checkbox" id="eig_an" onchange="eigeneHaupt(this.checked)"> <b>Eigene Mods einbauen</b></label></div>
<div class="reihe"><button onclick="$('eig_datei').click()" title="Einen Mod als ZIP-Datei hinzufügen (DigglesModManager-Format oder Diggles-RE mod.json)">ZIP hinzufügen …</button>
<input type="file" id="eig_datei" accept=".zip" style="display:none" onchange="eigeneZip(this.files[0]);this.value=''">
<button onclick="eigeneEinlesen()" title="Ordner oder ZIPs aus meine_mods/_neu übernehmen (ausgepackte Mod-Ordner einfach dort hineinlegen)">Ordner einlesen</button>
<button class="klein" onclick="api('/api/eigene_ordner',{}).then(r=>{if(!r.ok)toast(esc(r.fehler||'?'),1)})" title="Ordner meine_mods/_neu im Dateimanager öffnen">Ordner öffnen</button>
<button class="klein" style="margin-left:auto" onclick="eigenePruefen()" title="Alle eigenen Mods neu gegen die aktuelle Auswahl prüfen">Neu prüfen</button></div>
<div id="eig_liste"></div>
<div class="reihe"><button class="klein" onclick="eigeneExport()" title="Alle eingeschalteten eigenen Mods als ZIP speichern – für Mitspieler zum Hinzufügen">Eingeschaltete exportieren</button><span class="klein" id="eig_info"></span></div>
</div></div>
<div><div class="karte"><h2>So funktioniert die Prüfung</h2><ul class="klein" style="padding-left:18px;margin:0">
<li><b>Rot</b>: Der Mod passt nach unseren Mods nicht mehr (sein Suchtext fehlt), er ersetzt eine Datei komplett, die wir ändern, er tauscht Programmdateien (DLL/EXE) oder er legt neue Ereignisse (<code>def_event</code>, die Engine kennt nur ~125) bzw. Attribute (<code>def_attrib</code>, verschiebt Werte in Spielständen) an.</li>
<li><b>Gelb</b>: Er baut ein, ändert aber Dateien, die auch Diggles United ändert, oder Mehrspieler-Skripte. Meist geht das gut, Fehler sind aber möglich.</li>
<li><b>Grün</b>: Er berührt nur Dateien, die Diggles United nicht ändert.</li>
<li>Bei jedem „Anwenden“ wird neu geprüft. Ist ein Mod nach einem Update von Diggles United rot, baut „Anwenden“ ihn nicht mehr ein, bis du erneut bestätigst.</li>
<li>Eigene Mods werden <b>nie</b> automatisch an Mitspieler übertragen – nur Code, den jeder selbst hinzufügt, läuft auf seinem PC.</li></ul></div></div>
</div></section>
<section class="panel" data-p="einst"><div class="titel"><div><h1>Einstellungen</h1></div></div>
<div class="raster r2"><div class="spalte">
<div class="karte"><h2>Sprache</h2><div class="reihe"><select id="sprwahl" title="Sprache / Language / Język" onchange="spracheSetzen(this.value)"><option value="de">Deutsch</option><option value="en">English</option><option value="pl">Polski (niesprawdzone)</option></select></div></div>
<div class="karte"><h2>Spielordner</h2><p class="klein" id="st_ordner">lädt …</p><div class="reihe"><button class="klein" onclick="ordnerWahl()" title="Anderen Diggles-Ordner verwenden (z. B. zweite Installation). Jeder Spielordner hat seinen eigenen eingebauten Stand, seine Freunde-Liste und Schalter.">Ändern …</button></div><div id="ordnerwahl" class="klein" style="display:none"></div></div>
<div class="karte"><h2>Diggles United</h2><div class="reihe"><button class="klein" id="updknopf"  title="Fragt bei GitHub nach einer neuen Version von Diggles United (schickt nichts von dir)" onclick="updatePruefen()">Nach Update suchen</button><button class="klein" title="Legt eine Verknüpfung „Diggles United“ mit Symbol auf dem Desktop und im Startmenü an – von dort lässt sie sich auch an die Taskleiste heften" onclick="verknuepfung()">Diggles-United Verknüpfung anlegen</button><button class="klein" title="Legt eine Verknüpfung „Diggles United - Spiel“ auf dem Desktop und im Startmenü an: Sie startet Wiggles direkt mit allen eingebauten Mods – der Modmanager muss dafür nicht laufen" onclick="verknuepfung('vkerg',1)">Spiel-Verknüpfung anlegen</button></div><div id="upderg" class="klein" style="margin-top:6px"></div><div id="vkerg" class="klein" style="margin-top:6px"></div></div>
<div class="karte"><h2>Speicherstände</h2>
<p class="klein" id="spinfo">…</p>
<div class="reihe"><button title="Ordner mit den Spielständen (data/Gamesave) im Dateimanager öffnen – zum Kopieren, Weitergeben, Löschen oder Zurückholen aus dem Archiv" onclick="ordner('spielstaende')">Speicherstände verwalten</button>
<button title="Verschiebt die Spielstände (mit ihren Begleitdateien; mit Haken alle außer den 20 neuesten) in einen neuen Ordner Gamesave-Archiv/&lt;Datum_Uhrzeit&gt; im Spielordner (außerhalb von data/Gamesave, sonst zeigt das Spiel sie weiter an). Im Spiel ist die Lade-Liste danach übersichtlich; gelöscht wird nichts. Zurückholen: im Archiv die gewünschten Dateien zurück nach data/Gamesave schieben." onclick="speicherArchiv()">Speicherstände archivieren</button>
<button title="Ordner Gamesave-Archiv im Spielordner öffnen – dort liegen die archivierten Spielstände, je Archivierung ein Ordner mit Datum und Uhrzeit" onclick="ordner('archiv')">Archiv öffnen</button>
<label class="klein" title="Die 20 neuesten Spielstände bleiben im Spiel, nur die älteren kommen ins Archiv"><input type="checkbox" id="spbehalten" checked> die 20 neuesten behalten</label></div>
<p class="klein"><b>Weitergeben von Mehrspieler-Spielständen:</b> Zu jedem Spielstand gehört eine Begleitdatei mit demselben Namen und der Endung .mp (z. B. save_Koop.sav und save_Koop.sav.mp) direkt daneben. Darin steht, wer auf welchem Platz saß. Immer beide Dateien zusammen verschicken – sonst bekommt beim Laden eventuell jeder die Zwerge des anderen. Eine dritte Datei .sav.stat (Partie-Statistik) darf mit.</p></div>
</div><div class="spalte">
<div class="karte"><h2>Mehrspieler-Einstellungen</h2><div class="reihe" title="Nur der Host im Netzspiel: speichert alle N Minuten als „MP-Autosave“ (Laden im Spielmenü, Mitspieler laden mit)"><label for="auto">Autosave (Host)</label>
<select id="auto" onchange="autosave(this.value)"><option value="0">aus</option></select></div>
<div class="reihe" title="Counter Wiggles, Geiselmodus (Mod cw_rundenzeit): Sind nach dieser Spielzeit nicht alle Geiseln gerettet, gewinnen die Terrors. Gilt beim Host."><label for="cwzeit">Rundenzeit Geiselmodus</label><select id="cwzeit" onchange="cwZeit(this.value)"><option value="0">aus</option></select></div>
<div class="reihe" title="Dein Name in der Mehrspieler-Lobby (statt „Spieler“). Buchstaben, Ziffern, Leerzeichen, . _ - (höchstens 20 Zeichen; Umlaute werden ae/oe/ue). Wirkt beim nächsten Start von Diggles."><label for="spname">Spielername</label><input id="spname" maxlength="20" placeholder="Spieler" style="width:12em;background:#2a2e36;color:var(--text);border:1px solid var(--rand);border-radius:6px;padding:3px 6px"><button onclick="spielername()">Speichern</button><span style="margin-left:8px;opacity:.75;font-size:90%">Umlaute werden zu ae/oe/ue/ss · erlaubt: Buchstaben, Ziffern, Leerzeichen . _ - · wirkt nach Neustart von Diggles</span></div>
<div class="reihe fein" title="Nur „Map: generiert“ in der Lobby: wie weit die Startplätze auseinander liegen (beim Host eingestellt)"><label for="abst">Startabstand (Zufallskarte)</label><select id="abst" onchange="abstand(this.value)">
<option value="0.5">nah</option><option value="0.75">mittel</option><option value="1.0">weit (Original)</option></select></div>
<div class="reihe" title="Ganze Karte sichtbar (kein Nebel) – nur auf diesem PC, wirkt sofort. Im Einzelspiel frei; im Mehrspieler entscheidet der Host in der Lobby (Zeile „Volle Sicht“), die Mitspieler bekommen eine Meldung. Wer ausscheidet, sieht immer alles."><label><input type="checkbox" id="vsicht" onchange="volleSicht(this.checked)"> Volle Sicht (ganze Karte)</label></div>
<p class="klein">Im Einzelspiel frei, im Mehrspieler entscheidet der Host. Wirkt sofort, auch im laufenden Spiel.</p>
<div class="reihe fein" title="Fremde Zwerge (Host, KI) laufen beim Mitspieler flüssiger: Zwischenbilder zwischen den Netz-Positionen (Glättung v2, Plan 69). Wirkt nur beim Mitspieler (Gast), nach ~3 s, auch im laufenden Spiel – zum Vergleichen an/aus schalten. Standard an."><label><input type="checkbox" id="glatt" onchange="glaetten(this.checked)"> Bewegung fremder Zwerge glätten (nur Mitspieler)</label></div>
<div class="reihe fein" title="Kampagne: Zufallshöhlen je Zone (Hülle ab nacht80c). keine = keine Zufallshöhlen, nur Gänge und Story-Bausteine; wenig = etwa ein Drittel der neuen Bereiche bekommt eine Höhle (gemessen 31 % statt rund 75 %); Original = Höhlenanteil wie im Originalspiel (Standard). Bei allen Stufen genügt eine Grab-Markierung irgendwo im Zielblock, damit ein neuer Bereich entsteht (im Original nur genau die Blockmitte). Wirkt beim Host (bzw. allein), nach ~5 s, auch in alten Spielständen."><label><input type="checkbox" id="hoehlen" onchange="hoehlen(this.checked)" style="display:none"> Zufallshöhlen (Host):</label> <span id="hzst"></span></div>
<div class="reihe fein" title="Kampagne zu zweit/Mehrspieler: Die geplanten Grabungen (Markierungen) des Mitspielers sieht man auf diesem PC – blau oder wie die eigenen. Die eigenen Zwerge graben sie nicht. Wirkt nach ~5 s, auch im laufenden Spiel (Hülle ab nacht79f)."><label for="marken">Grab-Marken des Mitspielers</label><select id="marken" onchange="marken(this.value)"><option value="1">blau (Standard)</option><option value="2">wie eigene</option><option value="0">aus</option></select></div>
<div class="reihe fein" title="Kampagne zu zweit, nur beim Mitspieler (Gast): Spielt der Host eine Zwischensequenz, schaut dieser PC mit – Kinobalken, Kamera des Hosts, Untertitel (für die Dauer der Sequenz auch bei ausgeschalteter Untertitel-Option). Aus = nur Hinweis und Texte im Ticker wie früher. Wirkt sofort."><label><input type="checkbox" id="seqkamera" onchange="seqkamera(this.checked)"> Host-Sequenzen mitschauen (nur Mitspieler)</label></div>
<div class="reihe fein" title="Zu „Host-Sequenzen mitschauen“: Sprache (in der eigenen Spielsprache), Musikwechsel und Geräusche der Sequenz auch auf diesem PC. Wirkt sofort."><label><input type="checkbox" id="seqton" onchange="seqton(this.checked)"> … mit Sprache, Musik und Geräuschen</label></div>
<div class="reihe fein" title="Zeitraffer mit Numpad +/−: im Original ist die Kamera im Turbo fest. An = Kamera lässt sich im Turbo bewegen (nur dieser PC, wirkt nach ~2 s, Hülle ab nacht43)"><label><input type="checkbox" id="tscroll" onchange="turbo()"> Scrollen im Turbo</label>
<label for="tmax" style="margin-left:12px">Turbo bis</label><select id="tmax" onchange="turbo()" title="Höchstes Tempo für Numpad + (verdoppelt je Druck: 2, 4, 8). Original ×4. Höhere Stufen rechnen mehr je Bild – bei vielen Zwergen kann das Spiel ruckeln."><option value="4">×4 (Original)</option><option value="8">×8</option></select></div>
<div class="reihe" title="Gilt beim Host. Sofort (Standard): jeder pausiert und setzt direkt fort (P oder Pause-Taste), alle sehen „Pausiert von &lt;Name&gt;“. Abstimmung: das erste P fragt alle Spieler, pausiert wird erst, wenn alle mit P zugestimmt haben (sonst verfällt die Anfrage nach 30 s); fortsetzen kann jeder sofort."><label for="mpause">Pause im Mehrspieler</label><select id="mpause" onchange="mpRegeln()"><option value="0">Sofort</option><option value="1">Abstimmung</option></select></div>
<div class="reihe" title="Gilt beim Host. An (Standard): im Mehrspieler stellt nur der Host das Tempo (Numpad +/−). Aus: auch der Host spielt im Mehrspieler ohne Turbo."><label><input type="checkbox" id="mturbo" onchange="mpRegeln()"> Turbo im Mehrspieler erlaubt (nur der Host)</label></div>
<div class="reihe" id="minsleep_reihe" title="Windows: Die Engine wartet nach jedem Bild mindestens 2 ms. An = ohne diese Pause – unter Windows gemessen etwa 8 % mehr Bilder pro Sekunde, dafür etwas mehr Prozessorlast (ein Kern ~110 % statt ~97 %). Wirkt nach ~5 s, auch im laufenden Spiel. Aus = wie im Original."><label><input type="checkbox" id="minsleep" onchange="minsleepSchalten(this.checked)"> Mehr Bilder pro Sekunde (Windows)</label> <span class="klein" id="minsleep_info"></span></div>
<div class="reihe" id="laa_reihe" title="Windows: Wiggles ist ein 32-Bit-Spiel und bekommt ohne diesen Schalter nur 2 GB Speicher – bei langen Partien kann es dann abstürzen. An = Diggles United legt eine Kopie „Diggles_laa.exe“ mit 4 GB an (die Original-exe bleibt unverändert) und „Spiel starten“ startet die Kopie. Unter Linux (Proton) sind die 4 GB schon eingebaut."><label><input type="checkbox" id="laa" onchange="laaSchalten(this.checked)"> Großer Speicher (LAA, 4 GB)</label> <span class="klein" id="laa_info"></span></div>
<p class="klein fein">Startabstand gilt für „Map: generiert“ in der Lobby (Mod mp_karten), eingestellt beim Host.</p>
<p class="klein">Speichert beim Host alle paar Minuten als „MP-Autosave“ (der vorige Stand bleibt als „MP-Autosave-vorher“). Laden im Spielmenü – die Mitspieler laden automatisch mit.</p><div class="reihe nur-einfach"><button class="nur-einfach klein" style="padding:2px 8px;font-size:12px;margin-top:8px" onclick="document.body.classList.toggle('fein-auf');this.textContent=document.body.classList.contains('fein-auf')?'Feineinstellungen ausblenden':'Feineinstellungen zeigen'">Feineinstellungen zeigen</button></div></div>

<div class="karte nur-entwickler"><h2>Zwerg-Inspektor</h2><div class="reihe"><button class="nur-entwickler" onclick="window.open('/inspektor','_blank')" title="Werte und Inventar aller Zwerge aller Völker ansehen (Testhilfe, nur lesend)">Zwerg-Inspektor</button></div></div>
</div></div></section>
<section class="panel" data-p="bericht"><div class="titel"><div><h1>Fehlerbericht</h1></div></div>
<div class="raster r2"><div><div class="karte"><h2>Fehlerbericht</h2>
<div class="reihe" title="Welcher Spielstand in den Bericht soll – am besten direkt nach dem Fehler im Spiel speichern"><label for="bsave">Spielstand</label><select id="bsave" style="flex:1" onfocus="spielstaendeLaden()"><option value="">neuester</option></select></div>
<textarea id="bnotiz" placeholder="Was ist passiert? (Spielzeit, welcher Zwerg/Platz, was erwartet)" style="width:100%;height:60px;background:#2a2e36;color:var(--text);border:1px solid var(--rand);border-radius:6px;padding:6px"></textarea>
<div class="reihe"><button title="ZIP mit Spielstand, aktivem Pack + Prüfsumme, Parteien, Hüllen-Log (IP-Adressen, PC- und Benutzernamen werden unkenntlich gemacht) und deiner Notiz – zum Verschicken an uns" onclick="berichtPacken()">Fehlerbericht packen</button>
<button class="nur-entwickler" title="Fehlerbericht eines Mitspielers einlesen: Spielstand erscheint im Lade-Menü als „Bericht-…“; zeigt Pack, Prüfsumme und fehlende Mods" onclick="$('bdatei').click()">Fehlerbericht laden</button>
<input type="file" id="bdatei" accept=".zip" style="display:none" onchange="berichtLaden(this.files[0])">
<label class="klein nur-entwickler" title="Beim Laden auch die Parteien-Einstellungen des Berichts übernehmen (überschreibt deine)"><input type="checkbox" id="bpart"> mit Parteien</label></div>
<div id="berg" class="klein" style="margin-top:8px"></div>
<p class="klein">Bericht liegt danach im Ordner modmanager/fehlerberichte. Er enthält keine Passwörter oder Konten, aber deinen Spielstand.</p></div></div></div></section>
</div>
<script>
let S={},wahl=[];
/* A7 (Nutzer 08.12.): Oberfläche de/en/pl. Die Seite ist deutsch geschrieben; bei en/pl ersetzt uebersetzen() Texte, Tooltips und Platzhalter
   über die Tabelle modmanager/sprache/<l>.json (deutscher Text -> Übersetzung, Leerraum zusammengefasst). Nicht gefundene Texte bleiben deutsch
   (z. B. Mod-Beschreibungen in der Entwickler-Ansicht). Polnisch ist ungeprüft. */
let SPR='',TX={};
function sprNorm(t){return t.replace(/\s+/g,' ').trim()}
function spLoc(){return SPR=='pl'?'pl-PL':SPR=='en'?'en-GB':'de-DE'}
function mpTxt(k){return txt({gezielt:'gezielt getestet',mitgelaufen:'im Pack mitgelaufen',lokal:'wirkt nur lokal',problem:'fehlerhaft',ungetestet:'ungetestet'}[k]||k)}   /* 21.12. (Plan 2112N V11) */
function modWort(n){if(SPR=='pl'){const e=n%10,z=n%100;return n==1?'Mod':(e>=2&&e<=4&&!(z>=12&&z<=14))?'Mody':'Modów'}return n==1?'Mod':txt('Mods')}   /* 21.12. (Review): polnische Mehrzahl (1 Mod, 2–4 Mody, sonst Modów) */   /* 21.12. (Review): Datum/Zahlen nach DU-Sprache, nicht nach Browser-Sprache */
let TXM=null;function txt(t){if(SPR=='de'||!SPR||!t)return t;const n=sprNorm(t);let u=TX[n];
 if(!u&&TX.__muster){if(!TXM)TXM=TX.__muster.map(([r,e])=>[new RegExp(r),e]);for(const [r,e] of TXM)if(r.test(n)){u=n.replace(r,e);break}
  if(u&&u.indexOf('{')>=0)u=u.replace(/\{(\d+)\|([^|{}]*)\|([^|{}]*)\|([^|{}]*)\}/g,(m,k,a,b,c)=>{k=+k;const e=k%10,z=k%100;return k==1?a:(e>=2&&e<=4&&!(z>=12&&z<=14))?b:c})}   /* 21.12. (Plan 2112N V5): Mehrzahl in Mustern {Zahl|1|2–4|5+} */
 if(!u){const m=n.match(/^([^:]{1,60}): (.{1,60})$/);if(m&&TX[m[1]]&&TX[m[2]])u=TX[m[1]]+': '+TX[m[2]]}   /* C6 (14.12.): zusammengesetzte Namen „Waffe: Feld“ (DreWaffenkammer) */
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
 if(SPR!='de'){try{TX=await (await fetch('/api/texte?l='+SPR)).json()}catch(e){TX={}}}spracheAn();try{absturzPruefen()}catch(e){}}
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
  +'<div class="klein" style="margin:4px 0 8px;padding:6px 10px;border:1px solid #c9a227;border-radius:6px">⚠ <b>Vor einer Kampagne festlegen und erst beim Start einer neuen Kampagne ändern.</b> Jeder zusätzlich eingeschaltete Gegenstand bekommt zwei Spielstand-Werte (Bauplan und Erfindungsfortschritt), nummeriert in der Reihenfolge der eingeschalteten Gegenstände. Schaltest du mitten in einer Kampagne etwas ein oder aus, verrutschen diese Nummern: Erfindungsfortschritte werden vertauscht oder gehen verloren. Original-Gegenstände betrifft das nicht. Höchstens '+Math.min(m.dre_max_neu||25,22)+' zusätzliche Gegenstände (512 Werte je Objekt, das Spiel belegt schon 459, 5 bleiben für die Kampfpuppe frei).</div>';
 h+='<div style="overflow:auto;max-height:72vh;margin:4px 0;border:1px solid var(--rand);border-radius:6px"><table class="klein" style="border-collapse:collapse"><tr><th style="text-align:left;padding:2px 6px">an</th><th style="text-align:left;padding:2px 6px">Gegenstand</th><th style="text-align:left;padding:2px 6px">Gebäude</th><th style="text-align:left;padding:2px 6px" title="Mindest-Kampffertigkeit in Prozent">Min %</th><th style="text-align:left;padding:2px 6px" title="Angriff bzw. Abwehr ×100 (Schwert 100)">Wert</th>'+WK_MAT.map(x=>'<th style="text-align:left;padding:2px 4px">'+x[1]+'</th>').join('')+'</tr>';
 let gr='';(m.dre_zeilen||[]).forEach(z=>{const K=z.K;if(z.gruppe!=gr){gr=z.gruppe;h+='<tr><td colspan="12" style="padding:6px 6px 2px;font-weight:bold">'+esc(gr)+'</td></tr>'}
  const an=m.einstellungen['AN_'+K];const eg=defs['GEB_'+K];const gv=m.einstellungen['GEB_'+K];
  const num=(k,w)=>{const e=defs[k];if(!e)return '<td></td>';const v=m.einstellungen[k];return '<td style="padding:1px 3px;white-space:nowrap"><input type="number" style="width:'+w+'px;padding:1px 3px" value="'+esc(v)+'" min="'+esc(e.min??'')+'" max="'+esc(e.max??'')+'" '+dis+' onchange="modEinst(\''+id+'\',\''+esc(k)+'\',+this.value)"> '+o(wkOrig(e))+'</td>'};
  h+='<tr style="border-top:1px solid var(--rand)'+(an?'':';opacity:.65')+'"><td style="padding:1px 6px"><input type="checkbox" '+(an?'checked':'')+' '+dis+' onchange="wkAn(\''+id+'\',\''+K+'\',this)"></td><td style="padding:1px 6px" title="'+esc(z.klasse)+'">'+esc(z.name)+(z.original_herstellbar?'':' <span style="opacity:.6">(neu)</span>')+'</td>'
   +'<td style="padding:1px 3px;white-space:nowrap"><select '+dis+' onchange="modEinst(\''+id+'\',\'GEB_'+K+'\',+this.value)">'+(eg.optionen||[]).map(q=>'<option value="'+esc(q.wert)+'"'+(q.wert==gv?' selected':'')+'>'+esc(q.name)+'</option>').join('')+'</select> '+o(wkOrig(eg)===null?null:gebName(eg,wkOrig(eg)))+'</td>'
   +num('MIN_'+K,48)+num('WERT_'+K,58)+WK_MAT.map(x=>num(x[0]+'_'+K,38)).join('')+'</tr>'});
 return h+'</table></div>'}
async function wkAn(id,K,cb){const m=S.mods.find(x=>x.id==id);if(!m)return;const z=(m.dre_zeilen||[]).find(q=>q.K==K);
 if(cb.checked&&z&&!z.original_herstellbar&&wkNeuAn(m)>=Math.min(m.dre_max_neu||25,22)){cb.checked=false;const t='Höchstens '+Math.min(m.dre_max_neu||25,22)+' zusätzliche Gegenstände gleichzeitig – erst einen anderen ausschalten. (Jeder neue Gegenstand braucht 2 der 512 Spielstand-Werte je Objekt; das Spiel belegt schon 459.)';$('erg').innerHTML='<span class="fehler">'+esc(t)+'</span>';alert(txt('Waffenkammer')+': '+t);return}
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
 const r=await api('/api/mod_einstellung',{id:id,werte:w,k:k,v:v});   /* 17.12. (Review): k/v - der Server nimmt die aktuellen Werte von der Platte */if(r.ok){S=r;zeichne();$('erg').innerHTML='<span class="ok">'+esc(m.name)+': Einstellungen übernommen.</span> Zum Einbauen „Anwenden“ (alle Mitspieler brauchen dieselben Werte – die Prüfsumme zeigt es).'}else $('erg').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>'}
async function spielstaendeLaden(){const r=await api('/api/spielstaende',{});const s=$('bsave');const a=s.value;s.innerHTML='<option value="">neuester</option>'+(r.liste||[]).map(x=>'<option value="'+esc(x.datei)+'">'+esc(x.name)+' ('+esc(x.zeit)+')'+(x.formen_fehlen?' – '+esc(txt('braucht Mod formen_gespiegelt')):'')+'</option>').join('');s.value=a}
async function berichtPacken(){$('berg').innerHTML='Packe Fehlerbericht …';const r=await api('/api/bericht_packen',{spielstand:$('bsave').value,notiz:$('bnotiz').value});
 if(!r.ok){$('berg').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>';return}const K=S.kontakt||{};
 $('berg').innerHTML='<span class="ok">Fehlerbericht gepackt</span>'+(r.spielstand?' (Spielstand '+esc(r.spielstand)+')':' (ohne Spielstand)')+':<br><span class="summe">'+esc(r.datei)+'</span>'
  +'<br><button class="haupt" style="margin:6px 6px 6px 0" title="Schickt diese ZIP-Datei an den Fehler-Kanal der Entwickler (Discord). Höchstens ein Bericht je 5 Minuten." onclick="berichtSenden(this)" data-datei="'+esc(r.datei)+'">Bericht senden</button><button style="margin:6px 0" onclick="ordner(\'fehlerberichte\')">Ordner öffnen</button><span id="bsend" class="klein"></span>'
  +'<br><b>So geht es weiter:</b> '+esc(txt('„Bericht senden“ drücken. Klappt das Senden nicht (z. B. ohne Internet), gib diese ZIP-Datei selbst weiter – etwa per Mail oder Chat an den Spielleiter.'))   /* 21.12. (Plan 2112N Q7, Nutzer): Fehlerberichte gehen an den eigenen Server, nicht an den offiziellen Discord – nicht vermischen */
  +'<br>Drin sind: dein Spielstand, Pack-Name und Prüfsumme, deine Parteien-Einstellungen, das Hüllen-Protokoll (IP-Adressen, PC- und Benutzernamen unkenntlich), Tcl-Fehlermeldungen, dein Spielername und deine Notiz. Keine Passwörter, keine Konten.'}
async function berichtSenden(b){b.disabled=true;$('bsend').textContent=' Sende …';const r=await api('/api/bericht_senden',{datei:b.dataset.datei});
 if(r.ok)$('bsend').innerHTML=' <span class="ok">Bericht gesendet – danke!</span>';else{$('bsend').innerHTML=' <span class="fehler">'+esc(r.fehler)+'</span>';b.disabled=false}}
async function berichtLaden(f){if(!f)return;$('berg').innerHTML='Lese '+esc(f.name)+' …';const b=new Uint8Array(await f.arrayBuffer());let t='';for(let i=0;i<b.length;i+=0x8000)t+=String.fromCharCode.apply(null,b.subarray(i,i+0x8000));
 const r=await api('/api/bericht_laden',{daten:btoa(t),parteien:$('bpart').checked});$('bdatei').value='';
 if(!r.ok){$('berg').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>';return}
 $('berg').innerHTML='<span class="ok">Bericht vom '+esc(r.zeit)+' eingelesen.</span>'+(r.spielstand?' Spielstand im Lade-Menü: <b>'+esc(r.spielstand)+'</b>.':'')+(r.pack?'<br>Pack „'+esc(r.pack)+'“, Prüfsumme <span class="summe">'+esc(r.pruefsumme)+'</span> – vor dem Laden denselben Pack anwenden.':'')+((r.fehlt||[]).length?'<br><span class="fehler">Fehlt hier: '+esc(r.fehlt.join(', '))+'</span>':'')+(r.parteien?'<br>Parteien übernommen.':'')+(r.notiz?'<br>Notiz: '+esc(r.notiz):'')}
async function packCode(){const r=await api('/api/pack_code',{mods:wahl,name:$('packname').value||(S.aktiv&&S.aktiv.pack)||'Pack',parteien:$('pcpart').checked});if(!r.ok){$('erg').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>';return}
 const t=$('pctext');t.style.display='block';t.value=r.code;t.select();let ok=false;try{await navigator.clipboard.writeText(r.code);ok=true}catch(e){try{ok=document.execCommand('copy')}catch(e2){}}
 $('erg').innerHTML=(ok?'<span class="ok">Pack-Code für „'+esc($('packname').value||(S.aktiv&&S.aktiv.pack)||'Pack')+'“ kopiert</span> ('+r.code.length+' Zeichen, aktuelle Auswahl + Einstellungen)':'Pack-Code steht im Feld unter den Knöpfen – markieren und kopieren (Strg+C).')+(($('pcpart').checked)?' · mit Einstellungen (Parteien, Kampagne zu zweit, Autosave, Startabstand, volle Sicht, Turbo)':'')}
/* 13.12.: opt = {parteien, spiel} bei der Übernahme vom Host (Parteien ja, PC-eigene Spiel-Schalter nein); ohne opt gilt der Haken „mit Einstellungen“ */
async function packCodePruefen(opt){const c=$('pceinfeld').value.trim();if(!c){$('pcinfo').textContent='Erst einen Code einfügen.';return}
 const mitP=opt?!!opt.parteien:$('pcpart').checked;
 const r=await api('/api/pack_code_lesen',{code:c});if(!r.ok){$('pcinfo').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>';return}
 let h='Pack „<b>'+esc(r.name)+'</b>“: '+r.mods.length+' Mods, Prüfsumme beim Absender <span class="summe">'+esc(r.summe||'?')+'</span>'+(r.parteien?', enthält '+(r.spiel?'Einstellungen':'Parteien')+(mitP?' (werden übernommen)':' (werden NICHT übernommen – Haken „mit Einstellungen“ setzen)'):'')+'.';
 const ja=v=>v===true?'an':v===false?'aus':Array.isArray(v)?(v[0]?'an':'aus')+', ×'+v[1]:String(v);
 if(r.parteien)h+='<br>Parteien: '+(r.parteien_anders?'<b>anders als hier</b>':'gleich wie hier')+(r.spiel?(r.spiel_diff.length?' · Würde geändert: '+r.spiel_diff.map(d=>esc(d.name)+' '+esc(ja(d.jetzt))+' → <b>'+esc(ja(d.code))+'</b>').join(', '):' · übrige Einstellungen gleich wie hier'):'');
 if(r.fehlt.length)h+='<br><span class="fehler">Fehlt hier: '+esc(r.fehlt.join(', '))+'</span> – Übernehmen geht erst mit diesen Mods.';
 h+=r.diff.length?'<br>Diese Einstellungen würden geändert:'+r.diff.map(d=>'<br>• '+esc(d.mod)+': '+d.werte.map(w=>esc(w.id)+' '+esc(w.jetzt)+' → <b>'+esc(w.code)+'</b>').join(', ')).join(''):'<br>Alle Mod-Einstellungen sind schon gleich.';
 $('pcinfo').innerHTML=h;return r}
async function packCodeEin(opt){const c=$('pceinfeld').value.trim();const r=await packCodePruefen(opt);if(!r||!r.ok||r.fehlt.length)return false;
 const mitP=opt?!!opt.parteien:$('pcpart').checked,mitS=opt?!!opt.spiel:mitP;
 $('pcinfo').innerHTML+='<br>Übernehme …';const u=await api('/api/pack_code_uebernehmen',{code:c,parteien:r.parteien&&mitP,spiel:r.parteien&&mitS});
 if(!u.ok){$('pcinfo').innerHTML+='<br><span class="fehler">'+esc(u.fehler)+'</span>';return false}
 S=u;wahl=u.wahl.slice();$('packname').value=u.name;packSel=u.name;zeichne();
 $('pcinfo').innerHTML='<span class="ok">Übernommen: Auswahl ist jetzt „'+esc(u.name)+'“</span>'+(u.umgewandelt.length?'<span> ('+u.umgewandelt.length+' Mods mit neuen Einstellungen umgewandelt)</span>':'')+(u.spiel_geschrieben?'<span>, Einstellungen übernommen (wirken sofort)</span>':u.parteien_geschrieben?'<span>, '+esc(txt('Parteien des Hosts übernommen'))+'</span>':'')+'<span>. Jetzt „Anwenden“ (Reiter „Mods“) – danach muss die Prüfsumme so lauten:</span> <span class="summe">'+esc(u.summe||'?')+'</span>';   /* 21.12.: Teile je eigener Textknoten, sonst bleibt die Zeile in en/pl deutsch */
 $('erg').innerHTML=$('pcinfo').innerHTML;return true}
/* 11.11.: Arbeitsleiste oben (mind. 0,7 s sichtbar) + kurze Meldung unten für jede Aktion (alles, was in „Ergebnis“ landet) */
let busyN=0,toastT=0,packSel=null;
async function api(p,d,o){if(o&&o.still){const r=await fetch(p,d?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)}:{});return await r.json()}  /* W2629: Hintergrund-Abfragen ohne Ladebalken */
 busyN++;$('busy').classList.add('an');const t0=Date.now();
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
 h+='<table style="border-collapse:collapse"><tr><th style="text-align:left;padding:2px 6px">Volk</th>'+sp.map(k=>'<th style="text-align:left;padding:2px 6px">'+esc(k.replace(/_/g,' ').toLowerCase())+'</th>').join('')+'<th style="text-align:left;padding:2px 6px">Geburten</th><th style="text-align:left;padding:2px 6px">Höchstzahl</th></tr>';
 VOELKER.forEach(([V,nm],vi)=>{const kz=(b.k||{})['k'+(vi+1)]||{};h+='<tr style="border-top:1px solid var(--rand)"><td style="padding:2px 6px">'+nm+'</td>'+sp.map(k=>{const v=dk[k+'_'+V];return '<td style="padding:2px 6px">'+(v===undefined?'':(/^(WERKZEUG|WAFFEN)$/.test(k)?PAKET[+v]||v:(typeof v=='boolean'?(v?'ja':'nein'):esc(v))))+'</td>'}).join('')+'<td style="padding:2px 6px">'+esc(kz.geburten||'original')+'</td><td style="padding:2px 6px">'+esc(kz.hoechstzahl||'original')+'</td></tr>'});
 const rest=Object.keys(dk).filter(k=>!VOELKER.some(v=>k.endsWith('_'+v[0])));if(rest.length)h+='</table><p>Weitere: '+rest.map(k=>esc(k)+' = '+esc(dk[k])).join(', ')+'</p>';else h+='</table>';
 H+=h}
 $('swbrutal').innerHTML=H}
async function swStufe(s){if(!confirm('Custom-Werte im Modmanager auf „'+(s=='brutal'?'wie Brutal':s=='schwer'?'wie Schwer':'wie Original')+'“ setzen? Danach „Anwenden“ drücken (auch beim Mitspieler dieselbe Prüfsumme). In der Lobby dann „Custom“ wählen.'))return;const r=await api('/api/schwierigkeit',{stufe:s});if(r.ok){S=r;zeichne();$('erg').innerHTML='<span class="ok">Schwierigkeit „'+esc(s)+'“ eingestellt.</span> Zum Einbauen „Anwenden“.'}else $('erg').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>'}
async function swSpeichern(s){const r=await api('/api/schwierigkeit',{stufe:s,aktion:'speichern'});toast(r.ok?'Aktuelle Einstellungen als „'+esc(s)+'“ gespeichert. '+esc(r.hinweis||''):esc(r.fehler),!r.ok)}
async function koopSetzen(an){S=await api('/api/koop',{an:an});zeichne();$('erg').innerHTML='<span class="ok">Kampagne zu zweit: '+(an?'an (auch beim Mitspieler einschalten)':'aus')+'</span>'}
async function beitreten(){const z=($('hosts').value.split('\n').map(x=>x.trim()).filter(x=>x&&!x.startsWith('#'))[0]||'').split(/[ =]/)[0];$('btstand').textContent=txt('Beitreten zu')+' '+(z||txt('(Adressen aus der Datei)'))+' …';const r=await api('/api/beitreten',{ziel:z});$('btstand').textContent=(r.ok?'':txt('Kein Kontakt zum Spiel (läuft Wiggles im Hauptmenü?)')+' ')+(r.stand||r.erg||'')}
async function originalZustand(){if(!confirm(txt('Spiel in den Originalzustand setzen?\n\n• Alle Mods und die Hülle werden entfernt (Original-Dateien zurück, hinzugefügte Dateien gelöscht).\n• Schalter- und Protokolldateien (diggles_re_…) kommen in eine Sicherung neben dem Modmanager; Parteien, Spielername und Einstellungen bleiben.\n• Spielstände bleiben erhalten.\n\nDiggles muss beendet sein.')))return;$('erg').textContent='Stelle den Originalzustand her …';const r=await api('/api/originalzustand',{});S=r;zeichne();$('erg').innerHTML='<span class="ok">Originalzustand: '+r.zurueck+' Dateien zurückgesetzt, '+r.geloescht+' hinzugefügte gelöscht, '+r.verschoben+' Schalter-/Protokolldateien gesichert'+(r.rest&&r.rest.length?' – <b>Achtung: '+r.rest.length+' Dateien nicht zurückgesetzt</b>':' – Prüfung ok')+(r.sicherung?' ('+esc(r.sicherung)+')':'')+'. Spielstände sind unverändert.</span><br>'+(r.fremd?'<span class="fehler"><b>'+esc(txt('Achtung: Reste eines anderen Modmanagers gefunden'))+'</b> ('+r.fremd+' '+esc(txt('Dateien'))+'). '+esc(txt('Jetzt in Steam Rechtsklick auf Wiggles → Eigenschaften → Installierte Dateien → „Spieldateien auf Fehler überprüfen“ (oder das Spiel neu installieren), danach noch einmal einbauen.'))+'</span>':'<span class="klein">Ganz sicher gehen: in Steam Rechtsklick auf Diggles → Eigenschaften → Installierte Dateien → „Dateien auf Fehler überprüfen“.</span>')}
let SPIEL_LAEUFT=false;
async function spielLaeuftPruefen(){if(document.hidden)return;const vorher=SPIEL_LAEUFT;try{const r=await fetch('/api/spiel_laeuft',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});const j=await r.json();SPIEL_LAEUFT=j.laeuft===true}catch(e){SPIEL_LAEUFT=false}  /* W2628: unbekannt -> Knopf nicht sperren */
 if(vorher&&!SPIEL_LAEUFT)setTimeout(absturzPruefen,1500);   /* C2 v2: Wiggles eben beendet/abgestuerzt -> Hinweis ohne F5 */
 if(UA_WARTET&&!SPIEL_LAEUFT){UA_WARTET.innerHTML='<span class="ok">'+esc(txt('Wiggles ist beendet – jetzt noch einmal klicken.'))+'</span>';UA_WARTET=null}
 const b=$('spielstart');if(!b)return;b.disabled=SPIEL_LAEUFT;$('spielstand_hinweis').textContent=SPIEL_LAEUFT?txt('Wiggles läuft'):''}
setInterval(spielLaeuftPruefen,4000);
/* C3 (Nutzer 10.12.): eingebaute Dateien noch wie das angewendete Pack? (Steam-Update / "Dateien überprüfen" setzt sie zurück) */
async function einbauPruefen(still){let r;try{r=await api('/api/einbau_pruefen',{})}catch(e){return true}const b=$('einbauwarn');
 if(!r||!r.ok||!r.pack||!r.falsch){if(b)b.style.display='none';return true}
 b.innerHTML='<b>'+esc(txt('Die eingebauten Dateien passen nicht mehr zum Pack'))+'</b> <span class="klein">('+esc(r.pack)+', '+r.falsch+' '+esc(txt('Dateien'))+(r.huelle?'':', '+esc(txt('Hülle fehlt')))+')</span> – '+
  esc(txt('vermutlich nach einem Steam-Update oder „Dateien überprüfen“.'))+' <button class="haupt" id="einbauneu">'+esc(txt('Neu anwenden'))+'</button>';b.style.display='';
 $('einbauneu').onclick=async()=>{b.innerHTML=esc(txt('Wird neu eingebaut …'));const a=await api('/api/anwenden',{mods:r.mods,packname:r.pack});
  $('erg').innerHTML=a.ok?'<span class="ok">'+esc(txt('Fertig eingebaut'))+'</span> · '+esc(txt('Prüfsumme'))+' <span class="summe">'+esc(a.pruefsumme)+'</span>':'<span class="fehler">'+esc(a.fehler||'Fehler')+'</span>'+fremdFehler(a,1);S=await api('/api/stand');zeichne();einbauPruefen()};
 return false}
async function startKnopfWiggles(){const b=$('spielstart');if(!b||b.classList.contains('wstil'))return;
 try{const hol=k=>fetch('/api/spielgrafik/'+k).then(r=>{if(!r.ok)throw 0;return r.arrayBuffer()});const [f,fels]=await Promise.all([hol('s35').then(kftLesen),hol('fels').then(tgaLesen)]);
  const s=txt('Spiel starten'),sk=.95,w=Math.ceil(sgBreite(f,s,sk))+16,h=Math.ceil(f.hoehe*sk*1.45)+10,c=document.createElement('canvas');c.width=w*2;c.height=h*2;const g=c.getContext('2d');
  const t=document.createElement('canvas');t.width=w*2;t.height=h*2;const tg=t.getContext('2d');tg.scale(2,2);sgText(tg,f,s,8,Math.round(f.hoehe*sk*1.05)+3,'#fff',{sk});tg.setTransform(1,0,0,1,0,0);tg.globalCompositeOperation='source-in';
  const gr=tg.createLinearGradient(0,0,0,h*2);gr.addColorStop(0,'#fff2c4');gr.addColorStop(.5,'#f3bf55');gr.addColorStop(1,'#c97e1c');tg.fillStyle=gr;tg.fillRect(0,0,w*2,h*2);
  g.shadowColor='rgba(0,0,0,.85)';g.shadowBlur=10;g.shadowOffsetY=4;g.drawImage(t,0,0);c.style.width=w+'px';c.style.height=h+'px';
  const logo=document.querySelector('.marke .logo img'),im=document.createElement('img');im.alt='';im.src=logo?logo.src:'';
  /* 12.12. (Nutzer): nur das Weiße des Logos direkt auf den Fels - dunkler Kasten und dunkles Innere werden durchsichtig (Helligkeit -> Deckkraft) */
  try{if(logo&&logo.naturalWidth){const n=logo.naturalWidth,lc=document.createElement('canvas');lc.width=lc.height=n;const lg=lc.getContext('2d');lg.drawImage(logo,0,0,n,n);
   const d=lg.getImageData(0,0,n,n),q=d.data;for(let i=0;i<q.length;i+=4){const L=Math.min(q[i],q[i+1],q[i+2])*.6+(.3*q[i]+.59*q[i+1]+.11*q[i+2])*.4;
    q[i+3]=Math.round(q[i+3]*Math.max(0,Math.min(1,(L-55)/110)));const k=Math.min(255,L*1.15+30);q[i]=Math.max(q[i],k);q[i+1]=Math.max(q[i+1],k*.97);q[i+2]=Math.max(q[i+2],k*.92)}
   lg.putImageData(d,0,0);im.src=lc.toDataURL()}}catch(e){}
  b.style.backgroundImage='linear-gradient(rgba(20,16,10,.55),rgba(20,16,10,.75)),url('+fels.toDataURL()+')';b.setAttribute('aria-label',s);b.textContent='';b.append(im,c);b.classList.add('wstil')}catch(e){}}
setTimeout(startKnopfWiggles,400);
async function spielStarten(){if(!(await einbauPruefen())&&!confirm(txt('Die eingebauten Dateien passen nicht mehr zum Pack (oben „Neu anwenden“). Trotzdem starten?')))return;const ak=(S.aktiv&&S.aktiv.mods)||[];/* W2638 (10.12.): Sprachfassungen ohne Ordner (BugFixText_en auf einem deutschen PC) laesst dre_pack beim Anwenden aus -> beim Vergleich ebenso */const wn=wahl.filter(id=>!(/(^|\/)BugFixText_/.test(id)&&!(S.mods||[]).some(x=>x.id==id))).map(id=>{const m=(S.mods||[]).find(x=>x.id==id);return m?m.name:id});
 if(wn.join('|')!=ak.join('|')&&!confirm(txt('Die Auswahl ist noch nicht eingebaut („Anwenden“ fehlt). Trotzdem mit dem eingebauten Stand starten?')))return;
 const r=await api('/api/spiel_starten',{});if(!r.ok){$('erg').innerHTML='<span class="fehler">'+esc(txt(r.fehler||'Fehler'))+'</span>';return}
 $('spielstand_hinweis').textContent=txt('Wiggles wird gestartet …');SPIEL_LAEUFT=true;$('spielstart').disabled=true;   /* 12.12.: Meldung am Knopf (Ergebnis-Karte steht im Reiter Mods) */
setTimeout(spielLaeuftPruefen,8000)}
function pcEinOeffnen(){const b=$('pcein');   /* A3: ein Einfüge-Feld; in der Einfach-Ansicht unter Schritt 1, sonst unter „Pack-Code kopieren“ */
 const ziel=ANSICHT=='einfach'?$('pcein_platz'):$('pcinfo_platz');if(ziel&&b.parentNode!==ziel)ziel.appendChild(b);b.style.display='block';$('pceinfeld').focus()}
async function releaseZustand(){if(!einfachOK()){$('erg').innerHTML='<span class="fehler">'+esc(txt('Einfach-Ansicht nicht verfügbar'))+'</span>';return}
 if(!confirm(txt('Release-Zustand einstellen?')+'\n\n• '+txt('Mods wie im Release: alle Schalter an außer Freizeit-Symbole')+'\n• '+txt('Mod-Werte und Parteien auf die Standardwerte')+'\n• '+txt('Spielername, Freunde-Liste, Sprache, Autosave und Spielstände bleiben')+'\n\n'+txt('Danach „Anwenden“.')))return;
 $('erg').textContent=txt('Stelle den Release-Zustand ein …');const r=await api('/api/release_zustand',{});
 if(!r.einfach){$('erg').innerHTML='<span class="fehler">'+esc(r.fehler||txt('Fehler'))+'</span>';return}
 S=r;wahl=einfachWahl(S.einfach,r.aus);$('packname').value=einfachPackName(r.aus);packSel=S.einfach.basis_name;zeichne();
 $('erg').innerHTML=((r.fehler||[]).length?'<span class="fehler">'+esc(txt('Fehler'))+': '+esc(r.fehler.join('; '))+'</span><br>':'')+'<span class="ok">'+esc(txt('Release-Zustand eingestellt'))+'</span> <span>('+esc(S.einfach.basis_name)+')</span> · '
  +(r.geaendert.length?'<span>'+esc(txt('Neue Mod-Werte'))+'</span>: '+esc(r.geaendert.join(', ')):'<span>'+esc(txt('Mod-Werte waren schon auf Standard'))+'</span>')+' · <span>'+esc(txt('Parteien auf Standard'))+'</span>'
  +((r.hinweise||[]).length?'<br><span class="klein">'+esc(r.hinweise.join(' · '))+'</span>':'')+'<br><b>'+esc(txt('Jetzt „Anwenden“.'))+'</b>'}
async function spielername(){S=await api('/api/spielername',{name:$('spname').value});zeichne();$('erg').innerHTML='<span class="ok">Spielername gespeichert'+(S.spielername_lobby?' – in der Lobby: „'+esc(S.spielername_lobby)+'“':'')+' – wirkt beim nächsten Start von Diggles</span>'}
async function hostsSpeichern(){S=await api('/api/hosts',{text:$('hosts').value});zeichne();$('erg').innerHTML='<span class="ok">Freundesliste gespeichert – Wiggles liest sie, sobald die Spieleliste offen ist</span>'}
let NETZ=null;
async function netzLaden(){try{const r=await fetch('/api/netz');NETZ=await r.json();const t=[];if(NETZ.heimnetz.length)t.push(txt('Heimnetz')+' '+NETZ.heimnetz.map(esc).join(', '));(NETZ.vpn||[]).forEach(v=>t.push(esc(v.art)+' '+esc(v.ip)));if(NETZ.tailscale.ich)t.push('Internet (Tailscale) '+esc(NETZ.tailscale.ich)+(NETZ.tailscale.name?' – Gerät „'+esc(NETZ.tailscale.name)+'“':''));else t.push(NETZ.tailscale.da?'Tailscale installiert, aber nicht verbunden':'Tailscale nicht installiert (nur für Internet nötig)');$('eigeneadr').innerHTML=t.map(x=>'<div style="overflow-wrap:normal;word-break:keep-all">'+x+'</div>').join('')}   /* W2739: je Adresse eine Zeile, Gerätename nicht zerteilen */catch(e){$('eigeneadr').textContent='nicht ermittelbar'}}
async function tsGeraete(){await netzLaden();const g=(NETZ&&NETZ.tailscale.geraete)||[];if(!g.length){$('tsliste').innerHTML=NETZ&&NETZ.tailscale.da?'Keine anderen Geräte in deinem Tailscale – der Host muss dir seinen PC freigeben („Share“).':esc(txt('Tailscale ist hier nicht installiert.'))+' <a href="https://tailscale.com/download" target="_blank" rel="noopener">'+esc(txt('Tailscale-Programm herunterladen'))+'</a> '+esc(txt('(nur die Webseite reicht nicht)'));return}
$('tsliste').innerHTML=g.map((x,i)=>'<label style="display:block"><input type="checkbox" id="tsg'+i+'"'+(x.online?' checked':'')+'> '+esc(x.name)+' – '+esc(x.ip)+(x.online?'':' (offline)')+'</label>').join('')+'<button onclick="tsUebernehmen()">Ausgewählte in die Liste</button>'}
function tsUebernehmen(){const g=NETZ.tailscale.geraete;const z=$('hosts').value.split('\n').map(x=>x.trim()).filter(x=>x);g.forEach((x,i)=>{if($('tsg'+i).checked&&!z.some(l=>l.split(/[ #]/)[0]===x.ip))z.push(x.ip+' # '+x.name)});$('hosts').value=z.join('\n');$('tsliste').innerHTML='Übernommen.';freundeSpeichern()}
async function verbindungPruefen(){const z=$('hosts').value.split('\n').map(x=>x.trim()).filter(x=>x&&!x.startsWith('#'));if(!z.length){$('vbstand').textContent='Liste ist leer.';return}$('vbstand').textContent='Prüfe '+z.length+' Adresse(n) …';const r=await api('/api/verbindung',{ziele:z});$('vbstand').innerHTML=r.erg.map(x=>'<div class="'+(x.ok?'ok':'fehler')+'">'+esc(x.ziel)+': '+esc(x.text)+'</div>').join('')}
async function speicherInfo(){const r=await api('/api/speicher_info',{});if(!r.ok){$('spinfo').textContent='–';return}
 $('spinfo').innerHTML=txt('Im Spiel')+': <b>'+r.anzahl+'</b> '+txt('Spielstände')+' ('+r.mb.toLocaleString(spLoc())+' MB)'+(r.archive.length?' · '+txt('Archiv')+': '+r.archive.length+' '+txt('Ordner')+', '+txt('zuletzt')+' '+esc(r.archive[0]):'')+(r.umgezogen?' · <span class="ok">'+r.umgezogen+' '+txt('alte Archiv-Ordner aus data/Gamesave nach Gamesave-Archiv umgezogen')+'</span>':'')+(r.alt_offen?' · <span class="fehler">'+txt('Altes Archiv in data/Gamesave – wird umgezogen, sobald Wiggles beendet ist')+'</span>':'')}
async function speicherArchiv(){const bh=$('spbehalten').checked;const r0=await api('/api/speicher_info',{});if(!r0.ok||!r0.anzahl||(bh&&r0.anzahl<=20)){$('erg').innerHTML='<span class="fehler">'+txt('Keine Spielstände zum Archivieren.')+'</span>';return}
 if(!confirm((bh?txt('Alle Spielstände außer den 20 neuesten ins Archiv verschieben?')+' ('+(r0.anzahl-20)+')':txt('Alle Spielstände ins Archiv verschieben?')+' ('+r0.anzahl+')')+'\n\n'+txt('Sie verschwinden aus der Lade-Liste im Spiel, gelöscht wird nichts. Zurückholen: Dateien aus dem Ordner Gamesave-Archiv zurück nach data/Gamesave schieben.')))return;
 const r=await api('/api/speicher_archiv',{behalten:bh});$('erg').innerHTML=r.ok?'<span class="ok">'+r.anzahl+' '+txt('Spielstände archiviert')+':</span><br><span class="summe">'+esc(r.pfad)+'</span>':'<span class="fehler">'+esc(txt(r.fehler))+'</span>';speicherInfo()}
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
async function hzSetzen(){const st=[...document.querySelectorAll('.hzsel')].map(e=>+e.value);S=await api('/api/hoehlen_stufen',{stufen:st});zeichne();$('erg').innerHTML='<span class="ok">Zufallshöhlen: '+st.map((v,i)=>txt(HZ_NAMEN[i])+' '+txt(HZ_STUFEN[v])).join(', ')+'</span>'}
async function glaetten(an){S=await api('/api/glaetten',{an:an});zeichne();$('erg').innerHTML='<span class="ok">Glättung '+(an?'an':'aus')+'</span>'}
async function minsleepSchalten(an){const r=await api('/api/minsleep',{an:an});if(r.ok===false){$('erg').innerHTML='<span class="fehler">'+esc(r.fehler||'')+'</span>';$('minsleep').checked=!an;return}S=r;zeichne();$('erg').innerHTML='<span class="ok">'+esc(txt(an?'Mehr Bilder pro Sekunde an':'Mehr Bilder pro Sekunde aus'))+'</span>'}
async function laaSchalten(an){const r=await api('/api/laa',{an:an});if(r.ok===false){$('erg').innerHTML='<span class="fehler">'+esc(r.fehler||'')+'</span>';$('laa').checked=!an;return}S=r;zeichne();$('erg').innerHTML='<span class="ok">'+esc(txt(an?'Großer Speicher an – „Spiel starten“ startet Diggles_laa.exe':'Großer Speicher aus'))+'</span>'}
async function mpRegeln(){S=await api('/api/mp_regeln',{pause:+$('mpause').value,turbo:$('mturbo').checked?1:0});zeichne();$('erg').innerHTML='<span class="ok">'+esc(txt('Pause/Turbo im Mehrspieler gespeichert'))+'</span>'}
async function volleSicht(an){S=await api('/api/volle_sicht',{an:an});zeichne();$('erg').innerHTML='<span class="ok">Volle Sicht '+(an?'an':'aus')+'</span>'}
const PF={stil:['auto','ausgewogen','voodoo','knocker','brain','vampyr'],haltung:['normal','aggressiv','defensiv'],ausbreitung:['normal','schnell','sehr_schnell'],ki_ausbau:['ziel','original'],nahrungsdrang:['normal','gering','aus'],feuerstellen:['auto','1','2','3','4','5','6'],ki_hilfe:['aus','leicht','stark'],ki_grabhilfe:['aus','normal','stark'],ki_arbeit:['1_2','2_3','3_4'],ki_training:['original','2','5','10','20'],zwerge:['0','1','2','3','4','5','6','7','8','9','10','12','15','20','25'],werkzeug:['keine','einfach','gut','profi'],waffen:['keine','einfach','gut','profi'],erfahrung:['0','5','10','15','25'],lebensdauer:['50','75','100','125','150','200','300','400','500','1000'],geburten:['original','1','2','3','4','5','6','8','10','12','15','20','25','30'],hoechstzahl:['original','5','8','10','12','15','20','25','30','40','50','60','80','100','120','150','200'],mindest_laune:['0','20','30','40','50','60','70','80'],mindest_wach:['0','20','30','40','50','60','70','80'],mindest_nahrung:['0','20','30','40','50','60','70','80'],baby_klau:['original','neu'],funde:['zivilisation','welt'],fund_kristall:['5','10','15','20','25','30','40','50','60','80','100'],ki_trupp:['original','3','5','8','12','20'],ki_angriff:['original','nie','60','40','20','10'],ki_ersatz:['aus','an'],ki_truppwahl:['original','erfahren'],ki_nachsetzen:['an','aus'],ki_platz:['neu','original'],ki_rueckbau:['an','aus']};
const VOLK=['lebensdauer','geburten','hoechstzahl','mindest_laune','mindest_wach','mindest_nahrung','baby_klau','funde','fund_kristall'];const KAMPF=['ki_trupp','ki_angriff','ki_ersatz','ki_truppwahl','ki_nachsetzen'];
const PSTD={lebensdauer:'100',fund_kristall:'20'};const pstd=k=>PSTD[k]||PF[k][0];
function cgsW(k,d){const m=cgs();return m?+((m.einstellungen||{})[k]||d):d}
function optText(k,v){if(k=='ki_trupp')return v=='original'?'Original':v+' Zwerge';if(k=='ki_angriff')return v=='original'?'Original':v=='nie'?txt('nie'):txt('alle')+' '+v+' min';if(k=='lebensdauer')return v+'% · '+Math.round(cgsW('MAX_AGE',24)*v/100)+' T.';if(k=='geburten')return v=='original'?'Original':v+' je Std.';if(k=='hoechstzahl')return v=='original'?'Original (7–22)':'höchstens '+v;if(k.startsWith('mindest_'))return v=='0'?'aus':v+' %';if(k=='funde')return v=='welt'?'nach Welt (Original-Kampagne)':'nach Zivilisationsstufe';if(k=='fund_kristall')return v+' % Kristallerz';if(k=='baby_klau')return v=='neu'?'neu anfangen (0, Start-Gehirn)':'Werte behalten (Original)';if(k=='ki_ausbau')return v=='ziel'?'Ziel (Ausrüstung)':'Original';if(k=='ki_arbeit')return {'1_2':'½ (Original)','2_3':'⅔','3_4':'¾'}[v]||v;if(k=='ausbreitung')return v=='sehr_schnell'?'sehr schnell':v;return v}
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
const PN={funde:'Funde beim Graben',fund_kristall:'Kristallerz (Welt)',baby_klau:'Geklaute Babys',ki_platz:'KI-Bauplatz',ki_rueckbau:'KI-Rückbau',ki_nachsetzen:'Nachsetzen',ki_trupp:'Truppgröße',ki_angriff:'Angriffe',ki_ersatz:'Gefallene ersetzen',ki_truppwahl:'Truppauswahl',ki_ausbau:'KI-Ausbau',feuerstellen:'KI-Feuerst.',ki_hilfe:'KI-Hilfe',ki_grabhilfe:'KI-Grabhilfe',ki_arbeit:'KI-Arbeit',ki_training:'KI-Training',lebensdauer:'Lebensdauer',mindest_laune:'Mindest-Laune',mindest_wach:'Mindest-Wachheit',mindest_nahrung:'Mindest-Nahrung',nahrungsdrang:'KI-Nahrung',geburten:'Geburtenrate',hoechstzahl:'Höchstzahl',stil:'Stil',haltung:'Haltung',ausbreitung:'Ausbreitung',zwerge:'+Zwerge',werkzeug:'Werkzeug',waffen:'Waffen',erfahrung:'Erfahrung +%'};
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
  const zus=[(e.erfahrung&&e.erfahrung!='0')?txt('alle')+' +'+e.erfahrung+' %':'',nn?nn+' custom':''].filter(x=>x).join(', ')||((String(e.gehirn)=='100'&&String(e.gehirn_max)=='200')?'Original':'Standard');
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
 S=await api('/api/parteien',{parteien:P});zeichne();$('erg').innerHTML='<span class="ok">'+esc(txt(pl(i)))+': Erfahrung, Gehirngröße (100/200) und Volk-Werte auf Originalspiel zurückgesetzt</span>'}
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
const DISCORD_LINK='https://discord.gg/7FzsszfV2';   /* 12.12. (Nutzer): Einladungslink des Diggles-Discord – folgt, solange leer: Hinweis */
function discordOeffnen(){if(DISCORD_LINK){window.open(DISCORD_LINK,'_blank','noopener');return}alert(txt('Der Discord-Link folgt bald.'))}   /* Link vom Nutzer 12.12. */
/* 12.12. (Nutzer): Hinweis unter dem Logo, wenn es eine neuere Version gibt - fragt GitHub nur, wenn die Update-Suche schon einmal erlaubt wurde, höchstens alle 6 h */
async function updStill(){let r;try{r=await api('/api/update',{aktion:'still'},{still:1})}catch(e){return}const h=$('updhinweis');if(!h)return;
 if(r&&r.ok&&r.neu){h.textContent='⬆ '+txt('Neue Version')+' '+r.neueste+' – '+txt('jetzt ansehen');h.style.display='block'}else h.style.display='none'}
function updHinweisKlick(){reiterZeigen('einst');updatePruefen(false,true)}   /* 20.12. (Nutzer): danach zum Knopf „Jetzt aktualisieren“ scrollen */
setTimeout(updStill,2500);setInterval(updStill,3600000);
const UE=()=>$('upderg')||$('erg');   /* 12.12.: Update-Ergebnis in den Einstellungen (Ergebnis-Karte steht jetzt im Reiter Mods) */
async function verknuepfung(id,spiel){id=id||'vkerg';$(id).textContent=txt('Lege die Verknüpfung an …');const r=await api(spiel?'/api/spiel_verknuepfung':'/api/verknuepfung',{});$(id).innerHTML=r.ok?'<span class="ok">'+esc(txt('Verknüpfung angelegt:'))+'</span><br>'+r.pfade.map(esc).join('<br>')+'<br>'+esc(txt(r.hinweis||'')):'<span class="fehler">'+esc(txt(r.fehler||'Fehler'))+'</span>'}   /* 16.12. (Nutzer) */
async function updatePruefen(erlaubt,zum){let r=await api('/api/update',{aktion:'pruefen',erlaubt:!!erlaubt});
 if(r.frage){if(confirm(txt('Darf der Modmanager im Internet nach einer neuen Version suchen? Er fragt nur GitHub und schickt nichts von dir.')))return updatePruefen(true,zum);return}
 if(r.hinweis){UE().innerHTML='<span class="klein">'+esc(txt(r.hinweis))+'</span>';return}
 if(!r.ok){UE().innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>';return}
 if(!r.neu){UE().innerHTML='<span class="ok">Du hast die neueste Version ('+esc(r.eigene)+').</span>';return}
 UE().innerHTML='<b>Neue Version '+esc(r.neueste)+'</b> (du hast '+esc(r.eigene)+')<br><span class="klein">'+esc(r.text).replace(/\n/g,'<br>')+'</span><br><button class="haupt" style="margin:6px 0" onclick="updateJetzt(this)">Jetzt aktualisieren</button>';if(zum)setTimeout(()=>{const k=UE().querySelector('button.haupt');if(k)k.scrollIntoView({behavior:'smooth',block:'center'})},50)}
async function updateJetzt(b){b.disabled=true;UE().innerHTML='Lade das Update herunter …';const r=await api('/api/update',{aktion:'ausfuehren'});
 if(!r.ok){UE().innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>';return}
 UE().innerHTML='<span class="ok">Aktualisiert auf '+esc(r.version)+'</span> ('+r.dateien+' Dateien; alte Fassung in '+esc(r.sicherung)+'). Der Modmanager startet neu …<br>Danach bitte „Release-Zustand“ bzw. dein Pack wieder <b>anwenden</b> (Spiel vorher schließen).';
 try{localStorage.setItem('dre_upd_msg',UE().innerHTML.replace(' Der Modmanager startet neu …',''))}catch(e){}   // 09.12. (W2500); Review 12.12.: Meldung steht jetzt in UE()
 let n=0;const t=setInterval(async()=>{n++;try{const x=await fetch('/');if(x.ok&&(await x.text()).includes(r.version)){clearInterval(t);location.reload()}}catch(e){}if(n>60){clearInterval(t);location.reload()}},1000)}
setTimeout(()=>{try{const m=localStorage.getItem('dre_upd_msg');if(m){localStorage.removeItem('dre_upd_msg');UE().innerHTML=m}}catch(e){}},1500);
function entwFrei(){try{return localStorage.getItem('dre_entw_frei')=='1'}catch(e){return false}}
let ANSICHT=(()=>{try{const a=localStorage.getItem('dre_ansicht')||'einfach';return (a=='entwickler'&&!entwFrei())?'einfach':a}catch(e){return 'einfach'}})();
let VK=[];function versionKlick(){const t=Date.now();VK=VK.filter(x=>t-x<3000);VK.push(t);if(VK.length<5)return;VK=[];const frei=!entwFrei();try{localStorage.setItem('dre_entw_frei',frei?'1':'0')}catch(e){}$('erg').innerHTML='<span class="ok">'+(frei?'Entwicklermodus freigeschaltet':'Entwicklermodus wieder versteckt')+'</span>';ansicht(frei?'entwickler':'einfach')}
const EIN_AUF=lsLesen('dre_einfach_auf'),EIN_ZU=lsLesen('dre_einfach_zu');
/* 20.12. (Nutzer): Mods der Gruppe „Waffenkammer“ zeigen ihre Einstellungen gleich offen (eigene Gruppe), ausser der Nutzer klappt sie zu */
function einAuf(x,k){return x&&x.gruppe=='waffenkammer'?!EIN_ZU.has(k):EIN_AUF.has(k)}
function ansicht(a){ANSICHT=a;try{localStorage.setItem('dre_ansicht',a)}catch(e){}zeichne()}
function ansichtZeichnen(){const ein=ANSICHT=='einfach';$('ansichtwahl').style.display=entwFrei()?'':'none';   /* 09.12. (Nutzer, Testliste 13): Umschalter erst nach den 5 Klicks sichtbar */document.body.classList.toggle('einfach',ein);$('ans_einfach').classList.toggle('an',ein);$('ans_entw').classList.toggle('an',!ein);if(ein)zeichneEinfach()}
function einfachOK(){return S.einfach&&S.einfach.ok}
function einfachPasst(){const E=S.einfach;return einfachWahl(E,einfachAus(E,wahl)).join('|')==wahl.join('|')}
function einfachPackName(aus){const E=S.einfach;return aus.length?E.basis_name+' – Einfach ohne '+aus.map(i=>{const m=E.mods.find(x=>x.id==i);return m?m.schluessel:i}).join(', '):E.basis_name}
function einfachSetze(id,an){if(!einfachOK()||!einfachPasst())return;const E=S.einfach;const aus=new Set(einfachAus(E,wahl));if(an)aus.delete(id);else aus.add(id);
 wahl=einfachWahl(E,[...aus]);$('packname').value=einfachPackName([...aus]);zeichne();
 const m=E.mods.find(x=>x.id==id);$('erg').innerHTML='<span class="ok">'+esc(txt(m?m.titel:id))+' '+esc(txt(an?'an':'aus'))+'</span> – neue Auswahl ('+wahl.length+' Mods, Reihenfolge wie '+esc(E.basis_name)+'). Zum Einbauen „Anwenden“; die Prüfsumme ändert sich, der Mitspieler braucht dieselbe Auswahl (Pack-Code).'}
function einfachUebernehmen(){if(!einfachOK())return;const E=S.einfach;const aus=einfachAus(E,wahl);wahl=einfachWahl(E,aus);$('packname').value=einfachPackName(aus);packSel=E.basis_name;zeichne();
 $('erg').innerHTML='<span class="ok">Auswahl auf das Basis-Pack '+esc(E.basis_name)+' umgestellt</span>'+(aus.length?' (ohne '+aus.length+' Schalter, wie angezeigt)':' (alle Schalter an)')+' – zum Einbauen „Anwenden“'}
function einfachEinstGeaendert(m){return (m.einstellungen_def||[]).filter(e=>e.standard!==undefined&&e.standard!==null&&e.standard!==''&&String((m.einstellungen||{})[e.id])!=String(e.standard)).length}
function einfachToggle(d){const k=d.dataset.ein;if(d.open){EIN_AUF.add(k);EIN_ZU.delete(k)}else{EIN_AUF.delete(k);EIN_ZU.add(k)}lsSchreiben('dre_einfach_auf',EIN_AUF);lsSchreiben('dre_einfach_zu',EIN_ZU);if(d.open&&d.querySelector('.einst-leer'))zeichneEinfach()}
function einfachEinst(x,km){if(!km||!(km.einstellungen_def||[]).length)return '';const k='einst:'+x.schluessel;const n=km.einstellungen_def.length,g=einfachEinstGeaendert(km);
 return '<details class="einst" data-ein="'+esc(k)+'" '+(einAuf(x,k)?'open':'')+' ontoggle="einfachToggle(this)"><summary>Einstellungen ('+n+')'+(g?' – '+g+' geändert':'')+'</summary>'+(einAuf(x,k)?einstHtml(km)+'<div class="klein">Jede Änderung ergibt eine neue Prüfsumme – danach „Anwenden“ und den Pack-Code an den Mitspieler schicken.</div>':'<div class="einst-leer"></div>')+'</details>'}
function zeichneEinfach(){const el=$('einfach');if(!el)return;
 if(!einfachOK()){el.innerHTML='<div class="ewarn">Einfach-Ansicht nicht verfügbar: '+esc((S.einfach&&S.einfach.fehler)||'keine Daten')+'<br>Bitte die Entwickler-Ansicht benutzen oder decomp/modmanager/einfach.json prüfen.</div>';$('einfachaktiv').innerHTML='';$('ebkopf').innerHTML='';return}
 const E=S.einfach,km=id=>S.mods.find(x=>x.id==id),passt=einfachPasst(),aus=einfachAus(E,wahl),w=new Set(wahl);
 const nSch=E.mods.filter(m=>EINFACH_SCHALTER.includes(m.art)).length;
 let h=(passt?'':'<div class="ewarn"><b>Die aktuelle Auswahl ist eine Entwickler-Auswahl</b> ('+wahl.length+' Mods, anderer Pack, andere Fassungen oder Reihenfolge). Die Haken unten zeigen nur an. <button class="klein" style="padding:2px 10px" onclick="einfachUebernehmen()">Auf das Basis-Pack umstellen (Haken wie angezeigt)</button></div>')
  +'<div>'
  +((E.hinweise||[]).length||(E.unbenutzt||[]).length?'<details class="eliste"><summary>Hinweise zur Zuordnung ('+((E.hinweise||[]).length+(E.unbenutzt||[]).length)+')</summary><div class="klein">'+(E.hinweise||[]).map(esc).join('<br>')+((E.unbenutzt||[]).length?'<br>In einfach.json, aber nicht im Basis-Pack: '+esc(E.unbenutzt.join(', ')):'')+'</div></details>':'')+'</div>';
 for(const g of E.gruppen){const ms=E.mods.filter(m=>m.gruppe==g.id);if(!ms.length&&g.id!='werte')continue;
  const sch=ms.filter(m=>EINFACH_SCHALTER.includes(m.art)),fe=ms.filter(m=>m.art=='fest_einst'),fest=ms.filter(m=>m.art=='fest'||m.art=='anhaengsel'&&!m.von),lok=ms.filter(m=>m.art=='lokal'&&m.schalter_datei);
  const nan=sch.filter(m=>w.has(m.id)).length,kk='e:'+g.id;
  h+='<details class="kat" data-kat="'+esc(kk)+'" '+(katZu(kk)?'':'open')+' ontoggle="katToggle(this)"><summary><span class="pfeil">▸</span><h2>'+esc(g.name)+'</h2><span class="klein">'+(sch.length?nan+' von '+sch.length+' an':'')+(sch.length&&(fe.length+fest.length)?' · ':'')+((fe.length+fest.length)?(fe.length+fest.length)+' immer an':'')+'</span></summary>'
   +(g.text?'<div class="klein" style="margin:0 0 6px">'+esc(g.text)+'</div>':'');
  if(g.id=='werte')h+='<div class="klein" style="margin:0 0 6px">Schwierigkeit der Kampagne, Völker und Startbedingungen: <button class="klein" style="padding:1px 8px" onclick="reiterZeigen(\'parteien\')">Parteien öffnen</button></div>';
  if(g.id=='mp')h+='<div class="klein" style="margin:0 0 6px">Autosave, Spielername und Feineinstellungen: Reiter „Einstellungen“ (Mehrspieler-Einstellungen); Freunde und offene Spiele: Reiter „Mehrspieler“.</div>';
  h+=sch.map(x=>{const m=km(x.kat_id),an=w.has(x.id),anh=E.mods.filter(a=>a.art=='anhaengsel'&&a.von==x.id);
   return '<div class="eschalter"><input type="checkbox" '+(an?'checked':'')+' '+(passt&&!x.fehlt?'':'disabled')+' title="'+(passt?(an?'ausschalten':'einschalten'):'Erst „Auf das Basis-Pack umstellen“')+'" onchange="einfachSetze(\''+esc(x.id)+'\',this.checked)">'
    +'<div><span class="name">'+esc(x.titel)+'</span>'+(anh.length?' <span class="klein">+ '+esc(anh.map(a=>txt(a.titel)).join(', '))+'</span>':'')+(x.fehlt?' <span class="fehler klein">(Ordner fehlt)</span>':'')
    +(x.info?'<div class="klein">'+esc(x.info)+'</div>':'')+einfachEinst(x,m)+'</div>'
    +(x.mp_pflicht?'<span class="epflicht" title="Ohne diesen Mod laufen Mehrspieler/Koop fehlerhaft">MP-Pflicht</span>':'<span></span>')+'</div>'}).join('');
  h+=lok.map(x=>{const an=!!(S.lokal||{})[x.schalter_datei];return '<div class="eschalter"><input type="checkbox" '+(an?'checked':'')+' title="'+'Nur auf diesem PC – ändert die Prüfsumme nicht, der Mitspieler entscheidet selbst'+'" onchange="lokalSetze(\''+esc(x.schalter_datei)+'\',this.checked)">'
    +'<div><span class="name">'+esc(x.titel)+'</span> <span class="klein">'+'nur dieser PC'+'</span>'+(x.info?'<div class="klein">'+esc(x.info)+'</div>':'')+'</div><span></span></div>'}).join('');
  h+=fe.map(x=>{const m=km(x.kat_id);return '<div class="eschalter"><span class="efest" title="Immer eingebaut – andere Mods bauen darauf auf">✔</span><div><span class="name">'+esc(x.titel)+'</span> <span class="klein">immer an</span>'
    +(x.info?'<div class="klein">'+esc(x.info)+'</div>':'')+einfachEinst(x,m)+'</div>'+(x.mp_pflicht?'<span class="epflicht">MP-Pflicht</span>':'<span></span>')+'</div>'}).join('');
  if(fest.length){const k='fest:'+g.id;h+='<details class="eliste" data-ein="'+esc(k)+'" '+(EIN_AUF.has(k)?'open':'')+' ontoggle="einfachToggle(this)"><summary>Was ist alles drin? '+fest.length+(fest.length==1?' Mod':' Mods')+' immer an'+(fest.some(x=>x.mp_pflicht)?' ('+fest.filter(x=>x.mp_pflicht).length+' davon MP-Pflicht)':'')+'</summary><ul>'
   +fest.map(x=>'<li title="'+esc(x.id)+'"><b>'+esc(x.titel)+'</b>'+(x.info?' – '+esc(txt(x.info)):'')+(x.mp_pflicht?' <span class="epflicht">MP</span>':'')+(x.fehlt?(x.sprachmod?' <span class="klein">(andere Sprachfassung, entfällt)</span>':' <span class="fehler">(Ordner fehlt)</span>'):'')+(w.has(x.id)?'':' <span class="fehler">(nicht in der Auswahl)</span>')+'</li>').join('')+'</ul></details>'}
  h+='</details>'}
 el.innerHTML=h;
 $('ebkopf').innerHTML='<b>Eingebaut:</b> '+(S.aktiv&&S.aktiv.pack?esc(S.aktiv.pack)+' · <span class="summe" title="Prüfsumme – muss beim Mitspieler gleich sein">'+esc(S.aktiv.pruefsumme)+'</span>':'<span>nichts (Originalzustand)</span>');
 $('einfachaktiv').innerHTML=(passt?'<span>Auswahl:</span> '+esc(aus.length?E.basis_name+' ohne '+aus.length+' Schalter':E.basis_name)+' ('+wahl.length+' Mods)':'<span class="fehler">Entwickler-Auswahl ('+wahl.length+' Mods) – siehe links.</span>')}
/* 20.12. (Nutzer, PC eines Mitspielers): Mods anderer Modmanager im Spielordner -> Diggles United passt nicht darauf. Hinweis an jedem Einbauen-Knopf
   (rot, wenn _copy-Reste des alten DigglesModManagers gefunden wurden) und in der Fehlermeldung „passt nicht auf“. */
const FREMD_TEXT='Vermutlich sind Mods eingebaut, die nicht von Diggles United stammen (z. B. vom alten DigglesModManager). So geht es: 1. „Originalzustand“ drücken (nur nötig, wenn Diggles United schon etwas eingebaut hat), 2. in Steam Rechtsklick auf Wiggles → Eigenschaften → Installierte Dateien → „Spieldateien auf Fehler überprüfen“ (GOG Galaxy: Einstellungen → Installation verwalten → Überprüfen/Reparieren) – oder das Spiel neu installieren, 3. noch einmal einbauen. Eigene Mods gehören in den Entwicklermodus („Eigene Mods“).';
function fremdWarnHtml(f){if(!f||!f.anzahl)return '';return '<div class="fehler" style="margin:6px 0;padding:6px 8px;border:1px solid currentColor;border-radius:6px"><b>'+esc(txt('Achtung: Reste eines anderen Modmanagers gefunden'))+'</b> ('+f.anzahl+' '+esc(txt('Dateien, z. B.'))+' '+esc((f.beispiele||[])[0]||'')+'). '+esc(txt(FREMD_TEXT))+'</div>'}
function fremdFehler(r,lang){if(!r||!r.fremd_hinweis)return '';return '<br><span class="fehler"><b>'+esc(txt('Hinweis:'))+'</b> '+esc(txt(!lang&&r.fremdreste&&r.fremdreste.anzahl?'Siehe den roten Hinweis oben (Reste eines anderen Modmanagers).':FREMD_TEXT))+'</span>'}
function resteHtml(r){if(!r||!r.anzahl)return '';return '<div class="klein" style="margin:6px 0;padding:6px 8px;border:1px solid var(--rand);border-radius:6px"><b>'+esc(txt('Alte Hilfsdateien im Spielordner'))+'</b> ('+r.anzahl+' '+esc(txt('Dateien, z. B.'))+' '+esc((r.beispiele||[])[0]||'')+'). '+esc(txt('Sie stammen z. B. von einem anderen Modmanager, werden vom Spiel nicht geladen und stören nicht. „Aufräumen“ verschiebt sie in den Ordner dre_altlasten im Spielordner (nichts wird gelöscht).'))+' <button style="margin-left:6px" onclick="resteAufraeumen(this)">'+esc(txt('Aufräumen'))+'</button></div>'}
async function mmBeenden(){if(!confirm(txt('Modmanager beenden?\n\nDas Spiel und deine Einstellungen bleiben, wie sie sind. Neu starten: „Diggles-United starten“ doppelklicken.')))return;try{await fetch('/api/mm_beenden',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})}catch(e){}document.body.innerHTML='<div style="position:fixed;inset:0;box-sizing:border-box;padding:40px;font:16px sans-serif;color:#ddd;background:#111;max-width:none"><h2>'+esc(txt('Modmanager beendet'))+'</h2><p>'+esc(txt('Du kannst dieses Browserfenster schließen. Neu starten: „Diggles-United starten“ doppelklicken.'))+'</p></div>'}
async function resteAufraeumen(b){b.disabled=true;let r;try{r=await api('/api/reste_aufraeumen',{})}catch(e){r={ok:false,fehler:[String(e)]}}if(r&&r.koop!==undefined){S=r;zeichne()}const t=r&&r.ok?txt('Aufgeräumt:')+' '+(r.verschoben||0)+' '+txt('Dateien nach dre_altlasten verschoben.'):txt('Aufräumen nicht ganz geklappt:')+' '+((r&&r.fehler)||[]).join('; ');alert(t)}
function fremdZeichnen(){document.querySelectorAll('.fremdwarn').forEach(el=>{const f=S&&S.fremdreste;el.innerHTML=fremdWarnHtml(f)+resteHtml(S&&S.reste)})}   /* v1.1.6 (W3552): Reste-Kasten auch neben der Fremd-Warnung - Aufraeumen behebt beides */
function zeichne(){autoFuellen();try{fremdZeichnen()}catch(e){}try{const ak=(S.aktiv&&S.aktiv.mods)||[];/* W2638 (10.12.): Sprachfassungen ohne Ordner (BugFixText_en auf einem deutschen PC) laesst dre_pack beim Anwenden aus -> beim Vergleich ebenso */const wn=wahl.filter(id=>!(/(^|\/)BugFixText_/.test(id)&&!(S.mods||[]).some(x=>x.id==id))).map(id=>{const m=(S.mods||[]).find(x=>x.id==id);return m?m.name:id});if($('ungespeichert'))$('ungespeichert').style.display=(ak.length&&wn.join('|')!=ak.join('|'))?'':'none'}catch(e){}/* M8 */if($('spname')&&document.activeElement!==$('spname'))$('spname').value=S.spielername||'';if($('lstufe')&&document.activeElement!==$('lstufe'))$('lstufe').value=S.laufzeitstufe||'';parteienZeichnen();$('koop').checked=!!S.koop;if(document.activeElement!==$('hosts'))$('hosts').value=S.hosts||'';try{freundeZeichnen()}catch(e){}$('vsicht').checked=!!S.volle_sicht;if($('glatt'))$('glatt').checked=S.glaetten!==false;if($('hoehlen'))$('hoehlen').checked=S.hoehlen!==false;hzZeichnen();if($('marken'))$('marken').value=String(S.marken===undefined?1:S.marken);if($('seqkamera'))$('seqkamera').checked=S.seqkamera!==false;if($('seqton')){$('seqton').checked=S.seqton!==false;$('seqton').disabled=S.seqkamera===false}if(S.turbo){$('tscroll').checked=!!S.turbo[0];if(S.minsleep&&$('minsleep')){const w=!!S.minsleep.windows;$('minsleep').checked=!!S.minsleep.an;$('minsleep').disabled=!w&&!S.minsleep.an;$('minsleep_info').textContent=w?(S.minsleep.an?'':txt('Standard aus – mehr Prozessorlast')):txt('nur für Windows gedacht');}if(S.laa&&$('laa')){const w=!!S.laa.windows;$('laa').checked=!!S.laa.an;$('laa').disabled=!w;$('laa_info').textContent=w?(S.laa.an?'':txt('Standard aus – nur nötig bei langen Partien')):txt('unter Linux (Proton) schon eingebaut');}if(S.mp_regeln&&$('mpause')){$('mpause').value=String(S.mp_regeln[0]);$('mturbo').checked=!!S.mp_regeln[1];}$('tmax').value=String(S.turbo[1]>=8?8:4)}$('abst').value=S.abstand||'1.0';
  $('spiel').textContent=S.spiel_ok?('Spiel: '+S.einstellungen.spielordner):'Spielordner nicht gesetzt';
  $('aktiv').textContent=S.aktiv&&S.aktiv.pack?(S.aktiv.pack+' · '+S.aktiv.pruefsumme):'–';
  // 22.11. (Nutzer): aeltere Fassungen immer ausblenden (auch wenn gewaehlt - sie stehen dann markiert rechts in der Auswahl);
  // Gruppen als Klappmenue (Zustand je Gruppe gemerkt), Beschreibung je Mod eingeklappt, Mods mit Einstellungen offen
  const kat={};S.mods.filter(m=>!m.veraltet&&!(m.anhaengsel_von&&!wahl.includes(m.id))).forEach(m=>(kat[m.kategorie]=kat[m.kategorie]||[]).push(m));   // M5: Anhaengsel nicht einzeln (ausser schon einzeln gewaehlt)
  $('liste').innerHTML=Object.keys(kat).sort((x,y)=>(x=='Waffenkammer')-(y=='Waffenkammer')||(x<y?-1:x>y?1:0)).map(k=>{const alle=kat[k].every(m=>wahl.includes(m.id));const nw=kat[k].filter(m=>wahl.includes(m.id)).length;
   /* 27.11. (Block 7): Buendel - zusammengehoerige Mods ohne Einstellungen als ein Eintrag (Haken = alle Mitglieder), aufklappbar */
   const bl=(S.buendel||[]).filter(b=>b.kategorie==k).map(b=>({b:b,ms:kat[k].filter(m=>b.mitglieder.includes(m.name)&&!(m.einstellungen_def||[]).length)})).filter(x=>x.ms.length>1);
   const inB=new Set();bl.forEach(x=>x.ms.forEach(m=>inB.add(m.id)));
   return `<details class="kat" data-kat="${esc(k)}" ${katZu(k)?'':'open'} ontoggle="katToggle(this)"><summary><span class="pfeil">▸</span><h2>${esc(k)}</h2><span class="klein">${nw} von ${kat[k].length} gewählt</span><label class="klein" title="Alle Mods dieser Gruppe an- bzw. abwählen" style="text-transform:none;letter-spacing:0;display:flex;gap:6px;align-items:center;margin-left:auto" onclick="event.stopPropagation()"><input type="checkbox" ${alle?'checked':''} onchange="gruppe('${esc(k)}',this.checked)">alle ${esc(k=='BugFix'?'Bugfixes':k)}</label></summary>`+bl.map(buendelHtml).join('')+kat[k].filter(m=>!inB.has(m.id)).map(m=>{const auf=modAuf(m);
   const altW=wahl.includes(m.id)?null:S.mods.find(o=>o.veraltet&&o.name==m.name&&wahl.includes(o.id));   // 06.12. (Nutzer): gewaehlte aeltere Fassung sichtbar machen
   return `<div class="mod${auf?' auf':''}"><input type="checkbox" ${wahl.includes(m.id)?'checked':''} ${altW?'data-teil="1" title="Gewählt ist die ältere Fassung '+esc(altW.version)+' (siehe Auswahl rechts). Klick wählt die neueste Fassung."':''} onchange="setze('${esc(m.id)}',this.checked)">
    <div><div class="modkopf" onclick="modToggle('${esc(m.id)}')" title="${auf?'Beschreibung einklappen':'Beschreibung zeigen'}"><span class="pfeil">▸</span><span class="name">${esc(m.name)}</span> <span class="klein">${esc(m.version)}</span>${altW?' <span class="klein" style="color:#d9822b" title="'+esc(altW.id)+'">gewählt: ältere Fassung '+esc(altW.version)+'</span>':''}${(m.anhaengsel||[]).length?' <span class="klein" title="Wird automatisch mit eingebaut">+ '+esc(m.anhaengsel.join(', '))+'</span>':''}${(m.einstellungen_def||[]).length?' <span class="klein" title="Hat Einstellungen">⚙</span>':''}</div>
    ${auf?`<div>${esc(m.beschreibung)}</div>${einstHtml(m)}<div class="klein"><span>${esc(txt(m.aenderungen+' Änderungen'+(m.dateien?', '+m.dateien+' Dateien':'')+(m.uebersprungen?', '+m.uebersprungen+' passen nicht auf Steam (übersprungen)':'')))}</span> · <span>${esc(txt(m.herkunft))}</span>${m.lizenz?' · <span>'+esc(txt(m.lizenz))+'</span>':''}</div>`:''}</div>
    <span class="ampel ${esc(m.mp)}" title="${esc(m.mp_beleg)}">MP: ${esc(mpTxt(m.mp))}</span></div>`}).join('')+'</details>'}).join('');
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
 return `<div class="mod buendel${auf?' auf':''}"><input type="checkbox" ${alle?'checked':''} ${teil?'data-teil="1"':''} title="${teil?n+' '+txt('von')+' '+x.ms.length+' '+txt('gewählt – Klick wählt alle'):'alle '+x.ms.length+' an/aus'}" onchange="buendelSetze('${esc(x.b.name)}',this.checked)">
  <div><div class="modkopf" onclick="buendelToggle('${esc(x.b.name)}')" title="${auf?'einklappen':'einzelne Mods zeigen'}"><span class="pfeil">▸</span><span class="name">${esc(x.b.name)}</span> <span class="klein">${x.ms.length} Mods${teil?' · '+n+' gewählt':''}</span></div>
  <div class="klein">${esc(x.b.text)}</div>${auf?'<div class="mitglieder">'+x.ms.map(m=>`<label class="klein" title="${esc(m.beschreibung)}"><input type="checkbox" ${wahl.includes(m.id)?'checked':''} onchange="setze('${esc(m.id)}',this.checked)"> ${esc(m.name)} <span class="klein">${esc(m.version)}</span></label>`).join('')+'</div>':''}</div>
  <span class="ampel ${esc(mp.length==1?mp[0]:'gemischt')}" title="${esc(mp.map(mpTxt).join(', '))}">MP: ${esc(mp.length==1?mpTxt(mp[0]):txt('gemischt'))}</span></div>`}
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
/* 20.12. (Nutzer): beim ersten Start (noch kein gemerkter Klappzustand) sind alle Gruppen zu - übersichtlicher; danach gilt der gemerkte Zustand */
let KAT_NEU=(()=>{try{return localStorage.getItem('dre_kat_zu')===null}catch(e){return false}})();
function katZu(k){if(KAT_NEU&&!KAT_ZU.has(k)){KAT_ZU.add(k);lsSchreiben('dre_kat_zu',KAT_ZU)}return KAT_ZU.has(k)}
function katToggle(d){KAT_NEU=false;const k=d.dataset.kat;if(d.open)KAT_ZU.delete(k);else KAT_ZU.add(k);lsSchreiben('dre_kat_zu',KAT_ZU)}
function alleKat(auf){KAT_NEU=false;document.querySelectorAll('details.kat').forEach(d=>{d.open=auf;if(auf)KAT_ZU.delete(d.dataset.kat);else KAT_ZU.add(d.dataset.kat)});lsSchreiben('dre_kat_zu',KAT_ZU)}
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
  (nf?nf+' von '+r.dateien.length+' Dateien noch nicht eingebaut':'<span class="ok">Alles eingebaut ('+r.dateien.length+' Dateien)</span>')+` · Prüfsumme <span class="summe">${r.pruefsumme}</span><br>`+((r.warnungen||[]).length?'<span class="fehler">Hinweise: '+r.warnungen.map(esc).join('<br>')+'</span><br>':'')+r.dateien.map(d=>`<span class="${d.passt?'ok':'fehler'}">${d.passt?'✓ eingebaut':'○ noch nicht'}</span> ${esc(d.datei)}`).join('<br>'):'<span class="fehler">'+esc(r.fehler)+'</span>'+fremdFehler(r)}
/* 11.11.: Rückfrage auf der Seite statt confirm() – Firefox kann Dialoge einer Seite still unterdrücken (dann tat „Anwenden“ nichts) */
function doppeltMeldung(){const d=doppelte();if(!d.length)return false;$('erg').innerHTML='<span class="fehler">Zwei Fassungen derselben Mod gewählt – bitte je eine abwählen: '+esc(d.map(x=>x.join(' + ')).join('; '))+'</span>';return true}
function anwenden(){if(doppeltMeldung())return;{const vf=vorausFehler();if(vf.length){$('erg').innerHTML='<span class="fehler">Voraussetzungen fehlen oder falsche Reihenfolge: '+esc(vf.join('; '))+'</span>';return}}$('anwfrage').style.display='flex';$('anwfrage_ja').focus()}
function anwendenNein(){$('anwfrage').style.display='none'}
function aktuellerPackName(){return (ANSICHT=='einfach'&&einfachOK()&&einfachPasst())?einfachPackName(einfachAus(S.einfach,wahl)):($('packname').value||'eigene Auswahl')}
/* 16.12. (Plan 14, Nutzer: erster Einbau auf dem Laptop >5 min ohne Anzeige): Fortschrittsbalken. Jedes .fbalken auf der Seite zeigt
   den Stand von /api/fortschritt (Assistent, Mods-Reiter „Anwenden“, „Übernehmen und anwenden“ eines Host-Packs). */
let FB_T=null,FB_N=0;const FB_TXT={vorbereiten:'Bereite vor …',pruefen:'Prüfe die Spieldateien …',schreiben:'Schreibe Dateien',umwandeln:'Stelle Mod-Werte ein'};
function fbHtml(){return '<span class="fbalken"><progress></progress><small></small></span>'}
async function fbTick(){let f;try{f=await api('/api/fortschritt',{},{still:1})}catch(e){return}
 document.querySelectorAll('.fbalken').forEach(el=>{const p=el.querySelector('progress'),t=el.querySelector('small');if(!p||!t)return;
  if(f.n>0){p.max=f.n;p.value=f.i}else p.removeAttribute('value');
  t.textContent=f.schritt?txt(FB_TXT[f.schritt]||'…')+(f.n>0?' '+f.i+'/'+f.n:'')+(f.mod?' ('+f.mod+')':''):''})}
async function fbStart(){if(FB_N++==0){try{await api('/api/fortschritt',{neu:1},{still:1})}catch(e){}fbTick();FB_T=setInterval(fbTick,400)}}
function fbStop(){if(--FB_N<=0){FB_N=0;clearInterval(FB_T);FB_T=null}}
async function anwendenJa(){fbStart();try{return await anwendenJa0()}finally{fbStop()}}
async function anwendenJa0(){$('anwfrage').style.display='none';$('erg').innerHTML=esc(txt('Baue ein …'))+fbHtml();let r;
  try{r=await api('/api/anwenden',{mods:wahl,packname:aktuellerPackName(),einfach:ANSICHT=='einfach'?1:0})}
  catch(ex){$('erg').innerHTML='<span class="fehler">Keine Antwort vom Modmanager (läuft er noch?): '+esc(String(ex))+'</span>';return}
  const ng=r.ok?r.log.filter(l=>l.was!='schon richtig').length:0;
  $('erg').innerHTML=r.ok?`<span class="ok">Fertig eingebaut</span> (${ng} ${esc(txt('Dateien geändert'))}, ${r.log.length-ng} ${esc(txt('schon richtig'))}) · ${esc(txt('Prüfsumme'))} <span class="summe">${r.pruefsumme}</span>${(r.eigene&&r.eigene.length)?' · <span class="fehler">+ '+r.eigene.length+' eigene Mod(s)</span>':''}${(r.eigene_aus&&r.eigene_aus.length)?'<br><span class="fehler">Eigene Mods ausgelassen: '+esc(r.eigene_aus.map(x=>x.name+' ('+x.grund+')').join('; '))+'</span>':''}<pre>${r.log.map(l=>l.was+'  '+esc(l.datei)).join('\n')}</pre>`:'<span class="fehler">'+(r.spiel_laeuft?esc(txt(r.fehler)):esc(txt('Abbruch, nichts geändert:'))+' '+esc(r.fehler))+'</span>'+fremdFehler(r);
  S=await api('/api/stand');zeichne()}
new MutationObserver(()=>{const h=$('erg').innerHTML.split(/<br>|<pre>/)[0];if(h&&h!='–'&&!/fbalken/.test(h))toast(h,/class="fehler"/.test(h))}).observe($('erg'),{childList:true,subtree:true,characterData:true});
spracheStart();
/* C2 (Nutzer 10.12.): nach einem Absturz einmal fragen, ob ein Fehlerbericht gemacht werden soll */
/* C2 v2 (Nutzer 10.12. 15:10, Testliste 13): „Fehlerbericht senden“ direkt im Hinweis (packen + senden in einem Schritt, Ergebnis im Hinweis);
   „Nur erstellen“ wie bisher. Die Prüfung läuft jetzt auch von selbst: wenn Wiggles endet (spielLaeuftPruefen) und alle 30 s. */
async function absturzPruefen(){let a;try{a=await (await fetch('/api/absturz')).json()}catch(e){return}if(!a||!a.neu)return;const b=$('absturz');
 if(b.style.display!=='none'&&b.dataset.schl===a.schluessel&&b.dataset.tx===txt('Fehlerbericht senden?'))return;b.dataset.schl=a.schluessel;b.dataset.tx=txt('Fehlerbericht senden?');   /* v1.1.6: neu zeichnen, wenn die Uebersetzung erst nach dem ersten Zeichnen geladen war */
 b.innerHTML='<b>'+esc(txt('Wiggles ist zuletzt abgestürzt'))+'</b> <span class="klein">('+esc(a.zeit)+(a.adresse?', '+esc(a.adresse):'')+')</span> – '+esc(txt('Fehlerbericht senden?'))+
  ' <button class="haupt" id="abssend">'+esc(txt('Fehlerbericht senden'))+'</button> <button id="absja">'+esc(txt('Nur erstellen'))+'</button> <button id="absnein">'+esc(txt('Nein danke'))+'</button>'+
  '<div class="klein" id="absinfo" style="margin-top:4px">'+esc(txt('Der Bericht enthält die Protokolle (IP-Adressen und Rechnernamen unkenntlich), den Pack-Stand und den neuesten Spielstand und geht an den Fehler-Kanal der Entwickler (Discord) – ein eigenes Discord-Konto brauchst du dafür nicht.'))+'</div>';b.style.display='';
 const fertig=()=>api('/api/absturz_gesehen',{schluessel:a.schluessel},{still:1});
 $('absnein').onclick=()=>{fertig();b.style.display='none'};
 $('absja').onclick=async()=>{fertig();b.style.display='none';const n=$('bnotiz');if(n){n.value='Absturz '+a.zeile+'\n'+n.value;reiterZeigen('bericht');n.scrollIntoView({behavior:'smooth',block:'center'})}await berichtPacken()};
 $('abssend').onclick=async()=>{fertig();for(const x of b.querySelectorAll('button'))x.disabled=true;const i=$('absinfo');i.textContent=txt('Wird gepackt …');
  let r;try{r=await api('/api/bericht_packen',{spielstand:'',notiz:'Absturz '+a.zeile})}catch(e){r={ok:false,fehler:String(e)}}
  if(!r.ok){i.innerHTML='<span class="fehler">'+esc(r.fehler||'Fehler')+'</span>';return}
  i.textContent=txt('Wird gesendet …');let s2;try{s2=await api('/api/bericht_senden',{datei:r.datei})}catch(e){s2={ok:false,fehler:String(e)}}
  if(s2.ok){i.innerHTML='<span class="ok">'+esc(txt('Bericht gesendet – danke!'))+'</span>';setTimeout(()=>{b.style.display='none'},6000)}
  else i.innerHTML='<span class="fehler">'+esc(s2.fehler||'Fehler')+'</span> <span class="klein">'+esc(r.datei)+'</span>'}}
setInterval(()=>{if(!document.hidden)absturzPruefen()},30000);
/* Plan 1212 Punkt 6 (Nutzer 10.12.): Offene Spiele – Lobbys/laufende Partien der Hosts aus der Mitspieler-Liste (Hülle ab nacht123, UDP 12346) */
const OS_MODUS={DM:'Gefecht',CW:'Counter Wiggles',CTF:'Capture the Flag',Koop:'Koop-Kampagne','Lade-Lobby':'Spielstand laden'};
/* Schicht 11.12. (Plan 1312 Punkt 5, Entwurf A): Spielkarten, Filter als zwei Schaltflaechen (beide gleichzeitig moeglich, mit Anzahl),
   „Version übernehmen“ -> „Jetzt anwenden“ in derselben Karte; Freundesliste rechts (Online-Punkt = Huelle antwortet auf DRE?status). */
let OS_W={l:true,r:true},OS_GEHOLT={},OS_LETZT=null;try{OS_W=Object.assign(OS_W,JSON.parse(localStorage.getItem('dre_os')||'{}'))}catch(e){}
function osKnoepfe(){for(const[k,id]of[['l','oslobby'],['r','oslauf']]){const e=$(id);if(!e)continue;e.classList.toggle('an',!!OS_W[k]);e.setAttribute('aria-checked',OS_W[k]?'true':'false')}} /* 16.12. (Nutzer): An/Aus-Flaeche; 21.12. (B1): nur noch Rahmenfarbe */
function osUmschalten(k){OS_W[k]=!OS_W[k];localStorage.setItem('dre_os',JSON.stringify(OS_W));osKnoepfe();if(OS_LETZT)osZeichnen(OS_LETZT)}
osKnoepfe();
function osKarte(k,n){k=String(k||'');if(!k||k=='?'||k=='none')return txt('Karte noch nicht gewählt');if(n&&k!='generiert')return String(n);   /* 16.12.: Name aus der Kartendatei (W3074) */   /* W2739: Hülle meldet ? solange keine Karte gewählt ist */
 if(k=='generiert')return txt('Zufallskarte');return k.replace(/\.tcl$/,'').replace(/^multi_/,'').replace(/^(dm|cw|ctf|koop)_/,'').replace(/^dre_/,'').replace(/_/g,' ')}
async function osLaden(){let r;try{r=await api('/api/offene_spiele',{},{still:1})}catch(e){return}if(!r||!r.ok)return;OS_LETZT=r;osZeichnen(r);freundeZeichnen()}
function osZeichnen(r){const b=$('osliste');const alle=r.spiele||[];const nl=alle.filter(s=>s.zustand=='lobby').length,nr=alle.filter(s=>s.zustand=='laeuft').length;
 $('osn_l').textContent=nl;$('osn_r').textContent=nr;
 const z=alle.filter(s=>(s.zustand=='lobby'&&OS_W.l)||(s.zustand=='laeuft'&&OS_W.r));nZahl('n_mp',nl+nr);
 if(!z.length){b.textContent=alle.length?txt('Alle offenen Spiele sind ausgeblendet (Schalter oben auf AN stellen).'):(r.gefragt?txt('Keine offenen Spiele')+' ('+r.antworten+' '+txt('Hosts antworten')+')':txt('Keine offenen Spiele im Heimnetz. Für Spiele übers Internet rechts Freunde eintragen.'));return}
 b.innerHTML=z.map(s=>{const offen=s.zustand=='lobby';const sp=(s.spieler||[]).map(n=>esc(/^KI\d*$/.test(n)?n.replace('KI',txt('KI')):n)).join(', ');
  const plak=offen?'<span class="plak offen">'+esc(txt('Lobby offen'))+'</span>':'<span class="plak laeuft">'+esc(txt('läuft seit'))+' '+Math.max(1,Math.round((s.seit||0)/60))+' min</span>';
  const chips=['👥 '+(s.belegt||0)+' / '+(s.plaetze||'?')+(sp?' – '+sp:'')];
  if(s.friedenswand>=0)chips.push(txt('Friedenswand')+' '+s.friedenswand+' min');if(s.volle_sicht!==undefined)chips.push(txt('Volle Sicht')+' '+txt(s.volle_sicht?'erlaubt':'aus'));
  const ip=esc(s.ip);let fuss;
  if(s.gleich)fuss='<span class="ok">✔ '+esc(txt('gleicher Stand'))+' · '+esc(s.pack||'?')+'</span>'+(offen?'<span class="rechts">'+esc(txt('Beitreten im Spiel'))+' → '+(SPR=='de'||!SPR?'„':'“')+'Join '+esc(s.host||'')+(SPR=='de'||!SPR?'“':'”')+'</span>':'');
  else fuss='<span class="fehler">'+esc(txt('andere Mods'))+' ('+esc(s.pack||'?')+')</span><button class="haupt" style="margin-left:auto" onclick="osUebernehmen(\''+ip+'\')" title="'+esc(txt('Holt die Mod-Auswahl des Hosts und baut sie ein (Wiggles muss dafür beendet sein)'))+'">'+esc(txt('Übernehmen und anwenden'))+'</button>';
  if(OS_MELD[s.ip])fuss+='<div id="osa_'+ip.replace(/\./g,'_')+'" class="klein" style="flex-basis:100%">'+OS_MELD[s.ip]+'</div>';
  return '<div class="oskarte'+(offen?' offen':'')+'"><div class="kopf"><span class="host">'+esc(s.host||s.name_liste||s.ip)+'</span><span class="abz" title="'+esc(s.ip+((s.auch||[]).length?' / '+s.auch.join(', '):''))+'">'+esc(txt(s.heimnetz?'Heimnetz':'Internet'))+'</span>'+plak+'</div>'+
   '<div class="modus">'+esc(txt(OS_MODUS[s.modus]||s.modus||''))+(s.karte?' · <b>'+esc(osKarte(s.karte,s.karte_name))+'</b>':'')+'</div><div class="chips">'+chips.map(c=>'<span class="chip">'+esc(c)+'</span>').join('')+'</div>'+
   '<div class="fuss">'+fuss+'</div></div>'}).join('')}
const OS_MELD={};   /* 11.12. abends: Stand von „Übernehmen und anwenden“ je Host (überlebt das Neuzeichnen alle 10 s) */
async function osUebernehmen(ip){const r=await api('/api/host_packcode',{ip:ip});if(!r||!r.ok){alert(txt(r&&r.fehler||'Fehler'));return}
 const st={set innerHTML(h){OS_MELD[ip]=h;if(OS_LETZT)osZeichnen(OS_LETZT)}};
 const s=((OS_LETZT&&OS_LETZT.spiele)||[]).find(x=>x.ip==ip),nm=s&&(s.host||s.name_liste);   /* 13.12.: Name für die Sicherung „vor Übernahme von …“ */
 if(await uebernehmenUndAnwenden(r.code,st,nm?nm+' ('+ip+')':ip))_os_cache_weg()}
function _os_cache_weg(){setTimeout(osLaden,1500)}
/* Freundesliste = diggles_re_hosts.txt (Zeilen "Adresse # Name"); das versteckte Feld #hosts bleibt das Datenmodell (beitreten, Verbindung pruefen) */
function frZeilen(){return $('hosts').value.split('\n').map(x=>x.trim()).filter(x=>x)}
function frEintraege(){return frZeilen().map((z,i)=>{const roh=z.split('#')[0].trim(),nm=z.includes('#')?z.slice(z.indexOf('#')+1).trim():'';return {i,z,adr:roh.replace(/^extern=/,'').split(/\s+/)[0],name:nm,aus:roh.startsWith('lokal=')||z.startsWith('#')}}).filter(e=>!e.aus&&e.adr)}
/* 12.12. (Nutzer, Entwurf F1): Freundesliste - Spielername kommt von der Hülle des Freundes (ab nacht127g auch im Hauptmenü), wird gemerkt */
function frFarbe(t){let h=0;for(const c of String(t))h=(h*31+c.charCodeAt(0))>>>0;return 'hsl('+(h%360)+',62%,68%)'}
function frAv(n,kl){n=String(n||'?');return '<span class="av" style="background:'+frFarbe(n)+'">'+esc((n.match(/[A-Za-z0-9ÄÖÜäöü]/)||['?'])[0].toUpperCase())+'<i class="'+kl+'"></i></span>'}
function frZeit(t){if(!t)return txt('noch nie gesehen');const d=new Date(t*1000),h=new Date(),g=new Date(h-864e5),u=d.toLocaleTimeString(spLoc(),{hour:'2-digit',minute:'2-digit'});
 return txt('zuletzt gesehen')+' '+(d.toDateString()==h.toDateString()?txt('heute')+' '+u:d.toDateString()==g.toDateString()?txt('gestern')+' '+u:d.toLocaleDateString(spLoc())+' '+u)}
function frStatus(a){if(!a)return {kl:'',t:'',on:0};const st=a.summe?(a.gleich?' · <span class="gl">✔ '+esc(txt('gleicher Stand'))+'</span>':' · <span class="warn">⚠ '+esc(txt('anderer Stand'))+(a.pack?' ('+esc(a.pack)+')':'')+'</span>'):'';
 if(a.zustand=='lobby')return {kl:'lob',zs:'lob',t:esc(txt('hostet eine Lobby'))+(a.karte?' · '+esc(osKarte(a.karte,a.karte_name)):'')+(a.plaetze?' · <span style="white-space:nowrap">'+(a.belegt|0)+'/'+(a.plaetze|0)+' '+esc(SPR=='en'?'players':SPR=='pl'?'graczy':'Spieler')+'</span>':'')+st,on:2};
 if(a.zustand=='laeuft')return {kl:'spiel',t:esc(txt('spielt als Host'))+(a.seit?' · '+esc(txt('seit'))+' '+Math.round(a.seit/60)+' min':'')+st,on:1};
 if(a.gast==2)return {kl:'spiel',t:esc(txt('spielt als Mitspieler'))+st,on:1};if(a.gast==1)return {kl:'spiel',t:esc(txt('in einer Lobby (Mitspieler)'))+st,on:1};
 return {kl:'on',t:esc(txt('Wiggles läuft · im Menü'))+st,on:1}}
let FR_MENUE=-1;
/* 16.12. (Plan 17c, Hotspot-Test): woran ein Freund online erkannt wurde - Heimnetz (private Adresse), Tailscale (100.64/10), VPN (Radmin 26., Hamachi 25.) */
function frWeg(a){const p=String((a&&a.ip)||'').split('.').map(Number);if(a&&a.heimnetz)return txt('über Heimnetz');if(p[0]==100&&p[1]>=64&&p[1]<128)return txt('über Tailscale');if(p[0]==26||p[0]==25)return txt('über VPN');return txt('über Internet')}
function freundeZeichnen(){const f=$('freunde');if(!f)return;const ant=(OS_LETZT&&OS_LETZT.antwortende)||[],ges=(OS_LETZT&&OS_LETZT.gesehen)||{};const E=frEintraege();
 const L=E.map(e=>{const a=ant.find(x=>x.ip==e.adr||(x.auch||[]).includes(e.adr));const g=ges[e.adr]||{};const sp=(a&&a.name)||(a&&a.host)||g.name||'';const s=frStatus(a);return {e,a,g,sp,s,anzeige:sp||e.name||e.adr}});
 L.sort((x,y)=>(y.s.on-x.s.on)||x.anzeige.localeCompare(y.anzeige));
 const zeile=x=>{const e=x.e,a=x.a;const nick=e.name&&x.sp&&e.name!=x.sp?'<small>('+esc(txt('von dir:'))+' „'+esc(e.name)+'“)</small>':'';
  const zs=a?'<div class="zs '+(x.s.zs||'')+'">'+x.s.t+' · <span class="weg">'+esc(frWeg(a))+'</span></div>':'<div class="zs">'+esc(txt('offline'))+' · '+esc(frZeit(x.g.zeit))+'</div>';
  return '<div class="fl'+(a?'':' off')+'" title="'+esc(e.adr)+'">'+frAv(x.anzeige,a?x.s.kl:'')+'<div style="min-width:0"><div class="nm">'+esc(x.anzeige)+nick+'</div>'+zs+'</div><div class="rechts">'+
  (a&&a.zustand=='lobby'?'<button class="haupt" onclick="frBeitreten(\''+esc(e.adr)+'\')" title="'+esc(txt('Diggles muss im Hauptmenü stehen: sucht genau diesen Host, tritt bei und meldet sich bereit'))+'">'+esc(txt('Beitreten'))+'</button>':'')+
  '<button class="mehr" onclick="event.stopPropagation();FR_MENUE=FR_MENUE=='+e.i+'?-1:'+e.i+';freundeZeichnen()" title="'+esc(txt('Spitzname, Adresse, Verbindung, Entfernen'))+'">⋯</button>'+
  (FR_MENUE==e.i?'<div class="flmenue" onclick="event.stopPropagation()"><button onclick="frSpitzname('+e.i+')">✎ '+esc(txt('Spitzname geben'))+'</button><button onclick="frKopieren(\''+esc(e.adr)+'\',this)">⧉ '+esc(txt('Adresse kopieren'))+' ('+esc(e.adr)+')</button><button onclick="FR_MENUE=-1;verbindungPruefen()">⇄ '+esc(txt('Verbindung prüfen'))+'</button><button class="rot" onclick="FR_MENUE=-1;freundWeg('+e.i+')">✕ '+esc(txt('Entfernen'))+'</button></div>':'')+'</div></div>'};
 const on=L.filter(x=>x.a),off=L.filter(x=>!x.a);
 $('fr_zahl').textContent=E.length?on.length+' '+txt('online')+' · '+off.length+' '+txt('offline'):'';
 f.innerHTML=E.length?(on.length?'<div class="fl-gr">'+esc(txt('Online'))+' — '+on.length+'</div>'+on.map(zeile).join(''):'')+(off.length?'<div class="fl-gr">'+esc(txt('Offline'))+' — '+off.length+'</div>'+off.map(zeile).join(''):'')
  :'<div class="klein" style="margin-top:10px">'+esc(txt('Noch keine Freunde eingetragen – „＋ Freund hinzufügen“ oder unten aus dem Heimnetz übernehmen.'))+'</div>';
 const neu=ant.filter(a=>!a.in_liste&&(a.name||(a.zustand&&a.zustand!='keins')));const gf=$('fr_gefunden');
 gf.innerHTML=neu.length?'<div class="fl-gr">'+esc(txt('Im Netz gefunden'))+'</div>'+neu.map(a=>{const s=frStatus(a),n=a.name||a.host||a.ip;return '<div class="fl vor">'+frAv(n,s.kl)+'<div style="min-width:0"><div class="nm">'+esc(n)+'</div><div class="zs '+(s.zs||'')+'">'+esc(a.heimnetz?txt('Heimnetz'):a.ip)+' · '+s.t+'</div></div><div class="rechts"><button onclick="freundDazu(\''+esc(a.ip)+'\',\'\')">＋ '+esc(txt('hinzufügen'))+'</button></div></div>'}).join(''):''}
document.addEventListener('click',()=>{if(FR_MENUE>=0){FR_MENUE=-1;freundeZeichnen()}});
function frFormular(){const f=$('fr_form'),auf=f.style.display=='none';f.style.display=auf?'flex':'none';$('fr_neu_knopf').textContent=auf?'✕ '+txt('Abbrechen'):'＋ '+txt('Freund hinzufügen');if(auf)$('fr_adr').focus()}
async function frSpitzname(i){FR_MENUE=-1;const z=frZeilen(),l=z[i]||'',alt=l.includes('#')?l.slice(l.indexOf('#')+1).trim():'';const n=prompt(txt('Eigener Spitzname für diesen Freund (leer = Spielername verwenden):'),alt);if(n===null){freundeZeichnen();return}
 const roh=l.split('#')[0].trim(),nn=n.replace(/[^\p{L}\p{N}._\- ]/gu,'').trim();   /* Review 12.12.: nur Zeichen, die /api/hosts annimmt */z[i]=roh+(nn?' # '+nn:'');$('hosts').value=z.join('\n');await freundeSpeichern()}
function frKopieren(t,b){FR_MENUE=-1;   /* W2747: Menü danach schließen (vorher blieb es bis zum nächsten Neuzeichnen offen) */
 if(!navigator.clipboard){prompt(txt('Adresse:'),t);freundeZeichnen();return}
 navigator.clipboard.writeText(t).then(()=>{b.textContent='✔ '+txt('kopiert');setTimeout(freundeZeichnen,900)},()=>{prompt(txt('Adresse:'),t);freundeZeichnen()})}
function adrKopieren(b){const n=NETZ||{};const t=(n.tailscale&&n.tailscale.ich)||((n.vpn||[])[0]||{}).ip||(n.heimnetz||[])[0]||'';if(!t)return;navigator.clipboard&&navigator.clipboard.writeText(t).then(()=>{const a=b.textContent;b.textContent='✔ '+t;setTimeout(()=>b.textContent=a,2500)},()=>prompt(txt('Adresse:'),t))}
async function freundeSpeichern(){S=await api('/api/hosts',{text:$('hosts').value});zeichne();_os_cache_weg()}
async function freundDazu(adr,name){adr=(adr||$('fr_adr').value).trim();name=(name!==undefined?name:$('fr_name').value).trim().replace(/#/g,'');if(!adr)return;
 if(!/^[A-Za-z0-9.\-]+$/.test(adr)){alert(txt('Bitte nur die Adresse eintragen (z. B. 192.168.1.20 oder ein Rechnername).'));return}
 const z=frZeilen();if(z.some(l=>l.split('#')[0].trim().replace(/^extern=/,'').split(/\s+/)[0]===adr)){$('fr_adr').value='';return}
 z.push(adr+(name?' # '+name:''));$('hosts').value=z.join('\n');$('fr_adr').value='';$('fr_name').value='';await freundeSpeichern();if($('fr_form')&&$('fr_form').style.display!='none')frFormular()}
async function freundWeg(i){const z=frZeilen();if(!confirm(txt('Aus der Liste entfernen?')+'\n'+z[i]))return;z.splice(i,1);$('hosts').value=z.join('\n');await freundeSpeichern()}
async function frBeitreten(adr){$('btstand').textContent=txt('Beitreten zu')+' '+adr+' …';const r=await api('/api/beitreten',{ziel:adr});$('btstand').textContent=(r.ok?'':txt('Kein Kontakt zum Spiel (läuft Diggles im Hauptmenü?)')+' ')+(r.stand||r.erg||'')}
function anleitungZeigen(){const a=$('anleitung');uebersetzen(a);a.style.display='flex'}
setInterval(()=>{if(!document.hidden)osLaden()},10000);osLaden();document.addEventListener('visibilitychange',()=>{if(!document.hidden)osLaden()});   /* W2748: beim Zurückkommen sofort auffrischen */
absturzPruefen();einbauPruefen();
/* C4 (Nutzer 10.12.): Host-Stand übernehmen – die Hülle legt den Pack-Code des Hosts beim Beitritt ab (nur wenn der Stand anders ist) */
/* 13.12. (Nutzer, Hülle ab nacht127s): Der Host schickt den Code bei jedem Beitritt, mit seinen Parteien. Pack anders -> wie bisher „Übernehmen
   und anwenden“ (die Parteien kommen mit); nur die Parteien anders -> „Übernehmen“ schreibt nur die Parteien (kein Anwenden, auch bei laufendem
   Wiggles). Vor jeder Übernahme sichert die Seite den eigenen Stand unter „Meine Zustände“ (automatisch, höchstens 5). */
/* 13.12. abends (Hülle 128h): Editor-Karte des Hosts übernehmen (fehlt hier oder ist anders) */
let HK_ZEIT=0;async function hostKartePruefen(){let r;try{r=await api('/api/host_karte',{},{still:1})}catch(e){return}const b=$('hostkarte');if(!b||!r||!r.neu||r.zeit==HK_ZEIT)return;HK_ZEIT=r.zeit;
 b.innerHTML='<b>'+esc(txt(r.vorhanden?'Der Host spielt eine andere Fassung deiner Karte':'Der Host spielt eine Karte, die hier fehlt'))+'</b> <span class="klein">(„'+esc(r.titel)+'“)</span> – '+esc(txt('übernehmen? Danach die Lobby kurz verlassen und neu beitreten.'))+
  ' <button class="haupt" id="hkja" title="'+esc(txt('Die Karte wird wie beim Import geprüft und neu geschrieben (nur Inhalt aus dem Karteneditor). Eine eigene gleichnamige Karte wird vorher gesichert.'))+'">'+esc(txt('Karte übernehmen'))+'</button> <button id="hknein">'+esc(txt('Nein danke'))+'</button> <span id="hkst" class="klein"></span>';
 b.style.display='';
 $('hknein').onclick=()=>{api('/api/host_karte_gesehen',{zeit:r.zeit},{still:1});b.style.display='none'};
 $('hkja').onclick=async()=>{const k=$('hkja');k.disabled=true;let u=null;try{u=await api('/api/host_karte_uebernehmen',{})}catch(e){}
  if(u&&u.ok){$('hkst').innerHTML='<span class="ok">'+esc(txt('Karte übernommen:'))+' '+esc(u.titel)+'</span>'+(u.genau?'':' '+esc(txt('(vom Editor neu geschrieben)')));k.remove();$('hknein').textContent=txt('Schließen');$('hknein').onclick=()=>{b.style.display='none'}}
  else{k.disabled=false;$('hkst').innerHTML='<span class="fehler">'+esc(u&&u.fehler||txt('Fehler'))+'</span>'}}}
let HP_ZEIT=0;async function hostPackPruefen(){let r;try{r=await api('/api/host_pack',{},{still:1})}catch(e){return}const b=$('hostpack');if(!r||!r.neu||r.zeit==HP_ZEIT)return;HP_ZEIT=r.zeit;
 const nurP=r.pack_anders===false&&!!r.parteien_anders,wer=r.host||'';
 const weg=()=>{api('/api/host_pack_gesehen',{zeit:r.zeit,was:nurP?'parteien':'beide'});b.style.display='none'};
 const nein='<button id="hpnein" title="'+esc(txt(nurP?'Eigene Partei-Einstellungen behalten (fragt beim nächsten Beitritt wieder)':'Eigenen Stand behalten (fragt beim nächsten Beitritt wieder)'))+'">'+esc(txt('Nein danke'))+'</button> <span id="hpst" class="klein"></span>';
 if(nurP)b.innerHTML='<b>'+esc(txt('Der Host nutzt andere Partei-Einstellungen'))+'</b>'+(wer?' <span class="klein">('+esc(wer)+')</span>':'')+' – '+
  esc(txt('übernehmen? Ohne Anwenden und ohne Neustart – geht auch, während Wiggles läuft.'))+' <button class="haupt" id="hpja" title="'+esc(txt('Schreibt die Partei-Einstellungen des Hosts (Startbedingungen und KI je Lobby-Platz). Vorher wird der eigene Stand unter „Meine Zustände“ gesichert.'))+'">'+esc(txt('Übernehmen'))+'</button> '+nein;
 else b.innerHTML='<b>'+esc(txt('Der Host nutzt einen anderen Stand'))+'</b> <span class="klein">(„'+esc(r.name)+'“ · '+esc((r.summe||'?').slice(0,8))+(wer?' · '+esc(wer):'')+')</span> – '+
  (r.fehlt&&r.fehlt.length?'<span class="fehler">'+esc(txt('Hier fehlen Mods – bitte Diggles United aktualisieren (Reiter „Einstellungen“ → „Nach Update suchen“).'))+'</span> ':esc(txt('übernehmen und anwenden? Wiggles muss dafür beendet sein.'))+(r.parteien_anders?' '+esc(txt('Die Partei-Einstellungen des Hosts kommen mit.')):'')+' <button class="haupt" id="hpja" title="'+esc(txt('Mod-Auswahl, Mod-Einstellungen und Partei-Einstellungen des Hosts übernehmen und einbauen. Vorher wird der eigene Stand unter „Meine Zustände“ gesichert.'))+'">'+esc(txt('Übernehmen und anwenden'))+'</button> ')+nein;
 b.style.display='';
 $('hpnein').onclick=weg;
 /* 11.12. abends (Nutzer): ein Schritt statt „Übernehmen“ + „Anwenden“; läuft Wiggles noch, bleibt die Meldung mit dem Hinweis offen */
 if($('hpja'))$('hpja').onclick=async()=>{const k=$('hpja');k.disabled=true;const ok=nurP?await hostParteienUebernehmen(r.code,$('hpst'),wer):await uebernehmenUndAnwenden(r.code,$('hpst'),wer);
  if(ok){api('/api/host_pack_gesehen',{zeit:r.zeit,was:'beide'},{still:1});k.remove();$('hpnein').textContent=txt('Schließen');$('hpnein').title='';$('hpnein').onclick=()=>{b.style.display='none'}}else k.disabled=false}}
/* 13.12.: nur die Parteien des Hosts schreiben (Datei diggles_re_parteien.txt; wirkt beim nächsten Spielstart als Host, kein Anwenden) */
async function hostParteienUebernehmen(code,st,wer){const zeig=h=>{if(st)st.innerHTML=h};
 zeig(esc(txt('Sichere den eigenen Stand …'))+fbHtml());if(!await zustandSicherung(wer)){zeig('');return false}
 let r=null;try{r=await api('/api/host_parteien_uebernehmen',{code:code})}catch(e){}
 if(!r||!r.ok){zeig('<span class="fehler">'+esc(txt((r&&r.fehler)||'Fehler'))+'</span>');return false}
 S=r;zeichne();zeig('<span class="ok">✔ '+esc(txt('Partei-Einstellungen des Hosts übernommen. Der eigene Stand ist unter „Meine Zustände“ gesichert.'))+'</span>');return true}
/* Übernehmen + Anwenden in einem Schritt (Meldung oben und Spielkarten). st = Element für den Stand; Rückgabe true = eingebaut */
let UA_WARTET=null;
async function uebernehmenUndAnwenden(code,st,wer){fbStart();try{return await uebernehmenUndAnwenden0(code,st,wer)}finally{fbStop()}}   /* 16.12. Plan 14 */
async function uebernehmenUndAnwenden0(code,st,wer){const zeig=h=>{if(st)st.innerHTML=h};UA_WARTET=null;
 let lauf=false;try{const j=await api('/api/spiel_laeuft',{},{still:1});lauf=j.laeuft===true}catch(e){}
 if(lauf){UA_WARTET=st;zeig('<span class="fehler">'+esc(txt('Wiggles läuft noch – bitte Wiggles beenden und dann noch einmal klicken.'))+'</span>');return false}
 zeig(esc(txt('Sichere den eigenen Stand …'))+fbHtml());if(!await zustandSicherung(wer)){zeig('');return false}   /* 13.12.: eigener Stand unter „Meine Zustände“ */
 zeig(esc(txt('Übernehme …'))+fbHtml());$('pceinfeld').value=code;
 if(!await packCodeEin({parteien:true,spiel:false})){   /* 13.12.: Parteien des Hosts mit, PC-eigene Spiel-Schalter nicht */zeig('<span class="fehler">'+esc(txt('Übernehmen fehlgeschlagen'))+'</span> '+$('pcinfo').innerHTML);return false}
 if(doppeltMeldung()){zeig($('erg').innerHTML);return false}
 {const vf=vorausFehler();if(vf.length){zeig('<span class="fehler">'+esc(txt('Voraussetzungen fehlen oder falsche Reihenfolge'))+': '+esc(vf.join('; '))+'</span>');return false}}
 zeig(esc(txt('Baue ein …'))+fbHtml());await anwendenJa();const h=$('erg').innerHTML.split('<pre>')[0];const ok=/class="ok"/.test(h);
 zeig(ok?'<span class="ok">✔ '+esc(txt('Übernommen und angewendet – Wiggles jetzt starten.'))+'</span> '+h.replace(/^<span class="ok">[^<]*<\/span>/,''):h);return ok}
/* 13.12. (Nutzer): „Meine Zustände“ (Reiter Mods, rechts) – Auswahl, Mod-Einstellungen und auf Wunsch Parteien unter eigenem Namen speichern,
   laden („Jetzt anwenden?“ in der Karte) und löschen. Server: /api/zustaende, /api/zustand_speichern|_laden|_loeschen|_sicherung (zustaende.json). */
let ZS=[];
function zq(t){return (SPR=='en'?'“':'„')+t+(SPR=='en'||SPR=='pl'?'”':'“')}
function zsFehler(f){f=String(f||'Fehler');const m=f.match(/^Diese Mods fehlen hier: (.*)$/);return m?txt('Diese Mods fehlen hier')+': '+m[1]:txt(f)}
async function zustaendeLaden(){try{const r=await api('/api/zustaende',{},{still:1});if(r&&r.ok){ZS=r.liste||[];zustaendeZeichnen()}}catch(e){}}
function zustaendeZeichnen(){const el=$('zsliste');if(!el)return;
 if(!ZS.length){el.innerHTML='<div class="klein">'+esc(txt('Noch keine Zustände gespeichert.'))+'</div>';return}
 el.innerHTML=ZS.map((z,i)=>'<div class="zs'+(z.auto?' auto':'')+'"><div class="zsk"><div class="zsn" title="'+esc(z.name)+(z.pack&&z.pack!=z.name?' – '+esc(txt('Pack'))+' '+esc(z.pack):'')+'">'+
  (z.auto?'<span class="zsauto" title="'+esc(txt('Automatische Sicherung vor einer Übernahme vom Host – die 5 neuesten bleiben, ältere werden automatisch gelöscht.'))+'">'+esc(txt('Sicherung'))+'</span> ':'')+esc(z.name)+'</div>'+
  '<div class="klein">'+esc(z.zeit||'')+' · <span class="summe" title="'+esc(txt('Prüfsumme'))+' '+esc(z.summe||'?')+'">'+esc((z.summe||'?').slice(0,8))+'</span>'+(z.mit_parteien?' · '+esc(txt('mit Parteien')):'')+'</div></div>'+
  '<button onclick="zustandLaden('+i+')" title="'+esc(txt('Auswahl und Mod-Einstellungen dieses Zustands setzen (bei „mit Parteien“ auch die Parteien und Spiel-Schalter). Danach fragt die Karte, ob jetzt angewendet werden soll.'))+'">'+esc(txt('Laden'))+'</button>'+
  '<button onclick="zustandLoeschen('+i+')" title="'+esc(txt('Diesen Zustand aus der Liste löschen (mit Rückfrage). Mods und Spiel bleiben unverändert.'))+'">'+esc(txt('Löschen'))+'</button></div>').join('')}
async function zustandSpeichern(ueb){const n=$('zsname').value.trim();
 if(!n){$('erg').innerHTML='<span class="fehler">'+esc(txt('Bitte einen Namen eingeben.'))+'</span>';$('zsname').focus();return}
 if(!wahl.length){$('erg').innerHTML='<span class="fehler">'+esc(txt('Die Auswahl ist leer – nichts zu speichern.'))+'</span>';return}
 let r;try{r=await api('/api/zustand_speichern',{name:n,mods:wahl,parteien:$('zspart').checked,pack:aktuellerPackName(),ueberschreiben:!!ueb})}catch(e){r={ok:false,fehler:String(e)}}
 if(r.existiert){if(confirm(txt('Einen Zustand mit diesem Namen gibt es schon. Überschreiben?')+'\n'+zq(n)))return zustandSpeichern(true);return}
 if(!r.ok){$('erg').innerHTML='<span class="fehler">'+esc(zsFehler(r.fehler))+'</span>';return}
 ZS=r.liste||[];zustaendeZeichnen();$('zsname').value='';
 $('erg').innerHTML='<span class="ok">'+esc(txt('Zustand gespeichert'))+': '+esc(zq(n))+'</span> · '+esc(txt('Prüfsumme'))+' <span class="summe">'+esc(r.zustand.summe||'?')+'</span>'+(r.zustand.mit_parteien?' · '+esc(txt('mit Parteien')):'')}
async function zustandLaden(i){const z=ZS[i];if(!z)return;$('zsfrage').style.display='none';
 let r;try{r=await api('/api/zustand_laden',{name:z.name})}catch(e){r={ok:false,fehler:String(e)}}
 if(!r.ok){$('erg').innerHTML='<span class="fehler">'+esc(txt('Laden fehlgeschlagen'))+': '+esc(zsFehler(r.fehler))+'</span>';return}
 S=r;wahl=r.wahl.slice();$('packname').value=r.name;packSel=r.name;zeichne();
 $('erg').innerHTML='<span class="ok">'+esc(txt('Zustand geladen'))+': '+esc(zq(z.name))+'</span>'+(r.umgewandelt.length?' · '+r.umgewandelt.length+' '+esc(txt('Mods mit neuen Einstellungen umgewandelt')):'')+(r.parteien_geschrieben?' · '+esc(txt('Parteien und Spiel-Schalter gesetzt')):'')+' · '+esc(txt('Prüfsumme nach dem Anwenden'))+' <span class="summe">'+esc(r.summe||'?')+'</span>';
 const b=$('zsfrage');b.innerHTML='<span style="flex-basis:100%">'+esc(txt('Zustand geladen. Jetzt anwenden? Wiggles muss dafür beendet sein.'))+'</span><button class="haupt" id="zsja" title="'+esc(txt('Die geladene Auswahl jetzt ins Spiel einbauen (wie „Anwenden“)'))+'">'+esc(txt('Jetzt anwenden'))+'</button><button id="zsnein" title="'+esc(txt('Nicht jetzt – „Anwenden“ geht auch später'))+'">'+esc(txt('Später'))+'</button><span id="zsst" class="klein" style="flex-basis:100%"></span>';b.style.display='flex';
 $('zsnein').onclick=()=>{b.style.display='none'};
 $('zsja').onclick=async()=>{const k=$('zsja');k.disabled=true;if(await zustandAnwenden($('zsst')))b.style.display='none';else k.disabled=false}}
async function zustandAnwenden(st){const zeig=h=>{if(st)st.innerHTML=h};UA_WARTET=null;
 let lauf=false;try{const j=await api('/api/spiel_laeuft',{},{still:1});lauf=j.laeuft===true}catch(e){}
 if(lauf){UA_WARTET=st;zeig('<span class="fehler">'+esc(txt('Wiggles läuft noch – bitte Wiggles beenden und dann noch einmal klicken.'))+'</span>');return false}
 if(doppeltMeldung()){zeig($('erg').innerHTML);return false}
 {const vf=vorausFehler();if(vf.length){zeig('<span class="fehler">'+esc(txt('Voraussetzungen fehlen oder falsche Reihenfolge'))+': '+esc(vf.join('; '))+'</span>');return false}}
 zeig(esc(txt('Baue ein …'))+fbHtml());await anwendenJa();const h=$('erg').innerHTML.split('<pre>')[0];const ok=/class="ok"/.test(h);zeig(h);return ok}
async function zustandLoeschen(i){const z=ZS[i];if(!z)return;if(!confirm(txt('Diesen Zustand löschen?')+'\n'+zq(z.name)))return;
 let r;try{r=await api('/api/zustand_loeschen',{name:z.name})}catch(e){r={ok:false,fehler:String(e)}}
 if(!r.ok){$('erg').innerHTML='<span class="fehler">'+esc(zsFehler(r.fehler))+'</span>';return}
 ZS=r.liste||[];zustaendeZeichnen();$('erg').innerHTML='<span class="ok">'+esc(txt('Zustand gelöscht'))+': '+esc(zq(z.name))+'</span>'}
/* vor jeder Übernahme vom Host: eigenen Stand sichern (Server nimmt die zuletzt angewendeten Mods, sonst die Auswahl hier). false = abbrechen */
async function zustandSicherung(wer){let r=null;try{r=await api('/api/zustand_sicherung',{titel:wer?txt('vor Übernahme von')+' '+wer:txt('vor Übernahme vom Host'),mods:wahl,pack:aktuellerPackName(),host:wer||''})}catch(e){}
 if(r&&r.ok){ZS=r.liste||[];zustaendeZeichnen();return true}
 return confirm(txt('Der eigene Stand konnte nicht gesichert werden. Trotzdem übernehmen?')+(r&&r.fehler?'\n'+zsFehler(r.fehler):''))}
/* C5 (Nutzer 10.12.): Einrichtungs-Assistent beim ersten Start – Sprache, Spielordner, Spielername, Release-Zustand + Anwenden, Spiel starten.
   Der Schritt steht in localStorage (der Sprachwechsel lädt die Seite neu). */
let ASSI=null;
function assiZeigen(n){localStorage.setItem('dre_assi',String(n));const b=$('assiinhalt');$('assi').style.display='flex';$('assischritt').textContent=txt('Schritt')+' '+n+' / 5';$('assizu').style.display=n>=5?'none':'';   /* 16.12. (W3066): auf der letzten Seite kein „Überspringen“ */
 if(n==1){$('assititel').textContent=txt('Willkommen bei Diggles United');b.innerHTML='<p>Sprache / Language / Język:</p><div class="reihe"><button class="haupt" onclick="assiSprache(\'de\')">Deutsch</button><button class="haupt" onclick="assiSprache(\'en\')">English</button><button class="haupt" onclick="assiSprache(\'pl\')">Polski</button></div>'}
 else if(n==2){$('assititel').textContent=txt('Spielordner');const g=(ASSI&&ASSI.gefunden)||[];
  b.innerHTML='<p>'+esc(txt('Wo ist Diggles installiert? (Ordner mit Diggles.exe und dem Unterordner data)'))+'</p>'+(g.length?g.map((x,i)=>'<label class="reihe"><input type="radio" name="assisp" value="'+esc(x.pfad)+'"'+(i?'':' checked')+'> '+esc(x.art)+': <span class="klein">'+esc(x.pfad)+'</span></label>').join(''):'<p class="klein">'+esc(txt('Nichts gefunden – bitte den Pfad eintragen.'))+'</p>')+
  '<label class="reihe"><input type="radio" name="assisp" value=""'+(g.length?'':' checked')+'> '+esc(txt('anderer Ordner:'))+' <input id="assipfad" style="flex:1" placeholder="C:\\...\\Diggles"> <button type="button" class="klein" onclick="ordnerDialog(\'assipfad\',this)">'+esc(txt('Durchsuchen …'))+'</button></label><div id="assipfad_meld" class="klein"></div><p class="klein">'+esc(txt('Tipp: In Steam Rechtsklick auf das Spiel → Verwalten → „Lokale Dateien durchsuchen“, dann den Pfad aus der Adresszeile kopieren und hier einfügen. GOG Galaxy: beim Spiel Einstellungen (Zahnrad) → Installation verwalten → Ordner anzeigen.'))+'</p><div class="reihe"><button class="haupt" onclick="assiOrdner()">'+esc(txt('Weiter'))+'</button></div><div id="assimeld" class="klein"></div>'}
 else if(n==3){$('assititel').textContent=txt('Spielername');b.innerHTML='<p>'+esc(txt('So heißt du in der Mehrspieler-Lobby:'))+'</p><div class="reihe"><input id="assiname" style="flex:1" maxlength="20" value="'+esc((S&&S.spielername)||'')+'"><button class="haupt" onclick="assiName()">'+esc(txt('Weiter'))+'</button></div>'}
 else if(n==4){$('assititel').textContent=txt('Mods einbauen');b.innerHTML='<p>'+esc(txt('Diggles United baut jetzt den empfohlenen Stand (Release-Zustand) ins Spiel ein. Wiggles muss dafür beendet sein.'))+'</p><p class="klein">'+esc(txt('Wichtig: Wurden in diesem Spiel schon andere Mods oder ein anderer Modmanager (z. B. DigglesModManager) benutzt, das Spiel vorher in den Originalzustand setzen: in Steam Rechtsklick auf Wiggles → Eigenschaften → Installierte Dateien → „Spieldateien auf Fehler überprüfen“ (GOG Galaxy: Einstellungen → Installation verwalten → Überprüfen/Reparieren) – oder das Spiel neu installieren.'))+'</p><div class="fremdwarn">'+fremdWarnHtml(S&&S.fremdreste)+'</div><div class="reihe"><button class="haupt" id="assiein" onclick="assiEinbauen()">'+esc(txt('Einbauen'))+'</button></div><div id="assimeld" class="klein"></div>'}
 else{$('assititel').textContent=txt('Fertig');b.innerHTML='<p>'+esc(txt('Alles eingerichtet. Viel Spaß!'))+'</p><p class="klein">'+esc(txt('Tipp: Verknüpfung mit Symbol auf dem Desktop und im Startmenü – von dort auch an die Taskleiste heftbar.'))+'</p><div class="reihe"><button onclick="this.disabled=true;verknuepfung(\'assivk\')">'+esc(txt('Diggles-United Verknüpfung anlegen'))+'</button></div><div id="assivk" class="klein" style="margin-bottom:8px"></div><div class="reihe"><button class="haupt" onclick="assiFertig();spielStarten()">'+esc(txt('Spiel starten'))+'</button><button onclick="assiFertig()">'+esc(txt('Schließen'))+'</button></div>'}}
async function assiSprache(l){await api('/api/sprache',{sprache:l});localStorage.setItem('dre_assi','2');location.href='/'}
async function assiOrdner(){const w=document.querySelector('input[name=assisp]:checked');const p=(w&&w.value)||$('assipfad').value.trim();if(!p)return;
 S=await api('/api/einstellungen',{spielordner:p});if(!S.spiel_ok){$('assimeld').innerHTML='<span class="fehler">'+esc(txt('Dort ist kein Diggles (Unterordner data fehlt).'))+'</span>';return}zeichne();assiZeigen(3)}
async function assiName(){const n=$('assiname').value.trim();if(n){$('spname')&&($('spname').value=n);S=await api('/api/spielername',{name:n});zeichne()}assiZeigen(4)}
async function assiEinbauen(){$('assiein').disabled=true;$('assimeld').innerHTML=esc(txt('Wird eingebaut …'))+fbHtml();const c0=window.confirm;window.confirm=()=>true;
 try{if(ANSICHT!='einfach')ansicht('einfach');await releaseZustand();await anwendenJa()}finally{window.confirm=c0}
 const ok=/class="ok"/.test($('erg').innerHTML);$('assimeld').innerHTML=$('erg').innerHTML.split('<pre>')[0];if(ok)setTimeout(()=>assiZeigen(5),1200);else $('assiein').disabled=false}
async function assiFertig(){localStorage.removeItem('dre_assi');$('assi').style.display='none';await api('/api/eingerichtet',{})}
async function assiStart(){const s=localStorage.getItem('dre_assi');try{ASSI=await api('/api/assistent',{})}catch(e){return}if(s){assiZeigen(+s||1);return}if(ASSI.zeigen)assiZeigen(1)}
setTimeout(assiStart,600);
/* C9 (Nutzer 10.12.): Letzte Partien – Werte aus dem Mod partie_statistik; „Als Bild kopieren“ zeichnet eine eigene Grafik (keine Spieltexturen) */
let PA=[],PAsel=0,PAi=0,PAjetzt=0;
const PTSP=[['zw','Zwerge'],['zwmax','Höchststand'],['geb','Geburten'],['tod','Tode'],['pst','Pilzstämme'],['eis','Eisenerz'],['gold','Golderz'],['kri','Kristallerz'],['baumax','Gebäude'],['erf','Erfindungen']];
function ptZeit(s){s=Math.round(s||0);const h=Math.floor(s/3600),m=Math.floor(s%3600/60);return (h?h+' h ':'')+m+' min'}
function ptName(x,p){const n=x.namen&&x.namen[String(p.partei)];if(n)return n+(p.partei==x.ich?' ('+txt('du')+')':'');return p.partei==x.ich?txt('Du'):txt('Spieler')+' '+(p.partei+1)}
function ptKopf(x){const d=new Date(x.id*1000);return d.toLocaleDateString(spLoc())+' '+d.toLocaleTimeString(spLoc(), {hour:'2-digit',minute:'2-digit'})+' · '+txt(x.mp?'Mehrspieler':'Allein')+' · '+txt('Spielzeit')+' '+ptZeit(x.spielzeit)+(PAjetzt-x.stand<30?' · '+txt('läuft'):'')}
async function partienAuf(){$('partienfenster').style.display='flex';sgLaden();await partienZeigen();clearInterval(PAi);PAi=setInterval(()=>{if(!document.hidden)partienZeigen()},10000)}
function partienZu(){$('partienfenster').style.display='none';clearInterval(PAi)}
/* 11.12. abends (Nutzer, Entwurf A): die letzten 3 Partien als Karten im Reiter Mehrspieler, ab der ersten Partie, alle 10 s neu */
async function partienKarten(){const b=$('pkarten');if(!b||document.hidden)return;let r;try{r=await (await fetch('/api/partien')).json()}catch(e){return}
 PA=r.partien||[];PAjetzt=r.jetzt||0;if(!PA.length){b.style.display='block';b.innerHTML=esc(txt('Noch keine Partie gezählt – nach deiner ersten Partie stehen hier die letzten drei.'));return}
 b.style.display='';b.innerHTML=PA.slice(0,3).map((x,i)=>{const d=new Date(x.id*1000);
  return '<div class="pkarte"><div class="pkopf"><b>'+esc(d.toLocaleDateString(spLoc())+' '+d.toLocaleTimeString(spLoc(),{hour:'2-digit',minute:'2-digit'}))+'</b>'+(PAjetzt-x.stand<30?'<span class="ok">'+esc(txt('läuft'))+'</span>':'')+'</div>'+
  '<div>'+esc(txt(x.mp?'Mehrspieler':'Allein'))+' · '+esc(txt('Spielzeit'))+' '+esc(ptZeit(x.spielzeit))+'</div>'+
  '<table><tr><th>'+esc(txt('Spieler'))+'</th><th>'+esc(txt('Zwerge'))+'</th><th>'+esc(txt('Tode'))+'</th><th>'+esc(txt('Gebäude'))+'</th><th>'+esc(txt('Erfindungen'))+'</th></tr>'+
  (x.spieler||[]).map(p=>'<tr><td>'+esc(ptName(x,p))+'</td><td>'+(p.zw|0)+'</td><td>'+(p.tod|0)+'</td><td>'+(p.baumax|0)+'</td><td>'+(p.erf|0)+'</td></tr>').join('')+'</table>'+
  '<div class="reihe"><button class="klein" onclick="PAsel='+i+';partieBild()">'+esc(txt('Als Bild kopieren'))+'</button><button class="klein" onclick="PAsel='+i+';partienAuf()">'+esc(txt('Alle Werte'))+'</button></div></div>'}).join('')}
setInterval(partienKarten,10000);setTimeout(partienKarten,300);
async function ordnerWahl(){const w=$('ordnerwahl');if(w.style.display!='none'){w.style.display='none';return}let a={};try{a=await api('/api/assistent',{},{still:1})}catch(e){}
 const g=(a.gefunden||[]),akt=S.einstellungen&&S.einstellungen.spielordner||'';
 const gl=x=>x.gleich||x.pfad==akt,ga=g.some(gl);
 w.innerHTML=g.map(x=>'<label class="reihe" style="flex-wrap:nowrap;align-items:center"><input type="radio" name="owahl" value="'+esc(gl(x)?akt:x.pfad)+'"'+(gl(x)?' checked':'')+'><span style="flex:1;min-width:0;overflow-wrap:anywhere">'+esc(x.art)+': '+esc(gl(x)?akt:x.pfad)+'</span></label>').join('')+
  '<label class="reihe"><input type="radio" name="owahl" value=""'+(ga?'':' checked')+'> '+esc(txt('anderer Ordner:'))+' <input id="owahlpfad" style="flex:1" value="'+esc(ga?'':akt)+'"> <button type="button" class="klein" onclick="ordnerDialog(\'owahlpfad\',this)">'+esc(txt('Durchsuchen …'))+'</button></label><div id="owahlpfad_meld" class="klein"></div><p class="klein">'+esc(txt('Tipp: In Steam Rechtsklick auf das Spiel → Verwalten → „Lokale Dateien durchsuchen“, dann den Pfad aus der Adresszeile kopieren und hier einfügen. GOG Galaxy: beim Spiel Einstellungen (Zahnrad) → Installation verwalten → Ordner anzeigen.'))+'</p>'+
  '<div class="reihe"><button class="haupt" onclick="ordnerSetzen()">'+esc(txt('Übernehmen'))+'</button><span id="owahlmeld"></span></div><p>'+esc(txt('Jeder Spielordner hat seinen eigenen eingebauten Stand, seine Freunde-Liste und Schalter. Wiggles vorher beenden.'))+'</p>';w.style.display='block'}
/* 21.12. (Plan 2112N V6, Nutzer): „Durchsuchen …“ öffnet das Ordner-Fenster des Betriebssystems (Server /api/ordner_dialog) –
   die frühere Ordnerliste in der Seite zeigte die eigene Ordnerstruktur im Programm (wirkte fremd) und ließ sich nicht einklappen. */
async function ordnerDialog(inp,knopf){const f=$(inp);if(!f)return;const m=$(inp+'_meld'),t0=knopf&&knopf.textContent;if(knopf){knopf.disabled=true;knopf.textContent=txt('Ordner-Fenster ist offen …')}
 let r=null;try{const st=f.value.trim()||(S&&S.einstellungen&&S.einstellungen.spielordner)||(typeof ASSI!='undefined'&&ASSI&&ASSI.gefunden&&ASSI.gefunden[0]&&(ASSI.gefunden[0].pfad||ASSI.gefunden[0]))||'';   /* W3515: leeres Feld -> im eingetragenen Spielordner starten */
 r=await api('/api/ordner_dialog',{start:typeof st=='string'?st:'',titel:txt('Diggles-Spielordner wählen')},{still:1})}catch(e){}
 if(knopf){knopf.disabled=false;knopf.textContent=t0}
 if(!r||!r.ok){if(m&&!(r&&r.offen)){m.className='fehler';m.textContent=txt('Kein Ordner-Fenster verfügbar – bitte den Pfad einfügen.')}return}
 if(!r.pfad)return;f.value=r.pfad;const l=f.closest('label'),rad=l&&l.querySelector('input[type=radio]');if(rad)rad.checked=true;if(m){m.className='klein';m.textContent=''}}
async function ordnerSetzen(){const r=document.querySelector('input[name=owahl]:checked');const p=(r&&r.value)||$('owahlpfad').value.trim();if(!p)return;
 const alt=S.einstellungen&&S.einstellungen.spielordner;S=await api('/api/einstellungen',{spielordner:p});
 if(!S.spiel_ok){$('owahlmeld').innerHTML='<span class="fehler">'+esc(txt('Dort ist kein Diggles (Unterordner data fehlt).'))+'</span>';if(alt)S=await api('/api/einstellungen',{spielordner:alt});return}
 $('ordnerwahl').style.display='none';zeichne();osLaden&&osLaden()}
async function partienZeigen(){let r;try{r=await (await fetch('/api/partien')).json()}catch(e){return}PA=r.partien||[];PAjetzt=r.jetzt||0;const b=$('partieninhalt');
 if(!PA.length){b.innerHTML='<p>'+esc(txt('Noch keine Partie gezählt. Die Statistik braucht den Mod „partie_statistik“ (Hülle ab nacht117) und zählt während einer laufenden Partie alle 5 s.'))+'</p>';return}
 if(PAsel>=PA.length)PAsel=0;
 b.innerHTML='<div class="reihe"><select id="ptwahl" onchange="PAsel=+this.value;partienZeigen()">'+PA.map((x,i)=>'<option value="'+i+'"'+(i==PAsel?' selected':'')+'>'+esc(ptKopf(x))+'</option>').join('')+'</select></div>'+
  '<table class="pttab" style="width:100%;border-collapse:collapse;margin-top:8px"><tr><th style="text-align:left">'+esc(txt('Spieler'))+'</th>'+PTSP.map(s=>'<th>'+esc(txt(s[1]))+'</th>').join('')+'</tr>'+
  (PA[PAsel].spieler||[]).map(p=>'<tr><td>'+esc(ptName(PA[PAsel],p))+'</td>'+PTSP.map(s=>'<td style="text-align:center">'+(p[s[0]]|0)+'</td>').join('')+'</tr>').join('')+'</table>'+
  '<p class="klein">'+esc(txt('Zwerge = jetzt, Höchststand = meiste Zwerge, Gebäude = Höchststand. Im Mehrspieler zählt der Host. Pilzstämme, Eisenerz, Golderz, Kristallerz = verarbeitet (in Produktion oder Bau verbraucht).'))+'</p>'}
/* C9 v2 (Nutzer 10.12. 13:05): Stil „Menü-Höhle“ – Fels, Symbole und Menüschrift (Percolator) aus dem Spielordner (/api/spielgrafik). */
let SG=null,SGlauf=null;
function tgaLesen(buf){const u=new Uint8Array(buf),dv=new DataView(buf),typ=u[2],w=dv.getUint16(12,true),h=dv.getUint16(14,true),bp=u[16]/8,oben=(u[17]&0x20)!=0;
 if(!(typ==2||typ==10)||!(bp==3||bp==4)||!w||!h)throw new Error('tga');let o=18+u[0]+(u[1]?dv.getUint16(5,true)*Math.ceil(u[7]/8):0);const px=new Uint8ClampedArray(w*h*4);let i=0;
 const setz=a=>{const q=i*4;px[q]=u[a+2];px[q+1]=u[a+1];px[q+2]=u[a];px[q+3]=bp==4?u[a+3]:255;i++};
 if(typ==2){while(i<w*h){setz(o);o+=bp}}else{while(i<w*h){const k=u[o++],n=(k&127)+1;if(k&128){for(let j=0;j<n&&i<w*h;j++)setz(o);o+=bp}else for(let j=0;j<n&&i<w*h;j++){setz(o);o+=bp}}}
 const t=document.createElement('canvas');t.width=w;t.height=h;t.getContext('2d').putImageData(new ImageData(px,w,h),0,0);if(oben)return t;
 const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');g.translate(0,h);g.scale(1,-1);g.drawImage(t,0,0);return c}
function kftLesen(buf){const dv=new DataView(buf),u8=new Uint8Array(buf),hoehe=dv.getInt32(0,true),n=dv.getInt32(8,true),np=dv.getInt32(12,true),tab=[];
 for(let i=0;i<256;i++)tab.push(dv.getInt16(0x10+i*2,true));const p0=0x210+n*12,k0=p0+np*3,W=1024,gl=[];let x=0,y=0,zl=0;
 for(let i=0;i<n;i++){const b=0x210+i*12,vor=dv.getInt32(b,true),cnt=dv.getInt32(b+4,true),st=dv.getInt32(b+8,true);let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9;
  for(let k=0;k<cnt;k++){const o=p0+(st+k)*3,px=u8[o],py=dv.getInt8(o+1);x0=Math.min(x0,px);x1=Math.max(x1,px);y0=Math.min(y0,py);y1=Math.max(y1,py)}
  const w=cnt?x1-x0+1:0,hh=cnt?y1-y0+1:0;if(x+w+2>W){x=0;y+=zl+2;zl=0}gl.push([vor,x,y,w,hh,cnt?x0:0,cnt?y0:0,cnt,st]);x+=w+2;zl=Math.max(zl,hh)}
 const H=y+zl+2,c=document.createElement('canvas');c.width=W;c.height=H;const cx=c.getContext('2d'),id=cx.createImageData(W,H);
 for(const e of gl)for(let k=0;k<e[7];k++){const o=p0+(e[8]+k)*3,q=((e[2]+dv.getInt8(o+1)-e[6])*W+e[1]+u8[o]-e[5])*4;id.data[q]=id.data[q+1]=id.data[q+2]=255;id.data[q+3]=Math.min(255,u8[o+2]*17)}
 cx.putImageData(id,0,0);return {hoehe,n,tab,kern:new Int8Array(buf.slice(k0,k0+n*n)),g:gl,img:c,t:{}}}
function sgLaden(){if(SG)return Promise.resolve(SG);if(SGlauf)return SGlauf;
 const K=['fels','deco','zw','zwmax','geb','tod','pst','eis','gold','kri','baumax','erf','s21','s24','s35'];
 SGlauf=Promise.all(K.map(k=>fetch('/api/spielgrafik/'+k).then(r=>{if(!r.ok)throw new Error(k);return r.arrayBuffer()}).then(b=>[k,k[0]=='s'?kftLesen(b):tgaLesen(b)])))
  .then(l=>{SG=Object.fromEntries(l);return SG}).catch(e=>{SGlauf=null;return null});return SGlauf}
const SGmess=document.createElement('canvas').getContext('2d');
function sgTint(f,col){if(f.t[col])return f.t[col];const c=document.createElement('canvas');c.width=f.img.width;c.height=f.img.height;const g=c.getContext('2d');g.drawImage(f.img,0,0);g.globalCompositeOperation='source-in';g.fillStyle=col;g.fillRect(0,0,c.width,c.height);return f.t[col]=c}
function sgGl(f,ch){const c=ch.codePointAt(0);return c>255||c==47?-1:f.tab[c]}   /* '/' sieht in Percolator wie ein Integral aus -> Ersatzschrift */
function sgErsatz(f,sk){return Math.round(f.hoehe*sk*.8)+'px Georgia,serif'}   /* Zeichen ohne Glyphe (z. B. polnische) */
function sgBreite(f,s,sk=1){let w=0,p=-1;for(const ch of s){const i=sgGl(f,ch);if(i<0){SGmess.font=sgErsatz(f,sk);w+=SGmess.measureText(ch).width/sk;p=-1;continue}if(p>=0)w+=f.kern[p*f.n+i];w+=f.g[i][0];p=i}return w*sk}
function sgText(g,f,s,x,y,col,o={}){const sk=o.sk||1,W=sgBreite(f,s,sk);if(o.align=='center')x-=W/2;else if(o.align=='right')x-=W;const at=sgTint(f,col);let p=-1;g.save();
 if(o.sch){g.shadowColor=o.sch[0];g.shadowBlur=o.sch[1]}
 for(const ch of s){const i=sgGl(f,ch);if(i<0){g.font=sgErsatz(f,sk);g.fillStyle=col;g.textAlign='left';g.fillText(ch,x,y);x+=g.measureText(ch).width;p=-1;continue}
  if(p>=0)x+=f.kern[p*f.n+i]*sk;const e=f.g[i];if(e[3]>0)g.drawImage(at,e[1],e[2],e[3],e[4],x+e[5]*sk,y+e[6]*sk,e[3]*sk,e[4]*sk);x+=e[0]*sk;p=i}g.restore();return W}
function sgSymbol(g,img,x,y,gr,sch){g.save();if(sch){g.shadowColor=sch[0];g.shadowBlur=sch[1]}const r=img.width/img.height;let w=gr,h=gr;if(r>1)h=gr/r;else w=gr*r;g.drawImage(img,x-w/2,y-h/2,w,h);g.restore()}
function partieBildHoehle(x,G){const sp=x.spieler||[],W=1000,zh=46,y0=150,H=y0+66+zh*sp.length+48,c=document.createElement('canvas');c.width=W;c.height=H;const g=c.getContext('2d');
 g.save();g.scale(2,2);g.fillStyle=g.createPattern(G.fels,'repeat');g.fillRect(0,0,W/2+1,H/2+1);g.restore();
 g.fillStyle='rgba(20,40,45,.35)';g.fillRect(0,0,W,H);g.fillStyle='rgba(0,0,0,.5)';g.fillRect(0,0,W,H);
 const v=g.createRadialGradient(W/2,H*.45,Math.min(W,H)*.25,W/2,H/2,Math.max(W,H)*.75);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(0,0,0,.85)');g.fillStyle=v;g.fillRect(0,0,W,H);
 const sch=['#000',6],hell='#ece5cc';
 sgText(g,G.s35,txt('Partie-Statistik'),W/2,70,hell,{align:'center',sch:['#000',8]});
 sgText(g,G.s21,ptKopf(x),W/2,106,'#b8b19a',{align:'center',sk:.9,sch});
 const x0=40,bw=W-80,nw=200,sw=(bw-nw)/PTSP.length;
 PTSP.forEach((k,i)=>{const cx=x0+nw+sw*i+sw/2,l0=txt(k[1]),l=l0.charAt(0).toUpperCase()+l0.slice(1);sgSymbol(g,G[k[0]],cx,y0+10,k[0].startsWith('zw')||k[0]=='geb'?44:34,['rgba(0,0,0,.7)',6]);
  sgText(g,G.s21,l,cx,y0+52,'#e2dac0',{align:'center',sk:Math.min(.72,(sw-6)/Math.max(1,sgBreite(G.s21,l))),sch})});
 sgText(g,G.s21,txt('Spieler'),x0,y0+52,'#e2dac0',{sk:.85,sch});
 {g.save();g.globalAlpha=.55;const d=G.deco,h=14,dw=d.width*(h/d.height);for(let xx=x0;xx<x0+bw;xx+=dw){const r=Math.min(1,(x0+bw-xx)/dw);g.drawImage(d,0,0,d.width*r,d.height,xx,y0+66-h/2,dw*r,h)}g.restore()}
 sp.forEach((p,j)=>{const y=y0+66+zh*(j+1)-14,ich=p.partei==x.ich,col=ich?'#ffd772':hell;if(j%2==0){g.fillStyle='rgba(255,255,240,.05)';g.fillRect(x0-6,y-zh+14,bw+12,zh)}
  sgText(g,G.s24,ptName(x,p),x0,y,col,{sch});PTSP.forEach((k,i)=>sgText(g,G.s24,String(p[k[0]]|0),x0+nw+sw*i+sw/2,y,col,{align:'center',sch}))});
 sgText(g,G.s21,'Diggles United',W-40,H-18,'rgba(220,214,190,.55)',{align:'right',sk:.8});return c}
async function partieBild(){const x=PA[PAsel];if(!x)return;const G=await sgLaden();const c=G?partieBildHoehle(x,G):partieBildAlt(x);bildKopieren(c,x)}
function partieBildAlt(x){const sp=x.spieler||[],W=1000,zh=46,H=190+zh*sp.length+50,c=document.createElement('canvas');c.width=W;c.height=H;const g=c.getContext('2d');
 const v=g.createLinearGradient(0,0,0,H);v.addColorStop(0,'#3b2817');v.addColorStop(1,'#1d140c');g.fillStyle=v;g.fillRect(0,0,W,H);
 let s=x.id%9973+1;const rnd=()=>(s=s*16807%2147483647)/2147483647;   /* Höhlen-Gestein: eigene Punkte/Flecken, fest je Partie */
 for(let i=0;i<900;i++){g.fillStyle='rgba('+(90+rnd()*60|0)+','+(60+rnd()*40|0)+','+(30+rnd()*25|0)+','+(0.08+rnd()*0.18)+')';g.beginPath();g.arc(rnd()*W,rnd()*H,1+rnd()*5,0,7);g.fill()}
 g.strokeStyle='#d9a441';g.lineWidth=4;g.strokeRect(10,10,W-20,H-20);g.lineWidth=1;g.strokeRect(18,18,W-36,H-36);
 g.fillStyle='#e8b64c';g.font='bold 38px Georgia,serif';g.fillText('Diggles United',36,66);g.fillStyle='#e8d5b0';g.font='20px Georgia,serif';g.fillText(txt('Partie-Statistik')+' · '+ptKopf(x),36,100);
 const x0=36,sw=(W-72-170)/PTSP.length;g.font='bold 16px sans-serif';g.fillStyle='#d9a441';g.fillText(txt('Spieler'),x0,150);
 PTSP.forEach((k,i)=>{g.textAlign='center';g.fillText(txt(k[1]),x0+170+sw*i+sw/2,150)});g.textAlign='left';
 g.strokeStyle='rgba(217,164,65,.5)';g.beginPath();g.moveTo(x0,162);g.lineTo(W-36,162);g.stroke();
 sp.forEach((p,j)=>{const y=162+zh*(j+1)-14;if(j%2==0){g.fillStyle='rgba(255,230,180,.06)';g.fillRect(x0-6,y-zh+16,W-60,zh)}
  g.fillStyle=p.partei==x.ich?'#ffd772':'#f3e6cc';g.font='bold 18px sans-serif';g.fillText(ptName(x,p),x0,y);g.font='18px sans-serif';
  PTSP.forEach((k,i)=>{g.textAlign='center';g.fillText(String(p[k[0]]|0),x0+170+sw*i+sw/2,y)});g.textAlign='left'});
 g.fillStyle='rgba(232,213,176,.6)';g.font='13px sans-serif';g.fillText('Diggles United · github',36,H-30);return c}
function bildKopieren(c,x){
 c.toBlob(async b=>{try{await navigator.clipboard.write([new ClipboardItem({'image/png':b})]);$('erg').innerHTML='<span class="ok">'+esc(txt('Bild in der Zwischenablage – z. B. in Discord mit Strg+V einfügen.'))+'</span>';toast&&0}
  catch(e){const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='partie_'+x.id+'.png';a.click();$('erg').innerHTML='<span class="ok">'+esc(txt('Zwischenablage nicht erlaubt – Bild wurde als PNG heruntergeladen.'))+'</span>'}},'image/png')}
hostPackPruefen();hostKartePruefen();setInterval(()=>{if(!document.hidden){hostPackPruefen();hostKartePruefen()}},10000);zustaendeLaden();
(async()=>{netzLaden();speicherInfo();S=await api('/api/stand');if(S.aktiv&&S.aktiv.mods){/* aktive Auswahl übernehmen, soweit im Katalog */
  // 22.11.: Der Stand kennt nur Namen; alle Fassungen tragen denselben Namen (z. B. jede Huelle „mp_huelle“) -> vorher waren ALLE gewaehlt.
  // Jetzt je Name genau eine Fassung: die aus dem aktiven Pack, sonst die neueste.
  const pkE=(S.einfach&&S.einfach.ok&&String(S.aktiv.pack||'').indexOf(S.einfach.basis_name+' – Einfach')==0)?S.packs.find(p=>p.datei==S.einfach.basis_pack):null;   // 04.12.: in der Einfach-Ansicht eingebaut
  const pk=S.packs.find(p=>S.aktiv.pack==p.name+' v'+p.version)||S.packs.find(p=>S.aktiv.pack==p.name)||pkE;
  const pkW=pk||((S.einfach&&S.einfach.ok)?S.packs.find(p=>p.datei==S.einfach.basis_pack):null);   // 17.12. (Plan 15): Name ist jetzt Standard/Custom_…/Zustand -> Basis-Pack als Rückfall für die Fassungswahl
  wahl=[];S.aktiv.mods.forEach(n=>{const kand=S.mods.filter(m=>m.name==n&&!m.fehler);if(!kand.length)return;
   const m=(pkW&&kand.find(x=>pkW.mods.includes(x.id)))||kand.find(x=>!x.veraltet)||kand[kand.length-1];if(!wahl.includes(m.id))wahl.push(m.id)});
  if(pk){$('packname').value=(pk===pkE&&S.aktiv.pack!=pk.name)?S.aktiv.pack:pk.name;packSel=pk.name}else if(S.packs.some(p=>p.name==S.aktiv.pack))$('packname').value=S.aktiv.pack}
  if(!S.spiel_ok&&S.einstellungen&&S.einstellungen.eingerichtet){zeichne();reiterZeigen('einst');await ordnerWahl();return}zeichne();})();   /* 21.12. (Plan 2112N V6): Spielordner-Auswahl mit „Durchsuchen …“ statt Eingabefenster */

/* 13.12. (Nutzer): Eigene Mods (nur Entwicklermodus). Prüfstand = aktuelle Auswahl (wahl). Server: /api/eigene*, Kern dre_eigene.py */
let EIG={an:false,mods:[]},EIGP={};
async function eigeneLaden(){try{EIG=await api('/api/eigene',{mods:wahl},{still:1})}catch(e){return}if(!EIG||!EIG.mods)return;$('eig_an').checked=!!EIG.an;
 nZahl('n_eigene',EIG.an?EIG.mods.filter(m=>m.aktiv).length:0);eigeneZeichnen()}
function eigeneZeichnen(){const L=$('eig_liste');if(!L)return;if(!EIG.mods.length){L.innerHTML='<p class="klein">'+esc(txt('Noch keine eigenen Mods. „ZIP hinzufügen …“ oder einen Mod-Ordner nach meine_mods/_neu legen und „Ordner einlesen“.'))+'</p>';return}
 L.innerHTML=EIG.mods.map(m=>{const p=EIGP[m.id]||{};const a=p.ampel||'';const id=esc(m.id).replace(/'/g,'');
  const zs=[...(p.rot||[]).map(t=>'<li class="fehler">'+esc(t)+'</li>'),...(p.gelb||[]).map(t=>'<li>'+esc(t)+'</li>'),...(p.gruen||[]).map(t=>'<li class="ok">'+esc(t)+'</li>')].join('');
  return `<div class="eigzeile"><div class="reihe" style="margin:0;align-items:center">${a?`<span class="ampel ${a}" title="${a}"></span>`:'<span class="klein">…</span>'}<b>${esc(m.name||m.id)}</b><span class="klein">${esc(m.version?'v'+m.version:'')} · ${esc(m.format=='digglesmodmanager'?'DigglesModManager':'Diggles-RE')} · ${esc(txt('hinzugefügt'))} ${esc(m.hinzugefuegt||'')}</span>
  <label style="margin-left:auto" title="${esc(txt('Beim nächsten „Anwenden“ mit einbauen'))}"><input type="checkbox" ${m.aktiv?'checked':''} onchange="eigeneSchalten('${id}',this.checked,this)"> ${esc(txt('einbauen'))}</label>
  <button class="klein" onclick="location.href='/api/eigene_export?id='+encodeURIComponent('${id}')" title="${esc(txt('Als ZIP speichern (zum Weitergeben)'))}">${esc(txt('Export'))}</button>
  <button class="klein" onclick="eigeneEntfernen('${id}')" title="${esc(txt('Mod aus der Liste löschen (beim nächsten „Anwenden“ wird er ausgebaut)'))}">✕</button></div>
  ${m.anzeige?`<div class="klein">${esc(m.anzeige)}</div>`:''}${zs?`<ul class="klein">${zs}</ul>`:''}${p.bestaetigt?'<div class="klein fehler">'+esc(txt('Rot – von dir bestätigt.'))+'</div>':''}</div>`}).join('')}
async function eigenePruefen(id){$('eig_info').textContent=txt('prüfe …');const r=await api('/api/eigene_pruefen',{mods:wahl,id:id||''});
 if(r.ok)(r.pruefungen||[]).forEach(p=>EIGP[p.id]=p);$('eig_info').textContent=r.ok?'':(r.fehler||'');eigeneZeichnen()}
async function eigeneHaupt(an){await api('/api/eigene_hauptschalter',{an});await eigeneLaden();toast(esc(txt(an?'Eigene Mods werden beim nächsten „Anwenden“ eingebaut.':'Eigene Mods aus – beim nächsten „Anwenden“ werden sie ausgebaut.')))}
async function eigeneZip(f){if(!f)return;if(f.size>64*1024*1024){toast(esc(txt('ZIP zu groß (über 64 MB)')),1);return}$('eig_info').textContent=txt('lese ein …');
 const b64=await new Promise((ok,nein)=>{const rd=new FileReader();rd.onload=()=>ok(String(rd.result).split(',')[1]||'');rd.onerror=nein;rd.readAsDataURL(f)});
 const r=await api('/api/eigene_hinzufuegen',{name:f.name,zip:b64,mods:wahl});$('eig_info').textContent='';
 if(!r.ok){toast(esc(r.fehler||'?'),1);return}if(r.pruefung)EIGP[r.id]=r.pruefung;await eigeneLaden();toast(esc(txt('Hinzugefügt – noch nicht eingeschaltet.')))}
async function eigeneEinlesen(){const r=await api('/api/eigene_einlesen',{});if(!r.ok){toast(esc(r.fehler||'?'),1);return}
 const f=(r.erg||[]).filter(x=>!x.ok);toast(esc((r.erg||[]).length?(r.erg.length-f.length)+' '+txt('eingelesen')+(f.length?' · '+f.map(x=>x.datei+': '+x.fehler).join('; '):''):txt('Im Ordner meine_mods/_neu liegt nichts.')),f.length>0);await eigeneLaden();eigenePruefen()}
async function eigeneSchalten(id,an,el){let r=await api('/api/eigene_schalten',{id,aktiv:an,mods:wahl});
 if(!r.ok&&r.rot){EIGP[id]=r.pruefung;eigeneZeichnen();
  if(confirm(txt('Dieser Mod ist ROT:')+'\n\n- '+(r.pruefung.rot||[]).join('\n- ')+'\n\n'+txt('Trotzdem einbauen? Das kann das Spiel, Spielstände oder den Mehrspieler beschädigen. Die Bestätigung gilt nur für den jetzigen Stand.')))
   r=await api('/api/eigene_schalten',{id,aktiv:true,rot_bestaetigt:true,mods:wahl});else{eigeneZeichnen();return}}
 if(!r.ok){toast(esc(r.fehler||'?'),1);await eigeneLaden();return}await eigeneLaden();eigenePruefen(id);
 if(an&&!EIG.an)toast(esc(txt('Eingeschaltet – oben „Eigene Mods einbauen“ ist noch aus.')))}
async function eigeneEntfernen(id){if(!confirm(txt('Diesen eigenen Mod löschen?')))return;const r=await api('/api/eigene_entfernen',{id});if(!r.ok)toast(esc(r.fehler||'?'),1);delete EIGP[id];eigeneLaden()}
function eigeneExport(){const ids=EIG.mods.filter(m=>m.aktiv).map(m=>m.id);if(!ids.length){toast(esc(txt('Kein eigener Mod eingeschaltet.')),1);return}location.href='/api/eigene_export?id='+encodeURIComponent(ids.join(','))}
/* 11.12. (Nutzer): Reiter (Entwurf 2). Die Einbau-Karte steht auf „Start“ und wandert auf „Mods“ in die rechte Spalte. */
const REITER=['start','mods','parteien','einst','bericht','eigene'];
function reiterZeigen(p,still){if(p=='mp')p='start';if(!REITER.includes(p))p='start';   /* 11.12. abends: alter Reiter Mehrspieler ist jetzt der erste */
 document.querySelectorAll('.panel').forEach(e=>e.classList.toggle('an',e.dataset.p==p));
 document.querySelectorAll('.seitenleiste .reiter').forEach(e=>e.classList.toggle('an',e.dataset.p==p));
 {const ih=document.querySelector('.inhalt');if(ih)ih.classList.toggle('breit',p=='parteien'||p=='mods')}   /* 17.12. (Plan 22): Mods auch breit - Waffenkammer-Tabelle */   /* 17.12. (Nutzer): breite Parteien-Tabellen rechts abgeschnitten -> volle Breite */
 if(p=='eigene'){eigeneLaden().then(()=>eigenePruefen())}
 
 if(!still){try{history.replaceState(null,'','#/'+p)}catch(e){location.hash='/'+p}window.scrollTo(0,0)}}
function reiterAusHash(){return location.hash.replace(/^#\/?/,'')}
function nZahl(id,n){const e=$(id);if(!e)return;e.textContent=n;e.style.display=n?'':'none'}
let ST_ANZ={t:0,name:'',an:0};
async function stAnzeige(){const ak=S.aktiv||{};if(!ak.pack){return}if(ST_ANZ.name)$('st_pack').textContent=ST_ANZ.name;
 if(ST_ANZ.an||Date.now()-ST_ANZ.t<4000)return;ST_ANZ.an=1;ST_ANZ.t=Date.now();
 try{const r=await api('/api/pack_anzeige',{});if(r&&r.ok&&r.name){const em=String(ak.pack).match(/ \+ \d+ eigene Mod\(s\)$/);ST_ANZ.name=r.name+(em?em[0]:'');$('st_pack').textContent=ST_ANZ.name}}catch(e){}ST_ANZ.an=0}
function startZeichnen(){try{const ak=S.aktiv||{};$('st_pack').textContent=ak.pack||'–';
 $('st_summe').style.display='none';stAnzeige();   // 16.12. (Plan 15): Prüfsumme nur im Mods-Reiter
 const n=(ak.mods||[]).length,mm=$('st_mods');if(n){mm.textContent=n+' '+modWort(n);mm.style.display=''}else mm.style.display='none';nZahl('n_mods',n);
 $('st_ordner').textContent=S.spiel_ok?S.einstellungen.spielordner:txt('Spielordner nicht gesetzt');$('st_punkt').classList.toggle('aus',!S.spiel_ok);$('st_spielkurz').textContent=S.spiel_ok?txt('Spiel gefunden'):txt('Spielordner nicht gesetzt');
 const ae=$('aktiv');if(ae)ae.parentNode.title=ae.textContent}catch(e){}}
{const _zeichne=zeichne;zeichne=function(){const r=_zeichne.apply(this,arguments);startZeichnen();return r}}
window.addEventListener('hashchange',()=>reiterZeigen(reiterAusHash(),true));
reiterZeigen(reiterAusHash(),true);
</script></body></html>"""

# 11.12.2026: bisherige Seite (vor Entwurf 2) – erreichbar unter /alt
SEITE_ALT = r"""<!doctype html><html lang="de"><head><meta charset="utf-8"><title>Diggles Modmanager</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{--bg:#16181d;--feld:#20232a;--rand:#2e323b;--text:#e4e6ea;--grau:#8b919c;--akzent:#d9a441;--gut:#5fb878;--warn:#d9a441;--schlecht:#d9655b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.45 system-ui,Segoe UI,sans-serif}
header{padding:14px 20px;border-bottom:1px solid var(--rand);display:flex;gap:16px;align-items:center;flex-wrap:wrap}
h1{font-size:18px;margin:0;color:var(--akzent);font-weight:600}main{display:grid;grid-template-columns:minmax(0,1fr) 360px;gap:16px;padding:16px 20px}
@media(max-width:900px){main{grid-template-columns:1fr}}
.karte{background:var(--feld);border:1px solid var(--rand);border-radius:8px;padding:12px 14px}
h2{font-size:14px;margin:0 0 10px;color:var(--grau);text-transform:uppercase;letter-spacing:.05em;font-weight:600}
.mod{display:grid;grid-template-columns:24px minmax(0,1fr) auto;gap:10px;padding:9px 0;border-top:1px solid var(--rand);align-items:start}.mod>*,.eschalter>*{min-width:0}/* 17.12. (Plan 22): Waffenkammer-Tabelle lag unter der rechten Spalte */
.mod.buendel .name{font-weight:600}.mitglieder{display:flex;flex-wrap:wrap;gap:4px 14px;margin-top:6px}.mitglieder label{display:flex;gap:4px;align-items:center}
.mod:first-of-type{border-top:0}.name{font-weight:600}.klein{color:var(--grau);font-size:13px}
.ampel{font-size:12px;padding:2px 8px;border-radius:10px;white-space:nowrap;border:1px solid}
.getestet,.ampel.gezielt{color:var(--gut);border-color:var(--gut)}.ampel.mitgelaufen{color:#8fbf8f;border-color:#8fbf8f}.ampel.lokal{color:var(--grau);border-color:var(--grau)}.ungetestet{color:var(--warn);border-color:var(--warn)}.problem{color:var(--schlecht);border-color:var(--schlecht)}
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
.eschritt{margin:12px 0 4px;font-size:.95em;color:var(--akzent)}.estart{border:1px solid var(--akzent);border-radius:8px;padding:10px 12px;margin-bottom:10px}.ewarn{border:1px solid var(--schlecht);border-radius:6px;padding:8px 10px;margin:8px 0}
.eschalter{display:grid;grid-template-columns:24px minmax(0,1fr) auto;gap:10px;padding:8px 0;border-top:1px solid var(--rand);align-items:start}.eschalter:first-of-type{border-top:0}
.efest{color:var(--gut);font-size:12px;white-space:nowrap}.epflicht{font-size:12px;color:var(--akzent);white-space:nowrap}
details.einst{margin-top:4px}details.einst>summary{cursor:pointer;color:var(--grau);font-size:13px}details.eliste>summary{cursor:pointer;color:var(--grau);font-size:13px;padding:6px 0}
.eliste ul{margin:4px 0 8px;padding-left:20px;columns:2;column-gap:24px}.eliste li{font-size:13px;break-inside:avoid}
</style></head><body><div id="busy"></div><div id="toast" role="status"></div>
<header><h1>Diggles Modmanager</h1><span class="ansicht" id="ansichtwahl" style="display:none" title="Einfach = Mods nach Gruppen, nur Ein/Aus-Schalter, Reihenfolge fest aus dem Basis-Pack. Entwickler = alle Mods einzeln, Reihenfolge, Packs, Testhilfen."><button id="ans_einfach" onclick="ansicht('einfach')">Einfach</button><button id="ans_entw" onclick="ansicht('entwickler')">Entwickler</button></span><span class="klein" id="mmversion" style="cursor:default;user-select:none;margin-left:8px;opacity:.7" title="Version des Modmanagers" onclick="versionKlick()">v@@MM_VERSION@@</span><button class="klein" id="updknopf" style="margin-left:6px;padding:2px 8px" title="Fragt bei GitHub nach einer neuen Version von Diggles United (schickt nichts von dir)" onclick="updatePruefen()">Nach Update suchen</button><span class="klein" id="spiel"></span>
<span class="klein">Aktiv: <span id="aktiv">–</span></span>
<span style="margin-left:auto"></span><select id="sprwahl" title="Sprache / Language / Język" onchange="spracheSetzen(this.value)" style="padding:2px 4px"><option value="de">Deutsch</option><option value="en">English</option><option value="pl">Polski (niesprawdzone)</option></select><button class="nur-entwickler" onclick="window.open('/inspektor','_blank')" title="Werte und Inventar aller Zwerge aller Völker ansehen (Testhilfe, nur lesend)">Zwerg-Inspektor</button><button title="Eigene Mehrspieler-Karten aus Bausteinen zusammenstellen (öffnet sich in einem neuen Tab)" onclick="api('/api/karteneditor',{}).then(r=>{if(r.ok){if(r.hinweis){alert(txt(r.hinweis));return}window.open(r.url+(SPR?'?l='+SPR:''),'_blank')}})">Karteneditor</button><button title="Statistik der letzten Partien (allein und Mehrspieler), auch während einer Partie" onclick="partienAuf()">Letzte Partien</button></header>
<div id="partienfenster" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,.65);z-index:70;align-items:center;justify-content:center"><div class="karte" style="width:min(1000px,96vw);max-height:92vh;overflow:auto">
<div class="reihe"><h2 style="margin:0">Letzte Partien</h2><span style="margin-left:auto"></span><button class="haupt" onclick="partieBild()">Als Bild kopieren</button><button onclick="partienZu()">Schließen</button></div>
<div id="partieninhalt" class="klein">…</div></div></div>
<div id="assi" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,.65);z-index:80;align-items:center;justify-content:center"><div class="karte" style="width:min(640px,94vw);max-height:90vh;overflow:auto">
<h2 id="assititel">Einrichtung</h2><div id="assiinhalt"></div><div class="reihe" style="margin-top:12px"><span class="klein" id="assischritt"></span><span style="margin-left:auto"></span><button id="assizu" onclick="assiFertig()">Überspringen</button></div></div></div>
<div id="einbauwarn" style="display:none;margin:10px 16px 0;padding:10px 14px;border:1px solid var(--akzent,#d9a441);border-radius:8px;background:#3a3220"></div>
<div id="hostpack" style="display:none;margin:10px 16px 0;padding:10px 14px;border:1px solid var(--akzent,#d9a441);border-radius:8px;background:#20303a"></div>
<div id="hostkarte" style="display:none;margin:10px 16px 0;padding:10px 14px;border:1px solid var(--akzent,#d9a441);border-radius:8px;background:#20303a"></div>
<div id="absturz" style="display:none;margin:10px 16px 0;padding:10px 14px;border:1px solid var(--schlecht,#d9655b);border-radius:8px;background:#3a2020"></div>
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
<section class="karte nur-einfach" id="einfachbox"><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><h2 style="margin:0">Mods</h2><span style="margin-left:auto"></span><button class="klein" style="padding:3px 10px" onclick="alleKat(true)" title="Alle Gruppen ausklappen">Alle Gruppen auf</button><button class="klein" style="padding:3px 10px" onclick="alleKat(false)" title="Alle Gruppen einklappen">Alle Gruppen zu</button></div><div id="einfach"></div></section>
<section class="karte nur-entwickler"><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><h2 style="margin:0">Mods</h2><span class="klein" style="margin-left:auto">Klick auf einen Mod-Namen zeigt die Beschreibung</span><button class="klein" style="padding:3px 10px" onclick="alleKat(true)" title="Alle Gruppen ausklappen">Alle Gruppen auf</button><button class="klein" style="padding:3px 10px" onclick="alleKat(false)" title="Alle Gruppen einklappen">Alle Gruppen zu</button></div><div id="liste"></div></section></div>
<aside><div class="karte"><h2><span class="nur-entwickler">Auswahl &amp; Reihenfolge</span><span class="nur-einfach">Einbauen</span></h2><ol id="auswahl" class="nur-entwickler"></ol>
<div class="nur-einfach" id="ebkopf"></div>
<div class="nur-einfach klein" id="einfachaktiv"></div>
<h3 class="nur-einfach eschritt">1 Auswahl</h3>
<div class="reihe nur-einfach"><button title="Mods, Mod-Werte und Parteien wie im Release: alle Schalter an außer Freizeit-Symbole, Werte und Parteien auf die Standardwerte. Spielername, Host-Adressen, Sprache, Autosave und Spielstände bleiben. Danach „Anwenden“." onclick="releaseZustand()">Release-Zustand</button><button title="Pack-Code des Hosts einfügen – erst „Prüfen“, dann „Übernehmen“, danach „Anwenden“" onclick="pcEinOeffnen()">Pack-Code vom Host einfügen</button></div>
<div id="pcein_platz"></div>
<div class="reihe nur-entwickler"><select id="packs" onchange="packSel=(S.packs[this.value]||{}).name"></select><button title="Gespeicherten Pack in die Auswahl übernehmen (noch nicht einbauen)" onclick="packLaden()">Pack laden</button></div>
<div class="reihe nur-entwickler"><input id="packname" placeholder="Pack-Name" style="flex:1"><span id="ungespeichert" class="klein fehler" style="display:none" title="Die Auswahl weicht vom angewendeten Pack ab. „Anwenden“ übernimmt sie, F5 (Seite neu laden) verwirft sie."> ungespeicherte Änderung – F5 verwirft</span><button title="Aktuelle Auswahl und Reihenfolge unter diesem Namen als Pack speichern" onclick="packSpeichern()">Speichern</button></div>
<h3 class="nur-einfach eschritt">2 Einbauen</h3>
<div class="reihe"><button class="haupt" title="Gewählte Mods ins Spiel einbauen (Spiel vorher beenden). Stellt zuerst die Original-Dateien her." onclick="anwenden()">Anwenden</button><button title="Prüfsumme der Auswahl berechnen und zeigen, was schon eingebaut ist (ändert nichts)" onclick="pruefen()">Prüfen</button><button class="nur-entwickler" title="Mods, Mod-Werte und Parteien wie im Release: Basis-Pack der Einfach-Ansicht, alle Schalter an außer Freizeit-Symbole, Werte und Parteien auf die Standardwerte. Spielername, Host-Adressen, Sprache, Autosave und Spielstände bleiben. Danach „Anwenden“." onclick="releaseZustand()">Release-Zustand</button><button class="nur-entwickler" title="Entfernt alle Mods und die Hülle aus dem Spielordner (Original-Dateien zurück, hinzugefügte Dateien gelöscht). Schalter- und Protokolldateien (diggles_re_…) wandern in eine Sicherung neben dem Modmanager. Spielstände, Parteien und Einstellungen bleiben. Spiel vorher beenden." onclick="originalZustand()">Originalzustand</button></div>
<div id="anwfrage" class="reihe" style="display:none;align-items:center;padding:8px;border:1px solid var(--akzent);border-radius:6px"><span style="flex-basis:100%">Gewählte Mods jetzt einbauen? Wiggles muss dafür beendet sein.</span><button id="anwfrage_ja" class="haupt" onclick="anwendenJa()">Ja, einbauen</button><button onclick="anwendenNein()">Abbrechen</button></div>
<p class="klein nur-entwickler">Anwenden stellt zuerst die Original-Dateien her und baut dann alle gewählten Mods ein. Passt etwas nicht, wird nichts geändert. Alle Mitspieler brauchen dieselbe Prüfsumme.<br>Ein Pack speichert nur Auswahl und Reihenfolge der Mods. Mod-Einstellungen (z. B. Monsterwerte) und Parteien gelten für alle Packs; Parteien wirken ohne Anwenden.</p>
<p class="klein nur-einfach" style="margin-top:0">Wiggles muss beendet sein. Alle Mitspieler brauchen dieselbe Prüfsumme.</p>
<h3 class="nur-einfach eschritt">3 Spielen</h3>
<div class="reihe"><button id="spielstart" class="haupt" title="Wiggles starten (Steam-Fassung über Steam, sonst Diggles.exe direkt)" onclick="spielStarten()">Spiel starten</button><span id="spielstand_hinweis" class="klein"></span></div>
<h3 class="nur-einfach eschritt">Weitergeben</h3>
<div class="reihe" style="margin-top:12px"><button title="Die aktuelle Auswahl samt Reihenfolge und den Einstellungen der Mods als Text kopieren – zum Weitergeben an Mitspieler (z. B. per Chat). Enthält keine Spieldateien; der Mitspieler braucht dieselben Mods im Modmanager." onclick="packCode()">Pack-Code kopieren</button>
<button class="nur-entwickler" title="Feld zum Einfügen eines Pack-Codes öffnen: erst „Prüfen“ zeigt, was er enthält und welche Einstellungen sich ändern, „Übernehmen“ setzt Auswahl und Einstellungen und speichert ihn als Pack. Danach „Anwenden“." onclick="pcEinOeffnen()">Pack-Code einfügen</button>
<label class="klein" title="Auch die Einstellungen mit in den Code nehmen bzw. aus dem Code übernehmen: Parteien (Startbedingungen und KI je Lobby-Platz), Kampagne zu zweit, Autosave, Startabstand, volle Sicht und Turbo – praktisch beim PC-Wechsel. Nicht dabei: Internet-Adressen (gehören zum jeweiligen PC)."><input type="checkbox" id="pcpart"> mit Einstellungen</label></div>
<textarea id="pctext" class="klein" style="display:none;width:100%;height:90px;background:#2a2e36;color:var(--text);border:1px solid var(--rand);border-radius:6px" readonly></textarea>
<div id="pcinfo_platz"></div><div id="pcein" style="display:none;margin-top:8px"><textarea id="pceinfeld" class="klein" placeholder="Pack-Code hier einfügen (Strg+V) – beginnt mit DRE1:" style="width:100%;height:90px;background:#2a2e36;color:var(--text);border:1px solid var(--rand);border-radius:6px"></textarea>
<div class="reihe"><button title="Zeigt, welcher Pack im Code steckt und welche Mod-Einstellungen sich ändern würden (ändert nichts)" onclick="packCodePruefen()">Prüfen</button><button class="haupt" title="Auswahl, Reihenfolge und Einstellungen aus dem Code übernehmen und als Pack speichern (danach „Anwenden“)" onclick="packCodeEin()">Übernehmen</button><button onclick="$('pcein').style.display='none'">Schließen</button></div>
<div id="pcinfo" class="klein"></div></div>
<h3 class="nur-einfach eschritt">Zurücksetzen</h3>
<div class="reihe nur-einfach"><button title="Entfernt alle Mods und die Hülle aus dem Spielordner (Original-Dateien zurück, hinzugefügte Dateien gelöscht). Schalter- und Protokolldateien (diggles_re_…) wandern in eine Sicherung neben dem Modmanager. Spielstände, Parteien und Einstellungen bleiben. Spiel vorher beenden." onclick="originalZustand()">Originalzustand</button></div></div>
<div class="karte" style="margin-top:16px"><h2>Mehrspieler</h2><button class="nur-einfach klein" style="padding:3px 10px;margin-bottom:6px" onclick="document.body.classList.toggle('fein-auf');this.textContent=document.body.classList.contains('fein-auf')?'Feineinstellungen ausblenden':'Feineinstellungen zeigen (Startabstand, Glättung, Höhlen, Grab-Marken, Sequenzen, Turbo)'">Feineinstellungen zeigen (Startabstand, Glättung, Höhlen, Grab-Marken, Sequenzen, Turbo)</button><div class="reihe" title="Nur der Host im Netzspiel: speichert alle N Minuten als „MP-Autosave“ (Laden im Spielmenü, Mitspieler laden mit)"><label for="auto">Autosave (Host)</label>
<select id="auto" onchange="autosave(this.value)"><option value="0">aus</option></select></div>
<div class="reihe" title="Counter Wiggles, Geiselmodus (Mod cw_rundenzeit): Sind nach dieser Spielzeit nicht alle Geiseln gerettet, gewinnen die Terrors. Gilt beim Host."><label for="cwzeit">Rundenzeit Geiselmodus</label><select id="cwzeit" onchange="cwZeit(this.value)"><option value="0">aus</option></select></div>
<div class="reihe" title="Dein Name in der Mehrspieler-Lobby (statt „Spieler“). Buchstaben, Ziffern, Leerzeichen, . _ - (höchstens 20 Zeichen; Umlaute werden ae/oe/ue). Wirkt beim nächsten Start von Diggles."><label for="spname">Spielername</label><input id="spname" maxlength="20" placeholder="Spieler" style="width:12em;background:#2a2e36;color:var(--text);border:1px solid var(--rand);border-radius:6px;padding:3px 6px"><button onclick="spielername()">Speichern</button><span style="margin-left:8px;opacity:.75;font-size:90%">Umlaute werden zu ae/oe/ue/ss · erlaubt: Buchstaben, Ziffern, Leerzeichen . _ - · wirkt nach Neustart von Diggles</span></div>
<div class="reihe fein" title="Nur „Map: generiert“ in der Lobby: wie weit die Startplätze auseinander liegen (beim Host eingestellt)"><label for="abst">Startabstand (Zufallskarte)</label><select id="abst" onchange="abstand(this.value)">
<option value="0.5">nah</option><option value="0.75">mittel</option><option value="1.0">weit (Original)</option></select></div>
<div class="reihe" title="Ganze Karte sichtbar (kein Nebel) – nur auf diesem PC, wirkt sofort. Im Einzelspiel frei; im Mehrspieler entscheidet der Host in der Lobby (Zeile „Volle Sicht“), die Mitspieler bekommen eine Meldung. Wer ausscheidet, sieht immer alles."><label><input type="checkbox" id="vsicht" onchange="volleSicht(this.checked)"> Volle Sicht (ganze Karte)</label></div>
<p class="klein">Im Einzelspiel frei, im Mehrspieler entscheidet der Host. Wirkt sofort, auch im laufenden Spiel.</p>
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
<div class="karte" style="margin-top:16px"><h2>Offene Spiele</h2>
<p class="klein">Lobbys und laufende Partien im Heimnetz und der Hosts aus deiner Mitspieler-Liste (unten), alle 10 s neu. Beitreten wie immer im Spiel (Spieleliste → „Join“). Hat der Host einen anderen Stand, kannst du ihn hier übernehmen (bei geschlossenem Wiggles).</p>
<div class="reihe"><label><input type="checkbox" id="oslobby" onchange="osSchalter()"> Offene Lobbys zeigen</label> <label><input type="checkbox" id="oslauf" onchange="osSchalter()"> Laufende Spiele zeigen</label></div>
<div id="osliste" class="klein">…</div></div>
<div class="karte" style="margin-top:16px"><h2>Mitspielen übers Netz</h2>
<p class="klein"><b>Deine Adressen</b> (gibst du deinen Mitspielern, wenn du hostest): <span id="eigeneadr">…</span> <button onclick="netzLaden()" title="Adressen neu ermitteln">↻</button></p>
<p class="klein"><b>Zwei Wege:</b> <b>Im Heimnetz</b> (gleicher Router): Die Spieleliste findet den Host meist von selbst; sonst seine Heimnetz-Adresse unten eintragen. <b>Über Internet</b>: Beide installieren das kostenlose Programm <b>Tailscale</b> und melden sich an; der Host teilt seinen PC mit dem Mitspieler („Share“ in Tailscale). Dann die Tailscale-Adresse des Hosts (100.…) unten eintragen – oder mit „Tailscale-Geräte übernehmen“ auswählen.</p>
<p class="klein"><b>Steam „Remote Play“ statt Spielstart?</b> Dann läuft Diggles mit demselben Steam-Konto schon auf einem anderen PC – für Mehrspieler braucht jeder ein eigenes Konto.</p>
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
<div class="karte" style="margin-top:16px"><h2>Speicherstände</h2>
<p class="klein" id="spinfo">…</p>
<div class="reihe"><button title="Ordner mit den Spielständen (data/Gamesave) im Dateimanager öffnen – zum Kopieren, Weitergeben, Löschen oder Zurückholen aus dem Archiv" onclick="ordner('spielstaende')">Speicherstände verwalten</button>
<button title="Verschiebt die Spielstände (mit ihren Begleitdateien; mit Haken alle außer den 20 neuesten) in einen neuen Ordner Gamesave-Archiv/&lt;Datum_Uhrzeit&gt; im Spielordner (außerhalb von data/Gamesave, sonst zeigt das Spiel sie weiter an). Im Spiel ist die Lade-Liste danach übersichtlich; gelöscht wird nichts. Zurückholen: im Archiv die gewünschten Dateien zurück nach data/Gamesave schieben." onclick="speicherArchiv()">Speicherstände archivieren</button>
<button title="Ordner Gamesave-Archiv im Spielordner öffnen – dort liegen die archivierten Spielstände, je Archivierung ein Ordner mit Datum und Uhrzeit" onclick="ordner('archiv')">Archiv öffnen</button>
<label class="klein" title="Die 20 neuesten Spielstände bleiben im Spiel, nur die älteren kommen ins Archiv"><input type="checkbox" id="spbehalten" checked> die 20 neuesten behalten</label></div>
<p class="klein"><b>Weitergeben von Mehrspieler-Spielständen:</b> Zu jedem Spielstand gehört eine Begleitdatei mit demselben Namen und der Endung .mp (z. B. save_Koop.sav und save_Koop.sav.mp) direkt daneben. Darin steht, wer auf welchem Platz saß. Immer beide Dateien zusammen verschicken – sonst bekommt beim Laden eventuell jeder die Zwerge des anderen. Eine dritte Datei .sav.stat (Partie-Statistik) darf mit.</p></div>
<div class="karte" style="margin-top:16px"><h2>Ergebnis</h2><div id="erg" class="klein">–</div></div></aside></main>
<script>
let S={},wahl=[];
/* A7 (Nutzer 08.12.): Oberfläche de/en/pl. Die Seite ist deutsch geschrieben; bei en/pl ersetzt uebersetzen() Texte, Tooltips und Platzhalter
   über die Tabelle modmanager/sprache/<l>.json (deutscher Text -> Übersetzung, Leerraum zusammengefasst). Nicht gefundene Texte bleiben deutsch
   (z. B. Mod-Beschreibungen in der Entwickler-Ansicht). Polnisch ist ungeprüft. */
let SPR='',TX={};
function sprNorm(t){return t.replace(/\s+/g,' ').trim()}
function spLoc(){return SPR=='pl'?'pl-PL':SPR=='en'?'en-GB':'de-DE'}
function mpTxt(k){return txt({gezielt:'gezielt getestet',mitgelaufen:'im Pack mitgelaufen',lokal:'wirkt nur lokal',problem:'fehlerhaft',ungetestet:'ungetestet'}[k]||k)}   /* 21.12. (Plan 2112N V11) */
function modWort(n){if(SPR=='pl'){const e=n%10,z=n%100;return n==1?'Mod':(e>=2&&e<=4&&!(z>=12&&z<=14))?'Mody':'Modów'}return n==1?'Mod':txt('Mods')}   /* 21.12. (Review): polnische Mehrzahl (1 Mod, 2–4 Mody, sonst Modów) */   /* 21.12. (Review): Datum/Zahlen nach DU-Sprache, nicht nach Browser-Sprache */
let TXM=null;function txt(t){if(SPR=='de'||!SPR||!t)return t;const n=sprNorm(t);let u=TX[n];
 if(!u&&TX.__muster){if(!TXM)TXM=TX.__muster.map(([r,e])=>[new RegExp(r),e]);for(const [r,e] of TXM)if(r.test(n)){u=n.replace(r,e);break}
  if(u&&u.indexOf('{')>=0)u=u.replace(/\{(\d+)\|([^|{}]*)\|([^|{}]*)\|([^|{}]*)\}/g,(m,k,a,b,c)=>{k=+k;const e=k%10,z=k%100;return k==1?a:(e>=2&&e<=4&&!(z>=12&&z<=14))?b:c})}   /* 21.12. (Plan 2112N V5): Mehrzahl in Mustern {Zahl|1|2–4|5+} */
 if(!u){const m=n.match(/^([^:]{1,60}): (.{1,60})$/);if(m&&TX[m[1]]&&TX[m[2]])u=TX[m[1]]+': '+TX[m[2]]}   /* C6 (14.12.): zusammengesetzte Namen „Waffe: Feld“ (DreWaffenkammer) */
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
 if(SPR!='de'){try{TX=await (await fetch('/api/texte?l='+SPR)).json()}catch(e){TX={}}}spracheAn();try{absturzPruefen()}catch(e){}}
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
  +'<div class="klein" style="margin:4px 0 8px;padding:6px 10px;border:1px solid #c9a227;border-radius:6px">⚠ <b>Vor einer Kampagne festlegen und erst beim Start einer neuen Kampagne ändern.</b> Jeder zusätzlich eingeschaltete Gegenstand bekommt zwei Spielstand-Werte (Bauplan und Erfindungsfortschritt), nummeriert in der Reihenfolge der eingeschalteten Gegenstände. Schaltest du mitten in einer Kampagne etwas ein oder aus, verrutschen diese Nummern: Erfindungsfortschritte werden vertauscht oder gehen verloren. Original-Gegenstände betrifft das nicht. Höchstens '+Math.min(m.dre_max_neu||25,22)+' zusätzliche Gegenstände (512 Werte je Objekt, das Spiel belegt schon 459, 5 bleiben für die Kampfpuppe frei).</div>';
 h+='<div style="overflow:auto;max-height:72vh;margin:4px 0;border:1px solid var(--rand);border-radius:6px"><table class="klein" style="border-collapse:collapse"><tr><th style="text-align:left;padding:2px 6px">an</th><th style="text-align:left;padding:2px 6px">Gegenstand</th><th style="text-align:left;padding:2px 6px">Gebäude</th><th style="text-align:left;padding:2px 6px" title="Mindest-Kampffertigkeit in Prozent">Min %</th><th style="text-align:left;padding:2px 6px" title="Angriff bzw. Abwehr ×100 (Schwert 100)">Wert</th>'+WK_MAT.map(x=>'<th style="text-align:left;padding:2px 4px">'+x[1]+'</th>').join('')+'</tr>';
 let gr='';(m.dre_zeilen||[]).forEach(z=>{const K=z.K;if(z.gruppe!=gr){gr=z.gruppe;h+='<tr><td colspan="12" style="padding:6px 6px 2px;font-weight:bold">'+esc(gr)+'</td></tr>'}
  const an=m.einstellungen['AN_'+K];const eg=defs['GEB_'+K];const gv=m.einstellungen['GEB_'+K];
  const num=(k,w)=>{const e=defs[k];if(!e)return '<td></td>';const v=m.einstellungen[k];return '<td style="padding:1px 3px;white-space:nowrap"><input type="number" style="width:'+w+'px;padding:1px 3px" value="'+esc(v)+'" min="'+esc(e.min??'')+'" max="'+esc(e.max??'')+'" '+dis+' onchange="modEinst(\''+id+'\',\''+esc(k)+'\',+this.value)"> '+o(wkOrig(e))+'</td>'};
  h+='<tr style="border-top:1px solid var(--rand)'+(an?'':';opacity:.65')+'"><td style="padding:1px 6px"><input type="checkbox" '+(an?'checked':'')+' '+dis+' onchange="wkAn(\''+id+'\',\''+K+'\',this)"></td><td style="padding:1px 6px" title="'+esc(z.klasse)+'">'+esc(z.name)+(z.original_herstellbar?'':' <span style="opacity:.6">(neu)</span>')+'</td>'
   +'<td style="padding:1px 3px;white-space:nowrap"><select '+dis+' onchange="modEinst(\''+id+'\',\'GEB_'+K+'\',+this.value)">'+(eg.optionen||[]).map(q=>'<option value="'+esc(q.wert)+'"'+(q.wert==gv?' selected':'')+'>'+esc(q.name)+'</option>').join('')+'</select> '+o(wkOrig(eg)===null?null:gebName(eg,wkOrig(eg)))+'</td>'
   +num('MIN_'+K,48)+num('WERT_'+K,58)+WK_MAT.map(x=>num(x[0]+'_'+K,38)).join('')+'</tr>'});
 return h+'</table></div>'}
async function wkAn(id,K,cb){const m=S.mods.find(x=>x.id==id);if(!m)return;const z=(m.dre_zeilen||[]).find(q=>q.K==K);
 if(cb.checked&&z&&!z.original_herstellbar&&wkNeuAn(m)>=Math.min(m.dre_max_neu||25,22)){cb.checked=false;const t='Höchstens '+Math.min(m.dre_max_neu||25,22)+' zusätzliche Gegenstände gleichzeitig – erst einen anderen ausschalten. (Jeder neue Gegenstand braucht 2 der 512 Spielstand-Werte je Objekt; das Spiel belegt schon 459.)';$('erg').innerHTML='<span class="fehler">'+esc(t)+'</span>';alert(txt('Waffenkammer')+': '+t);return}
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
 const r=await api('/api/mod_einstellung',{id:id,werte:w,k:k,v:v});   /* 17.12. (Review): k/v - der Server nimmt die aktuellen Werte von der Platte */if(r.ok){S=r;zeichne();$('erg').innerHTML='<span class="ok">'+esc(m.name)+': Einstellungen übernommen.</span> Zum Einbauen „Anwenden“ (alle Mitspieler brauchen dieselben Werte – die Prüfsumme zeigt es).'}else $('erg').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>'}
async function spielstaendeLaden(){const r=await api('/api/spielstaende',{});const s=$('bsave');const a=s.value;s.innerHTML='<option value="">neuester</option>'+(r.liste||[]).map(x=>'<option value="'+esc(x.datei)+'">'+esc(x.name)+' ('+esc(x.zeit)+')'+(x.formen_fehlen?' – '+esc(txt('braucht Mod formen_gespiegelt')):'')+'</option>').join('');s.value=a}
async function berichtPacken(){$('erg').innerHTML='Packe Fehlerbericht …';const r=await api('/api/bericht_packen',{spielstand:$('bsave').value,notiz:$('bnotiz').value});
 if(!r.ok){$('erg').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>';return}const K=S.kontakt||{};
 $('erg').innerHTML='<span class="ok">Fehlerbericht gepackt</span>'+(r.spielstand?' (Spielstand '+esc(r.spielstand)+')':' (ohne Spielstand)')+':<br><span class="summe">'+esc(r.datei)+'</span>'
  +'<br><button class="haupt" style="margin:6px 6px 6px 0" title="Schickt diese ZIP-Datei an den Fehler-Kanal der Entwickler (Discord). Höchstens ein Bericht je 5 Minuten." onclick="berichtSenden(this)" data-datei="'+esc(r.datei)+'">Bericht senden</button><button style="margin:6px 0" onclick="ordner(\'fehlerberichte\')">Ordner öffnen</button><span id="bsend" class="klein"></span>'
  +'<br><b>So geht es weiter:</b> '+esc(txt('„Bericht senden“ drücken. Klappt das Senden nicht (z. B. ohne Internet), gib diese ZIP-Datei selbst weiter – etwa per Mail oder Chat an den Spielleiter.'))   /* 21.12. (Plan 2112N Q7, Nutzer): Fehlerberichte gehen an den eigenen Server, nicht an den offiziellen Discord – nicht vermischen */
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
 S=u;wahl=u.wahl.slice();$('packname').value=u.name;packSel=u.name;zeichne();
 $('pcinfo').innerHTML='<span class="ok">Übernommen: Auswahl ist jetzt „'+esc(u.name)+'“</span>'+(u.umgewandelt.length?' ('+u.umgewandelt.length+' Mods mit neuen Einstellungen umgewandelt)':'')+(r.parteien&&$('pcpart').checked?', Einstellungen übernommen (wirken sofort)':'')+'. Jetzt rechts oben „Anwenden“ – danach muss die Prüfsumme <span class="summe">'+esc(u.summe||'?')+'</span> lauten.';
 $('erg').innerHTML=$('pcinfo').innerHTML}
/* 11.11.: Arbeitsleiste oben (mind. 0,7 s sichtbar) + kurze Meldung unten für jede Aktion (alles, was in „Ergebnis“ landet) */
let busyN=0,toastT=0,packSel=null;
async function api(p,d,o){if(o&&o.still){const r=await fetch(p,d?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)}:{});return await r.json()}  /* W2629: Hintergrund-Abfragen ohne Ladebalken */
 busyN++;$('busy').classList.add('an');const t0=Date.now();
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
 h+='<table style="border-collapse:collapse"><tr><th style="text-align:left;padding:2px 6px">Volk</th>'+sp.map(k=>'<th style="text-align:left;padding:2px 6px">'+esc(k.replace(/_/g,' ').toLowerCase())+'</th>').join('')+'<th style="text-align:left;padding:2px 6px">Geburten</th><th style="text-align:left;padding:2px 6px">Höchstzahl</th></tr>';
 VOELKER.forEach(([V,nm],vi)=>{const kz=(b.k||{})['k'+(vi+1)]||{};h+='<tr style="border-top:1px solid var(--rand)"><td style="padding:2px 6px">'+nm+'</td>'+sp.map(k=>{const v=dk[k+'_'+V];return '<td style="padding:2px 6px">'+(v===undefined?'':(/^(WERKZEUG|WAFFEN)$/.test(k)?PAKET[+v]||v:(typeof v=='boolean'?(v?'ja':'nein'):esc(v))))+'</td>'}).join('')+'<td style="padding:2px 6px">'+esc(kz.geburten||'original')+'</td><td style="padding:2px 6px">'+esc(kz.hoechstzahl||'original')+'</td></tr>'});
 const rest=Object.keys(dk).filter(k=>!VOELKER.some(v=>k.endsWith('_'+v[0])));if(rest.length)h+='</table><p>Weitere: '+rest.map(k=>esc(k)+' = '+esc(dk[k])).join(', ')+'</p>';else h+='</table>';
 H+=h}
 $('swbrutal').innerHTML=H}
async function swStufe(s){if(!confirm('Custom-Werte im Modmanager auf „'+(s=='brutal'?'wie Brutal':s=='schwer'?'wie Schwer':'wie Original')+'“ setzen? Danach „Anwenden“ drücken (auch beim Mitspieler dieselbe Prüfsumme). In der Lobby dann „Custom“ wählen.'))return;const r=await api('/api/schwierigkeit',{stufe:s});if(r.ok){S=r;zeichne();$('erg').innerHTML='<span class="ok">Schwierigkeit „'+esc(s)+'“ eingestellt.</span> Zum Einbauen „Anwenden“.'}else $('erg').innerHTML='<span class="fehler">'+esc(r.fehler)+'</span>'}
async function swSpeichern(s){const r=await api('/api/schwierigkeit',{stufe:s,aktion:'speichern'});toast(r.ok?'Aktuelle Einstellungen als „'+esc(s)+'“ gespeichert. '+esc(r.hinweis||''):esc(r.fehler),!r.ok)}
async function koopSetzen(an){S=await api('/api/koop',{an:an});zeichne();$('erg').innerHTML='<span class="ok">Kampagne zu zweit: '+(an?'an (auch beim Mitspieler einschalten)':'aus')+'</span>'}
async function beitreten(){const z=($('hosts').value.split('\n').map(x=>x.trim()).filter(x=>x&&!x.startsWith('#'))[0]||'').split(/[ =]/)[0];$('btstand').textContent=txt('Beitreten zu')+' '+(z||txt('(Adressen aus der Datei)'))+' …';const r=await api('/api/beitreten',{ziel:z});$('btstand').textContent=(r.ok?'':txt('Kein Kontakt zum Spiel (läuft Wiggles im Hauptmenü?)')+' ')+(r.stand||r.erg||'')}
async function originalZustand(){if(!confirm(txt('Spiel in den Originalzustand setzen?\n\n• Alle Mods und die Hülle werden entfernt (Original-Dateien zurück, hinzugefügte Dateien gelöscht).\n• Schalter- und Protokolldateien (diggles_re_…) kommen in eine Sicherung neben dem Modmanager; Parteien, Spielername und Einstellungen bleiben.\n• Spielstände bleiben erhalten.\n\nDiggles muss beendet sein.')))return;$('erg').textContent='Stelle den Originalzustand her …';const r=await api('/api/originalzustand',{});S=r;zeichne();$('erg').innerHTML='<span class="ok">Originalzustand: '+r.zurueck+' Dateien zurückgesetzt, '+r.geloescht+' hinzugefügte gelöscht, '+r.verschoben+' Schalter-/Protokolldateien gesichert'+(r.rest&&r.rest.length?' – <b>Achtung: '+r.rest.length+' Dateien nicht zurückgesetzt</b>':' – Prüfung ok')+(r.sicherung?' ('+esc(r.sicherung)+')':'')+'. Spielstände sind unverändert.</span><br><span class="klein">Ganz sicher gehen: in Steam Rechtsklick auf Diggles → Eigenschaften → Installierte Dateien → „Dateien auf Fehler überprüfen“.</span>'}
let SPIEL_LAEUFT=false;
async function spielLaeuftPruefen(){if(document.hidden)return;const vorher=SPIEL_LAEUFT;try{const r=await fetch('/api/spiel_laeuft',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});const j=await r.json();SPIEL_LAEUFT=j.laeuft===true}catch(e){SPIEL_LAEUFT=false}  /* W2628: unbekannt -> Knopf nicht sperren */
 if(vorher&&!SPIEL_LAEUFT)setTimeout(absturzPruefen,1500);   /* C2 v2: Wiggles eben beendet/abgestuerzt -> Hinweis ohne F5 */
 const b=$('spielstart');if(!b)return;b.disabled=SPIEL_LAEUFT;$('spielstand_hinweis').textContent=SPIEL_LAEUFT?txt('Wiggles läuft'):''}
setInterval(spielLaeuftPruefen,4000);
/* C3 (Nutzer 10.12.): eingebaute Dateien noch wie das angewendete Pack? (Steam-Update / "Dateien überprüfen" setzt sie zurück) */
async function einbauPruefen(still){let r;try{r=await api('/api/einbau_pruefen',{})}catch(e){return true}const b=$('einbauwarn');
 if(!r||!r.ok||!r.pack||!r.falsch){if(b)b.style.display='none';return true}
 b.innerHTML='<b>'+esc(txt('Die eingebauten Dateien passen nicht mehr zum Pack'))+'</b> <span class="klein">('+esc(r.pack)+', '+r.falsch+' '+esc(txt('Dateien'))+(r.huelle?'':', '+esc(txt('Hülle fehlt')))+')</span> – '+
  esc(txt('vermutlich nach einem Steam-Update oder „Dateien überprüfen“.'))+' <button class="haupt" id="einbauneu">'+esc(txt('Neu anwenden'))+'</button>';b.style.display='';
 $('einbauneu').onclick=async()=>{b.innerHTML=esc(txt('Wird neu eingebaut …'));const a=await api('/api/anwenden',{mods:r.mods,packname:r.pack});
  $('erg').innerHTML=a.ok?'<span class="ok">'+esc(txt('Fertig eingebaut'))+'</span> · '+esc(txt('Prüfsumme'))+' <span class="summe">'+esc(a.pruefsumme)+'</span>':'<span class="fehler">'+esc(a.fehler||'Fehler')+'</span>';S=await api('/api/stand');zeichne();einbauPruefen()};
 return false}
async function spielStarten(){if(!(await einbauPruefen())&&!confirm(txt('Die eingebauten Dateien passen nicht mehr zum Pack (oben „Neu anwenden“). Trotzdem starten?')))return;const ak=(S.aktiv&&S.aktiv.mods)||[];/* W2638 (10.12.): Sprachfassungen ohne Ordner (BugFixText_en auf einem deutschen PC) laesst dre_pack beim Anwenden aus -> beim Vergleich ebenso */const wn=wahl.filter(id=>!(/(^|\/)BugFixText_/.test(id)&&!(S.mods||[]).some(x=>x.id==id))).map(id=>{const m=(S.mods||[]).find(x=>x.id==id);return m?m.name:id});
 if(wn.join('|')!=ak.join('|')&&!confirm(txt('Die Auswahl ist noch nicht eingebaut („Anwenden“ fehlt). Trotzdem mit dem eingebauten Stand starten?')))return;
 const r=await api('/api/spiel_starten',{});if(!r.ok){$('erg').innerHTML='<span class="fehler">'+esc(txt(r.fehler||'Fehler'))+'</span>';return}
 $('erg').innerHTML='<span class="ok">'+esc(txt('Wiggles wird gestartet …'))+'</span>';SPIEL_LAEUFT=true;$('spielstart').disabled=true;setTimeout(spielLaeuftPruefen,8000)}
function pcEinOeffnen(){const b=$('pcein');   /* A3: ein Einfüge-Feld; in der Einfach-Ansicht unter Schritt 1, sonst unter „Pack-Code kopieren“ */
 const ziel=ANSICHT=='einfach'?$('pcein_platz'):$('pcinfo_platz');if(ziel&&b.parentNode!==ziel)ziel.appendChild(b);b.style.display='block';$('pceinfeld').focus()}
async function releaseZustand(){if(!einfachOK()){$('erg').innerHTML='<span class="fehler">'+esc(txt('Einfach-Ansicht nicht verfügbar'))+'</span>';return}
 if(!confirm(txt('Release-Zustand einstellen?')+'\n\n• '+txt('Mods wie im Release: alle Schalter an außer Freizeit-Symbole')+'\n• '+txt('Mod-Werte und Parteien auf die Standardwerte')+'\n• '+txt('Spielername, Host-Adressen, Sprache, Autosave und Spielstände bleiben')+'\n\n'+txt('Danach „Anwenden“.')))return;
 $('erg').textContent=txt('Stelle den Release-Zustand ein …');const r=await api('/api/release_zustand',{});
 if(!r.einfach){$('erg').innerHTML='<span class="fehler">'+esc(r.fehler||txt('Fehler'))+'</span>';return}
 S=r;wahl=einfachWahl(S.einfach,r.aus);$('packname').value=einfachPackName(r.aus);packSel=S.einfach.basis_name;zeichne();
 $('erg').innerHTML=((r.fehler||[]).length?'<span class="fehler">'+esc(txt('Fehler'))+': '+esc(r.fehler.join('; '))+'</span><br>':'')+'<span class="ok">'+esc(txt('Release-Zustand eingestellt'))+'</span> <span>('+esc(S.einfach.basis_name)+')</span> · '
  +(r.geaendert.length?'<span>'+esc(txt('Neue Mod-Werte'))+'</span>: '+esc(r.geaendert.join(', ')):'<span>'+esc(txt('Mod-Werte waren schon auf Standard'))+'</span>')+' · <span>'+esc(txt('Parteien auf Standard'))+'</span>'
  +((r.hinweise||[]).length?'<br><span class="klein">'+esc(r.hinweise.join(' · '))+'</span>':'')+'<br><b>'+esc(txt('Jetzt „Anwenden“.'))+'</b>'}
async function spielername(){S=await api('/api/spielername',{name:$('spname').value});zeichne();$('erg').innerHTML='<span class="ok">Spielername gespeichert'+(S.spielername_lobby?' – in der Lobby: „'+esc(S.spielername_lobby)+'“':'')+' – wirkt beim nächsten Start von Diggles</span>'}
async function hostsSpeichern(){S=await api('/api/hosts',{text:$('hosts').value});zeichne();$('erg').innerHTML='<span class="ok">Freundesliste gespeichert – Wiggles liest sie, sobald die Spieleliste offen ist</span>'}
let NETZ=null;
async function netzLaden(){try{const r=await fetch('/api/netz');NETZ=await r.json();const t=[];if(NETZ.heimnetz.length)t.push(txt('Heimnetz')+' '+NETZ.heimnetz.map(esc).join(', '));(NETZ.vpn||[]).forEach(v=>t.push(esc(v.art)+' '+esc(v.ip)));if(NETZ.tailscale.ich)t.push('Internet (Tailscale) '+esc(NETZ.tailscale.ich)+(NETZ.tailscale.name?' – Gerät „'+esc(NETZ.tailscale.name)+'“':''));else t.push(NETZ.tailscale.da?'Tailscale installiert, aber nicht verbunden':'Tailscale nicht installiert (nur für Internet nötig)');$('eigeneadr').innerHTML=t.join(' · ')}catch(e){$('eigeneadr').textContent='nicht ermittelbar'}}
async function tsGeraete(){await netzLaden();const g=(NETZ&&NETZ.tailscale.geraete)||[];if(!g.length){$('tsliste').innerHTML=NETZ&&NETZ.tailscale.da?'Keine anderen Geräte in deinem Tailscale – der Host muss dir seinen PC freigeben („Share“).':'Tailscale ist hier nicht installiert.';return}
$('tsliste').innerHTML=g.map((x,i)=>'<label style="display:block"><input type="checkbox" id="tsg'+i+'"'+(x.online?' checked':'')+'> '+esc(x.name)+' – '+esc(x.ip)+(x.online?'':' (offline)')+'</label>').join('')+'<button onclick="tsUebernehmen()">Ausgewählte in die Liste</button>'}
function tsUebernehmen(){const g=NETZ.tailscale.geraete;const z=$('hosts').value.split('\n').map(x=>x.trim()).filter(x=>x);g.forEach((x,i)=>{if($('tsg'+i).checked&&!z.some(l=>l.split(/[ #]/)[0]===x.ip))z.push(x.ip+' # '+x.name)});$('hosts').value=z.join('\n');$('tsliste').innerHTML='Übernommen – jetzt „Liste speichern“.'}
async function verbindungPruefen(){const z=$('hosts').value.split('\n').map(x=>x.trim()).filter(x=>x&&!x.startsWith('#'));if(!z.length){$('vbstand').textContent='Liste ist leer.';return}$('vbstand').textContent='Prüfe '+z.length+' Adresse(n) …';const r=await api('/api/verbindung',{ziele:z});$('vbstand').innerHTML=r.erg.map(x=>'<div class="'+(x.ok?'ok':'fehler')+'">'+esc(x.ziel)+': '+esc(x.text)+'</div>').join('')}
async function speicherInfo(){const r=await api('/api/speicher_info',{});if(!r.ok){$('spinfo').textContent='–';return}
 $('spinfo').innerHTML=txt('Im Spiel')+': <b>'+r.anzahl+'</b> '+txt('Spielstände')+' ('+r.mb.toLocaleString(spLoc())+' MB)'+(r.archive.length?' · '+txt('Archiv')+': '+r.archive.length+' '+txt('Ordner')+', '+txt('zuletzt')+' '+esc(r.archive[0]):'')+(r.umgezogen?' · <span class="ok">'+r.umgezogen+' '+txt('alte Archiv-Ordner aus data/Gamesave nach Gamesave-Archiv umgezogen')+'</span>':'')+(r.alt_offen?' · <span class="fehler">'+txt('Altes Archiv in data/Gamesave – wird umgezogen, sobald Wiggles beendet ist')+'</span>':'')}
async function speicherArchiv(){const bh=$('spbehalten').checked;const r0=await api('/api/speicher_info',{});if(!r0.ok||!r0.anzahl||(bh&&r0.anzahl<=20)){$('erg').innerHTML='<span class="fehler">'+txt('Keine Spielstände zum Archivieren.')+'</span>';return}
 if(!confirm((bh?txt('Alle Spielstände außer den 20 neuesten ins Archiv verschieben?')+' ('+(r0.anzahl-20)+')':txt('Alle Spielstände ins Archiv verschieben?')+' ('+r0.anzahl+')')+'\n\n'+txt('Sie verschwinden aus der Lade-Liste im Spiel, gelöscht wird nichts. Zurückholen: Dateien aus dem Ordner Gamesave-Archiv zurück nach data/Gamesave schieben.')))return;
 const r=await api('/api/speicher_archiv',{behalten:bh});$('erg').innerHTML=r.ok?'<span class="ok">'+r.anzahl+' '+txt('Spielstände archiviert')+':</span><br><span class="summe">'+esc(r.pfad)+'</span>':'<span class="fehler">'+esc(txt(r.fehler))+'</span>';speicherInfo()}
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
const PF={stil:['auto','ausgewogen','voodoo','knocker','brain','vampyr'],haltung:['normal','aggressiv','defensiv'],ausbreitung:['normal','schnell','sehr_schnell'],ki_ausbau:['ziel','original'],nahrungsdrang:['normal','gering','aus'],feuerstellen:['auto','1','2','3','4','5','6'],ki_hilfe:['aus','leicht','stark'],ki_grabhilfe:['aus','normal','stark'],ki_arbeit:['1_2','2_3','3_4'],ki_training:['original','2','5','10','20'],zwerge:['0','1','2','3','4','5','6','7','8','9','10','12','15','20','25'],werkzeug:['keine','einfach','gut','profi'],waffen:['keine','einfach','gut','profi'],erfahrung:['0','5','10','15','25'],lebensdauer:['50','75','100','125','150','200','300','400','500','1000'],geburten:['original','1','2','3','4','5','6','8','10','12','15','20','25','30'],hoechstzahl:['original','5','8','10','12','15','20','25','30','40','50','60','80','100','120','150','200'],mindest_laune:['0','20','30','40','50','60','70','80'],mindest_wach:['0','20','30','40','50','60','70','80'],mindest_nahrung:['0','20','30','40','50','60','70','80'],baby_klau:['original','neu'],funde:['zivilisation','welt'],fund_kristall:['5','10','15','20','25','30','40','50','60','80','100'],ki_trupp:['original','3','5','8','12','20'],ki_angriff:['original','nie','60','40','20','10'],ki_ersatz:['aus','an'],ki_truppwahl:['original','erfahren'],ki_nachsetzen:['an','aus'],ki_platz:['neu','original'],ki_rueckbau:['an','aus']};
const VOLK=['lebensdauer','geburten','hoechstzahl','mindest_laune','mindest_wach','mindest_nahrung','baby_klau','funde','fund_kristall'];const KAMPF=['ki_trupp','ki_angriff','ki_ersatz','ki_truppwahl','ki_nachsetzen'];
const PSTD={lebensdauer:'100',fund_kristall:'20'};const pstd=k=>PSTD[k]||PF[k][0];
function cgsW(k,d){const m=cgs();return m?+((m.einstellungen||{})[k]||d):d}
function optText(k,v){if(k=='ki_trupp')return v=='original'?'Original':v+' Zwerge';if(k=='ki_angriff')return v=='original'?'Original':v=='nie'?txt('nie'):txt('alle')+' '+v+' min';if(k=='lebensdauer')return v+'% · '+Math.round(cgsW('MAX_AGE',24)*v/100)+' T.';if(k=='geburten')return v=='original'?'Original':v+' je Std.';if(k=='hoechstzahl')return v=='original'?'Original (7–22)':'höchstens '+v;if(k.startsWith('mindest_'))return v=='0'?'aus':v+' %';if(k=='funde')return v=='welt'?'nach Welt (Original-Kampagne)':'nach Zivilisationsstufe';if(k=='fund_kristall')return v+' % Kristallerz';if(k=='baby_klau')return v=='neu'?'neu anfangen (0, Start-Gehirn)':'Werte behalten (Original)';if(k=='ki_ausbau')return v=='ziel'?'Ziel (Ausrüstung)':'Original';if(k=='ki_arbeit')return {'1_2':'½ (Original)','2_3':'⅔','3_4':'¾'}[v]||v;if(k=='ausbreitung')return v=='sehr_schnell'?'sehr schnell':v;return v}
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
const PN={funde:'Funde beim Graben',fund_kristall:'Kristallerz (Welt)',baby_klau:'Geklaute Babys',ki_platz:'KI-Bauplatz',ki_rueckbau:'KI-Rückbau',ki_nachsetzen:'Nachsetzen',ki_trupp:'Truppgröße',ki_angriff:'Angriffe',ki_ersatz:'Gefallene ersetzen',ki_truppwahl:'Truppauswahl',ki_ausbau:'KI-Ausbau',feuerstellen:'KI-Feuerst.',ki_hilfe:'KI-Hilfe',ki_grabhilfe:'KI-Grabhilfe',ki_arbeit:'KI-Arbeit',ki_training:'KI-Training',lebensdauer:'Lebensdauer',mindest_laune:'Mindest-Laune',mindest_wach:'Mindest-Wachheit',mindest_nahrung:'Mindest-Nahrung',nahrungsdrang:'KI-Nahrung',geburten:'Geburtenrate',hoechstzahl:'Höchstzahl',stil:'Stil',haltung:'Haltung',ausbreitung:'Ausbreitung',zwerge:'+Zwerge',werkzeug:'Werkzeug',waffen:'Waffen',erfahrung:'Erfahrung +%'};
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
  const zus=[(e.erfahrung&&e.erfahrung!='0')?txt('alle')+' +'+e.erfahrung+' %':'',nn?nn+' custom':''].filter(x=>x).join(', ')||((String(e.gehirn)=='100'&&String(e.gehirn_max)=='200')?'Original':'Standard');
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
 const m=E.mods.find(x=>x.id==id);$('erg').innerHTML='<span class="ok">'+esc(txt(m?m.titel:id))+' '+esc(txt(an?'an':'aus'))+'</span> – neue Auswahl ('+wahl.length+' Mods, Reihenfolge wie '+esc(E.basis_name)+'). Zum Einbauen „Anwenden“; die Prüfsumme ändert sich, der Mitspieler braucht dieselbe Auswahl (Pack-Code).'}
function einfachUebernehmen(){if(!einfachOK())return;const E=S.einfach;const aus=einfachAus(E,wahl);wahl=einfachWahl(E,aus);$('packname').value=einfachPackName(aus);packSel=E.basis_name;zeichne();
 $('erg').innerHTML='<span class="ok">Auswahl auf das Basis-Pack '+esc(E.basis_name)+' umgestellt</span>'+(aus.length?' (ohne '+aus.length+' Schalter, wie angezeigt)':' (alle Schalter an)')+' – zum Einbauen „Anwenden“'}
function einfachEinstGeaendert(m){return (m.einstellungen_def||[]).filter(e=>e.standard!==undefined&&e.standard!==null&&e.standard!==''&&String((m.einstellungen||{})[e.id])!=String(e.standard)).length}
function einfachToggle(d){const k=d.dataset.ein;if(d.open)EIN_AUF.add(k);else EIN_AUF.delete(k);lsSchreiben('dre_einfach_auf',EIN_AUF);if(d.open&&d.querySelector('.einst-leer'))zeichneEinfach()}
function einfachEinst(x,km){if(!km||!(km.einstellungen_def||[]).length)return '';const k='einst:'+x.schluessel;const n=km.einstellungen_def.length,g=einfachEinstGeaendert(km);
 return '<details class="einst" data-ein="'+esc(k)+'" '+(EIN_AUF.has(k)?'open':'')+' ontoggle="einfachToggle(this)"><summary>Einstellungen ('+n+')'+(g?' – '+g+' geändert':'')+'</summary>'+(EIN_AUF.has(k)?einstHtml(km)+'<div class="klein">Jede Änderung ergibt eine neue Prüfsumme – danach „Anwenden“ und den Pack-Code an den Mitspieler schicken.</div>':'<div class="einst-leer"></div>')+'</details>'}
function zeichneEinfach(){const el=$('einfach');if(!el)return;
 if(!einfachOK()){el.innerHTML='<div class="ewarn">Einfach-Ansicht nicht verfügbar: '+esc((S.einfach&&S.einfach.fehler)||'keine Daten')+'<br>Bitte die Entwickler-Ansicht benutzen oder decomp/modmanager/einfach.json prüfen.</div>';$('einfachaktiv').innerHTML='';$('ebkopf').innerHTML='';return}
 const E=S.einfach,km=id=>S.mods.find(x=>x.id==id),passt=einfachPasst(),aus=einfachAus(E,wahl),w=new Set(wahl);
 const nSch=E.mods.filter(m=>EINFACH_SCHALTER.includes(m.art)).length;
 let h=(passt?'':'<div class="ewarn"><b>Die aktuelle Auswahl ist eine Entwickler-Auswahl</b> ('+wahl.length+' Mods, anderer Pack, andere Fassungen oder Reihenfolge). Die Haken unten zeigen nur an. <button class="klein" style="padding:2px 10px" onclick="einfachUebernehmen()">Auf das Basis-Pack umstellen (Haken wie angezeigt)</button></div>')
  +'<div>'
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
    +'<div><span class="name">'+esc(x.titel)+'</span>'+(anh.length?' <span class="klein">+ '+esc(anh.map(a=>txt(a.titel)).join(', '))+'</span>':'')+(x.fehlt?' <span class="fehler klein">(Ordner fehlt)</span>':'')
    +(x.info?'<div class="klein">'+esc(x.info)+'</div>':'')+einfachEinst(x,m)+'</div>'
    +(x.mp_pflicht?'<span class="epflicht" title="Ohne diesen Mod laufen Mehrspieler/Koop fehlerhaft">MP-Pflicht</span>':'<span></span>')+'</div>'}).join('');
  h+=lok.map(x=>{const an=!!(S.lokal||{})[x.schalter_datei];return '<div class="eschalter"><input type="checkbox" '+(an?'checked':'')+' title="'+'Nur auf diesem PC – ändert die Prüfsumme nicht, der Mitspieler entscheidet selbst'+'" onchange="lokalSetze(\''+esc(x.schalter_datei)+'\',this.checked)">'
    +'<div><span class="name">'+esc(x.titel)+'</span> <span class="klein">'+'nur dieser PC'+'</span>'+(x.info?'<div class="klein">'+esc(x.info)+'</div>':'')+'</div><span></span></div>'}).join('');
  h+=fe.map(x=>{const m=km(x.kat_id);return '<div class="eschalter"><span class="efest" title="Immer eingebaut – andere Mods bauen darauf auf">✔</span><div><span class="name">'+esc(x.titel)+'</span> <span class="klein">immer an</span>'
    +(x.info?'<div class="klein">'+esc(x.info)+'</div>':'')+einfachEinst(x,m)+'</div>'+(x.mp_pflicht?'<span class="epflicht">MP-Pflicht</span>':'<span></span>')+'</div>'}).join('');
  if(fest.length){const k='fest:'+g.id;h+='<details class="eliste" data-ein="'+esc(k)+'" '+(EIN_AUF.has(k)?'open':'')+' ontoggle="einfachToggle(this)"><summary>Was ist alles drin? '+fest.length+(fest.length==1?' Mod':' Mods')+' immer an'+(fest.some(x=>x.mp_pflicht)?' ('+fest.filter(x=>x.mp_pflicht).length+' davon MP-Pflicht)':'')+'</summary><ul>'
   +fest.map(x=>'<li title="'+esc(x.id)+'"><b>'+esc(x.titel)+'</b>'+(x.info?' – '+esc(txt(x.info)):'')+(x.mp_pflicht?' <span class="epflicht">MP</span>':'')+(x.fehlt?(x.sprachmod?' <span class="klein">(andere Sprachfassung, entfällt)</span>':' <span class="fehler">(Ordner fehlt)</span>'):'')+(w.has(x.id)?'':' <span class="fehler">(nicht in der Auswahl)</span>')+'</li>').join('')+'</ul></details>'}
  h+='</details>'}
 el.innerHTML=h;
 $('ebkopf').innerHTML='<b>Eingebaut:</b> '+(S.aktiv&&S.aktiv.pack?esc(S.aktiv.pack)+' · <span class="summe" title="Prüfsumme – muss beim Mitspieler gleich sein">'+esc(S.aktiv.pruefsumme)+'</span>':'<span>nichts (Originalzustand)</span>');
 $('einfachaktiv').innerHTML=(passt?'<span>Auswahl:</span> '+esc(aus.length?E.basis_name+' ohne '+aus.length+' Schalter':E.basis_name)+' ('+wahl.length+' Mods)':'<span class="fehler">Entwickler-Auswahl ('+wahl.length+' Mods) – siehe links.</span>')}
function zeichne(){autoFuellen();try{const ak=(S.aktiv&&S.aktiv.mods)||[];/* W2638 (10.12.): Sprachfassungen ohne Ordner (BugFixText_en auf einem deutschen PC) laesst dre_pack beim Anwenden aus -> beim Vergleich ebenso */const wn=wahl.filter(id=>!(/(^|\/)BugFixText_/.test(id)&&!(S.mods||[]).some(x=>x.id==id))).map(id=>{const m=(S.mods||[]).find(x=>x.id==id);return m?m.name:id});if($('ungespeichert'))$('ungespeichert').style.display=(ak.length&&wn.join('|')!=ak.join('|'))?'':'none'}catch(e){}/* M8 */if($('spname')&&document.activeElement!==$('spname'))$('spname').value=S.spielername||'';if($('lstufe')&&document.activeElement!==$('lstufe'))$('lstufe').value=S.laufzeitstufe||'';parteienZeichnen();$('koop').checked=!!S.koop;if(document.activeElement!==$('hosts'))$('hosts').value=S.hosts||'';$('vsicht').checked=!!S.volle_sicht;if($('glatt'))$('glatt').checked=S.glaetten!==false;if($('hoehlen'))$('hoehlen').checked=S.hoehlen!==false;hzZeichnen();if($('marken'))$('marken').value=String(S.marken===undefined?1:S.marken);if($('seqkamera'))$('seqkamera').checked=S.seqkamera!==false;if($('seqton')){$('seqton').checked=S.seqton!==false;$('seqton').disabled=S.seqkamera===false}if(S.turbo){$('tscroll').checked=!!S.turbo[0];$('tmax').value=String(S.turbo[1]>=8?8:4)}$('abst').value=S.abstand||'1.0';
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
    ${auf?`<div>${esc(m.beschreibung)}</div>${einstHtml(m)}<div class="klein"><span>${esc(txt(m.aenderungen+' Änderungen'+(m.dateien?', '+m.dateien+' Dateien':'')+(m.uebersprungen?', '+m.uebersprungen+' passen nicht auf Steam (übersprungen)':'')))}</span> · <span>${esc(txt(m.herkunft))}</span>${m.lizenz?' · <span>'+esc(txt(m.lizenz))+'</span>':''}</div>`:''}</div>
    <span class="ampel ${esc(m.mp)}" title="${esc(m.mp_beleg)}">MP: ${esc(mpTxt(m.mp))}</span></div>`}).join('')+'</details>'}).join('');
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
 return `<div class="mod buendel${auf?' auf':''}"><input type="checkbox" ${alle?'checked':''} ${teil?'data-teil="1"':''} title="${teil?n+' '+txt('von')+' '+x.ms.length+' '+txt('gewählt – Klick wählt alle'):'alle '+x.ms.length+' an/aus'}" onchange="buendelSetze('${esc(x.b.name)}',this.checked)">
  <div><div class="modkopf" onclick="buendelToggle('${esc(x.b.name)}')" title="${auf?'einklappen':'einzelne Mods zeigen'}"><span class="pfeil">▸</span><span class="name">${esc(x.b.name)}</span> <span class="klein">${x.ms.length} Mods${teil?' · '+n+' gewählt':''}</span></div>
  <div class="klein">${esc(x.b.text)}</div>${auf?'<div class="mitglieder">'+x.ms.map(m=>`<label class="klein" title="${esc(m.beschreibung)}"><input type="checkbox" ${wahl.includes(m.id)?'checked':''} onchange="setze('${esc(m.id)}',this.checked)"> ${esc(m.name)} <span class="klein">${esc(m.version)}</span></label>`).join('')+'</div>':''}</div>
  <span class="ampel ${esc(mp.length==1?mp[0]:'gemischt')}" title="${esc(mp.map(mpTxt).join(', '))}">MP: ${esc(mp.length==1?mpTxt(mp[0]):txt('gemischt'))}</span></div>`}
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
  $('erg').innerHTML=r.ok?`<span class="ok">Fertig eingebaut</span> (${ng} ${esc(txt('Dateien geändert'))}, ${r.log.length-ng} ${esc(txt('schon richtig'))}) · ${esc(txt('Prüfsumme'))} <span class="summe">${r.pruefsumme}</span><pre>${r.log.map(l=>l.was+'  '+esc(l.datei)).join('\n')}</pre>`:'<span class="fehler">'+(r.spiel_laeuft?esc(txt(r.fehler)):'Abbruch, nichts geändert: '+esc(r.fehler))+'</span>';
  S=await api('/api/stand');zeichne()}
new MutationObserver(()=>{const h=$('erg').innerHTML.split(/<br>|<pre>/)[0];if(h&&h!='–')toast(h,/class="fehler"/.test(h))}).observe($('erg'),{childList:true,subtree:true,characterData:true});
spracheStart();
/* C2 (Nutzer 10.12.): nach einem Absturz einmal fragen, ob ein Fehlerbericht gemacht werden soll */
/* C2 v2 (Nutzer 10.12. 15:10, Testliste 13): „Fehlerbericht senden“ direkt im Hinweis (packen + senden in einem Schritt, Ergebnis im Hinweis);
   „Nur erstellen“ wie bisher. Die Prüfung läuft jetzt auch von selbst: wenn Wiggles endet (spielLaeuftPruefen) und alle 30 s. */
async function absturzPruefen(){let a;try{a=await (await fetch('/api/absturz')).json()}catch(e){return}if(!a||!a.neu)return;const b=$('absturz');
 if(b.style.display!=='none'&&b.dataset.schl===a.schluessel&&b.dataset.tx===txt('Fehlerbericht senden?'))return;b.dataset.schl=a.schluessel;b.dataset.tx=txt('Fehlerbericht senden?');   /* v1.1.6: neu zeichnen, wenn die Uebersetzung erst nach dem ersten Zeichnen geladen war */
 b.innerHTML='<b>'+esc(txt('Wiggles ist zuletzt abgestürzt'))+'</b> <span class="klein">('+esc(a.zeit)+(a.adresse?', '+esc(a.adresse):'')+')</span> – '+esc(txt('Fehlerbericht senden?'))+
  ' <button class="haupt" id="abssend">'+esc(txt('Fehlerbericht senden'))+'</button> <button id="absja">'+esc(txt('Nur erstellen'))+'</button> <button id="absnein">'+esc(txt('Nein danke'))+'</button>'+
  '<div class="klein" id="absinfo" style="margin-top:4px">'+esc(txt('Der Bericht enthält die Protokolle (IP-Adressen und Rechnernamen unkenntlich), den Pack-Stand und den neuesten Spielstand und geht an den Fehler-Kanal der Entwickler (Discord) – ein eigenes Discord-Konto brauchst du dafür nicht.'))+'</div>';b.style.display='';
 const fertig=()=>api('/api/absturz_gesehen',{schluessel:a.schluessel},{still:1});
 $('absnein').onclick=()=>{fertig();b.style.display='none'};
 $('absja').onclick=async()=>{fertig();b.style.display='none';const n=$('bnotiz');if(n){n.value='Absturz '+a.zeile+'\n'+n.value;n.scrollIntoView({behavior:'smooth',block:'center'})}await berichtPacken()};
 $('abssend').onclick=async()=>{fertig();for(const x of b.querySelectorAll('button'))x.disabled=true;const i=$('absinfo');i.textContent=txt('Wird gepackt …');
  let r;try{r=await api('/api/bericht_packen',{spielstand:'',notiz:'Absturz '+a.zeile})}catch(e){r={ok:false,fehler:String(e)}}
  if(!r.ok){i.innerHTML='<span class="fehler">'+esc(r.fehler||'Fehler')+'</span>';return}
  i.textContent=txt('Wird gesendet …');let s2;try{s2=await api('/api/bericht_senden',{datei:r.datei})}catch(e){s2={ok:false,fehler:String(e)}}
  if(s2.ok){i.innerHTML='<span class="ok">'+esc(txt('Bericht gesendet – danke!'))+'</span>';setTimeout(()=>{b.style.display='none'},6000)}
  else i.innerHTML='<span class="fehler">'+esc(s2.fehler||'Fehler')+'</span> <span class="klein">'+esc(r.datei)+'</span>'}}
setInterval(()=>{if(!document.hidden)absturzPruefen()},30000);
/* Plan 1212 Punkt 6 (Nutzer 10.12.): Offene Spiele – Lobbys/laufende Partien der Hosts aus der Mitspieler-Liste (Hülle ab nacht123, UDP 12346) */
const OS_MODUS={DM:'Gefecht',CW:'Counter Wiggles',CTF:'Capture the Flag',Koop:'Koop-Kampagne','Lade-Lobby':'Spielstand laden'};
function osSchalter(){localStorage.setItem('dre_os',JSON.stringify({l:$('oslobby').checked,r:$('oslauf').checked}));osLaden()}
(function(){let w={l:true,r:true};try{w=Object.assign(w,JSON.parse(localStorage.getItem('dre_os')||'{}'))}catch(e){}$('oslobby').checked=w.l;$('oslauf').checked=w.r})();
function osKarte(k,n){k=String(k||'');if(!k||k=='?'||k=='none')return txt('Karte noch nicht gewählt');if(n&&k!='generiert')return String(n);   /* 16.12.: Name aus der Kartendatei (W3074) */   /* W2739: Hülle meldet ? solange keine Karte gewählt ist */
 if(k=='generiert')return txt('Zufallskarte');return k.replace(/\.tcl$/,'').replace(/^multi_/,'').replace(/^(dm|cw|ctf|koop)_/,'').replace(/^dre_/,'').replace(/_/g,' ')}
async function osLaden(){let r;try{r=await api('/api/offene_spiele',{},{still:1})}catch(e){return}const b=$('osliste');if(!r||!r.ok)return;
 const z=(r.spiele||[]).filter(s=>(s.zustand=='lobby'&&$('oslobby').checked)||(s.zustand=='laeuft'&&$('oslauf').checked));
 if(!z.length){b.textContent=r.gefragt?txt('Keine offenen Spiele')+' ('+r.antworten+' '+txt('Hosts antworten')+')':txt('Keine offenen Spiele im Heimnetz. Für Spiele übers Internet unten Host-Adressen eintragen.');return}
 b.innerHTML=z.map((s,i)=>{const sp=(s.spieler||[]).map(esc).join(', ');
  const zu=s.zustand=='lobby'?'<b class="ok">'+esc(txt('Lobby offen'))+'</b>':'<b>'+esc(txt('läuft seit'))+' '+Math.max(1,Math.round((s.seit||0)/60))+' min</b>';
  const regeln=[(s.friedenswand>=0?txt('Friedenswand')+' '+s.friedenswand+' min':''),(s.volle_sicht!==undefined?txt('Volle Sicht')+' '+txt(s.volle_sicht?'erlaubt':'aus'):'')].filter(x=>x).join(' · ');
  const st=s.gleich?'<span class="ok">✔ '+esc(txt('gleicher Stand'))+'</span>':'<span class="fehler">'+esc(txt('(andere Mods)'))+'</span> <button class="klein" onclick="osUebernehmen(\''+esc(s.ip)+'\')">'+esc(txt('Version übernehmen'))+'</button>';
  return '<div style="margin:6px 0;padding:6px;border:1px solid var(--rand);border-radius:6px"><b>'+esc(s.host||s.name_liste)+'</b> <span class="klein">('+esc(s.name_liste)+')</span> – '+zu+' – '+esc(txt(OS_MODUS[s.modus]||s.modus||''))+(s.karte?', '+esc(osKarte(s.karte,s.karte_name)):'')+
   '<br>'+esc(txt('Spieler'))+' '+(s.belegt||0)+'/'+(s.plaetze||'?')+(sp?' ('+sp+')':'')+(s.frei?' – '+s.frei+' '+esc(txt('frei')):'')+(regeln?' · '+esc(regeln):'')+
   '<br>'+esc(txt('Stand'))+': '+esc(s.pack||'?')+' '+esc(String(s.summe||'').slice(0,8))+' '+st+'</div>'}).join('')}
async function osUebernehmen(ip){const r=await api('/api/host_packcode',{ip:ip});if(!r||!r.ok){alert(txt(r&&r.fehler||'Fehler'));return}pcEinOeffnen();$('pceinfeld').value=r.code;await packCodeEin()}
setInterval(()=>{if(!document.hidden)osLaden()},10000);osLaden();document.addEventListener('visibilitychange',()=>{if(!document.hidden)osLaden()});   /* W2748: beim Zurückkommen sofort auffrischen */
absturzPruefen();einbauPruefen();
/* C4 (Nutzer 10.12.): Host-Stand übernehmen – die Hülle legt den Pack-Code des Hosts beim Beitritt ab (nur wenn der Stand anders ist) */
/* 13.12. abends (Hülle 128h): Editor-Karte des Hosts übernehmen (fehlt hier oder ist anders) */
let HK_ZEIT=0;async function hostKartePruefen(){let r;try{r=await api('/api/host_karte',{},{still:1})}catch(e){return}const b=$('hostkarte');if(!b||!r||!r.neu||r.zeit==HK_ZEIT)return;HK_ZEIT=r.zeit;
 b.innerHTML='<b>'+esc(txt(r.vorhanden?'Der Host spielt eine andere Fassung deiner Karte':'Der Host spielt eine Karte, die hier fehlt'))+'</b> <span class="klein">(„'+esc(r.titel)+'“)</span> – '+esc(txt('übernehmen? Danach die Lobby kurz verlassen und neu beitreten.'))+
  ' <button class="haupt" id="hkja" title="'+esc(txt('Die Karte wird wie beim Import geprüft und neu geschrieben (nur Inhalt aus dem Karteneditor). Eine eigene gleichnamige Karte wird vorher gesichert.'))+'">'+esc(txt('Karte übernehmen'))+'</button> <button id="hknein">'+esc(txt('Nein danke'))+'</button> <span id="hkst" class="klein"></span>';
 b.style.display='';
 $('hknein').onclick=()=>{api('/api/host_karte_gesehen',{zeit:r.zeit},{still:1});b.style.display='none'};
 $('hkja').onclick=async()=>{const k=$('hkja');k.disabled=true;let u=null;try{u=await api('/api/host_karte_uebernehmen',{})}catch(e){}
  if(u&&u.ok){$('hkst').innerHTML='<span class="ok">'+esc(txt('Karte übernommen:'))+' '+esc(u.titel)+'</span>'+(u.genau?'':' '+esc(txt('(vom Editor neu geschrieben)')));k.remove();$('hknein').textContent=txt('Schließen');$('hknein').onclick=()=>{b.style.display='none'}}
  else{k.disabled=false;$('hkst').innerHTML='<span class="fehler">'+esc(u&&u.fehler||txt('Fehler'))+'</span>'}}}
let HP_ZEIT=0;async function hostPackPruefen(){let r;try{r=await api('/api/host_pack',{},{still:1})}catch(e){return}const b=$('hostpack');if(!r||!r.neu||r.zeit==HP_ZEIT)return;HP_ZEIT=r.zeit;
 const weg=()=>{api('/api/host_pack_gesehen',{zeit:r.zeit});b.style.display='none'};
 b.innerHTML='<b>'+esc(txt('Der Host nutzt einen anderen Stand'))+'</b> <span class="klein">(„'+esc(r.name)+'“ · '+esc((r.summe||'?').slice(0,8))+')</span> – '+
  (r.fehlt&&r.fehlt.length?'<span class="fehler">'+esc(txt('Hier fehlen Mods – bitte Diggles United aktualisieren (oben „Nach Update suchen“).'))+'</span> ':esc(txt('übernehmen? Danach Wiggles beenden, „Anwenden“ und neu starten.'))+' <button class="haupt" id="hpja">'+esc(txt('Übernehmen'))+'</button> ')+
  '<button id="hpnein">'+esc(txt('Nein danke'))+'</button>';b.style.display='';
 $('hpnein').onclick=weg;if($('hpja'))$('hpja').onclick=async()=>{weg();pcEinOeffnen();$('pceinfeld').value=r.code;await packCodeEin()}}
/* C5 (Nutzer 10.12.): Einrichtungs-Assistent beim ersten Start – Sprache, Spielordner, Spielername, Release-Zustand + Anwenden, Spiel starten.
   Der Schritt steht in localStorage (der Sprachwechsel lädt die Seite neu). */
let ASSI=null;
function assiZeigen(n){localStorage.setItem('dre_assi',String(n));const b=$('assiinhalt');$('assi').style.display='flex';$('assischritt').textContent=txt('Schritt')+' '+n+' / 5';
 if(n==1){$('assititel').textContent=txt('Willkommen bei Diggles United');b.innerHTML='<p>Sprache / Language / Język:</p><div class="reihe"><button class="haupt" onclick="assiSprache(\'de\')">Deutsch</button><button class="haupt" onclick="assiSprache(\'en\')">English</button><button class="haupt" onclick="assiSprache(\'pl\')">Polski</button></div>'}
 else if(n==2){$('assititel').textContent=txt('Spielordner');const g=(ASSI&&ASSI.gefunden)||[];
  b.innerHTML='<p>'+esc(txt('Wo ist Diggles installiert? (Ordner mit Diggles.exe und dem Unterordner data)'))+'</p>'+(g.length?g.map((x,i)=>'<label class="reihe"><input type="radio" name="assisp" value="'+esc(x.pfad)+'"'+(i?'':' checked')+'> '+esc(x.art)+': <span class="klein">'+esc(x.pfad)+'</span></label>').join(''):'<p class="klein">'+esc(txt('Nichts gefunden – bitte den Pfad eintragen.'))+'</p>')+
  '<label class="reihe"><input type="radio" name="assisp" value=""'+(g.length?'':' checked')+'> '+esc(txt('anderer Ordner:'))+' <input id="assipfad" style="flex:1" placeholder="C:\\...\\Diggles"></label><div class="reihe"><button class="haupt" onclick="assiOrdner()">'+esc(txt('Weiter'))+'</button></div><div id="assimeld" class="klein"></div>'}
 else if(n==3){$('assititel').textContent=txt('Spielername');b.innerHTML='<p>'+esc(txt('So heißt du in der Mehrspieler-Lobby:'))+'</p><div class="reihe"><input id="assiname" style="flex:1" maxlength="20" value="'+esc((S&&S.spielername)||'')+'"><button class="haupt" onclick="assiName()">'+esc(txt('Weiter'))+'</button></div>'}
 else if(n==4){$('assititel').textContent=txt('Mods einbauen');b.innerHTML='<p>'+esc(txt('Diggles United baut jetzt den empfohlenen Stand (Release-Zustand) ins Spiel ein. Wiggles muss dafür beendet sein.'))+'</p><div class="reihe"><button class="haupt" id="assiein" onclick="assiEinbauen()">'+esc(txt('Einbauen'))+'</button></div><div id="assimeld" class="klein"></div>'}
 else{$('assititel').textContent=txt('Fertig');b.innerHTML='<p>'+esc(txt('Alles eingerichtet. Viel Spaß!'))+'</p><div class="reihe"><button class="haupt" onclick="assiFertig();spielStarten()">'+esc(txt('Spiel starten'))+'</button><button onclick="assiFertig()">'+esc(txt('Schließen'))+'</button></div>'}}
async function assiSprache(l){await api('/api/sprache',{sprache:l});localStorage.setItem('dre_assi','2');location.href='/'}
async function assiOrdner(){const w=document.querySelector('input[name=assisp]:checked');const p=(w&&w.value)||$('assipfad').value.trim();if(!p)return;
 S=await api('/api/einstellungen',{spielordner:p});if(!S.spiel_ok){$('assimeld').innerHTML='<span class="fehler">'+esc(txt('Dort ist kein Diggles (Unterordner data fehlt).'))+'</span>';return}zeichne();assiZeigen(3)}
async function assiName(){const n=$('assiname').value.trim();if(n){$('spname')&&($('spname').value=n);S=await api('/api/spielername',{name:n});zeichne()}assiZeigen(4)}
async function assiEinbauen(){$('assiein').disabled=true;$('assimeld').textContent=txt('Wird eingebaut …');const c0=window.confirm;window.confirm=()=>true;
 try{if(ANSICHT!='einfach')ansicht('einfach');await releaseZustand();await anwendenJa()}finally{window.confirm=c0}
 const ok=/class="ok"/.test($('erg').innerHTML);$('assimeld').innerHTML=$('erg').innerHTML.split('<pre>')[0];if(ok)setTimeout(()=>assiZeigen(5),1200);else $('assiein').disabled=false}
async function assiFertig(){localStorage.removeItem('dre_assi');$('assi').style.display='none';await api('/api/eingerichtet',{})}
async function assiStart(){const s=localStorage.getItem('dre_assi');try{ASSI=await api('/api/assistent',{})}catch(e){return}if(s){assiZeigen(+s||1);return}if(ASSI.zeigen)assiZeigen(1)}
setTimeout(assiStart,600);
/* C9 (Nutzer 10.12.): Letzte Partien – Werte aus dem Mod partie_statistik; „Als Bild kopieren“ zeichnet eine eigene Grafik (keine Spieltexturen) */
let PA=[],PAsel=0,PAi=0,PAjetzt=0;
const PTSP=[['zw','Zwerge'],['zwmax','Höchststand'],['geb','Geburten'],['tod','Tode'],['pst','Pilzstämme'],['eis','Eisenerz'],['gold','Golderz'],['kri','Kristallerz'],['baumax','Gebäude'],['erf','Erfindungen']];
function ptZeit(s){s=Math.round(s||0);const h=Math.floor(s/3600),m=Math.floor(s%3600/60);return (h?h+' h ':'')+m+' min'}
function ptName(x,p){const n=x.namen&&x.namen[String(p.partei)];if(n)return n+(p.partei==x.ich?' ('+txt('du')+')':'');return p.partei==x.ich?txt('Du'):txt('Spieler')+' '+(p.partei+1)}
function ptKopf(x){const d=new Date(x.id*1000);return d.toLocaleDateString(spLoc())+' '+d.toLocaleTimeString(spLoc(), {hour:'2-digit',minute:'2-digit'})+' · '+txt(x.mp?'Mehrspieler':'Allein')+' · '+txt('Spielzeit')+' '+ptZeit(x.spielzeit)+(PAjetzt-x.stand<30?' · '+txt('läuft'):'')}
async function partienAuf(){$('partienfenster').style.display='flex';sgLaden();await partienZeigen();clearInterval(PAi);PAi=setInterval(()=>{if(!document.hidden)partienZeigen()},10000)}
function partienZu(){$('partienfenster').style.display='none';clearInterval(PAi)}
async function partienZeigen(){let r;try{r=await (await fetch('/api/partien')).json()}catch(e){return}PA=r.partien||[];PAjetzt=r.jetzt||0;const b=$('partieninhalt');
 if(!PA.length){b.innerHTML='<p>'+esc(txt('Noch keine Partie gezählt. Die Statistik braucht den Mod „partie_statistik“ (Hülle ab nacht117) und zählt während einer laufenden Partie alle 5 s.'))+'</p>';return}
 if(PAsel>=PA.length)PAsel=0;
 b.innerHTML='<div class="reihe"><select id="ptwahl" onchange="PAsel=+this.value;partienZeigen()">'+PA.map((x,i)=>'<option value="'+i+'"'+(i==PAsel?' selected':'')+'>'+esc(ptKopf(x))+'</option>').join('')+'</select></div>'+
  '<table class="pttab" style="width:100%;border-collapse:collapse;margin-top:8px"><tr><th style="text-align:left">'+esc(txt('Spieler'))+'</th>'+PTSP.map(s=>'<th>'+esc(txt(s[1]))+'</th>').join('')+'</tr>'+
  (PA[PAsel].spieler||[]).map(p=>'<tr><td>'+esc(ptName(PA[PAsel],p))+'</td>'+PTSP.map(s=>'<td style="text-align:center">'+(p[s[0]]|0)+'</td>').join('')+'</tr>').join('')+'</table>'+
  '<p class="klein">'+esc(txt('Zwerge = jetzt, Höchststand = meiste Zwerge, Gebäude = Höchststand. Im Mehrspieler zählt der Host. Pilzstämme, Eisenerz, Golderz, Kristallerz = verarbeitet (in Produktion oder Bau verbraucht).'))+'</p>'}
/* C9 v2 (Nutzer 10.12. 13:05): Stil „Menü-Höhle“ – Fels, Symbole und Menüschrift (Percolator) aus dem Spielordner (/api/spielgrafik). */
let SG=null,SGlauf=null;
function tgaLesen(buf){const u=new Uint8Array(buf),dv=new DataView(buf),typ=u[2],w=dv.getUint16(12,true),h=dv.getUint16(14,true),bp=u[16]/8,oben=(u[17]&0x20)!=0;
 if(!(typ==2||typ==10)||!(bp==3||bp==4)||!w||!h)throw new Error('tga');let o=18+u[0]+(u[1]?dv.getUint16(5,true)*Math.ceil(u[7]/8):0);const px=new Uint8ClampedArray(w*h*4);let i=0;
 const setz=a=>{const q=i*4;px[q]=u[a+2];px[q+1]=u[a+1];px[q+2]=u[a];px[q+3]=bp==4?u[a+3]:255;i++};
 if(typ==2){while(i<w*h){setz(o);o+=bp}}else{while(i<w*h){const k=u[o++],n=(k&127)+1;if(k&128){for(let j=0;j<n&&i<w*h;j++)setz(o);o+=bp}else for(let j=0;j<n&&i<w*h;j++){setz(o);o+=bp}}}
 const t=document.createElement('canvas');t.width=w;t.height=h;t.getContext('2d').putImageData(new ImageData(px,w,h),0,0);if(oben)return t;
 const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');g.translate(0,h);g.scale(1,-1);g.drawImage(t,0,0);return c}
function kftLesen(buf){const dv=new DataView(buf),u8=new Uint8Array(buf),hoehe=dv.getInt32(0,true),n=dv.getInt32(8,true),np=dv.getInt32(12,true),tab=[];
 for(let i=0;i<256;i++)tab.push(dv.getInt16(0x10+i*2,true));const p0=0x210+n*12,k0=p0+np*3,W=1024,gl=[];let x=0,y=0,zl=0;
 for(let i=0;i<n;i++){const b=0x210+i*12,vor=dv.getInt32(b,true),cnt=dv.getInt32(b+4,true),st=dv.getInt32(b+8,true);let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9;
  for(let k=0;k<cnt;k++){const o=p0+(st+k)*3,px=u8[o],py=dv.getInt8(o+1);x0=Math.min(x0,px);x1=Math.max(x1,px);y0=Math.min(y0,py);y1=Math.max(y1,py)}
  const w=cnt?x1-x0+1:0,hh=cnt?y1-y0+1:0;if(x+w+2>W){x=0;y+=zl+2;zl=0}gl.push([vor,x,y,w,hh,cnt?x0:0,cnt?y0:0,cnt,st]);x+=w+2;zl=Math.max(zl,hh)}
 const H=y+zl+2,c=document.createElement('canvas');c.width=W;c.height=H;const cx=c.getContext('2d'),id=cx.createImageData(W,H);
 for(const e of gl)for(let k=0;k<e[7];k++){const o=p0+(e[8]+k)*3,q=((e[2]+dv.getInt8(o+1)-e[6])*W+e[1]+u8[o]-e[5])*4;id.data[q]=id.data[q+1]=id.data[q+2]=255;id.data[q+3]=Math.min(255,u8[o+2]*17)}
 cx.putImageData(id,0,0);return {hoehe,n,tab,kern:new Int8Array(buf.slice(k0,k0+n*n)),g:gl,img:c,t:{}}}
function sgLaden(){if(SG)return Promise.resolve(SG);if(SGlauf)return SGlauf;
 const K=['fels','deco','zw','zwmax','geb','tod','pst','eis','gold','kri','baumax','erf','s21','s24','s35'];
 SGlauf=Promise.all(K.map(k=>fetch('/api/spielgrafik/'+k).then(r=>{if(!r.ok)throw new Error(k);return r.arrayBuffer()}).then(b=>[k,k[0]=='s'?kftLesen(b):tgaLesen(b)])))
  .then(l=>{SG=Object.fromEntries(l);return SG}).catch(e=>{SGlauf=null;return null});return SGlauf}
const SGmess=document.createElement('canvas').getContext('2d');
function sgTint(f,col){if(f.t[col])return f.t[col];const c=document.createElement('canvas');c.width=f.img.width;c.height=f.img.height;const g=c.getContext('2d');g.drawImage(f.img,0,0);g.globalCompositeOperation='source-in';g.fillStyle=col;g.fillRect(0,0,c.width,c.height);return f.t[col]=c}
function sgGl(f,ch){const c=ch.codePointAt(0);return c>255||c==47?-1:f.tab[c]}   /* '/' sieht in Percolator wie ein Integral aus -> Ersatzschrift */
function sgErsatz(f,sk){return Math.round(f.hoehe*sk*.8)+'px Georgia,serif'}   /* Zeichen ohne Glyphe (z. B. polnische) */
function sgBreite(f,s,sk=1){let w=0,p=-1;for(const ch of s){const i=sgGl(f,ch);if(i<0){SGmess.font=sgErsatz(f,sk);w+=SGmess.measureText(ch).width/sk;p=-1;continue}if(p>=0)w+=f.kern[p*f.n+i];w+=f.g[i][0];p=i}return w*sk}
function sgText(g,f,s,x,y,col,o={}){const sk=o.sk||1,W=sgBreite(f,s,sk);if(o.align=='center')x-=W/2;else if(o.align=='right')x-=W;const at=sgTint(f,col);let p=-1;g.save();
 if(o.sch){g.shadowColor=o.sch[0];g.shadowBlur=o.sch[1]}
 for(const ch of s){const i=sgGl(f,ch);if(i<0){g.font=sgErsatz(f,sk);g.fillStyle=col;g.textAlign='left';g.fillText(ch,x,y);x+=g.measureText(ch).width;p=-1;continue}
  if(p>=0)x+=f.kern[p*f.n+i]*sk;const e=f.g[i];if(e[3]>0)g.drawImage(at,e[1],e[2],e[3],e[4],x+e[5]*sk,y+e[6]*sk,e[3]*sk,e[4]*sk);x+=e[0]*sk;p=i}g.restore();return W}
function sgSymbol(g,img,x,y,gr,sch){g.save();if(sch){g.shadowColor=sch[0];g.shadowBlur=sch[1]}const r=img.width/img.height;let w=gr,h=gr;if(r>1)h=gr/r;else w=gr*r;g.drawImage(img,x-w/2,y-h/2,w,h);g.restore()}
function partieBildHoehle(x,G){const sp=x.spieler||[],W=1000,zh=46,y0=150,H=y0+66+zh*sp.length+48,c=document.createElement('canvas');c.width=W;c.height=H;const g=c.getContext('2d');
 g.save();g.scale(2,2);g.fillStyle=g.createPattern(G.fels,'repeat');g.fillRect(0,0,W/2+1,H/2+1);g.restore();
 g.fillStyle='rgba(20,40,45,.35)';g.fillRect(0,0,W,H);g.fillStyle='rgba(0,0,0,.5)';g.fillRect(0,0,W,H);
 const v=g.createRadialGradient(W/2,H*.45,Math.min(W,H)*.25,W/2,H/2,Math.max(W,H)*.75);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(0,0,0,.85)');g.fillStyle=v;g.fillRect(0,0,W,H);
 const sch=['#000',6],hell='#ece5cc';
 sgText(g,G.s35,txt('Partie-Statistik'),W/2,70,hell,{align:'center',sch:['#000',8]});
 sgText(g,G.s21,ptKopf(x),W/2,106,'#b8b19a',{align:'center',sk:.9,sch});
 const x0=40,bw=W-80,nw=200,sw=(bw-nw)/PTSP.length;
 PTSP.forEach((k,i)=>{const cx=x0+nw+sw*i+sw/2,l0=txt(k[1]),l=l0.charAt(0).toUpperCase()+l0.slice(1);sgSymbol(g,G[k[0]],cx,y0+10,k[0].startsWith('zw')||k[0]=='geb'?44:34,['rgba(0,0,0,.7)',6]);
  sgText(g,G.s21,l,cx,y0+52,'#e2dac0',{align:'center',sk:Math.min(.72,(sw-6)/Math.max(1,sgBreite(G.s21,l))),sch})});
 sgText(g,G.s21,txt('Spieler'),x0,y0+52,'#e2dac0',{sk:.85,sch});
 {g.save();g.globalAlpha=.55;const d=G.deco,h=14,dw=d.width*(h/d.height);for(let xx=x0;xx<x0+bw;xx+=dw){const r=Math.min(1,(x0+bw-xx)/dw);g.drawImage(d,0,0,d.width*r,d.height,xx,y0+66-h/2,dw*r,h)}g.restore()}
 sp.forEach((p,j)=>{const y=y0+66+zh*(j+1)-14,ich=p.partei==x.ich,col=ich?'#ffd772':hell;if(j%2==0){g.fillStyle='rgba(255,255,240,.05)';g.fillRect(x0-6,y-zh+14,bw+12,zh)}
  sgText(g,G.s24,ptName(x,p),x0,y,col,{sch});PTSP.forEach((k,i)=>sgText(g,G.s24,String(p[k[0]]|0),x0+nw+sw*i+sw/2,y,col,{align:'center',sch}))});
 sgText(g,G.s21,'Diggles United',W-40,H-18,'rgba(220,214,190,.55)',{align:'right',sk:.8});return c}
async function partieBild(){const x=PA[PAsel];if(!x)return;const G=await sgLaden();const c=G?partieBildHoehle(x,G):partieBildAlt(x);bildKopieren(c,x)}
function partieBildAlt(x){const sp=x.spieler||[],W=1000,zh=46,H=190+zh*sp.length+50,c=document.createElement('canvas');c.width=W;c.height=H;const g=c.getContext('2d');
 const v=g.createLinearGradient(0,0,0,H);v.addColorStop(0,'#3b2817');v.addColorStop(1,'#1d140c');g.fillStyle=v;g.fillRect(0,0,W,H);
 let s=x.id%9973+1;const rnd=()=>(s=s*16807%2147483647)/2147483647;   /* Höhlen-Gestein: eigene Punkte/Flecken, fest je Partie */
 for(let i=0;i<900;i++){g.fillStyle='rgba('+(90+rnd()*60|0)+','+(60+rnd()*40|0)+','+(30+rnd()*25|0)+','+(0.08+rnd()*0.18)+')';g.beginPath();g.arc(rnd()*W,rnd()*H,1+rnd()*5,0,7);g.fill()}
 g.strokeStyle='#d9a441';g.lineWidth=4;g.strokeRect(10,10,W-20,H-20);g.lineWidth=1;g.strokeRect(18,18,W-36,H-36);
 g.fillStyle='#e8b64c';g.font='bold 38px Georgia,serif';g.fillText('Diggles United',36,66);g.fillStyle='#e8d5b0';g.font='20px Georgia,serif';g.fillText(txt('Partie-Statistik')+' · '+ptKopf(x),36,100);
 const x0=36,sw=(W-72-170)/PTSP.length;g.font='bold 16px sans-serif';g.fillStyle='#d9a441';g.fillText(txt('Spieler'),x0,150);
 PTSP.forEach((k,i)=>{g.textAlign='center';g.fillText(txt(k[1]),x0+170+sw*i+sw/2,150)});g.textAlign='left';
 g.strokeStyle='rgba(217,164,65,.5)';g.beginPath();g.moveTo(x0,162);g.lineTo(W-36,162);g.stroke();
 sp.forEach((p,j)=>{const y=162+zh*(j+1)-14;if(j%2==0){g.fillStyle='rgba(255,230,180,.06)';g.fillRect(x0-6,y-zh+16,W-60,zh)}
  g.fillStyle=p.partei==x.ich?'#ffd772':'#f3e6cc';g.font='bold 18px sans-serif';g.fillText(ptName(x,p),x0,y);g.font='18px sans-serif';
  PTSP.forEach((k,i)=>{g.textAlign='center';g.fillText(String(p[k[0]]|0),x0+170+sw*i+sw/2,y)});g.textAlign='left'});
 g.fillStyle='rgba(232,213,176,.6)';g.font='13px sans-serif';g.fillText('Diggles United · github',36,H-30);return c}
function bildKopieren(c,x){
 c.toBlob(async b=>{try{await navigator.clipboard.write([new ClipboardItem({'image/png':b})]);$('erg').innerHTML='<span class="ok">'+esc(txt('Bild in der Zwischenablage – z. B. in Discord mit Strg+V einfügen.'))+'</span>';toast&&0}
  catch(e){const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='partie_'+x.id+'.png';a.click();$('erg').innerHTML='<span class="ok">'+esc(txt('Zwischenablage nicht erlaubt – Bild wurde als PNG heruntergeladen.'))+'</span>'}},'image/png')}
hostPackPruefen();hostKartePruefen();setInterval(()=>{if(!document.hidden){hostPackPruefen();hostKartePruefen()}},10000);
(async()=>{netzLaden();speicherInfo();S=await api('/api/stand');if(S.aktiv&&S.aktiv.mods){/* aktive Auswahl übernehmen, soweit im Katalog */
  // 22.11.: Der Stand kennt nur Namen; alle Fassungen tragen denselben Namen (z. B. jede Huelle „mp_huelle“) -> vorher waren ALLE gewaehlt.
  // Jetzt je Name genau eine Fassung: die aus dem aktiven Pack, sonst die neueste.
  const pkE=(S.einfach&&S.einfach.ok&&String(S.aktiv.pack||'').indexOf(S.einfach.basis_name+' – Einfach')==0)?S.packs.find(p=>p.datei==S.einfach.basis_pack):null;   // 04.12.: in der Einfach-Ansicht eingebaut
  const pk=S.packs.find(p=>S.aktiv.pack==p.name+' v'+p.version)||S.packs.find(p=>S.aktiv.pack==p.name)||pkE;
  const pkW=pk||((S.einfach&&S.einfach.ok)?S.packs.find(p=>p.datei==S.einfach.basis_pack):null);   // 17.12. (Plan 15): Name ist jetzt Standard/Custom_…/Zustand -> Basis-Pack als Rückfall für die Fassungswahl
  wahl=[];S.aktiv.mods.forEach(n=>{const kand=S.mods.filter(m=>m.name==n&&!m.fehler);if(!kand.length)return;
   const m=(pkW&&kand.find(x=>pkW.mods.includes(x.id)))||kand.find(x=>!x.veraltet)||kand[kand.length-1];if(!wahl.includes(m.id))wahl.push(m.id)});
  if(pk){$('packname').value=(pk===pkE&&S.aktiv.pack!=pk.name)?S.aktiv.pack:pk.name;packSel=pk.name}else if(S.packs.some(p=>p.name==S.aktiv.pack))$('packname').value=S.aktiv.pack}
  if(!S.spiel_ok&&S.einstellungen&&S.einstellungen.eingerichtet){const p=prompt(txt('Spielordner (mit Unterordner data):'),'');if(p){S=await api('/api/einstellungen',{spielordner:p})}}zeichne();})();
</script></body></html>"""

PORT = 8765

if __name__ == "__main__":
    a = sys.argv[1:]
    if "--spiel-starten" in a: sys.exit(spiel_starten_allein())   # 22.12. (Nutzer): Spiel-Verknuepfung - nur Wiggles starten, kein Server
    # 17.12. (W3200): Nach dem Update aus v1.0.14 startet der alte Modmanager den neuen mit dem ALTEN python\ oben im Paket. Den raeumt der
    # Umzug nach alt\vor_files - danach fehlte dem laufenden Python seine Bibliothek (python312.zip, spaete Imports scheitern). Darum gleich
    # mit dem mitgelieferten files\python neu starten (dieser Prozess endet, bevor er den Anschluss belegt).
    if os.name == "nt" and OBEN != WURZEL:
        try:
            _neu_py = os.path.join(WURZEL, "python", "python.exe")
            if os.path.normcase(os.path.dirname(os.path.abspath(sys.executable))) == os.path.normcase(os.path.join(OBEN, "python")) and os.path.isfile(_neu_py):
                subprocess.Popen([_neu_py, os.path.join(HIER, "dre_modmanager.py")] + a, cwd=HIER, creationflags=0x10)
                sys.exit(0)
        except OSError as ex: mm_fehler(f"Neustart mit files/python: {ex}")
    try:   # 17.12. (Plan 13): erster Start im neuen Aufbau (files/) - eigene Daten aus dem alten Aufbau holen
        _um = umzug_daten()
        if _um: print("Umzug in den Ordner files/: " + ", ".join(_um))
    except Exception as ex: mm_fehler(f"Umzug: {type(ex).__name__}: {ex}")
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
    if srv is not None:   # 17.12. (Review 3 Fund 4): nur der Prozess, der den Anschluss hat, raeumt auf und wandelt um
        try:   # 17.12. (Plan 13): alte Ordner wegraeumen (erst jetzt - der alte Modmanager ist beendet)
            _uw = umzug_aufraeumen()
            if _uw: print("Alte Ordner nach alt/vor_files/: " + ", ".join(_uw))
        except Exception as ex: mm_fehler(f"Umzug aufraeumen: {type(ex).__name__}: {ex}")
        def _werte_zurueck():   # im Hintergrund (Umwandeln dauert Sekunden je Mod) - sonst antwortet der Modmanager beim Start nicht
            try:
                _wz = update_werte_zurueck()
                if _wz: print("Eigene Mod-Einstellungen nach dem Update uebernommen: " + ", ".join(_wz))
            except Exception as ex: mm_fehler(f"Werte zurueck: {type(ex).__name__}: {ex}")
        threading.Thread(target=_werte_zurueck, daemon=True).start()
    cloud_waechter_starten()   # A1b: von Steam zurueckgeholte Archiv-Staende wegraeumen, waehrend Wiggles laeuft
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
