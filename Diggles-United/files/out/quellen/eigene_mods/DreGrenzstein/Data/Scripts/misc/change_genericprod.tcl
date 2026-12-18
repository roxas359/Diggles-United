// Diggles-RE eigener Mod DreGrenzstein 1 (29.11.): Der Spielstand speichert die Objekt-Variable tttfow_x/y mit (alter Wert 24) und stellt sie nach dem
// Init zurueck - darum den Wert fuer Grenzsteine beim Aufstellen und im Init direkt setzen (Test S4: verpackte Grenzsteine hatten nach dem Laden 24).
$start
$replace
		if {[info exist tttfow_x] && [info exist tttfow_y]} {
			log "FOW fuer [get_objclass [get_ref this]] mit x = $tttfow_x und y = $tttfow_y wird aufgedeckt"
			set_fogofwar this $tttfow_x $tttfow_y
		}
$with
$if:!DURCH_FELS
		if {[get_objclass this] == "Grenzstein"} { set tttfow_x $print:SICHTWEITE; set tttfow_y $print:SICHTWEITE } ;# DreGrenzstein
$ifend
$if:DURCH_FELS
		if {[get_objclass this] == "Grenzstein"} { set tttfow_x [expr {-$print:SICHTWEITE / 2}]; set tttfow_y $tttfow_x } ;# DreGrenzstein 1.1: Kasten ohne Sichtlinie
$ifend
		if {[info exist tttfow_x] && [info exist tttfow_y]} {
			log "FOW fuer [get_objclass [get_ref this]] mit x = $tttfow_x und y = $tttfow_y wird aufgedeckt"
			set_fogofwar this $tttfow_x $tttfow_y
		}
$end
$start
$replace
	if {[info exist tttfow_x] && [info exist tttfow_y]} {
		set_fogofwar this $tttfow_x $tttfow_y
	}
$with
$if:!DURCH_FELS
	if {[get_objclass this] == "Grenzstein"} { set tttfow_x $print:SICHTWEITE; set tttfow_y $print:SICHTWEITE } ;# DreGrenzstein
$ifend
$if:DURCH_FELS
	if {[get_objclass this] == "Grenzstein"} { set tttfow_x [expr {-$print:SICHTWEITE / 2}]; set tttfow_y $tttfow_x } ;# DreGrenzstein 1.1: Kasten ohne Sichtlinie
$ifend
	if {[info exist tttfow_x] && [info exist tttfow_y]} {
		set_fogofwar this $tttfow_x $tttfow_y
	}
$end
