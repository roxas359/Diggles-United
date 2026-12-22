# DRE alter_sync v2 (Diggles-RE, eigener Code, Plan v1.1.6 Punkt 2, Mitspieler-Test 21.12.): Alter der Zwerge und Pilz-Bilder im Mehrspieler.
# Befund: Jeder PC legt die Zwerge des anderen als Kopie an; deren Anlege-Skript (zwerg.tcl / z_methods.tcl init) setzt ::birthtime und das
# Attribut GnomeAge mit eigenen Werten (Startzwerge: Alter je nach Zahl der Zwerge von Spieler 0 auf DIESEM PC), und die Freizeit verschiebt
# ::birthtime nur beim Besitzer (z_spare_main.tcl, fincr birthtime). Die F3-Liste las ::birthtime der Kopie -> auf jedem PC andere Alter.
# Jetzt: Jeder PC schreibt fuer seine SELBST GESTEUERTEN Zwerge/Babys ::birthtime ins Attribut GnomeAge (bei Aenderung > 1 s, alle 60 s alle);
# geaenderte Attribute schickt die Engine an alle Mitspieler (Sammler 0x5b4e90, Aenderungsliste). Die F3-Seite nimmt fuer fremde Zwerge das
# Attribut (info_gnomes.tcl, Mod alter_sync). Gilt in jeder Mehrspieler-Art, auch zwischen Gegnern (nur Anzeige-Wert, nichts Geheimes).
# Pilze: Das Wachstumsbild setzt nur der steuernde PC (pilz.tcl); beim Spielstart kamen auf dem anderen PC ausgewachsene Pilze klein an
# (Bild wachsen01, Alter aber 3 - Ernte gab volle Beute). Jetzt setzt jeder PC fuer fremd gesteuerte Pilze das Bild nach dem Attribut
# PilzAge (wie die Huelle beim Empfang, Fix Pilze 08.11.), nur wenn sich das Alter seit dem letzten Mal geaendert hat.
# Aufruf: dre_mp_mat_takt (alle 3 s auf jedem PC im Netzspiel, Huelle).
# v2 (Review Schicht 2412, Fund 6): Die Merklisten (::dre_as_psend, ::dre_as_pilz) liegen im festen Haupt-Interpreter und ueberlebten das Ende
# einer Partie -> in der naechsten Partie (gleiche Objektnummer, gleiche Stufe) blieb ein falsches Pilzbild stehen. Jetzt geleert, wenn seit
# dem letzten Aufruf mehr als 15 s vergangen sind (Lobby/Laden dazwischen) oder die Spielzeit zurueckspringt.

proc dre_as_frisch {} {
	set j [clock seconds]; set t ""; catch { set t [gettime] }
	set neu 0
	if {![info exists ::dre_as_wach] || $j - $::dre_as_wach > 15 || $j < $::dre_as_wach} { set neu 1 }
	if {[string is double -strict $t] && [info exists ::dre_as_zeit] && $t + 5 < $::dre_as_zeit} { set neu 1 }
	if {$neu} { catch { unset ::dre_as_psend }; catch { unset ::dre_as_pilz }; catch { unset ::dre_as_voll }; catch { unset ::dre_as_pvoll } }
	set ::dre_as_wach $j
	if {[string is double -strict $t]} { set ::dre_as_zeit $t }
	return $neu
}

