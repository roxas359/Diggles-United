// Diggles-RE eigener Mod DreWaffenkammer 1 (29.11., eigener Code, Nutzerwunsch T2-17) - erzeugt von decomp/tools/waffenkammer_bauen.py
$start
$replace
proc Xmal {item count} { set ret "$item"; for {set i 1} {$i < $count} {incr i} {set ret "$ret $item"}; return $ret }
$with
proc Xmal {item count} { set ret "$item"; for {set i 1} {$i < $count} {incr i} {set ret "$ret $item"}; return $ret }
;# DreWaffenkammer (Diggles-RE): eingeschaltete Waffen/Ausruestung mit Gebaeude-Nummer (Einstellungen), einmal je Interpreter
if {![info exists ::dre_wk_an]} {
	set ::dre_wk_an {}
$if:AN_STEINSCHLEUDER
	lappend ::dre_wk_an Steinschleuder $print:GEB_STEINSCHLEUDER
$ifend
$if:AN_PFEILUNDBOGEN
	lappend ::dre_wk_an PfeilUndBogen $print:GEB_PFEILUNDBOGEN
$ifend
$if:AN_BUECHSE
	lappend ::dre_wk_an Buechse $print:GEB_BUECHSE
$ifend
$if:AN_KEULE
	lappend ::dre_wk_an Keule $print:GEB_KEULE
$ifend
$if:AN_DOLCH_2
	lappend ::dre_wk_an Dolch_2 $print:GEB_DOLCH_2
$ifend
$if:AN_AXT_1
	lappend ::dre_wk_an Axt_1 $print:GEB_AXT_1
$ifend
$if:AN_SCHWERT_1
	lappend ::dre_wk_an Schwert_1 $print:GEB_SCHWERT_1
$ifend
$if:AN_AXT_UNQ_1
	lappend ::dre_wk_an Axt_unq_1 $print:GEB_AXT_UNQ_1
$ifend
$if:AN_DOLCH_1
	lappend ::dre_wk_an Dolch_1 $print:GEB_DOLCH_1
$ifend
$if:AN_SCHWERT
	lappend ::dre_wk_an Schwert $print:GEB_SCHWERT
$ifend
$if:AN_AXT_3
	lappend ::dre_wk_an Axt_3 $print:GEB_AXT_3
$ifend
$if:AN_STREITKOLBEN
	lappend ::dre_wk_an Streitkolben $print:GEB_STREITKOLBEN
$ifend
$if:AN_KRUMSAEBEL
	lappend ::dre_wk_an Krumsaebel $print:GEB_KRUMSAEBEL
$ifend
$if:AN_SCHWERT_4
	lappend ::dre_wk_an Schwert_4 $print:GEB_SCHWERT_4
$ifend
$if:AN_AXT_UNQ_3
	lappend ::dre_wk_an Axt_unq_3 $print:GEB_AXT_UNQ_3
$ifend
$if:AN_LANZE_1
	lappend ::dre_wk_an Lanze_1 $print:GEB_LANZE_1
$ifend
$if:AN_STREITAXT
	lappend ::dre_wk_an Streitaxt $print:GEB_STREITAXT
$ifend
$if:AN_SCHWERT_2
	lappend ::dre_wk_an Schwert_2 $print:GEB_SCHWERT_2
$ifend
$if:AN_AXT_2
	lappend ::dre_wk_an Axt_2 $print:GEB_AXT_2
$ifend
$if:AN_LANZE_2
	lappend ::dre_wk_an Lanze_2 $print:GEB_LANZE_2
$ifend
$if:AN_AXT_UNQ_2
	lappend ::dre_wk_an Axt_unq_2 $print:GEB_AXT_UNQ_2
$ifend
$if:AN_SCHWERT_3
	lappend ::dre_wk_an Schwert_3 $print:GEB_SCHWERT_3
$ifend
$if:AN_LICHTSCHWERT
	lappend ::dre_wk_an Lichtschwert $print:GEB_LICHTSCHWERT
$ifend
$if:AN_AXT_4
	lappend ::dre_wk_an Axt_4 $print:GEB_AXT_4
$ifend
$if:AN_HELLEBARDE
	lappend ::dre_wk_an Hellebarde $print:GEB_HELLEBARDE
$ifend
$if:AN_AXT_UNQ_4
	lappend ::dre_wk_an Axt_unq_4 $print:GEB_AXT_UNQ_4
$ifend
$if:AN_ZAUBERSTAB
	lappend ::dre_wk_an Zauberstab $print:GEB_ZAUBERSTAB
$ifend
$if:AN_SCHILD
	lappend ::dre_wk_an Schild $print:GEB_SCHILD
$ifend
$if:AN_TROLLSCHILD_1
	lappend ::dre_wk_an Trollschild_1 $print:GEB_TROLLSCHILD_1
$ifend
$if:AN_SCHILD_1
	lappend ::dre_wk_an Schild_1 $print:GEB_SCHILD_1
$ifend
$if:AN_SCHILD_2
	lappend ::dre_wk_an Schild_2 $print:GEB_SCHILD_2
$ifend
$if:AN_METALLSCHILD
	lappend ::dre_wk_an Metallschild $print:GEB_METALLSCHILD
$ifend
$if:AN_SCHILD_3
	lappend ::dre_wk_an Schild_3 $print:GEB_SCHILD_3
$ifend
$if:AN_TROLLSCHILD_2
	lappend ::dre_wk_an Trollschild_2 $print:GEB_TROLLSCHILD_2
$ifend
$if:AN_KRISTALLSCHILD
	lappend ::dre_wk_an Kristallschild $print:GEB_KRISTALLSCHILD
$ifend
$if:AN_SCHILD_UNQ_1
	lappend ::dre_wk_an Schild_unq_1 $print:GEB_SCHILD_UNQ_1
$ifend
$if:AN_SCHILD_UNQ_2
	lappend ::dre_wk_an Schild_unq_2 $print:GEB_SCHILD_UNQ_2
$ifend
$if:AN_TROLLSCHILD_3
	lappend ::dre_wk_an Trollschild_3 $print:GEB_TROLLSCHILD_3
$ifend
$if:AN_DRACHENSCHUPPE
	lappend ::dre_wk_an Drachenschuppe $print:GEB_DRACHENSCHUPPE
$ifend
$if:AN_AMULETT_1
	lappend ::dre_wk_an Amulett_1 $print:GEB_AMULETT_1
$ifend
$if:AN_AMULETT_2
	lappend ::dre_wk_an Amulett_2 $print:GEB_AMULETT_2
$ifend
$if:AN_AMULETT_3
	lappend ::dre_wk_an Amulett_3 $print:GEB_AMULETT_3
$ifend
$if:AN_HAMSTERKARREN
	lappend ::dre_wk_an Hamsterkarren $print:GEB_HAMSTERKARREN
$ifend
$if:AN_MP5
	lappend ::dre_wk_an MP5 $print:GEB_MP5
$ifend
$if:AN_DUALS
	lappend ::dre_wk_an Duals $print:GEB_DUALS
$ifend
$if:AN_M4
	lappend ::dre_wk_an M4 $print:GEB_M4
$ifend
$if:AN_DEAGLE
	lappend ::dre_wk_an Deagle $print:GEB_DEAGLE
$ifend
$if:AN_AK47
	lappend ::dre_wk_an AK47 $print:GEB_AK47
$ifend
$if:AN_M3_SUPER_90
	lappend ::dre_wk_an M3_super_90 $print:GEB_M3_SUPER_90
$ifend
$if:AN_PARA
	lappend ::dre_wk_an Para $print:GEB_PARA
$ifend
$if:AN_AWP
	lappend ::dre_wk_an Awp $print:GEB_AWP
$ifend
}
$end
$start
$replace
		set tttpreinv_Hauklotz				{Leiter}
