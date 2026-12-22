# DRE pt_wall v7 (Kopf aus v2) (Diggles-RE, eigener Code, 04.12.2026): Friedenswand ("Peacetime-Wall") fuer eigene Mehrspieler-Karten.
# Bauplan: decomp/out/e_pakete/BAUPLAN_PT_WALL.md, Abgabe decomp/out/e_pakete/PT_WALL_V1.md.
#
# Kartendatei (Karteneditor):  set dre_ptwall {MINUTEN {{x y b h} ...}}  - dieselben Rechtecke stehen auch als {0 x y b h} in {mat ...}
# (beim Start ganz normal Fels). Nach MINUTEN Spielzeit (gettime) werden genau die Zellen, die die Engine beim Kartenaufbau fuer diese
# Rechtecke von Erde zu Fels gemacht hat, wieder Erde (Material 2, grabbar) - auf allen PCs gleich (Host entscheidet, GameObserver ExecuteAll).
#
# Ablauf:
#  1. Host/allein, Kartenaufbau (multiplayer.tcl, Haupt-Interpreter): dre_ptw_apply_level legt erst die Bausteine, misst die Kandidaten-
#     Zellen (dre_ptw_vor_fels), zeichnet dann den Fels und misst noch einmal (dre_ptw_nach_fels). Wand-Zelle = vorher Erde (1/2), nachher
#     Fels (0). Zellen anderer Fels-Rechtecke (Rahmen ...) werden vorher herausgerechnet - sie bleiben immer Fels. Ergebnis (Rechteck-Stuecke
#     <= 60x60, Luecken) -> diggles_re_ptwall.txt.
#  2. Host-GameObserver (DeathMatch/Skirmish/CTF/Counter, Takt 1 s): dre_ptw_takt liest die Datei, merkt Endzeit und Stuecke als Objekt-
#     Variablen (stehen im Spielstand), meldet Start/Restzeit/Ende auf allen PCs und schickt am Ende dre_ptw_oeffnen an alle (+10 s, +60 s,
#     nach jedem Laden noch einmal - wiederholbar, aendert nur Zellen, die noch Fels sind).
#
# Schalter (nur beim Host bzw. allein, Spielordner): diggles_re_ohne_ptwall = aus; diggles_re_ptwall_min.txt = Minuten statt Kartenwert
# (z. B. 2 fuer einen Test, Kommazahl erlaubt). Protokoll: diggles_re_ptwall.log (jeder PC) und das Spiel-Log ("DRE pt_wall: ...").
# Engine-Belege: sm_draw_stone -matlist 16 16 (mp_tools.tcl apply_level) -> CStoryMgr::FelsZeichnen 0x5fc9d0: Zellen x+16 .. x+b+16 (auf
# 0..W-2 gekappt), nur Material 1/2 -> 0; get_material 0x630bb0 (Zelle = rund(x+0.5)); Huelle: dre_material, dre_form, dre_minikarte_neu.
# Tcl 8.3: kein lassign/dict/in/min/max.

proc dre_ptw_log {t} {
	catch { log "DRE pt_wall: $t" }
	catch { set fh [open diggles_re_ptwall.log a]; puts $fh "[clock format [clock seconds] -format {%d.%m. %H:%M:%S}] $t"; close $fh }
}

proc dre_ptw_ich {} {
	set i 0
	catch { set i [net localid] }
	return $i
}

# Zellen, die sm_draw_stone -matlist 16 16 fuer {typ x y b h} anfasst (FelsZeichnen: x0 = x+16, x1 = x+b+18, gekappt auf 0..W, Schleife
# x0 .. x1-2) -> {ax0 ay0 ax1 ay1} einschliesslich, {} wenn nichts in der Karte liegt
proc dre_ptw_engine_rechteck {x y b h W H} {
	set x0 [expr {$x + 16}]; if {$x0 < 0} { set x0 0 }
	set y0 [expr {$y + 16}]; if {$y0 < 0} { set y0 0 }
	set x1 [expr {$x + $b + 18}]; if {$x1 > $W} { set x1 $W }
	set y1 [expr {$y + $h + 18}]; if {$y1 > $H} { set y1 $H }
	incr x1 -2; incr y1 -2
	if {$x1 < $x0 || $y1 < $y0} { return {} }
	return [list $x0 $y0 $x1 $y1]
}

