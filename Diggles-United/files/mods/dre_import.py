#!/usr/bin/env python3
"""Diggles-RE: Community-Mod (DigglesModManager-Format) -> eigenes Mod-Format (mod.json). Eigener Code.

Liest einen Mod-Ordner wie repos/DigglesMods/BugFix (config.json + Data/... mit Ersatzdateien und change_*-Dateien)
und erzeugt einen Ordner mit mod.json (+ Unterordner dateien/ für ganze Ersatzdateien), den dre_mod.py/dre_pack.py
anwenden können. Nachgebildet wird das Verhalten des Community-Managers (ModdingService.cs, GPL-3, nur gelesen):
  - change_<datei>: Blöcke $start ... $end mit ($before|$after)/$put oder $replace/$with; Texte zeilenweise mit CRLF
    verbunden; Ersetzung ALLER Vorkommen, Blöcke nacheinander auf dem jeweils geänderten Stand.
  - $if:VAR / $if:!VAR (bool-Einstellung), $if:mod:NAME ... $ifend; $print:VAR im neuen Text -> Einstellungswert.
  - normale Dateien ersetzen die Spieldatei bzw. werden neu angelegt ($print:VAR wird ersetzt).
Unterschied (gewollt): Jeder Block wird gegen die SAUBERE Steam-Basis geprüft. Passt er nicht (0 Fundstellen), kommt
er NICHT in die mod.json, sondern in die Liste "uebersprungen" mit Grund – statt still ins Leere zu laufen. Die
Anzahl der Fundstellen wird festgeschrieben ("anzahl"), damit dre_mod/dre_pack genau prüfen können.

Aufruf: dre_import.py COMMUNITY_MOD_ORDNER SPIELORDNER ZIELORDNER [VAR=WERT ...] [--mods NAME,NAME]
  SPIELORDNER: Steam-Installation; als Basis gilt je Datei <datei>.dre_orig, falls vorhanden (unsere Mods), sonst die
  Datei selbst. --mods: Namen anderer aktiver Community-Mods (für $if:mod:)."""
import json, os, re, shutil, sys


def lies_json(p):
    roh = open(p, "rb").read()
    try: t = roh.decode("utf-8-sig")
    except UnicodeDecodeError: t = roh.decode("cp1252", errors="replace")   # 01.12. (N-a 2.2): RevisedPlanner-config.json ist cp1252
    t = re.sub(r",(\s*[}\]])", r"\1", t)          # Kommas am Ende (kommt in config.json vor)
    return json.loads(t)


def finde_datei(spiel, rel):
    """Pfad ohne Rücksicht auf Groß-/Kleinschreibung auflösen (wie der Community-Manager). Gibt (relpfad, absolut)."""
    teile = rel.replace("\\", "/").split("/")
    cur, out = spiel, []
    for t in teile:
        if not os.path.isdir(cur):
            return None, None
        treffer = [n for n in os.listdir(cur) if n.lower() == t.lower()]
        if not treffer:
            return "/".join(out + teile[len(out):]), None
        out.append(treffer[0]); cur = os.path.join(cur, treffer[0])
    return "/".join(out), cur


def basis_lesen(p):
    if os.path.exists(p + ".dre_orig"): return open(p + ".dre_orig", "rb").read()
    return open(p, "rb").read()


def bloecke(text_b, vars_, aktive_mods):
    """change_-Datei -> Liste (art, a, b, zeile). Texte bleiben bytes (latin-1)."""
    zeilen = text_b.decode("latin-1").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    stapel, out = [], []
    gestartet, cmd, txt, start_z = False, [], [], 0
    for nr, z in enumerate(zeilen, 1):
        if z.startswith("$ifend") and stapel:
            stapel.pop(); continue
        if z.startswith("$if:"):
            if False in stapel:
                stapel.append(False)
            else:
                st = z[4:].rstrip().rstrip("$"); nicht = st.startswith("!")
                if nicht: st = st[1:]
                if st.startswith("mod:"):
                    stapel.append((st[4:] in aktive_mods) != nicht)
                else:
                    if st not in vars_ or not isinstance(vars_[st], bool):
                        raise SystemExit(f"$if:{st}: bool-Einstellung unbekannt (Zeile {nr})")
                    stapel.append(vars_[st] != nicht)
        if False in stapel:
            continue
        kw = next((k for k in ("start", "before", "after", "put", "replace", "with", "end") if z.startswith("$" + k)), None)
        if kw == "start":
            gestartet, cmd, txt, start_z = True, [], [], nr
        elif kw in ("before", "after", "put", "replace", "with") and gestartet and len(cmd) < 2:
            cmd.append(kw); txt.append([])
        elif kw == "end" and gestartet:
            gestartet = False
            t = ["\r\n".join(x) for x in txt]
            d = dict(zip(cmd, t))
            if "before" in d and "put" in d:   alt, neu = d["before"], d["put"] + d["before"]
            elif "after" in d and "put" in d:  alt, neu = d["after"], d["after"] + d["put"]
            elif "replace" in d and "with" in d: alt, neu = d["replace"], d["with"]
            else: raise SystemExit(f"Block ab Zeile {start_z}: Befehle passen nicht zusammen: {cmd}")
            for k, v in sorted(vars_.items(), key=lambda kv: -len(kv[0])): neu = neu.replace(f"$print:{k}", str(v))   # laengste zuerst (ANGRIFF vs ANGRIFF_REICHWEITE)
            out.append((alt.encode("latin-1"), neu.encode("latin-1"), start_z))
        elif gestartet and cmd and not z.startswith("$if:"):
            txt[-1].append(z)
    return out


