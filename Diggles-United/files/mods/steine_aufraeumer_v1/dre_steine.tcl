# Diggles-RE (eigener Code, Vorschlag Schicht 1312, Frage 10): Aufraeumer fuer lose Steine in freien Mehrspieler-Partien.
# Messung 12.12. (Bericht 1312 §16.8): ein Stein (Objekt mit Skript) kostet ~166 KB; im 6er-Langlauf lagen nach 90 min 938 Steine herum.
# Liegen mehr als dre_st_grenze lose Steine (nicht getragen, nicht im Lager, nicht verpackt, nicht reserviert) auf der Karte, entfernt der
# Host die am weitesten von Lagern/Steinmetzen/Feuerstellen entfernten bis auf dre_st_ziel. Nur Host bzw. Mehrspieler, nicht im Koop
# (Kampagnen-Karte), nicht allein. Aufruf aus dre_stat_takt (alle 5 s, Huelle stat_takt), Arbeit hoechstens alle 60 s Spielzeit.
# Abschalten: Datei diggles_re_ohne_steineaufraeumer im Spielordner.
set ::dre_st_grenze 300
set ::dre_st_ziel 250
set ::dre_st_max_je_lauf 150
proc dre_steine_takt {{mp 0}} {
	if {!$mp || [file exists diggles_re_ohne_steineaufraeumer]} { return }
	set k 0; catch { set k [string trim [load_file diggles_re_koop.txt 0]] }
	if {$k == 1} { return }
	set t [gettime]
	if {[info exists ::dre_st_zeit] && $t >= $::dre_st_zeit && $t - $::dre_st_zeit < 60} { return }
	set ::dre_st_zeit $t
	set l [obj_query 0 "-class Stein -flagneg {contained instore locked boxed} -alloc -1 -limit 100000"]
	if {$l == 0} { return }
	set n [llength $l]
	if {$n <= $::dre_st_grenze} { return }
	set orte {}
	foreach kl {Lager Steinmetz Feuerstelle} {
		set g [obj_query 0 "-class $kl -limit 1000"]
		if {$g == 0} { continue }
		foreach o $g { catch { lappend orte [get_pos $o] } }
	}
	set liste {}
	foreach s $l {
		if {[catch {get_pos $s} p]} { continue }
		set px [lindex $p 0]; set py [lindex $p 1]; set d 1e9
		foreach o $orte {
			set dx [expr {$px - [lindex $o 0]}]; set dy [expr {$py - [lindex $o 1]}]
			set e [expr {$dx * $dx + $dy * $dy}]
			if {$e < $d} { set d $e }
		}
		lappend liste [list $d $s]
	}
	set weg [expr {$n - $::dre_st_ziel}]
	if {$weg > $::dre_st_max_je_lauf} { set weg $::dre_st_max_je_lauf }
	set z 0
	foreach e [lsort -real -decreasing -index 0 $liste] {
		if {$z >= $weg} { break }
		set s [lindex $e 1]
		if {[catch {get_objclass $s} c] || $c != "Stein"} { continue }
		if {![catch {del $s}]} { incr z }
	}
	log "DRE steine_aufraeumer: $n lose Steine, $z entfernt (Grenze $::dre_st_grenze, Ziel $::dre_st_ziel)"
}