# Material der Zelle (Zellindex wie dre_material): get_material rundet x+0.5 -> mit -0.25 landet man sicher in der Zelle
proc dre_ptw_mat {x y} {
	return [get_material [list [expr {$x - 0.25}] [expr {$y - 0.25}] 0]]
}

# 1 = Zelle massiv (dre_form: Form 0), sonst 0; ohne dre_form (alte Huelle) ueber get_hmap wie dre_x_erde
proc dre_ptw_massiv {x y} {
	if {[llength [info commands dre_form]]} {
		if {![catch {dre_form $x $y} f]} {
			set n [lindex $f 0]
			if {[string is integer -strict $n] && $n >= 0} { return [expr {$n == 0}] }
		}
	}
	if {[catch {get_hmap [expr {$x + 0.5}] [expr {$y + 0.5}]} h]} { return 0 }
	return [expr {$h >= 15}]
}

# Minuten-Text je Sprache
proc dre_ptw_min_text {m de} {
	if {[string is integer -strict $m]} { set z $m } elseif {[string is double -strict $m]} { set z [format %.1f $m]; if {$de} { set z [string map {. ,} $z] } } else { set z $m }
	if {$de} {
		if {$z == 1} { return "1 Minute" }
		return "$z Minuten"
	}
	if {$z == 1} { return "1 minute" }
	return "$z minutes"
}

# Laufschrift auf DIESEM PC (jeder PC baut den Text selbst in seiner Sprache)
proc dre_ptw_meldung {art {wert 0} {quelle ""}} {
	set de 0
	catch { if {[locale] == "de"} { set de 1 } }
	set m [dre_ptw_min_text $wert $de]
	switch -- $art {
		start {
			;# v5 (Nutzer 08.12., N8): Quelle der Zeit nennen (Lobby/Karte); 0 min = Wand sofort offen
			set q ""
			if {$quelle == "Lobby"} { if {$de} { set q " (Lobby)" } else { set q " (lobby)" } } elseif {$quelle == "Karte"} { if {$de} { set q " (Karte)" } else { set q " (map)" } }
			if {[string is double -strict $wert] && $wert <= 0} {
				if {$de} { set t "Keine Friedenszeit$q - die Mittelwand ist sofort grabbar" } else { set t "No peacetime$q - the middle wall can be dug right away" }
			} elseif {$de} { set t "Friedenszeit: $m$q - die Mittelwand wird danach grabbar" } else { set t "Peacetime: $m$q - after that the middle wall can be dug" }
		}
		rest {
			set z ""; if {$wert <= 5} { set z "!" }
			if {$de} { set t "Friedenszeit: noch $m$z" } else { set t "Peacetime: $m left$z" }
		}
		ende {
			if {$de} { set t "Friedenszeit vorbei - die Wand ist jetzt grabbar" } else { set t "Peacetime is over - the wall can be dug now" }
		}
		luecken {
			if {$de} { set t "Achtung: Die Friedenswand hat $wert Luecke(n) (offene Zellen) - Details im Log diggles_re_ptwall.log" } else { set t "Warning: the peacetime wall has $wert gap(s) (open cells) - details in diggles_re_ptwall.log" }
		}
		default { return }
	}
	catch { newsticker new [dre_ptw_ich] -text $t -color {230 200 120} -priority 5.0 -time 30 }
	dre_ptw_log "Meldung $art $wert"
}

# Wand oeffnen auf DIESEM PC: Stuecke {x0 y0 x1 y1} (einschliesslich, je <= 60x60) - nur Zellen mit Material 0 werden Erde (2).
# Wiederholbar: beim zweiten Mal aendert sich nichts. Rueckgabe: Zahl geaenderter Zellen (auf allen PCs gleich).
proc dre_ptw_oeffnen {stuecke} {
	if {![llength [info commands dre_material]]} { dre_ptw_log "FEHLER: Huelle ohne dre_material - Wand bleibt zu"; return -1 }
	set n 0; set k 0
	foreach s $stuecke {
		if {[llength $s] != 4} { continue }
		foreach {x0 y0 x1 y1} $s break
		set ok 1
		foreach v $s { if {![string is integer -strict $v] || $v < 0} { set ok 0 } }
		if {!$ok || $x1 < $x0 || $y1 < $y0 || $x1 - $x0 > 62 || $y1 - $y0 > 62} { dre_ptw_log "Stueck $s abgelehnt"; continue }
		if {[catch {dre_material $x0 $y0 $x1 $y1 2 0} r]} { dre_ptw_log "dre_material $s: $r"; continue }
		incr n [expr {int($r)}]; incr k
		catch { dre_minikarte_neu $x0 $y0 $x1 $y1 }
	}
	dre_ptw_log "geoeffnet auf PC [dre_ptw_ich]: $n Zelle(n) Fels -> Erde ($k von [llength $stuecke] Stueck(en))"
	return $n
}

