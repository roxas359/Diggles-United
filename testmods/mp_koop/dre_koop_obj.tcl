# Diggles-RE mp_koop v11 (eigener Code): Hilfen fuer Story-Objekte OHNE sequencer.tcl (Amboss, Tor, Fenris, Riesenelfe, Flammenwerfer).
# Einbinden: if {[info commands dre_del] == ""} { call scripts/misc/dre_koop_obj.tcl }
# Gleiche Namen wie im Sequencer-Teil (sequencer.tcl, mp_koop v10); jede Prozedur nur, wenn es sie noch nicht gibt.
# Achtung: in Objekt-Interpretern kann open durch misc/file_wrapper.tcl ersetzt sein -> lesen mit load_file, senden ueber den StoryMgr.
if {[info commands dre_seq_koop] == ""} {
	proc dre_seq_koop {} {
		set v 0
		if {[catch {set v [string trim [load_file diggles_re_koop.txt 0]]}]} { return 0 }
		return [expr {$v == 1}]
	}
}
if {[info commands dre_spieler] == ""} {
	proc dre_spieler {} { if {[dre_seq_koop]} { return {0 5} }; return 0 }
}
if {[info commands dre_sm] == ""} {
	proc dre_sm {} { set sm [obj_query this -class StoryMgr -limit 1]; if {$sm == 0 || $sm == ""} { return 0 }; return [lindex $sm 0] }
}
if {[info commands dre_senden] == ""} {
	proc dre_senden {zeile} {
		if {[net localid] != 0 || ![dre_seq_koop]} { return }
		set sm [dre_sm]
		if {$sm != 0} { catch { call_method $sm dre_senden $zeile } }
	}
}
if {[info commands dre_del] == ""} {
	proc dre_del {o} {
		if {![catch {del $o}]} { return }
		dre_senden "dre_koop_del $o"
		set sm [dre_sm]; if {$sm != 0} { catch { call_method $sm dre_inv_weg $o } }
	}
}
# Objekt wird von einem anderen PC gesteuert? (Host: Besitzer 5; Gast: alles ausser dem eigenen Besitzer)
if {[info commands dre_fremd] == ""} {
	proc dre_fremd {o} {
		if {![dre_seq_koop] || [catch {get_owner $o} ow]} { return 0 }
		set ich 0; catch { set ich [net localid] }
		if {$ich == 0} { return [expr {$ow == 5}] }
		return [expr {$ow != $ich}]
	}
}
# Tcl im Zwerg auf dessen steuerndem PC ausfuehren (Fernaufruf -> z_methods.tcl shell_eval)
if {[info commands dre_bei_zwerg] == ""} {
	proc dre_bei_zwerg {z code} { catch { call_method $z shell_eval $code } }
}
# Schaden: eigener Zwerg direkt, fremder beim Steuernden (add_attrib des Hosts kommt dort nicht an)
if {[info commands dre_schaden] == ""} {
	proc dre_schaden {z v} {
		if {[dre_fremd $z]} { dre_bei_zwerg $z "add_attrib this atr_Hitpoints -$v" } else { add_attrib $z atr_Hitpoints -$v }
	}
}
