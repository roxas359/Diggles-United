// 2P_Friedenswand_Demo

;# Erstellt mit dem Diggles-RE-Karteneditor (eigene Karte)

set map_size "256 192"

set Zone "Urwald"

adaptive_sound primary cave
adaptive_sound changetheme cave

set TempRatio 0

set temp_list {
				{32	48	multi_urw_start_010_a_0	0}
				{180	48	multi_urw_start_010_b_1	1}
				{mat {0 4 4 248 8} {0 4 180 248 8} {0 4 12 8 168} {0 244 12 8 168} {0 224 4 8 170} {0 4 156 232 8} {0 108 4 8 160} }
				}

;# Friedenswand (Mod pt_wall): Minuten Spielzeit, dann werden diese Fels-Rechtecke (stehen auch oben in mat) grabbare Erde.
;# Lage wie im Editor {x y b h}. Ohne den Mod bleibt die Wand fester Fels.
set dre_ptwall {60 {{108 4 8 160}}}
