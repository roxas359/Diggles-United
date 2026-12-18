// Diggles-RE eigener Mod DreLaune: Zivilisationsstufe - Anteil der Erfahrung einstellbar, Start-Erfahrung optional ausgenommen.
// Rechnet NACH der Original- bzw. ChangeGameSettings-Formel um (Bau-Anteil = verschiedene Gebaeudearten x 0.01 bleibt).
$start
$replace
		set popgnomes [hmax [gamestats numgnomes $own] 1]
$with
		;# DreLaune: Start-Erfahrung merken (nur in den ersten 300 s Spielzeit, einmal je Zwerg; nur die 7 Arbeits-Fertigkeiten,
		;# genau die zaehlt "gamestats attribsum $own expsum" - gemessen 10.11.)
		if {[get_attrib this atr_DreStartSet] < 0.5 && [gettime] < 300} {
			set dre_s 0.0
			foreach dre_a {exp_Nahrung exp_Holz exp_Stein exp_Metall exp_Transport exp_Energie exp_Service} { set dre_s [expr {$dre_s + [get_attrib this $dre_a]}] }
			set_attrib this atr_DreStartExp $dre_s
			set_attrib this atr_DreStartSet 1
		}
		set dre_bau [expr {[gamestats numbuiltprodclasses $own] * 0.01}]
		set dre_exp [expr {$civ_state - $dre_bau}]
$if:START_ERFAHRUNG_ABZIEHEN
		set dre_e [gamestats attribsum $own expsum]
		if {$dre_e > 0.0} {
			set dre_r [expr {($dre_e - [gamestats attribsum $own atr_DreStartExp]) / $dre_e}]
			if {$dre_r < 0.0} { set dre_r 0.0 }
			set dre_exp [expr {$dre_exp * $dre_r}]
		}
$ifend
		set civ_state [expr {$dre_bau + $dre_exp * $print:ERFAHRUNG_ANTEIL / 100.0}]
		set popgnomes [hmax [gamestats numgnomes $own] 1]
$end

// Laune-Verlust aus Freizeit-Qualitaet (sparetime_update_disapp): Summe der Verluste x 0.1 je Takt -> x ENTTAEUSCHUNG %
$start
$replace
		set spt_disappointment [expr {$sumloss*-0.1}]
$with
		set spt_disappointment [expr {$sumloss*-0.1*$print:ENTTAEUSCHUNG/100.0}] ;# DreLaune
$end

// Fun-Bedarf = int(Stufe x 10), es gibt aber nur 5 Fun-Arten -> Obergrenze
$start
$replace
		set spt_fun_needs [hmax [expr {int($civ_state*10)}] 2]
$with
		set spt_fun_needs [hmin [hmax [expr {int($civ_state*10)}] 2] $print:FUN_BEDARF_MAX] ;# DreLaune
$end

// Original-Fehler: Schlafqualitaet wird in sparetime_update_disapp zweimal abgezogen -> zweiten Block entfernen
$if:SCHLAF_EINMAL
$start
$replace
		if {$civ_state>$funloss_slpquality} {
			set moodloss [expr {$civ_state-$funloss_slpquality}]
			sparetime_talkissue_entry "slp" $moodloss 0
			set moodloss [expr {$moodfactor*$moodloss}]
			fincr tll_fl_slpquality $moodloss
			fincr sumloss $moodloss
		}
		set funstations 0
$with
		;# DreLaune: zweiter (doppelter) Schlafqualitaets-Block entfernt
		set funstations 0
$end
$ifend

