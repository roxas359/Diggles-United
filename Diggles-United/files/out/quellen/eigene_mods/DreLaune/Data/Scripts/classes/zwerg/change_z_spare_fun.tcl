// Diggles-RE eigener Mod DreLaune 1.42 (28.11., eigener Code; Anstoss: RevisedPlanner-Analyse C8/C9, decomp/out/revisedplanner_analyse.md)
// Schalter ORTSWAHL_NAH (Vorgabe aus = Original): Wahl des Spass-Orts (Kneipe, Theater, Disco, Fitness, Bowling) und des Wohnzimmers.
// Original (sparetime_place_find / sparetime_home_find): jm = 1 - (1 - Weg^2/160^2) * (1 - da), der kleinste Wert gewinnt, da = Wunsch * 0,2.
// Gesucht wird erst ab Wunsch > 30 (z_spare_fun.tcl:164/205), also ist da immer >= 6 > 1. Dann kippt die Formel: Es gewinnt der WEITESTE Ort
// in Reichweite, der Ort des Partners und Lieblingsorte werden gemieden, kuerzlich besuchte bevorzugt (Nachrechnung mit tclsh 28.11.).
// Mit dem Schalter: da = Wunsch * 0,009 (Wunsch 30..100 -> 0,27..0,9), Lieblingsorte * 0,5 statt * 2, hoechstens 0,95. Dann gewinnt der
// naechste Ort; Partner-Ort und Lieblingsorte werden bevorzugt, kuerzlich besuchte leicht gemieden (Abwechslung).
$if:ORTSWAHL_NAH
$start
$replace
			set da [expr {$spt_place_desire*0.2}]
$with
			set da [expr {$spt_place_desire*0.009}] ;# DreLaune ORTSWAHL_NAH: da < 1, sonst gewinnt der weiteste Ort
$end
$start
$replace
			if {[lsearch $spt_favplaces $placename]!=-1} {set da [expr {$da * 2.0}]}
$with
			if {[lsearch $spt_favplaces $placename]!=-1} {set da [expr {$da * 0.5}]} ;# DreLaune ORTSWAHL_NAH: Lieblingsort bevorzugt
			if {$da > 0.95} {set da 0.95}
$end
$start
$replace
			set da [expr {$spt_home_desire*0.2}]
$with
			set da [expr {$spt_home_desire*0.009}] ;# DreLaune ORTSWAHL_NAH: da < 1, sonst gewinnt das weiteste Wohnzimmer
			if {$da > 0.95} {set da 0.95}
$end
$ifend

// ---- DreLaune 1.45 (04.12., eigener Code; Ideen aus soutrain MoraleOverhaul, nur gelesen; decomp/N_D_LAUNE_BALANCING_0112.md Abschnitt 5) ----
// WOHNZIMMER_BESTES (#5): bei der Wohnzimmer-Wahl kommt 10 x (Stufe - Wohnzimmer-Stufe) dazu, wenn das Wohnzimmer unter der
// Zivilisationsstufe liegt (stt_homeciv_<Klasse>, mit TOLERANZ). Das beste Wohnzimmer gewinnt, bei Gleichstand das naechste (mit ORTSWAHL_NAH).
// Gegenstueck zu bad_wahl_v1. Vorgabe aus = Original.
$if:WOHNZIMMER_BESTES
$start
$replace
			lappend qplist [list $place $jm $da]
$with
			;# DreLaune WOHNZIMMER_BESTES (1.45): + 10 x (Stufe - Wohnzimmer-Stufe), wenn darunter -> das beste Wohnzimmer gewinnt, bei Gleichstand das naechste
			set dre_hc ::stt_homeciv_[get_objclass $place]
			if {[info exists ::civ_state]&&[info exists $dre_hc]&&$::civ_state>[set $dre_hc]} {set jm [expr {$jm+10.0*($::civ_state-[set $dre_hc])}]}
			lappend qplist [list $place $jm $da]
$end
$ifend
// LOKAL_GEWINN / BIER_GEWINN (#6): Laune-Gewinn in Lokalen (Bar, Disco, Theater, Bowling, Fitness) in %, zusaetzlich nur der
// Bier-Schluck (Animation sitchairbeerdrink, bar.tcl Z. 344: 0,3 je Runde) in %. bar.tcl bleibt unberuehrt. 100/100 = Original.
$start
$replace
	add_attrib this atr_Mood [expr {$spt_fun_portion*$mood}]
$with
	if {$print:LOKAL_GEWINN!=100} {set mood [expr {$mood*$print:LOKAL_GEWINN/100.0}]} ;# DreLaune LOKAL_GEWINN (1.45)
	if {$print:BIER_GEWINN!=100&&[string equal $anim sitchairbeerdrink]} {set mood [expr {$mood*$print:BIER_GEWINN/100.0}]} ;# DreLaune BIER_GEWINN (1.45)
	add_attrib this atr_Mood [expr {$spt_fun_portion*$mood}]
$end
