;# Diggles-RE endfenster_statistik v3 (eigener Code, Plan 1212 Punkt 4, Nutzer 10.12.): Partie-Statistik im Sieg-/Niederlagefenster.
;# Ablauf: Am Partie-Ende packt der Host (GameObserver, *WinCondition) Spielzeit, Sieger, Namen und die Zaehlung von partie_statistik
;# (diggles_re_statistik.tcl, nur der Host zaehlt) in eine Liste und schickt sie mit der Siegmeldung per ExecuteAll an alle PCs
;# (dre_ende_merken -> diggles_re_endstat.tcl; Gaeste schreiben daraus auch diggles_re_statistik.json fuer "Letzte Partien").
;# Die Textfenster Win_*/Lose_* rufen dre_endfenster_tabelle: Zeile "Partie vorbei - gewonnen hat ..." (nur Verlierer), dann die
;# Tabelle (Spaltenkoepfe = Spielsymbole; v2: ohne Zeichen vor den Namen, verarbeitete Rohstoffe, vorher frisch gezaehlt). Beim Ausscheiden waehrend der Partie gibt es keine
;# frische Datei -> nur "Verloren" wie bisher. Allein (SM) packt der eigene PC die Werte.

proc dre_ende_namen {} {
	set n {}
	if {![catch {open diggles_re_partie_namen.txt r} f]} {
		while {[gets $f z] >= 0} { if {[llength $z] >= 3} { lappend n [list [lindex $z 0] [lindex $z 1] [lindex $z 2]] } }
		close $f
	}
	return $n
}

proc dre_ende_paket {modus sieger} {
	set st {}; set zeit 0; set id 0
	;# v2 (Nutzer 11.12.): erst frisch nachzaehlen (Tode/Verarbeitung der letzten Sekunden), sonst bis zu 5 s alter Stand
	catch { if {![llength [info commands dre_stat_jetzt]]} { call scripts/misc/dre_stat.tcl }; dre_stat_jetzt }
	if {[file exists diggles_re_statistik.tcl] && ![catch {source diggles_re_statistik.tcl}]} {
		catch {set zeit [expr {int($::dre_stat(zeit))}]}
		catch {set id $::dre_stat(id)}
		for {set p 0} {$p < 8} {incr p} {
			if {![info exists ::dre_stat($p,on)]} { continue }
			set z [list $p]
			foreach k {zw zwmax geb tod pst eis gold kri bau baumax erf} { set v 0; catch {set v [expr {int($::dre_stat($p,$k))}]}; lappend z $v }
			lappend st $z
		}
	}
	if {$zeit == 0} { catch {set zeit [expr {int([gettime])}]} }
	set namen [dre_ende_namen]
	;# v4 (Review 12.12.): allein (SM) gibt es keine Lobby - die Datei stammt dann von einer frueheren Mehrspieler-Partie
	if {$modus == "SM"} { set namen {} }
	;# nur Parteien aus der Lobby (Spieler und KI) - Story-/Restbesitzer (z. B. freie Startplaetze) nicht in die Tabelle
	if {[llength $namen]} {
		set pl {}; foreach n $namen { lappend pl [lindex $n 0] }
		set st2 {}; foreach z $st { if {[lsearch -exact $pl [lindex $z 0]] >= 0} { lappend st2 $z } }
		set st $st2
		;# v3 (Test 12.12.): Lobby-Parteien ohne Zaehlung (z. B. sofort aufgegeben, bevor der 5-s-Takt die Zwerge sah) trotzdem als Zeile mit 0
		foreach n $namen {
			set p [lindex $n 0]; set da 0
			foreach z $st { if {[lindex $z 0] == $p} { set da 1; break } }
			if {!$da} { lappend st [list $p 0 0 0 0 0 0 0 0 0 0 0] }
		}
	}
	return [list $modus $sieger $zeit $id $namen $st]
}

