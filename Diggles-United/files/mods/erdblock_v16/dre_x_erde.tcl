# Diggles-RE Extra 3 "Erdblock setzen" - v9 (04.12.: nur Gaenge/Schaechte bis 3 Zellen, immer ein Quader) - v6 (Solo 29.11. abends, Nutzertest 16:35: ganzer Block, Schacht von oben, lose Gegenstaende beiseite) - v2 (27.11., Nutzerwunsch: im Koop testen), eigener Code.
# v2: Bedienung im Spiel - Zwerg mit Stein auswaehlen, mit ALT in einen offenen Gang klicken -> "Erde aufschuetten" (eventgen.tcl/z_events.tcl);
#     Koop: die Gegenseite fuellt ueber dre_koop_x (dre_koop.tcl) dieselben Zellen.
# Fuellt ein kleines Rechteck gegrabener Zellen wieder mit Erde. Nur per Befehl - keine bestehende Spieldatei wird geaendert.
# Laden (in dem Interpreter, der es braucht):   call scripts/misc/dre_x_erde.tcl
# Befehle:
#   dre_x_erde X1 Y1 X2 Y2              Block pruefen und auf allen PCs fuellen
#   dre_x_erde_zwerg Z X1 Y1 X2 Y2      Zwerg Z geht hin, schaufelt, verbraucht Steine, dann wie oben
#   dre_x_erde_lokal X1 Y1 X2 Y2 WER    nur auf diesem PC fuellen (wird von den anderen Befehlen auf jedem PC aufgerufen)
# v15 (06.12., Analyse decomp/out/c_erdblock/ANALYSE_C.md): X1..X2 / Y1..Y2 sind GITTERECKEN, beide EINSCHLIESSLICH. Gegraben wird an
# Ecken; jede Ecke ist sichtbar als Quadrat [x-0.5,x+0.5]x[y-0.5,y+0.5] - Gaenge liegen deshalb um eine halbe Zelle versetzt zum
# Zellraster. dre_erde_zellen X1 Y1 X2 Y2 (Huelle) hebt genau diese Ecken auf 15 (bis v14 als "Zellen [X1,X2)" gelesen -> 1,5 Bloecke).
# Hintergrund: decomp/out/extras/extras_3_4.md - reset_map setzt die Zellen wie beim Anlegen einer Karte auf den
# Grundblock (massive Erde) und loescht ALLE Objekte im Rechteck; deshalb wird vorher geprueft.

set ::dre_x_erde_stein_je 4
# Neubewertung nach dem Fuellen: voll = ganze Karte (rjreusecheck 0), pf = nur Wegfindung um den Block, aus = nichts
set ::dre_x_erde_neu aus   ;# v2: die Huelle bewertet das Rechteck selbst neu (Validator 0x7ff)

proc dre_x_erde_ok {} { return 1 }

proc dre_x_erde_liste {l} {
	if {$l == 0 || $l == ""} { return {} }
	return $l
}

proc dre_x_erde_ich {} {
	set i 0
	catch { set i [net localid] }
	if {![string is integer -strict $i] || $i < 0} { set i 0 }
	return $i
}