$with
		;# DreWaffenkammer (Diggles-RE): Werkstatt Hauklotz (Nr 1) - abgewaehlte/verlegte verwaltete Items heraus, eingeschaltete neue hinten an
		set ::dre_wk_orig_Hauklotz $tttitems_Hauklotz
		foreach dre_i {Steinschleuder PfeilUndBogen Buechse Keule Dolch_2 Axt_1 Schwert_1 Axt_unq_1 Dolch_1 Schwert Axt_3 Streitkolben Krumsaebel Schwert_4 Axt_unq_3 Lanze_1 Streitaxt Schwert_2 Axt_2 Lanze_2 Axt_unq_2 Schwert_3 Lichtschwert Axt_4 Hellebarde Axt_unq_4 Zauberstab Schild Trollschild_1 Schild_1 Schild_2 Metallschild Schild_3 Trollschild_2 Kristallschild Schild_unq_1 Schild_unq_2 Trollschild_3 Drachenschuppe Amulett_1 Amulett_2 Amulett_3 Hamsterkarren MP5 Duals M4 Deagle AK47 M3_super_90 Para Awp} { set dre_g 0; set dre_q [lsearch -exact $::dre_wk_an $dre_i]; if {$dre_q >= 0} { set dre_g [lindex $::dre_wk_an [expr {$dre_q + 1}]] }; set dre_p [lsearch -exact $tttitems_Hauklotz $dre_i]; if {$dre_p >= 0 && $dre_g != 1} { set tttitems_Hauklotz [lreplace $tttitems_Hauklotz $dre_p $dre_p] } elseif {$dre_p < 0 && $dre_g == 1} { lappend tttitems_Hauklotz $dre_i } }
		set tttpreinv_Hauklotz				{Leiter}
$end
$start
$replace
		set tttpreinv_Steinmetz				{Grenzstein}
$with
		;# DreWaffenkammer (Diggles-RE): Werkstatt Steinmetz (Nr 2) - abgewaehlte/verlegte verwaltete Items heraus, eingeschaltete neue hinten an
		set ::dre_wk_orig_Steinmetz $tttitems_Steinmetz
		foreach dre_i {Steinschleuder PfeilUndBogen Buechse Keule Dolch_2 Axt_1 Schwert_1 Axt_unq_1 Dolch_1 Schwert Axt_3 Streitkolben Krumsaebel Schwert_4 Axt_unq_3 Lanze_1 Streitaxt Schwert_2 Axt_2 Lanze_2 Axt_unq_2 Schwert_3 Lichtschwert Axt_4 Hellebarde Axt_unq_4 Zauberstab Schild Trollschild_1 Schild_1 Schild_2 Metallschild Schild_3 Trollschild_2 Kristallschild Schild_unq_1 Schild_unq_2 Trollschild_3 Drachenschuppe Amulett_1 Amulett_2 Amulett_3 Hamsterkarren MP5 Duals M4 Deagle AK47 M3_super_90 Para Awp} { set dre_g 0; set dre_q [lsearch -exact $::dre_wk_an $dre_i]; if {$dre_q >= 0} { set dre_g [lindex $::dre_wk_an [expr {$dre_q + 1}]] }; set dre_p [lsearch -exact $tttitems_Steinmetz $dre_i]; if {$dre_p >= 0 && $dre_g != 2} { set tttitems_Steinmetz [lreplace $tttitems_Steinmetz $dre_p $dre_p] } elseif {$dre_p < 0 && $dre_g == 2} { lappend tttitems_Steinmetz $dre_i } }
		set tttpreinv_Steinmetz				{Grenzstein}
$end
$start
$replace
		set tttpreinv_Schmiede				{Schild}
$with
		;# DreWaffenkammer (Diggles-RE): Werkstatt Schmiede (Nr 3) - abgewaehlte/verlegte verwaltete Items heraus, eingeschaltete neue hinten an
		set ::dre_wk_orig_Schmiede $tttitems_Schmiede
		foreach dre_i {Steinschleuder PfeilUndBogen Buechse Keule Dolch_2 Axt_1 Schwert_1 Axt_unq_1 Dolch_1 Schwert Axt_3 Streitkolben Krumsaebel Schwert_4 Axt_unq_3 Lanze_1 Streitaxt Schwert_2 Axt_2 Lanze_2 Axt_unq_2 Schwert_3 Lichtschwert Axt_4 Hellebarde Axt_unq_4 Zauberstab Schild Trollschild_1 Schild_1 Schild_2 Metallschild Schild_3 Trollschild_2 Kristallschild Schild_unq_1 Schild_unq_2 Trollschild_3 Drachenschuppe Amulett_1 Amulett_2 Amulett_3 Hamsterkarren MP5 Duals M4 Deagle AK47 M3_super_90 Para Awp} { set dre_g 0; set dre_q [lsearch -exact $::dre_wk_an $dre_i]; if {$dre_q >= 0} { set dre_g [lindex $::dre_wk_an [expr {$dre_q + 1}]] }; set dre_p [lsearch -exact $tttitems_Schmiede $dre_i]; if {$dre_p >= 0 && $dre_g != 3} { set tttitems_Schmiede [lreplace $tttitems_Schmiede $dre_p $dre_p] } elseif {$dre_p < 0 && $dre_g == 3} { lappend tttitems_Schmiede $dre_i } }
		set tttpreinv_Schmiede				{Schild}
$end
$start
$replace
		set tttpreinv_Waffenschmiede		{Schwert}
