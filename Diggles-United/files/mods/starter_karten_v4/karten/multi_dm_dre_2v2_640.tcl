// 4P_2v2_640

;# Erstellt mit dem Diggles-RE-Karteneditor (eigene Karte)

;# Fels-Versatz ausgeglichen (Editor-Option)
;# mat und dre_ptwall: Editor-Lage {x y b h} steht hier als {x-16 y-16 b-1 h-1} - das Spiel zeichnet x+16 .. x+b+16,
;# also liegt der Fels genau wie im Editor gezeichnet. Der Editor rechnet beim Oeffnen zurueck.

set map_size "640 640"

set Zone "Urwald"

adaptive_sound primary cave
adaptive_sound changetheme cave

set TempRatio 0

set temp_list {
				{56	200	multi_urw_start_010_a_0	0}
				{540	200	multi_urw_start_010_a_0	1}
				{56	412	multi_urw_start_010_a_0	2}
				{540	412	multi_urw_start_010_a_0	3}
				{116	202	urw_hol_001_a}
				{504	202	urw_hol_001_a}
				{116	414	urw_hol_001_a}
				{504	414	urw_hol_001_a}
				{68	572	urw_hol_022_b}
				{548	572	urw_hol_022_b}
				{48	536	urw_hol_019_e}
				{568	536	urw_hol_019_e}
				{180	460	urw_hol_011_c}
				{432	460	urw_hol_011_c}
				{28	140	urw_hol_019_a}
				{588	140	urw_hol_019_a}
				{76	508	urw_hol_022_c}
				{540	508	urw_hol_022_c}
				{164	584	urw_hol_011_a}
				{448	584	urw_hol_011_a}
				{140	36	urw_hol_005_a}
				{484	36	urw_hol_005_a}
				{108	516	urw_hol_011_a}
				{504	516	urw_hol_011_a}
				{76	196	urw_gng_024_a}
				{72	224	urw_gng_023_b}
				{52	212	urw_gng_021_a}
				{100	216	urw_gng_022_a}
				{560	196	urw_gng_024_a}
				{556	224	urw_gng_023_b}
				{536	212	urw_gng_021_a}
				{584	216	urw_gng_022_a}
				{76	408	urw_gng_024_a}
				{72	436	urw_gng_023_b}
				{52	424	urw_gng_021_a}
				{100	428	urw_gng_022_a}
				{560	408	urw_gng_024_a}
				{556	436	urw_gng_023_b}
				{536	424	urw_gng_021_a}
				{584	428	urw_gng_022_a}
				{112	206	urw_gng_021_a}
				{136	206	urw_gng_022_a}
				{500	206	urw_gng_021_a}
				{524	206	urw_gng_022_a}
				{112	418	urw_gng_021_a}
				{136	418	urw_gng_022_a}
				{500	418	urw_gng_021_a}
				{524	418	urw_gng_022_a}
				{92	576	urw_gng_022_a}
				{572	576	urw_gng_022_a}
				{44	552	urw_gng_021_a}
				{72	552	urw_gng_022_a}
				{564	552	urw_gng_021_a}
				{592	552	urw_gng_022_a}
				{176	476	urw_gng_021_a}
				{208	476	urw_gng_022_a}
				{428	476	urw_gng_021_a}
				{460	476	urw_gng_022_a}
				{24	156	urw_gng_021_a}
				{52	156	urw_gng_022_a}
				{584	156	urw_gng_021_a}
				{612	156	urw_gng_022_a}
				{100	512	urw_gng_022_a}
				{564	512	urw_gng_022_a}
				{160	600	urw_gng_021_a}
				{192	600	urw_gng_022_a}
				{444	600	urw_gng_021_a}
				{476	600	urw_gng_022_a}
				{136	40	urw_gng_021_a}
				{156	40	urw_gng_022_a}
				{480	40	urw_gng_021_a}
				{500	40	urw_gng_022_a}
				{104	532	urw_gng_021_a}
				{136	532	urw_gng_022_a}
				{500	532	urw_gng_021_a}
				{532	532	urw_gng_022_a}
				{mat {0 -12 -12 631 7} {0 -12 612 631 7} {0 -12 -4 7 615} {0 612 -4 7 615} {0 300 -8 7 623} }
				}

;# Friedenswand (Mod pt_wall): Minuten Spielzeit, dann werden diese Fels-Rechtecke (stehen auch oben in mat) grabbare Erde.
;# Werte wie in mat umgerechnet (Fels-Versatz ausgeglichen, siehe oben). Ohne den Mod bleibt die Wand fester Fels.
set dre_ptwall {60 {{300 -8 7 623}}}

;# Objekte (Mod mp_karten erzeugt sie beim Host und setzt sie auf den Boden): {Klasse x y Besitzer ?Inhalt?}
set dre_objekte {
	{Schatztonne 126.5 206.5 -1 Heiltrank}
	{Schatztonne 514.5 206.5 -1 Heiltrank}
	{Schatztonne 126.5 418.5 -1 Heiltrank}
	{Schatztonne 514.5 418.5 -1 Heiltrank}
	{Schatztonne 80.5 578.5 -1 Kristall}
	{Schatztonne 559.5 578.5 -1 Kristall}
	{Schatztonne 60.5 548.5 -1 Gold}
	{Schatztonne 579.5 548.5 -1 Gold}
	{Schatztonne 194.5 472.5 -1 Eisen}
	{Schatztonne 445.5 472.5 -1 Eisen}
	{Schatztonne 40.5 152.5 -1 Kristall}
	{Schatztonne 599.5 152.5 -1 Kristall}
}

;# Mod starter_karten: Teams auf dieselbe Seite (links/rechts der Friedenswand)
set dre_seiten 1