# ---------------------------------------------------------------------------------------------------------------------------------
# Kartenaufbau (Host bzw. allein, Haupt-Interpreter von multiplayer.tcl)

# Ersatz fuer "apply_level $level": Bausteine, Messung, Fels, Messung. Gleiche Reihenfolge wie das Original (mat ist der letzte Eintrag).
proc dre_ptw_apply_level {level W H} {
	set n [llength $level]
	set m [lindex $level [expr {$n - 1}]]
	if {$n == 0 || [lindex $m 0] != "mat"} { apply_level $level; return }
	apply_level [lrange $level 0 [expr {$n - 2}]]
	;# v7 (Nutzer 22.12.): Zufallsfuellung dabei? = Generator lief (TempRatio > 0) und lieferte mehr Bausteine als die festen der Karte.
	;# Nur dann kann eine Luecke von zufaelligen Hoehlen/Gaengen kommen - sonst gehoert sie zum Kartenentwurf (Troll Raid: 9 Zellen).
	set ::dre_ptw_zufall 1
	catch {
		set nf 0; foreach t $::temp_list { if {[lindex $t 0] != "mat"} { incr nf } }
		set tr 0; catch { set tr [expr {double($::TempRatio)}] }
		if {$tr <= 0 || $n - 1 <= $nf} { set ::dre_ptw_zufall 0 }
	}
	if {[catch {dre_ptw_vor_fels $m $W $H} f]} { dre_ptw_log "FEHLER vor dem Fels: $f" }
	apply_level [list $m]
	if {[catch {dre_ptw_nach_fels} f]} { dre_ptw_log "FEHLER nach dem Fels: $f" }
}

proc dre_ptw_vor_fels {m W H} {
	global dre_ptw_k
	catch { unset dre_ptw_k }
	set dre_ptw_k(ok) 0
	catch { file delete diggles_re_ptwall.txt }
	catch { set fh [open diggles_re_ptwall.log w]; close $fh }
	if {![info exists ::dre_ptwall]} { return }
	set min [lindex $::dre_ptwall 0]
	if {![string is double -strict $min] || $min <= 0} { dre_ptw_log "Karte: Minuten '$min' ungueltig - keine Friedenswand"; return }
	set ptl {}
	foreach r [lindex $::dre_ptwall 1] {
		if {[llength $r] != 4} { continue }
		set ok 1; foreach v $r { if {![string is integer -strict $v]} { set ok 0 } }
		if {!$ok} { continue }
		foreach {x y b h} $r break
		if {$b > 0 && $h > 0} { lappend ptl [list $x $y $b $h] }
	}
	if {![llength $ptl]} { dre_ptw_log "Karte: keine gueltigen Friedenswand-Rechtecke"; return }
	;# andere Fels-Rechtecke (Typ 0, nicht Friedenswand) - ihre Zellen bleiben Fels
	set fremd {}; set gef 0
	set n [llength $m]
	for {set i 1} {$i < $n} {incr i} {
		set r [lindex $m $i]
		if {[llength $r] < 5} { continue }
		foreach {typ x y b h} $r break
		if {[lsearch -exact $ptl [list $x $y $b $h]] >= 0} { if {$typ == 0} { incr gef }; continue }
		if {$typ != 0} { continue }
		set e [dre_ptw_engine_rechteck $x $y $b $h $W $H]
		if {[llength $e]} { lappend fremd $e }
	}
	set rahmen 0; set kand 0
	foreach r $ptl {
		foreach {x y b h} $r break
		set e [dre_ptw_engine_rechteck $x $y $b $h $W $H]
		if {![llength $e]} { dre_ptw_log "Rechteck {$r} liegt im Spiel ausserhalb der Karte"; continue }
		foreach {x0 y0 x1 y1} $e break
		for {set cx $x0} {$cx <= $x1} {incr cx} {
			for {set cy $y0} {$cy <= $y1} {incr cy} {
				if {[info exists dre_ptw_k(v,$cx,$cy)] || [info exists dre_ptw_k(r,$cx,$cy)]} { continue }
				set frei 1
				foreach f $fremd {
					foreach {fx0 fy0 fx1 fy1} $f break
					if {$cx >= $fx0 && $cx <= $fx1 && $cy >= $fy0 && $cy <= $fy1} { set frei 0; break }
				}
				if {$frei} { set dre_ptw_k(v,$cx,$cy) [dre_ptw_mat $cx $cy]; incr kand } else { set dre_ptw_k(r,$cx,$cy) 1; incr rahmen }
			}
		}
	}
	set dre_ptw_k(min) $min
	set dre_ptw_k(ok) 1
	set dre_ptw_k(info) "[llength $ptl] Rechteck(e) ($gef davon im mat), $kand Zelle(n) Kandidaten, $rahmen Zelle(n) unter anderem Fels (bleiben Fels), Karte ${W}x$H"
}

