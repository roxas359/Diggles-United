;# DreKampfpuppe 1 (Diggles-RE, eigener Code, 14.12.2026): Hilfsprozeduren, bei Bedarf mit "call scripts/misc/dre_kampfpuppe.tcl"
;# in den jeweiligen Interpreter geladen (Zwerg: Training, Schatztonne/-kiste: Inhalt, GameObserver: Start-Kisten).
;# Einstellungen (Modmanager): Schmiede $print:BAUBAR, Tempo $print:TEMPO %, Rueckschlag $print:SCHADEN %, Start $print:START, Tonnen $print:FASS ($print:FASS_CHANCE %).

;# ---- Training (Zwerg-Interpreter, aus prod_dre_puppe) ----------------------------------------------------------------------
;# Eine Trainingsrunde = 6 Animationen wie prod_Dojo_anfaenger (z_work_prod.tcl): 5 Angriffe + 1 Abwehr. Erfahrung wie das
;# Dojo-Anfaengertraining (+0,002 je Runde, Messung 14.11.: hoechstens +0,016 in 30 min) mal Tempo, fuer die Fertigkeit der
;# besten Waffe UND (ein Fuenftel davon) fuer Verteidigung. Rueckschlag kostet Gesundheit (weniger mit Verteidigung); unter 30 % verschnauft der
;# Zwerg, ab 60 % (natuerliche Erholung, z_events.tcl ~0,024/min) trainiert er weiter.
proc dre_kp_waffentab {} {
	;# Waffenklasse -> Trainingsart aus der fight_weapon-Tabelle (Spalte exp_F_...), einmal je Interpreter eingelesen.
	;# NICHT get_weapon_pose: erwartet eine interne Waffennummer - Klassenname gibt still "kungfu", eine Objektnummer
	;# laesst das Spiel abstuerzen (Test 14.12. 03:31, Ausnahme c000008c in 0x64b17f).
	global dre_kp_wt
	;# Arrays im Objekt-Interpreter kommen nach dem Laden eines Spielstands als leere einfache Variable zurueck (Review 14.12.)
	if {[info exists dre_kp_wt] && ![array exists dre_kp_wt]} { unset dre_kp_wt }
	if {[info exists dre_kp_wt(none)]} { return }
	set dre_kp_wt(none) Kungfu
	catch {
		set f [open data/Scripts/init/fight.tcl r]; set t [read $f]; close $f
		foreach z [split $t "\n"] {
			if {[regexp {^fight_weapon[ \t]+([A-Za-z0-9_]+)[ \t].*exp_F_(Kungfu|Sword|Twohanded|Ballistic)} $z dre_x k a]} { set dre_kp_wt($k) $a }
		}
	}
}

proc dre_kp_art {} {
	;# -> {Art Waffenklasse}: Kungfu, Sword, Twohanded oder Ballistic (wie im Kampf: beste Waffe, die der Zwerg schon fuehren darf;
	;# Nahkampf vor Fernkampf, ohne Waffe Kung-Fu)
	global dre_kp_wt
	dre_kp_waffentab
	set art Kungfu; set kl ""
	foreach fern {0 1} {
		set w -1
		catch { set w [lindex [get_best_weapon this $fern] 0] }
		if {$w == "" || $w == -1 || $w == 0 || ![obj_valid $w]} { continue }
		set k [get_objclass $w]
		if {[info exists dre_kp_wt($k)]} { set art $dre_kp_wt($k); set kl $k; break }
	}
	return [list $art $kl]
}

proc dre_kp_eins {l} {
	;# Zufallseintrag mit random (wie prod_item_actions des Dojos), nicht irandom
	set n [llength $l]
	return [lindex $l [expr {int([random 0 $n]) % $n}]]
}

