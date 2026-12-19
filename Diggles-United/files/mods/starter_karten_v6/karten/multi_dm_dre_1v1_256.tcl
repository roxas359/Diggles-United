// 2P_1v1_256

;# Erstellt mit dem Diggles-RE-Karteneditor (eigene Karte)

;# Fels-Versatz ausgeglichen (Editor-Option)
;# mat und dre_ptwall: Editor-Lage {x y b h} steht hier als {x-16 y-16 b-1 h-1} - das Spiel zeichnet x+16 .. x+b+16,
;# also liegt der Fels genau wie im Editor gezeichnet. Der Editor rechnet beim Oeffnen zurueck.

set map_size "256 256"

set Zone "Urwald"

adaptive_sound primary cave
adaptive_sound changetheme cave

set TempRatio 0

set temp_list {
				{40	116	multi_urw_start_010_a_0	0}
				{172	116	multi_urw_start_010_a_0	1}
				{100	128	urw_hol_001_a}
				{136	128	urw_hol_001_a}
				{44	188	urw_hol_013_c}
				{188	188	urw_hol_013_c}
				{40	24	urw_hol_022_b}
				{192	24	urw_hol_022_b}
				{60	112	urw_gng_024_a}
				{56	140	urw_gng_023_b}
				{36	128	urw_gng_021_a}
				{84	132	urw_gng_022_a}
				{192	112	urw_gng_024_a}
				{188	140	urw_gng_023_b}
				{168	128	urw_gng_021_a}
				{216	132	urw_gng_022_a}
				{96	132	urw_gng_021_a}
				{120	132	urw_gng_022_a}
				{132	132	urw_gng_021_a}
				{156	132	urw_gng_022_a}
				{68	200	urw_gng_022_a}
				{212	200	urw_gng_022_a}
				{64	28	urw_gng_022_a}
				{216	28	urw_gng_022_a}
				{mat {0 -12 -12 247 7} {0 -12 228 247 7} {0 -12 -4 7 231} {0 228 -4 7 231} {0 108 -8 7 239} }
				}

;# Friedenswand (Mod pt_wall): Minuten Spielzeit, dann werden diese Fels-Rechtecke (stehen auch oben in mat) grabbare Erde.
;# Werte wie in mat umgerechnet (Fels-Versatz ausgeglichen, siehe oben). Ohne den Mod bleibt die Wand fester Fels.
set dre_ptwall {60 {{108 -8 7 239}}}

;# Objekte (Mod mp_karten erzeugt sie beim Host und setzt sie auf den Boden): {Klasse x y Besitzer ?Inhalt?}
set dre_objekte {
	{Schatztonne 110.5 132.5 -1 Heiltrank}
	{Schatztonne 146.5 132.5 -1 Heiltrank}
	{Schatztonne 52.5 30.5 -1 Gold}
	{Schatztonne 203.5 30.5 -1 Gold}
}

;# Mod starter_karten: Teams auf dieselbe Seite (links/rechts der Friedenswand)
set dre_seiten 1