proc dre_alter_sync_takt {} {
	if {[catch {get_local_player} ich] || ![string is integer -strict $ich] || $ich < 0} { return 0 }
	catch { dre_as_frisch }
	set st [expr {[info commands dre_steuerung] != ""}]
	set jetzt [clock seconds]
	set voll 0
	if {![info exists ::dre_as_voll] || $jetzt - $::dre_as_voll >= 60 || $jetzt < $::dre_as_voll} { set ::dre_as_voll $jetzt; set voll 1 }
	set n 0
	set l [obj_query 0 -type {gnome baby} -owner $ich]
	if {$l == 0} { set l {} }
	foreach z $l {
		if {$st && ([catch {dre_steuerung $z} s] || ![string is double -strict $s] || int($s) != $ich)} { continue }   ;# nur selbst gesteuerte
		if {[catch {obj_eval $z {set ::birthtime}} bt] || ![string is double -strict $bt]} { continue }
		set at ""; catch { set at [get_attrib $z GnomeAge] }
		if {!$voll && [string is double -strict $at] && abs($at - $bt) <= 1.0} { continue }
		catch { set_attrib $z GnomeAge $bt; incr n }
	}
	;# Pilze (Nachtest 22.12., Troll Raid, Linux Gast): Beim Gast kommt das Attribut PilzAge der Start-Pilze gar nicht an (alle 36 Kopien 0.0,
	;# gesteuert vom Host) - die Wuchs-Schritte laufen beim Host in den ersten Sekunden, waehrend der Gast noch laedt. Daher schickt jeder PC
	;# fuer SELBST GESTEUERTE Pilze "Nummer Stufe" als MP-Zeile (dre_mp_pilzbild, Huelle: dre_mp_* in allen MP-Arten, Host reicht weiter):
	;# geaenderte sofort, alle 30 s alle. Der Empfaenger setzt nur bei fremd gesteuerten Pilzen das Bild (wie pilz.tcl / Huelle Fix Pilze).
	set p [obj_query 0 -class Pilz -limit 2000]
	if {$p == 0} { set p {} }
	set pvoll 0
	if {![info exists ::dre_as_pvoll] || $jetzt - $::dre_as_pvoll >= 30 || $jetzt < $::dre_as_pvoll} { set ::dre_as_pvoll $jetzt; set pvoll 1 }
	set zeilen {}; set z {}; set pn 0
	foreach q $p {
		if {$st && ([catch {dre_steuerung $q} s] || ![string is double -strict $s] || int($s) != $ich)} { continue }   ;# nur selbst gesteuerte
		if {[catch {get_attrib $q PilzAge} a] || ![string is double -strict $a]} { continue }
		set a [expr {int($a + 0.5)}]; if {$a < 0} { set a 0 }; if {$a > 3} { set a 3 }
		if {!$pvoll && [info exists ::dre_as_psend($q)] && $::dre_as_psend($q) == $a} { continue }
		set ::dre_as_psend($q) $a
		lappend z $q $a; incr pn
		if {[llength $z] >= 60} { lappend zeilen $z; set z {} }
	}
	if {[llength $z]} { lappend zeilen $z }
	if {[llength $zeilen]} {
		catch { set f [open diggles_re_netz_aus.txt a]; foreach z $zeilen { puts $f "dre_mp_pilzbild $z" }; close $f }
	}
	if {![info exists ::dre_as_log] && ($n || $pn)} { set ::dre_as_log 1; catch { dre_log "DRE alter_sync v2: $n Geburtszeit(en) gesendet, $pn Pilz-Stufe(n) gesendet (erstes Mal)" } }
	return [expr {$n + $pn}]
}

# Empfang (Aufruf ueber dre_mp_pilzbild in dre_mp_material.tcl): Paare "Nummer Stufe"; nur Pilze, die ein ANDERER PC steuert; Bild nur bei Aenderung.
proc dre_as_pilzbild {l} {
	if {[catch {get_local_player} ich] || ![string is integer -strict $ich] || $ich < 0} { return 0 }
	catch { dre_as_frisch }
	set st [expr {[info commands dre_steuerung] != ""}]
	set bild {pilz.wachsen01 pilz.wachsen02 pilz.wachsen03 pilz.standard}
	set n 0
	foreach {q a} $l {
		if {![string is integer -strict $q] || ![string is integer -strict $a] || $a < 0 || $a > 3} { continue }
		if {[catch {obj_valid $q} ok] || !$ok || [catch {get_objclass $q} kl] || $kl != "Pilz"} { continue }
		if {$st && ([catch {dre_steuerung $q} s] || ![string is double -strict $s] || int($s) == $ich)} { continue }   ;# eigene Pilze nie
		if {[info exists ::dre_as_pilz($q)] && $::dre_as_pilz($q) == $a} { continue }
		set ::dre_as_pilz($q) $a
		catch { set_anim $q [lindex $bild $a] 0 0; if {$a == 3} { set_lock $q 0 } }
		incr n
	}
	if {$n && ![info exists ::dre_as_plog]} { set ::dre_as_plog 1; catch { dre_log "DRE alter_sync v2: $n Pilz-Bild(er) vom steuernden PC gesetzt (erstes Mal)" } }
	return $n
}
