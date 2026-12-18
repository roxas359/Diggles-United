// Diggles-RE eigener Mod DreKampagne 1.9: Angriffswellen der Kampagnen-KI je Volk (Werte fuer mp_ki_nahrung v28, dre_kampf_wert)
$start
$before
proc fight_ai {} {
$put
;# DreKampagne 1.9 (Diggles-RE, Nutzer 17.11.): Kampfwerte je Kampagnen-Volk 1-4 - "" = original. Nur mit dem Kampagnen-Merker
;# (DreKampagne, setzt CampaignInit beim Kampagnenstart). Nur Kampf: Truppgroesse, Angriffs-Abstand, Truppwahl, Nachsetzen, Gefallene ersetzen (1.10).
;# Ueberfaelle treffen weiter nur Voelker, die schon Feind sind (Story entscheidet); es wird nie Krieg erklaert.
proc dre_kamp_ki {k} {
	if {[info commands dre_sw4] == {}} { proc dre_sw1 {m k d} { if {[info commands dre_stufe_wert] == {}} { catch {call scripts/misc/dre_stufen.tcl} }; if {[catch {dre_stufe_wert $m $k $d} w]} { return $d }; return $w }; proc dre_sw4 {m k l i} { set d [lindex $l $i]; set v [lindex {- VOODOO KNOCKER BRAIN VAMPYR} $i]; if {$v == {} || $v == {-}} { return $d }; return [dre_sw1 $m ${k}_$v $d] } }   ;# DreKampagne 1.14 (F4): Werte je Schwierigkeitsstufe zur Laufzeit (dre_stufen.tcl)
	if {![info exists ::iMyOwner] || $::iMyOwner < 1 || $::iMyOwner > 4} { return "" }
	set f 0; catch { set f [get_owner_attrib 0 DreKampagne] }
	if {$f < 0.5} { return "" }
	set i $::iMyOwner
	switch -- $k {
		ki_trupp { set w [dre_sw4 DreKampagne TRUPP {0 $print:TRUPP_VOODOO $print:TRUPP_KNOCKER $print:TRUPP_BRAIN $print:TRUPP_VAMPYR} $i]; if {$w > 0} { return $w } }
		ki_angriff { set w [dre_sw4 DreKampagne ANGRIFF {0 $print:ANGRIFF_VOODOO $print:ANGRIFF_KNOCKER $print:ANGRIFF_BRAIN $print:ANGRIFF_VAMPYR} $i]; if {$w > 0} { if {$w < 5} { set w 5 }; return $w } }
		ki_truppwahl { if {[string is true -strict [dre_sw4 DreKampagne TRUPPWAHL {0 $print:TRUPPWAHL_VOODOO $print:TRUPPWAHL_KNOCKER $print:TRUPPWAHL_BRAIN $print:TRUPPWAHL_VAMPYR} $i]]} { return erfahren } }
		ki_nachsetzen { if {[string is true -strict [dre_sw4 DreKampagne NACHSETZEN {0 $print:NACHSETZEN_VOODOO $print:NACHSETZEN_KNOCKER $print:NACHSETZEN_BRAIN $print:NACHSETZEN_VAMPYR} $i]]} { return an } }
		ki_ersatz { if {[string is true -strict [dre_sw4 DreKampagne ERSATZ {0 $print:ERSATZ_VOODOO $print:ERSATZ_KNOCKER $print:ERSATZ_BRAIN $print:ERSATZ_VAMPYR} $i]]} { return an } }
		ki_angreiferfix { if {[string is true -strict [dre_sw1 DreKampagne KI_ANGRIFF_FIX $print:KI_ANGRIFF_FIX]]} { return an } }
		aktiv { foreach k2 {ki_trupp ki_angriff ki_truppwahl ki_nachsetzen ki_ersatz} { if {[dre_kamp_ki $k2] != ""} { return 1 } }; return 0 }
	}
	return ""
}

$end
