// Diggles-RE eigener Mod DreSchonzone 5 (17./18.12.2026, eigener Code, Nutzerwunsch 17.12.)
// v2 (Review 18.12.): Der Gast baut die Karte selbst (Zweig "level" -> apply_level) - der Host schickt die Liste der entfernten Monster,
// der Gast loescht dieselben; dazu ein Aufruf im Zweig "Gefecht allein" (bSkirmish).
// v3 (Gast-Test 18.12. 02:40): Leerzeile vor jedem $end - ohne sie haengte der Umwandler die naechste Original-Zeile an den Kommentar
// (Zweig "level" und "net objloadingdone" waren auskommentiert).
$start
$before
proc NetStatusMessageCallback {sMsg iSender} {
$put
;# DreSchonzone (Diggles-RE, eigener Code, Nutzer 17.12.): wilde Monster im Umkreis um jede Startbasis beim Kartenstart entfernen.
;# Nutzer-Runde 17.12. (2v2 512): Lavabrut-Hoehle lava_hol_012_cut_a 46-55 Felder neben der Basis, KI P2 grub hinein und starb.
;# Mitte = Mittel der GnomeStartPoints je Spieler (Lobby: PlayerType_k != 0; ohne Lobby-Werte, z. B. Gefecht allein: alle Besitzer der Startpunkte).
proc dre_schonzone {r} {
	set ::dre_schonzone_weg {}
	;# v5 (Plan 1819 P14, Nutzer 18.12.): eigene Karten koennen die Schonzone festlegen ("set dre_schonzone N" aus dem Karteneditor: 0 = aus, 40 = klein);
	;# ohne Zeile gilt die Einstellung in D.U. (Karte "Troll Raid": Trolle 40 Felder neben den Basen sind Absicht)
	set dre_kz ""; catch { set dre_f [open $::GameSave r]; set dre_t [read $dre_f]; close $dre_f; regexp {\nset dre_schonzone (-?[0-9]+)} $dre_t -> dre_kz }
	if {$dre_kz != "" && $dre_kz >= 0} { log "DRE Schonzone: Karte legt Umkreis $dre_kz fest (Einstellung $r)"; set r $dre_kz }
	if {$r <= 0} { return }
	if {[info exists ::dre_koop] || [info exists ::dre_kampagne]} { return }
	;# v4 (Plan 1818 Punkt 8, Review Fund 4): ::dre_koop gibt es im Haupt-Interpreter nicht - Koop-Kampagne und Lade-Lobby fragt die Huelle (ab nacht86f/108)
	set dre_k 0; catch { set dre_k [expr {[dre_koop_an] || [dre_ladelobby]}] }; if {$dre_k} { log "DRE Schonzone: Koop/Lade-Lobby - aus"; return }
	set ids {}
	for {set k 0} {$k < 8} {incr k} { global PlayerType_$k; if {[info exists PlayerType_$k] && [set PlayerType_$k] != 0} { lappend ids $k } }
	if {![llength $ids]} {
		set gp [obj_query 0 -class GnomeStartPoint -owner any -limit 200]; if {$gp == 0} { set gp {} }
		foreach o $gp { set w [get_owner $o]; if {$w >= 0 && $w < 8 && [lsearch $ids $w] < 0} { lappend ids $w } }
	}
	set mitten {}
	foreach P $ids {
		set gp [obj_query 0 -class GnomeStartPoint -owner $P -limit 100]; if {$gp == 0 || $gp == ""} { continue }
		set sx 0.0; set sy 0.0
		foreach o $gp { set p [get_pos $o]; set sx [expr {$sx + [lindex $p 0]}]; set sy [expr {$sy + [lindex $p 1]}] }
		lappend mitten [list $P [expr {$sx / [llength $gp]}] [expr {$sy / [llength $gp]}]]
	}
	set ml [obj_query 0 -class {Lavabrut Kristallbrut Spinne Troll Wuker Schwefelwuker Fresspflanze Alienpflanze Riesenhamster} -owner any -limit 3000]
	if {$ml == 0} { set ml {} }
	set weg 0; set r2 [expr {double($r) * $r}]; set info {}
	foreach o $ml {
		if {[lsearch $ids [get_owner $o]] >= 0} { continue }
		set p [get_pos $o]
		foreach m $mitten {
			set dx [expr {[lindex $p 0] - [lindex $m 1]}]; set dy [expr {[lindex $p 1] - [lindex $m 2]}]
			if {$dx * $dx + $dy * $dy <= $r2} {
				set k [get_objclass $o]
				lappend info "$k@[expr {int([lindex $p 0])}],[expr {int([lindex $p 1])}]"
				lappend ::dre_schonzone_weg [list $k [format %.3f [lindex $p 0]] [format %.3f [lindex $p 1]]]
				catch { del $o }; incr weg; break
			}
		}
	}
	set ::dre_schonzone_log "Umkreis $r, Mitten $mitten, $weg Monster entfernt: $info"
	log "DRE Schonzone: $::dre_schonzone_log"
}
;# Mitspieler: dieselben Monster loeschen wie der Host (gleiche Bausteine -> gleiche Lage); Liste kommt nach "level", also nach apply_level.
proc dre_schonzone_gast {l} {
	set z 0
	foreach e $l {
		foreach {k x y} $e break
		set ol [obj_query 0 -class $k -owner any -limit 3000]; if {$ol == 0} { set ol {} }
		foreach o $ol { set p [get_pos $o]; if {abs([lindex $p 0] - $x) < 0.05 && abs([lindex $p 1] - $y) < 0.05} { catch { del $o }; incr z; break } }
	}
	set ::dre_schonzone_log "Mitspieler: $z von [llength $l] Monstern wie beim Host entfernt"
	log "DRE Schonzone: $::dre_schonzone_log"
}

$end
$start
$before
	if { [lindex $sMsg 0] == "level" } {
$put
	if { [lindex $sMsg 0] == "dre_schonzone" } { catch { dre_schonzone_gast [lindex $sMsg 1] } ::dre_schonzone_fehler; return } ;# DreSchonzone v2 (Mitspieler)

$end
$start
$before
	net objloadingdone
    send_status_msg "loading done" 1
    load_info "waiting for players..."
$put
    catch { dre_schonzone $print:GROESSE } ::dre_schonzone_fehler ;# DreSchonzone v2 (Host, vor net objloadingdone; nach mp_karten)
    catch { if {[llength $::dre_schonzone_weg]} { send_status_msg [list dre_schonzone $::dre_schonzone_weg] } } ;# DreSchonzone v2: Mitspieler loescht dieselben

$end
$start
$before
	show_loading 0
	gametime factor 1.0
	gametime start
	call_method $go Init "SM"
$put
	catch { dre_schonzone $print:GROESSE } ::dre_schonzone_fehler ;# DreSchonzone v2 (Gefecht allein)

$end
