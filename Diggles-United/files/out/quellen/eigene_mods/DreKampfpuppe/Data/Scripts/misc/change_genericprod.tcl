// Diggles-RE eigener Mod DreKampfpuppe 1 (14.12.2026, eigener Code, Nutzerwunsch 14.12.)
$start
$replace
	proc add_prod_item item {
		def_attrib Bp$item 0 1 0
$with
	proc add_prod_item item {
		if {$item == "Kampfpuppe" || $item == "_Puppentraining"} { return } ;# DreKampfpuppe: Bp/At erst am Ende von fight.tcl (Spielstand-Nummern)
		def_attrib Bp$item 0 1 0
$end
$start
$replace
	def_attrib [get_class_name] 0 10000 0
$with
	if {[get_class_name] != "Kampfpuppe"} { def_attrib [get_class_name] 0 10000 0 } ;# DreKampfpuppe: Klassenzaehler erst am Ende von fight.tcl
$end
$start
$replace
			def_attrib Bp$itemtype 0 1 1
$with
			if {$itemtype != "_Puppentraining"} { def_attrib Bp$itemtype 0 1 1 } ;# DreKampfpuppe: erst am Ende von fight.tcl
$end
