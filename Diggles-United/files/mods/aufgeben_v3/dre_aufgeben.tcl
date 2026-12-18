;# Diggles-RE aufgeben v1 (eigener Code, Nutzer 11.12.): "Aufgeben" im Esc-Menue einer freien Partie (Huelle ab nacht126).
;# Die Huelle ruft im Haupt-Interpreter des aufgebenden PCs "dre_aufgeben 1" (Host merkt die Partei ueber die GameObserver-Methode
;# DreAufgeben, Laufschrift an alle) und 2 s spaeter "dre_aufgeben 2" (eigene Zwerge und Babys verschwinden - nur der eigene PC rechnet
;# sie, darum hier). Danach scheidet die Partei wie beim Tod aller Zwerge aus (GameObserver CheckPlayersLiving): volle Sicht zum Zuschauen,
;# Endfenster mit Statistik, sobald nur noch ein Team uebrig ist. Die Statistik zaehlt die entfernten Zwerge nicht als Tode
;# (diggles_re_aufgegeben.txt beim Host, partie_statistik v2).
proc dre_aufgeben {schritt} {
	set p 0; catch {set p [net localid]}
	if {$schritt == 1} {
		set go [obj_query 0 -class GameObserver -limit 1]
		if {$go != 0 && $go != ""} {
			if {[catch {call_method [lindex $go 0] DreAufgeben $p} f]} { log "DRE aufgeben: Meldung an den Host fehlgeschlagen: $f" }
		}
		log "DRE aufgeben: Partei $p gibt auf"
		return
	}
	set n 0
	foreach k {Zwerg Baby} {
		set l [obj_query 0 -class $k -owner $p -cloaked 1 -limit 1000]; if {$l == 0} { continue }
		foreach o $l { if {![catch {del $o}]} { incr n } }
	}
	log "DRE aufgeben: $n Zwerge/Babys von Partei $p entfernt"
}
