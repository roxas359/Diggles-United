# DRE ki_friedenswand v1 (Plan 1212 Punkt 7, Nutzer 10.12. 17:30): Der Host-GameObserver (pt_wall) kennt die Friedenszeit, die KI
# (eigene Interpreter, nur beim Host) nicht. Alle 20 s Spielzeit bekommt jede KI per "ai exec" Endzeit und Zustand der Wand
# (::dre_ptw_ende_ki, ::dre_ptw_offen_ki). Nicht-KI-Plaetze: ai exec scheitert, catch.
proc dre_ki_ptw_melden {} {
	global dre_ptw_ende dre_ptw_offen dre_ki_ptw_zuletzt
	if {![info exists dre_ptw_ende]} { return }
	set t [gettime]
	if {[info exists dre_ki_ptw_zuletzt] && $t >= $dre_ki_ptw_zuletzt && $t - $dre_ki_ptw_zuletzt < 20} { return }
	set dre_ki_ptw_zuletzt $t
	set offen 0; if {[info exists dre_ptw_offen]} { set offen $dre_ptw_offen }
	set n 0
	;# v3 (Test 11.12. 05:05): Plaetze ohne KI erzeugen bei jedem Versuch "missing tcl interpreter" im Protokoll -> nach einem Fehlschlag 10 min auslassen (Einzelvariablen: Arrays im Beobachter werden beim Laden zu Skalaren)
	for {set i 0} {$i < 8} {incr i} {
		if {[info exists ::dre_ki_ptw_nicht_$i]} { set f [set ::dre_ki_ptw_nicht_$i]; if {$t >= $f && $t - $f < 600} { continue } }
		if {![catch {ai exec $i "set ::dre_ptw_ende_ki $dre_ptw_ende; set ::dre_ptw_offen_ki $offen"}]} { incr n; catch {unset ::dre_ki_ptw_nicht_$i} } else { set ::dre_ki_ptw_nicht_$i $t }
	}
	if {![info exists ::dre_ki_ptw_gemeldet] || $::dre_ki_ptw_gemeldet != "$n $offen"} { set ::dre_ki_ptw_gemeldet "$n $offen"; log "DRE ki_friedenswand: $n KI-Spieler kennen die Friedenswand (Ende [format %.0f $dre_ptw_ende] s, offen $offen)" }
}
