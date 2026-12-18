$if:BUECHER_NACH_FERTIGKEIT
$start
$before
	method find_slot_for_retrieving {itemtype} {
$put
	method dre_buch_fach {dre_bitem} {   ;# DreLager 1.1: Fach fuer ein bestimmtes Buch (Methoden kennen keine Vorgabe-Argumente, Parameter sind global)
		return [dre_buch_fach $dre_bitem]
	}

$end
$start
$replace
			set slidx [find_slot_for_storing [get_objclass $item]]
$with
			if {[get_objclass $item] == "Schatzbuch"} { set slidx [dre_buch_fach $item] } else { set slidx [find_slot_for_storing [get_objclass $item]] }   ;# DreLager 1.1
$end
$start
$before
		proc find_slot_for_retrieving {itemtype} {
$put
		;# DreLager 1.1 (Diggles-RE, eigener Code, Nutzerwunsch 27.11.): Buecher (alle Klasse Schatzbuch) nur zu Buechern derselben Fertigkeit legen.
		;# Die Fertigkeit steht nur im Buch (gain = {Attribut Wert}, gesetzt von Editor_Set_Info beim Host); ohne gain -> Art "?" (eigener Stapel).
		proc dre_buchart {item} {
			if {[catch {net localid} dre_lid] == 0 && $dre_lid != 0 && (([llength [info commands dre_koop_an]] && [dre_koop_an]) || (![catch {string trim [load_file diggles_re_koop.txt 0]} dre_kv] && $dre_kv == 1)) && [catch {obj_eval $item {set dre_hostwert}}]} { return "?" }   ;# 1.3 (Review 27.11. S2: beim Gast steht diggles_re_koop.txt meist auf 0 -> Huellen-Abfrage dre_koop_an ab nacht86f); 1.2 (Review 11 Nr. 3): Koop-Gast - ohne Host-Wert (koop_netz v4) ist gain nur die Vorgabe atr_Mood 0.5
			if {[catch {obj_eval $item {set gain}} g] || [catch {llength $g} n] || $n != 2} { return "?" }
			if {[lindex $g 1] < 0} { return "[lindex $g 0]-" }
			return [lindex $g 0]
		}
		proc dre_buch_fach {item} {
			global max_slots slotlist
			set art [dre_buchart $item]; set best -1; set bestn -1; set leer -1
			for {set i 0} {$i < $max_slots} {incr i} {
				set typ [get_slot_itemtype $i]
				if {$typ == "Schatzbuch" && ![is_slot_full $i] && [dre_buchart [lindex [lindex $slotlist $i] 0]] == $art} {
					set n [get_slot_itemcount $i]; if {$n > $bestn} { set best $i; set bestn $n }
				}
				if {$leer == -1 && $typ == 0} { set leer $i }
			}
			if {$best > -1} { return $best }
			if {$leer > -1} { return $leer }
			return [find_slot_for_storing Schatzbuch]
		}

$end
$ifend
