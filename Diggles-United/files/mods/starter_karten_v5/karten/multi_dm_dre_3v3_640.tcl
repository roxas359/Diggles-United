// 6P_3v3_640

;# Erstellt mit dem Diggles-RE-Karteneditor (eigene Karte)

;# Fels-Versatz ausgeglichen (Editor-Option)
;# mat und dre_ptwall: Editor-Lage {x y b h} steht hier als {x-16 y-16 b-1 h-1} - das Spiel zeichnet x+16 .. x+b+16,
;# also liegt der Fels genau wie im Editor gezeichnet. Der Editor rechnet beim Oeffnen zurueck.

set map_size "640 640"

set Zone "Metall"

adaptive_sound primary cave
adaptive_sound changetheme cave

set TempRatio 0

set temp_list {
				{56	148	multi_swf_start_010_a_1	0}
				{540	148	multi_swf_start_010_a_1	1}
				{56	308	multi_swf_start_010_a_1	2}
				{540	308	multi_swf_start_010_a_1	3}
				{56	468	multi_swf_start_010_a_1	4}
				{540	468	multi_swf_start_010_a_1	5}
				{116	150	swf_hol_014_a}
				{504	150	swf_hol_014_a}
				{116	310	swf_hol_014_a}
				{504	310	swf_hol_014_a}
				{116	470	swf_hol_014_a}
				{504	470	swf_hol_014_a}
				{220	568	swf_hol_027_d}
				{404	568	swf_hol_027_d}
				{168	384	swf_hol_027_b}
				{456	384	swf_hol_027_b}
				{104	520	swf_hol_039_a}
				{508	520	swf_hol_039_a}
				{32	64	swf_hol_014_d}
				{588	64	swf_hol_014_d}
				{44	368	swf_hol_022_a}
				{572	368	swf_hol_022_a}
				{216	384	swf_hol_014_d}
				{404	384	swf_hol_014_d}
				{156	448	swf_hol_022_a}
				{460	448	swf_hol_022_a}
				{256	484	swf_hol_042_a}
				{352	484	swf_hol_042_a}
				{184	540	swf_hol_027_c}
				{440	540	swf_hol_027_c}
				{76	144	swf_gng_024_a}
				{72	172	swf_gng_023_a}
				{52	160	swf_gng_021_a}
				{100	164	swf_gng_022_a}
				{560	144	swf_gng_024_a}
				{556	172	swf_gng_023_a}
				{536	160	swf_gng_021_a}
				{584	164	swf_gng_022_a}
				{76	304	swf_gng_024_a}
				{72	332	swf_gng_023_a}
				{52	320	swf_gng_021_a}
				{100	324	swf_gng_022_a}
				{560	304	swf_gng_024_a}
				{556	332	swf_gng_023_a}
				{536	320	swf_gng_021_a}
				{584	324	swf_gng_022_a}
				{76	464	swf_gng_024_a}
				{72	492	swf_gng_023_a}
				{52	480	swf_gng_021_a}
				{100	484	swf_gng_022_a}
				{560	464	swf_gng_024_a}
				{556	492	swf_gng_023_a}
				{536	480	swf_gng_021_a}
				{584	484	swf_gng_022_a}
				{112	162	swf_gng_021_a}
				{136	162	swf_gng_022_a}
				{500	162	swf_gng_021_a}
				{524	162	swf_gng_022_a}
				{112	322	swf_gng_021_a}
				{136	322	swf_gng_022_a}
				{500	322	swf_gng_021_a}
				{524	322	swf_gng_022_a}
				{112	482	swf_gng_021_a}
				{136	482	swf_gng_022_a}
				{500	482	swf_gng_021_a}
				{524	482	swf_gng_022_a}
				{216	572	swf_gng_021_a}
				{236	572	swf_gng_022_a}
				{400	572	swf_gng_021_a}
				{420	572	swf_gng_022_a}
				{164	388	swf_gng_021_a}
				{184	388	swf_gng_022_a}
				{452	388	swf_gng_021_a}
				{472	388	swf_gng_022_a}
				{132	528	swf_gng_022_a}
				{536	528	swf_gng_022_a}
				{28	76	swf_gng_021_a}
				{52	76	swf_gng_022_a}
				{584	76	swf_gng_021_a}
				{608	76	swf_gng_022_a}
				{68	372	swf_gng_022_a}
				{596	372	swf_gng_022_a}
				{212	396	swf_gng_021_a}
				{236	396	swf_gng_022_a}
				{400	396	swf_gng_021_a}
				{424	396	swf_gng_022_a}
				{180	452	swf_gng_022_a}
				{484	452	swf_gng_022_a}
				{252	488	swf_gng_021_a}
				{348	488	swf_gng_021_a}
				{180	544	swf_gng_021_a}
				{200	544	swf_gng_022_a}
				{436	544	swf_gng_021_a}
				{456	544	swf_gng_022_a}
				{mat {0 -12 -12 631 7} {0 -12 612 631 7} {0 -12 -4 7 615} {0 612 -4 7 615} {0 300 -8 7 623} }
				}

;# Friedenswand (Mod pt_wall): Minuten Spielzeit, dann werden diese Fels-Rechtecke (stehen auch oben in mat) grabbare Erde.
;# Werte wie in mat umgerechnet (Fels-Versatz ausgeglichen, siehe oben). Ohne den Mod bleibt die Wand fester Fels.
set dre_ptwall {60 {{300 -8 7 623}}}

;# Objekte (Mod mp_karten erzeugt sie beim Host und setzt sie auf den Boden): {Klasse x y Besitzer ?Inhalt?}
set dre_objekte {
	{Schatztonne 126.5 160.5 -1 Heiltrank}
	{Schatztonne 514.5 160.5 -1 Heiltrank}
	{Schatztonne 126.5 320.5 -1 Heiltrank}
	{Schatztonne 514.5 320.5 -1 Heiltrank}
	{Schatztonne 126.5 480.5 -1 Heiltrank}
	{Schatztonne 514.5 480.5 -1 Heiltrank}
	{Schatztonne 228.5 574.5 -1 Kristall}
	{Schatztonne 411.5 574.5 -1 Kristall}
	{Schatztonne 176.5 390.5 -1 Gold}
	{Schatztonne 463.5 390.5 -1 Gold}
	{Schatztonne 42.5 74.5 -1 Kristall}
	{Schatztonne 597.5 74.5 -1 Kristall}
}

;# Mod starter_karten: Teams auf dieselbe Seite (links/rechts der Friedenswand)
set dre_seiten 1
