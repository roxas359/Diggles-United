// Diggles-RE eigener Mod DreWaffenkammer 1 (29.11., eigener Code, Nutzerwunsch T2-17) - erzeugt von decomp/tools/waffenkammer_bauen.py
$start
$replace
		set own [get_owner this]
		enable_digbrushes $own
$with
		set own [get_owner this]
		enable_digbrushes $own
		;# DreWaffenkammer (Diggles-RE): stehende Werkstaetten bringen ihre Produkt-Plaetze aus dem Spielstand mit -> fehlende (neue Waffen) nachbauen,
		;# hoechstens alle 60 s, nur ruhende Werkstaetten (kein Arbeiter); Auftragszahlen vorher merken und danach zuruecksetzen.
		global dre_wk_pt
		if {[llength [info commands dre_prodplaetze]] && (![info exists dre_wk_pt] || [gettime] - $dre_wk_pt > 60 || [gettime] < $dre_wk_pt)} {
			set dre_wk_pt [gettime]
			catch { foreach dre_o [lnand 0 [obj_query 0 -class {Hauklotz Steinmetz Schmiede Waffenschmiede Waffenfabrik Kristallschmiede Saegewerk Schreinerei Labor Tempel} -owner $own -limit 200]] {
				if {[get_boxed $dre_o]} continue
				set dre_w 0; catch { set dre_w [obj_eval $dre_o {set current_worker}] }; if {$dre_w != 0} continue
				set dre_z {}; catch { foreach dre_i [get_prod_slot_list $dre_o] { lappend dre_z $dre_i [get_prod_slot_cnt $dre_o $dre_i] } }
				set dre_r [dre_prodplaetze $dre_o]
				if {[lindex $dre_r 0] == "neu"} { foreach {dre_i dre_c} $dre_z { catch { set_prod_slot_cnt $dre_o $dre_i $dre_c } }; catch { dre_log "DreWaffenkammer: Werkstatt $dre_o ([get_objclass $dre_o]) Plaetze $dre_r" } }
			} }
		}
$end
