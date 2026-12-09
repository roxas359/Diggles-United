# Diggles-RE (eigener Code, 06.12.2026, Plan F4 + B4): Namen von Gegenstaenden nach dem Laden auf die Spielsprache umstellen.
# Das Spiel legt den Anzeigenamen beim ERZEUGEN fest ("<Klassenname>_<Nr>") und speichert ihn im Spielstand. Stuecke, die entstanden,
# als das Spiel englisch lief, heissen im deutschen Spiel weiter "ring of earth" usw.; der Fenris-Krug hiess "Krug", obwohl der
# Klassenname jetzt "Krug (mit Pilzschnaps vergiften)" ist. Die Huelle (ab nacht101b) ruft dre_namen_sprache nach jedem Laden auf.
# Umbenannt wird nur, wenn der Name GENAU der englische (oder alte deutsche Krug-)Name der Klasse ist - Story-Namen bleiben.
# Schalter: Datei diggles_re_ohne_namen_laden.
proc dre_namen_tabelle {} {
	if {[info exists ::dre_namen_en] && [array exists ::dre_namen_en]} { return }
	catch { unset ::dre_namen_en }
	array set ::dre_namen_en {}
	set inhalt ""
	if {[catch {set inhalt [load_file data/messages.txt 0]}] || $inhalt == ""} { catch { set f [open data/messages.txt r]; set inhalt [read $f]; close $f } }
	set key ""
	foreach z [split $inhalt "\n"] {
		set z [string trim $z]
		if {[regexp {^## "([^"]+)"} $z -> k]} { set key $k; continue }
		if {$key != "" && [regexp {^en "([^"]*)"} $z -> en]} { set ::dre_namen_en($key) $en; set key "" }
	}
}
proc dre_namen_sprache {} {
	if {[file exists diggles_re_ohne_namen_laden]} { return 0 }
	set loc en; catch { set loc [locale] }
	dre_namen_tabelle
	set n 0; set gepr 0
	set l {}; catch { set l [obj_query 0 -cloaked 1 -limit 30000] }
	if {$l == 0} { set l {} }
	foreach o $l {
		if {[catch {get_objname $o} nm] || ![regexp {^(.*)_([0-9]+)$} $nm -> basis nr]} { continue }
		if {[catch {get_objclass $o} kl]} { continue }
		if {[catch {lmsg $kl} soll] || $soll == "" || $soll == $basis} { continue }   ;# Klassenname darf gleich dem deutschen Namen sein (Reithamster)
		incr gepr
		set alt 0
		if {$loc != "en" && [info exists ::dre_namen_en($kl)] && $::dre_namen_en($kl) == $basis} { set alt 1 }
		if {$kl == "Fenris_Krug" && $basis == "Krug"} { set alt 1 }   ;# B4: Hinweis im Namen (krug_hinweis)
		if {!$alt} { continue }
		if {[catch { set_objname $o "${soll}_$nr" }] == 0} { incr n }
	}
	if {$n} { catch { log "DRE namen_laden v1: $n Name(n) auf die Spielsprache umgestellt ($gepr abweichende geprueft)" } }
	return $n
}
