;# Diggles-RE partie_statistik v4 (eigener Code, Plan 1112 C9, Nutzer 10.12.): Partie-Statistik je Spieler, allein und im Mehrspieler.
;# Die Huelle (ab nacht117) ruft alle 5 s "dre_stat_takt ?neu?" im Haupt-Interpreter auf - allein immer, im Mehrspieler nur beim Host.
;# Zaehlt durch Abgleich der Objektlisten je Partei (keine neuen Ereignisse/Attribute): Zwerge jetzt/hoechstens, Geburten (neue Babys),
;# Tode (Zwerg verschwunden, nicht nur Besitzer gewechselt), Gebaeude jetzt/hoechstens (gamestats numprods), Erfindungen (Bauplaene
;# Bp<Klasse>) und - seit v2 (Nutzer 11.12.) - VERARBEITETE Pilzstaemme, Eisenerz, Golderz, Kristallerz: ein Gegenstand zaehlt, wenn er
;# verschwindet, nachdem er im Inventar eines Zwergs/Gebaeudes der Partei steckte (Produktion prod_consume*, Bau, z_work_prod.tcl) -
;# liegengebliebene Stuecke, die das Spiel bei Pilzen ausduennt (pilz.tcl), zaehlen nicht. Der volle Zustand (auch die Merklisten)
;# steht in diggles_re_statistik.tcl, damit das Endfenster im GameObserver frisch nachzaehlen kann (dre_stat_jetzt).
;# Schreibt diggles_re_statistik.json (Modmanager: "Letzte Partien") und diggles_re_statistik.tcl (Zustand; die Huelle legt ihn beim
;# Speichern als <stand>.sav.stat daneben und holt ihn beim Laden zurueck).
set ::dre_stat_bp {{Abfluss Aufzug Bar Barbetrieb Bier Bordell Bowlingbahn Brauerei Buechse Dampfaufzug Dampfhammer Dampflore Dampfmaschine Disco Dojo Dreherei Eisen Farm Feuerstelle Fitnessstudio Fruchtbarkeitstrank Gold Gourmetsuppe Grabstein Grenzstein Grillhamster Grillpilz Grosse_Holzkiepe Grosser_Heiltrank Hamster Hamstershake Hauklotz Heiltrank Hochofen Holzkiepe Holztuer Hoverboard Industriebad Industriekueche Industrieschlafzimmer Industriewohnzimmer Jungbrunnentrank Kettensaege Keule Kleiner_Heiltrank Krankenhaus Kristall Kristallaufzug Kristallschild Kristallschmiede Kristallstrahl Kristalltuer Labor Lager Laufrad Leiter Leiter_Kristall Leiter_Metall Lichtschwert Liebestrank Luxusbad Luxuskueche Luxusschlafzimmer Luxuswohnzimmer Metallschild Metalltuer Mittelalterbad Mittelalterkueche Mittelalterschlafzimmer Mittelalterwohnzimmer PfeilUndBogen Pilz Pilzbrot Pilzschnaps Plattmachfalle Presslufthammer Raupe Raupenschleimkuchen Raupensuppe Reaktor Reithamster Saegewerk Schild Schleiferei Schmelze Schmiede Schreinerei Schule Schwert SteinfalleMedusa Steinmetz Steinschleuder Steintuer Streitaxt Taucherglocke Tempel Theater Tischlerei Unsichtbarkeitstrank Unverwundbarkeitstrank Wachhaus Waffenfabrik Waffenschmiede Wasserrad Wiederbelebung Zelt}}
set ::dre_stat_verarb {pst Pilzstamm eis Eisenerz gold Golderz kri Kristallerz}
set ::dre_stat_k {zw zwmax geb tod pst eis gold kri bau baumax erf}
if {![info exists ::dre_stat_n]} { set ::dre_stat_n 0 }
proc dre_stat_ids {kl p} {
	set l {}
	foreach k $kl { set q [obj_query 0 -class $k -owner $p -cloaked 1 -limit 3000]; if {$q != 0} { eval lappend l $q } }
	return $l
}
proc dre_stat_neu_zaehlen {p schl ids} {
	;# Nummern, die im letzten Takt nicht da waren (Nummern werden wiederverwendet - darum nur gegen den letzten Takt)
	set n 0
	if {[info exists ::dre_stat_vor($p,$schl)]} {
		foreach i $ids { if {![info exists ::dre_stat_vm($p,$schl,$i)]} { incr n } }
	}
	foreach k [array names ::dre_stat_vm "$p,$schl,*"] { unset ::dre_stat_vm($k) }
	foreach i $ids { set ::dre_stat_vm($p,$schl,$i) 1 }
	set ::dre_stat_vor($p,$schl) 1
	return $n
}
proc dre_stat_verarbeitet {} {
	;# Gefaellte Pilzstaemme und Erze gehoeren oft niemandem (Besitzer -1) -> zugeordnet wird nach dem Halter: Partei des Zwergs/Gebaeudes,
	;# in dessen Inventar (auch Kiepe im Zwerg-Inventar) das Stueck zuletzt steckte. ::dre_stat_bek(id) = {partei schluessel}.
	;# Verschwindet ein solches Stueck (Produktion prod_consume*, Bau), zaehlt es fuer diese Partei. Nie gehaltene zaehlen nicht.
	global dre_stat
	array set kl2k {}; foreach {k kl} $::dre_stat_verarb { set kl2k($kl) $k }
	for {set p 0} {$p < 8} {incr p} {
		if {![info exists dre_stat($p,on)]} { continue }
		set cl [obj_query 0 -owner $p -type {gnome production energy store} -cloaked 1 -limit 3000]; if {$cl == 0} { continue }
		foreach c $cl {
			if {[catch {inv_list $c} il]} { continue }
			foreach i $il {
				if {[catch {get_objclass $i} kl]} { continue }
				if {[info exists kl2k($kl)]} { set halter($i) [list $p $kl2k($kl)]; continue }
				if {[string match "*kiepe*" $kl] || [string match "Schubkarren*" $kl]} {
					if {![catch {inv_list $i} il2]} { foreach i2 $il2 { if {![catch {get_objclass $i2} kl2] && [info exists kl2k($kl2)]} { set halter($i2) [list $p $kl2k($kl2)] } } }
				}
			}
		}
	}
	set da {}
	foreach {k kl} $::dre_stat_verarb { set q [obj_query 0 -class $kl -owner any -cloaked 1 -limit 3000]; if {$q != 0} { foreach i $q { set vorh($i) $kl } } }
	foreach i [array names ::dre_stat_bek] {
		if {[info exists vorh($i)]} { continue }
		foreach {p k} $::dre_stat_bek($i) break
		if {![catch {get_objclass $i} c] && [info exists kl2k($c)] && $kl2k($c) == $k} { continue }   ;# gibt es noch (z. B. ausserhalb der Abfrage)
		if {[info exists dre_stat($p,$k)]} { incr dre_stat($p,$k) }
		unset ::dre_stat_bek($i)
	}
	foreach i [array names halter] { set ::dre_stat_bek($i) $halter($i) }
}
;# GameObserver (Partie-Ende): Zustand aus der Datei holen, einmal nachzaehlen, schreiben - damit Tode der letzten Sekunden mitzaehlen.
proc dre_stat_jetzt {} {
	if {[catch {gettime} t] || ![file exists diggles_re_statistik.tcl]} { return }
	foreach v {::dre_stat ::dre_stat_vm ::dre_stat_vor ::dre_stat_bek} { catch {unset $v} }
	if {[catch {source diggles_re_statistik.tcl}] || ![info exists ::dre_stat(id)]} { return }
	set mp 0; catch {set mp $::dre_stat(mp)}
	dre_stat_takt 0 $mp
	log "DRE partie_statistik: am Partie-Ende frisch gezaehlt"
}
proc dre_stat_frisch {} {
	global dre_stat
	catch {unset dre_stat}; catch {unset ::dre_stat_vm}; catch {unset ::dre_stat_vor}; catch {unset ::dre_stat_bek}
	set dre_stat(id) [clock seconds]; set dre_stat(zeit) 0; catch {file delete diggles_re_aufgegeben.txt}
}
proc dre_stat_takt {{neu 0} {mp 0}} {
	global dre_stat
	set ::dre_stat_mp $mp
	set t [gettime]
	if {$neu == 2} { dre_stat_frisch; log "DRE partie_statistik: neue Partie (Programmstart)" } elseif {$neu} {
		catch {unset ::dre_stat_vm}; catch {unset ::dre_stat_vor}; catch {unset ::dre_stat_bek}
		if {[file exists diggles_re_statistik.tcl] && ![catch {source diggles_re_statistik.tcl}] && [info exists dre_stat(id)]} {
			catch {unset ::dre_stat_vm}; catch {unset ::dre_stat_vor}; catch {unset ::dre_stat_bek}   ;# v2: Merklisten nach dem Laden neu aufbauen
			log "DRE partie_statistik: Stand von Partie $dre_stat(id) uebernommen"
		} else { dre_stat_frisch; log "DRE partie_statistik: neue Partie" }
	} elseif {![info exists dre_stat(id)] || $t < $dre_stat(zeit) - 5} { dre_stat_frisch; log "DRE partie_statistik: neue Partie (Spielzeit zurueck)" }
	set dre_stat(zeit) $t; set dre_stat(mp) $mp
	set aufg {}; if {[file exists diggles_re_aufgegeben.txt]} { catch { set f [open diggles_re_aufgegeben.txt r]; set aufg [string trim [read $f]]; close $f } }
	;# v4 (Test 12.12.): im Mehrspieler alle Lobby-Parteien fuehren, auch wenn sie (noch) keine Zwerge haben - sonst fehlt eine sofort aufgegebene Partei
	set lobby {}
	if {$mp && ![catch {open diggles_re_partie_namen.txt r} f]} { while {[gets $f z] >= 0} { if {[llength $z] >= 3} { lappend lobby [lindex $z 0] } }; close $f }
	for {set p 0} {$p < 8} {incr p} {
		if {[catch {gamestats numgnomes $p} zw]} { continue }
		if {$zw <= 0 && ![info exists dre_stat($p,on)] && [lsearch -exact $lobby $p] < 0} { continue }
		if {![info exists dre_stat($p,on)]} { foreach k $::dre_stat_k { set dre_stat($p,$k) 0 }; set dre_stat($p,on) 1 }
		foreach k $::dre_stat_k { if {![info exists dre_stat($p,$k)]} { set dre_stat($p,$k) 0 } }   ;# Stand aus v1 (pilz/erz/krist) weiterfuehren
		if {[lsearch -exact $aufg $p] >= 0} { set zw 0 }   ;# aufgeben v1: Zwerge verschwinden ohnehin (Partie endet oft vorher) -> 0, wie beim Ausscheiden
		set dre_stat($p,zw) $zw
		if {$zw > $dre_stat($p,zwmax)} { set dre_stat($p,zwmax) $zw }
		;# Tode: Zwerge des letzten Takts, die es nicht mehr gibt (Besitzerwechsel zaehlt nicht; aufgegebene Parteien: keine Tode, aufgeben v1)
		set zl [dre_stat_ids Zwerg $p]
		if {[info exists ::dre_stat_vor($p,zw)] && [lsearch -exact $aufg $p] < 0} {
			foreach k [array names ::dre_stat_vm "$p,zw,*"] {
				set i [lindex [split $k ,] 2]
				if {[lsearch -exact $zl $i] >= 0} { continue }
				if {[catch {get_objclass $i} c] || $c != "Zwerg"} { incr dre_stat($p,tod) }
			}
		}
		dre_stat_neu_zaehlen $p zw $zl
		incr dre_stat($p,geb) [dre_stat_neu_zaehlen $p baby [dre_stat_ids Baby $p]]
		if {[catch {gamestats numprods $p} b]} { set b 0 }
		set dre_stat($p,bau) $b
		if {$b > $dre_stat($p,baumax)} { set dre_stat($p,baumax) $b }
		if {$neu || [incr ::dre_stat_n] % 6 == 1} {   ;# Erfindungen nur alle 30 s (rund 100 Abfragen je Partei)
			set e 0; foreach k $::dre_stat_bp { if {![catch {get_owner_attrib $p Bp$k} v] && $v >= 0.5} { incr e } }
			set dre_stat($p,erf) $e
		}
	}
	catch dre_stat_verarbeitet
	dre_stat_schreiben
}
proc dre_stat_schreiben {} {
	global dre_stat
	if {[catch {
		set f [open diggles_re_statistik.tcl.neu w]; puts $f [list array set ::dre_stat [array get dre_stat]]
		foreach v {dre_stat_vm dre_stat_vor dre_stat_bek} { if {[array exists ::$v]} { puts $f [list array set ::$v [array get ::$v]] } }
		close $f
		file rename -force diggles_re_statistik.tcl.neu diggles_re_statistik.tcl
		set sp {}
		for {set p 0} {$p < 8} {incr p} {
			if {![info exists dre_stat($p,on)]} { continue }
			set z "{\"partei\":$p"
			foreach k $::dre_stat_k { set v 0; catch {set v [expr {int($dre_stat($p,$k))}]}; append z ",\"$k\":$v" }
			lappend sp "$z}"
		}
		set ich 0; catch { set ich [net localid] }
		set mp 0; catch { set mp $::dre_stat_mp }
		set f [open diggles_re_statistik.json.neu w]
		puts $f "{\"id\":$dre_stat(id),\"spielzeit\":[expr {int($dre_stat(zeit))}],\"stand\":[clock seconds],\"ich\":$ich,\"mp\":$mp,\"spieler\":\[[join $sp ,]\]}"
		close $f
		file rename -force diggles_re_statistik.json.neu diggles_re_statistik.json
	} fehler]} { log "DRE partie_statistik: Schreiben fehlgeschlagen: $fehler" }
}
