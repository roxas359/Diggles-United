// Diggles-RE eigener Mod DreGrenzstein 1 (29.11., eigener Code; Nutzerwunsch 29.11.): Sichtweite des Grenzsteins einstellbar.
// techtreetunes.tcl Abschnitt "Grenzstein": tttfow_x/y (Original 24). genericprod.tcl setzt set_fogofwar this $tttfow_x $tttfow_y beim Aufstellen (unpackfrombox)
// und im Init jedes Produktionsobjekts (auch beim Laden), also wirkt der Wert auch fuer schon stehende Grenzsteine.
$start
$replace
		set tttpreinv_Grenzstein			{}
		set tttfow_x						24
		set tttfow_y                        24
$with
		set tttpreinv_Grenzstein			{}
$if:!DURCH_FELS
		set tttfow_x						$print:SICHTWEITE ;# DreGrenzstein
		set tttfow_y                        $print:SICHTWEITE
$ifend
$if:DURCH_FELS
		set tttfow_x						[expr {-$print:SICHTWEITE / 2}] ;# DreGrenzstein 1.1: negativ = Kasten ohne Sichtlinie (durch Fels), Engine 0x57f5c0
		set tttfow_y                        $tttfow_x
$ifend
$end
