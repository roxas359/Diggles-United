# DRE mp_verbuendete v3 (Plan 2828 Nr. 2: Werte-Abgleich Gast -> Host, M13 wieder an; braucht Huelle ab nacht86l) - v2 (Review 27.11.: ohne M13, Steuerungs-Pruefung beim Empfang) - v1 (Diggles-RE, eigener Code, Solo-Schicht 27.11.2026, Plan F3)
# Nutzer 27.11.: "alles, was nur im Koop laeuft, aber fuer Verbuendete im freien MP sinnvoll ist, umsetzen - ein gemeinsamer Schalter".
# Schalter = dieser Mod. Die Huelle (ab nacht86d) erkennt ihn an dieser Datei und ruft im FREIEN Mehrspieler (nicht in der Koop-Kampagne,
# die macht das selbst ueber dre_koop.tcl) alle 3 s dre_mpv_takt und nach jedem Laden dre_mpv_nach_laden auf.
#
# Fuer alle Spieler (reine Fehlerbehebungen, damit der Spielstand des Hosts stimmt):
#   M1  Inhalt der Gast-Gebaeude (Lager, Werkstaetten) an den Host      dre_koop_invg_melden / dre_koop_invg
#   M2  Produktionsauftraege der Gast-Gebaeude an den Host und halten   dre_koop_prod_melden / dre_koop_prod / dre_koop_prod_halten
#   M4  betaeubte Hamster an den anderen PC                             hamster.tcl -> dre_koop_betaeubt
#   M5  Wrack verliert die Kollision auch beim anderen PC               genericprod.tcl -> dre_mp_wrack
#   M11 30 s nach dem Laden keine Material-Abgabe                       ::dre_koop_geladen (dre_mp_material.tcl)
#   M12 Altreste von Laufrad-Hamstern/Waffenfabrik-Kaesten              dre_koop_hilfs_waisen (Host)
#   M13 Partner/Schwangerschaft/ueberfaellige Geburten nach dem Laden   dre_koop_partner_heilen
#   M15 Tcl-Werte der Gast-Zwerge/-Babys/-Farmen an den Host (v3)       dre_koop_werte_senden / dre_koop_werte (alle 30 s),
#       Schwangerschaft/Partner sofort (alle 3 s): dre_koop_schwanger_melden; vor einem Laden in laufender Sitzung sichert der Gast
#       seine Werte (Huelle nacht86l: dre_koop_gast_sichern) und setzt sie danach wieder ein (dre_koop_gast_zurueck).
#   M14 Ess-Requisit bleibt in der Hand                                 dre_koop_ess_heilen
# Nur Verbuendete (gleiches Lobby-Team; in der Huelle):
#   M8  Zwerge des Verbuendeten blockieren keinen Bauplatz, M9 gemeinsame Karte, M10 Grab-Vorschau des Verbuendeten.
# Grenzen: Gast <-> Host. Mit mehr als zwei Menschen gehen die Zeilen nur zwischen Gast und Host (der Host reicht sie nicht weiter).

proc dre_mpv_ok {} { return 1 }

proc dre_mpv_koop_laden {} {
	if {[info commands dre_koop_ok] == {}} { catch { call scripts/misc/dre_koop.tcl } }
}

proc dre_mpv_takt {} {
	set ::dre_mpv_frei_t [clock seconds]   ;# Merker "freies MP mit Schalter" (dre_koop_gastplatz, dre_koop_mpv_aktiv in dre_koop.tcl)
	dre_mpv_koop_laden
	set ich -1; catch { set ich [net localid] }
	if {$ich < 0} { return }
	if {$ich != 0} {
		catch { dre_koop_invg_melden }   ;# M1
		catch { dre_koop_prod_melden }   ;# M2
		catch { dre_koop_schwanger_melden }   ;# M15 (v3): Schwangerschaft/Partner sofort, damit der Host nie eine erledigte Schwangerschaft speichert
		catch { dre_koop_werte_senden }   ;# M15 (v3): uebrige Werte (prueft selbst: hoechstens alle 30 s)
	} else {
		catch { dre_koop_prod_halten }   ;# M2
		catch { dre_koop_hilfs_waisen }  ;# M12 (prueft selbst: einmal je Laden, ab 20 s danach)
	}
	if {![info exists ::dre_mpv_heil] || [clock seconds] - $::dre_mpv_heil >= 60 || [clock seconds] < $::dre_mpv_heil} {
		set ::dre_mpv_heil [clock seconds]
		;# M13 v3: wieder an - der Werte-Abgleich M15 haelt die Host-Kopie aktuell (v2 hatte M13 aus, Review 27.11. M4)
		if {[info exists ::dre_koop_geladen] && [gettime] - $::dre_koop_geladen >= 60} { catch { dre_koop_partner_heilen } }
		catch { dre_koop_ess_heilen }       ;# M14 (wartet selbst 30 s nach dem Laden)
	}
	if {![info exists ::dre_mpv_gemeldet]} {
		set ::dre_mpv_gemeldet 1
		catch { dre_log "DRE mp_verbuendete v3: aktiv im freien Mehrspieler (Platz $ich)" }
	}
}

proc dre_mpv_nach_laden {} {
	set ::dre_mpv_frei_t [clock seconds]
	dre_mpv_koop_laden
	set ::dre_koop_geladen [gettime]   ;# M11 (und Grundlage fuer M12/M14)
	if {![info exists ::dre_koop_ladezahl]} { set ::dre_koop_ladezahl 0 }
	incr ::dre_koop_ladezahl
	catch { unset ::dre_mpv_heil }
	catch { unset ::dre_invg_alt }; catch { unset ::dre_prod_alt }   ;# der Gast meldet danach alles neu
	catch { unset ::dre_prod_soll }   ;# v2 (Review): alte Soll-Auftraege gehoeren zu Nummern des vorigen Stands
	catch { unset ::dre_sm_alt }   ;# v3: Schwangerschafts-Melder lernt den geladenen Stand neu
	catch { unset ::dre_prod_teil }; catch { unset ::dre_invg_teil }   ;# v3 (Pruefung 27.11. G8): halbe Teil-Meldungen des vorigen Stands verwerfen
	catch { dre_koop_gast_zurueck }   ;# v3 (M15): Gast setzt die vor dem Laden gesicherten Werte wieder ein (nur Datei <= 120 s alt)
	catch { dre_log "DRE mp_verbuendete v3: nach dem Laden eingerichtet (Ladezahl $::dre_koop_ladezahl)" }
}
