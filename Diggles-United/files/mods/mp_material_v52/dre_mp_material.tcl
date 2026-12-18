# Diggles-RE mp_material (eigener Mod, Nachtschicht 18./19.11.2026, Plan 2): Sichtweiten-Regel fuer Material in ALLEN Mehrspieler-Arten.
#
# Problem (Tests R2/R3 18.11., W748-W753): Der Produktionsplaner eines PCs nimmt nur Gegenstaende, die auf DIESEM PC angelegt wurden
# oder aus dem Spielstand stammen. Erntet/baut ein Mitspieler ab, entsteht der Ertrag aber auf dem PC, der den Pilz/Stein steuert
# (meist der Host) -> die Gebaeude des Mitspielers verarbeiten ihn nie. mp_koop v16j/v16k half nur im Koop und nur bei Produktions-
# gebaeuden im Umkreis von 14 Feldern.
#
# Regel (Nutzer 18.11.): Ein Gegenstand gehoert dem Spieler, in dessen GEBAEUDE-Sichtweite er liegt. Sichtweite = Rechteck aus
# set_fogofwar des Gebaeudes (Huelle nacht79r: dre_sicht, +0x364/+0x368). Jedes Gebaeude zaehlt (Typ production, energy, protection,
# elevator - also auch Lager, Grenzstein, Farm), keine Zwergensicht. Liegt er in mehreren: das naechste Gebaeude gewinnt; bei etwa
# gleichem Abstand (weniger als 1 Feld Unterschied zwischen verschiedenen PCs) bleibt er, wo er ist.
#
# Umsetzung: Jeder PC prueft alle 10 s die Gegenstaende, die ER steuert (dre_steuerung = eigener Platz oder eine KI, die er steuert).
# Gehoert einer nach der Regel einem Spieler, den ein ANDERER PC steuert (dre_spieler_pc), loescht er ihn und der andere PC legt ihn
# neu an (Zeile dre_mp_mat_neu, Huelle-Kanal Syst 71, der Host leitet weiter). Nur Rohstoffe und Nahrung (Positivliste), nur
# Gegenstaende, die frei liegen (nicht getragen, nicht reserviert) und schon im vorigen Durchlauf da waren (wiederverwendete Nummern).

set ::dre_mpm_klassen {Stein Kohle Eisenerz Golderz Kristallerz Eisen Gold Pilzhut Pilzstamm Grillpilz Grillhamster Bier Pilzschnaps Raupensuppe Pilzbrot Raupenschleimkuchen Gourmetsuppe Hamstershake}   ;# = mp_koop v16j (Review 18.11. Befund 2): keine Tiere, keine Story-/Raetsel-Gegenstaende (Kristall!)   ;# Plan 5 (19.11.): keine *brocken - Neuanlage setzt den Restinhalt auf 30 (calls/brocken.tcl:55-56) = Erz-Vermehrung; Abbau laeuft ohnehin per Fernaufruf
set ::dre_mpm_typen {production energy protection elevator}