$with
		;# DreWaffenkammer (Diggles-RE): Werkstatt Waffenschmiede (Nr 4) - abgewaehlte/verlegte verwaltete Items heraus, eingeschaltete neue hinten an
		set ::dre_wk_orig_Waffenschmiede $tttitems_Waffenschmiede
		foreach dre_i {Steinschleuder PfeilUndBogen Buechse Keule Dolch_2 Axt_1 Schwert_1 Axt_unq_1 Dolch_1 Schwert Axt_3 Streitkolben Krumsaebel Schwert_4 Axt_unq_3 Lanze_1 Streitaxt Schwert_2 Axt_2 Lanze_2 Axt_unq_2 Schwert_3 Lichtschwert Axt_4 Hellebarde Axt_unq_4 Zauberstab Schild Trollschild_1 Schild_1 Schild_2 Metallschild Schild_3 Trollschild_2 Kristallschild Schild_unq_1 Schild_unq_2 Trollschild_3 Drachenschuppe Amulett_1 Amulett_2 Amulett_3 Hamsterkarren MP5 Duals M4 Deagle AK47 M3_super_90 Para Awp} { set dre_g 0; set dre_q [lsearch -exact $::dre_wk_an $dre_i]; if {$dre_q >= 0} { set dre_g [lindex $::dre_wk_an [expr {$dre_q + 1}]] }; set dre_p [lsearch -exact $tttitems_Waffenschmiede $dre_i]; if {$dre_p >= 0 && $dre_g != 4} { set tttitems_Waffenschmiede [lreplace $tttitems_Waffenschmiede $dre_p $dre_p] } elseif {$dre_p < 0 && $dre_g == 4} { lappend tttitems_Waffenschmiede $dre_i } }
		set tttpreinv_Waffenschmiede		{Schwert}
$end
$start
$replace
		set tttpreinv_Waffenfabrik			{Buechse}
$with
		;# DreWaffenkammer (Diggles-RE): Werkstatt Waffenfabrik (Nr 5) - abgewaehlte/verlegte verwaltete Items heraus, eingeschaltete neue hinten an
		set ::dre_wk_orig_Waffenfabrik $tttitems_Waffenfabrik
		foreach dre_i {Steinschleuder PfeilUndBogen Buechse Keule Dolch_2 Axt_1 Schwert_1 Axt_unq_1 Dolch_1 Schwert Axt_3 Streitkolben Krumsaebel Schwert_4 Axt_unq_3 Lanze_1 Streitaxt Schwert_2 Axt_2 Lanze_2 Axt_unq_2 Schwert_3 Lichtschwert Axt_4 Hellebarde Axt_unq_4 Zauberstab Schild Trollschild_1 Schild_1 Schild_2 Metallschild Schild_3 Trollschild_2 Kristallschild Schild_unq_1 Schild_unq_2 Trollschild_3 Drachenschuppe Amulett_1 Amulett_2 Amulett_3 Hamsterkarren MP5 Duals M4 Deagle AK47 M3_super_90 Para Awp} { set dre_g 0; set dre_q [lsearch -exact $::dre_wk_an $dre_i]; if {$dre_q >= 0} { set dre_g [lindex $::dre_wk_an [expr {$dre_q + 1}]] }; set dre_p [lsearch -exact $tttitems_Waffenfabrik $dre_i]; if {$dre_p >= 0 && $dre_g != 5} { set tttitems_Waffenfabrik [lreplace $tttitems_Waffenfabrik $dre_p $dre_p] } elseif {$dre_p < 0 && $dre_g == 5} { lappend tttitems_Waffenfabrik $dre_i } }
		set tttpreinv_Waffenfabrik			{Buechse}
$end
$start
$replace
		set tttpreinv_Kristallschmiede		{Kristalltuer}
$with
		;# DreWaffenkammer (Diggles-RE): Werkstatt Kristallschmiede (Nr 6) - abgewaehlte/verlegte verwaltete Items heraus, eingeschaltete neue hinten an
		set ::dre_wk_orig_Kristallschmiede $tttitems_Kristallschmiede
		foreach dre_i {Steinschleuder PfeilUndBogen Buechse Keule Dolch_2 Axt_1 Schwert_1 Axt_unq_1 Dolch_1 Schwert Axt_3 Streitkolben Krumsaebel Schwert_4 Axt_unq_3 Lanze_1 Streitaxt Schwert_2 Axt_2 Lanze_2 Axt_unq_2 Schwert_3 Lichtschwert Axt_4 Hellebarde Axt_unq_4 Zauberstab Schild Trollschild_1 Schild_1 Schild_2 Metallschild Schild_3 Trollschild_2 Kristallschild Schild_unq_1 Schild_unq_2 Trollschild_3 Drachenschuppe Amulett_1 Amulett_2 Amulett_3 Hamsterkarren MP5 Duals M4 Deagle AK47 M3_super_90 Para Awp} { set dre_g 0; set dre_q [lsearch -exact $::dre_wk_an $dre_i]; if {$dre_q >= 0} { set dre_g [lindex $::dre_wk_an [expr {$dre_q + 1}]] }; set dre_p [lsearch -exact $tttitems_Kristallschmiede $dre_i]; if {$dre_p >= 0 && $dre_g != 6} { set tttitems_Kristallschmiede [lreplace $tttitems_Kristallschmiede $dre_p $dre_p] } elseif {$dre_p < 0 && $dre_g == 6} { lappend tttitems_Kristallschmiede $dre_i } }
		set tttpreinv_Kristallschmiede		{Kristalltuer}
$end
$start
$replace
		set tttpreinv_Saegewerk				{Wasserrad}
$with
		;# DreWaffenkammer (Diggles-RE): Werkstatt Saegewerk (Nr 7) - abgewaehlte/verlegte verwaltete Items heraus, eingeschaltete neue hinten an
		set ::dre_wk_orig_Saegewerk $tttitems_Saegewerk
		foreach dre_i {Steinschleuder PfeilUndBogen Buechse Keule Dolch_2 Axt_1 Schwert_1 Axt_unq_1 Dolch_1 Schwert Axt_3 Streitkolben Krumsaebel Schwert_4 Axt_unq_3 Lanze_1 Streitaxt Schwert_2 Axt_2 Lanze_2 Axt_unq_2 Schwert_3 Lichtschwert Axt_4 Hellebarde Axt_unq_4 Zauberstab Schild Trollschild_1 Schild_1 Schild_2 Metallschild Schild_3 Trollschild_2 Kristallschild Schild_unq_1 Schild_unq_2 Trollschild_3 Drachenschuppe Amulett_1 Amulett_2 Amulett_3 Hamsterkarren MP5 Duals M4 Deagle AK47 M3_super_90 Para Awp} { set dre_g 0; set dre_q [lsearch -exact $::dre_wk_an $dre_i]; if {$dre_q >= 0} { set dre_g [lindex $::dre_wk_an [expr {$dre_q + 1}]] }; set dre_p [lsearch -exact $tttitems_Saegewerk $dre_i]; if {$dre_p >= 0 && $dre_g != 7} { set tttitems_Saegewerk [lreplace $tttitems_Saegewerk $dre_p $dre_p] } elseif {$dre_p < 0 && $dre_g == 7} { lappend tttitems_Saegewerk $dre_i } }
		set tttpreinv_Saegewerk				{Wasserrad}
$end
$start
$replace
		set tttpreinv_Schreinerei			{Laufrad}