proc dre_ende_merken {paket} {
	if {[info exists ::dre_ende_gemerkt] && $::dre_ende_gemerkt == $paket} { return }
	set ::dre_ende_gemerkt $paket
	set ::dre_ende_da 1
	;# ExecuteAll laeuft ueber alle 8 Beobachter (je eigener Interpreter) -> gleichen Endstand nur einmal je PC verarbeiten (Datei vergleichen)
	if {[file exists diggles_re_endstat.tcl] && [clock seconds] - [file mtime diggles_re_endstat.tcl] < 60 && ![catch {open diggles_re_endstat.tcl r} f]} {
		set alt [string trim [read $f]]; close $f
		if {$alt == [list set ::dre_end $paket]} { return }
	}
	catch {textwin hide}   ;# ein noch offenes Fenster gleichen Namens zeichnet "textwin run" sonst nicht neu (Test 11.12.)
	if {[catch {
		set f [open diggles_re_endstat.tcl.neu w]; puts $f [list set ::dre_end $paket]; close $f
		file rename -force diggles_re_endstat.tcl.neu diggles_re_endstat.tcl
	} fehler]} { log "DRE endfenster_statistik: Schreiben fehlgeschlagen: $fehler" }
	set ich 0; catch {set ich [net localid]}
	log "DRE endfenster_statistik: Endstand gemerkt (ich $ich, Modus [lindex $paket 0], Sieger [lindex $paket 1], [llength [lindex $paket 5]] Parteien)"
	;# Gast: partie_statistik zaehlt dort nicht -> Endstand fuer "Letzte Partien" (Modmanager) selbst schreiben
	if {$ich != 0 && [lindex $paket 3] != 0} {
		catch {
			set sp {}
			foreach z [lindex $paket 5] {
				set e "{\"partei\":[lindex $z 0]"; set i 1
				foreach k {zw zwmax geb tod pst eis gold kri bau baumax erf} { append e ",\"$k\":[lindex $z $i]"; incr i }
				lappend sp "$e}"
			}
			set f [open diggles_re_statistik.json.neu w]
			puts $f "{\"id\":[lindex $paket 3],\"spielzeit\":[lindex $paket 2],\"stand\":[clock seconds],\"ich\":$ich,\"mp\":1,\"spieler\":\[[join $sp ,]\]}"
			close $f
			file rename -force diggles_re_statistik.json.neu diggles_re_statistik.json
		}
	}
}

;# --- Textfenster ---
proc dre_ende_tx {de en pl} {   ;# v2 (16.12.): Polnisch (ASCII wie die Laufschrift), sonst englisch
	set l en; catch {set l [locale]}
	if {$l == "de"} { return $de }
	if {$l == "pl"} { return $pl }
	return $en
}
proc dre_ende_name {p namen} {
	foreach n $namen { if {[lindex $n 0] == $p} { if {[lindex $n 1] == 2} { return "[dre_ende_tx KI AI SI] [expr {$p + 1}]" }; return [lindex $n 2] } }
	return "[dre_ende_tx Spieler Player Gracz] [expr {$p + 1}]"
}

proc dre_endfenster_tabelle {} {
	if {![file exists diggles_re_endstat.tcl] || [clock seconds] - [file mtime diggles_re_endstat.tcl] > 120} { return }
	if {[catch {source diggles_re_endstat.tcl}] || ![info exists ::dre_end]} { return }
	foreach {modus sieger zeit id namen st} $::dre_end break
	set ich 0; catch {set ich [net localid]}
	if {[lsearch -exact $sieger $ich] < 0 && [llength $sieger]} {
		set wer {}; foreach s $sieger { lappend wer [dre_ende_name $s $namen] }
		layout print "/p/(ac,fn1)[dre_ende_tx "Partie vorbei - gewonnen hat" "Game over - winner:" "Koniec gry - wygrywa:"] [join $wer {, }]/p"
	}
	set h [expr {$zeit / 3600}]; set m [expr {($zeit / 60) % 60}]; set s [expr {$zeit % 60}]
	set uhr [expr {$h ? [format "%d:%02d:%02d" $h $m $s] : [format "%d:%02d" $m $s]}]
	layout print "/p/(ac,fn0)[dre_ende_tx Partie-Statistik "Game statistics" "Statystyki gry"]  -  [dre_ende_tx Spielzeit "Game time" "Czas gry"] $uhr/p"
	set sym {Zipfelmuetze Fruchtbarkeitstrank Grabstein Pilzstamm Eisenerz Golderz Kristallerz Aufbau Labor}
	set x0 165; set dx 40
	layout print "/(al,fn0)"
	set x $x0
	foreach i $sym { layout print "/(ta$x)/(iidata/gui/icons/$i.tga)"; incr x $dx }
	layout print "/p"
	;# Sieger zuerst, dann nach Spielernummer
	set zeilen {}
	foreach z $st { if {[lsearch -exact $sieger [lindex $z 0]] >= 0} { lappend zeilen $z } }
	foreach z $st { if {[lsearch -exact $sieger [lindex $z 0]] < 0} { lappend zeilen $z } }
	foreach z $zeilen {
		set p [lindex $z 0]
		set nm [string range [dre_ende_name $p $namen] 0 17]
		;# zw zwmax geb tod pst eis gold kri bau baumax erf -> Zwerge(max) Geburten Tode Pilzstaemme Eisenerz Golderz Kristallerz (verarbeitet) Gebaeude(max) Erfindungen
		set werte [list [lindex $z 2] [lindex $z 3] [lindex $z 4] [lindex $z 5] [lindex $z 6] [lindex $z 7] [lindex $z 8] [lindex $z 10] [lindex $z 11]]
		layout print "/(ta22)$nm"
		set x [expr {$x0 + 12}]
		foreach v $werte { layout print "/(ta$x)$v"; incr x $dx }
		layout print "/p"
	}
}
