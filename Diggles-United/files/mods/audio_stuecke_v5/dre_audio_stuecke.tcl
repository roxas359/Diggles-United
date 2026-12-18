# Diggles-RE (eigener Code, Vorschlag Schicht 1312, Frage 8; v4): Sprachausgabe der Sequenzen ohne Vorspul-Haenger.
# seq_audiostream play a b startet die Wiedergabe neu und spult linear bis a vor (DigglesPort SoloudAudioPlayer::Run, Bericht 1312 §16.1b).
# Gibt es data/Sound/Sequenzen/dre_stuecke.txt (lokal erzeugt von mp3_stuecke.py / Modmanager - nie verteilt), oeffnet dieser Mantel fuer
# eine Marke das passende Stueck (beginnt kurz vor der Marke) und spielt es ab dem kleinen Versatz. Ohne Liste/Stueck: Original.
# Abschalten: Datei diggles_re_ohne_audiostuecke im Spielordner.
if {[info commands dre_sas_orig] == "" && [info commands seq_audiostream] != ""} {
	rename seq_audiostream dre_sas_orig
	proc seq_audiostream {cmd args} {
		global dre_sas_datei dre_sas_offen
		if {$cmd == "open"} {
			set dre_sas_datei [lindex $args 0]; set dre_sas_offen $dre_sas_datei
			return [eval dre_sas_orig open $args]
		}
		if {$cmd == "play" && [llength $args] == 2 && [info exists dre_sas_datei] && ![file exists diggles_re_ohne_audiostuecke]} {
			if {![array exists ::dre_sas]} {
				catch { unset ::dre_sas }   ;# Objekt-Interpreter: Arrays kommen nach dem Laden als leere Skalare zurueck
				array set ::dre_sas {}
				;# v3 (W2830, 13.12.): Im Ausloeser-/Sequenz-Interpreter ersetzt misc/file_wrapper.tcl den Befehl open (Pseudo-Kanal FW_File_n,
				;# read scheitert) -> zuerst load_file (wie dre_seq_fremd in sequencer.tcl), sonst open/read; alles in catch.
				set dre_sas_txt ""
				if {[catch {set dre_sas_txt [load_file data/Sound/Sequenzen/dre_stuecke.txt 0]}]} {
					catch { set fh [open data/Sound/Sequenzen/dre_stuecke.txt r]; set dre_sas_txt [read $fh]; close $fh }
				}
				;# v4 (W2839, 13.12.): Schluessel in ganzen Mikrosekunden - format %.6f rundet unter Windows (MSVC) 109.515007 zu 109.515006
				foreach z [split $dre_sas_txt \n] { if {[llength $z] == 5} { catch { set ::dre_sas([list [lindex $z 0] [expr {round([lindex $z 1] * 1000000.0)}] [expr {round([lindex $z 2] * 1000000.0)}]]) [lrange $z 3 4] } } }
				catch { unset dre_sas_txt }
			}
			set a [lindex $args 0]; set b [lindex $args 1]
			set k ""; catch { set k [list $dre_sas_datei [expr {round($a * 1000000.0)}] [expr {round($b * 1000000.0)}]] }
			if {$k != "" && [info exists ::dre_sas($k)]} {
				set st [lindex $::dre_sas($k) 0]; set vs [lindex $::dre_sas($k) 1]
				set ok 1
				if {$dre_sas_offen != $st} {
					if {[catch {dre_sas_orig open $st} r] || !$r} { set ok 0 } else { set dre_sas_offen $st }
				}
				if {$ok} { return [dre_sas_orig play $vs [format %.6f [expr {$vs + $b - $a}]]] }
			}
			if {$dre_sas_offen != $dre_sas_datei} { catch { dre_sas_orig open $dre_sas_datei }; set dre_sas_offen $dre_sas_datei }
		}
		return [eval dre_sas_orig [list $cmd] $args]
	}
}
