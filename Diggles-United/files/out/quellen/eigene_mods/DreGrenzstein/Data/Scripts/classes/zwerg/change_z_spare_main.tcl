// Diggles-RE eigener Mod DreGrenzstein 1.1 (29.11.): Nach dem Laden stellt der Spielstand bei schon stehenden Grenzsteinen die alte Sichtweite
// wieder her (Engine obj+0x364 und tttfow_x/y; Zeitgeber aus obj_init ersetzt der Spielstand). Darum prueft jeder eigene Zwerg hoechstens alle
// 60 s die Grenzsteine seines Volks und setzt nur bei Abweichung die eingestellte Sichtweite (dre_sicht = Huellen-Befehl, sonst nichts).
$start
$replace
		set own [get_owner this]
		enable_digbrushes $own
$with
		set own [get_owner this]
		enable_digbrushes $own
		global dre_gs_t
		if {![info exists dre_gs_t] || [gettime] - $dre_gs_t > 60 || [gettime] < $dre_gs_t} {
			set dre_gs_t [gettime]
$if:!DURCH_FELS
			set dre_gs_w $print:SICHTWEITE
$ifend
$if:DURCH_FELS
			set dre_gs_w [expr {-$print:SICHTWEITE / 2}]
$ifend
			catch { foreach dre_g [lnand 0 [obj_query 0 -class Grenzstein -owner $own]] { if {![get_boxed $dre_g] && ([catch {obj_eval $dre_g {set tttfow_x}} dre_v] || $dre_v != $dre_gs_w)} { set_fogofwar $dre_g $dre_gs_w $dre_gs_w; catch { obj_eval $dre_g [list set tttfow_x $dre_gs_w]; obj_eval $dre_g [list set tttfow_y $dre_gs_w] } } } }   ;# DreGrenzstein 1.1
		}
$end
