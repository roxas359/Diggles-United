// 2P_1v1_512

;# Erstellt mit dem Diggles-RE-Karteneditor (eigene Karte)

;# Fels-Versatz ausgeglichen (Editor-Option)
;# mat und dre_ptwall: Editor-Lage {x y b h} steht hier als {x-16 y-16 b-1 h-1} - das Spiel zeichnet x+16 .. x+b+16,
;# also liegt der Fels genau wie im Editor gezeichnet. Der Editor rechnet beim Oeffnen zurueck.

set map_size "512 512"

set Zone "Metall"

adaptive_sound primary cave
adaptive_sound changetheme cave

set TempRatio 0

set temp_list {
				{56	244	multi_swf_start_010_a_1	0}
				{412	244	multi_swf_start_010_a_1	1}
				{116	246	swf_hol_014_a}
				{376	246	swf_hol_014_a}
				{208	408	swf_hol_011_b}
				{276	408	swf_hol_011_b}
				{36	304	swf_hol_014_d}
				{456	304	swf_hol_014_d}
				{216	100	swf_hol_027_a}
				{280	100	swf_hol_027_a}
				{200	208	swf_hol_027_b}
				{296	208	swf_hol_027_b}
				{212	312	swf_hol_027_a}
				{284	312	swf_hol_027_a}
				{76	240	swf_gng_024_a}
				{72	268	swf_gng_023_a}
				{52	256	swf_gng_021_a}
				{100	260	swf_gng_022_a}
				{432	240	swf_gng_024_a}
				{428	268	swf_gng_023_a}
				{408	256	swf_gng_021_a}
				{456	260	swf_gng_022_a}
				{112	258	swf_gng_021_a}
				{136	258	swf_gng_022_a}
				{372	258	swf_gng_021_a}
				{396	258	swf_gng_022_a}
				{204	424	swf_gng_021_a}
				{236	424	swf_gng_022_a}
				{272	424	swf_gng_021_a}
				{304	424	swf_gng_022_a}
				{32	316	swf_gng_021_a}
				{56	316	swf_gng_022_a}
				{452	316	swf_gng_021_a}
				{476	316	swf_gng_022_a}
				{212	104	swf_gng_021_a}
				{232	104	swf_gng_022_a}
				{276	104	swf_gng_021_a}
				{296	104	swf_gng_022_a}
				{196	212	swf_gng_021_a}
				{216	212	swf_gng_022_a}
				{292	212	swf_gng_021_a}
				{312	212	swf_gng_022_a}
				{208	316	swf_gng_021_a}
				{228	316	swf_gng_022_a}
				{280	316	swf_gng_021_a}
				{300	316	swf_gng_022_a}
				{mat {0 -12 -12 503 7} {0 -12 484 503 7} {0 -12 -4 7 487} {0 484 -4 7 487} {0 236 -8 7 495} }
				}

;# Friedenswand (Mod pt_wall): Minuten Spielzeit, dann werden diese Fels-Rechtecke (stehen auch oben in mat) grabbare Erde.
;# Werte wie in mat umgerechnet (Fels-Versatz ausgeglichen, siehe oben). Ohne den Mod bleibt die Wand fester Fels.
set dre_ptwall {60 {{236 -8 7 495}}}

;# Objekte (Mod mp_karten erzeugt sie beim Host und setzt sie auf den Boden): {Klasse x y Besitzer ?Inhalt?}
set dre_objekte {
	{Schatztonne 126.5 256.5 -1 Heiltrank}
	{Schatztonne 386.5 256.5 -1 Heiltrank}
	{Schatztonne 222.5 420.5 -1 Kristall}
	{Schatztonne 289.5 420.5 -1 Kristall}
	{Schatztonne 224.5 106.5 -1 Eisen}
	{Schatztonne 287.5 106.5 -1 Eisen}
}

;# Mod starter_karten: Teams auf dieselbe Seite (links/rechts der Friedenswand)
set dre_seiten 1
