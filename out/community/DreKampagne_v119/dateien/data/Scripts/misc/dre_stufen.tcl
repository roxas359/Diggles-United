# DRE Stufen-Laufzeitwerte (F4 Schritt 2, Diggles-RE, eigener Code, 27.11.2026) - ERZEUGT von decomp/tools/stufen_tabelle.py aus
# decomp/modmanager/schwierigkeit.json, nicht von Hand aendern.
# Stufe = Inhalt der Datei diggles_re_stufe.txt im Spielordner (standard / schwer / brutal; seit 1.17 ist "schwer" wieder eine feste Stufe). Fehlt sie oder steht etwas anderes darin, gelten
# die Werte aus den Mod-Einstellungen (wie vor 1.14). Koop-Gast: Die Stufe des Hosts kommt per Koop-Zeile (dre_koop_stufe) und liegt in
# diggles_re_stufe_host.txt - die eigene Datei des Gasts bleibt fuer seine eigenen Spiele unberuehrt.
# 1.16 (05.12., Hülle nacht100c zeigte ~100 Tcl-Fehler je Sekunde): In Objekt-Kontexten aus Spielständen gab es ::dre_stufen_tab als
# leere einfache Variable (*Vermutung:* der Spielstand speichert die Variable ohne Array-Inhalt). Dann schlug "array set" fehl, dre_stufe_wert
# wurde nie angelegt, und jeder Aufruf lud diese Datei erneut (catch {call ...}). Jetzt vorher aufräumen.
if {[info exists ::dre_stufen_tab] && ![array exists ::dre_stufen_tab]} { unset ::dre_stufen_tab }
array set ::dre_stufen_tab {
	standard,DreKampagne,ANGRIFF_BRAIN {0}
	standard,DreKampagne,ANGRIFF_KNOCKER {0}
	standard,DreKampagne,ANGRIFF_VAMPYR {0}
	standard,DreKampagne,ANGRIFF_VOODOO {0}
	standard,DreKampagne,BEV_BRAIN {100}
	standard,DreKampagne,BEV_KNOCKER {100}
	standard,DreKampagne,BEV_VAMPYR {100}
	standard,DreKampagne,BEV_VOODOO {100}
	standard,DreKampagne,ERFAHRUNG_BRAIN {0}
	standard,DreKampagne,ERFAHRUNG_KNOCKER {0}
	standard,DreKampagne,ERFAHRUNG_VAMPYR {0}
	standard,DreKampagne,ERFAHRUNG_VOODOO {0}
	standard,DreKampagne,ERSATZ_BRAIN {False}
	standard,DreKampagne,ERSATZ_KNOCKER {False}
	standard,DreKampagne,ERSATZ_VAMPYR {False}
	standard,DreKampagne,ERSATZ_VOODOO {False}
	standard,DreKampagne,GEHIRN_BRAIN {0}
	standard,DreKampagne,GEHIRN_KNOCKER {0}
	standard,DreKampagne,GEHIRN_MAX_BRAIN {0}
	standard,DreKampagne,GEHIRN_MAX_KNOCKER {0}
	standard,DreKampagne,GEHIRN_MAX_VAMPYR {0}
	standard,DreKampagne,GEHIRN_MAX_VOODOO {0}
	standard,DreKampagne,GEHIRN_VAMPYR {0}
	standard,DreKampagne,GEHIRN_VOODOO {0}
	standard,DreKampagne,KAMPF_BRAIN {0}
	standard,DreKampagne,KAMPF_KNOCKER {0}
	standard,DreKampagne,KAMPF_VAMPYR {0}
	standard,DreKampagne,KAMPF_VOODOO {0}
	standard,DreKampagne,KI_ANGRIFF_FIX {True}
	standard,DreKampagne,LAUNE_MIN_BRAIN {0}
	standard,DreKampagne,LAUNE_MIN_KNOCKER {0}
	standard,DreKampagne,LAUNE_MIN_VAMPYR {0}
	standard,DreKampagne,LAUNE_MIN_VOODOO {0}
	standard,DreKampagne,MONSTER_MENGE {50}
	standard,DreKampagne,NACHSETZEN_BRAIN {False}
	standard,DreKampagne,NACHSETZEN_KNOCKER {False}
	standard,DreKampagne,NACHSETZEN_VAMPYR {False}
	standard,DreKampagne,NACHSETZEN_VOODOO {False}
	standard,DreKampagne,NAHRUNG_MIN_BRAIN {0}
	standard,DreKampagne,NAHRUNG_MIN_KNOCKER {0}
	standard,DreKampagne,NAHRUNG_MIN_VAMPYR {0}
	standard,DreKampagne,NAHRUNG_MIN_VOODOO {0}
	standard,DreKampagne,TRUPPWAHL_BRAIN {False}
	standard,DreKampagne,TRUPPWAHL_KNOCKER {False}
	standard,DreKampagne,TRUPPWAHL_VAMPYR {False}
	standard,DreKampagne,TRUPPWAHL_VOODOO {False}
	standard,DreKampagne,TRUPP_BRAIN {0}
	standard,DreKampagne,TRUPP_KNOCKER {0}
	standard,DreKampagne,TRUPP_VAMPYR {0}
	standard,DreKampagne,TRUPP_VOODOO {0}
	standard,DreKampagne,WACH_MIN_BRAIN {0}
	standard,DreKampagne,WACH_MIN_KNOCKER {0}
	standard,DreKampagne,WACH_MIN_VAMPYR {0}
	standard,DreKampagne,WACH_MIN_VOODOO {0}
	standard,DreKampagne,WAFFEN_BRAIN {0}
	standard,DreKampagne,WAFFEN_KNOCKER {0}
	standard,DreKampagne,WAFFEN_VAMPYR {0}
	standard,DreKampagne,WAFFEN_VOODOO {0}
	standard,DreKampagne,WERKZEUG_BRAIN {0}
	standard,DreKampagne,WERKZEUG_KNOCKER {0}
	standard,DreKampagne,WERKZEUG_VAMPYR {0}
	standard,DreKampagne,WERKZEUG_VOODOO {0}
	standard,DreMonster,BOSS_SCHADEN {100}
	standard,DreMonster,BOSS_ZAEHIGKEIT {100}
	standard,DreMonster,KAMPAGNE_SCHADEN {100}
	standard,DreMonster,KAMPAGNE_ZAEHIGKEIT {100}
	schwer,DreKampagne,ANGRIFF_BRAIN {40}
	schwer,DreKampagne,ANGRIFF_KNOCKER {50}
	schwer,DreKampagne,ANGRIFF_VAMPYR {40}
	schwer,DreKampagne,ANGRIFF_VOODOO {60}
	schwer,DreKampagne,BEV_BRAIN {100}
	schwer,DreKampagne,BEV_KNOCKER {100}
	schwer,DreKampagne,BEV_VAMPYR {100}
	schwer,DreKampagne,BEV_VOODOO {100}
	schwer,DreKampagne,ERFAHRUNG_BRAIN {20}
	schwer,DreKampagne,ERFAHRUNG_KNOCKER {10}
	schwer,DreKampagne,ERFAHRUNG_VAMPYR {15}
	schwer,DreKampagne,ERFAHRUNG_VOODOO {10}
	schwer,DreKampagne,ERSATZ_BRAIN {True}
	schwer,DreKampagne,ERSATZ_KNOCKER {True}
	schwer,DreKampagne,ERSATZ_VAMPYR {True}
	schwer,DreKampagne,ERSATZ_VOODOO {True}
	schwer,DreKampagne,GEHIRN_BRAIN {900}
	schwer,DreKampagne,GEHIRN_KNOCKER {900}
	schwer,DreKampagne,GEHIRN_MAX_BRAIN {990}
	schwer,DreKampagne,GEHIRN_MAX_KNOCKER {990}
	schwer,DreKampagne,GEHIRN_MAX_VAMPYR {990}
	schwer,DreKampagne,GEHIRN_MAX_VOODOO {990}
	schwer,DreKampagne,GEHIRN_VAMPYR {900}
	schwer,DreKampagne,GEHIRN_VOODOO {900}
	schwer,DreKampagne,KAMPF_BRAIN {5}
	schwer,DreKampagne,KAMPF_KNOCKER {5}
	schwer,DreKampagne,KAMPF_VAMPYR {5}
	schwer,DreKampagne,KAMPF_VOODOO {5}
	schwer,DreKampagne,KI_ANGRIFF_FIX {True}
	schwer,DreKampagne,LAUNE_MIN_BRAIN {50}
	schwer,DreKampagne,LAUNE_MIN_KNOCKER {50}
	schwer,DreKampagne,LAUNE_MIN_VAMPYR {50}
	schwer,DreKampagne,LAUNE_MIN_VOODOO {50}
	schwer,DreKampagne,MONSTER_MENGE {60}
	schwer,DreKampagne,NACHSETZEN_BRAIN {True}
	schwer,DreKampagne,NACHSETZEN_KNOCKER {True}
	schwer,DreKampagne,NACHSETZEN_VAMPYR {True}
	schwer,DreKampagne,NACHSETZEN_VOODOO {True}
	schwer,DreKampagne,NAHRUNG_MIN_BRAIN {50}
	schwer,DreKampagne,NAHRUNG_MIN_KNOCKER {50}
	schwer,DreKampagne,NAHRUNG_MIN_VAMPYR {50}
	schwer,DreKampagne,NAHRUNG_MIN_VOODOO {50}
	schwer,DreKampagne,TRUPPWAHL_BRAIN {True}
	schwer,DreKampagne,TRUPPWAHL_KNOCKER {True}
	schwer,DreKampagne,TRUPPWAHL_VAMPYR {True}
	schwer,DreKampagne,TRUPPWAHL_VOODOO {True}
	schwer,DreKampagne,TRUPP_BRAIN {5}
	schwer,DreKampagne,TRUPP_KNOCKER {5}
	schwer,DreKampagne,TRUPP_VAMPYR {7}
	schwer,DreKampagne,TRUPP_VOODOO {3}
	schwer,DreKampagne,WACH_MIN_BRAIN {50}
	schwer,DreKampagne,WACH_MIN_KNOCKER {50}
	schwer,DreKampagne,WACH_MIN_VAMPYR {50}
	schwer,DreKampagne,WACH_MIN_VOODOO {50}
	schwer,DreKampagne,WAFFEN_BRAIN {3}
	schwer,DreKampagne,WAFFEN_KNOCKER {2}
	schwer,DreKampagne,WAFFEN_VAMPYR {3}
	schwer,DreKampagne,WAFFEN_VOODOO {1}
	schwer,DreKampagne,WERKZEUG_BRAIN {3}
	schwer,DreKampagne,WERKZEUG_KNOCKER {2}
	schwer,DreKampagne,WERKZEUG_VAMPYR {3}
	schwer,DreKampagne,WERKZEUG_VOODOO {1}
	schwer,DreMonster,BOSS_SCHADEN {125}
	schwer,DreMonster,BOSS_ZAEHIGKEIT {125}
	schwer,DreMonster,KAMPAGNE_SCHADEN {125}
	schwer,DreMonster,KAMPAGNE_ZAEHIGKEIT {125}
	brutal,DreKampagne,ANGRIFF_BRAIN {30}
	brutal,DreKampagne,ANGRIFF_KNOCKER {40}
	brutal,DreKampagne,ANGRIFF_VAMPYR {20}
	brutal,DreKampagne,ANGRIFF_VOODOO {60}
	brutal,DreKampagne,BEV_BRAIN {100}
	brutal,DreKampagne,BEV_KNOCKER {100}
	brutal,DreKampagne,BEV_VAMPYR {100}
	brutal,DreKampagne,BEV_VOODOO {100}
	brutal,DreKampagne,ERFAHRUNG_BRAIN {30}
	brutal,DreKampagne,ERFAHRUNG_KNOCKER {20}
	brutal,DreKampagne,ERFAHRUNG_VAMPYR {30}
	brutal,DreKampagne,ERFAHRUNG_VOODOO {10}
	brutal,DreKampagne,ERSATZ_BRAIN {True}
	brutal,DreKampagne,ERSATZ_KNOCKER {True}
	brutal,DreKampagne,ERSATZ_VAMPYR {True}
	brutal,DreKampagne,ERSATZ_VOODOO {True}
	brutal,DreKampagne,GEHIRN_BRAIN {900}
	brutal,DreKampagne,GEHIRN_KNOCKER {900}
	brutal,DreKampagne,GEHIRN_MAX_BRAIN {990}
	brutal,DreKampagne,GEHIRN_MAX_KNOCKER {990}
	brutal,DreKampagne,GEHIRN_MAX_VAMPYR {990}
	brutal,DreKampagne,GEHIRN_MAX_VOODOO {990}
	brutal,DreKampagne,GEHIRN_VAMPYR {900}
	brutal,DreKampagne,GEHIRN_VOODOO {900}
	brutal,DreKampagne,KAMPF_BRAIN {0}
	brutal,DreKampagne,KAMPF_KNOCKER {10}
	brutal,DreKampagne,KAMPF_VAMPYR {0}
	brutal,DreKampagne,KAMPF_VOODOO {5}
	brutal,DreKampagne,KI_ANGRIFF_FIX {True}
	brutal,DreKampagne,LAUNE_MIN_BRAIN {50}
	brutal,DreKampagne,LAUNE_MIN_KNOCKER {50}
	brutal,DreKampagne,LAUNE_MIN_VAMPYR {50}
	brutal,DreKampagne,LAUNE_MIN_VOODOO {50}
	brutal,DreKampagne,MONSTER_MENGE {60}
	brutal,DreKampagne,NACHSETZEN_BRAIN {True}
	brutal,DreKampagne,NACHSETZEN_KNOCKER {True}
	brutal,DreKampagne,NACHSETZEN_VAMPYR {True}
	brutal,DreKampagne,NACHSETZEN_VOODOO {True}
	brutal,DreKampagne,NAHRUNG_MIN_BRAIN {50}
	brutal,DreKampagne,NAHRUNG_MIN_KNOCKER {50}
	brutal,DreKampagne,NAHRUNG_MIN_VAMPYR {50}
	brutal,DreKampagne,NAHRUNG_MIN_VOODOO {50}
	brutal,DreKampagne,TRUPPWAHL_BRAIN {True}
	brutal,DreKampagne,TRUPPWAHL_KNOCKER {True}
	brutal,DreKampagne,TRUPPWAHL_VAMPYR {True}
	brutal,DreKampagne,TRUPPWAHL_VOODOO {True}
	brutal,DreKampagne,TRUPP_BRAIN {7}
	brutal,DreKampagne,TRUPP_KNOCKER {5}
	brutal,DreKampagne,TRUPP_VAMPYR {10}
	brutal,DreKampagne,TRUPP_VOODOO {3}
	brutal,DreKampagne,WACH_MIN_BRAIN {50}
	brutal,DreKampagne,WACH_MIN_KNOCKER {50}
	brutal,DreKampagne,WACH_MIN_VAMPYR {50}
	brutal,DreKampagne,WACH_MIN_VOODOO {50}
	brutal,DreKampagne,WAFFEN_BRAIN {3}
	brutal,DreKampagne,WAFFEN_KNOCKER {2}
	brutal,DreKampagne,WAFFEN_VAMPYR {3}
	brutal,DreKampagne,WAFFEN_VOODOO {1}
	brutal,DreKampagne,WERKZEUG_BRAIN {3}
	brutal,DreKampagne,WERKZEUG_KNOCKER {2}
	brutal,DreKampagne,WERKZEUG_VAMPYR {3}
	brutal,DreKampagne,WERKZEUG_VOODOO {1}
	brutal,DreMonster,BOSS_SCHADEN {150}
	brutal,DreMonster,BOSS_ZAEHIGKEIT {150}
	brutal,DreMonster,KAMPAGNE_SCHADEN {150}
	brutal,DreMonster,KAMPAGNE_ZAEHIGKEIT {150}
}
proc dre_stufe {} {
	set jetzt [clock seconds]
	if {[info exists ::dre_stufe_t] && $jetzt - $::dre_stufe_t < 10 && $jetzt >= $::dre_stufe_t} { return $::dre_stufe_w }
	set datei diggles_re_stufe.txt
	catch { if {[dre_sitzung] && [net localid] != 0} { set datei diggles_re_stufe_host.txt } }
	set w ""
	if {[catch {set w [string trim [load_file $datei 0]]}]} { set w ""; catch { set f [open $datei r]; set w [string trim [read $f]]; close $f } }
	if {[lsearch -exact {standard schwer brutal} $w] < 0} { set w "" }
	set ::dre_stufe_t $jetzt; set ::dre_stufe_w $w
	return $w
}
proc dre_stufe_wert {m k d} {
	set s [dre_stufe]
	if {$s != "" && [info exists ::dre_stufen_tab($s,$m,$k)]} { return $::dre_stufen_tab($s,$m,$k) }
	return $d
}
