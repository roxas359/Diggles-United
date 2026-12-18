$start
$replace
	method destroy {} {
		delete_transportlogic this
		destruct this
		del this
	}

	obj_init {
		call scripts/misc/genericprod.tcl

		sel /obj

		set_attrib this weight 0.4
		set_attrib this hitpoints 1
		set_physic this 1
		set_snaptowall this 1

		set_textureanimation this 0 {2} 0 0
$with
	method destroy {} {
		;# DreLeiter (Diggles-RE, eigener Code): Aufsatz mit entfernen (catch: alte Objekte ohne die Prozeduren)
		catch {dre_ll_aufsatz_weg}
		delete_transportlogic this
		destruct this
		del this
	}

	;# DreLeiter: genericprod.tcl ruft beim Einpacken local_packtobox statt stop_production 1 -> Aufsatz sofort weg
	method local_packtobox {} {
		catch {dre_ll_aufsatz_weg}
		stop_production 1
	}

	obj_init {
		call scripts/misc/genericprod.tcl

		sel /obj

		set_attrib this weight 0.4
		set_attrib this hitpoints 1
		set_physic this 1
		set_snaptowall this 1

		set_textureanimation this 0 {2} 0 0

		;# DreLeiter: Bereich je Stufe = Zusatzlaenge der Huelle + 0.05 (Huelle: 37.57 + Laenge leiter_a..i).
		;# Vorlagen-Leitern (Besitzer -1, Kampagnenkarten) wie im Original.
		;# v0.2 (E10, 01.12.): Stufen 10-13 = 2,5x/3x/3,5x/4x (Huelle nacht95: bis 3 Aufsaetze; m*37,57 + Laenge Modell j)
		;# v0.3 (E10b, Nutzer 01.12.: nochmal doppelt so lang): Stufen 14-21 = 4,5x .. 8x (Huelle nacht98e: bis 7 Aufsaetze)
		proc dre_ll_stufenbereich {} {
			set b [lindex {40 42.55 46.92 50.89 54.85 58.82 62.79 66.76 70.72 74.69 96.39 112.26 129.99 149.83 167.56 187.40 205.13 224.97 242.70 262.54 280.27 300.11} $print:LEITER_STUFE]
			if {$b > 75 && [info commands dre_leiter_vorschau] == ""} { set b 74.69 } ;# alte Huelle: hoechstens 2x
			return $b
		}
		proc dre_ll_bereich {} {
			if {[get_owner this] < 0} { return 40 }
			if {[info commands dre_leiterlaenge] == ""} { return 40 } ;# Review G3: ohne Befehl keinen Aufsatz -> nicht verlaengern
			return [dre_ll_stufenbereich]
		}
		proc dre_ll_klassen {} {
			return {Leiter_Kristall_Aufsatz_a Leiter_Kristall_Aufsatz_b Leiter_Kristall_Aufsatz_c Leiter_Kristall_Aufsatz_d Leiter_Kristall_Aufsatz_e Leiter_Kristall_Aufsatz_f Leiter_Kristall_Aufsatz_g Leiter_Kristall_Aufsatz_h Leiter_Kristall_Aufsatz_i}
		}
		;# v0.3 (E10c, Nutzer 02.12.: Minikarte zeigt nur die Originallaenge): neue/entfernte Aufsaetze der Minikarte melden (Huelle nacht98e)
		proc dre_ll_minikarte {} {
			set p [get_pos this]
			set x [expr {int([lindex $p 0])}]; set y [expr {int([lindex $p 1])}]
			set y0 [expr {$y - 266}]; if {$y0 < 0} { set y0 0 }
			catch {dre_minikarte_neu [expr {$x - 1}] $y0 [expr {$x + 1}] [expr {$y + 1}]}
		}
		proc dre_ll_aufsatz_weg {} {
			global dre_ll_auf
			if {[info exists dre_ll_auf]} { foreach k $dre_ll_auf { if {$k != 0 && [obj_valid $k]} { del $k } } }
			set dre_ll_auf 0
			set dre_mk 0
			foreach st {1 2 3 4 5 6 7} {
				set da [obj_query this -class [dre_ll_klassen] -pos [vector_add [get_pos this] [list 0 [expr {-37.57 * $st}] 0]] -range 0.8 -limit 8]
				if {$da != 0} { foreach k $da { del $k }; set dre_mk 1 }
			}
			if {$dre_mk} { dre_ll_minikarte }
		}
		;# Aufsatz passend zur tatsaechlichen Laenge (dre_leiterlaenge = Befehl der Huelle, liest Leiterlogik+0x2c)
		;# v0.2: 1-3 Aufsaetze uebereinander (Stufe st bei y - st*37,57): unten Modell i, ganz oben Modell j
		proc dre_ll_aufsatz {} {
			global dre_ll_auf
			set soll {}
			if {![get_boxed this]} {
				set l -1
				catch {set l [dre_leiterlaenge [get_ref this]]}
				foreach anz {1 2 3 4 5 6 7} {
					set rest [expr {$l - 37.57 * $anz}]
					foreach {m ml} {a 4.93 b 9.30 c 13.26 d 17.23 e 21.20 f 25.17 g 29.13 h 33.10 i 37.07} {
						if {abs($rest - $ml) < 0.1} {
							for {set st 1} {$st < $anz} {incr st} { lappend soll Leiter_Kristall_Aufsatz_i }
							lappend soll Leiter_Kristall_Aufsatz_$m
							break
						}
					}
					if {$soll != {}} { break }
				}
			}
			set neu {}
			set dre_mk 0
			foreach st {1 2 3 4 5 6 7} {
				set kl [lindex $soll [expr {$st - 1}]]
				set oben [vector_add [get_pos this] [list 0 [expr {-37.57 * $st}] 0]]
				set da [obj_query this -class [dre_ll_klassen] -pos $oben -range 0.8 -limit 8]
				if {$da == 0} { set da {} }
				set ok 0
				foreach k $da {
					if {!$ok && $kl != "" && [get_objclass $k] == $kl} { set ok 1; lappend neu $k; continue }
					del $k
					set dre_mk 1
				}
				if {!$ok && $kl != ""} {
					sel /obj
					set k [new $kl "" $oben "0 0 0"]
					set_owner $k [get_owner this]
					lappend neu $k
					set dre_mk 1
				}
			}
			;# v0.3c (Koop-Test W2170 B3): alte Aufsaetze aus einer frueheren Laenge (z. B. 3,2 neben dem richtigen) blieben stehen, weil nur genau
			;# bei y - st*37,57 gesucht wurde. Jetzt: alle Aufsaetze in der eigenen Spalte (x +-0,8) zwischen Fuss und Leiterende, die nicht zu dieser
			;# Laenge gehoeren, entfernen (hoeher liegende gehoeren evtl. zu einer anderen Leiter darueber und bleiben).
			if {![get_boxed this]} {
				set p0 [get_pos this]; set l -1; catch { set l [dre_leiterlaenge [get_ref this]] }
				if {$l > 0} {
					set mitte [vector_add $p0 [list 0 [expr {-$l / 2.0}] 0]]
					set alle [obj_query this -class [dre_ll_klassen] -pos $mitte -range [expr {$l / 2.0 + 2.0}] -limit 20]
					if {$alle == 0} { set alle {} }
					foreach k $alle {
						if {[lsearch -exact $neu $k] >= 0} { continue }
						set kp [get_pos $k]
						if {abs([lindex $kp 0] - [lindex $p0 0]) > 0.8} { continue }
						if {[lindex $kp 1] > [lindex $p0 1] + 0.5 || [lindex $kp 1] < [lindex $p0 1] - $l - 1.0} { continue }
						del $k; set dre_mk 1
					}
				}
			}
			if {$dre_mk} { dre_ll_minikarte }
			if {$neu == {}} { set neu 0 }
			set dre_ll_auf $neu
		}
$end

$start
$replace
	handle_event evt_timer0 {
		create_ladderlogic this
		set_ladderrange this 40
        set_fogofwar this 8 8
	}
$with
	handle_event evt_timer0 {
		;# DreLeiter: erster Aufruf wie im Original, danach alle 3 s Bereich (Besitzer kann wechseln) und Aufsatz pruefen
		if {![info exists dre_ll_an]} {
			set dre_ll_an 1
			create_ladderlogic this
			set_ladderrange this [dre_ll_bereich]
			set_fogofwar this 8 8
			timer_event this evt_timer0 -repeat -1 -interval 3 -userid 1 -attime [expr {[gettime] + 3}]
		} else {
			if {![get_boxed this]} { set_ladderrange this [dre_ll_bereich] }
			catch {dre_ll_aufsatz}
		}
		;# v0.2 (E9): Bau-Vorschau der getragenen Kristallleiter mit der Mod-Laenge (Huelle nacht95; ohne Befehl nichts)
		catch {dre_leiter_vorschau [expr {int([dre_ll_stufenbereich] * 100)}]}
	}
$end

$start
$before
def_class Hoverboard metal tool 2 {} {
$put
;# DreLeiter (Diggles-RE, eigener Code): Aufsaetze der langen Kristallleiter - nur Optik (Muster: Kristallaufzugkabine).
;# Je Modell eine Klasse, damit beim Mitspieler sicher das richtige Modell ankommt.
def_class Leiter_Kristall_Aufsatz_a metal dummy 2 {} {
	call scripts/misc/autodef.tcl
	class_defaultanim leiter_a.standard
	obj_init {
		call scripts/misc/autodef.tcl
		set_anim this leiter_a.standard 0 0
		set_textureanimation this 0 {2} 0 0
		set_physic this 0
		set_hoverable this 0
		set_selectable this 0
		catch { set dre_p [get_pos this]; set dre_x [expr {int([lindex $dre_p 0])}]; set dre_y [expr {int([lindex $dre_p 1])}]; if {$dre_y > 40} { dre_minikarte_neu [expr {$dre_x - 1}] [expr {$dre_y - 39}] [expr {$dre_x + 1}] [expr {$dre_y + 1}] } }   ;# DreLeiter v0.3 (E10c): Minikarte neu - auch beim Mitspieler, der den Aufsatz nur als Kopie bekommt
		set_attrib this weight 0.4
		set_attrib this hitpoints 1
	}
}
def_class Leiter_Kristall_Aufsatz_b metal dummy 2 {} {
	call scripts/misc/autodef.tcl
	class_defaultanim leiter_b.standard
	obj_init {
		call scripts/misc/autodef.tcl
		set_anim this leiter_b.standard 0 0
		set_textureanimation this 0 {2} 0 0
		set_physic this 0
		set_hoverable this 0
		set_selectable this 0
		catch { set dre_p [get_pos this]; set dre_x [expr {int([lindex $dre_p 0])}]; set dre_y [expr {int([lindex $dre_p 1])}]; if {$dre_y > 40} { dre_minikarte_neu [expr {$dre_x - 1}] [expr {$dre_y - 39}] [expr {$dre_x + 1}] [expr {$dre_y + 1}] } }   ;# DreLeiter v0.3 (E10c): Minikarte neu - auch beim Mitspieler, der den Aufsatz nur als Kopie bekommt
		set_attrib this weight 0.4
		set_attrib this hitpoints 1
	}
}
def_class Leiter_Kristall_Aufsatz_c metal dummy 2 {} {
	call scripts/misc/autodef.tcl
	class_defaultanim leiter_c.standard
	obj_init {
		call scripts/misc/autodef.tcl
		set_anim this leiter_c.standard 0 0
		set_textureanimation this 0 {2} 0 0
		set_physic this 0
		set_hoverable this 0
		set_selectable this 0
		catch { set dre_p [get_pos this]; set dre_x [expr {int([lindex $dre_p 0])}]; set dre_y [expr {int([lindex $dre_p 1])}]; if {$dre_y > 40} { dre_minikarte_neu [expr {$dre_x - 1}] [expr {$dre_y - 39}] [expr {$dre_x + 1}] [expr {$dre_y + 1}] } }   ;# DreLeiter v0.3 (E10c): Minikarte neu - auch beim Mitspieler, der den Aufsatz nur als Kopie bekommt
		set_attrib this weight 0.4
		set_attrib this hitpoints 1
	}
}
def_class Leiter_Kristall_Aufsatz_d metal dummy 2 {} {
	call scripts/misc/autodef.tcl
	class_defaultanim leiter_d.standard
	obj_init {
		call scripts/misc/autodef.tcl
		set_anim this leiter_d.standard 0 0
		set_textureanimation this 0 {2} 0 0
		set_physic this 0
		set_hoverable this 0
		set_selectable this 0
		catch { set dre_p [get_pos this]; set dre_x [expr {int([lindex $dre_p 0])}]; set dre_y [expr {int([lindex $dre_p 1])}]; if {$dre_y > 40} { dre_minikarte_neu [expr {$dre_x - 1}] [expr {$dre_y - 39}] [expr {$dre_x + 1}] [expr {$dre_y + 1}] } }   ;# DreLeiter v0.3 (E10c): Minikarte neu - auch beim Mitspieler, der den Aufsatz nur als Kopie bekommt
		set_attrib this weight 0.4
		set_attrib this hitpoints 1
	}
}
def_class Leiter_Kristall_Aufsatz_e metal dummy 2 {} {
	call scripts/misc/autodef.tcl
	class_defaultanim leiter_e.standard
	obj_init {
		call scripts/misc/autodef.tcl
		set_anim this leiter_e.standard 0 0
		set_textureanimation this 0 {2} 0 0
		set_physic this 0
		set_hoverable this 0
		set_selectable this 0
		catch { set dre_p [get_pos this]; set dre_x [expr {int([lindex $dre_p 0])}]; set dre_y [expr {int([lindex $dre_p 1])}]; if {$dre_y > 40} { dre_minikarte_neu [expr {$dre_x - 1}] [expr {$dre_y - 39}] [expr {$dre_x + 1}] [expr {$dre_y + 1}] } }   ;# DreLeiter v0.3 (E10c): Minikarte neu - auch beim Mitspieler, der den Aufsatz nur als Kopie bekommt
		set_attrib this weight 0.4
		set_attrib this hitpoints 1
	}
}
def_class Leiter_Kristall_Aufsatz_f metal dummy 2 {} {
	call scripts/misc/autodef.tcl
	class_defaultanim leiter_f.standard
	obj_init {
		call scripts/misc/autodef.tcl
		set_anim this leiter_f.standard 0 0
		set_textureanimation this 0 {2} 0 0
		set_physic this 0
		set_hoverable this 0
		set_selectable this 0
		catch { set dre_p [get_pos this]; set dre_x [expr {int([lindex $dre_p 0])}]; set dre_y [expr {int([lindex $dre_p 1])}]; if {$dre_y > 40} { dre_minikarte_neu [expr {$dre_x - 1}] [expr {$dre_y - 39}] [expr {$dre_x + 1}] [expr {$dre_y + 1}] } }   ;# DreLeiter v0.3 (E10c): Minikarte neu - auch beim Mitspieler, der den Aufsatz nur als Kopie bekommt
		set_attrib this weight 0.4
		set_attrib this hitpoints 1
	}
}
def_class Leiter_Kristall_Aufsatz_g metal dummy 2 {} {
	call scripts/misc/autodef.tcl
	class_defaultanim leiter_g.standard
	obj_init {
		call scripts/misc/autodef.tcl
		set_anim this leiter_g.standard 0 0
		set_textureanimation this 0 {2} 0 0
		set_physic this 0
		set_hoverable this 0
		set_selectable this 0
		catch { set dre_p [get_pos this]; set dre_x [expr {int([lindex $dre_p 0])}]; set dre_y [expr {int([lindex $dre_p 1])}]; if {$dre_y > 40} { dre_minikarte_neu [expr {$dre_x - 1}] [expr {$dre_y - 39}] [expr {$dre_x + 1}] [expr {$dre_y + 1}] } }   ;# DreLeiter v0.3 (E10c): Minikarte neu - auch beim Mitspieler, der den Aufsatz nur als Kopie bekommt
		set_attrib this weight 0.4
		set_attrib this hitpoints 1
	}
}
def_class Leiter_Kristall_Aufsatz_h metal dummy 2 {} {
	call scripts/misc/autodef.tcl
	class_defaultanim leiter_h.standard
	obj_init {
		call scripts/misc/autodef.tcl
		set_anim this leiter_h.standard 0 0
		set_textureanimation this 0 {2} 0 0
		set_physic this 0
		set_hoverable this 0
		set_selectable this 0
		catch { set dre_p [get_pos this]; set dre_x [expr {int([lindex $dre_p 0])}]; set dre_y [expr {int([lindex $dre_p 1])}]; if {$dre_y > 40} { dre_minikarte_neu [expr {$dre_x - 1}] [expr {$dre_y - 39}] [expr {$dre_x + 1}] [expr {$dre_y + 1}] } }   ;# DreLeiter v0.3 (E10c): Minikarte neu - auch beim Mitspieler, der den Aufsatz nur als Kopie bekommt
		set_attrib this weight 0.4
		set_attrib this hitpoints 1
	}
}
def_class Leiter_Kristall_Aufsatz_i metal dummy 2 {} {
	call scripts/misc/autodef.tcl
	class_defaultanim leiter_i.standard
	obj_init {
		call scripts/misc/autodef.tcl
		set_anim this leiter_i.standard 0 0
		set_textureanimation this 0 {2} 0 0
		set_physic this 0
		set_hoverable this 0
		set_selectable this 0
		catch { set dre_p [get_pos this]; set dre_x [expr {int([lindex $dre_p 0])}]; set dre_y [expr {int([lindex $dre_p 1])}]; if {$dre_y > 40} { dre_minikarte_neu [expr {$dre_x - 1}] [expr {$dre_y - 39}] [expr {$dre_x + 1}] [expr {$dre_y + 1}] } }   ;# DreLeiter v0.3 (E10c): Minikarte neu - auch beim Mitspieler, der den Aufsatz nur als Kopie bekommt
		set_attrib this weight 0.4
		set_attrib this hitpoints 1
	}
}

$end
