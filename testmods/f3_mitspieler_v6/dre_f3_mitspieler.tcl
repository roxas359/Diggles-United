# DRE f3_mitspieler v5 (Diggles-RE, eigener Code, Plan 0203 Punkt 3 Stufe 2, decomp/out/e_pakete/BAUPLAN_F3_MITSPIELER.md Abschnitt 5 und 6).
# Jeder PC meldet die F3-Werte seiner EIGENEN Zwerge an die Verbuendeten, die sie beim Mitspieler nicht aktuell sehen:
#   dre_mp_f3 <zwerg> <platz> <auto> <frei> <arbeit> <arbeitsplatz> <plaetze> <partner> <schwanger> <klassennr...>
# Nur Ziffern und Leerzeichen, unter 400 Zeichen. Je 3-s-Takt (dre_mp_mat_takt) hoechstens 6 Zeilen, nur Aenderungen, alle 60 s alles;
# nur wenn es Verbuendete gibt. dre_mp_-Zeilen gehen in jeder MP-Art durch, der Host reicht sie weiter (Huelle koop_zeile_ok/typ 71).
# Der Empfaenger speichert nur Zwerge, die dem sendenden Platz gehoeren und von ihm gesteuert werden, und nur von Verbuendeten
# (gleiche Pruefung wie die F3-Seite: dre_verbuendete, Rueckfall Koop-Partner, nie "enemy"). Ablage im Haupt-Interpreter
# ::dre_f3_d(<zwerg>) = {platz zeit gen auto frei arbeit arbeitsplatz plaetze partner schwanger {klassennr}}; die F3-Seite
# (text/doc/*/info_gnomes.tcl) laeuft im selben Interpreter (RunDocScript und systeminit.tcl beide ueber CObj::GetInterp(g_ObjMgr)).
# Kein call_method, kein set_event, nichts an fremden Zwergen aendern - nur lesen und anzeigen.

proc dre_mp_f3_verb {} {
	;# wie dre_f3_verbuendete in info_gnomes.tcl (f3_mitspieler v1-v4)
	set ich [get_local_player]
	set l {}
	if {[info commands dre_verbuendete] != ""} { catch { set l [dre_verbuendete] } } elseif {[info commands dre_koop_an] != ""} {
		set k 0; catch { set k [dre_koop_an] }
		if {$k} { if {$ich == 0} { set l 5 } else { set l 0 } }
	}
	set r {}
	foreach p $l {
		set d ""; catch { set d [get_diplomacy $ich $p] }
		if {$d != "enemy" && $p != $ich} { lappend r $p }
	}
	return $r
}

proc dre_mp_f3_zahl {w} { if {[string is integer -strict $w] && $w >= 0} { return [expr {int($w)}] }; return 0 }

proc dre_mp_f3_werte {z} {
	set auto 1; catch { set auto [expr {[get_prodautoschedule $z] ? 1 : 0}] }
	set frei 0; catch { if {[get_remaining_sparetime $z] > 0} { set frei 1 } }
	set arbeit 0; catch { if {[state_get $z] == "work_dispatch"} { set arbeit 1 } }
	set ap 0; catch { if {[get_objtype $z] == "gnome"} { set ap [dre_mp_f3_zahl [prod_gnome_get_preferred_workplace $z]] } }
	set pl 0; catch { set pl [dre_mp_f3_zahl [inv_getsize $z]] }
	set pa 0; catch { set pa [dre_mp_f3_zahl [partner_info getpartner $z]] }
	set sw 0; catch { if {[partner_info getpregnancy $z]} { set sw 1 } }
	set kl {}
	catch {
		foreach i [inv_list $z] {
			set k -1; catch { set k [ClassID [get_objclass $i]] }
			if {[string is integer -strict $k] && $k >= 0} { lappend kl $k }
			if {[llength $kl] >= 40} { break }
		}
	}
	return [string trim "$auto $frei $arbeit $ap $pl $pa $sw [join [lsort -integer $kl] { }]"]
}