// Krankenhaus-Notfall im Original schon ab LP < 0.97 (zusammen mit groesserem Suchradius: weite Wege fuer Kratzer)
// 1.41: RevisedPlanner C3 (Schalter): Altersschwache (is_old 3, verlieren laufend Lebenspunkte) gehen nicht mehr ins Krankenhaus -
// sonst halten sie Arzt und Bett bis zum Tod belegt. Zwei Fassungen derselben Stelle, je nach Schalter.
$if:!ALTE_NICHT_INS_KRANKENHAUS
$start
$replace
		if {$at_Hi<0.97&&[sparetime_ill_check]} {
$with
		if {$at_Hi<$print:KRANKENHAUS_AB/100.0&&[sparetime_ill_check]} { ;# DreLaune
$end
$ifend
$if:ALTE_NICHT_INS_KRANKENHAUS
$start
$replace
		if {$at_Hi<0.97&&[sparetime_ill_check]} {
$with
		if {$at_Hi<$print:KRANKENHAUS_AB/100.0&&!([info exists ::is_old]&&$::is_old==3)&&[sparetime_ill_check]} { ;# DreLaune (+ C3 Altersschwache)
$end
$ifend

// 1.41: RevisedPlanner C6 (Schalter): Anspruch hoechstens das Beste, was es gibt. Die Qualitaet je Bereich naehert sich beim Benutzen eines Orts
// stt_<bereich>civ_<ort> + 0,2 (sparetime_update_quality). Wer den besten Ort seines Bereichs nutzt (Qualitaet >= bester stt-Wert + 0,18; Grenzwert ist + 0,2), verliert dort
// keine Laune mehr, auch wenn die Zivilisationsstufe hoeher ist (sonst bliebe im spaeten Spiel trotz Luxus-Ausstattung ein Dauerverlust).
$if:ANSPRUCH_DECKEL
$start
$replace
		set sumloss 0.0
		set moodfactor 0.003
$with
		set sumloss 0.0
		set moodfactor 0.003
		foreach dre_n {eat slp home bth} { ;# DreLaune C6: Bestes erreicht -> kein Verlust
			set dre_best -1.0
			foreach dre_v [info globals stt_${dre_n}civ_*] { if {[set ::$dre_v] > $dre_best} { set dre_best [set ::$dre_v] } }
			if {$dre_best >= 0 && [info exists ::funloss_${dre_n}quality] && [set ::funloss_${dre_n}quality] >= $dre_best + 0.18 && [set ::funloss_${dre_n}quality] < $civ_state} { set ::funloss_${dre_n}quality $civ_state }
		}
$end
$ifend

// ---- DreLaune 1.45 (04.12., eigener Code; Ideen aus soutrain MoraleOverhaul, nur gelesen; decomp/N_D_LAUNE_BALANCING_0112.md Abschnitt 5) ----
// Alle Schalter: Vorgabe = Original, fuer alle Voelker gleich, kein Zufall, keine neuen Ereignisse/Attribute.
// HUNGER_VORRANG (#1): Nahrung unter x % und Essen erreichbar (eat_check0) -> Essen ist Notfall: vor Schlaf und Freizeit, das
// Laune-Mindestziel (sparetime_mingoal) haelt nicht davon ab. Original: Hunger zaehlt nur bei Lebenspunkten < 0,8 als Notfall.
$start
$replace
		set maychange 0
$with
		set maychange 0
		;# DreLaune HUNGER_VORRANG (1.45): Nahrung unter x % und Essen erreichbar -> Essen zuerst
		set dre_hv [expr {$at_Nu<$print:HUNGER_VORRANG/100.0&&$eat_check0}]
$end
$start
$replace
			if {$maychange||$at_Hi<0.8&&($at_Al<0.4||$at_Nu<0.4&&$eat_check0)} {
$with
			if {$dre_hv||$maychange||$at_Hi<0.8&&($at_Al<0.4||$at_Nu<0.4&&$eat_check0)} { ;# DreLaune HUNGER_VORRANG: + dre_hv
$end
$start
$replace
				if {$at_Nu+0.1<$at_Al} {
$with
				if {$dre_hv||$at_Nu+0.1<$at_Al} { ;# DreLaune HUNGER_VORRANG: Essen vor Schlaf
$end
$start
$replace
			if {$sparetime_emergency_value>[hmin $sparetime_compare_value 0.5]} {
$with
			if {!($dre_hv&&$sparetime_first_option=="eat")&&$sparetime_emergency_value>[hmin $sparetime_compare_value 0.5]} { ;# DreLaune HUNGER_VORRANG: Essen bleibt Notfall
$end
$start
$replace
			if {$sparetime_mingoal!=""} {
$with
			if {$sparetime_mingoal!=""&&!($dre_hv&&$sparetime_first_option=="eat")} { ;# DreLaune HUNGER_VORRANG: Laune-Mindestziel haelt nicht vom Essen ab
$end

// SCHLAF_AB (#2): kein NEUER normaler Schlaf ab x % Wachheit (100 = Original). Laufender Schlaf (Wunsch schon slp) und Notfall bleiben.
// Statt Schlaf -> Freizeit (fun); der Schlaf bleibt in sparetime_future und kommt spaeter, sobald die Wachheit darunter liegt.
$start
$replace
		if {$is_emergency} {set sparetime_emergency 1} {set sparetime_emergency 0}
$with
		if {$is_emergency} {set sparetime_emergency 1} {set sparetime_emergency 0}
		;# DreLaune SCHLAF_AB (1.45): kein neuer normaler Schlaf ab x % Wachheit (laufender Schlaf und Notfall bleiben) -> Freizeit
		if {$print:SCHLAF_AB<100&&!$is_emergency&&$sparetime_first_option=="slp"&&$current_wish_occupation!="slp"&&$at_Al>=$print:SCHLAF_AB/100.0} {set sparetime_first_option "fun"}
$end
// ESSEN_SATT (#3): kein NEUES normales Essen ab 95 % Nahrung (das normale Essziel 0,95 ist dann schon erreicht). Laufendes Essen und Notfall bleiben.
$if:ESSEN_SATT
$start
$replace
		if {$is_emergency} {set sparetime_emergency 1} {set sparetime_emergency 0}
$with
		if {$is_emergency} {set sparetime_emergency 1} {set sparetime_emergency 0}
		if {!$is_emergency&&$sparetime_first_option=="eat"&&$current_wish_occupation!="eat"&&$at_Nu>=0.95} {set sparetime_first_option "fun"} ;# DreLaune ESSEN_SATT (1.45)
$end
$ifend

// SCHONZEIT_JUNG (#4): junge Erwachsene ohne Qualitaets- und Abwechslungs-Verlust (Essen/Schlaf/Bad/Wohnzimmer/Abwechslung),
// solange das Alter (gettime - birthtime) unter 1200 s Kindheit + x s liegt (Babys werden mit 1200 s erwachsen, baby.tcl; baby_to_gnome
// uebernimmt das Alter). Der Fun-Bedarf zaehlt weiter. 0 = aus (Original). Merker nur die vorhandene Variable birthtime.
$start
$replace
		if {$civ_state>$funloss_eatvariety} {
$with
		;# DreLaune SCHONZEIT_JUNG (1.45): junge Erwachsene (Alter unter 1200 s + x s) ohne Qualitaets-/Abwechslungs-Verlust; Fun-Bedarf zaehlt weiter
		set dre_sj 0
		if {$print:SCHONZEIT_JUNG>0&&[info exists ::birthtime]&&[gettime]-$::birthtime<1200+$print:SCHONZEIT_JUNG} {set dre_sj 1}
		if {!$dre_sj&&$civ_state>$funloss_eatvariety} {
$end
$start
$replace
		if {$civ_state>$funloss_placevariety} {
$with
		if {!$dre_sj&&$civ_state>$funloss_placevariety} {
$end
$start
$replace
		if {$civ_state>$funloss_eatquality} {
$with
		if {!$dre_sj&&$civ_state>$funloss_eatquality} {
$end
$start
$replace
		if {$civ_state>$funloss_slpquality} {
$with
		if {!$dre_sj&&$civ_state>$funloss_slpquality} {
$end
$start
$replace
		if {$civ_state>$funloss_homequality} {
$with
		if {!$dre_sj&&$civ_state>$funloss_homequality} {
$end
$start
$replace
		if {$civ_state>$funloss_bthquality} {
$with
		if {!$dre_sj&&$civ_state>$funloss_bthquality} {
$end

// ---- DreLaune 1.47 (07.12., eigener Code; decomp/out/laune/AUSWERTUNG_MATRIX_0712.md Variante C) ----
// QUALITAETS_STRAFE: nur der Verlust "Ausstattung unter der Stufe" (Essqualitaet, Schlaf, Wohnzimmer, Bad) wird mit x % gerechnet.
// Abwechslung (Essen/Lokale) und fehlende Vergnuegungsarten bleiben unveraendert. 100 = wie bisher (der Zweig laeuft dann gar nicht).
// Merkt die Verlustsumme vor dem ersten Ausstattungs-Block (lokale Variable dre_q0) und skaliert nach dem Bad-Block nur den Zuwachs.
// Hinweis: Ist SCHLAF_EINMAL aus, steht der doppelte Schlaf-Block (Original-Fehler) danach und wird nicht skaliert.
$start
$replace
		if {!$dre_sj&&$civ_state>$funloss_eatquality} {
$with
		set dre_q0 $sumloss ;# DreLaune QUALITAETS_STRAFE (1.47): Verlust vor den Ausstattungs-Bloecken
		if {!$dre_sj&&$civ_state>$funloss_eatquality} {
$end
$start
$replace
			fincr tll_fl_bthquality $moodloss
			fincr sumloss $moodloss
		}
$with
			fincr tll_fl_bthquality $moodloss
			fincr sumloss $moodloss
		}
		if {$print:QUALITAETS_STRAFE!=100} {set sumloss [expr {$dre_q0+($sumloss-$dre_q0)*$print:QUALITAETS_STRAFE/100.0}]} ;# DreLaune QUALITAETS_STRAFE (1.47)
$end

// 1.48 (07.12.): Freizeit-Werte (stt_*, sparetimetunes.tcl) liest ein Zwerg nur einmal beim Anlegen (zwerg.tcl:148); Zwerge aus Spielstaenden
// behielten die Werte von damals - eine geaenderte TOLERANZ wirkte nur bei neu geborenen Zwergen (Messung 07.12.: Industriebett 0,45 statt 0,05).
// Jetzt: bei jeder Laune-Rechnung pruefen, ob die Werte zur aktuellen Einstellung passen, sonst sparetimetunes.tcl im Zwerg neu lesen.
$start
$replace
		set moodfactor 0.003
$with
		set moodfactor 0.003
		if {![info exists ::dre_stt_stand] || $::dre_stt_stand != "$print:TOLERANZ"} { catch { uplevel #0 {set sttsection_tocall Zwerg; call scripts/misc/sparetimetunes.tcl} }; set ::dre_stt_stand "$print:TOLERANZ" } ;# DreLaune 1.48: Werte nach dem Laden auffrischen
$end
