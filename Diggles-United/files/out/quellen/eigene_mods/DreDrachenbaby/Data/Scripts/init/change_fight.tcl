$start
$replace
fight_action	DBBeat1	$DrB 	kungfu 	beat 	usd		flrb 	0		stehen_beissen				1.0
$with
fight_action	DBBeat1	$DrB 	kungfu 	beat 	usd		flrb 	0		stehen_beissen				[expr {$print:BISS_STAERKE / 100.0}]	;# DreDrachenbaby: Biss-Staerke einstellbar (Original 1.0)
$end

$start
$replace
def_hp_ratio Drachenbaby	all 	2.5 	0.0		;# Drachenbaby
$with
def_hp_ratio Drachenbaby	all 	2.5 	[expr {$print:FLUCHT_LP / 100.0}]		;# Drachenbaby (DreDrachenbaby: Fluchtschwelle einstellbar, Original 0.0 = nie)
$end
