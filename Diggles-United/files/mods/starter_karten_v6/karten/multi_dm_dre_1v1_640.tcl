// 2P_1v1_640

;# Erstellt mit dem Diggles-RE-Karteneditor (eigene Karte)

;# Fels-Versatz ausgeglichen (Editor-Option)
;# mat und dre_ptwall: Editor-Lage {x y b h} steht hier als {x-16 y-16 b-1 h-1} - das Spiel zeichnet x+16 .. x+b+16,
;# also liegt der Fels genau wie im Editor gezeichnet. Der Editor rechnet beim Oeffnen zurueck.

set map_size "640 640"

set Zone "Kristall"

adaptive_sound primary cave
adaptive_sound changetheme cave

set TempRatio 0

set temp_list {
				{56	308	multi_kris_start_010_a_2	0}
				{540	308	multi_kris_start_010_a_2	1}
				{116	312	kris_hol_012_a}
				{500	312	kris_hol_012_a}
				{228	244	kris_hol_017_a}
				{388	244	kris_hol_017_a}
				{80	112	kris_hol_014_a}
				{540	112	kris_hol_014_a}
				{236	540	kris_hol_017_cut_a}
				{380	540	kris_hol_017_cut_a}
				{136	248	kris_hol_011_a}
				{476	248	kris_hol_011_a}
				{36	448	kris_hol_027_a}
				{588	448	kris_hol_027_a}
				{80	184	kris_hol_011_a}
				{532	184	kris_hol_011_a}
				{252	304	kris_hol_012_b}
				{364	304	kris_hol_012_b}
				{76	304	kris_gng_024_a}
				{72	332	kris_gng_023_a}
				{52	320	kris_gng_021_a}
				{100	324	kris_gng_022_a}
				{560	304	kris_gng_024_a}
				{556	332	kris_gng_023_a}
				{536	320	kris_gng_021_a}
				{584	324	kris_gng_022_a}
				{112	324	kris_gng_021_a}
				{140	324	kris_gng_022_a}
				{496	324	kris_gng_021_a}
				{524	324	kris_gng_022_a}
				{224	260	kris_gng_021_a}
				{252	260	kris_gng_022_a}
				{384	260	kris_gng_021_a}
				{412	260	kris_gng_022_a}
				{76	124	kris_gng_021_a}
				{100	124	kris_gng_022_a}
				{536	124	kris_gng_021_a}
				{560	124	kris_gng_022_a}
				{232	556	kris_gng_021_a}
				{260	556	kris_gng_022_a}
				{376	556	kris_gng_021_a}
				{404	556	kris_gng_022_a}
				{132	264	kris_gng_021_a}
				{164	264	kris_gng_022_a}
				{472	264	kris_gng_021_a}
				{504	264	kris_gng_022_a}
				{32	452	kris_gng_021_a}
				{52	452	kris_gng_022_a}
				{584	452	kris_gng_021_a}
				{604	452	kris_gng_022_a}
				{76	200	kris_gng_021_a}
				{108	200	kris_gng_022_a}
				{528	200	kris_gng_021_a}
				{560	200	kris_gng_022_a}
				{248	316	kris_gng_021_a}
				{276	316	kris_gng_022_a}
				{360	316	kris_gng_021_a}
				{388	316	kris_gng_022_a}
				{mat {0 -12 -12 631 7} {0 -12 612 631 7} {0 -12 -4 7 615} {0 612 -4 7 615} {0 300 -8 7 623} }
				}

;# Friedenswand (Mod pt_wall): Minuten Spielzeit, dann werden diese Fels-Rechtecke (stehen auch oben in mat) grabbare Erde.
;# Werte wie in mat umgerechnet (Fels-Versatz ausgeglichen, siehe oben). Ohne den Mod bleibt die Wand fester Fels.
set dre_ptwall {60 {{300 -8 7 623}}}

;# Objekte (Mod mp_karten erzeugt sie beim Host und setzt sie auf den Boden): {Klasse x y Besitzer ?Inhalt?}
set dre_objekte {
	{Schatztonne 128.5 322.5 -1 Heiltrank}
	{Schatztonne 512.5 322.5 -1 Heiltrank}
	{Schatztonne 240.5 256.5 -1 Kristall}
	{Schatztonne 399.5 256.5 -1 Kristall}
	{Schatztonne 90.5 122.5 -1 Gold}
	{Schatztonne 549.5 122.5 -1 Gold}
	{Schatztonne 248.5 552.5 -1 Eisen}
	{Schatztonne 391.5 552.5 -1 Eisen}
}

;# Mod starter_karten: Teams auf dieselbe Seite (links/rechts der Friedenswand)
set dre_seiten 1
