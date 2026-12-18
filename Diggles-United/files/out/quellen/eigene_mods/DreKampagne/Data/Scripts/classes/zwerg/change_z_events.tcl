// Diggles-RE eigener Mod DreKampagne: KI-Zwerge der Kampagne (Besitzer 1-4 = Voodoos, Knockers, Brains, Vampyre) beim
// Entstehen einmal ausruesten (Bausteine legen sie ohne Inventar an). Haengt am Sekundentakt evt_zwerg_attribupdate,
// weil "init" (obj_init: evt_timer0 -attime 3) bei spaeter angelegten Zwergen nicht zuverlaessig laeuft (Test 10.11.);
// geprueft wird in den ersten 5 Takten, weil der erste Takt schon waehrend "new" (vor set_owner) kommt.
// Merker atr_DreKampAus verhindert Doppeltes nach dem Laden eines Spielstands.
$start
$replace
	handle_event evt_zwerg_attribupdate {
		evt_zwerg_attribupdate_proc
	}
$with
	handle_event evt_zwerg_attribupdate {
		if {![info exists ::dre_kamp_n]} { set ::dre_kamp_n 0 }
		if {$::dre_kamp_n < 5} {
			incr ::dre_kamp_n ;# erste 5 s: der erste Takt kommt schon waehrend "new", vor set_owner
		catch {
			set dre_o [get_owner this]
			if {$dre_o >= 1 && $dre_o <= 4 && [get_owner_attrib 0 DreKampagne] > 0.5 && [get_attrib this atr_DreKampAus] < 0.5} {
				set_attrib this atr_DreKampAus 1
				if {[info commands dre_sw4] == {}} { proc dre_sw1 {m k d} { if {[info commands dre_stufe_wert] == {}} { catch {call scripts/misc/dre_stufen.tcl} }; if {[catch {dre_stufe_wert $m $k $d} w]} { return $d }; return $w }; proc dre_sw4 {m k l i} { set d [lindex $l $i]; set v [lindex {- VOODOO KNOCKER BRAIN VAMPYR} $i]; if {$v == {} || $v == {-}} { return $d }; return [dre_sw1 $m ${k}_$v $d] } }   ;# DreKampagne 1.14 (F4): Werte je Schwierigkeitsstufe zur Laufzeit (dre_stufen.tcl)
				set dre_wz [dre_sw4 DreKampagne WERKZEUG {0 $print:WERKZEUG_VOODOO $print:WERKZEUG_KNOCKER $print:WERKZEUG_BRAIN $print:WERKZEUG_VAMPYR} $dre_o]
				set dre_wf [dre_sw4 DreKampagne WAFFEN {0 $print:WAFFEN_VOODOO $print:WAFFEN_KNOCKER $print:WAFFEN_BRAIN $print:WAFFEN_VAMPYR} $dre_o]
				set dre_e [dre_sw4 DreKampagne ERFAHRUNG {0 $print:ERFAHRUNG_VOODOO $print:ERFAHRUNG_KNOCKER $print:ERFAHRUNG_BRAIN $print:ERFAHRUNG_VAMPYR} $dre_o]
				set dre_k [dre_sw4 DreKampagne KAMPF {0 $print:KAMPF_VOODOO $print:KAMPF_KNOCKER $print:KAMPF_BRAIN $print:KAMPF_VAMPYR} $dre_o]
				set dre_h [dre_sw4 DreKampagne GEHIRN {0 $print:GEHIRN_VOODOO $print:GEHIRN_KNOCKER $print:GEHIRN_BRAIN $print:GEHIRN_VAMPYR} $dre_o]
				set dre_hx [dre_sw4 DreKampagne GEHIRN_MAX {0 $print:GEHIRN_MAX_VOODOO $print:GEHIRN_MAX_KNOCKER $print:GEHIRN_MAX_BRAIN $print:GEHIRN_MAX_VAMPYR} $dre_o]
				;# Gehirn ueber der Spielgrenze (200 bzw. ChangeGameSettings MAX_EXP): Grenze anheben (def_attrib wirkt im laufenden Spiel);
				;# die bisherige Grenze merkt sich DreKampHirnAlt - Voelker ohne eigenen Wert und der Spieler bleiben darauf begrenzt
				if {$dre_hx > $dre_h} { set dre_hz [expr {$dre_hx / 100.0}] } else { set dre_hz [expr {$dre_h / 100.0}] }
				if {$dre_hz > 0} {
					set dre_alt [get_attrib this atr_ExpMax]; set_attrib this atr_ExpMax 999.0; set dre_cap [get_attrib this atr_ExpMax]; set_attrib this atr_ExpMax $dre_alt
					if {$dre_hz > $dre_cap + 0.001} {
						if {[get_owner_attrib 0 DreKampHirnAlt] <= 0} { set_owner_attrib 0 DreKampHirnAlt $dre_cap }
						set dre_t [new Pilzhut]; set dre_std [get_attrib $dre_t atr_ExpMax]; del $dre_t ;# Startwert neuer Objekte beibehalten
						def_attrib atr_ExpMax 0 $dre_hz $dre_std
					}
				}
				if {$dre_h > 0} { set_attrib this atr_ExpMax [expr {$dre_h / 100.0}] }
				if {$dre_wz > 0 || $dre_wf > 0 || $dre_e > 0 || $dre_k > 0} {
					array set dre_min {}
					switch -- $dre_wf {
						1 { set dre_kl {Keule Schild Steinschleuder} }
						2 { set dre_kl {Schwert Metallschild PfeilUndBogen} ; array set dre_min {exp_F_Sword 0.0903 exp_F_Defense 0.0503 exp_F_Ballistic 0.0603} }
						3 { set dre_kl {Lichtschwert Kristallschild Buechse} ; array set dre_min {exp_F_Twohanded 0.1403 exp_F_Defense 0.0803 exp_F_Ballistic 0.1203} }
						default { set dre_kl {} }
					}
					switch -- $dre_wz {
						1 { set dre_kl [concat $dre_kl {Holzkiepe Reithamster}] }
						2 { set dre_kl [concat $dre_kl {Grosse_Holzkiepe Reithamster Presslufthammer}] }
						3 { set dre_kl [concat $dre_kl {Grosse_Holzkiepe Hoverboard Kristallstrahl}] }
					}
					foreach dre_kk $dre_kl { catch { set dre_i [new $dre_kk]; set_owner $dre_i $dre_o; if {[inv_check this $dre_i]} { inv_add this $dre_i } else { del $dre_i } } }
					set dre_s 0.0
					foreach dre_a {exp_Holz exp_Metall exp_Stein exp_Service exp_Energie exp_Nahrung exp_Transport exp_F_Kungfu exp_F_Twohanded exp_F_Ballistic exp_F_Defense exp_F_Sword} {
						set dre_v [expr {[get_attrib this $dre_a] + $dre_e / 100.0}]
						if {[string match exp_F_* $dre_a]} { set dre_v [expr {$dre_v + $dre_k / 100.0}] }
						if {[info exists dre_min($dre_a)] && $dre_v < $dre_min($dre_a)} { set dre_v $dre_min($dre_a) }
						if {$dre_v > 1.0} { set dre_v 1.0 }
						set_attrib this $dre_a $dre_v
						set dre_s [expr {$dre_s + $dre_v}]
					}
					if {$dre_h <= 0 && [get_attrib this atr_ExpMax] < $dre_s} { set_attrib this atr_ExpMax $dre_s }
				}
			}
		}
		}
		evt_zwerg_attribupdate_proc
		;# DreKampagne: Mindest-Laune / -Wachheit / -Nahrung je KI-Volk (nur Kampagne)
		catch {
			set dre_o [get_owner this]
			if {$dre_o >= 1 && $dre_o <= 4 && [get_owner_attrib 0 DreKampagne] > 0.5} {
				;# nach dem Laden eines Spielstands: angehobene Gehirn-Grenze erneut setzen (def_attrib gilt nur bis Spielende);
				;# Merker ist eine Prozedur (wird nicht gespeichert) - einmal je Zwerg und Sitzung
				if {[info commands dre_kh_ok] == "" && [get_owner_attrib 0 DreKampHirnAlt] > 0} {
					proc dre_kh_ok {} {}
					set dre_hz 0.0
					if {[info commands dre_sw4] == {}} { proc dre_sw1 {m k d} { if {[info commands dre_stufe_wert] == {}} { catch {call scripts/misc/dre_stufen.tcl} }; if {[catch {dre_stufe_wert $m $k $d} w]} { return $d }; return $w }; proc dre_sw4 {m k l i} { set d [lindex $l $i]; set v [lindex {- VOODOO KNOCKER BRAIN VAMPYR} $i]; if {$v == {} || $v == {-}} { return $d }; return [dre_sw1 $m ${k}_$v $d] } }   ;# DreKampagne 1.14 (F4): Werte je Schwierigkeitsstufe zur Laufzeit (dre_stufen.tcl)
					foreach dre_v [list [dre_sw1 DreKampagne GEHIRN_VOODOO $print:GEHIRN_VOODOO] [dre_sw1 DreKampagne GEHIRN_KNOCKER $print:GEHIRN_KNOCKER] [dre_sw1 DreKampagne GEHIRN_BRAIN $print:GEHIRN_BRAIN] [dre_sw1 DreKampagne GEHIRN_VAMPYR $print:GEHIRN_VAMPYR] [dre_sw1 DreKampagne GEHIRN_MAX_VOODOO $print:GEHIRN_MAX_VOODOO] [dre_sw1 DreKampagne GEHIRN_MAX_KNOCKER $print:GEHIRN_MAX_KNOCKER] [dre_sw1 DreKampagne GEHIRN_MAX_BRAIN $print:GEHIRN_MAX_BRAIN] [dre_sw1 DreKampagne GEHIRN_MAX_VAMPYR $print:GEHIRN_MAX_VAMPYR]] { if {$dre_v / 100.0 > $dre_hz} { set dre_hz [expr {$dre_v / 100.0}] } }
					if {$dre_hz > [get_owner_attrib 0 DreKampHirnAlt] + 0.001} {
						set dre_t [new Pilzhut]; set dre_std [get_attrib $dre_t atr_ExpMax]; set_attrib $dre_t atr_ExpMax 999.0; set dre_cap [get_attrib $dre_t atr_ExpMax]; del $dre_t
						if {$dre_hz > $dre_cap + 0.001} { def_attrib atr_ExpMax 0 $dre_hz $dre_std }
					}
				}
				if {[info commands dre_sw4] == {}} { proc dre_sw1 {m k d} { if {[info commands dre_stufe_wert] == {}} { catch {call scripts/misc/dre_stufen.tcl} }; if {[catch {dre_stufe_wert $m $k $d} w]} { return $d }; return $w }; proc dre_sw4 {m k l i} { set d [lindex $l $i]; set v [lindex {- VOODOO KNOCKER BRAIN VAMPYR} $i]; if {$v == {} || $v == {-}} { return $d }; return [dre_sw1 $m ${k}_$v $d] } }   ;# DreKampagne 1.14 (F4): Werte je Schwierigkeitsstufe zur Laufzeit (dre_stufen.tcl)
				set dre_lm [dre_sw4 DreKampagne LAUNE_MIN {0 $print:LAUNE_MIN_VOODOO $print:LAUNE_MIN_KNOCKER $print:LAUNE_MIN_BRAIN $print:LAUNE_MIN_VAMPYR} $dre_o]
				set dre_wm [dre_sw4 DreKampagne WACH_MIN {0 $print:WACH_MIN_VOODOO $print:WACH_MIN_KNOCKER $print:WACH_MIN_BRAIN $print:WACH_MIN_VAMPYR} $dre_o]
				if {$dre_lm > 0 && [get_attrib this atr_Mood] < $dre_lm / 100.0} { set_attrib this atr_Mood [expr {$dre_lm / 100.0}] }
				if {$dre_wm > 0 && [get_attrib this atr_Alertness] < $dre_wm / 100.0} { set_attrib this atr_Alertness [expr {$dre_wm / 100.0}] }
				if {[info commands dre_sw4] == {}} { proc dre_sw1 {m k d} { if {[info commands dre_stufe_wert] == {}} { catch {call scripts/misc/dre_stufen.tcl} }; if {[catch {dre_stufe_wert $m $k $d} w]} { return $d }; return $w }; proc dre_sw4 {m k l i} { set d [lindex $l $i]; set v [lindex {- VOODOO KNOCKER BRAIN VAMPYR} $i]; if {$v == {} || $v == {-}} { return $d }; return [dre_sw1 $m ${k}_$v $d] } }   ;# DreKampagne 1.14 (F4): Werte je Schwierigkeitsstufe zur Laufzeit (dre_stufen.tcl)
				set dre_hm [dre_sw4 DreKampagne GEHIRN_MAX {0 $print:GEHIRN_MAX_VOODOO $print:GEHIRN_MAX_KNOCKER $print:GEHIRN_MAX_BRAIN $print:GEHIRN_MAX_VAMPYR} $dre_o]
				set dre_hs [dre_sw4 DreKampagne GEHIRN {0 $print:GEHIRN_VOODOO $print:GEHIRN_KNOCKER $print:GEHIRN_BRAIN $print:GEHIRN_VAMPYR} $dre_o]
				if {$dre_hm <= 0 && $dre_hs <= 0} { set dre_hm [expr {[get_owner_attrib 0 DreKampHirnAlt] * 100.0}] } ;# ohne eigenen Wert: bisherige Spielgrenze
				if {$dre_hm > 0 && [get_attrib this atr_ExpMax] > $dre_hm / 100.0} { set_attrib this atr_ExpMax [expr {$dre_hm / 100.0}] }
				;# Mindest-Erfahrung des Waffenpakets halten (das Spiel kuerzt beim Lernen anteilig auf die Gehirngroesse)
				if {[info commands dre_sw4] == {}} { proc dre_sw1 {m k d} { if {[info commands dre_stufe_wert] == {}} { catch {call scripts/misc/dre_stufen.tcl} }; if {[catch {dre_stufe_wert $m $k $d} w]} { return $d }; return $w }; proc dre_sw4 {m k l i} { set d [lindex $l $i]; set v [lindex {- VOODOO KNOCKER BRAIN VAMPYR} $i]; if {$v == {} || $v == {-}} { return $d }; return [dre_sw1 $m ${k}_$v $d] } }   ;# DreKampagne 1.14 (F4): Werte je Schwierigkeitsstufe zur Laufzeit (dre_stufen.tcl)
				switch -- [dre_sw4 DreKampagne WAFFEN {0 $print:WAFFEN_VOODOO $print:WAFFEN_KNOCKER $print:WAFFEN_BRAIN $print:WAFFEN_VAMPYR} $dre_o] {
					2 { set dre_mw {exp_F_Sword 0.0903 exp_F_Defense 0.0503 exp_F_Ballistic 0.0603} }
					3 { set dre_mw {exp_F_Twohanded 0.1403 exp_F_Defense 0.0803 exp_F_Ballistic 0.1203} }
					default { set dre_mw {} }
				}
				foreach {dre_a dre_v} $dre_mw { if {[get_attrib this $dre_a] < $dre_v} { set_attrib this $dre_a [expr {$dre_v + 0.0005}] } }
				if {[info commands dre_sw4] == {}} { proc dre_sw1 {m k d} { if {[info commands dre_stufe_wert] == {}} { catch {call scripts/misc/dre_stufen.tcl} }; if {[catch {dre_stufe_wert $m $k $d} w]} { return $d }; return $w }; proc dre_sw4 {m k l i} { set d [lindex $l $i]; set v [lindex {- VOODOO KNOCKER BRAIN VAMPYR} $i]; if {$v == {} || $v == {-}} { return $d }; return [dre_sw1 $m ${k}_$v $d] } }   ;# DreKampagne 1.14 (F4): Werte je Schwierigkeitsstufe zur Laufzeit (dre_stufen.tcl)
				set dre_nm [dre_sw4 DreKampagne NAHRUNG_MIN {0 $print:NAHRUNG_MIN_VOODOO $print:NAHRUNG_MIN_KNOCKER $print:NAHRUNG_MIN_BRAIN $print:NAHRUNG_MIN_VAMPYR} $dre_o]
				if {$dre_nm > 0 && [get_attrib this atr_Nutrition] < $dre_nm / 100.0} { set_attrib this atr_Nutrition [expr {$dre_nm / 100.0}] }
			} elseif {[get_owner_attrib 0 DreKampHirnAlt] > 0 && [get_attrib this atr_ExpMax] > [get_owner_attrib 0 DreKampHirnAlt]} {
				set_attrib this atr_ExpMax [get_owner_attrib 0 DreKampHirnAlt] ;# Spieler/andere: bisherige Spielgrenze
			}
		}
	}
$end
