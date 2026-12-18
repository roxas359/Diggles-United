#!/usr/bin/env python3
"""Diggles-RE Modmanager: „Eigene Mods“ (eigener Code, Nutzer 13.12.2026).

Mods, die ein Spieler selbst mitbringt (DigglesModManager-Format mit config.json + Data/… oder unser Format mit mod.json), als
eigene Schicht ÜBER dem gewählten Diggles-United-Stand. Sie werden nie in Packs geschrieben; ein Hauptschalter schaltet alle aus.

Ablage (Ordner meine_mods neben modmanager/):
  meine_mods/<id>/quelle/   so, wie der Spieler ihn gebracht hat (für Neu-Umwandlung und Export)
  meine_mods/<id>/mod/      umgewandelt (mod.json + dateien/), das baut dre_pack ein
  meine_mods/<id>/info.json {name, format, hinzugefuegt, aktiv, rot_ok, sha}
  meine_mods/_neu/          hier abgelegte Ordner/ZIPs liest „Ordner einlesen“ ein
Prüfung (Ampel) gegen den aktuell gewählten Stand:
  rot  = passt nicht (Suchtext nach unseren Mods weg), ersetzt Dateien, die unsere Mods ändern, Programmdateien (dll/exe),
         neue def_event (Engine-Grenze ~125 Namen) oder def_attrib (verschiebt Spielstand-Werte)
  gelb = baut ein, teilt sich aber Dateien mit unseren Mods, ändert Mehrspieler-Skripte oder Teile passen nicht zum Original
  grün = berührt nur Dateien, die unsere Mods nicht ändern
Ein roter Mod wird nur mit ausdrücklicher Bestätigung eingebaut (rot_ok), und die Bestätigung gilt nur für genau diesen Prüfstand."""
import hashlib, io, json, os, re, shutil, subprocess, sys, time, zipfile

MAX_ZIP = 64 << 20          # Byte gepackt
MAX_ENTPACKT = 256 << 20    # Byte entpackt
MAX_DATEIEN = 5000
PROGRAMM = (".dll", ".exe", ".asi", ".bat", ".cmd", ".ps1", ".vbs", ".scr", ".com")
MP_DATEIEN = ("data/gamescripts/multiplayer.tcl", "data/scripts/misc/dre_koop.tcl", "data/scripts/misc/net", "data/systeminit.tcl")


def ordner(hier, e):
    p = e.get("meine_mods_ordner") or "../meine_mods"
    p = p if os.path.isabs(p) else os.path.normpath(os.path.join(hier, p))
    os.makedirs(os.path.join(p, "_neu"), exist_ok=True)
    return p


def _id(name):
    s = re.sub(r"[^A-Za-z0-9_.-]+", "_", name).strip("._")[:48]
    return s or "mod"


def _info_lesen(d):
    try: return json.load(open(os.path.join(d, "info.json"), encoding="utf-8"))
    except Exception: return {}


