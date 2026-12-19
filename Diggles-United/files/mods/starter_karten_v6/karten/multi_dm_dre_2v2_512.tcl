// 4P_2v2_512

;# Erstellt mit dem Diggles-RE-Karteneditor (eigene Karte)

;# Fels-Versatz ausgeglichen (Editor-Option)
;# mat und dre_ptwall: Editor-Lage {x y b h} steht hier als {x-16 y-16 b-1 h-1} - das Spiel zeichnet x+16 .. x+b+16,
;# also liegt der Fels genau wie im Editor gezeichnet. Der Editor rechnet beim Oeffnen zurueck.

set map_size "512 512"

set Zone "Lava"

adaptive_sound primary cave
adaptive_sound changetheme cave

set TempRatio 0

set temp_list {
				{56	156	multi_lava_start_012_a_3	0}
				{412	156	multi_lava_start_012_a_3	1}
				{56	328	multi_lava_start_012_a_3	2}
				{412	328	multi_lava_start_012_a_3	3}
				{116	160	lava_hol_012_cut_a}
				{372	160	lava_hol_012_cut_a}
				{116	332	lava_hol_012_cut_a}
				{372	332	lava_hol_012_cut_a}
				{156	204	lava_hol_023_cut_a}
				{332	204	lava_hol_023_cut_a}
				{200	256	lava_hol_014_cut_a}
				{292	256	lava_hol_014_cut_a}
				{152	252	lava_hol_023_cut_a}
				{336	252	lava_hol_023_cut_a}
				{32	260	lava_hol_017_cut_a}
				{456	260	lava_hol_017_cut_a}
				{128	276	lava_hol_024_a}
				{360	276	lava_hol_024_a}
				{88	464	lava_hol_012_cut_a}
				{400	464	lava_hol_012_cut_a}
				{76	152	lava_gng_024_a}
				{76	180	lava_gng_023_a}
				{52	172	lava_gng_021_a}
				{100	172	lava_gng_022_a}
				{432	152	lava_gng_024_a}
				{432	180	lava_gng_023_a}
				{408	172	lava_gng_021_a}
				{456	172	lava_gng_022_a}
				{76	324	lava_gng_024_a}
				{76	352	lava_gng_023_a}
				{52	344	lava_gng_021_a}
				{100	344	lava_gng_022_a}
				{432	324	lava_gng_024_a}
				{432	352	lava_gng_023_a}
				{408	344	lava_gng_021_a}
				{456	344	lava_gng_022_a}
				{112	172	lava_gng_021_a}
				{140	172	lava_gng_022_a}
				{368	172	lava_gng_021_a}
				{396	172	lava_gng_022_a}
				{112	344	lava_gng_021_a}
				{140	344	lava_gng_022_a}
				{368	344	lava_gng_021_a}
				{396	344	lava_gng_022_a}
				{152	212	lava_gng_021_a}
				{180	212	lava_gng_022_a}
				{328	212	lava_gng_021_a}
				{356	212	lava_gng_022_a}
				{196	268	lava_gng_021_a}
				{220	268	lava_gng_022_a}
				{288	268	lava_gng_021_a}
				{312	268	lava_gng_022_a}
				{148	260	lava_gng_021_a}
				{176	260	lava_gng_022_a}
				{332	260	lava_gng_021_a}
				{360	260	lava_gng_022_a}
				{28	276	lava_gng_021_a}
				{56	276	lava_gng_022_a}
				{452	276	lava_gng_021_a}
				{480	276	lava_gng_022_a}
				{152	284	lava_gng_022_a}
				{384	284	lava_gng_022_a}
				{84	476	lava_gng_021_a}
				{112	476	lava_gng_022_a}
				{396	476	lava_gng_021_a}
				{424	476	lava_gng_022_a}
				{mat {0 -12 -12 503 7} {0 -12 484 503 7} {0 -12 -4 7 487} {0 484 -4 7 487} {0 236 -8 7 495} }
				}

;# Friedenswand (Mod pt_wall): Minuten Spielzeit, dann werden diese Fels-Rechtecke (stehen auch oben in mat) grabbare Erde.
;# Werte wie in mat umgerechnet (Fels-Versatz ausgeglichen, siehe oben). Ohne den Mod bleibt die Wand fester Fels.
set dre_ptwall {60 {{236 -8 7 495}}}

;# Objekte (Mod mp_karten erzeugt sie beim Host und setzt sie auf den Boden): {Klasse x y Besitzer ?Inhalt?}
set dre_objekte {
	{Schatztonne 128.5 170.5 -1 Heiltrank}
	{Schatztonne 384.5 170.5 -1 Heiltrank}
	{Schatztonne 128.5 342.5 -1 Heiltrank}
	{Schatztonne 384.5 342.5 -1 Heiltrank}
	{Schatztonne 168.5 212.5 -1 Kristall}
	{Schatztonne 343.5 212.5 -1 Kristall}
	{Schatztonne 210.5 266.5 -1 Gold}
	{Schatztonne 301.5 266.5 -1 Gold}
	{Schatztonne 164.5 260.5 -1 Eisen}
	{Schatztonne 347.5 260.5 -1 Eisen}
	{Schatztonne 44.5 272.5 -1 Kristall}
	{Schatztonne 467.5 272.5 -1 Kristall}
}

;# Mod starter_karten: Teams auf dieselbe Seite (links/rechts der Friedenswand)
set dre_seiten 1