proc dre_kp_training {puppe} {
	global dre_kp_pause
	set tempo [expr {$print:TEMPO / 100.0}]
	set schaden [expr {$print:SCHADEN / 100.0}]
	if {$tempo < 0.05} { set tempo 0.05 } ;# 1.1 (Nutzer 14.12.): ab 5 %
	if {$tempo > 10.0} { set tempo 10.0 }
	set tf 1; catch { set tf [dre_partei_zwergwert ki_training 1] }; if {![string is double -strict $tf] || $tf <= 0} { set tf 1 }
	if {![info exists dre_kp_pause]} { set dre_kp_pause 0 }
	set hp [get_attrib this atr_Hitpoints]
	if {$dre_kp_pause && $hp >= 0.6} { set dre_kp_pause 0 }
	if {!$dre_kp_pause && $hp < 0.3 && $schaden > 0} { set dre_kp_pause 1; log "DRE Kampfpuppe: [get_objname this] verschnauft (Gesundheit [format %.2f $hp])" }
	if {$dre_kp_pause} {
		tasklist_add this "prod_anim breathe"
		tasklist_add this "prod_waittime 4"
		return true
	}
	foreach {art kl} [dre_kp_art] break
	switch -- $art {
		Sword {
			set an [list swordmidstroke swordmidstab swordheadstroke swordheadstab swordupstroke sworddownstroke]
			set ab [list swordmiddleblo swordheadblo swordduck]
			tasklist_add this "prod_changetool Trainierschwert"
		}
		Twohanded {
			set an [list twohandmidstroke twohandheadstroke twohandupstroke twohanddownstroke]
			set ab [list twohandmiddleblo twohandheadblo twohandbottomblo]
			tasklist_add this "prod_changetool Trainier_2h_Schwert"
		}
		Ballistic {
			switch -- $kl { Steinschleuder { set s schiessen_katschi } PfeilUndBogen { set s schiessen_bogen_loop } default { set s schiessen_flinte_loop } }
			set an [list $s]
			set ab [list standshieldblo]
		}
		default {
			set an [list kungfumiddleblo kungfuheadblo kungfuside kungfujump kungfuskip]
			set ab [list kungfubottomblo kungfuback]
		}
	}
	;# 1.1 (Nutzer 14.12.: "zu kurz, 3-4x so lang"): 4 Runden je Besuch, Erfahrung und Rueckschlag je Runde wie bisher
	;# 1.2 (Nutzer 14.12., Plan 1414 E1): 100 % = so schnell wie das Dojo PRO ZEIT. Messung 14.12. 11:47-11:56 (je 16 Punkte, tf 2): Dojo-Anfaenger
	;# +0,0089/min, Puppe mit 0,002 je Runde +0,0212/min je Fertigkeit (2,4x) -> Faktor 0,42. Verteidigung nebenbei ein Fuenftel (5 Angriffe : 1 Abwehr).
	set e [expr {0.002 * 0.42 * $tempo * $tf}]
	set ev [expr {$e / 5.0}]
	for {set r 0} {$r < 4} {incr r} {
		for {set i 0} {$i < 5} {incr i} {
			tasklist_add this "prod_anim [dre_kp_eins $an]"
			if {$i == 1 || $i == 3} { tasklist_add this "catch {call_method $puppe dre_getroffen}" }
		}
		tasklist_add this "prod_anim [dre_kp_eins $ab]"
		if {$schaden > 0} {
			tasklist_add this "add_attrib this atr_Hitpoints \[expr {-0.012 * $schaden * (1.0 - 0.6 * \[get_attrib this exp_F_Defense\])}\]"
		}
		tasklist_add this "add_expattrib this exp_F_$art $e"
		tasklist_add this "add_expattrib this exp_F_Defense $ev"
	}
	return true
}

;# ---- Schatztonne / Schatzkiste (deren Interpreter, release_content, vor dem Ausgeben; laeuft beim Host bzw. allein) ---------
proc dre_kp_tonne {} {
	if {![string is true -strict "$print:FASS"]} { return }
	if {[random 0 100] >= $print:FASS_CHANCE} { return }   ;# random wie das Original (irandom bleibt auf allen PCs gleich)
	if {[catch {
		set o [new Kampfpuppe]
		set_pos $o [get_pos this]
		inv_add this $o
	} f]} { log "DRE Kampfpuppe: Tonne [get_ref this] -> $f"; return }
	log "DRE Kampfpuppe: Kampfpuppe in [get_objclass this] [get_ref this]"
}

;# ---- Start-Kisten (GameObserver, dre_spaeter_tick Phase 0 von mp_karten, 6 s nach dem Start) ------------------------------
;# Wie die vorgemerkten Host-Objekte von mp_karten: Host legt an (Besitzer -1), dre_spaeter_tick gibt sie bei 9 s der Partei.
proc dre_kp_startkisten {} {
	if {![string is true -strict "$print:START"]} { return }
	set li 0; catch { set li [net localid] }
	if {$li != 0} { return }
	global dre_spaeter_besitz
	if {![info exists dre_spaeter_besitz]} { set dre_spaeter_besitz {} }
	set l [obj_query 0 -class Feuerstelle -limit 64]
	if {$l == 0} { set l {} }
	;# Startformen ohne eigene Feuerstelle (Original 011_a/012_a): mp_karten legt sie eben erst herrenlos an, Besitzer steht in dre_spaeter_besitz
	array set dre_vb {}
	foreach {o b} $dre_spaeter_besitz { set dre_vb($o) $b }
	set n 0; set da {}
	foreach fs $l {
		set b [get_owner $fs]
		if {$b < 0 && [info exists dre_vb($fs)]} { set b $dre_vb($fs) }
		if {$b < 0 || $b > 7 || [lsearch $da $b] >= 0} { continue }
		lappend da $b
		set p [get_pos $fs]
		if {[catch {
			set o [new Kampfpuppe]
			set_pos $o [list [expr {[lindex $p 0] + 1.5}] [lindex $p 1] [lindex $p 2]]
			set_owner $o -1
			catch { set_physic $o true }
			if {[catch { call_method $o packtobox }]} { catch { set_boxed $o 1 } } ;# packtobox wie das Original (Kistenmodell, Sicht, Zeitgeber)
			lappend dre_spaeter_besitz $o $b
			incr n
		} f]} { log "DRE Kampfpuppe: Start-Kiste fuer Partei $b -> $f" }
	}
	log "DRE Kampfpuppe: $n Kampfpuppe(n) als Kiste neben die Start-Feuerstellen"
}