# v16 (15.12.): Laufschrift englisch, wenn die Spielsprache nicht deutsch ist (Protokoll bleibt deutsch). Bruchstueck-Liste: Muster -> Ersatz.
proc dre_x_erde_en {t} {
	set loc de; catch { set loc [locale] }
	if {$loc == "de"} { return $t }
	foreach {m e} {
		{^im Weg: } {in the way: }
		{Koordinaten muessen ganze Zahlen sein} {coordinates must be whole numbers}
		{leerer Block \(Ecken X1\.\.X2, Y1\.\.Y2 einschliesslich\)} {empty block (corners X1..X2, Y1..Y2 inclusive)}
		{Gang nur 1 Ecke hoch - braucht Huelle mit dre_erde_ecken} {passage only 1 corner high - needs a wrapper with dre_erde_ecken}
		{zu gross: (\S+) Ecken \(hoechstens (\S+)\)} {too big: \1 corners (at most \2)}
		{dort ist nichts gegraben} {nothing has been dug there}
		{Zelle (\S+) ist kein grabbares Erdreich \(Fels oder Rand\)} {cell \1 is not diggable earth (rock or edge)}
		{Huelle zu alt \((\S+) fehlt\) - nichts gefuellt} {wrapper too old (\1 missing) - nothing filled}
		{^nicht gefuellt: } {not filled: }
		{kein GameObserver des Hosts gefunden - nichts gefuellt} {host's GameObserver not found - nothing filled}
		{bei (\S+) kein Gang oder Schacht bis 3 breit} {no passage or shaft up to 3 wide at \1}
		{^(\S+) ist kein Zwerg$} {\1 is not a dwarf}
		{Zwerg (\S+) wird nicht von diesem PC gesteuert} {dwarf \1 is not controlled by this PC}
		{Zwerg braucht (\S+) Stein\(e\) im Inventar, hat (\S+)} {the dwarf needs \1 stone(s) in the inventory, has \2}
		{kein erreichbarer Standplatz neben dem Block gefunden} {no reachable standing spot next to the block}
		{ kommt nicht zum Erdblock \(Hindernis im Weg\?\)} { cannot reach the earth block (obstacle in the way?)}
		{Zwerg (\S+) ist nicht am Block angekommen} {dwarf \1 did not arrive at the block}
		{Steine fehlen} {stones missing}
		{Zwerg steht zu nah am Block} {dwarf stands too close to the block}
		{ \(Schutz\)} { (safety)}
		{ - abgebrochen} { - cancelled}
		{hier ist kein offener Gang} {there is no open passage here}
	} { regsub -all -- $m $t $e t }
	return $t
}
proc dre_x_erde_meldung {t} {
	catch { log "DRE x_erde: $t" }
	catch { dre_log "DRE x_erde Meldung: $t" }   ;# v11 (Koop-Runde 6): auch ins Huellen-Protokoll, sonst nicht nachvollziehbar
	set k "Erdblock"; catch { set loc de; catch { set loc [locale] }; if {$loc != "de"} { set k "Earth block"; set t [dre_x_erde_en $t] } }
	catch { newsticker new [dre_x_erde_ich] -text "$k: $t" -color {220 200 140} -priority 1.0 -time 10 }
	return $t
}

# feste Deko, Lichter und Hoehlenrahmen darf reset_map mitnehmen
proc dre_x_erde_deko {k} {
	foreach m {Dummy_* *_caves_* Misc_Light* *LightSrc*} {
		if {[string match $m $k]} { return 1 }
	}
	return 0
}

# "" = frei, sonst Beschreibung des Hindernisses. AUSSER = Objekt, das nicht zaehlt (der arbeitende Zwerg)
proc dre_x_erde_hindernisse {x1 y1 x2 y2 {ausser 0}} {
	set cx [expr {($x1 + $x2) / 2.0}]
	set cy [expr {($y1 + $y2) / 2.0}]
	set halb [expr {hypot($x2 - $x1, $y2 - $y1) / 2.0}]
	set l1 0
	set l2 0
	catch { set l1 [obj_query 0 -pos [list $cx $cy 10.0] -range [expr {$halb + 8.0}] -limit 400] }
	catch { set l2 [obj_query 0 -pos [list $cx $cy 10.0] -range [expr {$halb + 310.0}] -type elevator -limit 200] }   ;# v10: Kristallleitern bis 300 Felder (DreLeiter 8x)
	set treffer {}
	foreach o [lsort -unique [concat [dre_x_erde_liste $l1] [dre_x_erde_liste $l2]]] {
		if {$o == $ausser} { continue }
		if {[catch {get_pos $o} p]} { continue }
		set c 0
		catch { set c [is_contained $o] }
		if {$c} { continue }
		set ox [lindex $p 0]
		set oy [lindex $p 1]
		set k [get_objclass $o]
		if {[dre_x_erde_deko $k]} { continue }
		if {[string match Info_* $k]} { continue }   ;# v6: unsichtbare Hilfsobjekte (Info_Coll_d ...) bleiben im Erdreich, blockieren nicht
		set t ""
		catch { set t [get_objtype $o] }
		if {$t == "elevator"} {
			# Leiter: Fuss bei oy, reicht nach oben; Aufzug: Antrieb oben, Kabine faehrt nach unten
			;# v10 (Nutzer 04.12.: "in vertikalen Gaengen nur, wenn dort keine Leitern oder Aufzuege sind"): Leitern mit ihrer echten Laenge
			;# (Huelle dre_leiterlaenge, Leiterlogik+0x2c) - Kristallleiter 4848 (Fuss 1202.5, 50.8 lang) reicht durch den Schacht y 1154-1160, die
			;# alte Grenze 42 uebersah sie. Leiter: von oy - Laenge bis oy; Aufzuege wie bisher +-42.
			set dre_ll -1
			if {[string match -nocase *leiter* $k]} { catch { set dre_ll [dre_leiterlaenge $o] } }
			if {[string is double -strict $dre_ll] && $dre_ll > 0} {
				if {$ox >= $x1 - 2.0 && $ox <= $x2 + 2.0 && $y2 >= $oy - $dre_ll - 1.0 && $y1 <= $oy + 2.0} { lappend treffer "$k $o" }
			} else {
			;# v11 (Test 04.12. 12:58): Aufzuege haben keine Leiterlaenge (dre_leiterlaenge -1); der Antrieb sitzt oben, die Kabine stand bis zu
			;# 62 Felder tiefer (Kristallaufzug 1776: 1316 -> 1378). Schacht = Antrieb bis zur tiefsten Kabine gleicher Spalte, mindestens +-42 wie bisher.
			set dre_unten [expr {$oy + 42.0}]
			;# v11 (Review 04.12.): die Kabine steht mal oben, mal unten - den Schacht deshalb zusaetzlich aus der Hoehenkarte bestimmen: ab dem Antrieb
			;# in seiner Spalte nach unten, solange hohl (< 12), hoechstens 320 Felder. Das Tiefste aus Grundwert, Schacht und Kabinen gilt.
			catch { set dre_sy [expr {floor($oy) + 1.5}]; set dre_sn 0; while {$dre_sn < 320 && [get_hmap $ox $dre_sy] < 12} { set dre_sy [expr {$dre_sy + 1.0}]; incr dre_sn }; if {$dre_sy + 1.0 > $dre_unten} { set dre_unten [expr {$dre_sy + 1.0}] } }
			catch { foreach c [obj_query $o -class ${k}kabine -range 400 -limit 20] { set cp [get_pos $c]; if {abs([lindex $cp 0] - $ox) < 1.5 && [lindex $cp 1] + 2.0 > $dre_unten} { set dre_unten [expr {[lindex $cp 1] + 2.0}] } } }
			if {$ox >= $x1 - 2.0 && $ox <= $x2 + 2.0 && $y2 >= $oy - 42.0 && $y1 <= $dre_unten} { lappend treffer "$k $o" }
		}
			continue
		}
		if {$t == "gnome" || $t == "baby" || $t == "monster"} { set m 1.0 } else { set m 0.3 }
		if {$::dre_x_erde_lose_ok && [dre_x_erde_lose $o]} { continue }   ;# v6: lose Gegenstaende legt der Zwerg vorher beiseite (dre_x_erde_beiseite)   ;# nichts darf im Block eingeschlossen werden
		if {$ox >= $x1 - $m && $ox <= $x2 + $m && $oy >= $y1 - $m && $oy <= $y2 + $m} { lappend treffer "$k $o" }
	}
	if {[llength $treffer]} { return "im Weg: [lrange $treffer 0 4]" }
	return ""
}

set ::dre_x_erde_lose_ok 1
;# v6: lose, lagerbare Gegenstaende (Erz, Stein, Werkzeug ...) - nicht getragen, nicht gesperrt, nicht eingelagert
proc dre_x_erde_lose {o} {
	if {[catch {get_objtype $o} t] || [lsearch {material tool transport food} $t] < 0} { return 0 }
	set ok 0
	catch { if {[get_storable $o] && ![get_lock $o] && ![get_instore $o] && ![is_contained $o]} { set ok 1 } }
	return $ok
}
;# v6: lose Gegenstaende im Rechteck (mit Rand 0.3) neben den Block legen - vor dem Fuellen, auf jedem PC (nur, was er steuert)
proc dre_x_erde_beiseite {x1 y1 x2 y2 stand} {
	set cx [expr {($x1 + $x2) / 2.0}]; set cy [expr {($y1 + $y2) / 2.0}]
	set l 0; catch { set l [obj_query 0 -pos [list $cx $cy 10.0] -range [expr {hypot($x2 - $x1, $y2 - $y1) / 2.0 + 2.0}] -limit 100] }
	set n 0
	foreach o [dre_x_erde_liste $l] {
		if {[catch {get_pos $o} p] || ![dre_x_erde_lose $o]} continue
		set ox [lindex $p 0]; set oy [lindex $p 1]
		if {$ox < $x1 - 0.3 || $ox > $x2 + 0.3 || $oy < $y1 - 0.3 || $oy > $y2 + 0.3} continue
		catch { set_pos $o [list [lindex $stand 0] [lindex $stand 1] [lindex $p 2]]; incr n }
	}
	if {$n} { catch { log "DRE x_erde: $n lose Gegenstaende beiseitegelegt" } }
	return $n
}

# --- v15: Ecken-Raster -------------------------------------------------------------------------------------------------
set ::dre_x_erde_max 9          ;# hoechstens 3 x 3 Ecken
set ::dre_x_erde_seite_max 3    ;# Gang hoechstens 3 Ecken hoch bzw. Schacht 3 breit (sonst Hoehle/Raum)

# Tiefe der Ecke (ex,ey): Viertel oben links der Zelle (ex,ey). +0.1 -> Unterfeld 1 (fistp rundet) bzw. 0 (abschneiden) - beides im
# richtigen Viertel, also unabhaengig vom x87-Rundungsmodus. Werte: 15 fest, 11 gegraben, 0 Hoehle; < 12 = hohl.
proc dre_x_erde_ecke {ex ey} {
	return [get_hmap [expr {$ex + 0.1}] [expr {$ey + 0.1}]]
}
proc dre_x_erde_hohl {ex ey} {
	return [expr {[dre_x_erde_ecke $ex $ey] < 12}]
}
# Anzahl weiterer hohler Ecken ab (ex,ey) in Richtung (dx,dy); -1 = nach 8 noch keine Wand (nicht begrenzt)
proc dre_x_erde_lauf {ex ey dx dy} {
	set n 0
	while {$n < 8} {
		if {![dre_x_erde_hohl [expr {$ex + ($n + 1) * $dx}] [expr {$ey + ($n + 1) * $dy}]]} { return $n }
		incr n
	}
	return -1
}
# Spanne {a b} der hohlen Ecken durch (ex,ey): senkrecht = in der Spalte ex (a/b = oberste/unterste Zeile), sonst in der Zeile ey
# (a/b = linke/rechte Spalte). {} = Ecke fest oder auf einer Seite keine Wand in Reichweite.
proc dre_x_erde_spanne {ex ey senkrecht} {
	if {![dre_x_erde_hohl $ex $ey]} { return {} }
	if {$senkrecht} {
		set a [dre_x_erde_lauf $ex $ey 0 -1]; set b [dre_x_erde_lauf $ex $ey 0 1]; set m $ey
	} else {
		set a [dre_x_erde_lauf $ex $ey -1 0]; set b [dre_x_erde_lauf $ex $ey 1 0]; set m $ex
	}
	if {$a < 0 || $b < 0} { return {} }
	return [list [expr {$m - $a}] [expr {$m + $b}]]
}

# Weltbereich des Blocks (fuer Hindernisse, lose Gegenstaende): [ex1-0.5, ex2+0.5] x [ey1-0.5, ey2+0.5]
proc dre_x_erde_welt {ex1 ey1 ex2 ey2} {
	return [list [expr {$ex1 - 0.5}] [expr {$ey1 - 0.5}] [expr {$ex2 + 0.5}] [expr {$ey2 + 0.5}]]
}
proc dre_x_erde_pruefen {ex1 ey1 ex2 ey2 {ausser 0}} {
	foreach v [list $ex1 $ey1 $ex2 $ey2] {
		if {![string is integer -strict $v]} { return "Koordinaten muessen ganze Zahlen sein" }
	}
	if {$ex2 < $ex1 || $ey2 < $ey1} { return "leerer Block (Ecken X1..X2, Y1..Y2 einschliesslich)" }
	if {($ex2 == $ex1 || $ey2 == $ey1) && [info commands dre_erde_ecken] == ""} { return "Gang nur 1 Ecke hoch - braucht Huelle mit dre_erde_ecken" }
	set n [expr {($ex2 - $ex1 + 1) * ($ey2 - $ey1 + 1)}]
	if {$n > $::dre_x_erde_max} { return "zu gross: $n Ecken (hoechstens $::dre_x_erde_max)" }
	set hohl 0
	for {set x $ex1} {$x <= $ex2} {incr x} {
		for {set y $ey1} {$y <= $ey2} {incr y} {
			if {[dre_x_erde_hohl $x $y]} { incr hohl }
		}
	}
	if {$hohl == 0} { return "dort ist nichts gegraben" }
	;# Material der ganz gefuellten Zellen [ex1,ex2) x [ey1,ey2) (bei 1 Ecke: Zelle ex1/ey1). get_material liest die Zelle
	;# round(x + 0.5) (0x630d40-0x630d79, Konstante 0x73708c = 0.5) -> Zelle X mit X - 0.25 treffen (wie dre_ptwall).
	set xe [expr {$ex2 > $ex1 ? $ex2 : $ex1 + 1}]
	set ye [expr {$ey2 > $ey1 ? $ey2 : $ey1 + 1}]
	for {set x $ex1} {$x < $xe} {incr x} {
		for {set y $ey1} {$y < $ye} {incr y} {
			set m [get_material [list [expr {$x - 0.25}] [expr {$y - 0.25}] 0]]
			if {$m != 1 && $m != 2} { return "Zelle $x/$y ist kein grabbares Erdreich (Fels oder Rand)" }
		}
	}
	return [eval dre_x_erde_hindernisse [dre_x_erde_welt $ex1 $ey1 $ex2 $ey2] [list $ausser]]
}

proc dre_x_erde_neu_bewerten {x1 y1 x2 y2 helfer} {
	if {$::dre_x_erde_neu == "voll"} {
		catch { rjreusecheck 0 }
		return voll
	}
	if {$::dre_x_erde_neu == "pf" && ![catch {obj_valid $helfer} ok] && $ok} {
		set hp [get_pos $helfer]
		set hx [expr {int(floor([lindex $hp 0] * 8.0))}]
		set hy [expr {int(floor([lindex $hp 1] * 8.0))}]
		set a [expr {($x1 - 2) * 8 - $hx}]
		set b [expr {($y1 - 2) * 8 - $hy}]
		set c [expr {($x2 + 2) * 8 - $hx}]
		set d [expr {($y2 + 2) * 8 - $hy}]
		catch { set_pf_influence $helfer $a $b $c $d 0 0 }
		catch { set_pf_influence $helfer 0 0 0 0 0 0 }
		return pf
	}
	return aus
}

proc dre_x_erde_lokal {ex1 ey1 ex2 ey2 {wer -1}} {
	set f [eval dre_x_erde_hindernisse [dre_x_erde_welt $ex1 $ey1 $ex2 $ey2] [list $wer]]
	if {$f != ""} { catch { log "DRE x_erde: WARNUNG auf diesem PC $f - fuelle trotzdem (sonst ungleiches Gelaende)" } }
	;# Huelle: dre_erde_zellen X1 Y1 X2 Y2 hebt genau die Ecken X1..X2 x Y1..Y2 (Zellen [X1,X2)x[Y1,Y2) massiv + Randecken).
	;# Dieselben Zahlen wie in v14 -> ein PC mit alter Tcl-Fassung fuellt im Koop dasselbe Gelaende (nur Nebel/Protokoll anders).
	set ganz [expr {$ex2 > $ex1 && $ey2 > $ey1}]
	if {$ganz} { set befehl dre_erde_zellen } else { set befehl dre_erde_ecken }
	if {[info commands $befehl] == ""} { return [dre_x_erde_meldung "Huelle zu alt ($befehl fehlt) - nichts gefuellt"] }
	if {[catch {$befehl $ex1 $ey1 $ex2 $ey2} e]} { return [dre_x_erde_meldung "nicht gefuellt: $e"] }
	;# 0x5a77a0 leert in den ganz gefuellten Zellen auch den Nebel (+0x34..0x3b) -> nur diese wieder aufdecken
	if {$ganz} {
		for {set p 0} {$p < 8} {incr p} {
			catch { remove_black_fog $p $ex1 $ey1 $ex2 $ey2 }
		}
	}
	set nb [dre_x_erde_neu_bewerten $ex1 $ey1 $ex2 $ey2 $wer]
	set fest 0
	set n 0
	for {set x $ex1} {$x <= $ex2} {incr x} {
		for {set y $ey1} {$y <= $ey2} {incr y} {
			incr n
			if {[dre_x_erde_ecke $x $y] >= 15} { incr fest }
		}
	}
	catch { log "DRE x_erde: Ecken $ex1 $ey1 $ex2 $ey2 gefuellt (wer $wer, PC [dre_x_erde_ich], neu $nb) - fest $fest/$n" }
	return "gefuellt: fest $fest/$n (neu $nb)"
}

proc dre_x_erde_koop {} {
	;# v4 (Review 27.11. S2): Beim Koop-Gast steht diggles_re_koop.txt oft auf 0 (Koop kommt vom Host, Syst 72), und ::dre_koop_vom_host gibt es
	;# nur im Haupt-Interpreter - der Gast fuellte dann nur bei sich (Gelaende-Desync). Aufgerufen wird dies erst, wenn es KEINE GameObserver
	;# gibt (freies MP hat je Spieler einen) - eine offene Sitzung ohne GameObserver ist also die Koop-Kampagne.
	if {[llength [info commands dre_koop_an]]} { return [dre_koop_an] }   ;# Huelle ab nacht86f: Koop-Stand der Huelle in jedem Interpreter
	if {[info exists ::dre_koop_vom_host] && $::dre_koop_vom_host} { return 1 }
	if {[llength [info commands dre_sitzung]] && [dre_sitzung]} { return 1 }
	return 0
}

proc dre_x_erde_verteilen {x1 y1 x2 y2 wer} {
	set ich [dre_x_erde_ich]
	set gos {}
	catch { set gos [dre_x_erde_liste [obj_query 0 -class GameObserver -limit 8]] }
	if {[llength $gos] > 0} {
		# Mehrspieler/Gefecht (multiplayer.tcl): je Spieler ein GameObserver; ExecuteAll laeuft beim Host und schickt den Code
		# an jeden GameObserver. Nur der Observer des eigenen Platzes fuehrt aus (KI-Observer laufen auch beim Host).
		set code "set dre_i 0; catch {set dre_i \[net localid\]}; if {\[get_owner this\] == \$dre_i} {catch {call scripts/misc/dre_x_erde.tcl}; catch {dre_x_erde_lokal $x1 $y1 $x2 $y2 $wer}}"
		foreach g $gos {
			if {[get_owner $g] != 0} { continue }
			if {$ich == 0} {
				call_method $g ExecuteAll $code
				return "an alle PCs verteilt (Host)"
			}
			call_method $g Execute [list call_method this ExecuteAll $code]
			return "an den Host geschickt (er verteilt an alle)"
		}
		return [dre_x_erde_meldung "kein GameObserver des Hosts gefunden - nichts gefuellt"]
	}
	set r [dre_x_erde_lokal $x1 $y1 $x2 $y2 $wer]
	if {![string match "gefuellt*" $r]} { return $r }   ;# v4: bei eigenem Fehlschlag nichts an die Gegenseite
	if {[dre_x_erde_koop]} {
		catch { set fh [open diggles_re_netz_aus.txt a]; puts $fh "dre_koop_x dre_x_erde.tcl dre_x_erde_lokal $x1 $y1 $x2 $y2 $wer"; close $fh }
		append r " - Koop: an die Gegenseite geschickt (braucht mp_koop ab v9)"
	}
	return $r
}

proc dre_x_erde {x1 y1 x2 y2 {wer -1}} {
	set f [dre_x_erde_pruefen $x1 $y1 $x2 $y2 $wer]
	if {$f != ""} { return "abgelehnt: [dre_x_erde_meldung $f]" }
	return [dre_x_erde_verteilen $x1 $y1 $x2 $y2 $wer]
}

# --- senkrecht / waagerecht (v15: Wand/Deckel als Ecken-Block) ---------------------------------------------------------------
# Block der Art "wand" (quer im waagerechten Gang) bzw. "deckel" (quer im senkrechten Schacht) durch die Ecke (ex,ey).
# Seite s = Ganghoehe bzw. Schachtbreite in Ecken (1..3). In Laengsrichtung s Ecken, mittig um den Klick (cx/cy), ohne Raster.
# Jede Ecken-Reihe des Blocks muss GENAU dieselbe Spanne haben wie die Klick-Reihe - sonst liegt dort eine Schacht-/Hoehlenmuendung,
# ein Gangende oder der Gang darueber. Dann rueckt der Block (hoechstens s-1 Ecken, die Klick-Ecke bleibt drin) davon weg und
# schliesst buendig ab (Deckel direkt unter dem Gangboden / Hoehlenboden, Wand direkt neben der Schachtmuendung).
proc dre_x_erde_block {ex ey cx cy art} {
	if {$art == "wand"} { set sp [dre_x_erde_spanne $ex $ey 1]; set k $ex; set kl $cx } else { set sp [dre_x_erde_spanne $ex $ey 0]; set k $ey; set kl $cy }
	if {$sp == ""} { return {} }
	set s [expr {[lindex $sp 1] - [lindex $sp 0] + 1}]
	if {$s > $::dre_x_erde_seite_max} { return {} }
	if {$s < 2 && [info commands dre_erde_ecken] == ""} { return {} }   ;# 1 Ecke hoch geht nur mit Huelle ab dre_erde_ecken
	set m [expr {int(floor($kl - ($s - 1) / 2.0 + 0.5))}]
	foreach v {0 1 -1 2 -2} {
		set a [expr {$m + $v}]
		if {$a > $k || $a + $s - 1 < $k} { continue }
		set ok 1
		for {set i $a} {$i < $a + $s} {incr i} {
			if {$art == "wand"} { set t [dre_x_erde_spanne $i $ey 1] } else { set t [dre_x_erde_spanne $ex $i 0] }
			if {[string compare $t $sp] != 0} { set ok 0; break }
		}
		if {!$ok} { continue }
		if {$art == "wand"} { return [list $a [lindex $sp 0] [expr {$a + $s - 1}] [lindex $sp 1]] }
		return [list [lindex $sp 0] $a [lindex $sp 1] [expr {$a + $s - 1}]]
	}
	return {}
}
# Befehlskanal-Helfer (nur Tests): wie ein Klick an Weltpunkt X Y (Art egal, es gilt dieselbe Wahl wie beim ALT-Klick)
proc dre_x_erde_wand {x y} {
	set r [dre_x_erde_klick_rechteck [list $x $y 0]]
	if {$r == ""} { return [dre_x_erde_meldung "bei $x/$y kein Gang oder Schacht bis 3 breit"] }
	return [eval dre_x_erde $r]
}
proc dre_x_erde_deckel {x y} { return [dre_x_erde_wand $x $y] }
# Messhilfe (Befehlskanal/Pruefstand, nur lesen): Ecken-Tiefen um den Block, Zeile fuer Zeile, "#" fest, "." gegraben, " " Hoehle
proc dre_x_erde_eckenbild {ex1 ey1 ex2 ey2 {rand 2}} {
	set aus {}
	for {set y [expr {$ey1 - $rand}]} {$y <= $ey2 + $rand} {incr y} {
		set z "$y "
		for {set x [expr {$ex1 - $rand}]} {$x <= $ex2 + $rand} {incr x} {
			set h [dre_x_erde_ecke $x $y]
			if {$h >= 15} { append z "#" } elseif {$h >= 7} { append z "." } else { append z " " }
		}
		lappend aus $z
	}
	return [join $aus "\n"]
}

# --- Zwerg-Variante -------------------------------------------------------------------------------------------------------

proc dre_x_erde_steine {z} {
	set n 0
	foreach i [inv_list $z] {
		if {[get_objclass $i] == "Stein"} { incr n }
	}
	return $n
}

# Standplatz auf festem Boden links, rechts oder unter dem Block; der naechste zum Zwerg
proc dre_x_erde_standplatz {z x1 y1 x2 y2 {zz ""}} {
	set zp [get_pos $z]
	;# v3 (K3b 27.11.): Tiefe des Standplatzes = Tiefe des Klicks (wie evt_task_walk), nicht die des Zwergs - Wanja stand in einer
	;# Vorlagen-Hoehle auf z 12-14 und lief zu (419.5 685.5 14.0) nicht los (W1841). Ohne Klick: Zwerg-Tiefe, aber hoechstens 6.
	if {$zz == "" || ![string is double -strict $zz]} { set zz [lindex $zp 2]; if {$zz > 6.0} { set zz 6.0 } }
	set kand {}
	foreach x [list [expr {$x1 - 2}] [expr {$x2 + 1}]] {   ;# v2: eine Zelle Abstand - reset_map loescht im 1-Feld-Rand (der Zwerg wurde im Test 27.11. geloescht)
		for {set y [expr {$y1 - 1}]} {$y <= $y2 + 2} {incr y} { lappend kand [list $x $y] }
	}
	for {set x $x1} {$x < $x2} {incr x} {
		for {set y [expr {$y2 + 2}]} {$y <= $y2 + 5} {incr y} { lappend kand [list $x $y] }   ;# v2: mindestens 2 Zeilen unter dem Block
	}
	;# v6 (Nutzer 29.11.: "von oben stehend neben dem senkrechten Gang"): auch oberhalb des Blocks, neben bzw. ueber der Schachtoeffnung
	for {set x [expr {$x1 - 3}]} {$x <= $x2 + 2} {incr x} {
		for {set y [expr {$y1 - 6}]} {$y <= $y1 - 2} {incr y} { lappend kand [list $x $y] }
	}
	;# v6 (Test 29.11. 17:46): nur erreichbare Standplaetze (Wegfindung, path = -1 -> nicht erreichbar); naechste zuerst, hoechstens 10 Pruefungen
	set gute {}
	foreach k $kand {
		set x [lindex $k 0]
		set y [lindex $k 1]
		set xm [expr {$x + 0.5}]
		if {[get_hmap $xm [expr {$y + 0.5}]] < 12 && [get_hmap $xm [expr {$y - 0.5}]] < 12 && [get_hmap $xm [expr {$y + 1.5}]] >= 12} {
			set d [expr {hypot($xm - [lindex $zp 0], $y + 0.5 - [lindex $zp 1])}]
			lappend gute [list $d [list $xm [expr {$y + 0.5}] $zz]]
		}
	}
	;# v12 (Plan B2, 04.12.): Standplatz bevorzugt auf der Seite des Zwergs. Steht zwischen Zwerg und Kandidat auf derselben Ganghoehe ein
	;# Objekt mit Kollision (Trainingsgeraet, Werkbank ...), kommt der Zwerg dort oft nicht vorbei (path kennt keine Objekte) -> +40 Abstand.
	;# Zwerge und lose Gegenstaende zaehlen nicht, Tueren nur auf "Verschlossen" (v13, +100). Nur Abwertung, kein Ausschluss.
	set hind {}
	catch {
		set r [expr {hypot((($x1 + $x2) / 2.0) - [lindex $zp 0], (($y1 + $y2) / 2.0) - [lindex $zp 1]) + 8.0}]
		foreach o [lnand 0 [obj_query $z -range $r -limit 60]] {
			if {$o == $z || [catch {get_collision $o} c] || !$c} { continue }
			set kl [string tolower [get_objclass $o]]
			if {$kl == "zwerg" || [dre_x_erde_lose $o]} { continue }
			set op [get_pos $o]
			;# v13 (05.12., W2196): Tueren zaehlen nur, wenn sie auf "Verschlossen" stehen (Fach _Verschlossen, tueren.tcl evt_btn_on) - dann
			;# kommt kein Zwerg durch (beim Gast lieferte path trotzdem einen Weg). Offen/Automatisch sperren nicht (Automatisch oeffnet auch fuer Gast-Zwerge).
			if {[string match "*tuer*" $kl]} {
				set zu 0; catch { if {[get_prod_slot_cnt $o _Verschlossen] != 0} { set zu 1 } }
				if {$zu} { lappend hind [list [lindex $op 0] [lindex $op 1] 2.6 100.0] }
				continue
			}
			lappend hind [list [lindex $op 0] [lindex $op 1] 1.6 40.0]
		}
	}
	if {[llength $hind]} {
		set neu {}
		foreach g $gute {
			set st [lindex $g 1]
			set sx [lindex $st 0]; set sy [lindex $st 1]
			set d [lindex $g 0]
			if {abs($sy - [lindex $zp 1]) < 3.0} {
				set lo [expr {$sx < [lindex $zp 0] ? $sx : [lindex $zp 0]}]
				set hi [expr {$sx < [lindex $zp 0] ? [lindex $zp 0] : $sx}]
				foreach h $hind {
					if {[lindex $h 0] > $lo && [lindex $h 0] < $hi && abs([lindex $h 1] - $sy) < [lindex $h 2]} { set d [expr {$d + [lindex $h 3]}]; break }
				}
			}
			lappend neu [list $d $st]
		}
		set gute $neu
	}
	set n 0
	set diag {}
	foreach g [lsort -real -index 0 $gute] {
		if {[incr n] > 10} { break }
		set st [lindex $g 1]
		set c 0; if {[catch {path $z $zp $st} c]} { set c 0 }
		if {$n <= 4} { lappend diag "[lrange $st 0 1]:$c" }
		if {$c >= 0} { return $st }
	}
	;# v10 (Koop-Runde 4, W2193 04.12.): Beim Gast lieferte der ALT-Klick (Zwerg-Interpreter, z_events) fuer alle Kandidaten "kein Weg",
	;# derselbe Aufruf im Haupt-Interpreter aber einen Standplatz. Selbsttest: Ist schon der Weg vom Zwerg zu seiner eigenen Stelle -1,
	;# taugt die Wegsuche in diesem Moment nicht -> naechsten Kandidaten nehmen (walk_pos sucht selbst den Weg). Diagnose ins Protokoll.
	set selbst -2; catch { set selbst [path $z $zp $zp] }
	catch { dre_log "DRE erdblock v10: kein Standplatz per Wegsuche - Zwerg $z bei [lrange $zp 0 2], Kandidaten [llength $gute], erste $diag, Selbsttest $selbst, PC [dre_x_erde_ich]" }
	if {$selbst < 0 && [llength $gute]} {
		set st [lindex [lindex [lsort -real -index 0 $gute] 0] 1]
		catch { dre_log "DRE erdblock v10: Wegsuche unbrauchbar (Selbsttest $selbst) - naechster Standplatz $st ohne Wegpruefung" }
		return $st
	}
	return ""
}

proc dre_x_erde_zwerg {z x1 y1 x2 y2 {zz ""}} {
	if {[catch {obj_valid $z} ok] || !$ok || [get_objclass $z] != "Zwerg"} { return [dre_x_erde_meldung "$z ist kein Zwerg"] }
	if {[get_owner $z] != [dre_x_erde_ich]} { return [dre_x_erde_meldung "Zwerg $z wird nicht von diesem PC gesteuert"] }
	set f [dre_x_erde_pruefen $x1 $y1 $x2 $y2 $z]
	if {$f != ""} { return "abgelehnt: [dre_x_erde_meldung $f]" }
	set n [expr {($x2 - $x1 + 1) * ($y2 - $y1 + 1)}]   ;# v15: Ecken (2x2 -> 1 Stein wie bisher 4 Zellen)
	set brauch [expr {($n + $::dre_x_erde_stein_je - 1) / $::dre_x_erde_stein_je}]
	set hat [dre_x_erde_steine $z]
	if {$hat < $brauch} { return [dre_x_erde_meldung "Zwerg braucht $brauch Stein(e) im Inventar, hat $hat"] }
	set stand [dre_x_erde_standplatz $z $x1 $y1 $x2 $y2 $zz]
	if {$stand == ""} { return [dre_x_erde_meldung "kein erreichbarer Standplatz neben dem Block gefunden"] }
	set mitte [list [expr {($x1 + $x2) / 2.0}] [expr {($y1 + $y2) / 2.0}] [lindex $stand 2]]
	if {[lindex $stand 1] > $y2} { set anim digup } elseif {[lindex $stand 1] < $y1} { set anim digdown } else { set anim digfront }   ;# v6: von oben
	tasklist_clear $z
	tasklist_add $z "catch {gnome_failed_work this}; catch {kill_all_ghosts}; catch {stop_prod}"
	;# v10/v11 (Koop-Runde 5 W2196): scheitert der Weg (z. B. Trainingsgeraet im Gang - path sucht ohne Objekte), fuehrt walkfail (z_dignwalk)
	;# diese Befehle aus: Aufgabe beenden und melden statt stumm stehen zu bleiben. Nach einem erfolgreichen Lauf leert walkfail die Liste selbst.
	tasklist_add $z "set walkfail_tasks {{set walkfail_tasks {}} {tasklist_clear this} {catch {call scripts/misc/dre_x_erde.tcl}} {catch {dre_x_erde_lauf_fehler \[get_ref this\] $x1 $y1 $x2 $y2 [list $zz]}}}"
	tasklist_add $z "walk_pos \{$stand\}"
	tasklist_add $z "rotate_towards_pos \{$mitte\}"
	tasklist_add $z "play_anim $anim"
	tasklist_add $z "play_anim $anim"
	tasklist_add $z "catch {call scripts/misc/dre_x_erde.tcl}; catch {dre_x_erde_fertig $z $x1 $y1 $x2 $y2 $brauch}"
	state_triggerfresh $z task
	return "Zwerg $z geht nach ($stand), braucht $brauch Stein(e)"
}

;# v11 (Koop-Runde 5 W2196, 04.12.): Der Lauf zum Standplatz scheiterte am Trainingsgeraet im Gang (Laufergebnis 3 "kein Durchgang":
;# die Karten-Wegsuche kennt Objekte nicht, der Lauf stoesst an ihre Kollision, vgl. K27 / ziel_sperre v2 in z_dignwalk.tcl).
;# Einmal neu versuchen: steht der Zwerg weiter hinten (z > 9.6) und ein Objekt mit Kollision im Umkreis 3, tritt er auf z 9.5 nach vorn
;# (wie ziel_sperre v2) und laeuft neu los. Scheitert es wieder: Meldung "kommt nicht zum Erdblock", Aufgabe beendet.
proc dre_x_erde_lauf_fehler {z x1 y1 x2 y2 zz} {
	set wr -1; catch { set wr [get_walkresult $z] }
	if {[info exists ::dre_x_erde_vers] && ![array exists ::dre_x_erde_vers]} { unset ::dre_x_erde_vers }   ;# 05.12.: Array kommt aus dem Spielstand als leere einfache Variable
	if {![info exists ::dre_x_erde_vers($z)]} { set ::dre_x_erde_vers($z) 0 }
	if {$::dre_x_erde_vers($z) < 1 && $wr == 3} {
		incr ::dre_x_erde_vers($z)
		set p [get_pos $z]
		set k 0
		catch { foreach o [lnand 0 [obj_query $z -range 3 -limit 30]] { if {$o != $z && ![catch {get_collision $o} c] && $c} { incr k } } }
		if {[lindex $p 2] > 9.6 && $k > 0} { catch { set_pos $z [list [lindex $p 0] [lindex $p 1] 9.5] } }
		catch { dre_log "DRE erdblock v11: Lauf von Zwerg $z gescheitert (Ergebnis $wr, bei [lrange $p 0 2], Kollisions-Objekte $k) - zweiter Versuch" }
		if {[catch {dre_x_erde_zwerg $z $x1 $y1 $x2 $y2 $zz} r]} { set r "Fehler: $r"; catch { dre_log "DRE erdblock v11: zweiter Versuch Fehler $r" } }
		if {[string match "Zwerg * geht nach*" $r]} { return $r }
		;# Review 04.12.: lehnt der zweite Versuch selbst ab (kein Standplatz, im Weg ...), hat er schon gemeldet - keine zweite Laufschrift
		if {![string match "Fehler:*" $r] && $r != ""} {
			unset ::dre_x_erde_vers($z)
			catch { gnome_failed_work $z }
			catch { state_triggerfresh $z idle }
			return $r
		}
	}
	unset ::dre_x_erde_vers($z)
	catch { gnome_failed_work $z }
	catch { state_triggerfresh $z idle }
	return [dre_x_erde_meldung "[get_objname $z] kommt nicht zum Erdblock (Hindernis im Weg?)"]
}

proc dre_x_erde_fertig {z x1 y1 x2 y2 brauch} {
	catch { unset ::dre_x_erde_vers($z) }   ;# v11
	set zp [get_pos $z]
	if {abs([lindex $zp 0] - ($x1 + $x2) / 2.0) > ($x2 - $x1) / 2.0 + 3.5 || abs([lindex $zp 1] - ($y1 + $y2) / 2.0) > ($y2 - $y1) / 2.0 + 6.5} {   ;# v6: Standplatz auch oberhalb
		return [dre_x_erde_meldung "Zwerg $z ist nicht am Block angekommen - abgebrochen"]
	}
	if {[dre_x_erde_steine $z] < $brauch} { return [dre_x_erde_meldung "Steine fehlen - abgebrochen"] }
	if {[lindex $zp 0] > $x1 - 1.3 && [lindex $zp 0] < $x2 + 1.3 && [lindex $zp 1] > $y1 - 1.3 && [lindex $zp 1] < $y2 + 1.3} { return [dre_x_erde_meldung "Zwerg steht zu nah am Block - abgebrochen (Schutz)"] }   ;# v2: reset_map wuerde ihn loeschen
	catch { eval dre_x_erde_beiseite [dre_x_erde_welt $x1 $y1 $x2 $y2] [list $zp] }   ;# v6: lose Gegenstaende zum Zwerg legen (v15: Weltbereich des Ecken-Blocks)
	set f [dre_x_erde_pruefen $x1 $y1 $x2 $y2 $z]
	if {$f != ""} { return [dre_x_erde_meldung "$f - abgebrochen"] }
	set r [dre_x_erde_verteilen $x1 $y1 $x2 $y2 $z]
	if {![string match "gefuellt*" $r] && ![string match "an *" $r]} { return $r }   ;# v4: Steine nur nach (angestossenem) Fuellen verbrauchen
	set weg 0
	foreach i [inv_list $z] {
		if {$weg >= $brauch} { break }
		if {[get_objclass $i] == "Stein"} {
			inv_rem $z $i
			del $i
			incr weg
		}
	}
	return $r
}

# --- v2: Bedienung per Alt-Klick ------------------------------------------------------------------------------------------
# --- Rechteck zum Klick (Auftrag und rote Vorschau rechnen dasselbe) ---------------------------------------------------------
# Ergebnis: Ecken-Rechteck {ex1 ey1 ex2 ey2} (einschliesslich) oder {} (kein Gang/Schacht bis 3 breit, Hoehle, Fels).
# v15: Klick -> naechste Ecke (jede Ecke waehlbar, kein 2er-Raster mehr; v8 zurueckgenommen). Trifft der Klick eine feste Ecke
# (Gangboden/-decke, Schachtwand) oder eine Ecke ohne Block (Gang direkt ueber dem Schacht, Hoehlenboden), werden die Nachbar-
# ecken unten, oben, links, rechts versucht - unten zuerst, damit ein Klick knapp ueber dem Schacht den Deckel buendig unter den
# Gang setzt.
proc dre_x_erde_klick_rechteck {pos} {
	set cx [lindex $pos 0]
	set cy [lindex $pos 1]
	set ex [expr {int(floor($cx + 0.5))}]
	set ey [expr {int(floor($cy + 0.5))}]
	foreach d {{0 0} {0 1} {0 -1} {-1 0} {1 0}} {
		set px [expr {$ex + [lindex $d 0]}]
		set py [expr {$ey + [lindex $d 1]}]
		set w [dre_x_erde_block $px $py $cx $cy wand]
		set k [dre_x_erde_block $px $py $cx $cy deckel]
		if {$w == "" && $k == ""} { continue }
		if {$w == ""} { return $k }
		if {$k == ""} { return $w }
		;# beides moeglich (kleine Kammer, Kreuzung): die kuerzere Seite, bei Gleichstand die Wand (wie bisher)
		if {[lindex $k 2] - [lindex $k 0] < [lindex $w 3] - [lindex $w 1]} { return $k }
		return $w
	}
	return {}
}
proc dre_x_erde_klick {z pos} {
	catch { unset ::dre_x_erde_vers($z) }   ;# v11: neuer Auftrag -> wieder ein zweiter Versuch frei
	catch { dre_erde_vorschau }
	set r [dre_x_erde_klick_rechteck $pos]
	if {$r == ""} { return [dre_x_erde_meldung "hier ist kein offener Gang"] }
	return [eval [list dre_x_erde_zwerg $z] $r [list [lindex $pos 2]]]
}
# Vorschau (aus eventgen beim Zeigen mit ALT und Stein). Die Huelle (86y/nacht93, vs_punkt) markiert die Ecken x1 < x <= x2,
# y1 < y <= y2 -> eine Ecke vorher anfangen, dann markiert sie genau die Block-Ecken = genau das, was die Fuellung hebt.
proc dre_x_erde_vorschau {pos} {
	if {[info commands dre_erde_vorschau] == ""} { return }
	set r [dre_x_erde_klick_rechteck $pos]
	if {$r == ""} { dre_erde_vorschau; return }
	dre_erde_vorschau [expr {[lindex $r 0] - 1}] [expr {[lindex $r 1] - 1}] [lindex $r 2] [lindex $r 3]
}
