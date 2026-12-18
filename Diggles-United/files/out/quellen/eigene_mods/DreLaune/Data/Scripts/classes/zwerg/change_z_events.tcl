// Diggles-RE eigener Mod DreLaune: staendiger Laune-Abbau einstellbar (Arbeit/Ruhe) und Mindest-Laune
$start
$replace
			fincr sub_Mo -0.00012
$with
			fincr sub_Mo [expr {-0.00012 * $print:ABBAU_ARBEIT / 100.0}]
$end

$start
$replace
			fincr sub_Mo -0.00004
$with
			fincr sub_Mo [expr {-0.00004 * $print:ABBAU_RUHE / 100.0}]
$end

$start
$replace
		add_attrib this atr_Mood $sub_Mo
$with
		add_attrib this atr_Mood $sub_Mo
		if {[get_attrib this atr_Mood] < $print:MINDEST_LAUNE / 100.0} { set_attrib this atr_Mood [expr {$print:MINDEST_LAUNE / 100.0}] } ;# DreLaune
$end
