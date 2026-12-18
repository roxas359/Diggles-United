// Diggles-RE eigener Mod DreLaune: Laune-Gewinn aus Gespraechen/Beschaeftigung = Wert x (1 - Stufe) -> bei hoher Stufe
// fast null, ab Stufe 1 (mit ChangeGameSettings moeglich) sogar negativ. Stufe fuer diese Rechnung hoechstens GESPRAECH_STUFE_MAX/100.
$start
$replace
	set reduce [expr {$value*(1.0-$civ_state)}]
$with
	set reduce [expr {$value*(1.0-($civ_state < $print:GESPRAECH_STUFE_MAX/100.0 ? $civ_state : $print:GESPRAECH_STUFE_MAX/100.0))}] ;# DreLaune
$end