$with
		;# DreWaffenkammer (Diggles-RE): Werkstatt Schreinerei (Nr 8) - abgewaehlte/verlegte verwaltete Items heraus, eingeschaltete neue hinten an
		set ::dre_wk_orig_Schreinerei $tttitems_Schreinerei
		foreach dre_i {Steinschleuder PfeilUndBogen Buechse Keule Dolch_2 Axt_1 Schwert_1 Axt_unq_1 Dolch_1 Schwert Axt_3 Streitkolben Krumsaebel Schwert_4 Axt_unq_3 Lanze_1 Streitaxt Schwert_2 Axt_2 Lanze_2 Axt_unq_2 Schwert_3 Lichtschwert Axt_4 Hellebarde Axt_unq_4 Zauberstab Schild Trollschild_1 Schild_1 Schild_2 Metallschild Schild_3 Trollschild_2 Kristallschild Schild_unq_1 Schild_unq_2 Trollschild_3 Drachenschuppe Amulett_1 Amulett_2 Amulett_3 Hamsterkarren MP5 Duals M4 Deagle AK47 M3_super_90 Para Awp} { set dre_g 0; set dre_q [lsearch -exact $::dre_wk_an $dre_i]; if {$dre_q >= 0} { set dre_g [lindex $::dre_wk_an [expr {$dre_q + 1}]] }; set dre_p [lsearch -exact $tttitems_Schreinerei $dre_i]; if {$dre_p >= 0 && $dre_g != 8} { set tttitems_Schreinerei [lreplace $tttitems_Schreinerei $dre_p $dre_p] } elseif {$dre_p < 0 && $dre_g == 8} { lappend tttitems_Schreinerei $dre_i } }
		set tttpreinv_Schreinerei			{Laufrad}
$end
$start
$replace
		set tttpreinv_Labor					{Pilzschnaps}
$with
		;# DreWaffenkammer (Diggles-RE): Werkstatt Labor (Nr 9) - abgewaehlte/verlegte verwaltete Items heraus, eingeschaltete neue hinten an
		set ::dre_wk_orig_Labor $tttitems_Labor
		foreach dre_i {Steinschleuder PfeilUndBogen Buechse Keule Dolch_2 Axt_1 Schwert_1 Axt_unq_1 Dolch_1 Schwert Axt_3 Streitkolben Krumsaebel Schwert_4 Axt_unq_3 Lanze_1 Streitaxt Schwert_2 Axt_2 Lanze_2 Axt_unq_2 Schwert_3 Lichtschwert Axt_4 Hellebarde Axt_unq_4 Zauberstab Schild Trollschild_1 Schild_1 Schild_2 Metallschild Schild_3 Trollschild_2 Kristallschild Schild_unq_1 Schild_unq_2 Trollschild_3 Drachenschuppe Amulett_1 Amulett_2 Amulett_3 Hamsterkarren MP5 Duals M4 Deagle AK47 M3_super_90 Para Awp} { set dre_g 0; set dre_q [lsearch -exact $::dre_wk_an $dre_i]; if {$dre_q >= 0} { set dre_g [lindex $::dre_wk_an [expr {$dre_q + 1}]] }; set dre_p [lsearch -exact $tttitems_Labor $dre_i]; if {$dre_p >= 0 && $dre_g != 9} { set tttitems_Labor [lreplace $tttitems_Labor $dre_p $dre_p] } elseif {$dre_p < 0 && $dre_g == 9} { lappend tttitems_Labor $dre_i } }
		set tttpreinv_Labor					{Pilzschnaps}
$end
$start
$replace
		set tttpreinv_Tempel				{Unsichtbarkeitstrank}
$with
		;# DreWaffenkammer (Diggles-RE): Werkstatt Tempel (Nr 10) - abgewaehlte/verlegte verwaltete Items heraus, eingeschaltete neue hinten an
		set ::dre_wk_orig_Tempel $tttitems_Tempel
		foreach dre_i {Steinschleuder PfeilUndBogen Buechse Keule Dolch_2 Axt_1 Schwert_1 Axt_unq_1 Dolch_1 Schwert Axt_3 Streitkolben Krumsaebel Schwert_4 Axt_unq_3 Lanze_1 Streitaxt Schwert_2 Axt_2 Lanze_2 Axt_unq_2 Schwert_3 Lichtschwert Axt_4 Hellebarde Axt_unq_4 Zauberstab Schild Trollschild_1 Schild_1 Schild_2 Metallschild Schild_3 Trollschild_2 Kristallschild Schild_unq_1 Schild_unq_2 Trollschild_3 Drachenschuppe Amulett_1 Amulett_2 Amulett_3 Hamsterkarren MP5 Duals M4 Deagle AK47 M3_super_90 Para Awp} { set dre_g 0; set dre_q [lsearch -exact $::dre_wk_an $dre_i]; if {$dre_q >= 0} { set dre_g [lindex $::dre_wk_an [expr {$dre_q + 1}]] }; set dre_p [lsearch -exact $tttitems_Tempel $dre_i]; if {$dre_p >= 0 && $dre_g != 10} { set tttitems_Tempel [lreplace $tttitems_Tempel $dre_p $dre_p] } elseif {$dre_p < 0 && $dre_g == 10} { lappend tttitems_Tempel $dre_i } }
		set tttpreinv_Tempel				{Unsichtbarkeitstrank}
$end
$start
$replace
		set tttmaterial_Steinschleuder		{Pilzstamm Stein}
$with
		set tttmaterial_Steinschleuder {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_STEINSCHLEUDER Stein $print:MS_STEINSCHLEUDER Eisen $print:ME_STEINSCHLEUDER Kohle $print:MK_STEINSCHLEUDER Gold $print:MG_STEINSCHLEUDER Kristall $print:MX_STEINSCHLEUDER Hamster $print:MH_STEINSCHLEUDER} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Steinschleuder $dre_k } }   ;# DreWaffenkammer
$end
$start
$replace
		set tttmaterial_PfeilUndBogen		{Pilzstamm Pilzstamm Eisen}
$with
		set tttmaterial_PfeilUndBogen {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_PFEILUNDBOGEN Stein $print:MS_PFEILUNDBOGEN Eisen $print:ME_PFEILUNDBOGEN Kohle $print:MK_PFEILUNDBOGEN Gold $print:MG_PFEILUNDBOGEN Kristall $print:MX_PFEILUNDBOGEN Hamster $print:MH_PFEILUNDBOGEN} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_PfeilUndBogen $dre_k } }   ;# DreWaffenkammer
$end
$start
$replace
		set tttmaterial_Buechse				{Pilzstamm Eisen Eisen Eisen Kohle Kohle}
$with
		set tttmaterial_Buechse {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_BUECHSE Stein $print:MS_BUECHSE Eisen $print:ME_BUECHSE Kohle $print:MK_BUECHSE Gold $print:MG_BUECHSE Kristall $print:MX_BUECHSE Hamster $print:MH_BUECHSE} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Buechse $dre_k } }   ;# DreWaffenkammer
