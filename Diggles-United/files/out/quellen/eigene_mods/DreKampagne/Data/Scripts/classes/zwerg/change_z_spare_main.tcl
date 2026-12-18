// Diggles-RE eigener Mod DreKampagne: Bevoelkerungsziel je KI-Volk der Kampagne (Besitzer 1-4) in Prozent.
// Haengt hinter der Zielberechnung (die Zeile davor aendert der Mehrspieler-Mod mp_parteien - keine Ueberschneidung).
$start
$replace
			set popfemales [hmax [gamestats numfemale $own] 1]
$with
			if {[info commands dre_sw4] == {}} { proc dre_sw1 {m k d} { if {[info commands dre_stufe_wert] == {}} { catch {call scripts/misc/dre_stufen.tcl} }; if {[catch {dre_stufe_wert $m $k $d} w]} { return $d }; return $w }; proc dre_sw4 {m k l i} { set d [lindex $l $i]; set v [lindex {- VOODOO KNOCKER BRAIN VAMPYR} $i]; if {$v == {} || $v == {-}} { return $d }; return [dre_sw1 $m ${k}_$v $d] } }   ;# DreKampagne 1.14 (F4): Werte je Schwierigkeitsstufe zur Laufzeit (dre_stufen.tcl)
			catch { if {$own >= 1 && $own <= 4 && [get_owner_attrib 0 DreKampagne] > 0.5} { set dre_bv [dre_sw4 DreKampagne BEV {100 $print:BEV_VOODOO $print:BEV_KNOCKER $print:BEV_BRAIN $print:BEV_VAMPYR} $own]; if {$dre_bv != 100} { set popsoll [expr {$popsoll * $dre_bv / 100.0}] } } } ;# DreKampagne
			set popfemales [hmax [gamestats numfemale $own] 1]
$end
