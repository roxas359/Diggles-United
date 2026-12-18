# DRE koenig_ragnar v2 (Diggles-RE, eigener Code; Nutzer 07./08.12.)
# Zwei Schatztonnen der Kristallwelt enthalten je eine gekroente Figur - einen normalen, arbeitenden Zwerg des Oeffners (im Koop auch
# des Gasts, mit dessen Volk), Krone wie in lav_450 (Dummy_Krone an Gelenk 11), keine Muetze, nur Kampf-Fertigkeiten, Gehirn =
# Start-Gehirngroesse der Partei (k<Platz> gehirn), Lebensdauer wie die Partei (z_procs).
#  - "Ragnar IV." (maennlich): Alte Sandburg (Templates/kris_unq_altesandburg.tcl), die Tonne bei 171.66/62.5 z 8.21 = 1.663 rechts
#    neben Bild1 (169.997, gleiche Hoehe). Saebel (Schwert_4), verzierter Metallschild (Schild_3), Pfeil und Bogen, Reithamster.
#    Schwert 18 %, Abwehr 8 %, Fernkampf 8 %.
#  - "Lagertha IV." (weiblich): Alte Trollburg (Templates/kris_unq_trollburg.tcl), linke Kerkerzelle unten: Tonne bei 57.4874/70.5
#    z 8.80, Gefaengnis_gitter_a gleiches x / z +2.08, Schalter_hebel_holz_up 1.19 links. Krummsaebel (Krumsaebel, Schwelle 12 %),
#    Trollschild_3 (Schwelle Abwehr 10 % -> 14 %), Pfeil und Bogen, Reithamster. Das Schatzbuch dieser Tonne wird entfernt.
# v1 (Tonne am Thron der Trollburg, "Koenig Ragnar") ist abgeloest: die Thron-Tonne hat wieder nur ihren normalen Inhalt.
# Nur in der Kampagne (is_storymgr), je Figur einmal (Merker im StoryMgr, wird mitgespeichert).
# Ablauf: Schatztonne release_content (misc_items.tcl) laeuft im Koop beim Host. Oeffnet ein Gast-Zwerg, schickt der Host
# "dre_koop_ragnar platz x y z art"; der Gast legt die Figur selbst an (wie dre_kstart die Gast-Zwerge) - so steuert er sie.

proc dre_ragnar_hirn {owner} {
	set li 0; catch { set li [net localid] }
	set dat [expr {$li == 0 ? "diggles_re_parteien.txt" : "diggles_re_kparteien_gast.txt"}]
	set w ""
	catch {
		set f [open $dat r]; set t [read $f]; close $f
		foreach z [split $t "\n"] {
			if {[llength $z] == 2 && [lindex $z 0] == "k$owner"} {
				set e [lindex $z 1]; set i [lsearch -exact $e gehirn]
				if {$i >= 0 && $i % 2 == 0} { set w [lindex $e [expr {$i + 1}]] }
			}
		}
	}
	return $w
}

# Rueckgabe: "ragnar", "lagertha" oder "" (feste Nachbarn aus derselben Vorlage; Lage-Toleranz 0.3)
proc dre_ragnar_nachbar {t kl dx dy dz} {
	set p [get_pos $t]
	set l {}; catch { set l [lnand 0 [obj_query $t -class $kl -range 6 -limit 20]] }
	foreach o $l {
		set q [get_pos $o]
		if {abs([lindex $q 0] - [lindex $p 0] - $dx) < 0.3 && abs([lindex $q 1] - [lindex $p 1] - $dy) < 0.3 && ($dz == "" || abs([lindex $q 2] - [lindex $p 2] - $dz) < 0.4)} { return 1 }
	}
	return 0
}
proc dre_ragnar_art {t} {
	if {[catch {is_storymgr} sm] || !$sm} { return "" }
	if {[dre_ragnar_nachbar $t Bild1 -1.663 0.0 -0.09]} { return ragnar }
	if {[dre_ragnar_nachbar $t Gefaengnis_gitter_a 0.0 0.0 2.08] && [dre_ragnar_nachbar $t Schalter_hebel_holz_up -1.19 -0.78 ""]} { return lagertha }
	return ""
}