# Zellen spaltenweise zu Rechtecken zusammenfassen und in Stuecke <= 60x60 teilen. Argument: Name eines Feldes sp(x) = Liste der y.
proc dre_ptw_stuecke {feld} {
	upvar 1 $feld sp
	set fertig {}; set offen {}
	foreach x [lsort -integer [array names sp]] {
		set laeufe {}; set a ""; set z ""
		foreach y [lsort -integer $sp($x)] {
			if {$a == ""} { set a $y; set z $y } elseif {$y == $z + 1} { set z $y } elseif {$y > $z} { lappend laeufe [list $a $z]; set a $y; set z $y }
		}
		if {$a != ""} { lappend laeufe [list $a $z] }
		set neu {}
		foreach l $laeufe {
			set i 0; set g -1
			foreach o $offen {
				if {[lindex $o 0] == [lindex $l 0] && [lindex $o 1] == [lindex $l 1] && [lindex $o 3] == $x - 1} { set g $i; break }
				incr i
			}
			if {$g >= 0} {
				set o [lindex $offen $g]; set offen [lreplace $offen $g $g]
				lappend neu [list [lindex $o 0] [lindex $o 1] [lindex $o 2] $x]
			} else { lappend neu [list [lindex $l 0] [lindex $l 1] $x $x] }
		}
		foreach o $offen { lappend fertig $o }
		set offen $neu
	}
	foreach o $offen { lappend fertig $o }
	set st {}
	foreach o $fertig {
		foreach {y0 y1 x0 x1} $o break
		for {set a $x0} {$a <= $x1} {incr a 60} {
			set b [expr {$a + 59}]; if {$b > $x1} { set b $x1 }
			for {set c $y0} {$c <= $y1} {incr c 60} {
				set d [expr {$c + 59}]; if {$d > $y1} { set d $y1 }
				lappend st [list $a $c $b $d]
			}
		}
	}
	return $st
}

