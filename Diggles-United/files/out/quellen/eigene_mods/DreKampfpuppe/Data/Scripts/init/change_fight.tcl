// Diggles-RE eigener Mod DreKampfpuppe 1 (14.12.2026, eigener Code, Nutzerwunsch 14.12.)
$start
$after
def_hp_ratio Spinne			all 	1.5		0.0		;# Spinne war 1.0
$put

;# DreKampfpuppe (Diggles-RE): Attribute der Kampfpuppe erst hier, ganz am Ende der Init (nach classinit.tcl und allen Attributen von
;# fight.tcl/DreWaffenkammer) - ihre neuen Spielstand-Attribute (Kampfpuppe, Bp_Puppentraining, At_Puppentraining, BpKampfpuppe,
;# AtKampfpuppe) bekommen die letzten Nummern und verschieben keine frueheren. BpKampfpuppe Standard 1 = sofort baubar.
def_attrib Kampfpuppe 0 10000 0
def_attrib Bp_Puppentraining 0 1 0
def_attrib At_Puppentraining 0 1 0
def_attrib Bp_Puppentraining 0 1 1
def_attrib BpKampfpuppe 0 1 1
def_attrib AtKampfpuppe 0 1 0
for {set dre_kp_i 0} {$dre_kp_i < 8} {incr dre_kp_i} { catch { set_owner_attrib $dre_kp_i BpKampfpuppe 1; set_owner_attrib $dre_kp_i Bp_Puppentraining 1 } }
$end
