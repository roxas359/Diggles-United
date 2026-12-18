$if:BUECHER_NACH_FERTIGKEIT
$start
$replace
	set slotidx [call_method $current_workplace find_slot_for_storing [get_objclass $next_item]]
$with
	if {[get_objclass $next_item] == "Schatzbuch" && [check_method [get_objclass $current_workplace] dre_buch_fach]} { set slotidx [call_method $current_workplace dre_buch_fach $next_item] } else { set slotidx [call_method $current_workplace find_slot_for_storing [get_objclass $next_item]] }   ;# DreLager 1.1: Buch nach Fertigkeit
$end
$ifend
