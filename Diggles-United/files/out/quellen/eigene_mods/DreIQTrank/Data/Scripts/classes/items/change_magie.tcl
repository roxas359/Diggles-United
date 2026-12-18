$start
$before
def_class Wiederbelebung energy material 2 {} {}
$put
;# DreIQTrank (Diggles-RE, Extras): IQ-Trank - erhoeht die Gehirngroesse (atr_ExpMax) eines Zwergs um IQ_PLUS Prozentpunkte. Eigener Code.
;# Modell/Trink-Animation vom Jungbrunnentrank; Symbol = Kopie des ungenutzten Original-Symbols Mitteler_Heiltrank.
def_class IQ_Trank energy tool 4 {} {
	call scripts/misc/autodef.tcl
	class_defaultanim jungbrunnentrank.standard

	method set_animation {animname} {
		if {$animname == "standard"} {
			set_anim this jungbrunnentrank.standard 0 $ANIM_STILL
		} elseif {$animname == "drink"} {
			set_anim this jungbrunnentrank.trinken 0 $ANIM_STILL
		} else {
			log "IQ_Trank : set_animation : illegal Animation"
		}
	}

	method use {user} {
		tasklist_add $user "drinkpotion [get_ref this]"
	}

	method reaction {user} {
		;# v0.2 (Nutzer 17.11.): Gehirngroesse + IQ_PLUS Prozentpunkte (5 -> 800 % wird 805 %), auch ueber die Spielgrenze hinaus
		;# (genattribs.tcl bzw. ChangeGameSettings MAX_EXP); mehrere Traenke zaehlen zusammen. Der Sollwert ::dre_iq_soll bleibt
		;# beim Zwerg (wird mitgespeichert); das Laden kappt auf die Grenze, z_events stellt den Wert danach wieder her.
		catch {
			set dre_alt [get_attrib $user atr_ExpMax]
			set dre_s 0.0; catch { set dre_s [obj_eval $user {if {[info exists ::dre_iq_soll]} {set ::dre_iq_soll} {expr 0.0}}] }
			if {$dre_s < $dre_alt} { set dre_s $dre_alt }
			set dre_neu [expr {$dre_s + $print:IQ_PLUS / 100.0}]
			obj_eval $user [list set ::dre_iq_soll $dre_neu]
			;# Grenze nur fuer diesen einen Wert kurz anheben und danach zuruecksetzen (Kinder erben weiter hoechstens die alte Grenze)
			set_attrib $user atr_ExpMax 999.0; set dre_cap [get_attrib $user atr_ExpMax]; set_attrib $user atr_ExpMax $dre_alt
			set dre_min 0; set dre_std ""
			if {$dre_neu > $dre_cap + 0.0001} {
				catch { set f [open data/Scripts/misc/genattribs.tcl r]; set t [read $f]; close $f; regexp {def_attrib\s+atr_ExpMax\s+(\S+)\s+\S+\s+(\S+)} $t - dre_min dre_std }
				if {$dre_std != ""} { def_attrib atr_ExpMax $dre_min $dre_neu $dre_std }
			}
			set_attrib $user atr_ExpMax $dre_neu
			if {$dre_std != ""} { def_attrib atr_ExpMax $dre_min $dre_cap $dre_std }
			log "DRE IQ-Trank: [get_objname $user] Gehirngroesse $dre_alt -> [get_attrib $user atr_ExpMax] (Soll $dre_neu, Grenze $dre_cap)"
		}
		create_particlesource 13 [get_pos $user] {0 -0.1 0.1} 32 2
	}

	obj_init {
		call scripts/misc/autodef.tcl
		set_anim this jungbrunnentrank.standard 0 $ANIM_STILL
	}
}


$end
