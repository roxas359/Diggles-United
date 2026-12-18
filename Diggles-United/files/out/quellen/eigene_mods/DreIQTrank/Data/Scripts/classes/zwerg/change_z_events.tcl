// Diggles-RE eigener Mod DreIQTrank v0.2: Gehirngroesse aus dem IQ-Trank ueber der Spielgrenze nach dem Laden wiederherstellen
$start
$before
	// Meldungen im Newsticker anzeigen
$put
	;# DreIQTrank (Diggles-RE): Das Laden eines Spielstands kappt die Gehirngroesse auf die Grenze aus genattribs.tcl. Der Sollwert aus
	;# dem IQ-Trank (::dre_iq_soll) wird mit dem Zwerg gespeichert (Mitspieler-Zwerge: mp_parteien DreZwergStand) -> hier wieder setzen,
	;# die Grenze dafuer kurz anheben und gleich wieder zuruecksetzen.
	global dre_iq_soll
	if {[info exists dre_iq_soll]} {
		catch {
			set dre_ist [get_attrib this atr_ExpMax]
			if {$dre_ist < $dre_iq_soll - 0.0001} {
				set_attrib this atr_ExpMax 999.0; set dre_cap [get_attrib this atr_ExpMax]; set_attrib this atr_ExpMax $dre_ist
				set dre_min 0; set dre_std ""
				if {$dre_iq_soll > $dre_cap + 0.0001} {
					catch { set f [open data/Scripts/misc/genattribs.tcl r]; set t [read $f]; close $f; regexp {def_attrib\s+atr_ExpMax\s+(\S+)\s+\S+\s+(\S+)} $t - dre_min dre_std }
					if {$dre_std != ""} { def_attrib atr_ExpMax $dre_min $dre_iq_soll $dre_std }
				}
				set_attrib this atr_ExpMax $dre_iq_soll
				if {$dre_std != ""} { def_attrib atr_ExpMax $dre_min $dre_cap $dre_std }
				log "DRE IQ-Trank: [get_objname this] Gehirngroesse nach dem Laden $dre_ist -> [get_attrib this atr_ExpMax]"
			}
		}
	}

$end
