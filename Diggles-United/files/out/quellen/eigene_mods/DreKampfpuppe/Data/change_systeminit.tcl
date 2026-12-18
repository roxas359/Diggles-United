// Diggles-RE eigener Mod DreKampfpuppe 1 (14.12.2026, eigener Code, Nutzerwunsch 14.12.)
$start
$before
call scripts/init/makettree.tcl
$put
;# DreKampfpuppe (Diggles-RE): Klasse VOR dem Techtree anlegen (makettree.tcl/init_techtree brauchen sie als Schmiede-Erzeugnis;
;# sonst "unknown class Kampfpuppe" und die Initialisierung brach ab). Ihre Spielstand-Attribute legt erst das Ende von fight.tcl an.
if {[catch { call scripts/classes/dre/kampfpuppe.tcl } dre_kp_f]} { log "DreKampfpuppe: Klasse nicht angelegt: $dre_kp_f" }

$end