proc dre_ragnar_tonne {owner} {
	set t [get_ref this]
	set art [dre_ragnar_art $t]
	if {$art == ""} { return }
	set merker [expr {$art == "ragnar" ? "dre_ragnar4_da" : "dre_lagertha4_da"}]
	set smo 0; catch { set smo [lindex [obj_query 0 -class StoryMgr -limit 1] 0] }
	if {$smo != "" && $smo != 0} {
		if {[obj_eval $smo [list info exists ::$merker]]} { log "DRE koenig_ragnar: Tonne $t ($art) - gab es schon"; return }
		obj_eval $smo [list set ::$merker [gettime]]
	}
	if {$art == "lagertha"} {
		;# Schatzbuch ersetzen (Nutzer 08.12.): nur die Koenigin kommt heraus. Laeuft beim Host (bzw. allein); das Loeschen geht ueber den
		;# Objekt-Abgleich auch an den Gast.
		foreach i [inv_list this] {
			if {[get_objclass $i] == "Schatzbuch"} { catch { inv_rem this $i }; catch { del $i }; log "DRE koenig_ragnar: Schatzbuch $i aus Tonne $t entfernt" }
		}
	}
	set p [get_pos $t]
	set li 0; catch { set li [net localid] }
	set s 0; catch { set s [dre_sitzung] }
	log "DRE koenig_ragnar: Tonne $t ($art) bei $p von Platz $owner geoeffnet (localid $li, Sitzung $s)"
	if {$li == 0 && $owner != 0 && $s} {
		set zeile [format "dre_koop_ragnar %d %.3f %.3f %.3f %s" $owner [lindex $p 0] [lindex $p 1] [lindex $p 2] $art]
		catch { set f [open diggles_re_netz_aus.txt a]; puts $f $zeile; close $f }
		log "DRE koenig_ragnar: an Platz $owner geschickt: $zeile"
		return
	}
	dre_ragnar_erzeugen $owner $p $art
}

# Empfaenger beim Gast (Zeile vom Host, Haupt-Interpreter; dre_koop.tcl laedt diese Datei)
proc dre_koop_ragnar {o x y z {art ragnar}} {
	if {[catch {net localid} li] || $li == 0} { return }
	if {![string is integer -strict $o] || ![string is double -strict $x] || ![string is double -strict $y] || ![string is double -strict $z]} { return }
	if {$art != "lagertha"} { set art ragnar }
	dre_ragnar_erzeugen $o [list $x $y $z] $art
}

proc dre_ragnar_erzeugen {owner p {art ragnar}} {
	sel /obj
	set q $p; catch { set q [get_place -center $p -circle 3 -nearpos $p] }
	if {[lindex $q 0] < 0} { set q $p }
	set z [new Zwerg]
	set_pos $z $q; set_autolight $z 1; set_owner $z $owner
	;# Umlaut als Latin-1-Byte wie in lav_450 (call reicht die Bytes roh durch); die Schreibweise "\xf6" ergab im Spiel "König" (Test 07.12.)
	if {$art == "lagertha"} {
		catch { call_method $z Editor_Set_Info [list {name "Lagertha IV."} {gender female}] }
	} else {
		catch { call_method $z Editor_Set_Info [list {name "Ragnar IV."} {gender male}] }
	}
	catch { call_method $z init }
	catch { call_method $z del_current_muetze }
	foreach a [get_expattrib] { catch { set_attrib $z $a 0.0 } }
	set abw [expr {$art == "lagertha" ? 0.14 : 0.08}]
	foreach {a v} [list exp_F_Sword 0.18 exp_F_Defense $abw exp_F_Ballistic 0.08] { catch { set_attrib $z $a $v } }
	set h [dre_ragnar_hirn $owner]
	if {$h != "" && [string is double -strict $h] && $h > 0} { catch { set_attrib $z atr_ExpMax [expr {$h / 100.0}] } }
	set volk -1; catch { set volk [get_objrace $z] }
	if {$volk == 0 && $art == "ragnar"} { catch { set_textureanimation $z 0 4 0 0; set_textureanimation $z 1 18 0 0 } }   ;# Aussehen wie lav_450
	set k 0; catch { set k [new Dummy_Krone]; set_pos $k $q; link_obj $k $z 11 }
	set n 0
	set ausr [expr {$art == "lagertha" ? {Krumsaebel Trollschild_3 PfeilUndBogen Reithamster} : {Schwert_4 Schild_3 PfeilUndBogen Reithamster}}]
	foreach kl $ausr {
		catch { set i [new $kl]; set_owner $i $owner; if {[inv_check $z $i]} { inv_add $z $i; incr n } else { set_pos $i $q } }
	}
	set ex 0; catch { set ex [get_attrib $z atr_ExpMax] }
	log "DRE koenig_ragnar: Zwerg $z \"[get_objname $z]\" ($art) fuer Platz $owner bei $q (Volk $volk, Krone $k, $n Gegenstaende, Gehirn $ex, Vorgabe [expr {$h == {} ? {-} : $h}])"
	catch { dre_log "DRE koenig_ragnar: [get_objname $z] ($z) fuer Platz $owner erschienen" }
	return $z
}
