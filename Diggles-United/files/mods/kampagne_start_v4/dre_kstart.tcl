# DRE kampagne_start v4 (Diggles-RE, eigener Code, Schicht 01.12., M1 - Nutzer 30.11. 21:40: "+Zwerge, Werkzeug, Waffen, Erfahrung wirksam machen")
# Beim Start einer NEUEN Kampagne bekommen Host (Zeile k0) und Gast (Zeile k5) aus dem Modmanager (Parteien -> Kampagne) einmal ihre
# Startausstattung: +Zwerge, Werkzeug- und Waffenpaket, Erfahrung (alle +%, einzelne Fertigkeiten e_*), Gehirngroesse - wie im freien
# Mehrspieler (mpinfoobjs.tcl dre_partei_ausstatten). Nur in der ersten Welt (Kartenversatz 0 0), in den ersten 15 Spielminuten und
# einmal je Spieler (Merker ::dre_kstart_<platz> im StoryMgr, steht im Spielstand des Hosts; der Gast meldet seinen per Koop-Zeile).
# Nie nachtraeglich in einer laufenden Kampagne. Jeder PC stattet nur die eigenen Zwerge aus (z_spare_main ruft mit dem eigenen Platz).
proc dre_kstart_wert {ich k std} {
	set dat [expr {[net localid] == 0 ? "diggles_re_parteien.txt" : "diggles_re_kparteien_gast.txt"}]
	set w $std
	catch {
		set f [open $dat r]; set t [read $f]; close $f
		foreach z [split $t "\n"] {
			if {[llength $z] == 2 && [lindex $z 0] == "k$ich"} {
				set e [lindex $z 1]; set i [lsearch -exact $e $k]
				if {$i >= 0 && $i % 2 == 0} { set w [lindex $e [expr {$i + 1}]] }
			}
		}
	}
	if {$w == "original" || $w == ""} { return $std }
	return $w
}
# v4 (09.12., Nutzer: Koop-Kampagne als Lobby-Modus): Startzwerge JE SPIELER kommen aus der Lobby-Zeile "Zwerge" (5..10). Die Huelle schreibt
# sie bei Go in diggles_re_koop_zwerge.txt (nur fuer diesen Start). Host = Zahl - 5 dazu; der Gast bekommt denselben Zuschlag mit der
# Startausstattungs-Zeile des Hosts (dre_koop_kparteien_ks, Schluessel zwerge). Die Kampagnen-Einstellung "+Zwerge" im Modmanager gibt es nicht mehr.
proc dre_kstart_zwerge {ich} {
	if {[net localid] == 0} {
		set n 0; catch { set f [open diggles_re_koop_zwerge.txt r]; set n [string trim [read $f]]; close $f }
		if {[string is integer -strict $n] && $n > 5 && $n <= 10} { return [expr {$n - 5}] }
		return 0
	}
	set n [dre_kstart_wert $ich zwerge 0]
	if {[string is integer -strict $n] && $n > 0 && $n <= 5} { return $n }
	return 0
}
proc dre_kstart_ausstatten {g ich} {
	set wz [dre_kstart_wert $ich werkzeug keine]; set wf [dre_kstart_wert $ich waffen keine]
	switch -- $wf {
		einfach { set kl {Keule Schild Steinschleuder} }
		gut     { set kl {Schwert Metallschild PfeilUndBogen} }
		profi   { set kl {Lichtschwert Kristallschild Buechse} }
		default { set kl {} }
	}
	switch -- $wz {
		einfach { set kl [concat $kl {Holzkiepe Reithamster}] }
		gut     { set kl [concat $kl {Grosse_Holzkiepe Reithamster Presslufthammer}] }
		profi   { set kl [concat $kl {Grosse_Holzkiepe Hoverboard Kristallstrahl}] }
	}
	set n 0
	foreach k $kl { catch { set i [new $k]; set_owner $i $ich; if {[inv_check $g $i]} { inv_add $g $i; incr n } else { del $i } } }
	set e [dre_kstart_wert $ich erfahrung 0]; if {![string is double -strict $e]} { set e 0 }
	array set mind {}
	switch -- $wf {
		gut   { array set mind {exp_F_Sword 0.0903 exp_F_Defense 0.0503 exp_F_Ballistic 0.0603} }
		profi { array set mind {exp_F_Twohanded 0.1403 exp_F_Defense 0.0803 exp_F_Ballistic 0.1203} }
	}
	set geaendert 0
	foreach {a k} {exp_Holz e_holz exp_Metall e_metall exp_Stein e_stein exp_Service e_service exp_Energie e_energie exp_Nahrung e_nahrung exp_Transport e_transport exp_F_Kungfu e_faust exp_F_Sword e_schwert exp_F_Twohanded e_zweihand exp_F_Ballistic e_fern exp_F_Defense e_abwehr} {
		if {[catch {set alt [get_attrib $g $a]}]} { continue }
		set v $alt
		set w [dre_kstart_wert $ich $k ""]
		if {$w != "" && [string is double -strict $w]} { set v [expr {$w / 100.0 + 0.00002}] } elseif {$e > 0} { set v [expr {$v + $e / 100.0}] }
		if {[info exists mind($a)] && $v < $mind($a)} { set v $mind($a) }
		if {$v > 1.0} { set v 1.0 }
		if {$v != $alt} { catch { set_attrib $g $a $v }; set geaendert 1 }
	}
	set hirn [dre_kstart_wert $ich gehirn ""]
	if {$hirn != "" && [string is double -strict $hirn]} {
		catch { set_attrib $g atr_ExpMax [expr {$hirn / 100.0}] }
	} elseif {$geaendert} {
		set s 0.0
		foreach a {exp_Holz exp_Metall exp_Stein exp_Service exp_Energie exp_Nahrung exp_Transport exp_F_Kungfu exp_F_Twohanded exp_F_Ballistic exp_F_Defense exp_F_Sword} { catch { set s [expr {$s + [get_attrib $g $a]}] } }
		catch { if {[get_attrib $g atr_ExpMax] < $s} { set_attrib $g atr_ExpMax $s } }
	}
	return $n
}
proc dre_kstart_pruefen {ich} {
	if {[catch {is_storymgr} dre_sm] || !$dre_sm} { return }          ;# nur Kampagne
	if {[file exists diggles_re_koop_vorbau.txt]} { return }          ;# v4: Huelle baut gerade den frischen Kampagnen-Start fuer die Mehrspieler-Lobby
	if {$ich != 0 && $ich != 5} { return }
	if {[gettime] > 900 || [gettime] < 0} { return }
	set ofs {1 1}; catch { set ofs [map getoffset] }
	if {[lindex $ofs 0] != 0 || [lindex $ofs 1] != 0} { return }     ;# nicht die erste Welt
	set smo [lindex [obj_query 0 -class StoryMgr -limit 1] 0]
	if {$smo == "" || $smo == 0} { return }
	if {[obj_eval $smo [list info exists ::dre_kstart_$ich]]} { return }
	set zl [lnand 0 [obj_query 0 -class Zwerg -owner $ich -cloaked 1 -limit 100]]
	if {![llength $zl]} { return }                                     ;# Zwerge noch nicht da (Gast-Siedlung entsteht erst)
	if {[net localid] != 0 && ![file exists diggles_re_kparteien_gast.txt]} { return }   ;# Gast: Werte des Hosts noch nicht da
	obj_eval $smo [list set ::dre_kstart_$ich [gettime]]
	;# v3 (01.12., Koop-Test M1): Diese Datei laeuft im Interpreter des Zwergs (call aus z_spare_main) - dort gibt es dre_koop_senden nicht,
	;# der catch verschluckte das, der Host bekam die Meldung nie. Direkt in die Sende-Datei schreiben (wie dre_koop_senden).
	if {[net localid] != 0} { catch { set f [open diggles_re_netz_aus.txt a]; puts $f "dre_koop_kstart_fertig $ich"; close $f } }
	set n [dre_kstart_zwerge $ich]
	set neu {}
	if {[string is integer -strict $n] && $n > 0} {
		set p [get_pos [lindex $zl 0]]
		for {set i 0} {$i < $n && $i < 25} {incr i} {
			set q $p; catch { set q [get_place -center $p -circle 5 -nearpos $p] }
			if {[lindex $q 0] < 0} { set q $p }
			set z [new Zwerg]; set_pos $z $q; set_autolight $z 1; set_owner $z $ich; catch { call_method $z init }
			lappend neu $z
		}
	}
	set teile 0
	foreach z [concat $zl $neu] { catch { incr teile [dre_kstart_ausstatten $z $ich] } }
	set txt "DRE kampagne_start: Platz $ich - [llength $neu] Zwerg(e) dazu, [llength [concat $zl $neu]] ausgestattet ($teile Gegenstaende; Werkzeug [dre_kstart_wert $ich werkzeug keine], Waffen [dre_kstart_wert $ich waffen keine], Erfahrung +[dre_kstart_wert $ich erfahrung 0] %)"
	log $txt; catch { dre_log $txt }
}
