// Diggles-RE eigener Mod DreWaffenkammer 1 (29.11., eigener Code, Nutzerwunsch T2-17) - erzeugt von decomp/tools/waffenkammer_bauen.py
$start
$replace
	set itemlst [call_method_static [get_class_name] prod_items]
	set firstitem [lindex $itemlst 0]
	foreach itemtype $itemlst {
		add_prod_item $itemtype
	}
$with
	set itemlst [call_method_static [get_class_name] prod_items]
	;# DreWaffenkammer (Diggles-RE): Attribute (Bp/At, Bp des ersten Items) weiter nach der ORIGINAL-Liste der Werkstatt anlegen -> Nummern wie bisher;
	;# neue Items bekommen ihre Attribute am Ende von fight.tcl.
	set dre_wk_al $itemlst; catch { set dre_wk_al [set ::dre_wk_orig_[get_class_name]] }
	set firstitem [lindex $dre_wk_al 0]
	foreach itemtype $dre_wk_al {
		add_prod_item $itemtype
	}
$end
