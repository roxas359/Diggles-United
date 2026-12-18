// Diggles-RE eigener Mod DreKampfpuppe 1.2 (14.12.2026, eigener Code, Plan 1414 E5)
$start
$replace
		if { [call_method $attack_item check_first_strike [get_ref this]] == 0 } {
$with
		if {$ecname == "Kampfpuppe"} { catch { set_attackinprogress $attack_item 0 } } ;# DreKampfpuppe 1.2: Merker "steckt im Kampf" der Puppe beim Angreifer loesen (Mehrspieler: check_first_strike laeuft per RPC beim steuernden PC, die eigene Kopie blieb gesperrt)
		if { [call_method $attack_item check_first_strike [get_ref this]] == 0 } {
$end
