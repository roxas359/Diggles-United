;# DreKampfpuppe 1.1 (Diggles-RE, eigener Code, 14.12.2026, Nutzerwunsch 14.12.): Kampfpuppe als Gebaeude.
;# Geladen in systeminit.tcl direkt vor makettree.tcl (nach classinit.tcl). Ihre Spielstand-Attribute (Klassenzaehler
;# "Kampfpuppe", Bp/At_Puppentraining) legt erst das Ende von fight.tcl an (genericprod ueberspringt sie) - keine Verschiebung.
;# Aussehen = Trainingspuppe der Original-Startplaetze (obw_puppe_b), Aufbau sofort (keine Baustufen, wie Grenzstein).
;# Training wie im Dojo als Produktion: ein Zwerg (Alt+Klick oder automatisch) stellt sich neben die Puppe und trainiert
;# (prod_dre_puppe -> scripts/misc/dre_kampfpuppe.tcl). Kein echter Kampf -> kein fight_help, keine Hilfe-Rufe, keine
;# verwickelten Nachbarn; Erfahrung und Rueckschlag rechnet das Skript selbst.
call scripts/misc/utility.tcl

def_class _Puppentraining fight material 1 {} {}

def_class Kampfpuppe wood production 1 {} {

	;# 1.2 (Plan 1414 E5, Messung 14.12.): bei 1.5 lag die von der Engine berechnete Angriffsstelle ~2,2 Felder vor der Puppe (nicht naeher
	;# erreichbar) -> "reapproach" ohne Ende, KI-Trupps gaben nach 3 min auf. Dojo 2.0, Puppe jetzt 2.5.
	class_fightdist 2.5

	method prod_item_actions item {
		global current_worker
		set rlst [list]
		if {$current_worker == 0 || ![obj_valid $current_worker]} { return $rlst }
		set p [get_pos this]
		set w [get_pos $current_worker]
		;# Seite, von der der Zwerg kommt; 1,3 Felder neben der Puppe (Kampfabstand), Blick zur Puppe
		set s [expr {[lindex $w 0] < [lindex $p 0] ? -1 : 1}]
		lappend rlst "prod_gopos \{[expr {[lindex $p 0] + 1.3 * $s}] [lindex $p 1] [lindex $p 2]\}"
		if {$s < 0} { lappend rlst "prod_turnright" } else { lappend rlst "prod_turnleft" }
		lappend rlst "prod_dre_puppe [get_ref this]"
		return $rlst
	}

	;# 1.1 (Nutzertest 14.12.): unpackfrombox (genericprod) ruft "init" auf - ohne sie blieb das Kistenmodell von packtobox stehen
	method init {} {
		set_anim this obw_puppe_b.standard 0 2
		;# 1.3 (Plan 1514 B1): set_boxed 1 loescht das Merkmal "aufgebaut" (CObj+0x3d0 Bit 0x400000, tcl_set_boxed 0x67dc80), unpackfrombox
		;# setzt es nicht zurueck (normale Gebaeude bekommen es ueber die Bauschritte, die Puppe hat keine). Ohne das Merkmal baut die
		;# Werkstatt-Leiste (ViWinProduction::BuildButtons 0x521c80) keine Produktionsknoepfe -> kein Trainingssymbol.
		set_buildupstate this 1
	}

	method pack_plant {} {
	}

	method announce_worker {ref} {
		set current_worker $ref
	}

	;# Treffer-Wackeln der Puppe (nur Aussehen)
	method dre_getroffen {} {
		catch { action this anim obw_puppe_b.anim {set_anim this obw_puppe_b.standard 0 $ANIM_LOOP} }
	}

	def_event evt_timer0

	handle_event evt_timer0 {
		if {(0==$current_worker)||(![obj_valid $current_worker])||([ref_get $current_worker current_workplace]!=[get_ref this])} {
			set_prod_schedule this 1
		}
	}

	call scripts/misc/animclassinit.tcl
	call scripts/misc/genericprod.tcl

	;# 1.2 (Plan 1414 E5, Messung 14.12.): Die Engine behandelt jede Klasse mit "puppe" im Namen als Uebungspuppe (KAMPF.md: am Ende eines
	;# Treffers bleibt "steckt im Kampf" (CObj+0x2b5) auf 1) - nach dem ersten Treffer galt die Puppe nie mehr als frei, weitere Schlaege
	;# richteten keinen Schaden an; sie war praktisch unzerstoerbar und KI-Trupps gaben nach 3 min auf. Der Angreifer ruft check_first_strike
	;# vor jedem Schlag (genericfight.tcl) -> Merker hier loesen; dann rechnet die Engine den Schaden wie bei jedem Gebaeude (Messung: ein
	;# Anfaenger allein ~12 s, wie beim Dojo), und genericfight zerstoert die Puppe bei 0 Gesundheit ("production" -> destroy).
	;# MUSS nach genericprod.tcl stehen (das definiert check_first_strike {return 1} und ueberschreibt sonst). Im Mehrspieler laeuft die Methode per
	;# RPC beim steuernden PC - die Kopie beim Angreifer loest misc/change_genericfight.tcl vor jedem Schlag.
	method check_first_strike {caller} {
		catch { set_attackinprogress this 0 }
		return 1
	}

	class_defaultanim obw_puppe_b.standard
	;# 1.4 (Nutzer 17.12.): Besitzfahne seitlich links neben der Puppe wie bei der Feuerstelle (-1 -1), vorher 0.0 1.8 = mittig davor
	class_flagoffset -1.3 -0.6

	obj_init {
		call scripts/misc/genericprod.tcl
		set_anim this obw_puppe_b.standard 0 $ANIM_LOOP
		if {[catch {get_boxed this} dre_bx] == 0 && $dre_bx} { set_anim this kiste.standard 0 0 } else { set_buildupstate this 1 } ;# 1.3: ausgepackt = aufgebaut (B1) ;# 1.1: eingepackt (z. B. nach dem Laden) als Kiste
		set_collision this 1
		set_prod_switchmode this 1
		set_prod_schedule this 1
		set_prod_exclusivemode this 1
		set_energyconsumption this 0

		set current_worker 0
		set build_dummys [list]
		set max_buildup_step [llength $build_dummys]
		set buidup_anis {}
		set damage_dummys {0 0}
		timer_event this evt_timer0 -userid 0 -repeat -1 -interval 5
	}
}