$end
$start
$replace
		set tttmaterial_Keule				{Pilzstamm Pilzstamm Stein}
$with
		set tttmaterial_Keule {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_KEULE Stein $print:MS_KEULE Eisen $print:ME_KEULE Kohle $print:MK_KEULE Gold $print:MG_KEULE Kristall $print:MX_KEULE Hamster $print:MH_KEULE} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Keule $dre_k } }   ;# DreWaffenkammer
$end
$start
$replace
		set tttmaterial_Schwert				{Kohle Eisen Kohle Eisen Eisen}
$with
		set tttmaterial_Schwert {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_SCHWERT Stein $print:MS_SCHWERT Eisen $print:ME_SCHWERT Kohle $print:MK_SCHWERT Gold $print:MG_SCHWERT Kristall $print:MX_SCHWERT Hamster $print:MH_SCHWERT} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Schwert $dre_k } }   ;# DreWaffenkammer
$end
$start
$replace
		set tttmaterial_Streitaxt			{Pilzstamm Eisen Eisen}
$with
		set tttmaterial_Streitaxt {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_STREITAXT Stein $print:MS_STREITAXT Eisen $print:ME_STREITAXT Kohle $print:MK_STREITAXT Gold $print:MG_STREITAXT Kristall $print:MX_STREITAXT Hamster $print:MH_STREITAXT} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Streitaxt $dre_k } }   ;# DreWaffenkammer
$end
$start
$replace
		set tttmaterial_Lichtschwert		{Kristall Kristall Kristall Kristall Eisen}
$with
		set tttmaterial_Lichtschwert {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_LICHTSCHWERT Stein $print:MS_LICHTSCHWERT Eisen $print:ME_LICHTSCHWERT Kohle $print:MK_LICHTSCHWERT Gold $print:MG_LICHTSCHWERT Kristall $print:MX_LICHTSCHWERT Hamster $print:MH_LICHTSCHWERT} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Lichtschwert $dre_k } }   ;# DreWaffenkammer
$end
$start
$replace
		set tttmaterial_Schild				{Stein Eisen}
$with
		set tttmaterial_Schild {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_SCHILD Stein $print:MS_SCHILD Eisen $print:ME_SCHILD Kohle $print:MK_SCHILD Gold $print:MG_SCHILD Kristall $print:MX_SCHILD Hamster $print:MH_SCHILD} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Schild $dre_k } }   ;# DreWaffenkammer
$end
$start
$replace
		set tttmaterial_Metallschild		{Kohle Eisen Eisen Eisen}
$with
		set tttmaterial_Metallschild {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_METALLSCHILD Stein $print:MS_METALLSCHILD Eisen $print:ME_METALLSCHILD Kohle $print:MK_METALLSCHILD Gold $print:MG_METALLSCHILD Kristall $print:MX_METALLSCHILD Hamster $print:MH_METALLSCHILD} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Metallschild $dre_k } }   ;# DreWaffenkammer
$end
$start
$replace
		set tttmaterial_Kristallschild		{Kristall Kristall Kristall Gold Gold}
$with
		set tttmaterial_Kristallschild {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_KRISTALLSCHILD Stein $print:MS_KRISTALLSCHILD Eisen $print:ME_KRISTALLSCHILD Kohle $print:MK_KRISTALLSCHILD Gold $print:MG_KRISTALLSCHILD Kristall $print:MX_KRISTALLSCHILD Hamster $print:MH_KRISTALLSCHILD} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Kristallschild $dre_k } }   ;# DreWaffenkammer
