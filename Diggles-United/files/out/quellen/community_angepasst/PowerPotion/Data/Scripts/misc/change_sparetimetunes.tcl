$start
$before
"Pilzschnaps"
$put
"Powerpotion" {
		set stt_Powerpotion_reaction					[list [list atr_Mood [expr {$print:LAUNE/100.0}]] [list atr_Nutrition [expr {$print:NAHRUNG/100.0}]] [list atr_Alertness [expr {$print:WACHHEIT/100.0}]] [list atr_Hitpoints [expr {$print:GESUNDHEIT/100.0}]]] ;# Diggles-RE: Wirkung einstellbar
	}
	
$end