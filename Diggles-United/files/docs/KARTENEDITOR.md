# Karteneditor – Anleitung

Eigene Mehrspieler-Karten bauen, ohne Programmierkenntnisse. Läuft im Browser, nur auf diesem Rechner.

## Starten
- Im **Modmanager** im Menü links auf **„Karteneditor“** klicken (öffnet sich in einem neuen Browser-Tab).
- Der Editor braucht den Spielordner (den Ordner mit dem Unterordner `data`). Ist im Modmanager noch keiner eingestellt, zuerst im Reiter „Einstellungen“ wählen.

## Bedienung
| Was | Wie |
|---|---|
| Baustein setzen | links in der Liste anklicken (Welt/Art filtern oder suchen), dann auf die Karte klicken |
| mehrere gleiche setzen | beim Klicken **Umschalt** halten |
| auswählen / verschieben | Baustein auf der Karte anklicken und ziehen |
| löschen | **Rechtsklick** auf den Baustein oder auswählen + **Entf** |
| rückgängig | **Strg+Z** oder ↶ |
| Startplätze | Spielerzahl wählen → **„Startplätze automatisch“**, oder einzeln: Art „Startplatz“. Spieler eines gesetzten Startplatzes: anklicken, dann Auswahlfeld über der Karte oder Taste **1–8** |
| ganze Karte zeigen | ⤢ ; Zoom mit ＋/－ |
| Felswände | **„Fels zeichnen“** einschalten, auf der Karte ziehen = feste Felswand; Rechtsklick löscht eine Felswand; Esc beendet |
| Baustein-Lupe | **Doppelklick** auf einen Baustein: großes Fenster mit Nachbarn, Raster und den Objekten, die der Baustein mitbringt. Karten-Objekte (Fässer, Gegner, Flaggen) lassen sich darin auf Viertelfelder genau setzen. |
| Baustein-Objekte ändern | in der Lupe Haken **„Baustein-Objekte ändern“**: Pilze, Steine, Tonnen, Deko, Licht … anklicken (Werte ändern), ziehen = verschieben, Rechtsklick/Entf = löschen bzw. wiederherstellen, „Original“ = alles zurück. Gilt nur für diesen einen Baustein dieser Karte. Braucht den Mod **baustein_aend** (Host und Mitspieler). |
| Feinausrichtung | Haken **„Genaue Ausrichtung (1 Feld)“** (Gruppe *Raster*, Standard aus): Bausteine rasten auf jedes Feld statt alle 4 ein; Pfeiltasten schieben den gewählten Baustein um 1 Feld (aus: 4). Kleine Marken am gewählten Baustein zeigen seine Ausgänge: grün = auf dem Grabraster, rot = daneben. |
| Objekte | Art **„Objekte“**: Flaggen- und Abgabepunkte (CTF), Bombenplatz/Geisel/Rettungszone (Counter Wiggles), Fässer mit Inhalt (Heiltränke, Grillpilze, Waffen …), Gegenstände, Monster. Objekte müssen in einem Baustein (Höhle/Gang) liegen, sonst stecken sie in der Erde (die Prüfung warnt). Ziehen verschiebt ein Objekt. Objekte in einem Baustein wandern mit, wenn der Baustein gezogen, mit Pfeiltasten geschoben oder ausgerichtet wird. |

Rechts: Name, Spielerzahl (2–8), Welt (Urwald/Metall/Kristall/Lava), Größe, Füllung, Höhlenanteil, Felsrahmen.
Die **Prüfung** zeigt Probleme sofort an (fehlende/doppelte Startplätze, Überlappungen, Kartenrand).

## Füllung
- **keine – zuverlässig** (Standard): Das Spiel legt genau deine Bausteine ab; der Rest der Karte ist feste Erde, in die die Zwerge graben.
- **wenig … viel**: Der Kartengenerator des Spiels füllt freie Stellen zusätzlich mit zufälligen Höhlen und Gängen der Welt. Er findet
  nicht für jede Anordnung eine Lösung; klappt es nicht, nimmt das Spiel automatisch „keine“. „Im Spiel testen“ zeigt, wie oft es klappt
  (dafür muss Diggles laufen).
- „mehr Höhlen (wie Kampagne)“ nimmt den Höhlenanteil der Kampagne. Große Höhlen am besten selbst als Bausteine setzen.

## Offene Gangenden
- Jeder Baustein hat Ausgänge. Schließt dort kein anderer Baustein an, endet der Gang im Spiel abrupt (Loch ins Schwarze oder in den Himmel).
- Haken **„offene Gangenden schließen“** (Standard **an**): Beim Speichern setzt der Editor an jeden freien Ausgang ein kleines Endstück der Welt.
  Ist dort kein Platz, bleibt der Ausgang offen, und die Prüfung sagt es. Nur bei Füllung „keine“.

## Ausgänge auf dem Grabraster
- Grabmarken sitzen im Spiel auf einem 4er-Raster (2 Felder breit). Liegt ein Ausgang daneben, endet der Gang im Spiel versetzt zwischen
  zwei Grabmarken. Alle Original-Karten liegen auf dem Raster; meist passiert es mit gespiegelten oder von Hand verschobenen Bausteinen.
- **„Ausgänge prüfen“** (Gruppe *Raster*) markiert solche Ausgänge rot und listet sie; auch die Prüfung warnt, Speichern warnt (speichert aber).
- **„Ausrichten“** schiebt betroffene Bausteine um 1–2 Felder, wo Platz ist (zurück mit ↶). Passt danach ein Endstück nicht mehr zum Nachbarn,
  den Nachbarn mit „Genaue Ausrichtung“ verschieben und noch einmal „Ausrichten“.

## Capture the Flag
Lobby: „Mode“ auf „Capture The Flag“ stellen – es erscheinen die normalen Deathmatch-Karten. Jeder Startplatz hat schon einen Flaggen- und
einen Abgabepunkt; mit „Objekte“ kannst du weitere setzen. Regel: fremde Flagge holen (drüberlaufen) und zur eigenen Flagge bringen, die dabei
zu Hause stehen muss.

## Friedenswand
- Knopf **„Friedenswand“** über der Karte: ziehen = neue Friedenswand, Klick auf vorhandenen Fels = als Friedenswand markieren bzw. aufheben,
  Rechtsklick = löschen. Rechts **„Friedenszeit“** in Minuten (Vorgabe 60, 1–1440).
- Im Spiel ist die Wand zuerst fester Fels; nach der Friedenszeit wird genau diese Wand auf allen PCs grabbare Erde. Laufschrift beim Start,
  alle 10 Minuten, in den letzten 5 Minuten jede Minute und am Ende. Gezählt wird Spielzeit (Pause hält an).
- Nur mit Füllung „keine“. Die Prüfung meldet außerdem Bausteine unter der Wand und ob die Wand die Startplätze wirklich trennt.
- Haken **„Fels-Versatz ausgleichen“**, damit der Fels im Spiel genau wie gezeichnet liegt (für neue Karten empfohlen).

## Speichern und spielen
- **Speichern** schreibt `data/GameScripts/multi_dm_dre_<name>.tcl`.
- Lobby: „Map: fest“ → deine Karte steht oben in der Liste als „2P Name“ (Spielerzahl + Name).
- **Nur der Host braucht die Datei** – die Karte wird beim Start an alle geschickt.
- Bestehende Karten (auch die Original-Karten) lassen sich über „Karte öffnen …“ laden und als Kopie abwandeln.
