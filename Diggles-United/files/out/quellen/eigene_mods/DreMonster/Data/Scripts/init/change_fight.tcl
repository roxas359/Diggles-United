$start
$after
def_hp_ratio Krake_			all 	2.0		0.0		;# Krake_
$put
;# DreMonster 1.51 (Diggles-RE, 23./24.11.): Werte fuer den Kampf-Haken der Huelle (ab nacht82r). Die Huelle ruft diese Prozedur hoechstens
;# alle 5 s auf und multipliziert den Kampfschaden der Engine (Nah- und Fernkampf, beim PC des Angreifers): Monster -> Zwerg/Geisel x Schaden %,
;# Zwerg/Geisel -> Monster x 100/Zaehigkeit %. Rueckgabe: Monster-Schaden Monster-Zaehigkeit Boss-Schaden Boss-Zaehigkeit Boss-Klassen ...
proc dre_monster_faktoren {} {
	set k 0
	if {[catch {set k [expr {[get_owner_attrib 0 DreKampagne] > 0.5}]}]} { catch {set k [is_storymgr]} }
	if {![string is integer -strict $k]} { set k 0 }
	set bs $print:BOSS_SCHADEN; set bz $print:BOSS_ZAEHIGKEIT
	if {$k} { set s $print:KAMPAGNE_SCHADEN; set z $print:KAMPAGNE_ZAEHIGKEIT } else { set s $print:MONSTER_SCHADEN; set z $print:MONSTER_ZAEHIGKEIT }
	;# 1.52 (F4 Schritt 2, 27.11.): in der Kampagne Werte der Schwierigkeitsstufe zur Laufzeit (dre_stufen.tcl aus DreKampagne 1.14; ohne Stufen-Datei
	;# bzw. ohne DreKampagne gelten die Einstellungen oben). Freies MP bleibt bei den MP-Werten.
	if {$k} {
		if {[info commands dre_stufe_wert] == {} && ![info exists ::dre_stufen_versucht]} { set ::dre_stufen_versucht 1; catch {call scripts/misc/dre_stufen.tcl} }
		catch { set s [dre_stufe_wert DreMonster KAMPAGNE_SCHADEN $s]; set z [dre_stufe_wert DreMonster KAMPAGNE_ZAEHIGKEIT $z]; set bs [dre_stufe_wert DreMonster BOSS_SCHADEN $bs]; set bz [dre_stufe_wert DreMonster BOSS_ZAEHIGKEIT $bz] }
	}
	;# 1.51 (Nutzer 24.11.: nur feindliche Kreaturen, keine Tueren/Gebaeude/Tiere): nach " | " die Monster-Klassen. Die Huelle ab nacht83 wendet den
	;# Monster-Faktor nur noch auf diese Klassen an (aeltere Huellen ignorieren den Teil und behandeln alles ausser Zwergen als Monster).
	return [concat [list $s $z $bs $bz] {Drache Krake Krake_ Odin Odin_Walhalla Hand_Gottes Fenris Fenris_001 Fenris_002 Fenris_003 Fenris_400 Fenris_Drunk FenrisFuss Fifi Fifi_mit_Gleipnir} | {Troll Kristallbrut Lavabrut Wuker Schwefelwuker Spinne Drachenbaby Riesenhamster Fresspflanze Alienpflanze ElfenFluegelA ElfenFluegelB ElfenFluegelC ElfenFluegelD Riesenelfe Riesenelfe_Sequenz}]
}
$end
