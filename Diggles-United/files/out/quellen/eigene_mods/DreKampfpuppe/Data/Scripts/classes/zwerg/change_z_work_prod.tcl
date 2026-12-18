// Diggles-RE eigener Mod DreKampfpuppe 1 (14.12.2026, eigener Code, Nutzerwunsch 14.12.)
$start
$before
proc prod_Dojo_anfaenger {item } {
$put
;# DreKampfpuppe (Diggles-RE): Trainingsrunde an der Kampfpuppe (Arbeit in scripts/misc/dre_kampfpuppe.tcl, bei Bedarf geladen)
proc prod_dre_puppe {puppe} {
	if {![llength [info commands dre_kp_training]]} { call scripts/misc/dre_kampfpuppe.tcl }
	return [dre_kp_training $puppe]
}

$end