# --- Diggles-RE-Erweiterung (Entwurf 15.11., Extras): Bewegungsvektor in 3db-Animationen -------------------------------
import math, struct


def vektor_aenderungen(relspiel, stand, cfg, vars_):
    """<datei>.dre_vektor (JSON) -> Ersetzungen des Bewegungsvektors (3 float direkt hinter '<anim>.sex') einer 3db-Datei.
    Gemessen 15.11.: Lauftempo (Felder/s) ~ Vektorlaenge x 0,048, unabhaengig von der Bildanzahl. 'tempo' = Einstellung in
    Zehntel Feldern/s; 'wie' = gleicher Faktor wie die genannte Animation. Nie langsamer als das Original."""
    k = float(cfg.get("felder_je_s_je_einheit", 0.048))
    anims = cfg["anims"]; faktor = {}; out = []
    for name in sorted(anims, key=lambda n: "wie" in anims[n]):
        e = anims[name]; anker = (name + ".sex").encode("latin-1")
        if stand.count(anker) != 1: raise SystemExit(f"{name}: Anker {stand.count(anker)}-mal in {relspiel}")
        p = stand.index(anker) + len(anker)
        v = struct.unpack_from("<3f", stand, p); laenge = math.sqrt(sum(c * c for c in v))
        if "wie" in e: f = faktor[e["wie"]]
        else: f = max(1.0, int(vars_[e["tempo"]]) / 10.0 / k / laenge) if laenge > 1e-6 else 1.0
        faktor[name] = f
        if abs(f - 1.0) < 1e-6: continue
        alt = anker + stand[p:p + 12]; neu = anker + struct.pack("<3f", *(c * f for c in v))
        out.append({"datei": relspiel, "alt": alt.decode("latin-1"), "neu": neu.decode("latin-1"), "anzahl": 1,
                    "herkunft": f"dre_vektor:{name} |v| {laenge:.3f} -> {laenge * f:.3f} (x{f:.2f})"})
    return out


def txt(d):
    """Text aus {de, en, ...} – deutsch bevorzugt."""
    if isinstance(d, dict): return d.get("de") or d.get("en") or next(iter(d.values()), "")
    return d or ""


KATEGORIE = {"BugFix": "BugFix"}
# Mehrspieler-Teststand (Diggles-RE), bleibt beim Neu-Umwandeln erhalten
MP_STATUS = {
    "CommandF9": ("getestet", "Test 75 (09.11.): Komfort-Pack, 20 Zustandsprüfungen 0 Abweichungen; F9 selbst noch nicht im MP ausprobiert"),
    "Rimless": ("getestet", "Test 75 (09.11.): Rand heller auf beiden PCs, synchron"),
    "StoneDoor": ("getestet", "Test 75 (09.11.): Steintür im Steinmetz baubar (beide PCs), synchron"),
    "ElfPatch": ("getestet", "Test 75 (09.11.): synchron"),
    "BetterStorage": ("getestet", "Test 78 (09.11.): Wirtschafts-Pack mit Windows, Zustandsprüfung ok (Grundtest, Lager noch nicht gezielt geprüft)"),
    "Barrow": ("getestet", "Test 78 (09.11.): Schubkarre im Sägewerk baubar (beide PCs), synchron"),
    "MushroomSettings": ("getestet", "Test 78 (09.11.): synchron (Grundtest)"),
    "DroppingResources": ("getestet", "Test 78 (09.11.): synchron (Grundtest, Fundchance noch nicht gezielt geprüft)"),
    "ChangeGameSettings": ("getestet", "Test 78 (09.11.): synchron (Grundtest)"),
    "RevisedPlanner": ("problem", "Nur Einzelspieler: ersetzt die ganze Arbeitsplanung, passt nicht zu BugFix/CommandF9, hohes Desync-Risiko"),
}