def _info_schreiben(d, info):
    json.dump(info, open(os.path.join(d, "info.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def _sha_ordner(p):
    h = hashlib.sha256()
    for w, ds, fs in os.walk(p):
        ds.sort()
        for f in sorted(fs):
            q = os.path.join(w, f); h.update(os.path.relpath(q, p).replace("\\", "/").encode() + b"\0")
            h.update(open(q, "rb").read())
    return h.hexdigest()[:16]


def _wurzel(p):
    """Ordner mit config.json (DigglesModManager) oder mod.json (Diggles-RE) - auch eine Ebene tiefer (ZIP mit Ordner darin)."""
    for kand in [p] + [os.path.join(p, n) for n in sorted(os.listdir(p)) if os.path.isdir(os.path.join(p, n))]:
        if os.path.isfile(os.path.join(kand, "mod.json")): return kand, "diggles-re"
        if os.path.isfile(os.path.join(kand, "config.json")): return kand, "digglesmodmanager"
    return None, None


def _sicher_entpacken(roh, ziel):
    if len(roh) > MAX_ZIP: raise ValueError(f"ZIP zu groß (über {MAX_ZIP >> 20} MB)")
    z = zipfile.ZipFile(io.BytesIO(roh))
    eintraege = z.infolist()
    if len(eintraege) > MAX_DATEIEN: raise ValueError("ZIP enthält zu viele Dateien")
    if sum(i.file_size for i in eintraege) > MAX_ENTPACKT: raise ValueError("ZIP ist entpackt zu groß")
    for i in eintraege:
        n = i.filename.replace("\\", "/")
        if n.startswith("/") or re.match(r"^[A-Za-z]:", n) or ".." in n.split("/"): raise ValueError(f"unsicherer Pfad im ZIP: {n}")
        if i.is_dir(): continue
        if (i.external_attr >> 16) & 0o170000 == 0o120000: raise ValueError(f"Verknüpfung im ZIP nicht erlaubt: {n}")
        q = os.path.join(ziel, *[t for t in n.split("/") if t])
        os.makedirs(os.path.dirname(q), exist_ok=True)
        with z.open(i) as a, open(q, "wb") as b: shutil.copyfileobj(a, b)


def _kopie_pruefen(p):
    n = 0
    for w, ds, fs in os.walk(p):
        for f in fs + ds:
            if os.path.islink(os.path.join(w, f)): raise ValueError(f"Verknüpfung nicht erlaubt: {f}")
        n += len(fs)
    if n > MAX_DATEIEN: raise ValueError("zu viele Dateien")


def umwandeln(hier, sp, d):
    """quelle/ -> mod/. Rückgabe: (ok, text)."""
    info = _info_lesen(d)
    q, fmt = _wurzel(os.path.join(d, "quelle"))
    if not q: return False, "weder config.json (DigglesModManager) noch mod.json (Diggles-RE) gefunden"
    ziel = os.path.join(d, "mod")
    if os.path.isdir(ziel): shutil.rmtree(ziel)
    if fmt == "digglesmodmanager":
        imp = os.path.join(hier, "..", "mods" if os.path.isdir(os.path.join(hier, "..", "mods")) else "testmods", "dre_import.py")   # 17.12. (Plan 13): im Paket mods
        werte = [f"{k}={v}" for k, v in (info.get("werte") or {}).items()]
        r = subprocess.run([sys.executable, "-I", imp, q, sp, ziel] + werte, capture_output=True, text=True, timeout=180)
        if r.returncode: return False, (r.stderr or r.stdout)[-400:]
        m = json.load(open(os.path.join(ziel, "mod.json"), encoding="utf-8"))
    else:
        shutil.copytree(q, ziel)
        m = json.load(open(os.path.join(ziel, "mod.json"), encoding="utf-8"))
        for x in m.get("dateien", []) or []:   # Quellen nur innerhalb des Mods (kein ../ oder absoluter Pfad)
            qq = str(x.get("quelle", "")).replace("\\", "/")
            if qq.startswith("/") or re.match(r"^[A-Za-z]:", qq) or ".." in qq.split("/"):
                return False, f"Datei-Quelle außerhalb des Mods nicht erlaubt: {qq}"
    # Kennzeichnung: eigener Mod (Name mit Vorsilbe, damit er nie mit einem Diggles-United-Mod gleichen Namens verwechselt wird)
    m["name"] = "eigen_" + _id(info.get("name") or m.get("name") or os.path.basename(d))
    m["kategorie"] = "Eigene Mods"; m["eigen"] = True
    json.dump(m, open(os.path.join(ziel, "mod.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    info.update({"format": fmt, "sha": _sha_ordner(os.path.join(d, "quelle")), "anzeige": m.get("beschreibung", "")[:400],
                 "version": str(m.get("version", "")), "uebersprungen": len(m.get("uebersprungen", []) or [])})
    _info_schreiben(d, info)
    return True, f"{len(m.get('aenderungen', []))} Änderungen, {len(m.get('dateien', []))} ganze Dateien, {info['uebersprungen']} übersprungen"


def hinzufuegen(hier, e, sp, name, zip_roh=None, von_ordner=None):
    """ZIP-Inhalt (bytes) oder vorhandenen Ordner als eigenen Mod anlegen. Rückgabe: id."""
    mo = ordner(hier, e)
    tmp = os.path.join(mo, "_tmp_" + str(int(time.time() * 1000)))
    os.makedirs(tmp)
    try:
        if zip_roh is not None: _sicher_entpacken(zip_roh, tmp)
        else: _kopie_pruefen(von_ordner); shutil.rmtree(tmp); shutil.copytree(von_ordner, tmp, symlinks=True)
        w, fmt = _wurzel(tmp)
        if not w: raise ValueError("Kein Mod erkannt: Es fehlt eine config.json (DigglesModManager-Format) oder mod.json (Diggles-RE-Format).")
        if fmt == "digglesmodmanager" and not any(n.lower() == "data" for n in os.listdir(w)):
            raise ValueError("config.json gefunden, aber kein Unterordner Data/ mit Spieldateien.")
        if not name: name = os.path.basename(w) if w != tmp else "mod"
        i = _id(name); d = os.path.join(mo, i); k = 2
        while os.path.exists(d): d = os.path.join(mo, f"{i}_{k}"); k += 1
        os.makedirs(d); shutil.move(w, os.path.join(d, "quelle"))
        _info_schreiben(d, {"name": name, "hinzugefuegt": time.strftime("%Y-%m-%d %H:%M"), "aktiv": False, "rot_ok": ""})
        ok, t = umwandeln(hier, sp, d)
        if not ok: shutil.rmtree(d); raise ValueError("Umwandeln fehlgeschlagen: " + t)
        return os.path.basename(d)
    finally:
        if os.path.isdir(tmp): shutil.rmtree(tmp, ignore_errors=True)


def einlesen(hier, e, sp):
    """Alles aus meine_mods/_neu (Ordner oder ZIP) übernehmen; erfolgreich Eingelesenes wird dort entfernt."""
    neu = os.path.join(ordner(hier, e), "_neu"); erg = []
    for n in sorted(os.listdir(neu)):
        p = os.path.join(neu, n)
        try:
            if os.path.isdir(p): i = hinzufuegen(hier, e, sp, n, von_ordner=p); shutil.rmtree(p)
            elif n.lower().endswith(".zip"): i = hinzufuegen(hier, e, sp, n[:-4], zip_roh=open(p, "rb").read()); os.remove(p)
            else: continue
            erg.append({"datei": n, "ok": True, "id": i})
        except Exception as ex: erg.append({"datei": n, "ok": False, "fehler": str(ex)})
    return erg


def liste(hier, e):
    mo = ordner(hier, e); out = []
    for n in sorted(os.listdir(mo)):
        d = os.path.join(mo, n)
        if n.startswith("_") or not os.path.isfile(os.path.join(d, "mod", "mod.json")): continue
        info = _info_lesen(d); out.append({"id": n, **info})
    return out


def lade(hier, e, i):
    import dre_pack
    d = os.path.join(ordner(hier, e), _id(i))
    return dre_pack.lade_mod(os.path.join(d, "mod"))


def _texte(m):
    for x in m.get("aenderungen", []) or []:
        yield x.get("datei", ""), x.get("alt_b", b"") or b"", x.get("neu_b", b"") or b""
    for x in m.get("dateien", []) or []:
        try: yield x["datei"], b"", open(os.path.join(m["_ordner"], x["quelle"]), "rb").read()
        except OSError: pass


def _zaehle(b, wort):
    return len(re.findall(rb"(?m)^[ \t]*" + wort + rb"\b", b))


def _abh(hier, e, i, m, basis_mods):
    """Abhängigkeiten/Unverträglichkeiten des Autors gegen unsere Mods lesen: unsere Fassungen heißen oft anders (BugFix ist bei uns in
    BugFix_01 … _31 aufgeteilt) -> Name gilt als vorhanden, wenn ein Mod-Ordner oder -Name damit beginnt. Ändert m (erfüllte braucht/nach
    raus, unvertraeglich geleert - als Meldung zurück). Rückgabe (rot, gelb)."""
    import dre_pack
    rot, gelb = [], []
    def _gn(x): return dre_pack.grundname(x).replace(" ", "_")
    namen = set()
    for bm in basis_mods: namen.add(_gn(bm.get("name", ""))); namen.add(_gn(os.path.basename(os.path.normpath(bm.get("_ordner", "")))))
    def _da(n): g = _gn(n); return any(x == g or x.startswith(g + "_") or x.startswith(g + ":") for x in namen if x)
    orig = _gn(_info_lesen(os.path.join(ordner(hier, e), _id(i))).get("name", "") or "")
    if orig and _da(orig): rot.append("ist schon in Diggles United enthalten (eigene, angepasste Fassung) – doppelt einbauen geht nicht")
    for k in ("braucht", "nach"):
        if m.get(k): m[k] = [b for b in m[k] if not _da(b)]
    for u in m.get("unvertraeglich", []) or []:
        un = u.get("name") if isinstance(u, dict) else u
        if un and _da(un): (gelb if isinstance(u, dict) and u.get("art") == "warnung" else rot).append(f"verträgt sich laut Autor nicht mit {un} (steckt in Diggles United)")
    m["unvertraeglich"] = []
    return rot, gelb


def pruefen(hier, e, sp, basis_mods, i, andere_eigene=()):
    """Ampel eines eigenen Mods auf dem Stand basis_mods (+ davor andere aktive eigene). Rückgabe dict."""
    import dre_pack
    m = lade(hier, e, i)
    rot, gelb, gruen = [], [], []
    dateien = sorted({x["datei"] for x in m["aenderungen"]} | {x["datei"] for x in m["dateien"]} | {x["datei"] for x in m["kopien"]})
    for d in dateien:
        if d.lower().endswith(PROGRAMM): rot.append(f"ersetzt eine Programmdatei ({d}) – kann die Hülle (Mehrspieler) oder das Spiel abschalten")
    for d, alt, neu in _texte(m):
        if not d.lower().endswith(".tcl"): continue
        if _zaehle(neu, rb"def_event") > _zaehle(alt, rb"def_event"):
            rot.append(f"legt neue Ereignisse an (def_event in {d}) – die Engine kennt nur ~125 Ereignisnamen, mehr bricht Babys/Zwerge")
        if _zaehle(neu, rb"def_attrib") > _zaehle(alt, rb"def_attrib"):
            rot.append(f"legt neue Attribute an (def_attrib in {d}) – verschiebt die Werte in vorhandenen Spielständen")
    r2, g2 = _abh(hier, e, i, m, basis_mods); rot += r2; gelb += g2
    if m.get("uebersprungen"): gelb.append(f"{len(m['uebersprungen'])} Änderung(en) passen nicht zum Original-Spiel und werden ausgelassen")
    unsere = {}
    for bm in basis_mods:
        for x in bm["aenderungen"] + bm["dateien"]: unsere.setdefault(x["datei"], set()).add(bm["name"])
    geteilt = [d for d in dateien if d in unsere]
    ganz = {x["datei"] for x in m["dateien"]}
    for d in geteilt:
        if d in ganz: rot.append(f"ersetzt {d} komplett – darin stecken Änderungen von {', '.join(sorted(unsere[d])[:4])}{' …' if len(unsere[d]) > 4 else ''}")
    try:
        dre_pack.berechne(sp, list(basis_mods) + list(andere_eigene) + [m])
        for w in dre_pack.WARNUNGEN:   # Ersatzdatei-Warnungen stehen schon oben (rot); hier nur Unverträglichkeiten u. Ä.
            if m["name"] in w and "Ersatzdatei" not in w: gelb.append(w.replace(m["name"], "dieser Mod"))
    except ValueError as ex:
        t = str(ex)
        rot.append("passt nicht auf den aktuellen Stand: " + t.replace(m["name"], "dieser Mod"))
    except Exception as ex:
        rot.append(f"Prüfung fehlgeschlagen: {ex}")
    rest = [d for d in geteilt if d not in ganz]
    if rest: gelb.append(f"ändert {len(rest)} Datei(en), die auch Diggles United ändert: " + ", ".join(r.split("/")[-1] for r in rest[:5]) + (" …" if len(rest) > 5 else ""))
    if any(d.lower().startswith(MP_DATEIEN) for d in dateien): gelb.append("ändert Mehrspieler-Skripte – im Mehrspieler brauchen alle denselben Mod")
    if not rot and not gelb: gruen.append("berührt nur Dateien, die Diggles United nicht ändert")
    ampel = "rot" if rot else "gelb" if gelb else "gruen"
    stand = hashlib.sha256(("|".join(sorted(x["name"] for x in basis_mods)) + "|" + _info_lesen(os.path.join(ordner(hier, e), _id(i))).get("sha", "")).encode()).hexdigest()[:12]
    return {"id": i, "name": m["name"], "ampel": ampel, "rot": rot, "gelb": gelb, "gruen": gruen, "dateien": dateien, "stand": stand}


def aktive_mods(hier, e, sp, basis_mods):
    """Für Prüfen/Anwenden: eingeschaltete eigene Mods, jeder geprüft. Rot nur mit Bestätigung für genau diesen Stand.
    Rückgabe: (mods, ausgelassen[list of {name, grund}])."""
    if not e.get("eigene_an"): return [], []
    mods, aus = [], []
    for it in liste(hier, e):
        if not it.get("aktiv"): continue
        try: p = pruefen(hier, e, sp, basis_mods, it["id"], mods)
        except Exception as ex: aus.append({"name": it.get("name", it["id"]), "grund": str(ex)}); continue
        if p["ampel"] == "rot" and it.get("rot_ok") != p["stand"]:
            aus.append({"name": it.get("name", it["id"]), "grund": "rot und nicht (für diesen Stand) bestätigt: " + "; ".join(p["rot"][:2])}); continue
        if any(r.startswith("passt nicht auf den aktuellen Stand") for r in p["rot"]):
            aus.append({"name": it.get("name", it["id"]), "grund": p["rot"][0]}); continue
        mm = lade(hier, e, it["id"]); _abh(hier, e, it["id"], mm, basis_mods); mods.append(mm)
    return mods, aus


def lade_fertig(hier, e, i, basis_mods):
    m = lade(hier, e, i); _abh(hier, e, i, m, basis_mods); return m


def schalten(hier, e, i, aktiv=None, rot_ok=None):
    d = os.path.join(ordner(hier, e), _id(i)); info = _info_lesen(d)
    if not info: raise ValueError("Mod nicht gefunden")
    if aktiv is not None: info["aktiv"] = bool(aktiv)
    if rot_ok is not None: info["rot_ok"] = str(rot_ok)
    _info_schreiben(d, info); return info


def entfernen(hier, e, i):
    d = os.path.join(ordner(hier, e), _id(i))
    if not os.path.isfile(os.path.join(d, "info.json")): raise ValueError("Mod nicht gefunden")
    shutil.rmtree(d)


def export_zip(hier, e, ids):
    """ZIP der Original-Quellen (zum Weitergeben an Mitspieler). Rückgabe: bytes."""
    puf = io.BytesIO()
    with zipfile.ZipFile(puf, "w", zipfile.ZIP_DEFLATED) as z:
        for i in ids:
            d = os.path.join(ordner(hier, e), _id(i)); q = os.path.join(d, "quelle")
            if not os.path.isdir(q): continue
            w, _ = _wurzel(q); w = w or q
            for wu, ds, fs in os.walk(w):
                for f in fs:
                    p = os.path.join(wu, f); z.write(p, _id(i) + "/" + os.path.relpath(p, w).replace("\\", "/"))
    return puf.getvalue()


def zusammenfassung(hier, e):
    """Kurzform für Fehlerberichte und Packnamen."""
    if not e.get("eigene_an"): return []
    return [{"name": it.get("name"), "sha": it.get("sha"), "format": it.get("format")} for it in liste(hier, e) if it.get("aktiv")]