proc dre_mpm_ich {} { if {[catch {net localid} i]} { return -1 }; return $i }
proc dre_mpm_pc {spieler} {
	if {$spieler < 0} { return -1 }
	if {[info exists ::dre_mpm_pc_cache($spieler)]} { return $::dre_mpm_pc_cache($spieler) }
	set r -1; catch { set r [expr {int([dre_spieler_pc $spieler])}] }
	return $r
}
# Gebaeude mit Sichtweite: Liste {nr x y xr yr pc}
proc dre_mpm_gebaeude {} {
	set l [obj_query 0 -type $::dre_mpm_typen -limit 2000]
	if {$l == 0} { return {} }
	set r {}
	foreach g $l {
		if {[string match "Leiter*" [get_objclass $g]]} { continue }   ;# v13 (Review 21.11.): Leitern sind Typ elevator, aber kein Gebaeude mit Sichtweite fuer die Material-Regel
		if {[catch {get_owner $g} ow] || $ow < 0} { continue }
		if {[catch {get_boxed $g} bx] == 0 && $bx} { continue }
		if {[catch {dre_sicht $g} s] || [llength $s] < 2} { continue }
		foreach {xr yr} $s break
		if {$xr <= 0 || $yr <= 0} { continue }
		set pc [dre_mpm_pc $ow]; if {$pc < 0} { continue }
		set p [get_pos $g]
		lappend r [list $g [lindex $p 0] [lindex $p 1] $xr $yr $pc]
	}
	return $r
}
# Plan 5 Fall 3 (decomp/out/plan5_obj_init.md): Die Fachliste eines Lagers (slotlist/slottypes: welcher Gegenstand in welchem Fach)
# fuehrt nur der PC, der das Lager steuert. Nach einem MP-Laden (Gleichstand, Lade-Lobby) hat die Kopie des anderen PCs eine LEERE
# Liste -> find_slot_of_item -1, eingelagertes Material ist nicht mehr entnehmbar (lager.tcl:693-707, z_work_prod.tcl:1240-1253).
# Alle 60 s: steht ein Gegenstand im Lager-Inventar, aber in keinem Fach, wird die Liste aus den Lagen neu aufgebaut (die Faecher
# liegen fest: slotx/sloty aus obj_init, lager.tcl:563-564; Einlagern setzt die Lage, lager.tcl:937-945).
# v9: Rumpf fuer obj_eval im Lager (dort gelten slotlist/slottypes des Lagers; eigene Procs dieses Interpreters sind dort nicht
# sichtbar, deshalb als Text wie in v8). ::dre_il wird davor gesetzt (Inventarliste). Ergebnis = Zahl entfernter Eintraege.
set ::dre_mpl_altweg_rumpf {
	set dre_w 0; set dre_k 0; set dre_neu {}
	foreach dre_slot $slotlist {
		if {$dre_slot != 0} {
			set dre_rest {}
			foreach dre_i $dre_slot { if {[lsearch -exact $dre_il $dre_i] < 0} { incr dre_w } else { lappend dre_rest $dre_i } }
			if {![llength $dre_rest]} { set dre_rest 0; set slottypes [lreplace $slottypes $dre_k $dre_k 0] }
			set dre_slot $dre_rest
		}
		lappend dre_neu $dre_slot; incr dre_k
	}
	set slotlist $dre_neu
	foreach dre_v {dre_il dre_neu dre_slot dre_rest dre_i dre_k} {catch {unset $dre_v}}; catch {unset dre_v}
	lindex [list $dre_w [unset dre_w]] 0
}
# v24 (K40, Nutzertest 23.11. 22:14): Beim Abbau eines Lagers legt das Original (lager.tcl prepare_packtobox, erster Abbauschritt) den Inhalt
# unsichtbar nach -100/-100/-100; bis das Lager eingepackt ist (get_boxed) vergehen mehrere Abbauschritte. In dieser Zeit hielt dre_mp_lager_lage
# (v16) die Gegenstaende fuer "neben dem Fach" und rief init -> alles wieder sichtbar in den Faechern, und es blieb nach dem Einpacken so
# (Host-Lager 2909/4504/5536 am 23.11.). Lager im Abbau (prod_pack) oder nicht fertig gebaut (Bauschritt <= hoechster) nicht anfassen.
proc dre_mp_lager_im_abbau {l} {
	if {![catch {get_prod_pack $l} p] && $p} { return 1 }
	;# Bauschritt nur bei SELBST gesteuerten Lagern: die Tcl-Variablen einer fremden Kopie laufen nicht mit (bei einem in dieser Sitzung
	;# gebauten fremden Lager bliebe buildup_step 0 -> sonst waere es dauerhaft "im Abbau" und die Anzeige-Hilfe v23 fiele aus)
	if {[catch {dre_steuerung $l} st] || int($st) != [dre_mpm_ich]} { return 0 }
	if {![catch {obj_eval $l {list $buildup_step $max_buildup_step}} b] && [llength $b] == 2} {
		foreach {s m} $b break
		if {[string is integer -strict $s] && [string is integer -strict $m] && $s <= $m} { return 1 }
	}
	return 0
}
proc dre_mp_lager_pruefen {} {
	if {[info exists ::dre_mpl_zeit] && [clock seconds] - $::dre_mpl_zeit < 60} { return 0 }
	set ::dre_mpl_zeit [clock seconds]
	set ll [obj_query 0 -class Lager -limit 100 -cloaked 1]
	if {$ll == 0} { return 0 }
	set n 0
	foreach l $ll {
		if {[dre_mp_lager_im_abbau $l] || (![catch {get_boxed $l} dre_b] && $dre_b)} { continue }   ;# v24 (K40): Lager im Abbau/eingepackt - Fachliste nicht aus den Lagen (-100) neu bauen
		if {[catch {inv_list $l} il]} { continue }
		if {$il == 0} { set il {} }
		if {[catch {obj_eval $l {set slotlist}} sl]} { continue }
		set alle [join $sl]; set fehlt 0
		foreach i $il { if {[lsearch -exact $alle $i] < 0 && ![catch {get_instore $i} is] && $is} { incr fehlt } }   ;# v17 (K30b): nur eingelagerte zaehlen
		;# v9 (Test P2, W852): Fach-Eintraege, die nicht (mehr) im Inventar sind, sind immer veraltet - store_item/retrieve_item
		;# (lager.tcl:901-1000) aendern Fachliste und Inventar im selben Schritt. Sie entstehen bei Gast-Lagern: die Host-Kopie
		;# bekommt das Inventar per dre_koop_invg (inv_rem), die Fachliste bleibt stehen und kommt mit dem Spielstand zum Gast.
		;# Original validate_store_content (lager.tcl:1014) raeumt nur ungueltige Objekte. Hier wie retrieve_item austragen.
		set alt 0
		foreach i $alle { if {$i != 0 && [lsearch -exact $il $i] < 0} { incr alt } }
		if {$alt && !$fehlt} {
			set r [catch {obj_eval $l "set dre_il [list $il]\n$::dre_mpl_altweg_rumpf"} e]
			if {$r} { log "DRE MP-Lager: $l alte Fach-Eintraege nicht entfernt ($e)" } else { incr n; log "DRE MP-Lager: $l $e alte Fach-Eintraege entfernt" }
			continue
		}
		if {!$fehlt || ![llength $il]} { continue }
		set r [catch {obj_eval $l {
			set slotlist {}; set slottypes {}
			for {set dre_k 0} {$dre_k < $max_slots} {incr dre_k} { lappend slotlist 0; lappend slottypes 0 }   ;# v8: so viele Faecher wie das Lager hat
			set dre_lp [get_pos this]
			foreach dre_i [inv_list this] {
				if {[catch {get_instore $dre_i} dre_is] || !$dre_is} { continue }   ;# v17 (K30b): nur eingelagerte (Merkmal instore)
				if {[catch {get_pos $dre_i} dre_p]} { continue }
				set dre_dx [expr {[lindex $dre_p 0] - [lindex $dre_lp 0]}]; set dre_dy [expr {[lindex $dre_p 1] - [lindex $dre_lp 1]}]
				;# v8: BetterStorage legt manche Klassen hoeher/tiefer ab (lager.tcl store_item: Kiepen, Schubkarre, Taucherglocke, Ringe -0.4,
				;# Schatzbuch +0.6; Fachreihen nur 0.75 auseinander) -> fuer die Zuordnung zurueckrechnen, sonst landen sie in der Nachbarreihe
				set dre_kl [get_objclass $dre_i]
				if {[lsearch {Holzkiepe_ Grosse_Holzkiepe_ Schubkarren_ Taucherglocke Ring_Der_Erde Ring_Der_Luft Ring_Der_Magie Ring_Des_Feuers Ring_Des_Lebens Ring_Des_Wassers Ring_Des_Wissens} $dre_kl] > -1} {
					set dre_dy [expr {$dre_dy + 0.4}]
				} elseif {$dre_kl == "Schatzbuch"} { set dre_dy [expr {$dre_dy - 0.6}] }
				;# v21 (Nutzertest 23.11. abends): naechstes PASSENDES Fach wie find_slot_for_storing/is_slot_full (lager.tcl): eine Kiste nur in ein
				;# leeres Fach, sonst nur zu gleicher Klasse ohne Kiste und unter slot_size. Vorher das naechste Fach ueberhaupt -> lagen die Kisten
				;# alle in Reihe 1, kamen je zwei (auch gemischt: Grenzstein + Brauerei) in ein Fach; die Liste kam mit dem Spielstand zum Gast.
				set dre_bx 0; catch { set dre_bx [get_boxed $dre_i] }
				set dre_c {}
				for {set dre_k 0} {$dre_k < $max_slots} {incr dre_k} {
					set dre_ax [expr {$dre_dx - [lindex $slotx [expr {$dre_k % 6}]]}]; set dre_ay [expr {$dre_dy - [lindex $sloty [expr {$dre_k / 6}]]}]
					lappend dre_c [list [expr {$dre_ax * $dre_ax + $dre_ay * $dre_ay}] $dre_k]
				}
				set dre_b -1
				foreach dre_e [lsort -real -index 0 $dre_c] {
					set dre_k [lindex $dre_e 1]; set dre_s [lindex $slotlist $dre_k]
					if {$dre_s == 0} { set dre_b $dre_k; break }
					if {$dre_bx} { continue }
					set dre_f [lindex $dre_s 0]; set dre_fb 0; catch { set dre_fb [get_boxed $dre_f] }
					if {$dre_fb || [catch {get_objclass $dre_f} dre_fk] || $dre_fk != $dre_kl || [llength $dre_s] >= $slot_size} { continue }
					set dre_b $dre_k; break
				}
				if {$dre_b < 0} { continue }   ;# kein passendes Fach (Lager voll) - nicht eintragen
				set dre_slot [lindex $slotlist $dre_b]
				if {$dre_slot == 0} { set dre_slot $dre_i; set slottypes [lreplace $slottypes $dre_b $dre_b [get_objclass $dre_i]] } else { lappend dre_slot $dre_i }
				set slotlist [lreplace $slotlist $dre_b $dre_b $dre_slot]
			}
			foreach dre_v {dre_k dre_lp dre_i dre_p dre_dx dre_dy dre_kl dre_b dre_bd dre_ax dre_ay dre_d dre_slot dre_is dre_bx dre_c dre_e dre_s dre_f dre_fb dre_fk} {catch {unset $dre_v}}; catch {unset dre_v}   ;# v10 (W853): Hilfsvariablen nicht im Lager-Objekt (Spielstand) lassen
		}} e]
		if {$r} { log "DRE MP-Lager: $l nicht repariert ($e)"; continue }
		incr n; log "DRE MP-Lager: Fachliste von $l neu aufgebaut ($fehlt von [llength $il] Gegenstaenden fehlten)"
	}
	set ::dre_mpl_n $n
	return $n
}
# Plan 5 (offene Frage): Leitern legen ihre Engine-Logik im Zeitgeber evt_timer0 an (transport.tcl: create_ladderlogic +
# set_ladderrange). Zeitgeber laufen (vermutlich) nur beim steuernden PC -> die Kopie beim anderen PC haette keine Leiter-Logik,
# seine Zwerge koennten fremde Leitern nicht nutzen. Alle 15 s: aufgebaute Leiter ohne Logik (Huelle ab nacht79v: dre_logik)
# -> Startcode der Klasse hier nachholen. Hat die Kopie die Logik schon, passiert nichts.
proc dre_mp_leiter_pruefen {} {
	if {![llength [info commands dre_logik]]} { return 0 }
	if {[info exists ::dre_mpl2_zeit] && [clock seconds] - $::dre_mpl2_zeit < 15} { return 0 }
	set ::dre_mpl2_zeit [clock seconds]
	set ll [obj_query 0 -class {Leiter Leiter_Metall Leiter_Kristall} -limit 500 -cloaked 1]
	if {$ll == 0} { return 0 }
	set n 0
	foreach l $ll {
		if {[catch {dre_logik $l} lg] || $lg != 0} { continue }
		if {[catch {get_boxed $l} bx] || $bx} { continue }
		if {[catch {is_contained $l} ic] == 0 && $ic} { continue }
		if {![info exists ::dre_mpl2_seit($l)]} { set ::dre_mpl2_seit($l) [clock seconds]; continue }   ;# erst nach 20 s ohne Logik (der Zeitgeber kommt nach 3 s)
		if {[clock seconds] - $::dre_mpl2_seit($l) < 20} { continue }
		unset ::dre_mpl2_seit($l)
		switch -- [get_objclass $l] {
			Leiter { set c {create_ladderlogic this; set_ladderrange this 22} }
			Leiter_Metall { set c {create_ladderlogic this; set_ladderrange this 32} }
			default { set c {create_ladderlogic this; if {[llength [info commands dre_ll_bereich]]} { set_ladderrange this [dre_ll_bereich] } else { set_ladderrange this 42 }} }
		}
		if {![catch {obj_eval $l $c} e]} { incr n } else { log "DRE MP-Leiter: $l nicht ergaenzt ($e)" }
	}
	if {$n} { log "DRE MP-Leiter: $n Leiter(n) ohne Logik ergaenzt (fremd gesteuert)" }
	set ::dre_mpl2_n $n
	return $n
}
# Vorschlag v7 (19.11. Nacht, braucht Huelle ab nacht79w: "dre_logik nr 4" und "dre_aufzug_kabine nr"):
# Aufzuege legen ihre Engine-Logik wie Leitern nur im Zeitgeber an (transport.tcl evt_timer0: new <Kabine> +
# create_elevatorlogic + set_elevatorproperties). Beim nicht steuernden PC fehlt sie, bis zum naechsten gemeinsamen Laden.
# Die Kabine kommt aber ueber den Objekt-Abgleich -> hier dieselbe Kabine verknuepfen (KEIN neues Objekt anlegen, das waere
# ein zweites Netz-Objekt). Kabine = naechste Kabine der passenden Klasse mit |dx| < 1, die noch keine Logik bewegt.
proc dre_mp_aufzug_pruefen {} {
	if {![llength [info commands dre_aufzug_kabine]]} { return 0 }
	if {[info exists ::dre_mpa_zeit] && [clock seconds] - $::dre_mpa_zeit < 15} { return 0 }
	set ::dre_mpa_zeit [clock seconds]
	set al [obj_query 0 -class {Aufzug Dampfaufzug Kristallaufzug} -limit 200 -cloaked 1]
	if {$al == 0} { return 0 }
	set belegt {}
	foreach a $al { set k [dre_aufzug_kabine $a]; if {$k >= 0} { lappend belegt $k } }
	set n 0
	foreach a $al {
		if {[catch {dre_logik $a 4} lg] || $lg != 0} { continue }
		if {[catch {get_boxed $a} bx] || $bx} { continue }
		if {[catch {is_contained $a} ic] == 0 && $ic} { continue }
		if {![info exists ::dre_mpa_seit($a)]} { set ::dre_mpa_seit($a) [clock seconds]; continue }   ;# erst nach 20 s ohne Logik
		if {[clock seconds] - $::dre_mpa_seit($a) < 20} { continue }
		set kl [get_objclass $a]
		switch -- $kl {
			Aufzug { set kk Aufzugkabine; set c "create_elevatorlogic this %K 1; set_elevatorproperties this 1000 0 2.0" }
			Dampfaufzug { set kk Dampfaufzugkabine; set c "create_elevatorlogic this %K 1; set_elevatorproperties this 1000 1 0.2 0.4" }
			default { set kk Kristallaufzugkabine; set c "create_elevatorlogic this %K 0; set_elevatorproperties this 1000 0 100.0 100.0 1" }
		}
		set p [get_pos $a]; set ax [lindex $p 0]; set ay [lindex $p 1]
		set best -1; set bd 1e9
		set kl2 [obj_query $a -class $kk -range 40 -limit 20 -cloaked 1]
		if {$kl2 != 0} {
			foreach k $kl2 {
				if {[lsearch -exact $belegt $k] >= 0} { continue }
				set kp [get_pos $k]
				if {abs([lindex $kp 0] - $ax) >= 1.0} { continue }
				set d [expr {abs([lindex $kp 1] - $ay)}]
				if {$d < $bd} { set bd $d; set best $k }
			}
		}
		if {$best < 0} { log "DRE MP-Aufzug: $a ($kl) ohne Logik, keine freie Kabine gefunden"; continue }
		unset ::dre_mpa_seit($a)
		if {![catch {obj_eval $a [string map [list %K $best] $c]} e]} { incr n; lappend belegt $best; log "DRE MP-Aufzug: $a ($kl) mit Kabine $best verknuepft" } else { log "DRE MP-Aufzug: $a nicht ergaenzt ($e)" }
	}
	set ::dre_mpa_n $n
	return $n
}
# Vorschlag v7 (Plan 5 Fall 7, decomp/out/plan5_obj_init.md): Zipfelmuetze. Beim Tod eines Zwergs legt der steuernde PC die
# Muetze an und setzt die Werte des Toten nur bei sich (items/muetzen.tcl:59 set_parameters, Aufruf zwerg/z_events.tcl:2233).
# Die anderen PCs haben nur "Niemand" ohne Geschlecht -> Wiederbelebung im Tempel eines anderen Spielers bricht ab
# (z_work_prod.tcl:1510 call_method $cap get_gender: "can't read m_gender"), nach einem Gleichstand auch beim Erzeuger.
# Jeder PC schickt alle 20 s die Werte der Muetzen, die er steuert (nur geaenderte, je Wert eine Zeile, nur flache Werte).
set ::dre_mpz_werte {m_gender m_name m_worktime m_expmax m_attribs m_age}
proc dre_mp_muetze_pruefen {} {
	if {![llength [info commands dre_steuerung]]} { return 0 }
	if {[info exists ::dre_mpz_zeit] && [clock seconds] - $::dre_mpz_zeit < 20} { return 0 }
	set ::dre_mpz_zeit [clock seconds]
	set ich [dre_mpm_ich]; if {$ich < 0} { return 0 }
	set l [obj_query 0 -class Zipfelmuetze -limit 500 -cloaked 1]; if {$l == 0} { return 0 }
	set n 0
	foreach c $l {
		if {[catch {dre_steuerung $c} st] || int($st) != $ich} { continue }
		if {[catch {obj_eval $c {info exists m_gender}} da] || !$da} { continue }   ;# Muetze ohne Werte (Gleichstand-Rest) -> nichts verteilen
		foreach v $::dre_mpz_werte {
			if {[catch {obj_eval $c [list set $v]} w]} { continue }
			if {[info exists ::dre_mpz_alt($c,$v)] && $::dre_mpz_alt($c,$v) == $w} { continue }
			if {$w == "" || [string length $w] > 300 || ![regexp {^[A-Za-z0-9_.-]+( [A-Za-z0-9_.-]+)*$} $w]} { continue }
			set ::dre_mpz_alt($c,$v) $w
			dre_mpm_senden "dre_mp_muetze $c $v $w"
			incr n
		}
	}
	return $n
}
proc dre_mp_muetze {c v args} {
	if {[lsearch -exact $::dre_mpz_werte $v] < 0 || ![llength $args]} { return }
	if {[catch {obj_valid $c} ok] || !$ok || [get_objclass $c] != "Zipfelmuetze"} { return }
	if {![catch {dre_steuerung $c} st] && int($st) == [dre_mpm_ich]} { return }   ;# eigene Muetze: eigene Werte gelten
	set w [expr {[llength $args] == 1 ? [lindex $args 0] : $args}]
	catch { obj_eval $c [list set $v $w] }
	if {$v == "m_name"} { catch { obj_eval $c {set_objname this $m_name\s[lmsg "Muetze"]} } }   ;# wie muetzen.tcl:83
}
# v11 (20.11.): Ruinen-Pruefung (Vorschlag v7) entfernt - widerlegt (V12 T4: die Steuerung bleibt beim Besitzer), lief untaetig alle 15 s.
# v12 (Test T 20.11. 12:48, W882: Gast-Zwerg wartete 100 s vor der Host-Holztuer): Tueren legen ihre Engine-Logik wie Leitern nur im
# Zeitgeber evt_timer0 an (tueren.tcl:42 -> calls/tueren.tcl:46-58: create_doorlogic + set_doorproperties). Beim anderen PC fehlte sie.
# Alle 15 s: aufgebaute Spielertuer ohne Logik (Huelle ab nacht80d: dre_logik nr 12) -> Logik nachholen; Einstellung wie beim Steuernden
# aus den Produktions-Faechern _Offen/_Verschlossen/_Automatisch (calls/tueren.tcl:33-39), sonst "openforfriends" (Standard). Den Takt
# der fremden Tuer holt die Huelle nach (nacht80d).
proc dre_mp_tuer_pruefen {} {
	if {![llength [info commands dre_logik]]} { return 0 }
	if {[info exists ::dre_mpt_zeit] && [clock seconds] - $::dre_mpt_zeit < 15} { return 0 }
	set ::dre_mpt_zeit [clock seconds]
	if {[catch {dre_logik 0 12}]} { return 0 }
	set tl [obj_query 0 -class {Holztuer Steintuer Metalltuer Kristalltuer} -limit 300 -cloaked 1]
	if {$tl == 0} { return 0 }
	set n 0
	foreach t $tl {
		if {[catch {dre_logik $t 12} lg] || $lg != 0} { continue }
		if {[catch {get_boxed $t} bx] || $bx} { continue }
		if {[catch {is_contained $t} ic] == 0 && $ic} { continue }
		if {![info exists ::dre_mpt_seit($t)]} { set ::dre_mpt_seit($t) [clock seconds]; continue }   ;# erst nach 20 s ohne Logik (der Zeitgeber kommt nach 1 s)
		if {[clock seconds] - $::dre_mpt_seit($t) < 20} { continue }
		unset ::dre_mpt_seit($t)
		set e openforfriends
		catch { if {[get_prod_slot_cnt $t _Offen] != 0} { set e open } elseif {[get_prod_slot_cnt $t _Verschlossen] != 0} { set e closed } }
		if {![catch {obj_eval $t "create_doorlogic this; set_doorproperties this $e"} f]} { incr n } else { log "DRE MP-Tuer: $t nicht ergaenzt ($f)" }
	}
	if {$n} { log "DRE MP-Tuer: $n Tuer(en) ohne Logik ergaenzt (fremd gesteuert)" }
	return $n
}
# v14 (Testkampagne 22.11., K23: Gast-Holztuer 2093 war nach dem Laden offen, obwohl verschlossen gespeichert): Die Einstellung offen/verschlossen/
# automatisch setzt nur der steuernde PC per set_doorproperties in seiner Engine-Tuer-Logik (evt_btn_on, calls/tueren.tcl:9-41). Beim anderen PC
# kommen nur die Faecher _Offen/_Verschlossen/_Automatisch an. Der Host-Spielstand trug fuer die Gast-Tuer deshalb seine eigene, alte Einstellung.
# Jetzt stellt jeder PC die Logik jeder aufgebauten Spielertuer nach ihren Faechern ein: nach jedem Laden sofort (Koop-Ladezahl geaendert oder
# Spielzeit zurueck), sonst nur, wenn sich die Faecher geaendert haben (Merker ::dre_mpt_modus). Laeuft mit dem Material-Takt (alle 3 s).
proc dre_mp_tuer_modus {} {
	if {![llength [info commands dre_logik]] || [catch {dre_logik 0 12}]} { return 0 }
	set lk [expr {[info exists ::dre_koop_ladezahl] ? $::dre_koop_ladezahl : 0}]
	set neu 0
	if {![info exists ::dre_mpt_lk] || $::dre_mpt_lk != $lk || ![info exists ::dre_mpt_t] || [gettime] < $::dre_mpt_t} { set neu 1; catch { unset ::dre_mpt_modus } }
	set ::dre_mpt_lk $lk; set ::dre_mpt_t [gettime]
	set tl [obj_query 0 -class {Holztuer Steintuer Metalltuer Kristalltuer} -limit 300 -cloaked 1]
	if {$tl == 0} { return 0 }
	set n 0; set liste {}
	foreach t $tl {
		if {[catch {dre_logik $t 12} lg] || $lg != 1} { continue }
		if {[catch {get_boxed $t} bx] || $bx} { continue }
		set e openforfriends
		if {[catch { if {[get_prod_slot_cnt $t _Offen] != 0} { set e open } elseif {[get_prod_slot_cnt $t _Verschlossen] != 0} { set e closed } }]} { continue }
		if {[info exists ::dre_mpt_modus($t)] && $::dre_mpt_modus($t) == $e} { continue }
		if {![catch {obj_eval $t "set_doorproperties this $e"}]} { set ::dre_mpt_modus($t) $e; incr n; lappend liste "$t=$e" }
	}
	if {$n} { set z ""; if {$neu} { set z " (nach dem Laden)" }; log "DRE MP-Tuer: Einstellung aus den Faechern gesetzt: $liste$z" }
	return $n
}
# v22 (Nutzertest 23.11. 17:45, W1287): Gast-Zwergin Eugenia kam nicht durch die OFFENE Host-Tuer 2480 - sie drehte an der Tuer um und lief auf
# der Stelle. Beim Gast stand die Kopie noch auf _Verschlossen (Logik-Modus 1): die Faecher von Host-Tueren kommen beim Gast nie an
# (dre_koop_prod meldet nur Gast -> Host), dre_mp_tuer_modus stellt die Logik aber nach den Faechern der Kopie ein. Die Wegfinder-Freigabe
# (dre_mp_pf, Hülle) kam an -> der Weg fuehrte durch die Tuer, die Tuer-Logik (0x60d220, Modus 1) liess sie nicht durch.
# Jetzt meldet jeder PC alle 3 s die Einstellung seiner selbst gesteuerten Spielertueren bei Aenderung, alle 30 s alle ("dre_mp_tuer nr modus");
# der andere PC setzt die Faecher seiner Kopie und die Tuer-Logik (Merker ::dre_mpt_modus wie dre_mp_tuer_modus).
proc dre_mp_tuer {nr e} {
	if {[lsearch -exact {open closed openforfriends} $e] < 0 || ![string is integer -strict $nr]} { return }
	if {[catch {obj_valid $nr} ok] || !$ok} { return }
	if {[catch {get_objclass $nr} kl] || [lsearch -exact {Holztuer Steintuer Metalltuer Kristalltuer} $kl] < 0} { return }
	set ich [dre_mpm_ich]
	if {[llength [info commands dre_steuerung]] && ![catch {dre_steuerung $nr} st] && int($st) == $ich} { return }   ;# eigene Tuer: hier entscheidet dieser PC
	array set z {_Offen 0 _Verschlossen 0 _Automatisch 0}
	switch -- $e { open { set z(_Offen) 10 } closed { set z(_Verschlossen) 10 } default { set z(_Automatisch) 10 } }
	set m 0
	foreach k {_Offen _Verschlossen _Automatisch} { if {[catch {get_prod_slot_cnt $nr $k} a] || $a != $z($k)} { if {![catch {set_prod_slot_cnt $nr $k $z($k)}]} { incr m } } }
	set lg 0; catch { set lg [dre_logik $nr 12] }
	if {$lg == 1 && (![info exists ::dre_mpt_modus($nr)] || $::dre_mpt_modus($nr) != $e || $m)} {
		if {![catch {obj_eval $nr "set_doorproperties this $e"}]} { set ::dre_mpt_modus($nr) $e; log "DRE MP-Tuer v22: Tuer $nr ($kl) auf $e gestellt (Einstellung vom steuernden PC)" }
	}
}
proc dre_mp_tuer_senden {} {
	if {![llength [info commands dre_steuerung]]} { return 0 }
	if {[info exists ::dre_mpts_zeit] && [clock seconds] - $::dre_mpts_zeit < 3 && [clock seconds] >= $::dre_mpts_zeit} { return 0 }
	set ::dre_mpts_zeit [clock seconds]
	set ich [dre_mpm_ich]; if {$ich < 0} { return 0 }
	set voll 0
	if {![info exists ::dre_mpts_voll] || [clock seconds] - $::dre_mpts_voll >= 30 || [clock seconds] < $::dre_mpts_voll} { set voll 1; set ::dre_mpts_voll [clock seconds] }
	set tl [obj_query 0 -class {Holztuer Steintuer Metalltuer Kristalltuer} -limit 300 -cloaked 1]
	if {$tl == 0} { return 0 }
	set n 0
	foreach t $tl {
		if {[catch {dre_steuerung $t} st] || int($st) != $ich} { continue }
		if {[catch {get_boxed $t} bx] || $bx} { continue }
		set e openforfriends
		if {[catch { if {[get_prod_slot_cnt $t _Offen] != 0} { set e open } elseif {[get_prod_slot_cnt $t _Verschlossen] != 0} { set e closed } }]} { continue }
		if {!$voll && [info exists ::dre_mpts_alt($t)] && $::dre_mpts_alt($t) == $e} { continue }
		set ::dre_mpts_alt($t) $e
		dre_mpm_senden "dre_mp_tuer $t $e"; incr n
		if {$n >= 40} { break }
	}
	return $n
}
# v16 (Testkampagne 23.11., K30): Nach dem Reload lagen beim Gast alle Kisten seines Lagers 1293 am Boden (y 54.50, z 7.9) statt im Fach
# (y 54.10, z 6.0); je zwei im selben Fach auf genau derselben Lage -> gesetzt von der Lager-Methode init (lager.tcl "alle Items wieder
# einsortieren", eine Lage je Fach relativ zur Lager-Lage), offenbar als das Lager selbst noch nicht auf seiner endgueltigen Lage stand
# (Vermutung: Aufbau nach dem Umsetzen; die Host-Kopie lag richtig). Alle 30 s: liegt in einem SELBST gesteuerten, aufgebauten Lager ein
# eingelagerter Gegenstand mehr als 0,2 neben seiner Fach-Hoehe/-Tiefe (wie store_item: Kiepen/Ringe -0,4/-0,2, Schatzbuch +0,6/-0,2),
# ruft dieser PC init des Lagers erneut auf (Original-Routine, sortiert nach der jetzigen Lager-Lage ein). Hoechstens einmal je Lager je 5 min.
set ::dre_mpll_rumpf {
	set dre_lp [get_pos this]; set dre_w 0; set dre_k 0
	foreach dre_slot $slotlist {
		if {$dre_slot != 0} {
			foreach dre_i $dre_slot {
				if {[catch {get_instore $dre_i} dre_is] || !$dre_is} { continue }   ;# v17 (K30b): falsche Eintraege raeumt dre_mp_lager_falsch
				if {[catch {get_pos $dre_i} dre_p]} { continue }
				set dre_kl [get_objclass $dre_i]; set dre_ey [lindex $sloty [expr {$dre_k / 6}]]; set dre_ez 0
				if {[lsearch {Holzkiepe_ Grosse_Holzkiepe_ Schubkarren_ Taucherglocke Ring_Der_Erde Ring_Der_Luft Ring_Der_Magie Ring_Des_Feuers Ring_Des_Lebens Ring_Des_Wassers Ring_Des_Wissens} $dre_kl] > -1} {
					set dre_ey [expr {$dre_ey - 0.4}]; set dre_ez -0.2
				} elseif {$dre_kl == "Schatzbuch"} { set dre_ey [expr {$dre_ey + 0.6}]; set dre_ez -0.2 }
				set dre_dy [expr {[lindex $dre_p 1] - [lindex $dre_lp 1] - $dre_ey}]; set dre_dz [expr {[lindex $dre_p 2] - [lindex $dre_lp 2] - $dre_ez}]
				set dre_dx [expr {[lindex $dre_p 0] - [lindex $dre_lp 0] - [lindex $slotx [expr {$dre_k % 6}]]}]
				if {abs($dre_dy) > 0.2 || abs($dre_dz) > 0.2 || abs($dre_dx) > 0.4} { incr dre_w }
			}
		}
		incr dre_k
	}
	foreach dre_v {dre_lp dre_k dre_slot dre_i dre_p dre_kl dre_ey dre_ez dre_dy dre_dz dre_dx dre_is} {catch {unset $dre_v}}; catch {unset dre_v}
	lindex [list $dre_w [unset dre_w]] 0
}
# v23 (Nutzertest 23.11. abends): Gegenstaende, die der Gast in SEIN Lager einlagert, lagen beim Host auf dem Boden vor dem Regal, je Spalte
# uebereinander (y 54,50 / z 7,9, x = Regalspalte); beim Gast richtig im Fach. Der Sammler 0x5b4e90 schickt die Lage (ObjU Typ 4) nur, solange
# Objekt+0x278 (Behaelter) = -1 ist (Huelle nacht66). Beim Einlagern legt der Zwerg den Gegenstand vor der Spalte ab (Lage geht raus), dann
# inv_add ins Lager + set_pos ins Fach (store_item, lager.tcl) - diese Lage geht nie raus. Jetzt legt jeder PC bei Lagern, die er NICHT steuert,
# eingelagerte Gegenstaende (instore) seiner Kopie selbst an die Fach-Lage (wie init, ohne Zufall), wenn sie daneben liegen. Nur Anzeige; beim
# Herausnehmen (Behaelter -1) kommt die echte Lage wieder per Netz.
set ::dre_mpls_rumpf {
	set dre_lp [get_pos this]; set dre_w 0; set dre_k 0
	foreach dre_slot $slotlist {
		if {$dre_slot != 0} {
			foreach dre_i $dre_slot {
				if {[catch {get_instore $dre_i} dre_is] || !$dre_is} { continue }
				if {[catch {get_pos $dre_i} dre_p]} { continue }
				if {[lindex $dre_p 1] < -50} { continue }   ;# v24 (K40): Pack-Ablage (prepare_packtobox) - Lager wird abgebaut, nicht zurueckholen
				set dre_kl [get_objclass $dre_i]; set dre_ey [lindex $sloty [expr {$dre_k / 6}]]; set dre_ez 0
				if {[lsearch {Holzkiepe_ Grosse_Holzkiepe_ Schubkarren_ Taucherglocke Ring_Der_Erde Ring_Der_Luft Ring_Der_Magie Ring_Des_Feuers Ring_Des_Lebens Ring_Des_Wassers Ring_Des_Wissens} $dre_kl] > -1} {
					set dre_ey [expr {$dre_ey - 0.4}]; set dre_ez -0.2
				} elseif {$dre_kl == "Schatzbuch"} { set dre_ey [expr {$dre_ey + 0.6}]; set dre_ez -0.2 }
				set dre_sx [lindex $slotx [expr {$dre_k % 6}]]
				set dre_dy [expr {[lindex $dre_p 1] - [lindex $dre_lp 1] - $dre_ey}]; set dre_dz [expr {[lindex $dre_p 2] - [lindex $dre_lp 2] - $dre_ez}]
				set dre_dx [expr {[lindex $dre_p 0] - [lindex $dre_lp 0] - $dre_sx}]
				if {abs($dre_dy) <= 0.2 && abs($dre_dz) <= 0.2 && abs($dre_dx) <= 0.4} { continue }
				catch { set_pos $dre_i [vector_add $dre_lp "$dre_sx $dre_ey $dre_ez"]; incr dre_w }
			}
		}
		incr dre_k
	}
	foreach dre_v {dre_lp dre_k dre_slot dre_i dre_p dre_kl dre_ey dre_ez dre_dy dre_dz dre_dx dre_is dre_sx} {catch {unset $dre_v}}; catch {unset dre_v}
	lindex [list $dre_w [unset dre_w]] 0
}
proc dre_mp_lager_fremd_setzen {} {
	if {![llength [info commands dre_steuerung]]} { return 0 }
	if {[info exists ::dre_mpls_zeit] && [clock seconds] - $::dre_mpls_zeit < 10 && [clock seconds] >= $::dre_mpls_zeit} { return 0 }
	set ::dre_mpls_zeit [clock seconds]
	set ich [dre_mpm_ich]; if {$ich < 0} { return 0 }
	set ll [obj_query 0 -class Lager -limit 100 -cloaked 1]
	if {$ll == 0} { return 0 }
	set n 0
	foreach l $ll {
		if {[catch {dre_steuerung $l} st] || int($st) == $ich} { continue }   ;# nur Lager des anderen PCs
		if {[dre_mp_lager_im_abbau $l]} { continue }   ;# v24 (K40)
		if {![catch {get_boxed $l} b] && $b} { continue }
		if {![catch {is_contained $l} ic] && $ic} { continue }
		if {[catch {obj_eval $l $::dre_mpls_rumpf} w] || ![string is integer -strict $w] || $w == 0} { continue }
		incr n
		if {![info exists ::dre_mpls_n]} { set ::dre_mpls_n 0 }
		incr ::dre_mpls_n $w
	}
	return $n
}
proc dre_mp_lager_lage {} {
	if {![llength [info commands dre_steuerung]]} { return 0 }
	if {[info exists ::dre_mpll_zeit] && [clock seconds] - $::dre_mpll_zeit < 30 && [clock seconds] >= $::dre_mpll_zeit} { return 0 }
	set ::dre_mpll_zeit [clock seconds]
	set ich [dre_mpm_ich]; if {$ich < 0} { return 0 }
	set ll [obj_query 0 -class Lager -limit 100 -cloaked 1]
	if {$ll == 0} { return 0 }
	set n 0
	foreach l $ll {
		if {[catch {dre_steuerung $l} st] || int($st) != $ich} { continue }
		if {[dre_mp_lager_im_abbau $l]} { continue }   ;# v24 (K40)
		if {![catch {get_boxed $l} b] && $b} { continue }
		if {![catch {is_contained $l} ic] && $ic} { continue }
		if {[info exists ::dre_mpll_t($l)] && [clock seconds] - $::dre_mpll_t($l) < 300 && [clock seconds] >= $::dre_mpll_t($l)} { continue }
		if {[catch {obj_eval $l $::dre_mpll_rumpf} w] || ![string is integer -strict $w] || $w == 0} { continue }
		set ::dre_mpll_t($l) [clock seconds]
		if {[catch {call_method $l init} e]} { log "DRE MP-Lager v16: $l init fehlgeschlagen ($e)"; continue }
		incr n; log "DRE MP-Lager v16 (K30): $w Gegenstaende in Lager $l lagen neben ihrem Fach - init neu einsortiert"
	}
	return $n
}
# v17 (Testkampagne 23.11., K30b; Nutzer: "wir muessen aufpassen dass unser fix nichts falsches ins lager legt"): Stein 3061 (Besitzer -1, lag seit
# vor 23:55 am Hoehlenboden 318,5/54,49/5,32) stand nach dem Laden im Inventar und in der Fachliste von Gast-Lager 1293, OHNE Merkmal instore
# (+0x3d0 Bit 0x04000000, tcl_set_instore 0x67eba0; alle echt eingelagerten Kisten haben es). Ursache: Einmal-Zeitgeber evt_takeitems (lager.tcl
# obj_init +5 s, nimmt alles Material im Umkreis 1) - bei Gast-Lagern im Host-Spielstand offen, feuerte nach jedem gemeinsamen Laden beim Gast;
# store_item auf einem vom Host gesteuerten Stein wirkt nur halb (Inventar ja, Lage/Merkmal nein). Abhilfe Zeitgeber: lager.tcl (mod.json).
# Aufraeumen: Alle 30 s je Lager - Eintraege ohne instore, die zwei Pruefungen (mind. 25 s) lang so bleiben, aus der Fachliste nehmen (jeder PC,
# seine Kopie); der STEUERNDE PC nimmt sie ausserdem wie retrieve_item aus dem Inventar (instore 0, physic 1, Lage bleibt) -> der Gegenstand ist
# wieder frei (die Host-Kopie folgt ueber dre_koop_invg). Doppelte Fach-Eintraege eines eingelagerten Gegenstands: nur das Fach behalten,
# dessen Typ (slottypes) zur Klasse passt, sonst das erste. Nichts wird eingeraeumt, kein Zwerg bekommt einen Auftrag.
set ::dre_mplf_rumpf {
	set dre_neu {}; set dre_k 0; set dre_w 0
	foreach dre_slot $slotlist {
		if {$dre_slot != 0} {
			set dre_rest {}
			foreach dre_i $dre_slot {
				if {[lsearch -exact $dre_weg $dre_i] >= 0} { incr dre_w; continue }
				if {[info exists dre_halte($dre_i)] && $dre_halte($dre_i) != $dre_k} { incr dre_w; continue }
				lappend dre_rest $dre_i
			}
			if {![llength $dre_rest]} { set dre_rest 0; set slottypes [lreplace $slottypes $dre_k $dre_k 0] }
			set dre_slot $dre_rest
		}
		lappend dre_neu $dre_slot; incr dre_k
	}
	set slotlist $dre_neu
	foreach dre_v {dre_weg dre_halte dre_neu dre_slot dre_rest dre_i dre_k} {catch {unset $dre_v}}; catch {unset dre_v}
	lindex [list $dre_w [unset dre_w]] 0
}
# v19 (Review 23.11. W2): Ein RICHTIG eingelagerter Gegenstand kann ohne instore sein, wenn ihn der andere PC steuert (store_item wirkt dann
# nur halb, instore kommt per Netz vom Steuernden) - er liegt aber an seiner Fach-Lage (store_item setzt sie lokal, Getragenes bekommt kein
# Lage-Update). Der K30b-Stein lag am Hoehlenboden. Darum nur austragen, wenn instore fehlt UND die Lage nicht zu einem Fach passt
# (wie store_item: Kiepen/Ringe -0,4/-0,2, Schatzbuch +0,6/-0,2; Toleranz x 0,4, y/z 0,2). Ohne Fach-Eintrag: irgendein Fach.
proc dre_mplf_im_fach {i sl lp sxy} {
	if {[llength $lp] != 3 || [llength $sxy] != 2 || [catch {get_pos $i} p] || [catch {get_objclass $i} kl]} { return 1 }   ;# im Zweifel nicht austragen
	foreach {sx sy} $sxy break
	set ey 0; set ez 0
	if {[lsearch {Holzkiepe_ Grosse_Holzkiepe_ Schubkarren_ Taucherglocke Ring_Der_Erde Ring_Der_Luft Ring_Der_Magie Ring_Des_Feuers Ring_Des_Lebens Ring_Des_Wassers Ring_Des_Wissens} $kl] > -1} {
		set ey -0.4; set ez -0.2
	} elseif {$kl == "Schatzbuch"} { set ey 0.6; set ez -0.2 }
	set ks {}; set k 0
	foreach s $sl { if {$s != 0 && [lsearch -exact $s $i] >= 0} { lappend ks $k }; incr k }
	if {![llength $ks]} { for {set k 0} {$k < 24} {incr k} { lappend ks $k } }
	foreach k $ks {
		set dx [expr {[lindex $p 0] - [lindex $lp 0] - [lindex $sx [expr {$k % 6}]]}]
		set dy [expr {[lindex $p 1] - [lindex $lp 1] - [lindex $sy [expr {$k / 6}]] - $ey}]
		set dz [expr {[lindex $p 2] - [lindex $lp 2] - $ez}]
		if {abs($dx) <= 0.4 && abs($dy) <= 0.2 && abs($dz) <= 0.2} { return 1 }
	}
	return 0
}
proc dre_mp_lager_falsch {} {
	if {![llength [info commands dre_steuerung]]} { return 0 }
	if {[info exists ::dre_mplf_zeit] && [clock seconds] - $::dre_mplf_zeit < 30 && [clock seconds] >= $::dre_mplf_zeit} { return 0 }
	set jetzt [clock seconds]; set ::dre_mplf_zeit $jetzt
	set ich [dre_mpm_ich]; if {$ich < 0} { return 0 }
	;# v19 (Review G4): Merker nach einem Laden verwerfen (Spielzeit rueckwaerts oder grosser Sprung) - sonst zaehlt ein Merker von vorher als erste Pruefung
	set gt 0; catch { set gt [gettime] }
	if {[info exists ::dre_mplf_gt] && ($gt < $::dre_mplf_gt || $gt - $::dre_mplf_gt > 600)} { catch {unset ::dre_mplf_k} }
	set ::dre_mplf_gt $gt
	catch {unset neu_k}   ;# v19: nur Merker der aktuellen Kandidaten behalten (kein Wachstum)
	set ll [obj_query 0 -class Lager -limit 100 -cloaked 1]
	if {$ll == 0} { return 0 }
	set n 0
	foreach l $ll {
		if {[dre_mp_lager_im_abbau $l]} { continue }   ;# v25 (Review K4): Lager im Abbau/Aufbau nicht anfassen
		if {![catch {get_boxed $l} bx] && $bx} { continue }   ;# v19 (Review G3): verpackte/getragene Lager nicht anfassen
		if {![catch {is_contained $l} ic] && $ic} { continue }
		if {[catch {obj_eval $l {list $slotlist $slottypes}} r] || [llength $r] != 2} { continue }
		set lp {}; catch { set lp [get_pos $l] }
		set sxy {}; catch { set sxy [obj_eval $l {list $slotx $sloty}] }
		foreach {sl st} $r break
		set eigen [expr {![catch {dre_steuerung $l} s] && int($s) == $ich}]
		set il {}; catch { set il [inv_list $l] }; if {$il == 0} { set il {} }
		set kand {}; set gez {}
		foreach i [join $sl] { if {$i != 0} { lappend gez $i; if {[lsearch -exact $kand $i] < 0} { lappend kand $i } } }
		if {$eigen} { foreach i $il { if {[lsearch -exact $kand $i] < 0} { lappend kand $i } } }
		set weg {}
		foreach i $kand {
			if {[catch {get_instore $i} is]} { continue }   ;# ungueltig: validate_store_content bzw. v9
			if {$is} { continue }
			if {[dre_mplf_im_fach $i $sl $lp $sxy]} { continue }   ;# v19 (W2): liegt im Fach -> eingelagert, nur instore fehlt
			if {![info exists ::dre_mplf_k($l,$i)] || $jetzt < $::dre_mplf_k($l,$i)} { set neu_k($l,$i) $jetzt; continue }
			if {$jetzt - $::dre_mplf_k($l,$i) < 25} { set neu_k($l,$i) $::dre_mplf_k($l,$i); continue }
			lappend weg $i
		}
		catch {unset zahl}; set halte {}
		foreach i $gez { if {[info exists zahl($i)]} { incr zahl($i) } else { set zahl($i) 1 } }
		foreach i [array names zahl] {
			if {$zahl($i) < 2 || [lsearch -exact $weg $i] >= 0 || [catch {get_objclass $i} kl]} { continue }
			if {[catch {get_instore $i} is] || !$is} { continue }   ;# nicht eingelagert: kommt ueber weg
			set gut -1; set erst -1; set k 0
			foreach s $sl { if {$s != 0 && [lsearch -exact $s $i] >= 0} { if {$erst < 0} { set erst $k }; if {$gut < 0 && [lindex $st $k] == $kl} { set gut $k } }; incr k }
			if {$gut < 0} { set gut $erst }
			lappend halte $i $gut
		}
		set w 0
		if {[llength $weg] || [llength $halte]} {
			if {[catch {obj_eval $l "catch {unset dre_halte}\nset dre_weg [list $weg]\narray set dre_halte [list $halte]\n$::dre_mplf_rumpf"} w]} { log "DRE MP-Lager v20: $l Fachliste nicht bereinigt ($w)"; continue }
		}
		set raus {}
		if {$eigen} {
			foreach i $weg {
				if {[lsearch -exact $il $i] < 0} { continue }
				set p {}; catch { set p [get_pos $i] }; set v 1; catch { set v [get_visibility $i] }
				catch { set_instore $i 0 }; catch { set_physic $i 1 }
				;# v20 (Review 23.11. F2): Lag der Gegenstand noch auf der Pack-Ablage eines umgezogenen Lagers (prepare_packtobox: unsichtbar bei -100) -
				;# nicht dort freigeben (waere verloren), sondern sichtbar vor das Lager legen
				set dre_vor 0; if {$p == {} || [lindex $p 1] < -50 || !$v} { set dre_vor 1; catch { set p [vector_add [get_pos $l] {0 0 1.5}] }; set v 1 }
				if {![catch {inv_rem $l $i}]} { if {$p != {}} { catch { set_pos $i $p } }; catch { set_visibility $i $v }; lappend raus $i; if {$dre_vor} { log "DRE MP-Lager v20: $i lag auf der Pack-Ablage, vor Lager $l gelegt" } }
			}
		}
		if {$w || [llength $raus]} {
			incr n
			set txt {}; foreach i $weg { set k ?; catch { set k [get_objclass $i] }; lappend txt "$i/$k" }
			log "DRE MP-Lager v17 (K30b): Lager $l - $w falsche/doppelte Fach-Eintraege entfernt, ohne Merkmal instore: {$txt}, aus dem Inventar freigegeben: {$raus} (steuernd $eigen)"
			lappend ::dre_mplf_log "[clock format $jetzt -format %H:%M:%S] $l w=$w weg={$txt} halte={$halte} raus={$raus} eigen=$eigen"
			if {[llength $::dre_mplf_log] > 40} { set ::dre_mplf_log [lrange $::dre_mplf_log 10 end] }
		}
	}
	catch {unset ::dre_mplf_k}
	if {[array exists neu_k]} { array set ::dre_mplf_k [array get neu_k] }
	return $n
}
if {![info exists ::dre_mplf_log]} { set ::dre_mplf_log {} }
# v21 (Nutzertest 23.11. abends, Gast-Lager 1293: 5 Faecher mit je 2 Kisten, gemischt Grenzstein+Brauerei, Laufrad+Grenzstein ...; nach jedem
# Laden legte init je zwei Kisten auf dieselbe Stelle): Fachlisten, die gegen die Lager-Regeln verstossen (lager.tcl is_slot_full: eine Kiste fuellt
# ein Fach allein; find_slot_for_storing: nur gleiche Klasse; slot_size), werden auf JEDEM PC nach derselben festen Regel geheilt - so bekommen
# Steuernder und Kopie dieselbe Liste: je Fach bleibt der erste Eintrag (bei gleicher Klasse ohne Kiste auch weitere bis slot_size), die
# ueberzaehligen kommen der Reihe nach ins erste passende Fach (gleiche Klasse ohne Kiste, sonst erstes leeres), ohne Platz zurueck ins alte Fach.
# Der STEUERNDE PC ruft danach init auf (Original-Routine legt alles an die Fach-Lagen), die Kopie bekommt die Lagen per Netz.
set ::dre_mplh_rumpf {
	set dre_w 0; set dre_raus {}; set dre_k 0; set dre_neu {}
	foreach dre_slot $slotlist {
		if {$dre_slot != 0 && [llength $dre_slot] > 1} {
			set dre_f [lindex $dre_slot 0]; set dre_fb 0; catch { set dre_fb [get_boxed $dre_f] }; set dre_fk {}; catch { set dre_fk [get_objclass $dre_f] }
			set dre_rest [list $dre_f]
			foreach dre_i [lrange $dre_slot 1 end] {
				set dre_ib 0; catch { set dre_ib [get_boxed $dre_i] }; set dre_ik ?; catch { set dre_ik [get_objclass $dre_i] }
				if {$dre_fb || $dre_ib || $dre_ik != $dre_fk || [llength $dre_rest] >= $slot_size} { lappend dre_raus $dre_i $dre_k; incr dre_w } else { lappend dre_rest $dre_i }
			}
			set dre_slot $dre_rest
			if {$dre_fk != {}} { set slottypes [lreplace $slottypes $dre_k $dre_k $dre_fk] }
		}
		lappend dre_neu $dre_slot; incr dre_k
	}
	set slotlist $dre_neu
	foreach {dre_i dre_alt} $dre_raus {
		set dre_ib 0; catch { set dre_ib [get_boxed $dre_i] }; set dre_ik ?; catch { set dre_ik [get_objclass $dre_i] }
		set dre_b -1
		if {!$dre_ib} {
			for {set dre_k 0} {$dre_k < $max_slots} {incr dre_k} {
				set dre_s [lindex $slotlist $dre_k]; if {$dre_s == 0} { continue }
				set dre_fb 0; catch { set dre_fb [get_boxed [lindex $dre_s 0]] }; set dre_fk {}; catch { set dre_fk [get_objclass [lindex $dre_s 0]] }
				if {!$dre_fb && $dre_fk == $dre_ik && [llength $dre_s] < $slot_size} { set dre_b $dre_k; break }
			}
		}
		if {$dre_b < 0} { for {set dre_k 0} {$dre_k < $max_slots} {incr dre_k} { if {[lindex $slotlist $dre_k] == 0} { set dre_b $dre_k; break } } }
		if {$dre_b < 0} { set dre_b $dre_alt; incr dre_w -1 }   ;# kein Platz: wie vorher
		set dre_s [lindex $slotlist $dre_b]
		if {$dre_s == 0} { set dre_s [list $dre_i]; set slottypes [lreplace $slottypes $dre_b $dre_b $dre_ik] } else { lappend dre_s $dre_i }
		set slotlist [lreplace $slotlist $dre_b $dre_b $dre_s]
	}
	foreach dre_v {dre_raus dre_k dre_neu dre_slot dre_f dre_fb dre_fk dre_rest dre_i dre_ib dre_ik dre_alt dre_b dre_s} {catch {unset $dre_v}}; catch {unset dre_v}
	lindex [list $dre_w [unset dre_w]] 0
}
proc dre_mp_lager_heilen {} {
	if {[info exists ::dre_mplh_zeit] && [clock seconds] - $::dre_mplh_zeit < 30 && [clock seconds] >= $::dre_mplh_zeit} { return 0 }
	set ::dre_mplh_zeit [clock seconds]
	set ich [dre_mpm_ich]
	set ll [obj_query 0 -class Lager -limit 100 -cloaked 1]
	if {$ll == 0} { return 0 }
	set n 0
	foreach l $ll {
		if {[dre_mp_lager_im_abbau $l]} { continue }   ;# v24 (K40)
		if {![catch {get_boxed $l} bx] && $bx} { continue }
		if {![catch {is_contained $l} ic] && $ic} { continue }
		if {[catch {obj_eval $l {list $slotlist $slot_size}} r] || [llength $r] != 2} { continue }
		foreach {sl sz} $r break
		;# Vorpruefung ohne Aenderung: gibt es ein Fach mit mehr als einem Eintrag, das gegen die Regeln verstoesst?
		set schlecht 0
		foreach s $sl {
			if {$s == 0 || [llength $s] < 2} { continue }
			set f [lindex $s 0]; set fb 0; catch { set fb [get_boxed $f] }; set fk {}; catch { set fk [get_objclass $f] }
			if {$fb || [llength $s] > $sz} { set schlecht 1; break }
			foreach i [lrange $s 1 end] { set ib 0; catch { set ib [get_boxed $i] }; set ik ?; catch { set ik [get_objclass $i] }; if {$ib || $ik != $fk} { set schlecht 1; break } }
			if {$schlecht} { break }
		}
		if {!$schlecht} { continue }
		if {[catch {obj_eval $l $::dre_mplh_rumpf} w]} { log "DRE MP-Lager v21: $l Fachliste nicht geheilt ($w)"; continue }
		if {![string is integer -strict $w] || $w <= 0} { continue }
		set eigen 0
		if {![llength [info commands dre_steuerung]]} { set eigen 1 } elseif {![catch {dre_steuerung $l} st] && $ich >= 0 && int($st) == $ich} { set eigen 1 }
		set txt ""
		if {$eigen} { if {[catch {call_method $l init} e]} { set txt " - init fehlgeschlagen ($e)" } else { set txt " - neu einsortiert (init)" } }
		incr n; log "DRE MP-Lager v21: Lager $l - $w Gegenstaende aus ueberfuellten/gemischten Faechern umverteilt (steuernd $eigen)$txt"
		lappend ::dre_mplh_log "[clock format [clock seconds] -format %H:%M:%S] $l w=$w eigen=$eigen"
		if {[llength $::dre_mplh_log] > 40} { set ::dre_mplh_log [lrange $::dre_mplh_log 10 end] }
	}
	return $n
}
if {![info exists ::dre_mplh_log]} { set ::dre_mplh_log {} }
# v24 (Nutzertest 23.11. 22:14, Koop V106): Nach dem Abbau von Host-Lager 2909 schwebten die 13 Gegenstaende daraus auf BEIDEN PCs sichtbar an
# ihren alten Faechern. Das Original (lager.tcl prepare_packtobox, beim ersten Abbauschritt) legt sie unsichtbar nach -100/-100/-100 und behaelt
# sie im Inventar; beim Wiederaufbau holt init (unpackfrombox) die eingelagerten (instore) Gegenstaende zurueck in die Faecher. Beim Host (der das
# Lager steuert) blieb das Ausblenden aus - Ursache offen; der Gast zeigte nur den Host-Stand (W1309: das Ausblenden von Hand beim Host kam samt
# Lage und Sichtbarkeit beim Gast an). Jetzt: jeder PC blendet den Inhalt eingepackter Lager (get_boxed) bei sich aus, genau wie prepare_packtobox.
# Nur Anzeige, das Inventar bleibt.
proc dre_mp_lager_paket_verbergen {} {
	if {[info exists ::dre_mplp_zeit] && [clock seconds] - $::dre_mplp_zeit < 10 && [clock seconds] >= $::dre_mplp_zeit} { return 0 }
	set ::dre_mplp_zeit [clock seconds]
	set ll [obj_query 0 -class Lager -limit 100 -cloaked 1]
	if {$ll == 0 || $ll == ""} { return 0 }
	set n 0
	foreach l $ll {
		if {[catch {get_boxed $l} b] || !$b} { continue }
		set il {}; catch { set il [inv_list $l] }; if {$il == 0} { set il {} }
		foreach i $il {
			if {[catch {get_visibility $i} v] || !$v} { continue }
			;# v26 (Entwurf K67 05.12.): nur, was wirklich eingelagert ist und DIESER PC steuert. Die eigene inv_list kann veraltet
			;# sein (Kreuz-Zustand K67: beim Gast 7621 in 4504, beim Host umgekehrt) - dann lag ein sichtbares, fremd gesteuertes
			;# Objekt alle 10 s wieder bei -100. Fremd Gesteuertes versteckt dessen Steuernder (prepare_packtobox, kommt per Netz an).
			if {[catch {is_contained $i} ct] || !$ct} { continue }
			if {[llength [info commands dre_steuerung]] && ([catch {dre_steuerung $i} st] || int($st) != [dre_mpm_ich])} { continue }
			catch { set_pos $i {-100 -100 -100} }; catch { set_visibility $i 0 }; incr n
		}
	}
	if {$n} { log "DRE MP-Lager v24: $n Gegenstaende eingepackter Lager ausgeblendet (wie prepare_packtobox)" }
	return $n
}
proc dre_mp_mat_takt {} {
	catch { dre_mp_muetze_pruefen }   ;# Vorschlag v7 Zipfelmuetze
	catch { dre_mp_leiter_pruefen }   ;# Plan 5 Leitern
	catch { dre_mp_tuer_pruefen }   ;# v12 Tueren
	catch { dre_mp_tuer_modus }   ;# v14 Tuer-Einstellung (K23)
	catch { dre_mp_tuer_senden }   ;# v22 Tuer-Einstellung an den anderen PC
	catch { dre_mp_aufzug_pruefen }   ;# Vorschlag v7 Aufzuege
	if {[catch { dre_mp_lager_falsch } dre_e] && ![info exists ::dre_mplf_fehler]} { set ::dre_mplf_fehler $dre_e; log "DRE MP-Lager v19: dre_mp_lager_falsch Fehler ($dre_e)" }   ;# v17 K30b, v19 Fehler einmal melden
	if {[catch { dre_mp_lager_heilen } dre_e] && ![info exists ::dre_mplh_fehler]} { set ::dre_mplh_fehler $dre_e; log "DRE MP-Lager v21: dre_mp_lager_heilen Fehler ($dre_e)" }   ;# v21 Faecher nach Lager-Regeln
	catch { dre_mp_lager_pruefen }   ;# Plan 5 Fall 3
	catch { dre_mp_lager_lage }   ;# v16 Lager-Lagen (K30)
	catch { dre_mp_lager_fremd_setzen }   ;# v23 Lagen in fremden Lagern (Anzeige)
	catch { dre_mp_lager_paket_verbergen }   ;# v24 Inhalt abgebauter (eingepackter) Lager unsichtbar (Nutzertest 23.11. 22:14)
	if {![llength [info commands dre_sicht]] || ![llength [info commands dre_steuerung]]} { return }
	if {[info exists ::dre_mpm_zeit] && [gettime] - $::dre_mpm_zeit < 10 && [gettime] >= $::dre_mpm_zeit} { return }
	set ::dre_mpm_zeit [gettime]
	set ich [dre_mpm_ich]; if {$ich < 0} { return }
	catch { unset ::dre_mpm_pc_cache }
	for {set s 0} {$s < 8} {incr s} { set ::dre_mpm_pc_cache($s) -1; catch { set ::dre_mpm_pc_cache($s) [expr {int([dre_spieler_pc $s])}] } }
	set geb [dre_mpm_gebaeude]
	if {![llength $geb]} { set ::dre_mpm_alt {}; return }
	;# Gibt es Gebaeude eines anderen PCs? Sonst ist nichts zu tun.
	set fremd 0; foreach e $geb { if {[lindex $e 5] != $ich} { set fremd 1; break } }
	if {!$fremd} { set ::dre_mpm_alt {}; return }
	;# Kandidaten: Gegenstaende im Rechteck irgendeines Gebaeudes; je Gegenstand das naechste Gebaeude je PC
	set gesehen {}; array set best {}
	foreach e $geb {
		foreach {g gx gy xr yr pc} $e break
		set rr [expr {$xr > $yr ? $xr : $yr}]
		set il [obj_query $g -class $::dre_mpm_klassen -range [expr {$rr * 1.5}] -flagneg {contained locked} -limit 200]
		if {$il == 0} { continue }
		foreach i $il {
			if {[catch {get_pos $i} ip]} { continue }
			set dx [expr {abs([lindex $ip 0] - $gx)}]; set dy [expr {abs([lindex $ip 1] - $gy)}]
			if {$dx > $xr || $dy > $yr} { continue }
			set d [expr {sqrt($dx * $dx + $dy * $dy)}]
			if {![info exists best($i,$pc)] || $d < $best($i,$pc)} { set best($i,$pc) $d }
			set kand($i) 1
		}
	}
	set n 0; set bsp {}
	foreach i [array names kand] {
		if {[catch {dre_steuerung $i} st]} { continue }
		set st [expr {int($st)}]
		if {$st != $ich && [dre_mpm_pc $st] != $ich} { continue }   ;# nur, was dieser PC steuert (selbst oder ueber eine KI)
		if {[catch {get_lock $i} lk] == 0 && $lk != 0} { continue }
		set k [get_objclass $i]
		;# naechster und zweitnaechster PC
		set p1 -1; set d1 1e9; set d2 1e9
		foreach key [array names best "$i,*"] {
			set pc [lindex [split $key ,] 1]; set d $best($key)
			if {$d < $d1} { set d2 $d1; set d1 $d; set p1 $pc } elseif {$d < $d2} { set d2 $d }
		}
		if {$p1 < 0 || $p1 == $ich} { continue }
		if {$d2 - $d1 < 1.0} { continue }   ;# etwa gleich weit: bleibt, wo er ist
		lappend gesehen "$i:$k"
		if {![info exists ::dre_mpm_alt] || [lsearch -exact $::dre_mpm_alt "$i:$k"] < 0} { continue }   ;# erst beim naechsten Durchlauf (>= 10 s)
		set ip [get_pos $i]
		if {[catch {del $i}]} { continue }
		dre_mpm_senden "dre_mp_mat_neu $p1 $k [format %.3f [lindex $ip 0]] [format %.3f [lindex $ip 1]] [format %.3f [lindex $ip 2]]"
		incr n; if {[llength $bsp] < 6} { lappend bsp "$k $i->$p1" }
	}
	set ::dre_mpm_alt $gesehen
	if {$n} { log "DRE MP-Material: $n Gegenstaende abgegeben (Sichtweite fremder Gebaeude): $bsp" }
	set ::dre_mpm_letzt [list [gettime] $n [llength $geb] [array size kand]]
	return $n
}
proc dre_mpm_senden {zeile} { catch { set f [open diggles_re_netz_aus.txt a]; puts $f $zeile; close $f } }
# Empfaenger: legt den Gegenstand selbst an (nur Klassen der Positivliste, nur fuer den eigenen PC)
proc dre_mp_mat_neu {pc klasse x y z} {
	if {$pc != [dre_mpm_ich]} { return }
	if {[lsearch -exact $::dre_mpm_klassen $klasse] < 0} { return }
	foreach w [list $x $y $z] { if {![string is double -strict $w]} { return } }
	catch { sel /obj }
	if {[catch {new $klasse} o] || $o == "" || $o == 0} { log "DRE MP-Material: $klasse nicht angelegt ($o)"; return }
	catch { set_pos $o [list $x $y $z] }
	set ::dre_mpm_neu_letzt [list $klasse $o $x $y]
	if {![info exists ::dre_mpm_neu_n]} { set ::dre_mpm_neu_n 0 }
	incr ::dre_mpm_neu_n
}
# Plan 6 (Huelle ab nacht79s): Wegfindungs-Sperre (set_pf_influence) eines Objekts, das ein anderer PC steuert (Tuer/Tor/Bruecke
# geoeffnet, geschlossen, repariert ...). Die Methoden laufen nur beim steuernden PC - ohne diese Zeile planten die Zwerge hier mit
# der alten Sperre. Werte = gespeicherte Felder +0x254..+0x268 (dre_pf).
proc dre_mp_pf {nr a b c d e f} {
	foreach w [list $nr $a $b $c $d $e $f] { if {![string is integer -strict $w]} { return } }
	if {[catch {obj_valid $nr} ok] || !$ok} { return }
	if {[catch {set_pf_influence $nr $a $b $c $d $e $f} err]} { log "DRE MP-PF: $nr nicht gesetzt ($err)"; return }
	if {![info exists ::dre_mp_pf_n]} { set ::dre_mp_pf_n 0 }
	incr ::dre_mp_pf_n; set ::dre_mp_pf_letzt [list $nr $a $b $c $d $e $f]
}
set ::dre_mp_material 1
