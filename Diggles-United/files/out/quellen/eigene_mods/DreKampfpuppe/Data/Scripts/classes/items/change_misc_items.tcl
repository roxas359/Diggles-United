// Diggles-RE eigener Mod DreKampfpuppe 1 (14.12.2026, eigener Code, Nutzerwunsch 14.12.)
$start
$before
		set_attrib this PilzAge 1
		action this anim goldkiste.oeffnen
$put
		catch {call scripts/misc/dre_kampfpuppe.tcl; dre_kp_tonne} ;# DreKampfpuppe: selten eine Kampfpuppe dazu

$end
$start
$before
		set_attrib this PilzAge 1
		set cpos [get_pos this]
$put
		catch {call scripts/misc/dre_kampfpuppe.tcl; dre_kp_tonne} ;# DreKampfpuppe: selten eine Kampfpuppe dazu

$end
