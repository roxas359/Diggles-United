// Diggles-RE eigener Mod DreKampagne: Monster-Anzahl. Ein Monster loescht sich, wenn PlayerAggressivity unter seiner
// Mindestschwelle liegt (aggr_events.tcl). Nur in der Kampagne zaehlt fuer die untere Pruefung mindestens MONSTER_MENGE %.
$start
$replace
			if {$pa<$playermin||$pa>$playermax} {
$with
			set dre_pa $pa
			if {[info commands dre_sw4] == {}} { proc dre_sw1 {m k d} { if {[info commands dre_stufe_wert] == {}} { catch {call scripts/misc/dre_stufen.tcl} }; if {[catch {dre_stufe_wert $m $k $d} w]} { return $d }; return $w }; proc dre_sw4 {m k l i} { set d [lindex $l $i]; set v [lindex {- VOODOO KNOCKER BRAIN VAMPYR} $i]; if {$v == {} || $v == {-}} { return $d }; return [dre_sw1 $m ${k}_$v $d] } }   ;# DreKampagne 1.14 (F4): Werte je Schwierigkeitsstufe zur Laufzeit (dre_stufen.tcl)
			catch { if {[get_owner_attrib 0 DreKampagne] > 0.5 && $dre_pa < [dre_sw1 DreKampagne MONSTER_MENGE $print:MONSTER_MENGE] / 100.0} { set dre_pa [expr {[dre_sw1 DreKampagne MONSTER_MENGE $print:MONSTER_MENGE] / 100.0}] } }
			if {$dre_pa<$playermin||$pa>$playermax} {
$end