proc dre_ptw_nach_fels {} {
	global dre_ptw_k
	if {![info exists dre_ptw_k(ok)] || !$dre_ptw_k(ok)} { return }
	set nz 0; set nl 0; set nf 0; set lpos {}
	foreach k [array names dre_ptw_k v,*] {
		foreach {- cx cy} [split $k ,] break
		set vor $dre_ptw_k($k)
		set nach [dre_ptw_mat $cx $cy]
		set mas [dre_ptw_massiv $cx $cy]
		if {($vor == 1 || $vor == 2) && $nach == 0} { lappend sp($cx) $cy; incr nz }
		if {!$mas || $nach != 0} {
			incr nl
			lappend lpos [list $cx $cy]
		} elseif {$vor == 0} { incr nf }
	}
	set lpos [lrange [lsort -index 0 -integer [lsort -index 1 -integer $lpos]] 0 9]
	set st {}
	if {$nz} { set st [dre_ptw_stuecke sp] }
	set min $dre_ptw_k(min)
	set quelle "Karte"
	# v3 (Plan 0612 E2, Huelle ab nacht101e): Lobby-Wahl "MINUTEN KARTENDATEI" (Host schreibt sie beim Klick in der Lobby-Zeile
	# "Friedenswand"); gilt nur fuer dieselbe Karte, wird nach dem Lesen geloescht. Vorrang vor dem Test-Schalter.
	if {![catch { set fh [open diggles_re_ptwall_lobby.txt r]; set s [string trim [read $fh]]; close $fh }]} {
		catch { file delete diggles_re_ptwall_lobby.txt }
		set lm [lindex $s 0]; set lk [lindex $s 1]; set gk "?"; catch { set gk [file tail $::GameSave] }
		if {[string is double -strict $lm] && $lm >= 0 && $lm <= 1440 && [string equal -nocase $lk $gk]} { set min $lm; set quelle "Lobby" } else { dre_ptw_log "Lobby-Datei '$s' passt nicht zu $gk - verworfen" }
	}
	if {$quelle == "Karte" && ![catch { set fh [open diggles_re_ptwall_min.txt r]; set s [string trim [read $fh]]; close $fh }]} {
		set s [lindex $s 0]
		if {[string is double -strict $s] && $s > 0 && $s <= 1440} { set min $s; set quelle "Schalter diggles_re_ptwall_min.txt" } else { dre_ptw_log "Schalter diggles_re_ptwall_min.txt: '$s' ungueltig (0 < Minuten <= 1440) - Kartenwert"; }
	}
	set karte "?"; catch { set karte $::GameSave }
	dre_ptw_log "Kartenaufbau $karte: $dre_ptw_k(info); Wand-Zellen $nz in [llength $st] Stueck(en), Luecken $nl, Bausteinfels in der Wand $nf; Dauer $min min ($quelle)"
	if {$nl} { dre_ptw_log "LUECKEN (offen oder nicht Fels, erste 10): $lpos" }
	if {$nf} { dre_ptw_log "Hinweis: $nf Zelle(n) waren schon vor dem Fels Fels (Baustein) - sie bleiben Fels" }
	if {!$nz} { dre_ptw_log "WARNUNG: keine Wand-Zelle gefunden (steht das Rechteck auch in {mat ...}?) - es wird nichts geoeffnet" }
	set fh [open diggles_re_ptwall.txt w]
	if {$quelle != "Lobby" && $quelle != "Karte"} { set quelle "Karte" }
	set zf 1; catch { set zf $::dre_ptw_zufall }
	if {$nl && $zf} { dre_ptw_log "Luecken-Meldung: ja (Zufallsfuellung)" } elseif {$nl} { dre_ptw_log "Luecken-Meldung: nein (nur feste Bausteine = Kartenentwurf)" }
	puts $fh [list version 1 zeit [clock seconds] karte $karte min $min stuecke $st zellen $nz luecken $nl lpos $lpos fels $nf quelle $quelle zufall $zf]
	close $fh
	catch { unset dre_ptw_k }
}

# ---------------------------------------------------------------------------------------------------------------------------------
# Laufzeit beim Host (GameObserver des Hosts, Takt 1 s Spielzeit). Merker = Objekt-Variablen (stehen im Spielstand).

# Befehl auf allen PCs je genau einmal ausfuehren (nur im Observer des eigenen Platzes; KI-Observer beim Host ueberspringen)
proc dre_ptw_alle {befehl} {
	set code "set dre_i 0; catch {set dre_i \[net localid\]}; if {\[get_owner this\] == \$dre_i} {if {!\[llength \[info commands dre_ptw_meldung\]\]} {catch {call scripts/misc/dre_ptwall.tcl}}; catch {$befehl}}"
	if {[catch {call_method this ExecuteAll $code} f]} {
		dre_ptw_log "ExecuteAll: $f - nur auf diesem PC"
		catch { eval $befehl }
	}
}

proc dre_ptw_oeffnen_senden {} {
	global dre_ptw_stuecke
	set l $dre_ptw_stuecke
	;# in Paketen zu 20 Stuecken (kurze RPC-Zeilen)
	while {[llength $l]} {
		dre_ptw_alle "dre_ptw_oeffnen [list [lrange $l 0 19]]"
		set l [lrange $l 20 [llength $l]]
	}
}

