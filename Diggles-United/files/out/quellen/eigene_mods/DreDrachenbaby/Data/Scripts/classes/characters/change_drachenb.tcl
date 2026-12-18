$start
$before
		proc walk_near_pos {pos range} {
$put
		;# DreDrachenbaby (Diggles-RE, Extras): naechster eigener Zwerg (Original get_next_zwerg nimmt den ersten der Liste)
		proc dre_drb_naechster_zwerg {} {
			set l [obj_query this "-class Zwerg -owner own"]
			if {$l == 0} { return -1 }
			set p [get_pos this]
			set best -1
			set bd 1000000.0
			foreach z $l {
				set d [vector_dist $p [get_pos $z]]
				if {$d < $bd} { set bd $d; set best $z }
			}
			return $best
		}

		;# DreDrachenbaby: Ziel fuer den kleinen Angriff - nur wilde Monster (Besitzer -1), nie Mitspieler (Diplomatie bleibt unberuehrt)
		proc dre_drb_feind {} {
			set l [obj_query this "-class {Troll Wuker Schwefelwuker Spinne Kristallbrut Lavabrut Riesenhamster Fresspflanze Alienpflanze ElfenFluegelA ElfenFluegelB ElfenFluegelC ElfenFluegelD Riesenelfe} -range $print:ANGRIFF_REICHWEITE"]
			if {$l == 0} { return 0 }
			set p [get_pos this]
			set best 0
			set bd 1000000.0
			foreach f $l {
				if {[get_owner $f] != -1} { continue }
				if {[get_attrib $f atr_Hitpoints] < 0.01} { continue }
$if:NUR_VERTEIDIGEN
				;# nur Monster, die gerade einen eigenen Zwerg oder das Baby angreifen (genericfight: Methode get_attack_item)
				set ziel 0
				catch { if {[state_get $f] == "fight_dispatch"} { set ziel [call_method $f get_attack_item] } }
				if {$ziel == "" || $ziel == 0} { continue }
				if {![obj_valid $ziel]} { continue }
				if {[get_owner $ziel] != [get_owner this]} { continue }
$ifend
				set d [vector_dist $p [get_pos $f]]
				if {$d < $bd} { set bd $d; set best $f }
			}
			return $best
		}

		;# DreDrachenbaby: genericfight (fight_escape) ruft run_away, das hatte das Baby nicht (Flucht nur mit FLUCHT_LP > 0)
		proc run_away {pos} {
			st_walk_pos $pos
		}

$end

$start
$replace
        if {$idlecount > 5} {
			set idlecount 0
			set near_zwerg [obj_query this "-class Zwerg -range 5 -owner own"]
			if {$near_zwerg==0} {
				set next_zwerg [get_next_zwerg]
				if {$next_zwerg != -1} {
						//walk_near_pos [get_pos $next_zwerg] 6
						walk_near_zwerg [get_pos $next_zwerg] 6
						return
				}
			}
		}
		incr idlecount
$with
		;# DreDrachenbaby 0.21: Name (siehe evt_timer0) auch nach dem Laden setzen - obj_init setzt "Drachenbaby", gespeicherte Zeitgeber ersetzen den aus obj_init
		global dre_drb_name
		global dre_drb_nv; if {![info exists dre_drb_nv]} { set dre_drb_nv 0 }
		if {(![info exists dre_drb_name] || $dre_drb_name == "") && $dre_drb_nv < 3} { incr dre_drb_nv; catch { set dre_l {}; set dre_m 0; foreach dre_z [split [load_file data/Scripts/classes/zwerg/names.txt 0] "\n"] { set dre_z [string trim $dre_z]; if {$dre_z == ""} { continue }; if {$dre_z == "MALE" || $dre_z == "FEMALE"} { set dre_m [expr {$dre_z == "MALE"}]; continue }; if {$dre_m} { lappend dre_l $dre_z } }; if {[llength $dre_l]} { set dre_drb_name [lindex $dre_l [irandom [llength $dre_l]]] } } }
		if {[info exists dre_drb_name] && $dre_drb_name != "" && [get_objname this] != $dre_drb_name} { catch { set_objname this $dre_drb_name } }
$if:ANGRIFF
		;# DreDrachenbaby (Diggles-RE, Extras): kleiner Angriff mit dem vorhandenen Biss (init/fight.tcl DBBeat1 = stehen_beissen) ueber genericfight
		if {[get_owner this] >= 0 && ![get_gnomeposition this] && [get_attrib this atr_Hitpoints] >= $print:ANGRIFF_MIN_LP / 100.0} {
			set dre_f [dre_drb_feind]
			if {$dre_f != 0} {
				set attack_item $dre_f
				set attack_behaviour "offensive"
				set approach 0
				fight_startfight
				return
			}
		}
$ifend
$if:FOLGEN
		;# DreDrachenbaby: folgt zuegiger - Pruefung alle FOLGE_TAKT Leerlauf-Takte (Original 6), naechster eigener Zwerg, Ziel 2-3 Felder neben ihm (Original bis 6)
		if {$idlecount >= $print:FOLGE_TAKT} {
			set idlecount 0
			set near_zwerg [obj_query this "-class Zwerg -range $print:FOLGE_ABSTAND -owner own"]
			if {$near_zwerg==0} {
				set next_zwerg [dre_drb_naechster_zwerg]
				if {$next_zwerg != -1} {
					if {$print:AUFHOLEN > 0 && [vector_dist [get_pos this] [get_pos $next_zwerg]] > $print:AUFHOLEN} {
						;# Notloesung (Standard aus): weit abgehaengt -> neben den Zwerg setzen
						set dre_np [get_place -center [get_pos $next_zwerg] -mindist 1 -circle 3]
						if {[lindex $dre_np 0] > 0} {
							create_particlesource 13 [get_pos this] {0 -0.1 0.1} 16 1
							set_pos this $dre_np
							return
						}
					}
					walk_near_zwerg [get_pos $next_zwerg] 3
					return
				}
			}
		}
$ifend
		incr idlecount
$end
$start
$replace
		if {$own_gnome == 0} {
			log "Keine eigene Gnome dort gefunden, Drachenbaby wird dorthin nicht laufen"
			return
		}
$with
$if:FOLGEN
		if {$own_gnome == 0} {
			log "Keine eigene Gnome dort gefunden, Drachenbaby wird dorthin nicht laufen"
			return
		}
$ifend
		;# DreDrachenbaby 0.21 (Nutzerwunsch 29.11.): ohne FOLGEN laeuft das Baby ueberallhin, auch ohne eigenen Zwerg am Ziel (selbst erkunden)
$end
$start
$replace
	handle_event evt_timer0 {
	}
$with
	handle_event evt_timer0 {
		;# DreDrachenbaby 0.21 (Nutzerwunsch 29.11.): zufaelliger Name aus der Liste der maennlichen Zwergennamen (data/Scripts/classes/zwerg/names.txt, Abschnitt MALE),
		;# einmal gewuerfelt und am Baby gespeichert (dre_drb_name) - bleibt beim Speichern und Laden. Laeuft 1 s nach dem Start bzw. Laden, nur beim steuernden PC.
		global dre_drb_name
		catch {
			if {![info exists dre_drb_name] || $dre_drb_name == ""} {
				set dre_l {}; set dre_m 0
				foreach dre_z [split [load_file data/Scripts/classes/zwerg/names.txt 0] "\n"] { set dre_z [string trim $dre_z]; if {$dre_z == ""} { continue }; if {$dre_z == "MALE" || $dre_z == "FEMALE"} { set dre_m [expr {$dre_z == "MALE"}]; continue }; if {$dre_m} { lappend dre_l $dre_z } }
				if {[llength $dre_l]} { set dre_drb_name [lindex $dre_l [irandom [llength $dre_l]]] }
			}
			if {[info exists dre_drb_name] && $dre_drb_name != ""} { set_objname this $dre_drb_name }
		}
	}
$end
