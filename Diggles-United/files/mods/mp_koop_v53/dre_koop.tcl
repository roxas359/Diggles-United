# Diggles-RE Mod mp_koop (eigener Code): Kampagne zu zweit, Stufe 1 - Hilfen im Spiel-Interpreter von Host und Mitspieler.
# Die Huelle (ab nacht50) laedt diese Datei, wenn diggles_re_koop.txt "1" enthaelt, und ruft auf:
#   dre_koop_nach_laden  - nach jedem MP-Laden auf allen PCs
#   dre_koop_takt        - beim Mitspieler jede Sekunde
#   dre_koop_<name> ...  - Zeilen der Gegenseite (Rundsende-Kanal Syst 71; nur dre_koop_* mit einfachen Argumenten kommen durch)
# Senden: dre_koop_senden "<zeile>" schreibt nach diggles_re_netz_aus.txt, die Huelle verschickt (Host an alle, Mitspieler an den Host).

proc dre_koop_ok {} { return 1 }

proc dre_koop_an {} {
	if {[info exists ::dre_koop_vom_host] && $::dre_koop_vom_host} { return 1 }   ;# v8: Huelle nacht77 - Host hat Koop eingeschaltet
	set v 0
	catch { set f [open diggles_re_koop.txt r]; set v [string trim [read $f]]; close $f }
	return [expr {$v == 1}]
}

proc dre_koop_senden {zeile} {
	catch { set f [open diggles_re_netz_aus.txt a]; puts $f $zeile; close $f }
}

