// Diggles-RE eigener Mod DreKampagne 1.12: Hoechstalter je KI-Volk der Kampagne (Besitzer 1-4) in Spieljahren (Original 24).
// Das Alter fuer Graue Haare und Altersschwaeche (calc_age, z_events.tcl: ab 24*1800 s Lebenspunkte-Verlust) wird mit 24/Hoechstalter skaliert.
// Die Zeile danach setzt ggf. der Mehrspieler-Mod mp_parteien (Lebensdauer %), beide Faktoren wirken zusammen.
$start
$replace
	set gnome_age [expr {[gettime]-$birthtime}]
$with
	set gnome_age [expr {[gettime]-$birthtime}]
	if {[info commands dre_sw4] == {}} { proc dre_sw1 {m k d} { if {[info commands dre_stufe_wert] == {}} { catch {call scripts/misc/dre_stufen.tcl} }; if {[catch {dre_stufe_wert $m $k $d} w]} { return $d }; return $w }; proc dre_sw4 {m k l i} { set d [lindex $l $i]; set v [lindex {- VOODOO KNOCKER BRAIN VAMPYR} $i]; if {$v == {} || $v == {-}} { return $d }; return [dre_sw1 $m ${k}_$v $d] } }   ;# DreKampagne 1.14 (F4): Werte je Schwierigkeitsstufe zur Laufzeit (dre_stufen.tcl)
	catch { set dre_ow [get_owner this]; if {$dre_ow >= 1 && $dre_ow <= 4 && [get_owner_attrib 0 DreKampagne] > 0.5} { set dre_ha [dre_sw4 DreKampagne ALTER {24 $print:ALTER_VOODOO $print:ALTER_KNOCKER $print:ALTER_BRAIN $print:ALTER_VAMPYR} $dre_ow]; if {$dre_ha != 24 && $dre_ha > 0} { set gnome_age [expr {$gnome_age * 24.0 / $dre_ha}] } } } ;# DreKampagne Hoechstalter
$end