proc dre_ptw_takt {} {
	global dre_ptw_ende dre_ptw_stuecke dre_ptw_zuletzt dre_ptw_offen dre_ptw_t dre_ptw_dauer dre_ptw_wdh
	set t [gettime]
	;# Prozeduren gibt es nach dem Laden eines Spielstands nicht mehr -> Merker-Prozedur fehlt = frisch geladen
	set geladen 0
	if {![llength [info commands dre_ptw_seit_laden]]} { proc dre_ptw_seit_laden {} {}; set geladen 1 }
	if {![info exists dre_ptw_ende]} {
		if {![file exists diggles_re_ptwall.txt]} { return }
		set fh [open diggles_re_ptwall.txt r]; set d [read $fh]; close $fh
		catch { file delete diggles_re_ptwall.txt }
		if {[catch {array set w $d}] || ![info exists w(version)] || ![info exists w(stuecke)]} { dre_ptw_log "diggles_re_ptwall.txt unlesbar - keine Friedenswand"; return }
		if {[catch {expr {[clock seconds] - $w(zeit)}} alt] || $alt > 1800 || $alt < -60} { dre_ptw_log "diggles_re_ptwall.txt ist alt ($alt s) - ignoriert"; return }
		if {$t > 300} { dre_ptw_log "diggles_re_ptwall.txt erst bei Spielzeit [format %.0f $t] s gefunden (geladener Spielstand?) - ignoriert"; return }
		set dre_ptw_dauer $w(min)
		set dre_ptw_ende [expr {$t + $w(min) * 60.0}]
		set dre_ptw_stuecke $w(stuecke)
		set dre_ptw_offen 0
		set dre_ptw_wdh {}
		set dre_ptw_t $t
		set dre_ptw_zuletzt [expr {int(ceil($w(min)))}]
		dre_ptw_log "Host: Friedenszeit $w(min) min ab Spielzeit [format %.0f $t] s bis [format %.0f $dre_ptw_ende] s, [llength $w(stuecke)] Stueck(e), $w(zellen) Zelle(n)"
		set q ""; if {[info exists w(quelle)]} { set q $w(quelle) }
		dre_ptw_alle "dre_ptw_meldung start $w(min) $q"
		if {$w(luecken) > 0 && [info exists w(zufall)] && !$w(zufall)} {
			dre_ptw_log "Host: $w(luecken) Luecke(n) nur aus festen Bausteinen (Kartenentwurf) - keine Meldung (v7), erste: $w(lpos)"
		} elseif {$w(luecken) > 0} {
			dre_ptw_log "Host: Achtung $w(luecken) Luecke(n), erste: $w(lpos)"
			dre_ptw_alle "dre_ptw_meldung luecken $w(luecken)"
		}
		return
	}
	if {![info exists dre_ptw_t] || $t < $dre_ptw_t - 1 || $t > $dre_ptw_t + 30} { set geladen 1 }
	set dre_ptw_t $t
	if {$dre_ptw_offen} {
		if {$geladen} { dre_ptw_log "Host: nach dem Laden - Wand ist offen, Oeffnen noch einmal an alle"; dre_ptw_oeffnen_senden; return }
		if {[llength $dre_ptw_wdh] && $t >= [lindex $dre_ptw_wdh 0]} {
			set dre_ptw_wdh [lrange $dre_ptw_wdh 1 end]
			dre_ptw_log "Host: Oeffnen wiederholt (Absicherung)"
			dre_ptw_oeffnen_senden
		}
		return
	}
	if {$t >= $dre_ptw_ende} {
		set dre_ptw_offen 1
		set dre_ptw_wdh [list [expr {$t + 10}] [expr {$t + 60}]]
		dre_ptw_log "Host: Friedenszeit vorbei bei Spielzeit [format %.0f $t] s - Wand wird auf allen PCs Erde"
		dre_ptw_oeffnen_senden
		dre_ptw_alle "dre_ptw_meldung ende 0"
		return
	}
	set rest [expr {int(ceil(($dre_ptw_ende - $t) / 60.0))}]
	if {$geladen} {
		dre_ptw_log "Host: nach dem Laden noch $rest min (Ende bei Spielzeit [format %.0f $dre_ptw_ende] s)"
		dre_ptw_alle "dre_ptw_meldung rest $rest"
		set dre_ptw_zuletzt $rest
		return
	}
	if {$rest != $dre_ptw_zuletzt} {
		if {$rest <= 5 || $rest % 10 == 0} { dre_ptw_alle "dre_ptw_meldung rest $rest" }
		set dre_ptw_zuletzt $rest
	}
}
