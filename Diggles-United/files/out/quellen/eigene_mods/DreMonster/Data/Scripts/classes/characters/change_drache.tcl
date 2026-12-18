$start
$after
	handle_event evt_timer0 {
$put

		;# DreMonster 1.3/1.4 (Diggles-RE): Zaehigkeit auch fuer Drachen (Drachenpapa/-mama), ab 1.4 Regler BOSS_ZAEHIGKEIT. Drachen kaempfen ohne genericfight, den Schaden
		;# zieht die Engine direkt ab (def_hp_ratio wirkt nicht, Test 11.11.); ihre 4.0 Lebenspunkte werden auf 1.0 gekappt -> im
		;# Sekundentakt den Verlust seit dem letzten Takt nur zu 100/Zaehigkeit anrechnen. Kein eigenes Ereignis: die Engine kennt nur
		;# begrenzt viele Ereignisnamen (Test 11.11.: ein zusaetzliches Ereignis liess die Zwerg-Klasse scheitern).
		global dre_hp_alt
		catch {
			;# 1.4: Drachen sind Bossgegner -> eigener Regler (Kampagne und Mehrspieler)
			set dre_mz $print:BOSS_ZAEHIGKEIT
			set dre_hp [get_attrib this atr_Hitpoints]
			if {$dre_mz > 100 && [info exists dre_hp_alt] && $dre_hp < $dre_hp_alt && $dre_hp > 0.0} {
				set dre_hp [expr {$dre_hp_alt - ($dre_hp_alt - $dre_hp) * 100.0 / $dre_mz}]
				set_attrib this atr_Hitpoints $dre_hp
			}
			set dre_hp_alt $dre_hp
		}
$end