# --- Gelaende nachgeladener Bausteine (Mitspieler) -----------------------------------------------------------------------
# Bausteindateien legen Gelaende (map_template/map_setlayer2) UND Objekte an. Die Objekte schickt der Host per Objekt-Abgleich;
# hier entsteht nur das Gelaende: die Objekt-Befehle sind waehrenddessen Leer-Prozeduren (nur die, die es wirklich gibt).
set ::dre_koop_stumm {new sel set_boxed set_physic set_owner set_autolight loading_objdetail call_method}
# v14 (18.11., Test C): Deko-Klassen (get_class_type "dummy": Dummy_*, *_LightSrc_*, Hoehlenrahmen) legt "new" waehrend set_ingame_loading
# NICHT als Objekt an, sondern direkt als feste Grafik (Rueckgabe 65536, Test 02:02) - der Host schickt sie daher nie. Ohne sie fehlten beim Gast
# in jedem nachgeladenen Baustein Holzstuetzen, Moos, Gras, Lianen und Lichter. Jetzt legt der Gast genau diese Klassen selbst an.
# v16l (Nachtschicht 18./19.11., N1/N2/N4): Der Gast legt beim Nachbau NUR feste Grafik an (Klassen mit class_disablescripting).
# v14 nahm alle "dummy"-Klassen - darunter auch echte Objekte mit Skript: Story-Ausloeser (Trigger_*), Wasser, Tore, Elfe, Brut,
# Info_Coll ... Die schickt der Host ohnehin -> sie entstanden doppelt. Im Nutzertest 18.11. startete der Gast-Ausloeser
# Trigger_Urw_006 (Nr. 605, Gast-Startbereich 309/30) beim Host noch einmal das Intro urw_3: Host-Zwerge an die Gast-Lichtung gebeamt
# (WiggleStart1-5Pos), Feuerstellen-Kiste (DropPos) und die Ringe Luft/Erde (Ring1Pos/Ring2Pos) doppelt; Trigger_Gleipnir (597) dazu
# urw_6a ein zweites Mal (Log 17:58:39 / 18:12:09). Unterscheidung per Huelle (nacht79p: dre_klasse_skript liest das Klassen-Merkmal),
# ohne Huelle per Liste.
set ::dre_koop_echte_dummies {Wasser WasserTrans Wasserabsaug WasserstopperH Eierbecher Fee Fuchsschwanz Kristallbrut Kristalltor Lava Lavabrut Lorenwaggon Luxusbad Luxuswohnzimmer Mittelalterbad PseudoZwerg Riesentor Schwefelbruecke Spitzhacke Sulfur TitanicKolben Info_Coll_* Trigger_*}
proc dre_koop_nur_grafik {k} {
	if {[info exists ::dre_koop_grafik($k)]} { return $::dre_koop_grafik($k) }
	if {[llength [info commands dre_klasse_skript]]} {
		set g [expr {[dre_klasse_skript $k] == 0}]
	} else {
		set g 1
		foreach m $::dre_koop_echte_dummies { if {[string match $m $k]} { set g 0; break } }
	}
	set ::dre_koop_grafik($k) $g
	return $g
}
proc dre_koop_nur_gelaende {skript} {
	set stumm {}
	foreach c $::dre_koop_stumm {
		if {[llength [info commands ::$c]] && ![catch {rename ::$c ::dre_koop_orig_$c}]} {
			if {$c == "new"} {
				proc ::new {k args} {
					if {[catch {get_class_type $k} t] || $t != "dummy"} { return 0 }
					if {![dre_koop_nur_grafik $k]} { incr ::dre_koop_echt_n; return 0 }   ;# v16l: echte Objekte schickt der Host
					if {[catch {eval [list ::dre_koop_orig_new $k] $args} o]} { return 0 }
					incr ::dre_koop_deko_n
					return $o
				}
			} else {
				proc ::$c {args} { return 0 }
			}
			lappend stumm $c
		}
	}
	set ::dre_koop_deko_n 0; set ::dre_koop_echt_n 0
	set r [catch {uplevel #0 $skript} e]
	foreach c $stumm { catch { rename ::$c {} }; catch { rename ::dre_koop_orig_$c ::$c } }
	if {$r} { log "DRE KOOP: Gelaende-Fehler: $e" }
	return $r
}

proc dre_koop_baustein {t x y} {
	if {[net localid] == 0} { return }
	catch { rename MapTemplateSet {} } ;# T96: sonst liefe bei falschem Namen die alte Prozedur der zuletzt geladenen Karte
	dre_koop_nur_gelaende "call data/templates/tcl/$t; set_ingame_loading 1; catch {MapTemplateSet $x $y}; set_ingame_loading 0"
	log "DRE KOOP: Baustein $t bei $x $y nachgebaut ($::dre_koop_deko_n Deko, $::dre_koop_echt_n echte Objekte dem Host ueberlassen)"
}

proc dre_koop_pmp {pmp x y} {
	if {[net localid] == 0} { return }
	set_ingame_loading 1
	catch { map_template data/templates/pmp/split/$pmp $x $y }
	set_ingame_loading 0
}

proc dre_koop_teil {t x y} {
	if {[net localid] == 0} { return }
	catch { rename MapTemplateSet {} }
	dre_koop_nur_gelaende "call data/templates/tcl/split/$t; set_ingame_loading 1; catch {MapTemplateSet $x $y}; set_ingame_loading 0"
}

# --- Grabungen des Mitspielers ins Unerzeugte -> Nachladen beim Host ----------------------------------------------------
# Die Engine meldet Grabungen nur dem StoryMgr des eigenen PCs (dig_apply -> 0x5fd060, Kartenbits des lokalen Spielers). Beim
# Mitspieler laeuft der StoryMgr nicht (Host-Objekt) -> sein sm_scan bleibt liegen. dre_koop_takt holt es ab und schickt es dem Host.
proc dre_koop_scan {x y} {
	if {[net localid] != 0} { return }
	set sm [obj_query 0 -class StoryMgr -limit 1]
	if {$sm == 0 || $sm == ""} { return }
	catch { call_method [lindex $sm 0] generate_next $x $y }
	log "DRE KOOP: Grabung des Mitspielers bei $x $y -> generate_next"
}

proc dre_koop_takt {} {
	if {[net localid] == 0} { return }
	if {[info exists ::dre_koop_ende_um] && [gettime] >= $::dre_koop_ende_um} { dre_koop_ende_jetzt; return }   ;# v11 Stufe 4: Spielende des Hosts
	;# Test T96 (11.11.): generate_next von aussen erzeugt beim Host nichts (die Engine braucht Lage/Richtung aus IHRER Grabmeldung 0x5fd060) und
	;# hakt die Flaeche dabei leer ab -> Story-Bausteine koennten fehlen. Weiterleiten daher vorerst AUS (nur mit diggles_re_koop_scan.txt zum Testen).
	;# Stufe 1: neue Hoehlen entstehen nur durch Grabungen des Hosts.
	catch { dre_koop_inv_melden }   ;# v10: Inventare der eigenen Zwerge an den Host (Story-Raetsel)
	catch { dre_koop_muetzenfarbe }   ;# v16x
	catch { dre_koop_kolli }   ;# v16zc (K4)
	catch { dre_koop_gb_himmel_spaet }   ;# v16zi
	catch { dre_koop_bp_melden }   ;# v16zd (K7)
	catch { dre_koop_aussehen_melden }   ;# v16y
	catch { dre_koop_invg_melden }   ;# v16t: Inventare der eigenen Gebaeude (Lager, Werkstaetten) an den Host
	catch { dre_koop_prod_melden }   ;# v16u: Produktionsauftraege der eigenen Gebaeude an den Host
	if {![file exists data/scripts/misc/dre_mp_material.tcl]} { catch { dre_mat_abgeben 5 0 } }   ;# v14: eigenes Material bei Host-Gebaeuden an den Host (v16n: mp_material ersetzt das)
	catch { dre_koop_material_warte }   ;# v16i
	catch { dre_koop_werte_senden }    ;# v16p
	catch { dre_koop_geschlecht_pruefen }   ;# v16p
	catch { dre_koop_heilen }   ;# v16zq (W1413): auch beim Gast jede Minute (bisher nur im Host-Takt -> beim Gast nur einmal beim Laden)
	if {[info exists ::dre_zuschauer] && ([gettime] - $::dre_zuschauer > 8 || [gettime] < $::dre_zuschauer)} { dre_koop_zuschauen_ende "keine Host-Kamera" }   ;# v16/v16g
	if {![info exists ::dre_zi_zeit] || [gettime] - $::dre_zi_zeit > 30 || [gettime] < $::dre_zi_zeit} { set ::dre_zi_zeit [gettime]; catch { dre_koop_zwerg_init } }
	if {![file exists diggles_re_koop_scan.txt]} { dre_koop_siedlung; return }
	set s 0
	catch { set s [sm_scan] }
	if {$s != 0 && [llength $s] >= 2} {
		dre_koop_senden "dre_koop_scan [expr {int([lindex $s 0])}] [expr {int([lindex $s 1])}]"
	}
	dre_koop_siedlung
}

# Weltwechsel (v4): Objekte, die der Mitspieler steuert, kann der Host nicht loeschen ("illegal del") -> der Host bittet den Mitspieler.
proc dre_koop_del {nr} {
	if {[net localid] == 0} { return }
	if {[catch {obj_valid $nr} ok] || !$ok} { return }
	catch { del $nr }
}

# Story-Meldungen (v5): der Host schickt nur den Schluessel; den Text holt der Mitspieler aus seiner Kopie des StoryMgr (gettext, newslist kommt
# mit dem Spielstand). Ohne die Platzhalter-Ersetzung des Hosts (parse_text) und mit 15 min Anzeigedauer (Loeschen/Aendern wird nicht gespiegelt).
proc dre_koop_tx {de en} {   ;# v52 (15.12.): eigene Laufschrift-Texte deutsch nur bei Spielsprache de, sonst englisch (wie Zeile "dre_gb_hinweis")
	set loc de; catch { set loc [locale] }
	if {$loc == "de"} { return $de }
	return $en
}
proc dre_koop_ticker {ent args} {   ;# v10: mit Platzhalter-Werten des Hosts ([Hamstersneeded] usw.), merkt sich die Ticker-Nummer
	if {[net localid] == 0} { return }
	set t [dre_koop_tickertext $ent $args]
	if {$t == ""} { return }
	catch {
		set id [newsticker new [net localid] -text $t -color {255 240 200} -priority 1.0 -time 7200]
		newsticker change $id -click "newsticker delete $id; textwin run diary_15.tcl"
		set neu {}
		if {[info exists ::dre_koop_tids]} { foreach {e i} $::dre_koop_tids { if {$e != $ent} { lappend neu $e $i } } }
		set ::dre_koop_tids [concat $neu [list $ent $id]]
	}
}
proc dre_koop_platzhalter {t werte} {
	foreach w $werte {
		set a [string first "\[" $t]; set b [string first "\]" $t]
		if {$a < 0 || $b < $a} { break }
		set t [string replace $t $a $b $w]
	}
	return $t
}
proc dre_koop_tickertext {ent werte} {
	set t ""
	catch { set sm [lindex [obj_query 0 -class StoryMgr -limit 1] 0]; set t [obj_eval $sm [list gettext $ent]] }
	if {$t == ""} { return "" }
	return [dre_koop_platzhalter $t $werte]
}
proc dre_koop_ticker_id {ent} {
	if {[info exists ::dre_koop_tids]} { foreach {e i} $::dre_koop_tids { if {$e == $ent} { return $i } } }
	return -1
}
proc dre_koop_tickerupd {ent args} {
	if {[net localid] == 0} { return }
	set id [dre_koop_ticker_id $ent]
	if {$id == -1} { eval [list dre_koop_ticker $ent] $args; return }
	set t [dre_koop_tickertext $ent $args]
	if {$t != ""} { catch { newsticker change $id -text $t } }
}
proc dre_koop_tickerweg {ent} {
	if {[net localid] == 0} { return }
	set id [dre_koop_ticker_id $ent]
	if {$id != -1} { catch { newsticker delete $id } }
}
proc dre_koop_umzug {min} {
	if {[net localid] == 0} { return }
	if {[info exists ::dre_koop_umzug_id]} { catch { newsticker delete $::dre_koop_umzug_id } }
	set t "Nur noch $min Minuten Zeit zum Umzug!"
	catch { set t [lmsg_param "Nur noch -1- Minuten Zeit zum Umzug!" "-1- $min"] }
	catch { set ::dre_koop_umzug_id [newsticker new [net localid] -text $t -time 60]; newsticker change $::dre_koop_umzug_id -click "newsticker delete $::dre_koop_umzug_id" }
}

# Questbuch (v6): Ereignis QL_* wie beim Host setzen (der Questlog liest die Story-Ereignisse der Engine, diary_15.tcl)
proc dre_koop_ql {ev} {
	if {[net localid] == 0} { return }
	catch { sm_set_event $ev }
}

# --- Einrichtung nach dem Laden (alle PCs) --------------------------------------------------------------------------------
# Spieler 5 = Mitspieler (1-4 KI-Voelker, 6 Figuren, 7 Drache; 5 nur Statisten in Schwefel/Kristall/Lava-Sequenzen -> ab Stufe 2 umnummerieren).
# Diplomatie wird nicht uebertragen -> auf jedem PC setzen (wie Spieler 0, mit 0 verbuendet).
# v11b (W570/W618): Kamera des Gasts auf den ersten eigenen sichtbaren Zwerg (Zoomstufe bleibt)
proc dre_koop_kamera {} {
	set l [obj_query 0 -class Zwerg -owner [net localid] -cloaked 1]   ;# v16o: auch direkt nach dem Laden
	if {$l == 0} { return 0 }
	foreach z $l {
		set p [get_pos $z]
		if {[lindex $p 0] > 0 && [lindex $p 1] > 0} {
			set zoom 1.5; catch { set zoom [lindex [get_view] 2] }
			catch { set_view [lindex $p 0] [lindex $p 1] $zoom }
			log "DRE KOOP: Kamera auf Zwerg $z ($p)"
			return 1
		}
	}
	return 0
}

# v16l: Doppel aus Spielstaenden mit v14-v16k entfernen (Host und Gast). Vom Gast angelegte echte Deko-Klassen-Objekte stehen unter
# Gast-Steuerung (dre_steuerung 5, Test 18.11.: Trigger_Urw_006 605 und Trigger_Gleipnir 597 im Gast-Startbereich).
# Weg damit: jeder Trigger_* unter Gast-Steuerung (mp_koop legt beim Gast nie Ausloeser an) und jedes andere Objekt einer
# echten dummy-Klasse unter Gast-Steuerung, wenn an derselben Stelle (< 0,3) ein gleiches Objekt unter Host-Steuerung steht.
proc dre_koop_doppel_weg {} {
	if {![llength [info commands dre_steuerung]]} { return }
	set l [obj_query 0 -limit 12000 -cloaked 1]
	if {$l == 0} { return }
	set gast {}
	foreach o $l {
		if {[catch {get_objclass $o} k] || [catch {get_class_type $k} t] || $t != "dummy" || [dre_koop_nur_grafik $k]} { continue }
		if {[catch {dre_steuerung $o} st]} { continue }
		if {$st == 0} { lappend host($k) $o } else { lappend gast [list $o $k] }
	}
	set n 0; set weg {}
	foreach e $gast {
		foreach {o k} $e break
		set raus [string match Trigger_* $k]
		if {!$raus && [info exists host($k)]} {
			set p [get_pos $o]
			foreach h $host($k) { if {[vector_dist $p [get_pos $h]] < 0.3} { set raus 1; break } }
		}
		if {$raus && ![catch {del $o}]} { incr n; lappend weg "$o:$k" }
	}
	set ::dre_koop_doppel_liste $weg
	if {$n} { log "DRE KOOP v16l: $n Doppel vom Gast-Nachbau entfernt: [lrange $weg 0 19]" }
}
# v16p (Plan 5, Nachtschicht 18./19.11., decomp/out/plan5_obj_init.md Faelle 4/5): Beim Gleichstand-Laden (Weltwechsel) bekommt der
# Gast fuer SEINE Zwerge/Babys die Host-Kopie - deren Tcl-Werte aus init/Zeitgebern fehlen dort (Geschlecht "unset", Geburtszeit,
# Clan, Aussehen, Eltern, Schwangerschaft) -> keine Geburten mehr, falsches Alter, Clanname-Fehler. Der Gast sichert diese
# IDENTITAETS-Werte unmittelbar vor dem MP-Laden (Huelle nacht79t ruft dre_koop_gast_sichern) in eine Datei und setzt sie nach dem
# Laden fuer Objekte mit gleicher Nummer und Klasse wieder ein (nur wenn die Datei hoechstens 120 s alt ist). Bewusst KEINE
# Aufgaben-/Weg-Variablen (enthalten nach einer Kartenverschiebung alte Koordinaten).
set ::dre_gast_werte {dre_geburt_t gnome_gender birthtime gnome_initialized is_initialized was_baby is_old myhairs myglasses haircolor hatcolor clothing clothes_changed hairlist b_brille style gend clan clanname own reprod_partner reprod_pregnancy partner_preference_list mothers fathers mother father childrenasym is_human current_muetze_ref dre_iq_soll}
# v16p (Befund 19.11. 20:52 am Nutzer-Spielstand: im HOST-Spielstand haben die Gast-Zwerge gnome_gender "unset", Vorgabe-Geburtszeit,
# gnome_initialized 0 - init lief nur beim Gast): Der Gast schickt die Identitaets-Werte seiner Zwerge/Babys alle 30 s (nur Aenderungen)
# an den Host, der setzt sie in seine Kopien -> sie stehen in jedem Host-Spielstand (Weiterspielen am naechsten Tag, Gleichstand).
# v16q (Plan 5 Faelle 6/8/9, decomp/out/plan5_obj_init.md): dasselbe fuer Objekte, die der GAST steuert - Pilze (agephase: sonst
# "can't read dieanim" beim Ernten nach dem Gleichstand), Zucht-Hamster (is_farmed/myfarm: sonst gelten sie als wild), Farm (welche
# Pilze sie gepflanzt hat) und Pilz-Myzel. Leere Werte gehen als "-leer-".
array set ::dre_gast_werte_kl {
	Pilz {agephase its_myzel is_farmed is_dying}
	Hamster {is_farmed myfarm farmpos is_paralyzed}
	Farm {mypilzes usedpilzslots torotten pilzinitial parenthamsters originalworm gnomewashere}
	PilzMyzel {plzcnt nopilz lastplz plzstarttimer plztimer}
}
proc dre_koop_werte_objekte {ich} {
	set r {}
	set l [obj_query 0 -class {Zwerg Baby} -owner $ich -limit 200 -cloaked 1]; if {$l == 0} { set l {} }
	foreach o $l { lappend r [list $o $::dre_gast_werte] }
	set l [obj_query 0 -class [array names ::dre_gast_werte_kl] -limit 3000 -cloaked 1]; if {$l == 0} { set l {} }
	foreach o $l {
		if {[catch {dre_steuerung $o} st] || int($st) != $ich} { continue }
		lappend r [list $o $::dre_gast_werte_kl([get_objclass $o])]
	}
	return $r
}
proc dre_koop_werte_senden {} {
	if {[catch {net localid} ich] || $ich == 0} { return 0 }
	if {[info exists ::dre_ws_zeit] && [clock seconds] - $::dre_ws_zeit < 30} { return 0 }
	set ::dre_ws_zeit [clock seconds]
	set n 0
	foreach e [dre_koop_werte_objekte $ich] {
		foreach {o vl} $e break
		;# v16r (Plan 5 Z3): Arbeitszeit ist ein Engine-Wert (set_worktime, +0x354/+0x358), nicht uebertragen -> als Pseudo-Wert _worktime
		if {[lsearch -exact {Zwerg Baby} [get_objclass $o]] >= 0 && ![catch {get_worktime $o} wt] && [llength $wt] == 2} {
			set wt [format "%.2f %.2f" [lindex $wt 0] [lindex $wt 1]]
			if {![info exists ::dre_ws_alt($o,_worktime)] || $::dre_ws_alt($o,_worktime) != $wt} { set ::dre_ws_alt($o,_worktime) $wt; dre_koop_senden "dre_koop_werte $o _worktime $wt"; incr n }
		}
		foreach v $vl {
			if {[catch {obj_eval $o [list info exists $v]} da] || !$da} { continue }
			if {[catch {obj_eval $o [list set $v]} w]} { continue }
			if {[info exists ::dre_ws_alt($o,$v)] && $::dre_ws_alt($o,$v) == $w} { continue }
			if {$w == ""} { set ::dre_ws_alt($o,$v) $w; dre_koop_senden "dre_koop_werte $o $v -leer-"; incr n; continue }   ;# v16q
			if {![regexp {^[A-Za-z0-9_.-]+( [A-Za-z0-9_.-]+)*$} $w]} { continue }   ;# nur einfache Werte/Listen (Kanal-Zeichensatz)
			if {$v == "gnome_gender" && $w == "unset"} { continue }   ;# Test R5 19.11.: nie einen unbekannten Wert verteilen
			if {[string length $w] > 300} { continue }
			set ::dre_ws_alt($o,$v) $w
			dre_koop_senden "dre_koop_werte $o $v $w"
			incr n
		}
	}
	return $n
}
proc dre_koop_werte {nr v args} {
	if {[catch {net localid} ich] || $ich != 0} { return }
	if {![llength $args] || [catch {obj_valid $nr} ok] || !$ok} { return }
	set kl [get_objclass $nr]
	if {[lsearch -exact {Zwerg Baby} $kl] >= 0 && $v == "_worktime"} {   ;# v16r
		if {[get_owner $nr] == 0 || [llength $args] != 2} { return }
		foreach w $args { if {![string is double -strict $w]} { return } }
		catch { set_worktime $nr [lindex $args 0] [lindex $args 1] }
		return
	}
	if {[lsearch -exact {Zwerg Baby} $kl] >= 0} {
		if {[lsearch -exact $::dre_gast_werte $v] < 0 || [get_owner $nr] == 0} { return }   ;# nur Gast-Zwerge
	} elseif {[info exists ::dre_gast_werte_kl($kl)]} {
		if {[lsearch -exact $::dre_gast_werte_kl($kl) $v] < 0} { return }
		if {[catch {dre_steuerung $nr} st] || int($st) == 0} { return }   ;# v16q: nur, was der Gast steuert
	} else { return }
	set w [expr {[llength $args] == 1 ? [lindex $args 0] : $args}]
	if {$w == "-leer-"} { set w "" }
	if {$v == "gnome_gender" && $w == "unset"} { return }
	catch { obj_eval $nr [list set $v $w] }
	if {![info exists ::dre_werte_n]} { set ::dre_werte_n 0 }
	incr ::dre_werte_n
}
proc dre_koop_gast_sichern {} {
	if {[catch {net localid} ich] || $ich == 0} { return 0 }
	set z {}; set l {}
	foreach e [dre_koop_werte_objekte $ich] {
		foreach {o vl} $e break
		lappend l $o
		set k [get_objclass $o]
		if {[lsearch -exact {Zwerg Baby} $k] >= 0 && ![catch {get_worktime $o} wt] && [llength $wt] == 2} { lappend z [list $o $k _worktime $wt] }   ;# v16r
		foreach v $vl {
			if {[catch {obj_eval $o [list info exists $v]} da] || !$da} { continue }
			if {[catch {obj_eval $o [list set $v]} w]} { continue }
			lappend z [list $o $k $v $w]
		}
	}
	catch { set f [open diggles_re_gast_werte.txt w]; puts $f [list [clock seconds] $z]; close $f }
	log "DRE KOOP v16p: [llength $z] Werte von [llength $l] Gast-Zwergen/Babys vor dem Laden gesichert"
	return [llength $z]
}
proc dre_koop_gast_zurueck {} {
	if {[catch {net localid} ich] || $ich == 0} { return 0 }
	if {[catch {set f [open diggles_re_gast_werte.txt r]; set d [read $f]; close $f}]} { return 0 }
	catch { file delete diggles_re_gast_werte.txt }
	if {[llength $d] != 2 || [clock seconds] - [lindex $d 0] > 120} { log "DRE KOOP v16p: Sicherung veraltet - nicht verwendet"; return 0 }
	set n 0
	foreach e [lindex $d 1] {
		foreach {o k v w} $e break
		if {[catch {obj_valid $o} ok] || !$ok || [get_objclass $o] != $k} { continue }
		if {$v == "_worktime"} { if {[get_owner $o] == $ich && [llength $w] == 2} { catch { set_worktime $o [lindex $w 0] [lindex $w 1]; incr n } }; continue }   ;# v16r
		if {[lsearch -exact {Zwerg Baby} $k] >= 0} {
			if {[get_owner $o] != $ich || [lsearch -exact $::dre_gast_werte $v] < 0} { continue }
		} elseif {![info exists ::dre_gast_werte_kl($k)] || [lsearch -exact $::dre_gast_werte_kl($k) $v] < 0} { continue }
		if {![catch {obj_eval $o [list set $v $w]}]} { incr n }
	}
	log "DRE KOOP v16p: $n Werte der Gast-Zwerge/Babys nach dem Laden wieder eingesetzt"
	set ::dre_gast_zurueck_n $n
	return $n
}
# v16zi (Testkampagne 23.11., Nutzer: "auf der Gast-Lichtung sieht man den Himmel oben nicht, schwarzer Nebel, auf beiden PCs, von Anfang an"):
# Die Host-Lichtung deckt Campaign.tcl:206-209 mit einem FogRemover (239/14, fog_remove 0 46 22) auf. Die Gast-Lichtung bekommt in
# dre_gb_einrichten dasselbe +60 (299/14) fuer Platz 5 - aber nur auf dem Gast-PC; die Sichtweite (set_fogofwar) geht nicht uebers Netz,
# die Host-Kopie hat keine, und ab dem ersten gemeinsamen Laden (Host-Spielstand) deckte der Gast-FogRemover nichts mehr auf (Vermutung,
# Bild: Himmel nur so weit frei, wie die Zwerge sehen). Jetzt nach jedem Laden auf beiden PCs: Sichtweite des Gast-FogRemovers neu setzen
# und den schwarzen Nebel fuer Platz 0 und 5 entfernen - nur bis zur Grasnarbe (Zeile y0+30), der Untergrund bleibt unberuehrt (Nutzerwunsch).
proc dre_koop_gb_himmel {} {
	if {![dre_gb_startwelt]} { return 0 }
	set fr [dre_gb_merker 5]
	if {$fr == ""} { return 0 }
	set p [get_pos $fr]; set x [expr {int([lindex $p 0])}]; set y [expr {int([lindex $p 1])}]
	set boden [expr {$::dre_gb_y0 + 31}]
	set yr [expr {$boden - 1 - $y}]
	if {$yr < 1} { return 0 }
	catch { set_fogofwar $fr 46 $yr }
	set n 0
	foreach pl {0 5} { if {![catch { remove_black_fog $pl [expr {$x - 46}] 0 [expr {$x + 47}] $boden }]} { incr n } }
	log "DRE KOOP v16zi: Himmel ueber der Gast-Lichtung frei (FogRemover $fr, x [expr {$x - 46}]..[expr {$x + 46}], y 0..[expr {$boden - 1}], $n Spieler)"
	return $n
}
# v16zi: Nach dem Laden lief dre_koop_gb_himmel beim Gast zu frueh (Test W1209: Himmel frei, Tannenspitzen aber "nicht in Sicht" =
# weisslich; von Hand spaeter aufgerufen -> gruen). Daher zusaetzlich 5 s und 20 s nach dem Laden noch einmal (Takt auf beiden PCs).
# v51 (Nutzer 10.12. 00:13, Foto): Bei einem FRISCHEN Kampagnen-Start legt der Gast seine Lichtung erst nach dem Laden an (Anfrage an den Host,
# oft > 20 s) - beim Host fanden beide Versuche (5 s, 20 s) noch keinen Lichtungs-Merker, der Himmel ueber der Gast-Lichtung blieb beim Host
# schwarz (beim Gast selbst richtig). Jetzt: Versuche bei 5, 20, 35, 50, 70, 90, 120, 150, 180 s - alle, auch nach Erfolg (siehe unten).
proc dre_koop_gb_himmel_spaet {} {
	if {[info exists ::dre_gbh_bau] && $::dre_gbh_bv < 2} {
		set d2 [expr {[gettime] - $::dre_gbh_bau}]
		if {$d2 < 0 || $d2 > 120} { set ::dre_gbh_bv 2 } elseif {$d2 >= [lindex {3 20} $::dre_gbh_bv]} {
			incr ::dre_gbh_bv; set r -; catch { set r [dre_koop_gb_himmel] }
			catch { dre_log "DRE koop v51: Himmel Gast-Lichtung nach dem Bau, Versuch $::dre_gbh_bv bei [format %.0f $d2] s: Ergebnis $r" }
		}
	}
	if {![info exists ::dre_koop_geladen] || ![info exists ::dre_gbh_n] || $::dre_gbh_n >= 2} { return }
	set d [expr {[gettime] - $::dre_koop_geladen}]
	if {$d < 0 || $d > 190} { set ::dre_gbh_n 2; return }
	if {![info exists ::dre_gbh_v]} { set ::dre_gbh_v 0 }
	;# Test 10.12. 00:49 (Protokoll): bei einem frischen Start fehlt das Gelaende der Gast-Lichtung beim Host bis ~150-180 s (Versuche 1-8
	;# "Gelaende 0", Versuch 9 bei 181 s ok). Der Bau selbst deckt jetzt sofort auf (dre_koop_gb_bitte); diese Stufen bleiben fuer geladene
	;# Spielstaende (Lichtung schon da) und als Rueckfall - alle bis 180 s, auch nach Erfolg (remove_black_fog ist billig).
	set stufen {5 20 35 50 70 90 120 150 180}
	if {$::dre_gbh_v >= [llength $stufen]} { set ::dre_gbh_n 2; return }
	if {$d < [lindex $stufen $::dre_gbh_v]} { return }
	incr ::dre_gbh_v
	set r -; set g -; catch { set g [dre_gb_gelaende_da] }; if {$g == 1} { catch { set r [dre_koop_gb_himmel] } }
	catch { dre_log "DRE koop v51: Himmel Gast-Lichtung Versuch $::dre_gbh_v bei [format %.0f $d] s: Gelaende $g, Ergebnis $r" }
}
# --- v16zn (Nutzer 24.11.) ----------------------------------------------------------------------------------------------------
# K43: Nach dem Weltwechsel trugen alle Gast-Objekte in ::myref (obj_init: "set myref [get_ref this]", in allen Klassen die EIGENE Nummer)
# noch ihre alte Nummer - Farm 3381 hielt sich fuer 360 (heute ein Stein), Zwerge/Bar ebenso; Host-Objekte waren richtig. Folge: Farm-
# Hamster liessen sich beim Gast nicht aufnehmen (Hamster catch_farmhamster ruft "call_method $myfarm actualize_hamsters" am Stein auf ->
# Tcl-Fehler, take_item bricht nach der Animation ab; Planer-Auftraege laufen ohne Hamster weiter). Jetzt auf beiden PCs nach dem Laden
# und jede Minute: myref = eigene Nummer; Zucht-Hamster, deren Farm-Verweis auf eine alte Farm-Nummer oder auf keine Farm zeigt,
# bekommen die Farm, in der sie stehen (steuert dieser PC den Hamster: set_farmhamster, sonst nur die Werte der Kopie).
# v16zr (24.11. 12:55): Hamster gehoert nur dann zu einer Farm, wenn er in deren Kasten liegt (farm.tcl actualize_hamsters: -boundingbox
# {-2 -0.5 -3 2 0.5 3}); daneben liegende zaehlt die Farm nicht - die sollen frei (betaeubt) bleiben, damit ein Zwerg sie hineintraegt.
proc dre_im_farmkasten {h f} {
	if {[catch {get_pos $h} a] || [catch {get_pos $f} b]} { return 0 }
	return [expr {abs([lindex $a 0]-[lindex $b 0]) <= 2.0 && abs([lindex $a 1]-[lindex $b 1]) <= 0.5 && abs([lindex $a 2]-[lindex $b 2]) <= 3.0}]
}
set ::dre_myref_klassen {Zwerg Farm Bar Barbetrieb Disco Theater Bowlingbahn Fitnessstudio Mittelalterbad Mittelalterwohnzimmer Industriebad Industriewohnzimmer Luxusbad Luxuswohnzimmer Plattmachfalle SteinfalleMedusa}
proc dre_koop_myref_heilen {} {
	set n 0; array set alt {}
	set l [obj_query 0 -class $::dre_myref_klassen -limit 3000 -cloaked 1]; if {$l == 0} { set l {} }
	foreach o $l {
		if {[catch {obj_eval $o {expr {[info exists ::myref] ? $::myref : -1}}} m] || $m == -1 || $m == $o} { continue }
		if {[catch {obj_eval $o {set ::myref [get_ref this]}}]} { continue }
		if {[get_objclass $o] == "Farm"} { set alt($m) $o }
		incr n
		if {$n <= 30} { log "DRE KOOP v16zn: [get_objclass $o] $o hielt sich fuer $m - berichtigt" }
	}
	set h 0; set ich [net localid]
	set l [obj_query 0 -class Hamster -limit 3000 -cloaked 1]; if {$l == 0} { set l {} }
	foreach o $l {
		if {[catch {obj_eval $o {list $::is_farmed $::myfarm}} v] || [llength $v] != 2} { continue }
		foreach {fa mf} $v break
		if {![string is integer -strict $mf] || !$fa || $mf == 0} { continue }
		if {[catch {is_contained $o} ct] || $ct} { continue }   ;# getragen (Lage -100/-100): nichts aendern
		if {[info exists alt($mf)]} { set nf $alt($mf) } elseif {[catch {obj_valid $mf} ok] || !$ok || [get_objclass $mf] != "Farm"} {
			set nf [obj_query $o -class Farm -range 4 -limit 1]
			if {$nf == 0 || $nf == ""} { continue }
			if {![dre_im_farmkasten $o $nf]} { set nf 0 }   ;# v16zr
		} elseif {[vector_dist3d [get_pos $o] [get_pos $mf]] > 8.0} {
			;# v16zo (Nutzer 24.11. 12:15, K47): Zucht-Hamster weit weg von seiner Farm (aus der Farm getragen und anderswo abgelegt; Hamster 1752:
			;# myfarm 2352 = Host-Farm, lag an der Gast-Farm 3381) -> Farm, in deren Naehe er steht, sonst wieder normaler Hamster (set_farmhamster 0
			;# wie free_parenthamsters in farm.tcl); betaeubt bleibt er (dann nimmt ihn der Planer als Material)
			set nf [obj_query $o -class Farm -range 4 -limit 1]
			if {$nf == "" || $nf == 0 || ![dre_im_farmkasten $o $nf]} { set nf 0 }   ;# v16zr: nur im Kasten zuordnen, sonst freigeben
		} else { continue }
		if {$nf != 0 && ([catch {get_boxed $nf} bx] || $bx)} { continue }   ;# eingepackte Farm (z. B. 6093 bei -100/-100) nie
		if {![catch {dre_steuerung $o} st] && int($st) == $ich} {
			if {[catch { call_method $o set_farmhamster $nf }]} { continue }
		} else {
			if {$nf == 0} { continue }   ;# v16zo: freigeben nur auf dem PC, der den Hamster steuert (Attribut farmed geht von dort aus)
			if {[catch { obj_eval $o [list set ::myfarm $nf]; obj_eval $o [list set ::farmpos [get_pos $nf]] }]} { continue }
		}
		incr h
		if {$h <= 30} { log "DRE KOOP v16zn: Zucht-Hamster $o Farm $mf -> $nf" }
	}
	return [expr {$n + $h}]
}
# K42 (Nutzer: "die partner sollen bei beiden spielern unbedingt auch ueber mehrere reloads hinweg gespeichert bleiben"): Die Engine-
# Angaben partner_info (Partner, schwanger) setzt das Spiel nur auf dem PC, der den Zwerg steuert (z_spare_reprod.tcl reprod_becomepartner,
# Empfaengnis). Die Host-Kopie der Gast-Zwerge hatte sie nie, also auch der Host-Spielstand nicht -> nach dem Laden fehlten sie beim Gast
# (24.11.: Nastjenka partner_info 0, reprod_partner 573). Die Tcl-Werte reprod_partner/reprod_pregnancy kommen dagegen ueber dre_koop_werte
# zum Host und stehen im Spielstand. Jetzt auf beiden PCs: partner_info aus den Tcl-Werten ergaenzen.
#  - Partner: nur setzen, wenn reprod_partner ein gueltiger Zwerg ist (nie loeschen: reprod_removepartner leert nur den Tcl-Wert).
#  - Schwanger: Kopien (fremd gesteuert) folgen reprod_pregnancy in beide Richtungen; der steuernde PC ergaenzt nur 0 -> 1.
#  - Geburt: dre_geburt_t (ungefaehrer Termin, ab dem ersten Durchlauf nach der Empfaengnis +1000 s wie z_spare_reprod) steht im Spielstand.
#    Ist die Geburt 600 s ueberfaellig (Zeitgeber evt_zwerg_birth/_forced beim Laden verloren), stellt der steuernde PC sie neu
#    (bear_child prueft reprod_pregnancy und partner_info selbst - doppelt kann es nicht kommen).
proc dre_koop_partner_heilen {} {
	set n 0; set ich [net localid]; set jetzt [gettime]; set jetzt_s [clock seconds]
	set l [obj_query 0 -class Zwerg -limit 500 -cloaked 1]; if {$l == 0} { set l {} }
	foreach z $l {
		if {[info exists ::dre_ph_ohne($z)] && $jetzt_s - $::dre_ph_ohne($z) < 300 && $jetzt_s >= $::dre_ph_ohne($z)} { continue }   ;# v50: Zwerg ohne Interpreter (z. B. Gast-Zwerg beim Host) 5 min nicht abfragen
		if {[catch {obj_eval $z {list [expr {[info exists ::reprod_partner] ? $::reprod_partner : 0}] [expr {[info exists ::reprod_pregnancy] ? $::reprod_pregnancy : 0}] [expr {[info exists ::dre_geburt_t] ? $::dre_geburt_t : -1}]}} v] || [llength $v] != 3} { if {[string match "*missing tcl interpreter*" $v]} { catch { set ::dre_ph_ohne($z) $jetzt_s } }; continue }
		catch { unset ::dre_ph_ohne($z) }
		foreach {p s gt} $v break
		set eigen [expr {![catch {dre_steuerung $z} st] && int($st) == $ich}]
		if {[string is integer -strict $p] && $p != 0 && ![catch {obj_valid $p} ok] && $ok && [get_objclass $p] == "Zwerg"} {
			if {[catch {partner_info getpartner $z} ap] == 0 && $ap != $p && ($ap == 0 || !$eigen)} { if {![catch { partner_info setpartner $z $p }]} { incr n } }
		}
		if {[catch {partner_info getpregnancy $z} as]} { continue }
		if {$s == 1 && !$as} { if {![catch { partner_info setpregnancy $z 1 }]} { incr n } } elseif {$s != 1 && $as && !$eigen} { if {![catch { partner_info setpregnancy $z 0 }]} { incr n } }
		if {!$eigen} { continue }
		if {$s != 1} { if {$gt != -1} { catch { obj_eval $z {unset ::dre_geburt_t} } }; continue }
		if {$gt == -1} { catch { obj_eval $z [list set ::dre_geburt_t [expr {$jetzt + 1000.0}]] }; continue }
		if {$jetzt > $gt + 600.0} {
			catch { obj_eval $z {timer_event this evt_zwerg_birth -attime [expr {[gettime] + 3}] -num1 1} }
			catch { obj_eval $z [list set ::dre_geburt_t $jetzt] }
			log "DRE KOOP v16zn: Geburt von [get_objname $z] ($z) war ueberfaellig - Zeitgeber neu gestellt"
		}
	}
	if {$n} { log "DRE KOOP v16zn: $n Partner-/Schwanger-Angaben aus den Tcl-Werten ergaenzt" }
	return $n
}
# v16zo (Nutzer 24.11. 12:15, K47: "einige Windows-Wiggles rennen dauerhaft mit Hamsterkeulen in der Hand herum"): Beim Essen haengt
# change_tool ein Ess-Requisit (Essgrillhamster, Essgrillpilz ...; rohstoffe.tcl) an die Hand und merkt es in current_tool_item; erst der
# naechste Werkzeugwechsel loest es (change_tool_finish_in). Nach dem Laden fehlte den Gast-Zwergen dieser Merker (W1407: Petter/Vico
# current_tool_item 0, Keule 7933/7941 per Link an ihnen; 7933 sogar vom Host gesteuert) -> die Keule blieb fuer immer. Jetzt auf dem PC, der
# den Zwerg steuert: haengt ein Ess-Requisit an ihm und ist es weder current_tool_item noch current_lefttool_item, loesen und loeschen.
set ::dre_ess_klassen {Essgrillhamster Essgrillpilz Esspilzbrot Essgourmetsuppe Esshamstershake Essraupensuppe_teller Essraupenschleimkuchen}
proc dre_koop_ess_heilen {} {
	;# v16zp (Test K124, W1410): direkt nach dem Laden ist der Objekt-Abgleich angehalten (Huelle g_netz_pause) - ein del dort kam beim anderen
	;# PC nie an (7941/6469 blieben beim Host haengen). Darum erst ab 30 s nach dem Laden.
	if {[info exists ::dre_koop_geladen] && [gettime] - $::dre_koop_geladen < 30 && [gettime] >= $::dre_koop_geladen} { return 0 }
	set n 0; set ich [net localid]
	foreach k $::dre_ess_klassen {
		if {[catch {obj_query 0 -class $k -limit 300 -cloaked 1} l] || $l == 0} { continue }
		foreach e $l {
			if {[catch {get_linked_to $e} t] || $t == 0 || $t == "" || [catch {get_objclass $t} tk] || $tk != "Zwerg"} { continue }
			if {[catch {dre_steuerung $t} st] || int($st) != $ich} { continue }
			if {[catch {obj_eval $t {list $::current_tool_item $::current_lefttool_item}} cur]} { continue }
			if {[lsearch -exact $cur $e] >= 0} { continue }
			catch { link_obj $e }
			catch { set_visibility $e 0 }
			if {![catch {dre_steuerung $e} es] && int($es) == $ich} { catch { del $e } } else {
				;# v16zp: Requisit steuert der andere PC (W1410: 7933 st=0 an Gast-Zwerg Petter) -> dort loeschen lassen (hoechstens 3 Bitten)
				if {![info exists ::dre_ess_bitte($e)]} { set ::dre_ess_bitte($e) 0 }
				if {$::dre_ess_bitte($e) < 3} { incr ::dre_ess_bitte($e); dre_koop_senden "dre_koop_ess_weg $e" }
			}
			incr n
			if {$n <= 20} { log "DRE KOOP v16zo: verwaistes $k $e an [get_objname $t] ($t) entfernt" }
		}
	}
	return $n
}
proc dre_koop_ess_weg {nr} {   ;# v16zp: Bitte des anderen PCs - verwaistes Ess-Requisit loeschen, das DIESER PC steuert
	if {![string is integer -strict $nr] || [catch {obj_valid $nr} ok] || !$ok} { return }
	if {[lsearch -exact $::dre_ess_klassen [get_objclass $nr]] < 0} { return }
	if {[catch {dre_steuerung $nr} st] || int($st) != [net localid]} { return }
	catch { link_obj $nr }
	catch { set_visibility $nr 0 }
	catch { del $nr }
	log "DRE KOOP v16zp: Ess-Requisit $nr auf Bitte des Mitspielers geloescht"
}
# v16zs (Nutzer 24.11. 14:20, K51: "die Hoehle mit den 2 Dojos von Windows sieht man auf Linux nur im grauen Nebel"): Gebaeude setzen ihre
# Sichtweite in obj_init/unpackfrombox (genericprod.tcl, tttfow_x/y aus techtreetunes), packtobox setzt -1. Die Dojos (auch ein Host-Dojo) standen
# ausgepackt auf -1/-1 (dre_sicht), obwohl tttfow 12/12 - *vermutlich* ueber den Weltwechsel eingepackt und ohne unpackfrombox ausgepackt, der
# Spielstand traegt -1 weiter. Jetzt auf beiden PCs: ausgepacktes Gebaeude mit tttfow und Sichtweite <= 0 -> set_fogofwar wie in genericprod.
set ::dre_sicht_typen {production energy protection elevator}
proc dre_koop_sicht_heilen {} {
	set n 0
	set l [obj_query 0 -type $::dre_sicht_typen -limit 3000 -cloaked 1]; if {$l == 0} { set l {} }
	foreach b $l {
		if {[catch {get_boxed $b} bx] || $bx} { continue }
		if {[string match "Leiter*" [get_objclass $b]]} { continue }
		if {[catch {dre_sicht $b} s] || [llength $s] < 2 || [lindex $s 0] > 0} { continue }
		if {[catch {obj_eval $b {list $::tttfow_x $::tttfow_y}} t] || [llength $t] != 2} { continue }
		foreach {x y} $t break
		if {![string is double -strict $x] || ![string is double -strict $y] || $x <= 0 || $y <= 0} { continue }
		if {[catch { set_fogofwar $b $x $y }]} { continue }
		incr n
		if {$n <= 20} { log "DRE KOOP v16zs: Sichtweite [get_objclass $b] $b -> $x $y" }
	}
	return $n
}
proc dre_koop_heilen {} {
	if {[info exists ::dre_heil_zeit] && [clock seconds] - $::dre_heil_zeit < 60 && [clock seconds] >= $::dre_heil_zeit} { return }
	set ::dre_heil_zeit [clock seconds]
	catch { dre_koop_myref_heilen }
	catch { dre_koop_partner_heilen }
	catch { dre_koop_ess_heilen }   ;# v16zo
	catch { dre_koop_sicht_heilen }   ;# v16zs (K51)
}
proc dre_koop_nach_laden {} {
	if {[catch {is_storymgr} sm] || !$sm} { log "DRE KOOP: kein Kampagnenstand geladen"; return }
	foreach {a b d} {5 0 ally 0 5 ally} { catch { set_diplomacy $a $b $d } }
	if {[net localid] != 0} { catch { cancel_fade } }   ;# v11 (S4-1d): Abblende vor dem Gleichstand (Tor) blieb beim Gast nach dem Laden stehen
	if {[net localid] != 0} { catch { dre_koop_kamera } }   ;# v11b (W570/W618): nach Lade-Lobby/Tor stand die Kamera des Gasts in der Kartenecke
	dre_koop_dipl_von_0   ;# v10: 5<->N wie 0<->N aus dem Spielstand (Story-Freund/Feind: Brains, Knocker, Vampyre ...), nicht fest neutral
	;# v11: Statisten mit Besitzer 5 aus alten Spielstaenden (vor der Umnummerierung 5 -> 6), z. B. der Zwergenkoenig aus lav_450,
	;# zaehlten als Gast-Zwerge (Tor wartete ewig, Test 15.11. 08:17). Nur der Host aendert den Besitz (er steuert sie).
	;# Test S4-1: nach der Steuerungs-Verteilung gehoert er dem Gast (Besitzer 5) -> beide PCs versuchen es, wer ihn steuert, gewinnt
	set l [obj_query 0 -class Zwerg -owner 5 -cloaked 1]
	if {$l == 0} { set l {} }
	foreach z $l { if {[string match "Zwergenk*nig" [get_objname $z]]} { catch { set_owner $z 6 }; log "DRE KOOP: Statist $z ([get_objname $z]) Besitzer 5 -> 6" } }
	catch { set_ownerrace 5 0 }
	catch { unset ::dre_kam }; catch { if {[info exists ::dre_koop_volk_soll]} { eval dre_koop_volk $::dre_koop_volk_soll } }   ;# v16y
	catch { dre_koop_volk_host }   ;# v16y (nur Host)
	catch { def_hp_ratio Zwerg 5 2.0 0.15 }
	;# v7 (Nutzer 11.11.): Kampagnen-KI wie im Einzelspieler - keine Parteien-Werte aus dem Mehrspieler (KI-Mod v16 prueft ::dre_kampagne)
	catch { unset ::dre_kt_ohne }; catch { unset ::dre_ph_ohne }   ;# v50: KI-Plaetze/Zwerge ohne Interpreter nach jedem Laden neu bestimmen
	for {set i 1} {$i < 8} {incr i} { if {$i != 5} { catch { ai exec $i {set ::dre_kampagne 1; catch {unset ::dre_mp}} } } }
	set ::dre_koop_geladen [gettime]
	catch { unset ::dre_kp_gast }   ;# v16zk (Review W2): nach jedem Laden die Kampagnen-Werte des Hosts neu schreiben
	catch { unset ::dre_kps_zeit }   ;# v16zl (Review 2 W1): Host schickt die Kampagnen-Werte gleich nach dem Laden (die Huelle loescht die Gast-Datei beim Laden)
	if {![info exists ::dre_koop_ladezahl]} { set ::dre_koop_ladezahl 0 }; incr ::dre_koop_ladezahl   ;# v16o: Kamera nach Weltwechsel
	catch { dre_koop_gast_zurueck }   ;# v16p: vor zwerg_init (das ergaenzt nur Fehlendes)
	catch { unset ::dre_heil_zeit }; catch { dre_koop_heilen }   ;# v16zn (K43/K42): eigene Nummer, Farm-Verweise, Partner nach dem Laden
	catch { dre_koop_zwerg_init }   ;# v14
	catch { dre_koop_doppel_weg }   ;# v16l: auf beiden PCs (den Gast-gesteuerten Doppeln wirkt das del des Gasts sicher)
	catch { if {[dre_gb_gelaende_da]} { dre_gb_licht } }   ;# v16m: auch aeltere Spielstaende mit dunkler Gast-Lichtung
	catch { if {[dre_gb_gelaende_da]} { dre_koop_gb_himmel } }   ;# v16zi: Himmel ueber der Gast-Lichtung
	set ::dre_gbh_n 0; catch { unset ::dre_gbh_bau }; catch { unset ::dre_gb_hinweis }   ;# v16zi: spaetere Wiederholungen (dre_koop_gb_himmel_spaet)
	set ::dre_gbh_v 0   ;# v51: Versuchszaehler (Stufen 5..120 s)
	catch { if {[dre_gb_gelaende_da]} { dre_gb_fels_weg } }   ;# v16s/v16w: Felsband unter der Gast-Saeule, auch aeltere Spielstaende
	catch { unset ::dre_mat_zeit ::dre_zi_zeit }
	catch { unset ::dre_prod_soll }   ;# v16zh: gemerkte Gast-Auftraege gelten nur fuer den Stand vor dem Laden
	foreach v {::dre_koop_siedlung_da ::dre_gb_warte ::dre_gb_abgelehnt ::dre_gb_laeuft ::dre_snap_warte} { catch { unset $v } }   ;# v8: neu pruefen (Merker stecken im Spielstand)
	log "DRE KOOP: eingerichtet (Diplomatie, Volk Wiggle und Kampfwerte fuer Spieler 5), localid [net localid]"
}

# --- Zweite Siedlung (Mitspieler), v8 (15.11.): eigener Gast-Startbereich = Kopie von urw_unq_start rechts neben dem Host ---
# Analyse und Belege: decomp/out/nacht1515/gastbereich_analyse.md (Helfer-Analyse 15.11.).
# --- v8: Gast-Startbereich = Kopie von urw_unq_start rechts neben dem Host (nur Startwelt) ----------------------------
# Host-Baustein (208,0) 60x36 (Campaign.tcl:12) -> Gast (268,0). Ungeteilte Fassung: gleiche 81 Objekte wie die 12 Stuecke.
set ::dre_gb_x0 268
set ::dre_gb_y0 0
set ::dre_gb_datei data/templates/urw_unq_start.tcl
set ::dre_gb_ohne {Zwerg Trigger_Urw_006 Trigger_Gleipnir}          ;# nicht kopieren: Host-Zwerge, Story-Ausloeser
set ::dre_gb_erlaubt {Dummy_* *_caves_* Misc_Light* Info_Coll_* Pilz Pilzhut Stein Steinbrocken Kohle Eisenerz Golderz Kristallerz Hamster Raupe Schmetterling Wuker Fresspflanze}
# Gast-eigene Objekte, Lagen relativ zum Baustein: Zwerge splt_urw_unq_start_tBB.tcl:7-35; Feuerstelle = DropPos aus urw_3 (246.84/9.82 - 208)
set ::dre_gb_zwerge {{23.5378 12.78} {25.9993 12.58} {27.0616 12.58} {24.8283 12.48} {28.0973 11.98}}
set ::dre_gb_feuer {38.84 9.82}
# Faesser wie beim Host: Schatztonne + n Grillpilze an derselben Stelle (takeitems.tcl:12-38); z wie im Baustein (tCB.tcl:74/152/204)
set ::dre_gb_faesser {{4 8.06} {4 4.72} {3 3.12}}

proc dre_gb_hohl {x y} { expr {[get_hmap $x $y] < 12} }
proc dre_gb_gelaende_da {} { dre_gb_hohl [expr {$::dre_gb_x0 + 30.5}] [expr {$::dre_gb_y0 + 10.5}] }
proc dre_gb_startwelt {} {
	set ofs {1 1}; catch { set ofs [map getoffset] }
	if {[lindex $ofs 0] != 0 || [lindex $ofs 1] != 0} { return 0 }   ;# nach einem Weltwechsel verschoben
	return [dre_gb_hohl 238.5 10.5]                                  ;# Host-Senke vorhanden
}

# Bodensuche: von yvon (muss Luft sein) abwaerts das erste Feld Y "hohl" mit Feld Y+1 "fest", an drei Punkten (eben)
proc dre_gb_boden {x yvon ybis} {
	if {![dre_gb_hohl $x [expr {int($yvon) + 0.5}]]} { return -1 }
	for {set Y [expr {int($yvon)}]} {$Y <= $ybis} {incr Y} {
		set ok 1
		foreach dx {-0.4 0.0 0.4} {
			set xx [expr {$x + $dx}]
			if {![dre_gb_hohl $xx [expr {$Y + 0.5}]] || [dre_gb_hohl $xx [expr {$Y + 1.5}]]} { set ok 0; break }
		}
		if {$ok} { return [expr {$Y + 0.5}] }
	}
	return -1
}
# wie dre_gb_boden, weicht aber bis 3 Felder seitlich aus; liefert {x y} oder ""
proc dre_gb_stelle {x yvon ybis} {
	foreach d {0 0.5 -0.5 1.0 -1.0 1.5 -1.5 2.0 -2.0 3.0 -3.0} {
		set y [dre_gb_boden [expr {$x + $d}] $yvon $ybis]
		if {$y >= 0} { return [list [expr {$x + $d}] $y] }
	}
	return ""
}
# z vor die Rueckwand legen (from_wall/prod_check_wall vergleichen get_hmap mit z)
proc dre_gb_z {x y zwunsch} {
	set t [get_hmap $x $y]
	if {$zwunsch < $t + 1.5} { set zwunsch [expr {$t + 1.5}] }
	if {$zwunsch > 14.5} { set zwunsch 14.5 }
	return $zwunsch
}
proc dre_gb_frei {x y} {
	set l [obj_query 0 -pos [list $x $y 10] -range 6 -limit 40]      ;# -range misst 3D -> gross, dann x/y selbst pruefen
	if {$l == 0 || $l == ""} { return 1 }
	foreach o $l {
		set k [get_objclass $o]
		if {[string match Dummy_* $k] || [string match *_caves_* $k] || [string match Info_* $k] || [string match Misc_Light* $k] || $k == "FogRemover"} { continue }
		set q [get_pos $o]
		if {abs([lindex $q 0] - $x) < 0.8 && abs([lindex $q 1] - $y) < 1.0} { return 0 }
	}
	return 1
}

# --- Host -----------------------------------------------------------------------------------------------------------------
proc dre_gb_pruefen {} {
	set ::dre_gb_weg {}
	set stop {}
	set x1 [expr {$::dre_gb_x0 - 0.5}]; set x2 [expr {$::dre_gb_x0 + 60.5}]
	set y1 [expr {$::dre_gb_y0 - 0.5}]; set y2 [expr {$::dre_gb_y0 + 36.5}]
	set l [obj_query 0 -limit 8000]
	if {$l == 0} { set l {} }
	foreach o $l {
		if {[catch {get_pos $o} p]} { continue }
		set x [lindex $p 0]; set y [lindex $p 1]
		if {$x < $x1 || $x > $x2 || $y < $y1 || $y > $y2} { continue }
		set k [get_objclass $o]; set ok 0
		foreach m $::dre_gb_erlaubt { if {[string match $m $k]} { set ok 1; break } }
		if {$ok && [get_owner $o] != 5} { lappend ::dre_gb_weg $o } else { lappend stop $k }
	}
	return $stop
}
# Baustein-Skript mit Objektfilter ausfuehren: ausgelassene Klassen liefern einen Platzhalter, dessen Folgebefehle nichts tun
proc dre_gb_mit_filter {skript} {
	set ::dre_gb_neu {}
	set cmds {new set_owner set_physic set_autolight set_boxed call_method}
	foreach c $cmds { rename ::$c ::dre_gb_o_$c }
	proc ::new {k args} {
		if {[lsearch -exact $::dre_gb_ohne $k] >= 0} { return dre_gb_nichts }
		set o [eval [list ::dre_gb_o_new $k] $args]
		lappend ::dre_gb_neu $o
		return $o
	}
	foreach c {set_owner set_physic set_autolight set_boxed call_method} {
		proc ::$c {o args} [format {if {$o == "dre_gb_nichts"} { return 0 }; return [eval [list ::dre_gb_o_%s $o] $args]} $c]
	}
	set r [catch {uplevel #0 $skript} e]
	foreach c $cmds { catch { rename ::$c {} }; rename ::dre_gb_o_$c ::$c }
	if {$r} { log "DRE KOOP v8: Fehler im Baustein: $e"; return $e }
	return ""
}
proc dre_koop_gb_bitte {} {
	if {[net localid] != 0 || ![dre_koop_an] || [info exists ::dre_gb_laeuft]} { return }
	if {[catch {is_storymgr} sm] || !$sm} { return }
	if {[dre_gb_gelaende_da]} { dre_koop_senden "dre_koop_gb_gelaende $::dre_gb_x0 $::dre_gb_y0"; dre_koop_senden "dre_koop_gb_fertig 1"; return }
	if {![dre_gb_startwelt]} { dre_koop_senden "dre_koop_gb_fertig 0 keine_Startwelt"; return }
	set t [obj_query 0 -class Trigger_Urw_006 -limit 1]
	if {$t != 0 && $t != ""} { return }
	set stop [dre_gb_pruefen]
	if {[llength $stop]} {
		log "DRE KOOP v8: Gast-Bereich NICHT gebaut, im Zielrechteck: [lrange $stop 0 9]"
		dre_koop_senden "dre_koop_gb_fertig 0 belegt_[lindex $stop 0]"
		return
	}
	set ::dre_gb_laeuft 1
	set n 0
	foreach o $::dre_gb_weg { if {![catch {del $o}]} { incr n } }
	set f [dre_gb_mit_filter "catch {rename MapTemplateSet {}}; call $::dre_gb_datei; set_ingame_loading 1; MapTemplateSet $::dre_gb_x0 $::dre_gb_y0; set_ingame_loading 0"]
	catch { set_ingame_loading 0 }
	dre_gb_licht   ;# v16m (N3)
	catch { dre_gb_fels_weg }   ;# v16s/v16w
	log "DRE KOOP v8: Gast-Bereich bei $::dre_gb_x0/$::dre_gb_y0: $n Objekte geraeumt, [llength $::dre_gb_neu] neu, Gelaende [dre_gb_gelaende_da] $f"
	;# v51 (Test 10.12. 00:49): die Gast-Lichtung entsteht beim Host erst ~150-180 s nach dem Laden (wenn der Gast fragt) - Himmel gleich
	;# hier aufdecken und kurz danach noch zweimal (dre_koop_gb_himmel_spaet, ::dre_gbh_bau)
	set r -; catch { set r [dre_koop_gb_himmel] }; set ::dre_gbh_bau [gettime]; set ::dre_gbh_bv 0
	catch { dre_log "DRE koop v51: Gast-Lichtung gebaut - Himmel sofort aufgedeckt (Ergebnis $r)" }
	dre_koop_senden "dre_koop_gb_gelaende $::dre_gb_x0 $::dre_gb_y0"
	;# Absicherung (Weg B, optional): dre_koop_senden "dre_koop_gleichstand"  -> Huelle speichert + MP-Laden
	dre_koop_senden "dre_koop_gb_fertig 1"
	unset ::dre_gb_laeuft
}

# --- Gast -----------------------------------------------------------------------------------------------------------------
proc dre_koop_gb_gelaende {x y} {
	if {[net localid] == 0 || [dre_gb_gelaende_da]} { return }
	catch { rename MapTemplateSet {} }
	dre_koop_nur_gelaende "call $::dre_gb_datei; set_ingame_loading 1; catch {MapTemplateSet $x $y}; set_ingame_loading 0"
	dre_gb_licht   ;# v16m (N3)
	catch { dre_gb_fels_weg }   ;# v16s/v16w
	log "DRE KOOP v8: Gelaende Gast-Bereich bei $x/$y nachgebaut (Merker [dre_gb_gelaende_da])"
}
# v16m (N3, Nutzertest 18.11.: Gast-Lichtung deutlich dunkler): map_template schreibt das Grundlicht der Zellen aus der .pmp
# (unq_start: 4 = dunkel) und rechnet danach nur ~4 Zeilen neu (0x599f03-0x599f44, 1/8-Einheiten - Fehler im Original). Beim
# Kartenaufbau faellt das nicht auf (set_light_begin 33 vorher markiert die Zeilen 0-34). set_light_begin 34 und wieder 33
# markiert die Zeilen 0-35 ueber die ganze Breite; gerechnet wird im naechsten Takt (Himmelslicht 20). Test 18.11. 19:20 im
# laufenden Koop-Spiel: Boden, Baeume und Berg der Gast-Lichtung danach so hell wie beim Host (decomp/out/n3_licht_analyse.md).
# v16s (Vorschlag v13, Dauertest E / Test M 19.11.): Unter der Gast-Lichtung liegt bei y 36 ein Felsband (x 308-327, Flecken bis y 40),
# unter der Host-Lichtung (Erdsaeule x 256-259) nur Erde -> der gerade Gast-Schacht (Erdsaeule x 316-319 = x0+48..51) stoesst auf Fels.
# Huelle ab nacht79x: dre_material wandelt feste Felszellen (get_hmap >= 15, Material 0) in Erde um (Zelle+0x18, Variante bleibt).
# Laeuft auf Host und Gast an derselben Stelle -> gleiches Gelaende; wiederholbar (nur Fels wird geaendert); steht danach im Spielstand.
proc dre_gb_fels_weg {} {   ;# v16s/v16w, v16za: ganzer Untergrund der Gast-Lichtung
	if {![llength [info commands dre_material]] || ![dre_gb_startwelt]} { return 0 }
	set n 0
	for {set y [expr {$::dre_gb_y0 + 36}]} {$y <= $::dre_gb_y0 + 40} {incr y} {
		for {set x [expr {$::dre_gb_x0 + 48}]} {$x <= $::dre_gb_x0 + 51} {incr x} {
			if {[get_hmap $x $y] >= 15 && [get_material [list $x $y 0]] == 0} { incr n [expr {int([dre_material $x $y $x $y 2 0])}] }
		}
	}
	;# v16za (Nutzertest 20.11. abends: "ein paar kleine Felsreste unter der Gastlichtung ... nur Erde, damit der Gast dort Hoehlen bauen
	;# kann wie der Host"): den ganzen Untergrund unter der Gast-Lichtung (x0+16..x0+52, y0+34..y0+48) von Fels zu Erde. Zwei Rechtecke,
	;# weil die Zellen gegen get_hmap(x+0.5) um eine halbe Einheit versetzt sind (live geprueft: danach kein Fels mehr in x 284-319, y 34-47).
	catch { incr n [expr {int([dre_material [expr {$::dre_gb_x0 + 16}] [expr {$::dre_gb_y0 + 34}] [expr {$::dre_gb_x0 + 51}] [expr {$::dre_gb_y0 + 47}] 2 0])}] }
	catch { incr n [expr {int([dre_material [expr {$::dre_gb_x0 + 17}] [expr {$::dre_gb_y0 + 35}] [expr {$::dre_gb_x0 + 52}] [expr {$::dre_gb_y0 + 48}] 2 0])}] }
	if {$n} { log "DRE KOOP v16za: $n Felszelle(n) unter der Gast-Lichtung zu Erde" }
	return $n
}
proc dre_gb_licht {} {
	if {![dre_gb_startwelt]} { return }
	catch { set_light_begin 34 }; catch { set_light_begin 33 }
}
proc dre_koop_gb_fertig {ok args} {
	if {[net localid] == 0} { return }
	if {!$ok} { set ::dre_gb_abgelehnt [join $args]; log "DRE KOOP v8: Host lehnt Gast-Bereich ab: $::dre_gb_abgelehnt" }
}
# v16zc (Testkampagne 22.11., K4: "gruene helle Saeulen um die Stuetzbalken" beim Gast): Kollisionskaesten Info_Coll_a..r (Modell kolli_box)
# schalten sich im obj_init auf die durchsichtige Texturvariante 1 (infoobjs.tcl:395 ff.). Texturvarianten gehen nicht uebers Netz -> die Kopien
# beim Gast zeigten die Editor-Variante 0 (gruen). Live-Test W1140: nach set_texturevariation 1 waren die Saeulen weg. Der Gast stellt alle 5 s
# neue Kaesten um, alle 60 s noch einmal alle (Objektnummern werden wiederverwendet). Nur Anzeige auf diesem PC.
proc dre_koop_kolli {} {
	if {[net localid] == 0} { return }
	set t [gettime]
	if {[info exists ::dre_kolli_t] && $t - $::dre_kolli_t < 5 && $t >= $::dre_kolli_t} { return }
	set ::dre_kolli_t $t
	if {![info exists ::dre_kolli_voll] || $t - $::dre_kolli_voll > 60 || $t < $::dre_kolli_voll} { set ::dre_kolli_voll $t; catch { unset ::dre_kolli_ok } }
	set l [obj_query 0 -class {Info_Coll_a Info_Coll_b Info_Coll_c Info_Coll_d Info_Coll_e Info_Coll_f Info_Coll_g Info_Coll_h Info_Coll_i Info_Coll_j Info_Coll_k Info_Coll_l Info_Coll_m Info_Coll_n Info_Coll_o Info_Coll_p Info_Coll_q Info_Coll_r} -limit 3000 -cloaked 1]
	if {$l == 0 || $l == ""} { return }
	foreach o $l { if {![info exists ::dre_kolli_ok($o)]} { catch { set_texturevariation $o 1 }; set ::dre_kolli_ok($o) 1 } }
}
# v16zd (Testkampagne 22.11., K7: nach dem gemeinsamen Laden musste der Gast Steinmetz und Hauklotz neu erfinden): Erfindungen sind Besitzer-
# Attribute Bp<Klasse> und werden auf dem PC gesetzt, der erfindet - sie gehen nicht uebers Netz. Gespeichert wird beim Host, dessen Stand fuer
# Platz 5 nur die Start-Bauplaene kannte -> nach jedem MP-Laden fehlten dem Gast seine Erfindungen. (Im freien Mehrspieler sichert mp_parteien
# sie im GameObserver; die Koop-Kampagne hat keinen.) Jetzt meldet der Gast seine Bauplaene (bei Aenderung, sonst alle 5 min) an den Host,
# der sie fuer den Gast-Platz eintraegt (nie austraegt) - damit stehen sie in jedem Host-Spielstand.
set ::dre_koop_bp_klassen {Abfluss Aufzug Bar Barbetrieb Bier Bordell Bowlingbahn Brauerei Buechse Dampfaufzug Dampfhammer Dampflore Dampfmaschine Disco Dojo Dreherei Eisen Farm Feuerstelle Fitnessstudio Fruchtbarkeitstrank Gold Gourmetsuppe Grabstein Grenzstein Grillhamster Grillpilz Grosse_Holzkiepe Grosser_Heiltrank Hamster Hamstershake Hauklotz Heiltrank Hochofen Holzkiepe Holztuer Hoverboard Industriebad Industriekueche Industrieschlafzimmer Industriewohnzimmer Jungbrunnentrank Kettensaege Keule Kleiner_Heiltrank Krankenhaus Kristall Kristallaufzug Kristallschild Kristallschmiede Kristallstrahl Kristalltuer Labor Lager Laufrad Leiter Leiter_Kristall Leiter_Metall Lichtschwert Liebestrank Luxusbad Luxuskueche Luxusschlafzimmer Luxuswohnzimmer Metallschild Metalltuer Mittelalterbad Mittelalterkueche Mittelalterschlafzimmer Mittelalterwohnzimmer PfeilUndBogen Pilz Pilzbrot Pilzschnaps Plattmachfalle Presslufthammer Raupe Raupenschleimkuchen Raupensuppe Reaktor Reithamster Saegewerk Schild Schleiferei Schmelze Schmiede Schreinerei Schule Schwert SteinfalleMedusa Steinmetz Steinschleuder Steintuer Streitaxt Taucherglocke Tempel Theater Tischlerei Unsichtbarkeitstrank Unverwundbarkeitstrank Wachhaus Waffenfabrik Waffenschmiede Wasserrad Wiederbelebung Zelt}
proc dre_koop_bp_melden {} {
	set ich [net localid]; if {$ich == 0} { return }
	set t [gettime]
	if {[info exists ::dre_bp_mt] && $t - $::dre_bp_mt < 20 && $t >= $::dre_bp_mt} { return }
	set ::dre_bp_mt $t
	set l {}; foreach k $::dre_koop_bp_klassen { if {![catch {get_owner_attrib $ich Bp$k} v] && $v >= 0.5} { lappend l $k } }
	if {$l == {}} { return }
	if {[info exists ::dre_bp_alt] && $::dre_bp_alt == $l && [info exists ::dre_bp_voll] && $t - $::dre_bp_voll < 300 && $t >= $::dre_bp_voll} { return }
	set ::dre_bp_alt $l; set ::dre_bp_voll $t
	for {set i 0} {$i < [llength $l]} {incr i 12} { dre_koop_senden "dre_koop_bp $ich [lrange $l $i [expr {$i + 11}]]" }   ;# Zeilen < 400 Zeichen (Huellen-Filter)
}
proc dre_koop_bp {o args} {
	if {[net localid] != 0 || ![string is integer -strict $o] || $o < 1 || $o > 7} { return }
	set n 0; set neu {}
	foreach k $args { if {[regexp {^[A-Za-z0-9_]+$} $k] && [lsearch -exact $::dre_koop_bp_klassen $k] >= 0 && ![catch {get_owner_attrib $o Bp$k} v] && $v < 0.5} { set_owner_attrib $o Bp$k 1.0; incr n; lappend neu $k } }
	if {$n} { log "DRE KOOP v16zd: $n Bauplaene von Platz $o eingetragen: $neu" }
}
# v16ze (Testkampagne 22.11., K8): Inhalt aus Fass/Schatzkiste beim Mitspieler aus dem Behaelter nehmen (Host: mp_schatzbuch v5 meldet
# "dre_koop_inv_rem behaelter gegenstand x y z"). Ohne das hing die Kopie weiter im Behaelter und verschwand mit ihm.
proc dre_koop_inv_rem {c i x y z} {
	if {[net localid] == 0} { return }
	if {![string is integer -strict $c] || ![string is integer -strict $i] || ![obj_valid $i]} { return }
	set drin 0; catch { if {[obj_valid $c] && [lsearch [inv_list $c] $i] >= 0} { inv_rem $c $i; set drin 1 } }
	if {[string is double -strict $x] && [string is double -strict $y] && [string is double -strict $z]} { catch { set_pos $i [list $x $y $z] } }
	catch { set_visibility $i 1 }; catch { set_hoverable $i 1 }
	log "DRE KOOP v16ze: $i aus Behaelter $c genommen (war drin: $drin)"
}
proc dre_gb_merker {ich} {
	;# v49 (09.12., W2534): Nicht jedes FogRemover des Gasts ist der Lichtungs-Merker. Die Kamera-Sicht (koop_sicht, ::dre_kamfr, z 10) und
	;# gespiegelte Story-Aufdeckungen (dre_koop_sicht) gehoeren ebenfalls Platz 5 - bei einer frisch gebauten Kampagne entstanden sie waehrend
	;# des Intros, der Gast hielt sie fuer seine Lichtung und bat nie darum (keine Zwerge, keine Lichtung). Jetzt zaehlt nur das benannte
	;# Merker-FogRemover (DreGastLichtung) bzw. bei aelteren Staenden ein unbenanntes von dre_gb_sicht (z genau 15, nicht die Kamera-Sicht).
	set l [obj_query 0 -class FogRemover -owner $ich -cloaked 1]
	if {$l == 0 || $l == ""} { return "" }
	set alt ""
	foreach fr $l {
		set n ""; catch { set n [get_objname $fr] }
		if {$n == "DreGastLichtung"} { return $fr }
		if {[info exists ::dre_kamfr] && $fr == $::dre_kamfr} { continue }
		set z 0; catch { set z [lindex [get_pos $fr] 2] }
		if {$alt == "" && [string is double -strict $z] && abs($z - 15.0) < 0.001} { set alt $fr }
	}
	return $alt
}
proc dre_gb_sicht {ich pos} {
	set fr [new FogRemover]
	set_undeletable $fr 1
	set_pos $fr $pos
	catch { set_objname $fr DreGastLichtung }   ;# v49: eindeutiger Lichtungs-Merker (dre_gb_merker)
	call_method $fr fog_remove $ich 46 22         ;# wie Campaign.tcl:205-209 fuer Spieler 0
	return $fr
}
# v16zb (Testkampagne 22.11., K1): Story-Szenen decken den Nebel ueber ein FogRemover nur fuer Platz 0 auf (infoobjs.tcl method fog_remove,
# z. B. Trigger_Urwald.tcl:97 "fog_remove 0 10 10", Campaign.tcl:209) - beim Gast blieben die Schauspieler im Nebel. Der Host schickt Lage und
# Bereich jedes fog_remove fuer Platz 0 ("dre_koop_sicht x y z xr yr", Aenderung in infoobjs.tcl); der Gast legt an derselben Stelle ein eigenes
# FogRemover an (wie dre_gb_sicht) und loescht es nach 5 s wieder - die Aufdeckung bleibt, wie beim Host nach timer_delete.
proc dre_koop_sicht {x y z xr yr} {
	if {[net localid] == 0} { return }
	foreach v [list $x $y $z $xr $yr] { if {![string is double -strict $v]} { return } }
	sel /obj
	set fr [new FogRemover]
	set_pos $fr [list $x $y $z]
	call_method $fr fog_remove [net localid] $xr $yr
	call_method $fr timer_delete 5
	if {[info exists ::dre_koop_sicht_n]} { incr ::dre_koop_sicht_n } else { set ::dre_koop_sicht_n 1 }   ;# Tcl 8.3: incr legt nichts an
	return $fr
}
proc dre_gb_zwerg {ich x y z} {
	set o [new Zwerg]
	;# v53 (Nutzer 21.12.): y kommt aus dre_gb_boden = letztes hohles Feld (z. B. 29.5); stehende Zwerge haben y des Bodenfelds
	;# (Original-Baustein splt_urw_unq_start_tBB.tcl:7-31: 30.44/30.5) -> 1 Feld tiefer setzen, sonst haengen sie in der Luft
	;# und klettern erst herunter. z wie bisher vor der Rueckwand des hohlen Felds.
	set_pos $o [list $x [expr {$y + 1.0}] [dre_gb_z $x $y $z]]
	set_autolight $o 1
	set_owner $o $ich
	call_method $o init
	return $o
}
proc dre_gb_kiste {ich x y z} {
	set o [new Feuerstelle]                         ;# wie urw_3.tcl:208-209: summon (Besitzer) + packtobox
	set_owner $o $ich
	set_pos $o [list $x $y [dre_gb_z $x $y $z]]
	call_method $o packtobox                        ;# Licht/Partikel/Sicht aus, set_boxed 1 (genericprod.tcl:179-191)
	return $o
}
proc dre_gb_fass {x y z n} {
	set z [dre_gb_z $x $y $z]
	set f [new Schatztonne]; set_pos $f [list $x $y $z]; set_owner $f -1; set_physic $f false
	for {set i 0} {$i < $n} {incr i} { set g [new Grillpilz]; set_pos $g [list $x $y $z]; set_owner $g -1; set_physic $g true }
}

# Normalfall: Gelaende ist da -> Gast-Objekte an den Baustein-Lagen (+60), Hoehe per Bodensuche
proc dre_gb_einrichten {ich} {
	set x0 $::dre_gb_x0; set yv [expr {$::dre_gb_y0 + 20}]; set yb [expr {$::dre_gb_y0 + 34}]; set n 0
	foreach e $::dre_gb_zwerge {
		set s [dre_gb_stelle [expr {$x0 + [lindex $e 0]}] $yv $yb]
		if {$s == ""} { log "DRE KOOP v8: kein Boden fuer Zwerg bei [expr {$x0 + [lindex $e 0]}]"; continue }
		dre_gb_zwerg $ich [lindex $s 0] [lindex $s 1] [lindex $e 1]; incr n
	}
	set s [dre_gb_stelle [expr {$x0 + [lindex $::dre_gb_feuer 0]}] $yv $yb]
	if {$s != ""} { catch { dre_gb_kiste $ich [lindex $s 0] [lindex $s 1] [lindex $::dre_gb_feuer 1] } }
	dre_gb_sicht $ich [list [expr {$x0 + 31}] [expr {$::dre_gb_y0 + 14}] 15]
	catch { set_view [expr {$x0 + 38.7}] 28.8 1.478 -0.29 0.05 }   ;# wie Campaign.tcl:10, +60
	log "DRE KOOP v8: Gast-Bereich eingerichtet ($n Zwerge, Kiste [expr {$s != ""}])"
	;# v51 (Nutzer 10.12.): keine Fertig-Meldung mehr - der Hinweis waehrend der Einleitung (dre_koop_siedlung) reicht
}
# Rueckfall: kein Gelaende -> nur Ausstattung auf freien, ebenen Stellen in Hoehe der Host-Zwerge (alles vom Gast angelegt)
proc dre_gb_rueckfall {ich} {
	set h [obj_query 0 -class Zwerg -owner 0 -limit 1]
	if {$h == 0 || $h == ""} { return }
	set p [get_pos [lindex $h 0]]; set hx [lindex $p 0]; set hy [lindex $p 1]
	set plaetze {}
	foreach r {1 -1} {
		for {set d 2.0} {$d <= 25.0 && [llength $plaetze] < 11} {set d [expr {$d + 0.9}]} {
			set x [expr {$hx + $r * $d}]
			set y [dre_gb_boden $x [expr {$hy - 4}] [expr {$hy + 2}]]
			if {$y < 0 || abs($y - $hy) > 1.1 || ![dre_gb_frei $x $y]} { continue }
			lappend plaetze [list $x $y]
		}
	}
	set i 0
	foreach e $::dre_gb_zwerge { if {$i < [llength $plaetze]} { foreach {x y} [lindex $plaetze $i] break; dre_gb_zwerg $ich $x $y [lindex $e 1]; incr i } }
	if {$i < [llength $plaetze]} { foreach {x y} [lindex $plaetze $i] break; catch { dre_gb_kiste $ich $x $y 9.8 }; incr i }
	foreach e $::dre_gb_faesser { if {$i < [llength $plaetze]} { foreach {x y} [lindex $plaetze $i] break; dre_gb_fass $x $y [lindex $e 1] [lindex $e 0]; incr i } }
	if {$i < [llength $plaetze]} {
		foreach {x y} [lindex $plaetze $i] break
		for {set k 0} {$k < 5} {incr k} { set o [new Pilzstamm]; set_pos $o [list [expr {$x + 0.2 * $k}] $y [dre_gb_z $x $y 4.5]]; set_owner $o -1; set_physic $o true }
	}
	dre_gb_sicht $ich [list $hx [expr {$hy - 16}] 15]
	log "DRE KOOP v8: Rueckfall - Ausstattung auf [llength $plaetze] Stellen bei x [format %.1f $hx] (Grund: [expr {[info exists ::dre_gb_abgelehnt] ? $::dre_gb_abgelehnt : {kein Gelaende}}])"
}

proc dre_koop_siedlung {} {
	if {[net localid] == 0 || [info exists ::dre_koop_siedlung_da]} { return }
	if {![info exists ::dre_koop_geladen] || [gettime] - $::dre_koop_geladen < 5} { return }
	set ich [net localid]
	if {[dre_gb_merker $ich] != ""} { set ::dre_koop_siedlung_da 1; return }
	set t [obj_query 0 -class Trigger_Urw_006 -limit 1]
	if {$t != 0 && $t != ""} {                                            ;# urw_3 nimmt alle Zwerge in r100 als Darsteller
		;# v51 (Nutzer 10.12.): der Gast wartet hier 2-4 min ohne Zwerge - einmal kurz sagen, warum
		if {![info exists ::dre_gb_hinweis]} {
			set ::dre_gb_hinweis 1
			set loc de; catch { set loc [locale] }
			set txt [expr {$loc == "de" ? "Kampagne zu zweit: Dein Lager und deine Zwerge kommen nach der Einleitung (rechts neben dem Host)" : "Two-player campaign: your camp and dwarves appear after the intro (right of the host's camp)"}]
			catch { newsticker new $ich -text $txt -color {120 220 120} -priority 1.0 -time 240 }
		}
		return
	}
	set l {}
	foreach z [lnand 0 [obj_query 0 -class {Zwerg Baby} -owner $ich -cloaked 1]] { if {![string match "Zwergenk*nig" [get_objname $z]]} { lappend l $z } }   ;# v11: alter Statist zaehlt nicht
	if {[llength $l]} {                                            ;# Stand aus v7: nur Sicht/Merker
		set q [get_pos [lindex $l 0]]
		dre_gb_sicht $ich [list [lindex $q 0] [expr {[lindex $q 1] - 16}] 15]
		set ::dre_koop_siedlung_da 1; return
	}
	if {[dre_gb_gelaende_da]} { set ::dre_koop_siedlung_da 1; dre_gb_einrichten $ich; return }
	if {![info exists ::dre_gb_warte]} { set ::dre_gb_warte 0 }
	incr ::dre_gb_warte
	if {[info exists ::dre_gb_abgelehnt] || ![dre_gb_startwelt] || $::dre_gb_warte > 40} {
		set ::dre_koop_siedlung_da 1; dre_gb_rueckfall $ich; return
	}
	if {$::dre_gb_warte % 10 == 1} { dre_koop_senden "dre_koop_gb_bitte" }  ;# etwa alle 10 s
}

# ===== v10 (15.11.): Kampagne zu zweit Stufe 3 - Analysen decomp/out/kampagne_stufe3/{urwald,kristall,schwefel_metall,lava_ende}.md =====
# Diplomatie: Der Mitspieler (5) hat gegenueber jedem Volk dieselbe Beziehung wie der Host (0). Die Story aendert nur 0<->N und nur
# beim Host (z. B. Knocker feindlich, Brains Freund) -> der Host spiegelt alle paar Sekunden auf 5 und schickt die Liste an den Gast.
proc dre_koop_dipl_von_0 {} {
	set z ""
	foreach n {1 2 3 4 6 7} {
		set a neutral; set b neutral
		catch { set a [get_diplomacy 0 $n] }; catch { set b [get_diplomacy $n 0] }
		catch { if {[get_diplomacy 5 $n] != $a} { set_diplomacy 5 $n $a } }
		catch { if {[get_diplomacy $n 5] != $b} { set_diplomacy $n 5 $b } }
		append z " $n $a $b"
	}
	return $z
}
# Host: von der Huelle (ab nacht78b) alle 3 s aufgerufen, solange Koop an ist
# v12 (Stufe 3 Kristallwelt): Mitspieler haengt einen Gegenstand ein (Bild an Bild_Positionsmarke, Kristall/Ring an Reflektor oder
# Lasercollector). Sein PC hat ihn am Haken abgelegt und dem Host gegeben (dre_snap_gast: Besitz -1). Der Host haengt ihn ein, sobald
# er ihn steuert (Besitz nicht mehr 5), spaetestens nach 15 s; belegte Haken und verschwundene Objekte werden nur protokolliert.
# v12 (Test D 15.11.): von der Huelle unmittelbar vor dem Gleichstand-Speichern aufgerufen (Host, Spiel-Interpreter) - setzt die nach
# dem Verschieben gemerkten Lagen der Gast-Zwerge erneut (deren Lage-Meldungen haben die Host-Kopie bis dahin evtl. ueberschrieben)
proc dre_koop_vor_gleichstand {} {
	set sm [obj_query 0 -class StoryMgr -limit 1]
	if {$sm == 0 || $sm == ""} { return 0 }
	set n 0; catch { set n [call_method [lindex $sm 0] dre_ww_lagen_setzen] }
	catch { set ::dre_koop_ofs [map getoffset] }   ;# Review S3d M1: kein zweiter Gleichstand ueber den Rueckfall
	return $n
}
proc dre_koop_snap {haken ding} {
	if {[net localid] != 0} { return }
	if {![info exists ::dre_snap_warte]} { set ::dre_snap_warte {} }
	;# Review S3d M2/M3: aeltere Eintraege fuer denselben Gegenstand verwerfen (umgehaengt oder wieder aufgenommen)
	set neu {}; foreach e $::dre_snap_warte { if {[lindex $e 1] != $ding} { lappend neu $e } }
	lappend neu [list $haken $ding [clock seconds]]   ;# Review S3d: echte Zeit (mit Turbo laeuft gettime bis x8 schneller)
	set ::dre_snap_warte $neu
	dre_koop_snap_pruefen
}
proc dre_koop_snap_pruefen {} {
	if {![info exists ::dre_snap_warte] || ![llength $::dre_snap_warte]} { return }
	set rest {}
	set jetzt [clock seconds]
	foreach e $::dre_snap_warte {
		foreach {haken ding t} $e break
		set eingehaengt [expr {[llength $e] > 3}]
		if {[catch {obj_valid $haken} a] || !$a || [catch {obj_valid $ding} b] || !$b} { log "DRE KOOP: Einhaengen $ding an $haken - Objekt weg"; continue }
		set s -1; catch { set s [call_method $haken get_snapped_obj] }
		set lp [vector_add [get_pos $haken] [get_linkpos $haken 0]]
		if {$eingehaengt} {
			;# Test E 15.11.: 30 s nachkontrollieren und bei Bedarf erneut einhaengen - aber nur, wenn er noch frei am Haken liegt
			if {$s == $ding} { if {$jetzt - $t < 30} { lappend rest $e }; continue }
			if {$s != -1 && $s != ""} { log "DRE KOOP: Einhaengen $ding an $haken - inzwischen haengt $s"; continue }
			if {[get_owner $ding] != -1 || [vector_dist [get_pos $ding] $lp] > 1.5} { log "DRE KOOP: Einhaengen $ding an $haken - nicht mehr am Haken (Besitz [get_owner $ding])"; continue }
			catch { dre_steuerung $ding 0 }
			catch { call_method $haken snap_obj $ding }
			log "DRE KOOP: $ding an $haken erneut eingehaengt (Verknuepfung war verloren)"
			if {$jetzt - $t < 30} { lappend rest $e }
			continue
		}
		if {$s != -1 && $s != ""} { log "DRE KOOP: Einhaengen $ding an $haken - Haken schon belegt ($s), Gegenstand faellt herunter"; catch { set_physic $ding 1 }; continue }
		;# Review v12 B M2: nur einhaengen, wenn der Gast ihn wirklich abgegeben hat (Besitz -1); sonst bis 15 s warten, dann verwerfen
		if {[get_owner $ding] != -1} {
			if {$jetzt - $t < 15} { lappend rest $e } else { log "DRE KOOP: Einhaengen $ding an $haken verworfen (Besitz [get_owner $ding])" }
			continue
		}
		;# Test E 15.11.: erst nach 3 s einhaengen - bis dahin kommen noch Lage-/Besitz-Meldungen des Gasts zu diesem Gegenstand
		if {$jetzt - $t < 3} { lappend rest $e; continue }
		;# Review v12 K1 + Test C 15.11.: Die Inventar-Meldung des Gasts kann ihn kurz vorher in die Host-Kopie seines Zwergs gelegt haben (dort
		;# "im Gepaeck", nicht am Haken; ein spaeteres inv_rem risse ihn wieder ab). Erst herausnehmen, an den Haken setzen, dann einhaengen.
		set zl [obj_query 0 -class Zwerg -owner 5 -cloaked 1]; if {$zl == 0} { set zl {} }
		foreach z $zl { if {![catch {inv_list $z} il] && [lsearch -exact $il $ding] >= 0} { catch { inv_rem $z [inv_find_obj $z $ding] }; log "DRE KOOP: $ding aus Host-Kopie von Zwerg $z genommen" } }
		;# Review S3d K1: Steuerung an den Host (sonst liefern Fernaufrufe an den Gegenstand beim Host nichts - Laser-Raetsel mit dem Ring);
		;# der Mitspieler gibt sie bei sich ab (dre_koop_steuerung), damit beide PCs dasselbe annehmen.
		catch { dre_steuerung $ding 0 }
		catch { set_pos $ding $lp }
		catch { call_method $haken snap_obj $ding }
		catch { dre_koop_senden "dre_koop_steuerung $ding 0" }
		log "DRE KOOP: Mitspieler haengt [get_objclass $ding] $ding an [get_objclass $haken] $haken (belegt jetzt [call_method $haken get_snapped_obj])"
		lappend rest [list $haken $ding $jetzt 1]   ;# Nachkontrolle
	}
	set ::dre_snap_warte $rest
}
# v12 (Review S3d K1): Gast gibt die Steuerung eines vom Host eingehaengten Gegenstands ab
proc dre_koop_steuerung {nr platz} {
	;# Review Endstand M1: nur abgeben, wenn er wirklich frei am Haken liegt (sonst entstuende im Rennen "Gast nimmt ihn gerade wieder"
	;# ein Gegenstand, den kein PC steuert). Lehnt der Gast ab, korrigiert sein Besitzwechsel die Steuerung beim Host von selbst.
	if {[net localid] == 0 || $platz != 0} { return }
	if {[catch {obj_valid $nr} ok] || !$ok || [get_owner $nr] != -1} { log "DRE KOOP: Steuerung $nr nicht abgegeben (Besitz [get_owner $nr])"; return }
	set k [get_objclass $nr]
	if {![string match {Bild[1-8]} $k] && $k != "Kristall" && $k != "Ring_Der_Magie"} { log "DRE KOOP: Steuerung $nr ($k) abgelehnt"; return }
	set zl [obj_query 0 -class Zwerg -owner [net localid] -cloaked 1]; if {$zl == 0} { set zl {} }
	foreach z $zl { if {![catch {inv_list $z} il] && [lsearch -exact $il $nr] >= 0} { log "DRE KOOP: Steuerung $nr nicht abgegeben (im Gepaeck)"; return } }
	catch { dre_steuerung $nr $platz }
}
# --- v14 (18.11., W658/W664 Test B): Material fuer den Gast ------------------------------------------------------------------
# Der Produktionsplaner eines PCs nimmt nur Gegenstaende, die DIESER PC steuert (Test B: vom Gast angelegter Pilzhut 101 sofort verarbeitet,
# die Host-Pilzhuete daneben 8 min unberuehrt). Ernten des Gasts erzeugt das Material aber beim Host (RPC "die") -> der Host steuert es.
# Abhilfe: Wer einen freien Gegenstand steuert, gibt ihn ab, wenn er hoechstens 14 Felder von einem Produktionsgebaeude der Gegenseite liegt
# und naeher an diesem als an einem eigenen (Host -> Gast in dre_koop_host_takt, Gast -> Host in dre_koop_takt, je alle 10 s Spielzeit).
# Story-Gegenstaende bleiben, wo sie sind. Der Empfaenger uebernimmt die Steuerung (dre_koop_material) und setzt einen fremden Besitz auf -1.
# Review 18.11. (Befund 2): nur Rohstoffe und Nahrung (Positivliste, classes/items/rohstoffe.tcl + Pilzhut/Pilzstamm) - Story- und Raetsel-
# Gegenstaende (Ringe, Laser-Teile, Schalter, Schatztonnen ...) behalten so sicher ihre Steuerung.
set ::dre_mat_klassen {Stein Kohle Eisenerz Golderz Kristallerz Eisen Gold Pilzhut Pilzstamm Grillpilz Grillhamster Bier Pilzschnaps Raupensuppe Pilzbrot Raupenschleimkuchen Gourmetsuppe Hamstershake}   ;# Plan 5 (19.11.): keine *brocken - Neuanlage setzt den Restinhalt auf 30 (calls/brocken.tcl:55-56) = Erz-Vermehrung; Abbau laeuft ohnehin per Fernaufruf
proc dre_mat_naechst {pos gl} {
	set best 1e9
	foreach g $gl { if {![catch {vector_dist $pos [get_pos $g]} d] && $d < $best} { set best $d } }
	return $best
}
proc dre_mat_abgeben {ich du} {
	if {[info exists ::dre_mat_zeit] && [gettime] - $::dre_mat_zeit < 10 && [gettime] >= $::dre_mat_zeit} { return }
	set ::dre_mat_zeit [gettime]
	set dg [obj_query 0 -type {production energy} -owner $du -limit 200]; if {$dg == 0} { return }
	set ig [obj_query 0 -type {production energy} -owner $ich -limit 200]; if {$ig == 0} { set ig {} }
	set n 0; set kl {}; set dre_gesehen {}; array set dre_erl {}
	foreach g $dg {
		set gp [get_pos $g]
		set il [obj_query $g -class $::dre_mat_klassen -range 14 -flagneg {contained locked} -limit 80]
		if {$il == 0} { continue }
		foreach i $il {
			if {[info exists dre_erl($i)]} { continue }   ;# v16k (R4/W754): liegt ein Gegenstand bei mehreren Gebaeuden, nur einmal (del wirkt erst nach dem Takt -> sonst Doppel)
			if {[catch {dre_steuerung $i} st] || $st != $ich} { continue }
			set k [get_objclass $i]
			set ow [get_owner $i]; if {$ow != -1 && $ow != $ich && $ow != $du} { continue }   ;# Gegenstaende der KI bleiben
			set ip [get_pos $i]
			if {[dre_mat_naechst $ip $ig] <= [vector_dist $ip $gp] + 2} { continue }
			if {[catch {get_lock $i} lk] == 0 && $lk != 0} { continue }
			;# v16i (Regressionstest R1 18.11.): Ernte-Ergebnisse bekommen wiederverwendete Nummern. Die Uebergabe ging 0,1 s nach dem
			;# Anlegen raus und traf beim Gast noch das alte Objekt -> danach steuerte wieder der Host. Erst uebergeben, wenn dasselbe
			;# Objekt (Nummer + Klasse) schon im vorigen Durchlauf (10 s) da war.
			lappend dre_gesehen "$i:$k"
			if {![info exists ::dre_mat_alt] || [lsearch -exact $::dre_mat_alt "$i:$k"] < 0} { continue }
			;# v16j (R2/W749): Der Planer des Empfaengers kennt nur Gegenstaende, die auf SEINEM PC angelegt wurden (oder aus dem Spielstand
			;# stammen) - Umsetzen der Steuerung reichte fuer uebers Netz angelegte nicht. Daher: hier loeschen, beim Empfaenger neu anlegen.
			set ip [get_pos $i]
			set dre_erl($i) 1
			if {[catch {del $i}]} { continue }
			dre_koop_senden "dre_koop_mat_neu $du $k [format %.3f [lindex $ip 0]] [format %.3f [lindex $ip 1]] [format %.3f [lindex $ip 2]]"
			incr n; if {[llength $kl] < 6} { lappend kl "$k $i" }
		}
	}
	set ::dre_mat_alt $dre_gesehen
	if {$n} { log "DRE KOOP: $n Gegenstaende an Platz $du abgegeben (Material bei dessen Gebaeuden): $kl" }
	return $n
}
proc dre_koop_material {nr platz {klasse ""} {versuch 0}} {
	if {[catch {obj_valid $nr} ok] || !$ok || ($klasse != "" && [catch {get_objclass $nr} kl] == 0 && $kl != $klasse)} {
		;# v16i: Objekt noch nicht (oder noch das alte unter dieser Nummer) da -> spaeter erneut (dre_koop_material_warte im Takt, bis 30 s)
		if {$klasse != "" && $versuch == 0} { lappend ::dre_mat_warte [list $nr $platz $klasse [clock seconds]] }
		return 0
	}
	if {$platz != [net localid] && [net localid] != 0} { return }   ;# Gast nimmt nur, was an ihn geht; Host nimmt Rueckgaben an
	catch { dre_steuerung $nr $platz }
	if {$platz == [net localid] && [get_owner $nr] != -1 && [get_owner $nr] != $platz} { catch { set_owner $nr -1 } }
	return 1
}
# v16j: Empfaenger legt den abgegebenen Gegenstand selbst an (nur Klassen der Positivliste, nur fuer den eigenen Platz)
proc dre_koop_mat_neu {platz klasse x y z} {
	if {[catch {net localid} ich] || $platz != $ich} { return }
	if {[lsearch -exact $::dre_mat_klassen $klasse] < 0} { return }
	foreach w [list $x $y $z] { if {![string is double -strict $w]} { return } }
	catch { sel /obj }
	if {[catch {new $klasse} o] || $o == "" || $o == 0} { log "DRE KOOP v16j: $klasse nicht angelegt ($o)"; return }
	catch { set_pos $o [list $x $y $z] }
	set ::dre_mat_neu_letzt [list $klasse $o $x $y]   ;# zum Pruefen
}
proc dre_koop_material_warte {} {
	if {![info exists ::dre_mat_warte] || ![llength $::dre_mat_warte]} { return }
	set rest {}
	foreach e $::dre_mat_warte {
		foreach {nr platz klasse t} $e break
		if {[catch {dre_koop_material $nr $platz $klasse 1} ok] == 0 && $ok == 1} { continue }
		if {[clock seconds] - $t < 30} { lappend rest $e }
	}
	set ::dre_mat_warte $rest
}
# --- v14 (18.11., W664): Zwerge, die ein PC nur uebers Netz angelegt hat, haben den Objekt-Teil von "init" nie ausgefuehrt (Host: 422 statt
# 495 Variablen, u. a. clan/clanname/own fehlen). Der Spielstand traegt das zum Gast zurueck -> clan_exp_factor (z_procs.tcl:45) bricht ab,
# prod_item_actions liefert nichts, Herstellen haengt. Hier die drei Werte so setzen, wie init sie setzt (z_methods.tcl:292-299).
proc dre_koop_zwerg_init {} {
	set n 0
	set zl [obj_query 0 -class Zwerg -cloaked 1 -limit 1000]; if {$zl == 0} { return 0 }
	foreach z $zl {
		if {[catch {obj_eval $z {if {![info exists clanname]} {set clan [get_objrace this]; set clanname [lindex {{} Voodoo_ Knocker_ Brain_ Vampir_} $clan]; if {![info exists own]} {set own [get_owner this]}; list 1} else {list 0}}} r] == 0 && $r == 1} { incr n }
	}
	if {$n} { log "DRE KOOP: $n Zwerg(e) ohne clanname ergaenzt (uebers Netz angelegt)" }
	set g [dre_koop_geschlecht_pruefen 1]
	return [expr {$n + $g}]
}
;# v16p (Befund 19.11.: Gast-Zwerge im Host-Spielstand mit gnome_gender "unset" -> keine Geburten): Geschlecht aus der Engine
;# (get_objgender - das weibliche Animations-Set wird uebertragen; geprueft am Nutzer-Spielstand: 525 female, 517 male ...).
;# Test R5 19.11.: direkt nach dem Laden wirkte es noch nicht -> zusaetzlich alle 20 s aus dem Koop-Takt (beide PCs).
proc dre_koop_geschlecht_pruefen {{sofort 0}} {
	if {!$sofort && [info exists ::dre_gp_zeit] && [clock seconds] - $::dre_gp_zeit < 20} { return 0 }
	set ::dre_gp_zeit [clock seconds]
	set g 0
	set bl [obj_query 0 -class {Zwerg Baby} -cloaked 1 -limit 1000]; if {$bl == 0} { set bl {} }
	foreach z $bl {
		if {[catch {obj_eval $z {set gnome_gender}} gg] || $gg != "unset"} { continue }
		if {[catch {get_objgender $z} eg] || ($eg != "male" && $eg != "female")} { continue }
		if {![catch {obj_eval $z [list set gnome_gender $eg]}]} { incr g }
	}
	if {$g} { log "DRE KOOP v16p: Geschlecht bei $g Zwerg(en)/Baby(s) aus der Engine ergaenzt (war unset)" }
	set ::dre_gp_n $g
	return $g
}
# --- v15 (Nutzer 17.11. E3): Drachenbaby des Gasts ------------------------------------------------------------------------
# Gast: legt sein Baby selbst an (Besitzer 5 -> sein PC rechnet es, es folgt und gehorcht nur ihm); dunkle Textur wie die Drachenmama.
proc dre_koop_drachenbaby {x y z} {
	if {[net localid] == 0} { return }
	set l [obj_query 0 -class Drachenbaby -owner [net localid] -cloaked 1 -limit 1]
	if {$l != 0 && $l != ""} { log "DRE KOOP v15: Drachenbaby schon da ($l)"; return }
	set o [new Drachenbaby]
	set_pos $o [list $x $y $z]
	set_owner $o [net localid]
	catch { set_texturevariation $o 1 }
	catch { change_particlesource $o 20 13 {0 0 0} {0 0 0} 156 16 0 0 0 1; set_particlesource $o 20 1 }
	catch { newsticker new [net localid] -text [dre_koop_tx "Dein Drachenbaby ist geschluepft!" "Your dragon baby has hatched!"] -color {120 220 120} -priority 1.0 -time 300 }
	log "DRE KOOP v15: eigenes Drachenbaby $o bei $x $y $z angelegt"
}
proc dre_koop_hinweis {args} {
	if {[net localid] == 0} { return }
	catch { newsticker new [net localid] -text [join $args] -color {120 220 120} -priority 1.0 -time 300 }
}
# v16x (Nutzer 20.11.: Muetzenfarbe im Koop, wie im Deathmatch): In der Kampagne setzt jeder Zwerg hatcolor 0 (z_methods.tcl:199-201),
# alle Muetzen sind gleich - spielen beide dasselbe Volk, sind die Zwerge nicht zu unterscheiden. Im Deathmatch: Spielerfarbe + 1
# (z_methods.tcl:302). Jetzt tragen die Zwerge von Host (0) und Gast (5) ihre Spielerfarbe, KI-Voelker bleiben wie im Original.
# Jeder PC faerbt alle 5 s die Muetzen dieser Zwerge (eigene und fremde - die Texturvariante geht nicht uebers Netz; Muetze = Objekt
# *uetze* mit get_linked_to = Zwerg, wie der Muetzen-Fix der Huelle) und setzt bei eigenen Zwergen hatcolor (fuer neue Muetzen,
# create_muetze z_work_common.tcl:777). Gesetzt wird nur bei Aenderung (Merker je Muetze).
proc dre_koop_muetzenfarbe {} {
	if {[info exists ::dre_kmf_zeit] && [clock seconds] - $::dre_kmf_zeit < 5 && [clock seconds] >= $::dre_kmf_zeit} { return 0 }
	set ::dre_kmf_zeit [clock seconds]
	if {[catch {net localid} ich]} { return 0 }
	set n 0
	foreach p {0 5} {
		if {[catch {expr {[get_player_color $p] + 1}} col]} { continue }
		set zl [obj_query 0 -class {Zwerg Baby} -owner $p -limit 100]; if {$zl == 0} { continue }
		foreach z $zl {
			if {$p == $ich} { catch { obj_eval $z "global hatcolor; if {!\[info exists hatcolor\] || \$hatcolor != $col} { set hatcolor $col }" } }
			if {[catch {get_pos $z} zp]} { continue }
			set ol [obj_query 0 -pos $zp -range 3 -limit 40]; if {$ol == 0} { continue }
			foreach m $ol {
				if {![string match *uetze* [get_objclass $m]] || [catch {get_linked_to $m} l] || $l != $z} { continue }
				if {[info exists ::dre_kmf($m)] && $::dre_kmf($m) == "[get_objclass $m] $col"} { continue }
				if {![catch {set_textureanimation $m 0 $col 0 0}]} { set ::dre_kmf($m) "[get_objclass $m] $col"; incr n }
			}
		}
	}
	if {$n} { log "DRE KOOP v16x: $n Muetze(n) in Spielerfarbe" }
	return $n
}
# v16y (Nutzer 20.11.: jeder Spieler waehlt sein Volk in der Koop-Lobby, KI-Voelker bleiben wie im Original): Die Kampagne setzt die
# Voelker 0-4 fest (CampaignInit.tcl:15-19), der Gast bekam fest Wiggle (set_ownerrace 5 0). Jetzt nimmt der Host das Lobby-Volk von
# Platz 0 und 5 (Huelle ab nacht80e: dre_lobby_volk; 0 Wiggle, 1 Voodoo, 2 Knocker, 3 Brain, 4 Vampyr) und schickt es dem Gast
# ("dre_koop_volk v0 v5", wiederholt alle 60 s). Ohne Lobby-Angabe bleibt das bisherige Volk.
# Das Aussehen haengt am Volk (Kleidungs-/Haarvariante, Voodoo-Haare, Brain-Brille: z_methods.tcl:296-352, beim init festgelegt). Jeder PC
# zieht seine EIGENEN Zwerge um, deren Volk nicht mehr passt (gleiche Auswahl wie init), und meldet das Aussehen seiner Zwerge an die
# Gegenseite ("dre_koop_aussehen"), denn Texturvarianten gehen nicht uebers Netz (decomp/out/plan5_obj_init.md).
proc dre_koop_volk_wert {p} {
	if {![llength [info commands dre_lobby_volk]] || [catch {expr {int([dre_lobby_volk $p])}} v] || $v < 0 || $v > 4} { return -1 }
	return $v
}
# v16z (V22-Test 14:15, W901): Beim Weiterspielen ueberschreibt der Beitritt des Gasts die vorbelegte Lobby-Wahl mit Wiggle. Darum merkt sich der
# Host die Voelker im Spielstand (Variable dre_koop_voelker des StoryMgr, wird mitgespeichert). Die Lobby zaehlt nur bei ausdruecklicher Wahl
# eines anderen Volks als Wiggle (0); sonst gilt das gemerkte Volk (neue Kampagne: Wiggle).
proc dre_koop_volk_gemerkt {} {
	set sm [lindex [obj_query 0 -class StoryMgr -limit 1] 0]
	if {$sm == 0 || $sm == "" || [catch {obj_eval $sm {global dre_koop_voelker; if {[info exists dre_koop_voelker]} { set dre_koop_voelker } else { list }}} r]} { return {} }
	if {[llength $r] != 2} { return {} }
	return $r
}
proc dre_koop_volk_merken {v0 v5} {
	set sm [lindex [obj_query 0 -class StoryMgr -limit 1] 0]
	if {$sm != 0 && $sm != ""} { catch { obj_eval $sm "global dre_koop_voelker; set dre_koop_voelker [list $v0 $v5]" } }
}
proc dre_koop_volk_host {} {
	if {[net localid] != 0} { return }
	set g [dre_koop_volk_gemerkt]
	set v0 [dre_koop_volk_wert 0]; set v5 [dre_koop_volk_wert 5]
	if {$v0 <= 0} { if {[llength $g] == 2} { set v0 [lindex $g 0] } elseif {$v0 < 0} { set v0 [get_ownerrace 0] } }
	if {$v5 <= 0} { if {[llength $g] == 2} { set v5 [lindex $g 1] } elseif {[info exists ::dre_koop_volk_soll]} { set v5 [lindex $::dre_koop_volk_soll 1] } else { set v5 0 } }
	dre_koop_volk $v0 $v5
	dre_koop_volk_merken $v0 $v5
	dre_koop_senden "dre_koop_volk $v0 $v5"
	set ::dre_kvo_zeit [clock seconds]
}
proc dre_koop_volk {v0 v5} {
	set alt [list [get_ownerrace 0] [get_ownerrace 5]]
	foreach {p v} [list 0 $v0 5 $v5] { if {[string is integer -strict $v] && $v >= 0 && $v <= 4} { catch { set_ownerrace $p $v } } }
	set ::dre_koop_volk_soll [list $v0 $v5]
	if {$alt != [list $v0 $v5]} { log "DRE KOOP v16y: Volk Host $v0, Gast $v5 (vorher $alt)" }
	catch { dre_koop_volk_umziehen }
}
set ::dre_volk_rumpf {
	global gnome_gender clan clanname myhairs myglasses clothing haircolor b_brille hairlist is_counterwiggle
	set dre_neu [get_objrace this]
	if {([info exists is_counterwiggle] && $is_counterwiggle) || ([info exists clan] && $clan == $dre_neu) || ![info exists gnome_gender]} { set dre_r 0 } else {
		if {[info exists myhairs] && $myhairs != 0 && [obj_valid $myhairs]} { catch {link_obj $myhairs}; catch {del $myhairs} }
		if {[info exists myglasses] && $myglasses != 0 && [obj_valid $myglasses]} { catch {link_obj $myglasses}; catch {del $myglasses} }
		set myhairs 0; set myglasses 0; set b_brille 0
		set clan $dre_neu
		set clanname [lindex {"" Voodoo_ Knocker_ Brain_ Vampir_} $clan]
		switch ${gnome_gender}$clan {
			male0 { set dre_tl {00 11 22 33 44}; set hairlist {0 0 0 1 1 2 3 4 4} }
			male1 { set dre_tl {55 66}; sel /obj; set myhairs [new Dummy_Voodoo_haare_a]; link_obj $myhairs this 4; set hairlist {0 0 0 1 1 2 2} }
			male2 { set dre_tl {77 88}; set hairlist {0 0 1 1 1 3 4 4} }
			male3 { set dre_tl {99 9A}; sel /obj; set myglasses [new Dummy_Brain_Brille]; link_obj $myglasses this 4; set hairlist {0 0 1 1 2} }
			male4 { set dre_tl {AB}; set hairlist {0 0 0 2} }
			female0 { set dre_tl {00 01 02 03 04 10 11 12 13 14 20 21 22 23 24 30 31 32 33 34 40 41 42 43 44}; set hairlist {0 2 3 4} }
			female1 { set dre_tl {55 66}; set hairlist {7 8 9 10 11 12}; sel /obj; set myhairs [new Dummy_Voodoo_haare_b]; link_obj $myhairs this 4 }
			female2 { set dre_tl {77 87}; set hairlist {0 2 3 4} }
			female3 { set dre_tl {98}; set hairlist {1 1 1 1 13} }
			female4 { set dre_tl {A9}; set hairlist {1 1 1 13} }
			default { set dre_tl {00}; set hairlist {0} }
		}
		set clothing [lindex $dre_tl [irandom [llength $dre_tl]]]
		set_textureanimation this 0 [scan [string index $clothing 0] %x]
		set_textureanimation this 1 [scan [string index $clothing 1] %x]
		set haircolor [lindex $hairlist [irandom [llength $hairlist]]]
		set_textureanimation this 2 $haircolor
		if {$myhairs} { set_textureanimation $myhairs 0 $haircolor }
		set dre_r 1
	}
	catch { unset dre_tl dre_neu }
	lindex [list $dre_r [unset dre_r]] 0
}
proc dre_koop_volk_umziehen {} {
	if {[catch {net localid} ich]} { return 0 }
	set zl [obj_query 0 -class Zwerg -owner $ich -limit 100]; if {$zl == 0} { return 0 }
	set n 0
	foreach z $zl { if {![catch {obj_eval $z $::dre_volk_rumpf} r] && $r == 1} { incr n; catch { unset ::dre_kam($z) } } }
	if {$n} { log "DRE KOOP v16y: $n Zwerg(e) ins neue Volk umgezogen" }
	return $n
}
# Aussehen der eigenen Zwerge an die Gegenseite (alle 10 s, nur Aenderungen; nach jedem Laden alles neu)
proc dre_koop_aussehen_melden {} {
	if {[info exists ::dre_kam_zeit] && [clock seconds] - $::dre_kam_zeit < 10 && [clock seconds] >= $::dre_kam_zeit} { return 0 }
	set ::dre_kam_zeit [clock seconds]
	if {[catch {net localid} ich]} { return 0 }
	set zl [obj_query 0 -class Zwerg -owner $ich -limit 100]; if {$zl == 0} { return 0 }
	set l {}
	foreach z $zl {
		if {[catch {obj_eval $z {global clothing haircolor; list $clothing $haircolor}} a] || [llength $a] != 2} { continue }
		if {[info exists ::dre_kam($z)] && $::dre_kam($z) == $a} { continue }
		set ::dre_kam($z) $a; lappend l $z [lindex $a 0] [lindex $a 1]
	}
	;# Koop-Zeilen werden beim Empfang auf 400 Zeichen gekuerzt (Huelle g_rund) -> hoechstens 12 Zwerge je Zeile
	;# v16z: ohne geschweifte Klammern - die Huelle laesst in Koop-Zeilen nur Buchstaben, Ziffern, _ . - und Leerzeichen durch (koop_zeile_ok)
	for {set dre_i 0} {$dre_i < [llength $l]} {incr dre_i 36} { dre_koop_senden "dre_koop_aussehen [join [lrange $l $dre_i [expr {$dre_i + 35}]]]" }
	return [expr {[llength $l] / 3}]
}
proc dre_koop_aussehen {args} {
	set l $args; if {[llength $l] == 1} { set l [lindex $l 0] }   ;# v16z: flache Liste (v16y schickte {..})
	if {[catch {net localid} ich]} { return }
	foreach {z c h} $l {
		if {![string is integer -strict $z] || ![obj_valid $z] || [get_owner $z] == $ich || [string length $c] != 2 || ![string is integer -strict $h]} { continue }
		catch { set_textureanimation $z 0 [scan [string index $c 0] %x] }
		catch { set_textureanimation $z 1 [scan [string index $c 1] %x] }
		catch { set_textureanimation $z 2 $h }
		set ol [obj_query 0 -pos [get_pos $z] -range 3 -limit 40]; if {$ol == 0} { continue }
		foreach m $ol { if {[string match *haare* [get_objclass $m]] && ![catch {get_linked_to $m} lk] && $lk == $z} { catch { set_textureanimation $m 0 $h } } }
	}
}
# v16zj (Nutzer 23.11.: Parteien-Werte greifen in der Kampagne nicht): Der Modmanager-Bereich "Kampagne" schreibt beim Host die Zeilen k0 (Host)
# und k5 (Gast) in diggles_re_parteien.txt. Die Zwerge des Hosts lesen sie dort (mp_parteien v41), der Gast bekommt die wirksamen Werte alle 30 s
# als "dre_koop_kparteien <platz> <schluessel> <wert> ..." und schreibt sie in diggles_re_kparteien_gast.txt (dort lesen seine Zwerge).
set ::dre_kp_schluessel {lebensdauer geburten hoechstzahl mindest_laune mindest_wach mindest_nahrung gehirn_max ki_training baby_klau} ;# v16zm: baby_klau (Geklaute Babys, mp_parteien v44)
proc dre_koop_kparteien_senden {} {
	if {[info exists ::dre_kps_zeit] && [clock seconds] - $::dre_kps_zeit < 30 && [clock seconds] >= $::dre_kps_zeit} { return }
	set ::dre_kps_zeit [clock seconds]
	set t ""; if {[catch { set f [open diggles_re_parteien.txt r]; set t [read $f]; close $f }]} { set t "" }
	foreach p {0 5} {
		set e {}
		foreach z [split $t "\n"] { if {[llength $z] == 2 && [lindex $z 0] == "k$p"} { set e [lindex $z 1] } }
		set l "dre_koop_kparteien $p"
		foreach k $::dre_kp_schluessel {
			set i [lsearch -exact $e $k]; set v original
			if {$i >= 0 && $i % 2 == 0} { set v [lindex $e [expr {$i + 1}]] }
			if {![regexp {^[A-Za-z0-9_.]+$} $v]} { set v original }
			append l " $k $v"
		}
		dre_koop_senden $l
	}
}
proc dre_koop_kparteien {platz args} {
	if {[net localid] == 0 || ![string is integer -strict $platz]} { return }
	if {![info exists ::dre_kp_gast($platz)] || $::dre_kp_gast($platz) != $args} {
		;# v16zk (Review W2): Merker erst nach erfolgreichem Schreiben (sonst nie wiederholt); erst in eine Hilfsdatei, dann umbenennen (nie halb geschrieben)
		set alt_w {}; if {[info exists ::dre_kp_gast($platz)]} { set alt_w $::dre_kp_gast($platz) }
		set ::dre_kp_gast($platz) $args
		set z ""; foreach p [lsort [array names ::dre_kp_gast]] { append z "k$p [list $::dre_kp_gast($p)]\n" }
		if {[catch { set f [open diggles_re_kparteien_gast.neu w]; puts -nonewline $f $z; close $f; file rename -force diggles_re_kparteien_gast.neu diggles_re_kparteien_gast.txt } e]} {
			if {$alt_w == {}} { unset ::dre_kp_gast($platz) } else { set ::dre_kp_gast($platz) $alt_w }
			log "DRE KOOP v16zk: Kampagnen-Werte nicht geschrieben ($e) - naechster Versuch mit der naechsten Zeile"; return
		}
		log "DRE KOOP v16zk: Kampagnen-Werte vom Host fuer Platz $platz: $args"
	}
}
proc dre_koop_host_takt {} {
	if {[net localid] != 0 || ![dre_koop_an]} { return }
	if {[catch {is_storymgr} sm] || !$sm} { return }
	catch { dre_koop_snap_pruefen }   ;# v12: wartende Einhaenge-Bitten des Mitspielers
	catch { dre_koop_kt_weiter }   ;# v16zg (K24): Clan-Warnungen/Kriegserklaerungen an den Gast
	catch { dre_koop_gb_himmel_spaet }   ;# v16zi
	catch { dre_koop_prod_halten }   ;# v16zh (K23): Auftraege/Tuer-Einstellung der Gast-Gebaeude in der Host-Kopie halten
	if {![file exists data/scripts/misc/dre_mp_material.tcl]} { catch { dre_mat_abgeben 0 5 } }   ;# v14: Material bei Gast-Gebaeuden an den Gast (v16n: mp_material ersetzt das)
	catch { dre_koop_material_warte }  ;# v16i: Rueckgaben des Gasts, die zu frueh kamen
	catch { if {![info exists ::dre_kvo_zeit] || [clock seconds] - $::dre_kvo_zeit >= 60} { dre_koop_volk_host } }   ;# v16y
	catch { dre_koop_muetzenfarbe }   ;# v16x
	catch { dre_koop_aussehen_melden }   ;# v16y
	catch { dre_koop_geschlecht_pruefen }   ;# v16p
	catch { dre_koop_heilen }   ;# v16zn (K43/K42): hoechstens alle 60 s
	catch { dre_koop_kparteien_senden }   ;# v16zj (Nutzer 23.11.): Kampagnen-Werte je Spieler an den Gast (mp_parteien v41)
	if {![info exists ::dre_zi_zeit] || [gettime] - $::dre_zi_zeit > 30 || [gettime] < $::dre_zi_zeit} { set ::dre_zi_zeit [gettime]; catch { dre_koop_zwerg_init } }
	;# v12 (Test B 15.11. 16:04, echter Weltwechsel): Der StoryMgr verschob die Karte (map move), seine Zeile "dre_koop_gleichstand" kam aber
	;# nicht bei der Huelle an - ohne Gleichstand bleiben Karte und Gast-Zwerge beim Mitspieler in der alten Lage. Rueckfall: aendert sich der
	;# Kartenversatz, fordert der Host den Gleichstand selbst an (die Huelle nimmt ihn nur einmal; nach dem Laden beginnt der Merker neu).
	set dre_o {0 0}; catch { set dre_o [map getoffset] }
	if {![info exists ::dre_koop_ofs]} { set ::dre_koop_ofs $dre_o } elseif {$dre_o != $::dre_koop_ofs} {
		log "DRE KOOP: Kartenversatz $::dre_koop_ofs -> $dre_o (Weltwechsel) - Gleichstand angefordert"
		set ::dre_koop_ofs $dre_o
		dre_koop_senden "dre_koop_gleichstand"
	}
	set z [dre_koop_dipl_von_0]
	if {![info exists ::dre_dipl_alt] || $::dre_dipl_alt != $z || [gettime] - $::dre_dipl_zeit > 30} {
		if {[info exists ::dre_dipl_alt] && $::dre_dipl_alt != $z} { log "DRE KOOP: Diplomatie geaendert ->$z" }
		set ::dre_dipl_alt $z; set ::dre_dipl_zeit [gettime]
		dre_koop_senden "dre_koop_dipl$z"
	}
}
# Gast: Diplomatie des Hosts uebernehmen (0<->N und 5<->N)
proc dre_koop_dipl {args} {
	if {[net localid] == 0} { return }
	foreach {n a b} $args {
		foreach {x y w} [list 0 $n $a $n 0 $b 5 $n $a $n 5 $b] {
			catch { if {[get_diplomacy $x $y] != $w} { set_diplomacy $x $y $w; log "DRE KOOP: Diplomatie $x->$y = $w (vom Host)" } }
		}
	}
}
# Gast: Zwischensequenz beim Host beginnt (1) / endet (0)
# v16g (Review 18.11.): Zuschauen beenden - von "dre_koop_seq 0", vom Rueckfall im Gast-Takt und von der Huelle (10 s ohne Host-Kamera,
# auch ohne Netz). Setzt Kinomodus, erzwungene Untertitel, eine gespiegelte Abblende und eine gespiegelte Musik-Lautstaerke zurueck.
# v16l (N5a, Nutzertest 18.11.: Elfe beim Gast unsichtbar): Die Elfe ist kein Spielobjekt, sondern ein Engine-Wesen (Befehl elf,
# 0x649640). Der Host-Sequenzer schickt jeden elf-Aufruf als "dre_koop_elf <befehl> <werte>" (sequencer.tcl dre_elf, Vektoren x_y_z).
# Beim Zuschauen spielt der Gast ihn nach (Test 18.11. 18:55: "elf set_pos" + "elf standard" im Spiel-Interpreter zeigen die Elfe).
proc dre_koop_elf {cmd args} {
	if {[net localid] == 0 || ![info exists ::dre_zuschauer]} { return }
	if {[lsearch -exact {set_pos move movescreen crash path action sleep standard hide idle lookat stop texvar unfollowview} $cmd] < 0} { return }
	set a {}
	foreach w $args {
		if {![regexp {^[A-Za-z0-9_.-]+$} $w]} { return }
		if {[regexp {^-?[0-9.]+(e-?[0-9]+)?(_-?[0-9.]+(e-?[0-9]+)?)+$} $w]} { lappend a [split $w _] } else { lappend a $w }
	}
	if {$cmd == "hide"} { set ::dre_elf_sichtbar 0 } elseif {[lsearch -exact {set_pos move movescreen crash path standard idle action} $cmd] >= 0} { set ::dre_elf_sichtbar 1 }
	set ::dre_elf_letzte [list $cmd $a [catch {eval [list elf $cmd] $a} r] $r]
}
proc dre_koop_zuschauen_ende {{grund ""}} {
	catch { dre_untertitel_zwingen 0 }
	if {![info exists ::dre_zuschauer]} { return }
	unset ::dre_zuschauer
	catch { set_sequence 0 }
	if {[info exists ::dre_seq_schwarz] && $::dre_seq_schwarz} { catch { start_fade 1 1 } }   ;# Weltwechsel blenden danach per dre_koop_blende wieder ab
	set ::dre_seq_schwarz 0
	if {[info exists ::dre_musik_vf] && $::dre_musik_vf != 100} { catch { adaptive_sound volfact 100 } }
	catch { unset ::dre_musik_vf }
	if {[info exists ::dre_elf_sichtbar] && $::dre_elf_sichtbar} { catch { elf hide } }   ;# v16l: gespiegelte Elfe nie stehen lassen
	set ::dre_elf_sichtbar 0
	;# v16h: Kamera wieder dorthin, wo der Mitspieler vor der Sequenz war (der Host setzt seine ebenfalls zurueck, sequencer.tcl viewpos)
	;# v16o (R4 18.11.: Weltwechsel mit Zuschauen): Lag ein gemeinsames Laden (Gleichstand nach der Kartenverschiebung) zwischen Merken
	;# und Ende, ist die gemerkte Stelle veraltet (lag danach im Unerforschten, 241.6/250.5) -> Kamera auf die eigenen Zwerge.
	set dre_lz [expr {[info exists ::dre_koop_ladezahl] ? $::dre_koop_ladezahl : 0}]
	if {[info exists ::dre_zu_ladung] && $::dre_zu_ladung != $dre_lz} { catch { dre_koop_kamera } } elseif {[info exists ::dre_zu_view] && [llength $::dre_zu_view] >= 3} { catch { eval set_view $::dre_zu_view } }
	catch { unset ::dre_zu_ladung }
	catch { unset ::dre_zu_view }
	if {$grund != ""} { log "DRE KOOP v16g: Zuschauen beendet ($grund)" }
}
proc dre_koop_seq {an args} {
	if {[net localid] == 0} { return }
	if {$an} {
		set ::dre_seq_laeuft [gettime]
		if {![file exists diggles_re_ohne_seqkamera]} {
			if {![info exists ::dre_zuschauer]} { set ::dre_zu_view {}; catch { set ::dre_zu_view [get_view] }; set ::dre_zu_ladung [expr {[info exists ::dre_koop_ladezahl] ? $::dre_koop_ladezahl : 0}] }   ;# v16h: eigene Kamera merken
			set ::dre_zuschauer [gettime]; catch { set_sequence 1 }; catch { dre_untertitel_zwingen 1 }
		}   ;# v16: Kinobalken, Kamera folgt dem Host; v16c: Untertitel an (Ticker ist im Kinomodus ausgeblendet)
		catch { set id [newsticker new [net localid] -text [dre_koop_tx "Zwischensequenz beim Host" "Cutscene running at the host"] -color {200 200 255} -priority 1.0 -time 10]; newsticker change $id -click "newsticker delete $id" }
	} else {
		catch { unset ::dre_seq_laeuft }
		dre_koop_zuschauen_ende   ;# v16g: Untertitel-Option, Abblende, Musik-Lautstaerke zurueck
		catch { set_sequence 0 }   ;# Test S3-1 (W583/W585): Kinoformat beim Gast blieb haengen - der Gast spielt nie selbst Story-Sequenzen
	}
}
# Gast: Untertitel einer Host-Sequenz aus der eigenen Sprachdatei (wie sequencer.tcl parse_text; Platzhalter bleiben weg)
# v16: Text einer Sequenz-Textdatei holen (gleiche Logik wie dre_koop_seqtext), ohne Ausgabe
proc dre_koop_text_holen {datei key} {
	set t ""; set inhalt ""
	set loc en; catch { set loc [locale] }
	foreach d [list data/scripts/text/sequences/${datei}_$loc.txt data/scripts/text/sequences/${datei}_en.txt] {
		if {[catch {set inhalt [load_file $d 0]}] || $inhalt == ""} { catch { set f [open $d r]; set inhalt [read $f]; close $f } }
		if {$inhalt != ""} { break }
	}
	foreach z [split $inhalt "\n"] {
		if {[regexp {^([A-Za-z0-9]+)[ \t]+(.*)$} [string trim $z] -> k rest] && $k == $key} { set t [string trim $rest]; break }
	}
	if {$t == ""} { return "" }
	if {[string first "Ã" $t] >= 0} { catch { set t [encoding convertfrom utf-8 $t] } }
	if {[string first "_" $t] >= 0} { set t [lindex [split $t "_"] 0] }
	regsub -all {\$[A-Za-z0-9_:]+} $t "" t
	regsub -all {\[[^]]*\]} $t "" t
	set t [string trim [string map {| " " "  " " "} $t]]
	catch { set t [encoding convertfrom identity $t] }
	return $t
}
# v16 (Nutzer 18.11.: Sequenzen auch beim Gast): Sprechtext eines Darstellers wie beim Host - Untertitel unten und Sprechblase
# Spiel-Option Untertitel (Registry Misc\ShowSubText): aus -> set_speechout zeigt nichts (Test S2 18.11.)
proc dre_koop_untertitel {} { set u 0; catch { set u [dre_untertitel] }; if {$u == ""} { set u 0 }; return [expr {$u != 0}] }   ;# Huelle ab nacht79h
proc dre_koop_sprech {akteur zeit datei key} {
	if {[net localid] == 0 || ![info exists ::dre_zuschauer]} { return }   ;# ohne Zuschauen kommt der Text als Ticker (dre_koop_seqtext)
	set t [dre_koop_text_holen $datei $key]
	if {$t == ""} { log "DRE KOOP v16: Sprechtext $datei $key nicht gefunden"; return }
	if {$zeit < 3.0} { set zeit 3.0 }   ;# ohne Sprachausgabe beim Gast: mindestens 3 s lesbar
	if {[dre_koop_untertitel]} { catch { set_speechout $zeit [list {255 255 255} $t {255 255 255} "" {255 255 255} "" {255 255 255} ""] } }
	if {![catch {obj_valid $akteur} ok] && $ok} { catch { speechicon $akteur add $t $zeit 1 0 } }
}
# v16: Host-Kamera waehrend einer Sequenz (Huelle ruft dre_koop_kamera_senden ~5x/s auf, solange "dre_koop_seq 1" gilt)
proc dre_koop_kamera_senden {} {
	if {[net localid] != 0} { return }
	set v {}; catch { set v [get_view] }
	if {[llength $v] < 5} { return }
	set z "dre_koop_kamera_folgen"; foreach w [lrange $v 0 4] { append z " " [format %.3f $w] }   ;# v16g: eigener Name (dre_koop_kamera {} = v11b nach dem Laden)
	if {[info exists ::dre_kam_alt] && $::dre_kam_alt == $z && [clock seconds] - $::dre_kam_zeit < 2} { return }   ;# unveraendert: hoechstens alle 2 s
	set ::dre_kam_alt $z; set ::dre_kam_zeit [clock seconds]
	dre_koop_senden $z
}
proc dre_koop_kamera_folgen {x y z a b} {
	if {[net localid] == 0} { return }
	;# v16zb (Testkampagne 22.11., K1b): Kam die Host-Kamera > 8 s nicht an (Gast hing kurz, Zeilen kamen danach gebuendelt), beendete der Takt
	;# das Zuschauen, und spaetere Kamera-Zeilen wurden verworfen (Untertitel aus, Kamera stand). Jetzt: laeuft die Sequenz noch, wieder zuschauen.
	if {![info exists ::dre_zuschauer]} {
		if {![info exists ::dre_seq_laeuft] || [file exists diggles_re_ohne_seqkamera]} { return }
		set ::dre_zu_view {}; catch { set ::dre_zu_view [get_view] }; set ::dre_zu_ladung [expr {[info exists ::dre_koop_ladezahl] ? $::dre_koop_ladezahl : 0}]
		catch { set_sequence 1 }; log "DRE KOOP v16zb: Zuschauen nach Kamera-Pause wieder aufgenommen"
	}
	set ::dre_zuschauer [gettime]
	catch { dre_untertitel_zwingen 1 }   ;# v16c: auffrischen (die Huelle stellt nach 10 s ohne Auffrischen selbst zurueck)
	catch { set_view $x $y $z $a $b }
}
# v16d (Sequenzen beim Gast): Sprachausgabe. Der Host meldet "open <name>" (sq_audio open) und "mark <marke> <weiblich>" (seq_audiostream play).
# Die Zeiten stehen in der Soundmarker-Datei der eigenen Sprache (Host en, Gast z. B. de) -> nach dem Markennamen in der eigenen Datei suchen,
# gleiche Auswahl wie sequencer.tcl get_audio_marker (weiblich: fs/fe, wenn vorhanden; maennlich: ms/me, sonst fs/fe).
proc dre_koop_audio {cmd args} {
	if {[net localid] == 0 || ![info exists ::dre_zuschauer] || [file exists diggles_re_ohne_seqton]} { return }
	switch -- $cmd {
		open {
			set name [lindex $args 0]; set ::dre_audio_marken {}; set inhalt ""
			set loc en; catch { set loc [locale] }
			foreach d [list data/scripts/sequences/soundmarker/${name}_$loc.txt data/scripts/sequences/soundmarker/${name}_en.txt] {
				if {[catch {set inhalt [load_file $d 0]}] || $inhalt == ""} { catch { set f [open $d r]; set inhalt [read $f]; close $f } }
				if {$inhalt != ""} { break }
			}
			set datei ""; set m 0
			foreach z [split $inhalt "\n"] {
				if {[catch {
					set z [string trim $z]
					if {$m && $z != ""} { lappend ::dre_audio_marken [lrange $z 0 4] }
					if {[lindex $z 0] == "soundfile"} { set datei [lindex $z 1] }
					if {[lindex $z 0] == "marker"} { set m 1 }
				}]} { continue }
			}
			if {$datei == ""} { log "DRE KOOP v16d: keine Soundmarker fuer $name"; return }
			set ::dre_audio_offen [list $name $datei [llength $::dre_audio_marken] [catch {seq_audiostream open $datei} r] $r]   ;# zum Pruefen
		}
		mark {
			if {![info exists ::dre_audio_marken]} { return }
			set name [lindex $args 0]; set w [lindex $args 1]
			foreach e $::dre_audio_marken {
				if {[lindex $e 0] != $name} { continue }
				set ms [lindex $e 1]; set me [lindex $e 2]; set fs [lindex $e 3]; set fe [lindex $e 4]
				if {$fs == ""} { set fs 0 }; if {$fe == ""} { set fe 0 }
				set a $ms; set b $me
				catch { if {$w} { if {$fs + $fe > 0} { set a $fs; set b $fe } } elseif {!($ms + $me > 0)} { set a $fs; set b $fe } }
				set ::dre_audio_letzte [list $name $a $b [catch {seq_audiostream play $a $b} r] $r]   ;# zum Pruefen: Marke, Zeiten, Fehler, Rueckgabe
				return
			}
		}
	}
}
# v16e: Musikwechsel einer Host-Sequenz (nur waehrend des Zuschauens; nur die unten erlaubten Unterbefehle, Zahlen/Namen ohne Klammern)
proc dre_koop_musik {cmd args} {
	if {[net localid] == 0 || ![info exists ::dre_zuschauer] || [file exists diggles_re_ohne_seqton]} { return }
	if {[lsearch -exact {changetheme changethemenow volfact primary changemode stop} $cmd] < 0} { return }
	foreach a $args { if {![regexp {^[A-Za-z0-9_.-]+$} $a]} { return } }
	if {$cmd == "volfact"} { set ::dre_musik_vf [lindex $args 0] }   ;# v16g: am Ende zuruecksetzen
	set ::dre_musik_letzte [list $cmd $args [catch {eval [list adaptive_sound $cmd] $args} r] $r]
}
# v16e: Blenden, Geraeusche und Bildwackeln einer Host-Sequenz (nur waehrend des Zuschauens). Zahlen/Namen ohne Klammern.
proc dre_koop_effekt {cmd args} {
	if {[net localid] == 0 || ![info exists ::dre_zuschauer]} { return }
	foreach a $args { if {![regexp {^[A-Za-z0-9_.-]+$} $a]} { return } }
	;# start_fade: Richtung 0 = abblenden (wie dre_koop_blende 1 0). Kein Kommentar IM switch-Koerper - dort ist ";#" kein Kommentar (W715)!
	switch -- $cmd {
		start_fade { if {[llength $args] == 2} { catch { start_fade [lindex $args 0] [lindex $args 1] }; set ::dre_seq_schwarz [expr {[lindex $args 1] == 0}] } }
		cancel_fade { catch { cancel_fade }; set ::dre_seq_schwarz 0 }
		sound { if {![file exists diggles_re_ohne_seqton] && [lindex $args 0] == "play"} { catch { eval [list sound] $args } } }
		sq_screenvibe {
			switch -- [lindex $args 0] {
				steps   { catch { screenvibe 0 0.1 0.2 0 0 0.1 100 } }
				equake7 { catch { screenvibe 2 3 2 0.1 103 0.1 200 } }
				equake4 { catch { screenvibe 1 2 1 0.1 103 0.1 200 } }
				ring    { catch { screenvibe 0 2 0 0.1 96 0 0 } }
				kawumm  { catch { screenvibe 0 0.15 0.1 0.16 100 0.21 114 } }
			}
		}
	}
}
proc dre_koop_seqtext {datei key} {
	if {[net localid] == 0} { return }
	set dre_zu [expr {[info exists ::dre_zuschauer] && [dre_koop_untertitel]}]   ;# v16e: beim Zuschauen als Untertitel (auch Elfen-Texte do_elf), sonst Ticker
	if {[info exists ::dre_seqtext_alt] && $::dre_seqtext_alt == "$datei$key" && [gettime] - $::dre_seqtext_zeit < 5} { return }   ;# parse_text laeuft teils zweimal
	set ::dre_seqtext_alt "$datei$key"; set ::dre_seqtext_zeit [gettime]
	set t ""
	set inhalt ""
	set loc en; catch { set loc [locale] }
	foreach d [list data/scripts/text/sequences/${datei}_$loc.txt data/scripts/text/sequences/${datei}_en.txt] {
		if {[catch {set inhalt [load_file $d 0]}] || $inhalt == ""} { catch { set f [open $d r]; set inhalt [read $f]; close $f } }
		if {$inhalt != ""} { break }
	}
	foreach z [split $inhalt "\n"] {
		if {[regexp {^([A-Za-z0-9]+)[ \t]+(.*)$} [string trim $z] -> k rest] && $k == $key} { set t [string trim $rest]; break }
	}
	if {$t == ""} { log "DRE KOOP: Untertitel $datei $key nicht gefunden (locale $loc)"; return }
	;# Untertitel-Umlaute (W617): Die deutschen Textdateien sind cp1252 (Windows-Befund, od -c), load_file liefert die Bytes als
	;# Zeichen U+00xx, der Ticker gibt sie als UTF-8 aus ("f\u00c3\u00bcr"). Tcl kennt hier kein cp1252 (encoding names = utf-8 identity unicode).
	;# Loesung: ganz am Ende "encoding convertfrom identity" (rohe Bytes an den Ticker, von Windows getestet: C).
	;# Falls eine Datei doch UTF-8 ist (\u00c3 im Text), vorher ueber utf-8 zurueck in Zeichen.
	if {[string first "\u00c3" $t] >= 0} { catch { set t [encoding convertfrom utf-8 $t] } }
	if {[string first "_" $t] >= 0} { set t [lindex [split $t "_"] 0] }
	regsub -all {\$[A-Za-z0-9_:]+} $t "" t
	regsub -all {\[[^]]*\]} $t "" t
	set t [string trim [string map {| " " "  " " "} $t]]
	if {$t == ""} { return }
	catch { set t [encoding convertfrom identity $t] }   ;# erst hier: regsub/string map wuerden die rohen Bytes wieder umwandeln
	if {$dre_zu} {   ;# geschaetzte Dauer; bei do_text setzt dre_koop_sprech gleich danach die genaue
		set z [expr {[string length $t] * 0.08}]; if {$z < 3.0} { set z 3.0 }
		catch { set_speechout $z [list {255 255 255} $t {255 255 255} "" {255 255 255} "" {255 255 255} ""] }
		return
	}
	catch { set id [newsticker new [net localid] -text $t -color {255 230 160} -priority 1.0 -time 12]; newsticker change $id -click "newsticker delete $id" }
}

# Inventare (v10): Der Host sieht die Inventare fremd gesteuerter Zwerge nicht (NETZWERK.md: fremde Inventare werden nicht gespiegelt).
# Der Gast meldet jede Aenderung (und nicht leere Inventare alle 6 s); der Host legt sie im StoryMgr ab (dre_inv_setzen), die
# Story-Pruefungen lesen sie ueber dre_inv_list (sequencer.tcl). Liste je Zwerg: {zwerg zeit inhalt}.
proc dre_koop_inv_melden {} {
	set ich [net localid]
	if {$ich == 0} { return }
	if {[catch {is_storymgr} sm] || !$sm} { return }
	if {![info exists ::dre_inv_alt]} { set ::dre_inv_alt {} }
	set zl [obj_query 0 -class Zwerg -owner $ich -cloaked 1]
	if {$zl == 0} { set zl {} }
	set neu {}
	set gesendet 0
	foreach z $zl {
		set l {}; catch { set l [inv_list $z] }
		set alt ""; set t 0
		foreach e $::dre_inv_alt { if {[lindex $e 0] == $z} { set alt [lindex $e 2]; set t [lindex $e 1]; break } }
		if {$gesendet < 8 && ($l != $alt || ([llength $l] && [gettime] - $t >= 6))} {   ;# Review M4: hoechstens 8 Zeilen je Takt
			set zeile "dre_koop_inv $z"
			foreach i $l { if {[string length "$zeile $i"] > 390} { break }; append zeile " $i" }   ;# Review G5: nie mitten in einer Nummer abschneiden
			dre_koop_senden $zeile
			set t [gettime]
			incr gesendet
			set alt $l
		}
		lappend neu [list $z $t $alt]   ;# nicht gesendete Aenderungen bleiben fuer den naechsten Takt offen
	}
	set ::dre_inv_alt $neu
}
# v16t (Test L 20.11. 01:48, Host Linux + Gast Windows): Auch die Inventare der GEBAEUDE, die der Gast steuert (Lager, Werkstaetten),
# kommen beim Host nie an - seine Kopie von Lager 885 hatte inv_list leer, obwohl der Gast 6 Gegenstaende eingelagert hatte. Nach jedem
# gemeinsamen Laden (Weltwechsel, Weiterspielen) hingen sie herrenlos mit is_contained 1 an den Fachlagen, die Fach-Reparatur
# (mp_material) fand nichts. Wie Stufe 5 der Zwerge: der Gast meldet (bei Aenderung, sonst alle 30 s), der Host gleicht seine Kopie an,
# damit jeder Host-Spielstand den Inhalt enthaelt. Lange Inventare (Lager bis 24 x 20) in Teilen: "dre_koop_invg obj teil anzahl ids...".
set ::dre_invg_typen {production energy protection store elevator}
proc dre_koop_invg_melden {} {
	set ich [net localid]
	if {$ich == 0} { return }
	if {[catch {is_storymgr} sm] || !$sm} { return }
	set gl [obj_query 0 -owner $ich -type $::dre_invg_typen -limit 300 -cloaked 1]
	if {$gl == 0} { return }
	set zeilen 0
	foreach g $gl {
		if {$zeilen >= 12} { break }   ;# hoechstens 12 Zeilen je Takt, der Rest im naechsten
		if {![catch {dre_steuerung $g} st] && int($st) != $ich} { continue }
		set l {}; catch { set l [inv_list $g] }
		if {$l == 0} { set l {} }
		set t 0; set alt "-"
		if {[info exists ::dre_invg_alt($g)]} { foreach {t alt} $::dre_invg_alt($g) break }
		if {$l == $alt && (![llength $l] || [gettime] - $t < 30)} { continue }
		set teile {}; set teil {}
		foreach i $l { lappend teil $i; if {[llength $teil] >= 60} { lappend teile $teil; set teil {} } }
		if {[llength $teil] || ![llength $teile]} { lappend teile $teil }
		set n [llength $teile]
		for {set k 0} {$k < $n} {incr k} { dre_koop_senden [string trim "dre_koop_invg $g $k $n [lindex $teile $k]"]; incr zeilen }
		set ::dre_invg_alt($g) [list [gettime] $l]
	}
}
# v16u (Plan 5 / W664 18.11.: Feuerstelle 517 des Gasts hatte nach dem Laden keinen Auftrag mehr): Die Produktionsauftraege
# (set_prod_slot_cnt, Engine-Wert; auch die Einlager-Schalter _X_einlagern des Lagers) setzt der Gast nur bei sich - die Host-Kopie
# behaelt die Vorgabe, jeder Host-Spielstand verliert sie. Der Gast meldet je eigenem Gebaeude die Zaehler aller Faecher
# (get_prod_slot_list) bei Aenderung, sonst alle 60 s; der Host setzt sie in seiner Kopie. "dre_koop_prod obj teil anzahl kl n kl n ..."
proc dre_koop_prod_melden {} {
	set ich [net localid]
	if {$ich == 0} { return }
	if {[catch {is_storymgr} sm] || !$sm} { return }
	set gl [obj_query 0 -owner $ich -type $::dre_invg_typen -limit 300 -cloaked 1]
	if {$gl == 0} { return }
	set zeilen 0
	foreach g $gl {
		if {$zeilen >= 8} { break }
		if {![catch {dre_steuerung $g} st] && int($st) != $ich} { continue }
		if {[catch {get_prod_slot_list $g} kl] || $kl == 0 || ![llength $kl]} { continue }
		set paare {}
		foreach k $kl { if {![catch {get_prod_slot_cnt $g $k} c] && [string is integer -strict $c] && [regexp {^[A-Za-z0-9_]+$} $k]} { lappend paare $k $c } }
		set t 0; set alt "-"
		if {[info exists ::dre_prod_alt($g)]} { foreach {t alt} $::dre_prod_alt($g) break }
		if {$paare == $alt && [gettime] - $t < 60} { continue }
		set teile {}; set teil {}
		foreach {k c} $paare { lappend teil $k $c; if {[llength $teil] >= 24} { lappend teile $teil; set teil {} } }
		if {[llength $teil] || ![llength $teile]} { lappend teile $teil }
		set n [llength $teile]
		for {set i 0} {$i < $n} {incr i} { dre_koop_senden [string trim "dre_koop_prod $g $i $n [lindex $teile $i]"]; incr zeilen }
		set ::dre_prod_alt($g) [list [gettime] $paare]
	}
}
proc dre_koop_prod {g k n args} {
	if {[net localid] != 0} { return }
	if {![string is integer -strict $k] || ![string is integer -strict $n] || $n < 1 || $n > 20 || $k < 0 || $k >= $n} { return }
	set ::dre_prod_teil($g,$k) $args
	for {set j 0} {$j < $n} {incr j} { if {![info exists ::dre_prod_teil($g,$j)]} { return } }
	set paare {}
	for {set j 0} {$j < $n} {incr j} { set paare [concat $paare $::dre_prod_teil($g,$j)]; unset ::dre_prod_teil($g,$j) }
	if {[catch {obj_valid $g} ok] || !$ok || [catch {get_owner $g} o] || $o != 5} { return }
	if {[lsearch -exact $::dre_invg_typen [get_objtype $g]] < 0} { return }
	set m 0
	set ::dre_prod_soll($g) $paare   ;# v16zh (K23): merken, dre_koop_prod_halten setzt sie wieder, falls die Host-Kopie sie verliert
	foreach {kl c} $paare {
		if {![string is integer -strict $c] || $c < 0} { continue }
		if {![catch {get_prod_slot_cnt $g $kl} alt] && $alt == $c} { continue }
		if {![catch {set_prod_slot_cnt $g $kl $c}]} { incr m }
	}
	if {$m} { log "DRE KOOP v16u: Host-Kopie von [get_objclass $g] $g: $m Auftrag/Auftraege angeglichen" }
}
proc dre_koop_invg {g k n args} {
	if {[net localid] != 0} { return }
	if {![string is integer -strict $k] || ![string is integer -strict $n] || $n < 1 || $n > 20 || $k < 0 || $k >= $n} { return }
	set ::dre_invg_teil($g,$k) $args
	for {set j 0} {$j < $n} {incr j} { if {![info exists ::dre_invg_teil($g,$j)]} { return } }
	set liste {}
	for {set j 0} {$j < $n} {incr j} { set liste [concat $liste $::dre_invg_teil($g,$j)]; unset ::dre_invg_teil($g,$j) }
	if {[catch {obj_valid $g} ok] || !$ok || [catch {get_owner $g} o] || $o != 5} { return }
	if {[lsearch -exact $::dre_invg_typen [get_objtype $g]] < 0} { return }
	set alt {}; catch { set alt [inv_list $g] }
	if {$alt == 0} { set alt {} }
	set dazu 0; set weg 0
	foreach i $liste {
		if {[lsearch -exact $alt $i] >= 0 || [catch {obj_valid $i} ok] || !$ok} { continue }
		if {![catch {get_linked_to $i} lk] && $lk > 0} { continue }
		set p [get_pos $i]; set v 1; catch { set v [get_visibility $i] }
		catch { dre_koop_aus_altem $g $i }
		if {![catch {inv_add $g $i}]} { catch { set_pos $i $p }; catch { set_visibility $i $v }; incr dazu }
	}
	foreach i $alt {
		if {[lsearch -exact $liste $i] >= 0} { continue }
		set p {}; catch { set p [get_pos $i] }; set v 1; catch { set v [get_visibility $i] }
		if {![catch {inv_rem $g $i}]} { if {$p != {}} { catch { set_pos $i $p } }; catch { set_visibility $i $v }; incr weg }
	}
	if {$dazu || $weg} { log "DRE KOOP v16t: Host-Kopie von [get_objclass $g] $g: Inventar angeglichen (+$dazu -$weg)" }
}
# v16v (20.11., Frage W856): inv_add nimmt einen Gegenstand NICHT aus seinem alten Behaelter (Einzelspieler-Versuch 06:40: nach
# inv_add 224 18 und inv_add 323 18 steht 18 in beiden inv_list). Die Host-Kopien der Gast-Zwerge und -Gebaeude werden aber
# einzeln gemeldet (Zwerg sofort, Gebaeude bei Aenderung bis zu 30 s spaeter) -> ein Gegenstand stand bis zu ~20 s in zwei
# Inventaren (Test P3: 949 im Lager 917 und in Zwerg 637 bzw. Feuerstelle 645). Speichert der Host in diesem Fenster, steht er
# im Spielstand doppelt. Deshalb vor jedem inv_add: aus allen anderen Behaeltern des Gasts (Platz 5) austragen. Nur Host.
proc dre_koop_aus_altem {ziel i} {
	if {[catch {is_contained $i} ic] || !$ic} { return 0 }
	set bl [obj_query 0 -owner 5 -type $::dre_invg_typen -limit 300 -cloaked 1]
	if {$bl == 0} { set bl {} }
	set zl [obj_query 0 -class Zwerg -owner 5 -limit 100 -cloaked 1]
	if {$zl != 0} { set bl [concat $bl $zl] }
	set w 0
	foreach b $bl {
		if {$b == $ziel || [catch {inv_list $b} il] || $il == 0} { continue }
		if {[lsearch -exact $il $i] >= 0 && ![catch {inv_rem $b $i}]} { incr w; log "DRE KOOP v16v: $i aus altem Behaelter $b ([get_objclass $b]) genommen (jetzt in $ziel)" }
	}
	return $w
}
proc dre_koop_inv {z args} {
	if {[net localid] != 0} { return }
	set sm [obj_query 0 -class StoryMgr -limit 1]
	if {$sm != 0 && $sm != ""} { catch { call_method [lindex $sm 0] dre_inv_setzen $z $args } }
	;# Stufe 5 (v10): Host-Kopie des Gast-Zwergs angleichen - nur lokal (kommt beim Gast nicht an, Test 14.11./15.11.), damit jeder
	;# Spielstand des Hosts (Speichern, Autosave, Gleichstand beim Weltwechsel) das Inventar des Gasts enthaelt.
	if {[catch {obj_valid $z} ok] || !$ok || [catch {get_owner $z} o] || $o != 5} { return }
	set alt {}; catch { set alt [inv_list $z] }
	set n 0
	;# v12 (Review K1): eingehaengte Gegenstaende (Bild/Kristall/Ring am Haken) nie zurueck ins Abbild holen
	foreach i $args { if {![catch {obj_valid $i} ok] && $ok && [lsearch -exact $alt $i] < 0} { if {![catch {get_linked_to $i} l] && $l > 0 && [lsearch -exact {Bild_Positionsmarke Reflektor Lasercollector} [get_objclass $l]] >= 0} { continue }; catch { dre_koop_aus_altem $z $i }; if {![catch {inv_add $z $i}]} { incr n } } }
	foreach i $alt { if {[lsearch -exact $args $i] < 0} { catch { inv_rem $z $i }; incr n } }
	if {$n} { log "DRE KOOP: Host-Kopie von Zwerg $z: Inventar angeglichen ($n)" }
}

# Gast: Gegenstand aus dem eigenen Inventar ablegen und sperren (Bruecke Schwefelwelt lock_all: Material wird verbaut)
proc dre_koop_sperren {nr} {
	if {[net localid] == 0 || [catch {obj_valid $nr} ok] || !$ok} { return }
	set zl [obj_query 0 -class Zwerg -owner [net localid] -cloaked 1]
	if {$zl == 0} { set zl {} }
	foreach z $zl {
		if {[lsearch [inv_list $z] $nr] >= 0} { catch { inv_rem $z $nr }; catch { set_posbottom $nr [vector_add [get_pos $z] {0.2 0 0}] } }
	}
	catch { set_hoverable $nr 0; set_lock $nr 1; set_prodalloclock $nr 1 }
	log "DRE KOOP: Gegenstand $nr fuer die Story abgelegt und gesperrt"
}
# Gast: eigene Feuerstellen-Kiste neben dem ersten eigenen Zwerg (Schwefelwelt: Bruecke eingestuerzt, swf_704 gibt nur dem Host eine)
proc dre_koop_feuerkiste {} {
	if {[net localid] == 0} { return }
	set ich [net localid]
	set l [obj_query 0 -class Zwerg -owner $ich -limit 1]
	if {$l == 0 || $l == ""} { return }
	set p [get_pos [lindex $l 0]]
	catch { dre_gb_kiste $ich [expr {[lindex $p 0] + 1.0}] [lindex $p 1] 9.8 }
	catch { newsticker new $ich -text [dre_koop_tx "Kampagne zu zweit: neue Feuerstellen-Kiste bei deinen Zwergen" "Two-player campaign: new fireplace crate next to your dwarves"] -color {120 220 120} -priority 1.0 -time 300 }
}

# ===== v11 (15.11.): Stufe 4 - Ende der Kampagne auf beiden PCs (Entwurf decomp/out/kampagne_stufe3/lava_ende.md 3.3) =====
# Abspann-Laufschrift (scroller ist lokal); nur scroller*.bin aus data/gui oder "stop"
proc dre_koop_scroller {name} {
	if {[net localid] == 0} { return }
	if {$name == "stop"} { catch { scroller stop }; return }
	if {![regexp {^scroller[0-9]*\.bin$} $name]} { return }
	catch { scroller start data/gui/$name }
}
# Blende (start_fade ist lokal)
proc dre_koop_blende {zeit richtung} {
	if {[net localid] == 0} { return }
	catch { start_fade $zeit $richtung }
}
# Spielende beim Host (sieg = Abspann, tod = alle Zwerge verloren): Hinweis, nach sek Sekunden ins Hauptmenue (eigene Uhr)
proc dre_koop_spielende {art {sek 0}} {
	if {[net localid] == 0} { return }
	if {[catch {expr {int($sek)}} sek]} { set sek 0 }
	if {$art == "tod"} {
		set t [dre_koop_tx "Kampagne zu zweit: alle Zwerge sind verloren - das Spiel ist vorbei" "Two-player campaign: all dwarves are lost - the game is over"]
		catch { start_fade 2 0 }
	} else {
		set t [dre_koop_tx "Kampagne zu zweit: Fenris ist besiegt - Abspann beim Host" "Two-player campaign: Fenris is defeated - credits at the host"]
	}
	catch { newsticker new [net localid] -text $t -color {255 240 200} -priority 1.0 -time 120 }
	if {[info exists ::dre_koop_ende_um] && $sek > 0} { return }
	set ::dre_koop_ende_um [expr {[gettime] + $sek}]
	if {$sek <= 0} { dre_koop_ende_jetzt }
}
proc dre_koop_ende_jetzt {} {
	catch { unset ::dre_koop_ende_um }
	catch { scroller stop }
	catch { gametime stop }
	catch { gui_new_game 1 }
}
proc dre_koop_blende_aus {} {   ;# v11: Host hebt eine Blende auf (cancel_fade ist lokal)
	if {[net localid] == 0} { return }
	catch { cancel_fade }
}

# v16zg (Testkampagne 22.11., K24; Nutzer: "die Warnmeldung wollen wir auf beiden PCs haben, die KI soll beiden Mitspielern den Krieg erklaeren bzw.
# die Zaehler hochsetzen"): Diebstahl bei einem neutralen KI-Clan meldet beamto_inv (z_procs.tcl) per "ai exec <clan>" - die KI laeuft aber nur
# beim Host (mp_ki_nur_host), Diebstaehle von Gast-Zwergen kamen nie an. Warnung und Kriegserklaerung (std_ai.tcl check_for_thieves) gingen als
# Ticker nur an die Partei des Diebs. Jetzt zaehlt im Koop jeder Diebstahl fuer das Team (Partei 0 - der Host spiegelt 0<->N auf 5<->N, der Krieg
# gilt damit fuer beide): Der Gast schickt "dre_koop_dieb_host clan kiste x y z" (beamto_inv-Patch), der Host traegt ihn bei der KI ein und gibt
# deren Ticker (Liste dre_kt_liste, std_ai-Patch) mit "dre_koop_klanticker stufe rasse x y" an den Gast weiter.
proc dre_koop_dieb_host {ki kiste x y z} {
	if {[net localid] != 0} { return }
	if {![string is integer -strict $ki] || $ki < 1 || $ki > 7 || $ki == 5 || ![string is integer -strict $kiste]} { return }
	foreach v [list $x $y $z] { if {![string is double -strict $v]} { return } }
	if {[catch {get_diplomacy $ki 0} d] || $d != "neutral"} { log "DRE KOOP v16zg: Diebstahl des Gasts bei Clan $ki nicht gezaehlt (Diplomatie $d)"; return }
	if {[catch { ai exec $ki "set iNeutralGnomeStoleItem 0; set rStolenItem 0; set dre_kd_kiste $kiste; set vStolenPos \{$x $y $z\}" } f]} { log "DRE KOOP v16zg: ai exec $ki fehlgeschlagen ($f)"; return }
	log "DRE KOOP v16zg: Diebstahl des Gasts bei Clan $ki fuer das Team gezaehlt (Kiste $kiste)"
}
proc dre_koop_kt_weiter {} {
	;# v50 (Solo 09.12., Punkt 5 "missing tcl interpreter!"): nur beim Host (die Kampagnen-KI laeuft nur dort) und nur fuer KI-Plaetze mit
	;# Interpreter - bisher fragte jeder Takt alle 7 Plaetze ab, leere Plaetze antworteten mit "missing tcl interpreter!" (Host bis 46/min).
	;# Plaetze ohne Interpreter merkt sich ::dre_kt_ohne (Zeitpunkt) und fragt sie erst nach 5 min wieder (ein Clan kann mitten im Spiel
	;# starten); der Lade-Haken setzt alles zurueck.
	if {[net localid] != 0} { return }
	for {set k 1} {$k < 8} {incr k} {
		if {$k == 5} { continue }
		if {[info exists ::dre_kt_ohne($k)] && [clock seconds] - $::dre_kt_ohne($k) < 300 && [clock seconds] >= $::dre_kt_ohne($k)} { continue }
		if {[catch {ai exec $k {if {[info exists dre_kt_liste]} {set dre_l $dre_kt_liste; set dre_kt_liste {}; set dre_l} else {list}}} l]} { if {[string match "*missing tcl interpreter*" $l]} { catch { set ::dre_kt_ohne($k) [clock seconds] } }; continue }
		catch { unset ::dre_kt_ohne($k) }
		foreach e $l {
			foreach {st rasse x y} $e break
			if {![string is integer -strict $st] || ![string is integer -strict $rasse]} { continue }
			if {![string is double -strict $x]} { set x 0 }; if {![string is double -strict $y]} { set y 0 }
			dre_koop_senden [format "dre_koop_klanticker %d %d %.1f %.1f" $st $rasse $x $y]
			log "DRE KOOP v16zg: Clan-Ticker $st von Clan $k an den Gast"
		}
	}
}
proc dre_koop_klanticker {st rasse x y} {
	if {[net localid] == 0} { return }
	if {![string is integer -strict $st] || $st < 0 || $st > 2 || ![string is integer -strict $rasse]} { return }
	set t [lmsg [lindex {Clanstealwarning Clanwarning1 Clantoenemy} $st]]
	set t [string map [list -clanname- [lmsg clanname$rasse]] $t]
	set klick ""
	if {[string is double -strict $x] && [string is double -strict $y] && ($x != 0 || $y != 0)} { set klick "set_view $x $y 1.5 -0.2 0.0" }
	catch { newsticker new [net localid] -category fight -color {255 0 0} -text $t -priority 5.0 -time 50 -click $klick }
	log "DRE KOOP v16zg: Clan-Ticker $st (Rasse $rasse) vom Host angezeigt"
}

# v16zh (Testkampagne 22.11., K23): Die Gast-Holztuer 2093 stand im Host-Autosave auf "Automatisch", obwohl der Gast sie verschlossen hatte (Faecher
# _Offen/_Verschlossen/_Automatisch; beide PCs luden danach "offen"). Die Faecher der Gast-Gebaeude kommen nur alle ~60 s per dre_koop_prod zum Host;
# verliert die Host-Kopie sie dazwischen (Vermutung: Neuanlage der Kopie beim Angleichen nach "nicht synchron", 15:53:44 - Autosave 15:54:04),
# speichert der Host den falschen Stand. Jetzt merkt sich der Host die zuletzt gemeldeten Faecher je Gast-Gebaeude und setzt sie alle 3 s
# (dre_koop_host_takt) wieder, falls die Kopie abweicht. Nach jedem Laden wird die Merkliste geleert (dre_koop_nach_laden).
proc dre_koop_prod_halten {} {
	if {[net localid] != 0 || ![array exists ::dre_prod_soll]} { return }
	set m 0; set liste {}
	foreach g [array names ::dre_prod_soll] {
		if {[catch {obj_valid $g} ok] || !$ok || [catch {get_owner $g} o] || $o != 5} { unset ::dre_prod_soll($g); continue }
		foreach {kl c} $::dre_prod_soll($g) {
			if {![string is integer -strict $c] || $c < 0} { continue }
			if {![catch {get_prod_slot_cnt $g $kl} alt] && $alt == $c} { continue }
			if {![catch {set_prod_slot_cnt $g $kl $c}]} { incr m; lappend liste "$g:$kl=$c" }
		}
	}
	if {$m} { log "DRE KOOP v16zh: Host-Kopie: $m Auftrag/Auftraege der Gast-Gebaeude wiederhergestellt: [lrange $liste 0 9]" }
}
