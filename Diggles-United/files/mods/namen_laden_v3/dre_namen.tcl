# Diggles-RE (eigener Code, 06.12.2026, Plan F4 + B4): Namen von Gegenstaenden nach dem Laden auf die Spielsprache umstellen.
# Das Spiel legt den Anzeigenamen beim ERZEUGEN fest ("<Klassenname>_<Nr>") und speichert ihn im Spielstand. Stuecke, die entstanden,
# als das Spiel englisch lief, heissen im deutschen Spiel weiter "ring of earth" usw.; der Fenris-Krug hiess "Krug", obwohl der
# Klassenname jetzt "Krug (mit Pilzschnaps vergiften)" ist. Die Huelle (ab nacht101b) ruft dre_namen_sprache nach jedem Laden auf.
# Umbenannt wird nur, wenn der Name GENAU der englische (oder alte deutsche Krug-)Name der Klasse ist - Story-Namen bleiben.
# v2 (09.12.2026): auch die alten deutschen Namen "Lanze" (Lanze_1 -> Kleine Lanze) und "Trollschild" (Trollschild_3 -> Grosser Trollschild).
# v3 (09.12.2026): Tabelle dre_namen_alt fuer alle frueheren Namen (Tippfehler-Berichtigung namen_sprachen v3), unabhaengig von der Sprache.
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
# v3 (09.12.2026): fruehere Namen je Klasse (alle Sprachen), die namen_sprachen v2/v3 ersetzt hat - so benannte Stuecke heissen nach dem Laden
# wie die Klasse jetzt (z. B. "Buechse_2" -> "Büchse_2", "smal Axe_1" -> "Small battle axe_1"). Nie Story-Namen: nur genau diese alten Texte.
array set ::dre_namen_alt [list Lanze_1 {Lanze Lance} Trollschild_3 {Trollschild {Troll shield}} Axt_1 {{smal Axe}} Axt_3 {{big Axe} {Grosse Streitaxt}} \
	Streitaxt {{twohand Axe}} Schild_3 {{Metal shield}} Buechse {Buechse} Schild_unq_2 {{Smaragd shield}} Axt_unq_1 {Smaragdaxe}]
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
		if {[info exists ::dre_namen_alt($kl)] && [lsearch -exact $::dre_namen_alt($kl) $basis] >= 0} { set alt 1 }   ;# v2/v3 (09.12.): fruehere Namen vor namen_sprachen v2/v3
		if {!$alt} { continue }
		if {[catch { set_objname $o "${soll}_$nr" }] == 0} { incr n }
	}
	if {$n} { catch { log "DRE namen_laden v3: $n Name(n) auf die Spielsprache umgestellt ($gepr abweichende geprueft)" } }
	return $n
}