$end
$start
$replace
	"Kristall" {
$with
	"Dolch_2" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Dolch_2 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_DOLCH_2 Stein $print:MS_DOLCH_2 Eisen $print:ME_DOLCH_2 Kohle $print:MK_DOLCH_2 Gold $print:MG_DOLCH_2 Kristall $print:MX_DOLCH_2 Hamster $print:MH_DOLCH_2} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Dolch_2 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_DOLCH_2 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Dolch_2 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Dolch_2 [list [list $dre_e 0.02]]
		set tttinfluence_Dolch_2 [list [list $dre_e 0.3]]
	}
	"Axt_1" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Axt_1 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_AXT_1 Stein $print:MS_AXT_1 Eisen $print:ME_AXT_1 Kohle $print:MK_AXT_1 Gold $print:MG_AXT_1 Kristall $print:MX_AXT_1 Hamster $print:MH_AXT_1} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Axt_1 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_AXT_1 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Axt_1 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Axt_1 [list [list $dre_e 0.02]]
		set tttinfluence_Axt_1 [list [list $dre_e 0.3]]
	}
	"Schwert_1" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Schwert_1 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_SCHWERT_1 Stein $print:MS_SCHWERT_1 Eisen $print:ME_SCHWERT_1 Kohle $print:MK_SCHWERT_1 Gold $print:MG_SCHWERT_1 Kristall $print:MX_SCHWERT_1 Hamster $print:MH_SCHWERT_1} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Schwert_1 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_SCHWERT_1 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Schwert_1 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Schwert_1 [list [list $dre_e 0.02]]
		set tttinfluence_Schwert_1 [list [list $dre_e 0.3]]
	}
	"Axt_unq_1" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Axt_unq_1 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_AXT_UNQ_1 Stein $print:MS_AXT_UNQ_1 Eisen $print:ME_AXT_UNQ_1 Kohle $print:MK_AXT_UNQ_1 Gold $print:MG_AXT_UNQ_1 Kristall $print:MX_AXT_UNQ_1 Hamster $print:MH_AXT_UNQ_1} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Axt_unq_1 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_AXT_UNQ_1 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Axt_unq_1 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Axt_unq_1 [list [list $dre_e 0.02]]
		set tttinfluence_Axt_unq_1 [list [list $dre_e 0.3]]
	}
	"Dolch_1" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Dolch_1 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_DOLCH_1 Stein $print:MS_DOLCH_1 Eisen $print:ME_DOLCH_1 Kohle $print:MK_DOLCH_1 Gold $print:MG_DOLCH_1 Kristall $print:MX_DOLCH_1 Hamster $print:MH_DOLCH_1} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Dolch_1 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_DOLCH_1 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Dolch_1 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Dolch_1 [list [list $dre_e 0.02]]
		set tttinfluence_Dolch_1 [list [list $dre_e 0.3]]
	}
	"Axt_3" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Axt_3 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_AXT_3 Stein $print:MS_AXT_3 Eisen $print:ME_AXT_3 Kohle $print:MK_AXT_3 Gold $print:MG_AXT_3 Kristall $print:MX_AXT_3 Hamster $print:MH_AXT_3} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Axt_3 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_AXT_3 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Axt_3 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Axt_3 [list [list $dre_e 0.02]]
		set tttinfluence_Axt_3 [list [list $dre_e 0.3]]
	}
	"Streitkolben" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Streitkolben {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_STREITKOLBEN Stein $print:MS_STREITKOLBEN Eisen $print:ME_STREITKOLBEN Kohle $print:MK_STREITKOLBEN Gold $print:MG_STREITKOLBEN Kristall $print:MX_STREITKOLBEN Hamster $print:MH_STREITKOLBEN} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Streitkolben $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_STREITKOLBEN { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Streitkolben [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Streitkolben [list [list $dre_e 0.02]]
		set tttinfluence_Streitkolben [list [list $dre_e 0.3]]
	}
	"Krumsaebel" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Krumsaebel {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_KRUMSAEBEL Stein $print:MS_KRUMSAEBEL Eisen $print:ME_KRUMSAEBEL Kohle $print:MK_KRUMSAEBEL Gold $print:MG_KRUMSAEBEL Kristall $print:MX_KRUMSAEBEL Hamster $print:MH_KRUMSAEBEL} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Krumsaebel $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_KRUMSAEBEL { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Krumsaebel [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Krumsaebel [list [list $dre_e 0.02]]
		set tttinfluence_Krumsaebel [list [list $dre_e 0.3]]
	}
	"Schwert_4" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Schwert_4 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_SCHWERT_4 Stein $print:MS_SCHWERT_4 Eisen $print:ME_SCHWERT_4 Kohle $print:MK_SCHWERT_4 Gold $print:MG_SCHWERT_4 Kristall $print:MX_SCHWERT_4 Hamster $print:MH_SCHWERT_4} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Schwert_4 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_SCHWERT_4 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Schwert_4 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Schwert_4 [list [list $dre_e 0.02]]
		set tttinfluence_Schwert_4 [list [list $dre_e 0.3]]
	}
	"Axt_unq_3" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Axt_unq_3 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_AXT_UNQ_3 Stein $print:MS_AXT_UNQ_3 Eisen $print:ME_AXT_UNQ_3 Kohle $print:MK_AXT_UNQ_3 Gold $print:MG_AXT_UNQ_3 Kristall $print:MX_AXT_UNQ_3 Hamster $print:MH_AXT_UNQ_3} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Axt_unq_3 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_AXT_UNQ_3 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Axt_unq_3 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Axt_unq_3 [list [list $dre_e 0.02]]
		set tttinfluence_Axt_unq_3 [list [list $dre_e 0.3]]
	}
	"Lanze_1" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Lanze_1 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_LANZE_1 Stein $print:MS_LANZE_1 Eisen $print:ME_LANZE_1 Kohle $print:MK_LANZE_1 Gold $print:MG_LANZE_1 Kristall $print:MX_LANZE_1 Hamster $print:MH_LANZE_1} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Lanze_1 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_LANZE_1 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Lanze_1 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Lanze_1 [list [list $dre_e 0.02]]
		set tttinfluence_Lanze_1 [list [list $dre_e 0.3]]
	}
	"Schwert_2" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Schwert_2 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_SCHWERT_2 Stein $print:MS_SCHWERT_2 Eisen $print:ME_SCHWERT_2 Kohle $print:MK_SCHWERT_2 Gold $print:MG_SCHWERT_2 Kristall $print:MX_SCHWERT_2 Hamster $print:MH_SCHWERT_2} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Schwert_2 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_SCHWERT_2 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Schwert_2 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Schwert_2 [list [list $dre_e 0.02]]
		set tttinfluence_Schwert_2 [list [list $dre_e 0.3]]
	}
	"Axt_2" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Axt_2 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_AXT_2 Stein $print:MS_AXT_2 Eisen $print:ME_AXT_2 Kohle $print:MK_AXT_2 Gold $print:MG_AXT_2 Kristall $print:MX_AXT_2 Hamster $print:MH_AXT_2} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Axt_2 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_AXT_2 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Axt_2 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Axt_2 [list [list $dre_e 0.02]]
		set tttinfluence_Axt_2 [list [list $dre_e 0.3]]
	}
	"Lanze_2" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Lanze_2 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_LANZE_2 Stein $print:MS_LANZE_2 Eisen $print:ME_LANZE_2 Kohle $print:MK_LANZE_2 Gold $print:MG_LANZE_2 Kristall $print:MX_LANZE_2 Hamster $print:MH_LANZE_2} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Lanze_2 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_LANZE_2 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Lanze_2 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Lanze_2 [list [list $dre_e 0.02]]
		set tttinfluence_Lanze_2 [list [list $dre_e 0.3]]
	}
	"Axt_unq_2" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Axt_unq_2 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_AXT_UNQ_2 Stein $print:MS_AXT_UNQ_2 Eisen $print:ME_AXT_UNQ_2 Kohle $print:MK_AXT_UNQ_2 Gold $print:MG_AXT_UNQ_2 Kristall $print:MX_AXT_UNQ_2 Hamster $print:MH_AXT_UNQ_2} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Axt_unq_2 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_AXT_UNQ_2 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Axt_unq_2 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Axt_unq_2 [list [list $dre_e 0.02]]
		set tttinfluence_Axt_unq_2 [list [list $dre_e 0.3]]
	}
	"Schwert_3" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Schwert_3 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_SCHWERT_3 Stein $print:MS_SCHWERT_3 Eisen $print:ME_SCHWERT_3 Kohle $print:MK_SCHWERT_3 Gold $print:MG_SCHWERT_3 Kristall $print:MX_SCHWERT_3 Hamster $print:MH_SCHWERT_3} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Schwert_3 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_SCHWERT_3 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Schwert_3 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Schwert_3 [list [list $dre_e 0.02]]
		set tttinfluence_Schwert_3 [list [list $dre_e 0.3]]
	}
	"Axt_4" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Axt_4 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_AXT_4 Stein $print:MS_AXT_4 Eisen $print:ME_AXT_4 Kohle $print:MK_AXT_4 Gold $print:MG_AXT_4 Kristall $print:MX_AXT_4 Hamster $print:MH_AXT_4} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Axt_4 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_AXT_4 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Axt_4 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Axt_4 [list [list $dre_e 0.02]]
		set tttinfluence_Axt_4 [list [list $dre_e 0.3]]
	}
	"Hellebarde" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Hellebarde {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_HELLEBARDE Stein $print:MS_HELLEBARDE Eisen $print:ME_HELLEBARDE Kohle $print:MK_HELLEBARDE Gold $print:MG_HELLEBARDE Kristall $print:MX_HELLEBARDE Hamster $print:MH_HELLEBARDE} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Hellebarde $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_HELLEBARDE { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Hellebarde [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Hellebarde [list [list $dre_e 0.02]]
		set tttinfluence_Hellebarde [list [list $dre_e 0.3]]
	}
	"Axt_unq_4" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Axt_unq_4 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_AXT_UNQ_4 Stein $print:MS_AXT_UNQ_4 Eisen $print:ME_AXT_UNQ_4 Kohle $print:MK_AXT_UNQ_4 Gold $print:MG_AXT_UNQ_4 Kristall $print:MX_AXT_UNQ_4 Hamster $print:MH_AXT_UNQ_4} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Axt_unq_4 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_AXT_UNQ_4 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Axt_unq_4 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Axt_unq_4 [list [list $dre_e 0.02]]
		set tttinfluence_Axt_unq_4 [list [list $dre_e 0.3]]
	}
	"Zauberstab" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Zauberstab {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_ZAUBERSTAB Stein $print:MS_ZAUBERSTAB Eisen $print:ME_ZAUBERSTAB Kohle $print:MK_ZAUBERSTAB Gold $print:MG_ZAUBERSTAB Kristall $print:MX_ZAUBERSTAB Hamster $print:MH_ZAUBERSTAB} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Zauberstab $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_ZAUBERSTAB { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Zauberstab [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Zauberstab [list [list $dre_e 0.02]]
		set tttinfluence_Zauberstab [list [list $dre_e 0.3]]
	}
	"Trollschild_1" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Trollschild_1 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_TROLLSCHILD_1 Stein $print:MS_TROLLSCHILD_1 Eisen $print:ME_TROLLSCHILD_1 Kohle $print:MK_TROLLSCHILD_1 Gold $print:MG_TROLLSCHILD_1 Kristall $print:MX_TROLLSCHILD_1 Hamster $print:MH_TROLLSCHILD_1} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Trollschild_1 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_TROLLSCHILD_1 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Trollschild_1 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Trollschild_1 [list [list $dre_e 0.02]]
		set tttinfluence_Trollschild_1 [list [list $dre_e 0.3]]
	}
	"Schild_1" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Schild_1 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_SCHILD_1 Stein $print:MS_SCHILD_1 Eisen $print:ME_SCHILD_1 Kohle $print:MK_SCHILD_1 Gold $print:MG_SCHILD_1 Kristall $print:MX_SCHILD_1 Hamster $print:MH_SCHILD_1} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Schild_1 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_SCHILD_1 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Schild_1 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Schild_1 [list [list $dre_e 0.02]]
		set tttinfluence_Schild_1 [list [list $dre_e 0.3]]
	}
	"Schild_2" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Schild_2 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_SCHILD_2 Stein $print:MS_SCHILD_2 Eisen $print:ME_SCHILD_2 Kohle $print:MK_SCHILD_2 Gold $print:MG_SCHILD_2 Kristall $print:MX_SCHILD_2 Hamster $print:MH_SCHILD_2} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Schild_2 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_SCHILD_2 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Schild_2 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Schild_2 [list [list $dre_e 0.02]]
		set tttinfluence_Schild_2 [list [list $dre_e 0.3]]
	}
	"Schild_3" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Schild_3 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_SCHILD_3 Stein $print:MS_SCHILD_3 Eisen $print:ME_SCHILD_3 Kohle $print:MK_SCHILD_3 Gold $print:MG_SCHILD_3 Kristall $print:MX_SCHILD_3 Hamster $print:MH_SCHILD_3} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Schild_3 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_SCHILD_3 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Schild_3 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Schild_3 [list [list $dre_e 0.02]]
		set tttinfluence_Schild_3 [list [list $dre_e 0.3]]
	}
	"Trollschild_2" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Trollschild_2 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_TROLLSCHILD_2 Stein $print:MS_TROLLSCHILD_2 Eisen $print:ME_TROLLSCHILD_2 Kohle $print:MK_TROLLSCHILD_2 Gold $print:MG_TROLLSCHILD_2 Kristall $print:MX_TROLLSCHILD_2 Hamster $print:MH_TROLLSCHILD_2} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Trollschild_2 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_TROLLSCHILD_2 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Trollschild_2 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Trollschild_2 [list [list $dre_e 0.02]]
		set tttinfluence_Trollschild_2 [list [list $dre_e 0.3]]
	}
	"Schild_unq_1" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Schild_unq_1 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_SCHILD_UNQ_1 Stein $print:MS_SCHILD_UNQ_1 Eisen $print:ME_SCHILD_UNQ_1 Kohle $print:MK_SCHILD_UNQ_1 Gold $print:MG_SCHILD_UNQ_1 Kristall $print:MX_SCHILD_UNQ_1 Hamster $print:MH_SCHILD_UNQ_1} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Schild_unq_1 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_SCHILD_UNQ_1 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Schild_unq_1 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Schild_unq_1 [list [list $dre_e 0.02]]
		set tttinfluence_Schild_unq_1 [list [list $dre_e 0.3]]
	}
	"Schild_unq_2" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Schild_unq_2 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_SCHILD_UNQ_2 Stein $print:MS_SCHILD_UNQ_2 Eisen $print:ME_SCHILD_UNQ_2 Kohle $print:MK_SCHILD_UNQ_2 Gold $print:MG_SCHILD_UNQ_2 Kristall $print:MX_SCHILD_UNQ_2 Hamster $print:MH_SCHILD_UNQ_2} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Schild_unq_2 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_SCHILD_UNQ_2 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Schild_unq_2 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Schild_unq_2 [list [list $dre_e 0.02]]
		set tttinfluence_Schild_unq_2 [list [list $dre_e 0.3]]
	}
	"Trollschild_3" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Trollschild_3 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_TROLLSCHILD_3 Stein $print:MS_TROLLSCHILD_3 Eisen $print:ME_TROLLSCHILD_3 Kohle $print:MK_TROLLSCHILD_3 Gold $print:MG_TROLLSCHILD_3 Kristall $print:MX_TROLLSCHILD_3 Hamster $print:MH_TROLLSCHILD_3} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Trollschild_3 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_TROLLSCHILD_3 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Trollschild_3 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Trollschild_3 [list [list $dre_e 0.02]]
		set tttinfluence_Trollschild_3 [list [list $dre_e 0.3]]
	}
	"Drachenschuppe" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Drachenschuppe {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_DRACHENSCHUPPE Stein $print:MS_DRACHENSCHUPPE Eisen $print:ME_DRACHENSCHUPPE Kohle $print:MK_DRACHENSCHUPPE Gold $print:MG_DRACHENSCHUPPE Kristall $print:MX_DRACHENSCHUPPE Hamster $print:MH_DRACHENSCHUPPE} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Drachenschuppe $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_DRACHENSCHUPPE { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Drachenschuppe [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Drachenschuppe [list [list $dre_e 0.02]]
		set tttinfluence_Drachenschuppe [list [list $dre_e 0.3]]
	}
	"Amulett_1" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Amulett_1 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_AMULETT_1 Stein $print:MS_AMULETT_1 Eisen $print:ME_AMULETT_1 Kohle $print:MK_AMULETT_1 Gold $print:MG_AMULETT_1 Kristall $print:MX_AMULETT_1 Hamster $print:MH_AMULETT_1} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Amulett_1 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_AMULETT_1 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Amulett_1 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Amulett_1 [list [list $dre_e 0.02]]
		set tttinfluence_Amulett_1 [list [list $dre_e 0.3]]
	}
	"Amulett_2" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Amulett_2 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_AMULETT_2 Stein $print:MS_AMULETT_2 Eisen $print:ME_AMULETT_2 Kohle $print:MK_AMULETT_2 Gold $print:MG_AMULETT_2 Kristall $print:MX_AMULETT_2 Hamster $print:MH_AMULETT_2} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Amulett_2 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_AMULETT_2 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Amulett_2 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Amulett_2 [list [list $dre_e 0.02]]
		set tttinfluence_Amulett_2 [list [list $dre_e 0.3]]
	}
	"Amulett_3" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Amulett_3 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_AMULETT_3 Stein $print:MS_AMULETT_3 Eisen $print:ME_AMULETT_3 Kohle $print:MK_AMULETT_3 Gold $print:MG_AMULETT_3 Kristall $print:MX_AMULETT_3 Hamster $print:MH_AMULETT_3} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Amulett_3 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_AMULETT_3 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Amulett_3 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Amulett_3 [list [list $dre_e 0.02]]
		set tttinfluence_Amulett_3 [list [list $dre_e 0.3]]
	}
	"Hamsterkarren" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Hamsterkarren {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_HAMSTERKARREN Stein $print:MS_HAMSTERKARREN Eisen $print:ME_HAMSTERKARREN Kohle $print:MK_HAMSTERKARREN Gold $print:MG_HAMSTERKARREN Kristall $print:MX_HAMSTERKARREN Hamster $print:MH_HAMSTERKARREN} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Hamsterkarren $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_HAMSTERKARREN { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Hamsterkarren [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Hamsterkarren [list [list $dre_e 0.02]]
		set tttinfluence_Hamsterkarren [list [list $dre_e 0.3]]
	}
	"MP5" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_MP5 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_MP5 Stein $print:MS_MP5 Eisen $print:ME_MP5 Kohle $print:MK_MP5 Gold $print:MG_MP5 Kristall $print:MX_MP5 Hamster $print:MH_MP5} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_MP5 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_MP5 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_MP5 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_MP5 [list [list $dre_e 0.02]]
		set tttinfluence_MP5 [list [list $dre_e 0.3]]
	}
	"Duals" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Duals {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_DUALS Stein $print:MS_DUALS Eisen $print:ME_DUALS Kohle $print:MK_DUALS Gold $print:MG_DUALS Kristall $print:MX_DUALS Hamster $print:MH_DUALS} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Duals $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_DUALS { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Duals [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Duals [list [list $dre_e 0.02]]
		set tttinfluence_Duals [list [list $dre_e 0.3]]
	}
	"M4" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_M4 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_M4 Stein $print:MS_M4 Eisen $print:ME_M4 Kohle $print:MK_M4 Gold $print:MG_M4 Kristall $print:MX_M4 Hamster $print:MH_M4} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_M4 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_M4 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_M4 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_M4 [list [list $dre_e 0.02]]
		set tttinfluence_M4 [list [list $dre_e 0.3]]
	}
	"Deagle" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Deagle {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_DEAGLE Stein $print:MS_DEAGLE Eisen $print:ME_DEAGLE Kohle $print:MK_DEAGLE Gold $print:MG_DEAGLE Kristall $print:MX_DEAGLE Hamster $print:MH_DEAGLE} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Deagle $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_DEAGLE { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Deagle [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Deagle [list [list $dre_e 0.02]]
		set tttinfluence_Deagle [list [list $dre_e 0.3]]
	}
	"AK47" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_AK47 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_AK47 Stein $print:MS_AK47 Eisen $print:ME_AK47 Kohle $print:MK_AK47 Gold $print:MG_AK47 Kristall $print:MX_AK47 Hamster $print:MH_AK47} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_AK47 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_AK47 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_AK47 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_AK47 [list [list $dre_e 0.02]]
		set tttinfluence_AK47 [list [list $dre_e 0.3]]
	}
	"M3_super_90" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_M3_super_90 {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_M3_SUPER_90 Stein $print:MS_M3_SUPER_90 Eisen $print:ME_M3_SUPER_90 Kohle $print:MK_M3_SUPER_90 Gold $print:MG_M3_SUPER_90 Kristall $print:MX_M3_SUPER_90 Hamster $print:MH_M3_SUPER_90} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_M3_super_90 $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_M3_SUPER_90 { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_M3_super_90 [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_M3_super_90 [list [list $dre_e 0.02]]
		set tttinfluence_M3_super_90 [list [list $dre_e 0.3]]
	}
	"Para" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Para {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_PARA Stein $print:MS_PARA Eisen $print:ME_PARA Kohle $print:MK_PARA Gold $print:MG_PARA Kristall $print:MX_PARA Hamster $print:MH_PARA} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Para $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_PARA { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Para [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Para [list [list $dre_e 0.02]]
		set tttinfluence_Para [list [list $dre_e 0.3]]
	}
	"Awp" {   ;# DreWaffenkammer: neues herstellbares Item
		set tttmaterial_Awp {}; foreach {dre_k dre_n} {Pilzstamm $print:MP_AWP Stein $print:MS_AWP Eisen $print:ME_AWP Kohle $print:MK_AWP Gold $print:MG_AWP Kristall $print:MX_AWP Hamster $print:MH_AWP} { for {set dre_j 0} {$dre_j < $dre_n} {incr dre_j} { lappend tttmaterial_Awp $dre_k } }
		set dre_e exp_Metall; set dre_w 0.1; set dre_k 0.1; switch -- $print:GEB_AWP { 1 {set dre_e exp_Holz; set dre_w 0.02; set dre_k 0.0} 2 {set dre_e exp_Stein; set dre_w 0.04; set dre_k 0.05} 3 {set dre_e exp_Metall; set dre_w 0.08; set dre_k 0.1} 4 {set dre_e exp_Metall; set dre_w 0.15; set dre_k 0.15} 5 {set dre_e exp_Metall; set dre_w 0.3; set dre_k 0.25} 6 {set dre_e exp_Stein; set dre_w 0.3; set dre_k 0.3} 7 {set dre_e exp_Holz; set dre_w 0.08; set dre_k 0.05} 8 {set dre_e exp_Holz; set dre_w 0.05; set dre_k 0.05} 9 {set dre_e exp_Energie; set dre_w 0.3; set dre_k 0.2} 10 {set dre_e exp_Energie; set dre_w 0.4; set dre_k 0.35} }
		set tttinvent_Awp [list [list $dre_e $dre_w] [list exp_Kampf $dre_k]]
		set tttgain_Awp [list [list $dre_e 0.02]]
		set tttinfluence_Awp [list [list $dre_e 0.3]]
	}
	"Kristall" {
$end