proc dre_mp_f3_takt {} {
	if {[catch {get_local_player} ich] || ![string is integer -strict $ich] || $ich < 0} { return 0 }
	if {![llength [dre_mp_f3_verb]]} { return 0 }   ;# nur wenn es Verbuendete gibt
	set jetzt [clock seconds]
	if {![info exists ::dre_mpf3_voll] || $jetzt - $::dre_mpf3_voll >= 60 || $jetzt < $::dre_mpf3_voll} { set ::dre_mpf3_voll $jetzt; catch { unset ::dre_mpf3_alt } }
	set l [obj_query 0 -type {gnome baby} -owner $ich]   ;# wie die F3-Seite
	if {$l == 0 || $l == ""} { return 0 }
	set l [lsort -integer $l]
	;# reihum: nach dem zuletzt gesendeten Zwerg weitermachen, damit bei vielen Aenderungen keiner verhungert
	if {[info exists ::dre_mpf3_ab]} {
		set vorn {}; set hinten {}
		foreach z $l { if {$z > $::dre_mpf3_ab} { lappend vorn $z } else { lappend hinten $z } }
		set l [concat $vorn $hinten]
	}
	set st [expr {[info commands dre_steuerung] != ""}]
	set n 0
	foreach z $l {
		;# v5b (Koop-Runde 5, 04.12.): dre_steuerung liefert eine Kommazahl ("0.0") - als Zahl vergleichen, nicht als Ganzzahl-Text
		if {$st && ([catch {dre_steuerung $z} s] || ![string is double -strict $s] || int($s) != $ich)} { continue }   ;# nur selbst gesteuerte
		set w [dre_mp_f3_werte $z]
		if {[info exists ::dre_mpf3_alt($z)] && $::dre_mpf3_alt($z) == $w} { continue }
		set zeile "dre_mp_f3 $z $ich $w"
		while {[string length $zeile] >= 400} { set zeile [lrange $zeile 0 [expr {[llength $zeile] - 2}]] }
		set ::dre_mpf3_alt($z) $w
		set ::dre_mpf3_ab $z
		dre_mpm_senden $zeile
		if {[incr n] >= 6} { break }
	}
	return $n
}

proc dre_mp_f3 {z platz args} {
	if {[llength $args] < 7 || [llength $args] > 47} { return }
	foreach x [concat [list $z $platz] $args] { if {![string is integer -strict $x] || $x < 0} { return } }
	set ich -1; catch { set ich [get_local_player] }
	if {$platz == $ich} { return }
	if {[lsearch -exact [dre_mp_f3_verb] $platz] < 0} { return }   ;# nur Verbuendete (Feind-PCs bekommen die Zeile ueber die Weiterleitung, verwerfen sie hier)
	if {[catch {obj_valid $z} ok] || !$ok} { return }
	if {[catch {get_owner $z} o] || $o != $platz} { return }
	if {[catch {get_objtype $z} t] || ($t != "gnome" && $t != "baby")} { return }
	if {[info commands dre_steuerung] != "" && ![catch {dre_steuerung $z} s] && [string is double -strict $s] && $s >= 0 && int($s) != $platz} { return }   ;# v5b: Kommazahl
	set g 0; catch { set g [lindex [dre_nummer_info $z] 0] }
	set pl [lindex $args 4]; if {$pl > 60} { set pl 60 }
	set ::dre_f3_d($z) [list $platz [clock seconds] $g [expr {[lindex $args 0] ? 1 : 0}] [expr {[lindex $args 1] ? 1 : 0}] [expr {[lindex $args 2] ? 1 : 0}] \
		[lindex $args 3] $pl [lindex $args 5] [expr {[lindex $args 6] ? 1 : 0}] [lrange $args 7 end]]
	if {![info exists ::dre_mpf3_n]} { set ::dre_mpf3_n 0 }
	if {[incr ::dre_mpf3_n] == 1} { catch { dre_log "DRE f3_mitspieler v5: erste F3-Werte von Platz $platz (Zwerg $z)" } }
}

set ::dre_f3_mitspieler 5b
