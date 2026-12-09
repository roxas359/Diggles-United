# DRE hilfe_alt v4 (09.12., Nutzer: Mod-Hinweis ganz unten mit Leerzeile, "ALT + Knopf Loeschen"; Farbe nicht moeglich - kein Farbkuerzel in der Textauszeichnung)
# DRE hilfe_alt v3 (08.12.: Tempo-Zeile umgebrochen, Nutzertest)
# DRE hilfe_alt v2 (Diggles-RE, eigener Code, Nutzer 07.12.): Abschnitt "ALT + Klick" fuer die Seite Tastaturbelegung (hlp_index.tcl).
# Belege: init/eventgen.tcl (Zweige "alternate": recycle/use, workprod_prefer, pickup, recyclebuilding, open_box, bombe, is_attackable,
# buildingconquer, convert, walk; evtgen_prod: Gebaeude ausgewaehlt + ALT auf Zwerg = workprod_prefer), misc/dre_x_erde.tcl (Erdblock),
# Huelle nacht101c (ALT + Loeschen in der Grab-Leiste). Sprache ueber [locale].
set dre_de [expr {[catch {locale} dre_l] == 0 && $dre_l == "de"}]
if {$dre_de} {
	textwin print "/p/(tb30)/(fn1)ALT + Taste/(fn0)/p"
	textwin print "/(tb30)ALT + 1, 2, 4, 8/(tb62)Spieltempo x1, x2, x4, x8/p"
	textwin print "/(tb62)(im Mehrspieler nur der Host)/p"
	textwin print "/p/(tb30)/(fn1)ALT + Klick/(fn0)/p"
	textwin print "/(tb30)Zwerg ausgewählt, Klick auf .../p"
	textwin print "/(tb30)Gang (Stein im Inventar)/(tb62)Erdblock aufschütten/p"
	textwin print "/(tb30)Werkzeug, Waffe, Fahrzeug/(tb62)Recyceln/p"
	textwin print "/(tb30)Gebäude (eigenes)/(tb62)Zwerg dem Gebäude zuweisen/p"
	textwin print "/(tb30)Kiste am Boden/(tb62)Kiste aufnehmen/p"
	textwin print "/(tb30)Kiste im Inventar/(tb62)Kiste recyceln/p"
	textwin print "/(tb30)Buch/(tb62)Lesen/p"
	textwin print "/(tb30)Bombe/(tb62)Scharf machen / entschärfen/p"
	textwin print "/(tb30)Verbündeter Zwerg/Gebäude/(tb62)Angreifen/p"
	textwin print "/(tb30)Feindliches Gebäude/(tb62)Erobern (einpacken)/p"
	textwin print "/(tb30)Feindliches Baby/(tb62)Baby mitnehmen/p"
	textwin print "/(tb30)Pilz, Gegenstand, Wand/(tb62)Nur hinlaufen/p"
	textwin print "/p/(tb30)Gebäude ausgewählt, Klick auf .../p"
	textwin print "/(tb30)Zwerg/(tb62)Zwerg zuweisen/p"
	textwin print "/p/(tb30)Grab-Leiste:/p"
	textwin print "/(tb30)ALT + Knopf \"Löschen\"/(tb62)Alle Grabmarkierungen löschen/p"
	textwin print "/p/(tb30)ALT+Klick-Hotkeys benötigen zum Teil aktivierte Mods./p"
} else {
	textwin print "/p/(tb30)/(fn1)ALT + key/(fn0)/p"
	textwin print "/(tb30)ALT + 1, 2, 4, 8/(tb62)Game speed x1, x2, x4, x8/p"
	textwin print "/(tb62)(multiplayer: host only)/p"
	textwin print "/p/(tb30)/(fn1)ALT + click/(fn0)/p"
	textwin print "/(tb30)Diggle selected, click on .../p"
	textwin print "/(tb30)Tunnel (stone in inventory)/(tb62)Fill in a block of earth/p"
	textwin print "/(tb30)Tool, weapon, vehicle/(tb62)Recycle/p"
	textwin print "/(tb30)Building (own)/(tb62)Assign the diggle to it/p"
	textwin print "/(tb30)Crate on the ground/(tb62)Pick up the crate/p"
	textwin print "/(tb30)Crate in the inventory/(tb62)Recycle the crate/p"
	textwin print "/(tb30)Book/(tb62)Read/p"
	textwin print "/(tb30)Bomb/(tb62)Arm / defuse/p"
	textwin print "/(tb30)Allied diggle or building/(tb62)Attack/p"
	textwin print "/(tb30)Enemy building/(tb62)Conquer (pack up)/p"
	textwin print "/(tb30)Enemy baby/(tb62)Take the baby along/p"
	textwin print "/(tb30)Mushroom, item, wall/(tb62)Just walk there/p"
	textwin print "/p/(tb30)Building selected, click on .../p"
	textwin print "/(tb30)Diggle/(tb62)Assign the diggle/p"
	textwin print "/p/(tb30)Digging bar:/p"
	textwin print "/(tb30)ALT + button \"Delete\"/(tb62)Remove all own dig markers/p"
	textwin print "/p/(tb30)Some ALT+click hotkeys need the matching mods to be active./p"
}
textwin print "/p"
