# Karteneditor – Anleitung

Eigene Mehrspieler-Karten bauen, ohne Programmierkenntnisse. Läuft im Browser, nur auf diesem Rechner.

## Starten
- Im **Modmanager** oben rechts auf **„Karteneditor“** klicken – oder direkt:
  `python3 decomp/karteneditor/dre_karteneditor.py` (öffnet http://127.0.0.1:8766).
- Beim ersten Start fragt er nach dem Spielordner (der Ordner mit dem Unterordner `data`).

## Bedienung
| Was | Wie |
|---|---|
| Baustein setzen | links in der Liste anklicken (Welt/Art filtern oder suchen), dann auf die Karte klicken |
| mehrere gleiche setzen | beim Klicken **Umschalt** halten |
| auswählen / verschieben | Baustein auf der Karte anklicken und ziehen |
| löschen | **Rechtsklick** auf den Baustein oder auswählen + **Entf** |
| rückgängig | **Strg+Z** oder ↶ |
| Startplätze | Spielerzahl wählen → **„Startplätze automatisch“**, oder einzeln: Art „Startplatz“ (jede Form steht einmal in der Liste). Spieler eines gesetzten Startplatzes: anklicken, dann Auswahlfeld über der Karte oder Taste **1–8** |
| ganze Karte zeigen | ⤢ ; Zoom mit ＋/－ |
| Felswände | **„Fels zeichnen“** einschalten, auf der Karte ziehen = undurchdringbare Felswand; Rechtsklick löscht eine Felswand; Esc beendet |
| Baustein-Lupe | **Doppelklick** auf einen Baustein: großes Fenster mit Nachbarn, Raster und den Objekten, die der Baustein mitbringt (grau, beschriftet). Karten-Objekte (Fässer, Gegner, Flaggen) lassen sich darin auf Viertelfelder genau setzen und ziehen. |
| Baustein-Objekte ändern | in der Lupe Haken **„Baustein-Objekte ändern“**: mitgebrachte Pilze, Steine, Tonnen, Deko, Licht … anklicken (Werte wie Pilz-Alter unten ändern), ziehen = verschieben, Rechtsklick/Entf = löschen bzw. wiederherstellen, „Original“ = Änderungen zurück; oben rechts ein Objekt wählen und auf eine freie Stelle klicken = neu (grün). Gilt nur für diesen einen Baustein dieser Karte. Braucht die Mod **baustein_aend** (Host und Mitspieler). |
| Feinausrichtung | Haken **„Genaue Ausrichtung (1 Feld)“** (Gruppe *Raster*, Standard aus): Bausteine rasten auf jedes Feld statt alle 4 ein; Pfeiltasten schieben den gewählten Baustein um 1 Feld (aus: 4). Kleine Marken am gewählten Baustein zeigen seine Ausgänge: grün = auf dem Grabraster, rot = daneben. |
| Objekte | Art **„Objekte“**: Flaggen-/Abgabepunkte (CTF), Bombenplatz/Geisel/Rettungszone (Counter), Fässer mit Inhalt (Heiltränke, Grillpilz, Waffen …), Gegenstände, Monster. Klick setzt, Rechtsklick/Entf löscht; bei Spielmodus-Punkten Spieler wie bei Startplätzen. Im Spiel fallen sie auf den Boden – sie müssen in einem Baustein (Höhle/Gang) liegen, sonst stecken sie in der Erde (die Prüfung warnt). Ziehen verschiebt ein Objekt. Objekte in einem Baustein wandern mit, wenn der Baustein gezogen, mit Pfeiltasten geschoben oder ausgerichtet wird. |

Rechts: Name, Spielerzahl (2–8), Welt (Urwald/Metall/Kristall/Lava), Größe, Füllung, Höhlenanteil, Felsrahmen.
Die **Prüfung** zeigt sofort Probleme an (fehlende/doppelte Startplätze, Überlappungen, Kartenrand).

## Füllung
- **keine – zuverlässig** (Standard): Das Spiel legt genau deine Bausteine ab; der Rest der Karte ist massive Erde, in die
  die Zwerge graben. Immer gleich, immer erfolgreich.
- **wenig … viel**: Der Kartengenerator des Spiels füllt freie Stellen zusätzlich mit zufälligen Höhlen und Gängen der
  Welt. Er findet dafür nicht bei jeder Anordnung eine Lösung (abhängig von den Lücken zwischen den Bausteinen, dazu
  Zufall). Klappt es nicht, nimmt das Spiel automatisch „keine“. „Im Spiel testen“ zeigt vorher, wie oft er es schafft
  (dafür muss Diggles laufen).

- **Höhlen:** Die Füllung besteht im Original fast nur aus kleinen Gangstücken (gemessen 117–153 Gänge, 5–10 Höhlen bei „viel“
  auf 256×256). „mehr Höhlen (wie Kampagne)“ setzt den Höhlenanteil der Kampagne (etwa doppelt so viele Höhlen, mehr geht nicht).
  Große Höhlen gezielt: selbst als Bausteine setzen.
- Mit Füllung liegen deine Bausteine genau an der Editor-Position (Mod mp_karten gleicht die Verschiebung des Generators aus);
  Zufallsbausteine, die über den Felsrahmen ragen würden, werden verworfen.

## Offene Gangenden (seit 07.12.)
- Jeder Baustein hat Ausgänge (Anschlusspunkte aus der `.ent`-Datei des Spiels). Schließt dort kein anderer Baustein an, endet der
  Gang im Spiel abrupt – man sieht ein Loch ins Schwarze oder in den Himmel (z. B. an den 4 Ausgängen jedes Startplatzes).
- Häkchen **„offene Gangenden schließen“** (rechts, Vorgabe **an**): Beim Speichern hängt der Editor an jeden freien Ausgang ein
  4×4-Endstück der Welt (Spiel-Bausteine `<welt>_gng_021` … `_024`, je eins pro Richtung, Varianten ohne Gegenstände). Vorschau
  grün gestrichelt, die Prüfung nennt die Anzahl. Ist kein Platz (Kartenrand, anderer Baustein, Fels), bleibt der Ausgang offen
  und die Prüfung sagt es.
- Nur bei Füllung „keine“ – mit Füllung schließt der Spielgenerator selbst an die Ausgänge an.
- Bestehende Karten: öffnen und neu speichern. Die Endstücke stehen danach als normale Bausteine in der Karte.

## Ausgänge auf dem Grabraster (seit 19.12.)
- Grabmarken sitzen im Spiel auf einem 4er-Raster (2 Felder breit, z. B. Spalten 545–546, 549–550). Liegt ein Ausgang (oben/unten oder
  links/rechts) daneben, endet der Gang im Spiel versetzt zwischen zwei Grabmarken. Regel: Rand des Ausgangs (Lage + .ent-Wert/8, bei `_dres`
  oben/unten +1) ≡ 2 mod 4 – belegt an allen Original-Mehrspielerkarten (788 von 788 Ausgängen) und im Spiel (Nutzer-Grabmarken per
  `is_dig_marked`, Schacht per `get_hmap`, 19.12.). **Bis 19.12. 09:30 prüfte der Editor nur „gerade“ – das war zu schwach** (Troll Raid 525+23 = 548
  galt als richtig, lag aber 2 Felder neben der Grabmarke).
- **„Ausgänge prüfen“** (Gruppe *Raster*) markiert solche Ausgänge rot und listet sie; die Prüfung warnt ebenfalls, Speichern warnt (speichert trotzdem).
- **„Ausrichten“** schiebt betroffene Bausteine um 1–2 Felder, wo Platz ist (↶). Passt danach kein Endstück mehr zum Nachbarn, den Nachbarn mit
  „Genaue Ausrichtung“ verschieben und nochmal „Ausrichten“.
- Beim Öffnen einer Karte lässt der Editor die automatischen Endstücke weg (entstehen beim Speichern neu); vorher blieben sie beim Verschieben
  eines Bausteins an der alten Stelle stehen.

## Spielmodus Capture the Flag
Lobby: „Mode“ auf „Capture The Flag“ stellen – es erscheinen die normalen Deathmatch-Karten. Jeder Startplatz hat schon einen
Flaggen- und einen Abgabepunkt; mit „Objekte“ kannst du zusätzliche setzen. Regel: fremde Flagge holen (drüberlaufen) und zur
eigenen Flagge bringen; die eigene muss dabei zu Hause stehen.

## Friedenswand (Mod pt_wall, seit 04.12.)
- Knopf **„Friedenswand“** über der Karte: ziehen = neue Friedenswand, Klick auf vorhandenen Fels = als Friedenswand markieren bzw.
  aufheben, Rechtsklick = löschen. Rechts **„Friedenszeit“** in Minuten (Vorgabe 60, 1–1440).
- Im Spiel ist die Wand zuerst fester Fels; nach der Friedenszeit wird genau diese Wand auf allen PCs grabbare Erde (Rahmen und anderer
  Fels bleiben). Laufschrift: Start, alle 10 min, in den letzten 5 min jede Minute, Ende. Gezählt wird **Spielzeit** (Pause hält an,
  Tempo ×4 → 60 min in 15 echten Minuten).
- Nur mit Füllung „keine“ (sonst Fehler in der Prüfung). Die Prüfung meldet außerdem Bausteine unter der Wand und ob die Wand die
  Startplätze wirklich trennt (Lücke = roter Kreis).
- **Achtung, Versatz:** Ohne Zusatz-Einstellung liegt im Spiel jeder Fels 16 Felder weiter rechts/unten und 1 Feld größer als
  gezeichnet; rechter und unterer Rahmen fallen dabei aus der Karte. Der Editor zeigt die echte Lage gestrichelt, alle Prüfungen
  rechnen damit.
- **Häkchen „Fels-Versatz ausgleichen“** (rechts unter „Rahmen“, Vorgabe **aus**, gilt nur für die jeweilige Karte): Der Editor
  rechnet beim Speichern jedes Fels-Rechteck um (16 Felder zurück, 1 Feld kleiner), die Friedenswand genauso. Dann liegt der Fels im
  Spiel **genau wie gezeichnet**, der Rahmen bleibt vollständig, Ausgleichswände sind unnötig. Prüfungen und gestrichelte Anzeige
  rechnen dann mit der gezeichneten Lage, der Versatz-Hinweis entfällt. Fels, der nur 1 Feld breit oder hoch ist, lässt sich so nicht
  schreiben und wird weggelassen (Hinweis beim Prüfen und Speichern). Die Datei bekommt die Zeile
  `;# Fels-Versatz ausgeglichen (Editor-Option)`; daran erkennt der Editor beim Öffnen die Karte, rechnet zurück und setzt das
  Häkchen. Die Sicherung in `decomp/karten/` behält die gezeichnete Lage. Ohne Häkchen ändert sich an bestehenden Karten nichts.
  Der Mod pt_wall braucht dafür keine Änderung (er rechnet mit derselben Formel wie das Spiel). **Im Spiel bestätigt (06.12.): Wand liegt genau wie gezeichnet.**
- Datei: `set dre_ptwall {Minuten {{x y b h} …}}`; die Rechtecke stehen zusätzlich als Fels in `{mat …}` (ohne Mod: feste Wand).
  Einzelheiten: `decomp/out/e_pakete/PT_WALL_V1.md`.

## Speichern und spielen
- **Speichern** schreibt `data/GameScripts/multi_dm_dre_<name>.tcl` (+ eine Sicherung in `decomp/karten/`, bleibt lokal – nicht im Git).
- Lobby: „Map: fest“ → die Karte steht ganz oben in der Liste als „2P Name“ (Spielerzahl + Name).
- **Nur der Host braucht die Datei** – die fertige Karte wird beim Start an alle geschickt.
- Bestehende Karten (auch die Original-Karten) lassen sich über „Karte öffnen …“ laden und als Kopie abwandeln.

## Technischer Hintergrund (kurz)
Karten sind Listen fester Bausteine `{x y name}` aus `data/Templates/tcl` (Größe/Umriss aus der `.pmp`-Datei; 1 Zelle =
1 Kartenfeld, Raster 4) plus Material-Rechtecke (`mat`, z. B. Felsrahmen). Original-Karten haben nie überlappende
Baustein-Rechtecke – der Editor verlangt das auch. Der Spielgenerator (`lg_start`) scheitert je nach Lückenbreiten
(z. B. Startplatz 44 breit bei x = 176 geht, bei 180/184 nicht) und zufällig (~1/4 der Läufe) → Mod `mp_karten`:
bis zu 10 Versuche, sonst feste Bausteine direkt (`apply_level`). Befunde: `decomp/PLAN_FEATURES.md`.