def main():
    a = sys.argv[1:]
    aktive = []
    if "--mods" in a:
        i = a.index("--mods"); aktive = a[i + 1].split(","); del a[i:i + 2]
    quelle, spiel, ziel = a[:3]
    cfg = lies_json(os.path.join(quelle, "config.json"))
    vars_ = {}
    for s in cfg.get("settings", []) or []:
        v = s.get("default"); vars_[s["id"]] = v
    for kv in a[3:]:
        k, v = kv.split("=", 1)
        vars_[k] = {"true": True, "false": False}.get(v.lower(), int(v) if v.lstrip("-").isdigit() else v)
    name = os.path.basename(os.path.normpath(quelle))
    os.makedirs(ziel, exist_ok=True)
    aend, dateien, ueber = [], [], []
    for wurzel, _, fs in os.walk(quelle):
        if "/.git" in wurzel.replace("\\", "/") or "/.github" in wurzel.replace("\\", "/"): continue
        for f in sorted(fs):
            pq = os.path.join(wurzel, f); rel = os.path.relpath(pq, quelle).replace("\\", "/")
            if not rel.lower().startswith("data/"): continue          # nur der gespiegelte Spielordner
            if f.lower().endswith(".dre_vektor"):                  # Diggles-RE-Erweiterung: Vektor-Patch (Binaerdatei)
                relspiel, ps = finde_datei(spiel, rel[:-len(".dre_vektor")])
                if not ps:
                    ueber.append({"datei": rel, "grund": "Zieldatei fehlt in der Steam-Fassung"}); continue
                aend += vektor_aenderungen(relspiel, basis_lesen(ps), lies_json(pq), vars_)
                continue
            if f.lower().startswith("change_"):
                relziel = rel[:len(rel) - len(f)] + f[len("change_"):]
                relspiel, ps = finde_datei(spiel, relziel)
                if not ps:
                    ueber.append({"datei": relziel, "grund": "Zieldatei fehlt in der Steam-Fassung"}); continue
                stand = basis_lesen(ps)
                for alt, neu, z in bloecke(open(pq, "rb").read(), vars_, aktive):
                    n = stand.count(alt)
                    if n == 0:
                        ueber.append({"datei": relspiel, "zeile": z, "grund": "Suchtext nicht gefunden (in Steam schon geändert/behoben?)",
                                      "alt_anfang": alt[:80].decode("latin-1")}); continue
                    stand = stand.replace(alt, neu)
                    aend.append({"datei": relspiel, "alt": alt.decode("latin-1"), "neu": neu.decode("latin-1"), "anzahl": n,
                                 "herkunft": f"{rel}:{z}"})
            else:
                relspiel, ps = finde_datei(spiel, rel)
                inhalt = open(pq, "rb").read()
                if f.lower().endswith((".tcl", ".txt", ".lst")):     # Zeilenenden wie im Repo (LF): Git für Windows
                    inhalt = inhalt.replace(b"\r\n", b"\n")       # klont sonst mit CRLF -> andere Prüfsumme (W261)
                for k, v in sorted(vars_.items(), key=lambda kv: -len(kv[0])): inhalt = inhalt.replace(f"$print:{k}".encode(), str(v).encode("latin-1"))
                zielpfad = os.path.join(ziel, "dateien", relspiel)
                os.makedirs(os.path.dirname(zielpfad), exist_ok=True)
                open(zielpfad, "wb").write(inhalt)
                dateien.append({"datei": relspiel, "quelle": "dateien/" + relspiel, "neu_angelegt": ps is None})
    m = {"name": name, "version": str(cfg.get("version", "")),
         "beschreibung": (cfg.get("description") or {}).get("de") or (cfg.get("description") or {}).get("en", ""),
         "herkunft": f"Community-Mod {name} von {cfg.get('author', '?')} (DigglesMods, GPL-3), umgewandelt mit dre_import.py",
         "lizenz": "GPL-3.0", "einstellungen": vars_,
         # für den Modmanager: Einstellungen wählbar (Neu-Umwandlung mit VAR=WERT), Quelle für die Neu-Umwandlung
         "einstellungen_def": [{"id": e["id"], "typ": e.get("type"), "standard": e.get("default"), "min": e.get("min"),
                                "max": e.get("max"), "name": txt(e.get("name")), "text": txt(e.get("description")),
                                "optionen": [{"wert": o.get("value"), "name": txt(o.get("name"))} for o in e.get("possibleValues", []) or []],
                                **({"original": e["original"]} if "original" in e else {})}   # 29.11.: Originalwert (Waffenkammer-Tabelle)
                               for e in cfg.get("settings", []) or []],
         "quelle": os.path.abspath(quelle), "kategorie": KATEGORIE.get(name, "Community"),
         "mp": MP_STATUS.get(name, ("ungetestet", ""))[0], "mp_beleg": MP_STATUS.get(name, ("", ""))[1],
         "aenderungen": aend, "dateien": dateien, "uebersprungen": ueber}
    if "eigene_mods" in os.path.abspath(quelle).replace("\\", "/"):        # eigene Mods im DigglesModManager-Format
        m["herkunft"] = "Diggles-RE (eigener Mod, Einstellungen wählbar)"; m["lizenz"] = ""; m["kategorie"] = cfg.get("dre_kategorie") or "Diggles-RE Komfort"
    for k in ("dre_tabelle", "dre_zeilen", "dre_max_neu"):                       # 29.11.: Tabellen-Ansicht im Modmanager (Waffenkammer)
        if k in cfg: m[k] = cfg[k]
    if cfg.get("dre_kopien"):                                                      # Kopien von ORIGINAL-Spieldateien (dre_pack "kopien")
        m["kopien"] = [{"datei": k["datei"], "von_original": k["von_original"]} for k in cfg["dre_kopien"]]
    # 01.12. (MM): DigglesModManager-1.4-Felder uebernehmen. dependencies {id, required} -> braucht/nach (Ordnername des Community-Mods),
    # incompatibilities {id, type error|warning, reason} -> unvertraeglich {name, art fehler|warnung, grund}
    for dpd in cfg.get("dependencies", []) or []:
        if isinstance(dpd, dict) and dpd.get("id"):
            m.setdefault("braucht" if dpd.get("required", True) else "nach", []).append(dpd["id"])
    for inc in cfg.get("incompatibilities", []) or []:
        if isinstance(inc, dict) and inc.get("id"):
            gr = inc.get("reason"); gr = (gr.get("de") or gr.get("en") or "") if isinstance(gr, dict) else (gr or "")
            m.setdefault("unvertraeglich", []).append({"name": inc["id"], "art": "warnung" if inc.get("type") == "warning" else "fehler", "grund": gr})
    json.dump(m, open(os.path.join(ziel, "mod.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if os.path.exists(os.path.join(quelle, "LICENSE")): shutil.copy(os.path.join(quelle, "LICENSE"), os.path.join(ziel, "LICENSE"))
    print(f"{name}: {len(aend)} Änderungen übernommen, {len(dateien)} ganze Dateien, {len(ueber)} übersprungen -> {ziel}")
    for u in ueber: print(f"   übersprungen: {u['datei']}{(':' + str(u['zeile'])) if 'zeile' in u else ''} – {u['grund']}")
    # 18.12. (Gast-Test DreSchonzone 2): Einfuegung VOR einer Original-Zeile ohne abschliessenden Zeilenumbruch, deren letzte Zeile einen
    # Kommentar enthaelt, haengt die Original-Zeile an den Kommentar (Zweig "level" und "net objloadingdone" waren so auskommentiert).
    # Abhilfe in der Vorlage: Leerzeile vor $end.
    for a in aend:
        alt_, neu_ = a.get("alt", ""), a.get("neu", "")
        if alt_ and neu_.endswith(alt_) and len(neu_) > len(alt_) and alt_[:1] not in "\r\n":
            ins = neu_[:-len(alt_)]
            if not ins.endswith("\n") and (";#" in ins.split("\n")[-1] or ins.split("\n")[-1].lstrip().startswith(("#", "//"))):
                print(f"   WARNUNG {a.get('datei')}: Einfügung endet ohne Zeilenumbruch in einem Kommentar – die Original-Zeile "
                      f"{alt_.splitlines()[0].strip()[:50]!r} würde auskommentiert (Leerzeile vor $end fehlt)")


if __name__ == "__main__":
    main()
