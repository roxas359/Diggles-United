// Diggles-RE eigener Mod DreKampfpuppe 1 (14.12.2026, eigener Code, Nutzerwunsch 14.12.)
$start
$after
		set tttpreinv_Schmiede				{Schild}
$put

		if {[string is true -strict "$print:BAUBAR"]} { lappend tttitems_Schmiede Kampfpuppe } ;# DreKampfpuppe: nach der Original-Liste (Bp/At legt fight.tcl am Ende an); Einstellung BAUBAR (In der Schmiede baubar)
$end
$start
$before
	"Grenzstein" {
$put
	"Kampfpuppe" {
		;# DreKampfpuppe (Diggles-RE): in der Schmiede fuer 4 Pilzstaemme, 1 Pilzhut, 2 Steine (Nutzer 14.12.), ohne Erfindung
		set tttmaterial_Kampfpuppe			{Pilzstamm Pilzstamm Pilzstamm Pilzstamm Pilzhut Stein Stein}
		set tttinvent_Kampfpuppe			{}
		set tttgain_Kampfpuppe				{{exp_Holz 0.02}}
		set tttinfluence_Kampfpuppe			{{exp_Holz 0.3} {exp_Kampf 0.1}}
		set tttitems_Kampfpuppe				{_Puppentraining}
		set tttpreinv_Kampfpuppe			{_Puppentraining}
		set tttfow_x						8
		set tttfow_y						8
	}
	"_Puppentraining" {
		set tttmaterial__Puppentraining		{}
		set tttinvent__Puppentraining		{}
		set tttgain__Puppentraining			{}
		set tttinfluence__Puppentraining	{}
	}

$end
