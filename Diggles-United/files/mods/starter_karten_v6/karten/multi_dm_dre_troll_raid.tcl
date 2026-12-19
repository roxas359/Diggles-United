// 4P_Troll_Raid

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
				{232	268	lava_unq_troll_004}
				{180	272	swf_unq_troll_002_a}
				{148	276	urw_unq_troll_014_a}
				{116	276	urw_unq_troll_012_a}
				{64	268	multi_kris_start_010_a_2	0}
				{16	268	kris_hol_038_a}
				{348	268	lava_unq_troll_004_dres}
				{408	272	swf_unq_troll_002_a_dres}
				{460	276	urw_unq_troll_014_a_dres}
				{492	276	urw_unq_troll_012_a_dres}
				{527	268	multi_kris_start_010_dres_2	1}
				{579	268	kris_hol_038_a_dres}
				{232	348	lava_unq_troll_004}
				{180	352	swf_unq_troll_002_a}
				{148	356	urw_unq_troll_014_a}
				{116	356	urw_unq_troll_012_a}
				{64	348	multi_kris_start_010_a_2	2}
				{16	348	kris_hol_038_a}
				{348	348	lava_unq_troll_004_dres}
				{408	352	swf_unq_troll_002_a_dres}
				{460	356	urw_unq_troll_014_a_dres}
				{492	356	urw_unq_troll_012_a_dres}
				{527	348	multi_kris_start_010_dres_2	3}
				{579	348	kris_hol_038_a_dres}
				{296	256	lava_unq_troll_006_a}
				{296	336	lava_unq_troll_006_a}
				{228	284	urw_gng_021_a}
				{284	280	urw_gng_022_a}
				{176	284	urw_gng_021_a}
				{224	284	urw_gng_022_a}
				{144	284	urw_gng_021_a}
				{172	284	urw_gng_022_a}
				{112	284	urw_gng_021_a}
				{140	284	urw_gng_022_a}
				{84	264	urw_gng_024_a}
				{80	292	urw_gng_023_b}
				{60	280	urw_gng_021_a}
				{108	284	urw_gng_022_a}
				{12	280	urw_gng_021_a}
				{56	280	urw_gng_022_a}
				{400	284	urw_gng_022_a}
				{344	280	urw_gng_021_a}
				{452	284	urw_gng_022_a}
				{404	284	urw_gng_021_a}
				{484	284	urw_gng_022_a}
				{456	284	urw_gng_021_a}
				{516	284	urw_gng_022_a}
				{488	284	urw_gng_021_a}
				{548	264	urw_gng_024_a}
				{552	292	urw_gng_023_b}
				{571	280	urw_gng_022_a}
				{523	284	urw_gng_021_a}
				{619	280	urw_gng_022_a}
				{575	280	urw_gng_021_a}
				{228	364	urw_gng_021_a}
				{284	360	urw_gng_022_a}
				{176	364	urw_gng_021_a}
				{224	364	urw_gng_022_a}
				{144	364	urw_gng_021_a}
				{172	364	urw_gng_022_a}
				{112	364	urw_gng_021_a}
				{140	364	urw_gng_022_a}
				{84	344	urw_gng_024_a}
				{80	372	urw_gng_023_b}
				{60	360	urw_gng_021_a}
				{108	364	urw_gng_022_a}
				{12	360	urw_gng_021_a}
				{56	360	urw_gng_022_a}
				{400	364	urw_gng_022_a}
				{344	360	urw_gng_021_a}
				{452	364	urw_gng_022_a}
				{404	364	urw_gng_021_a}
				{484	364	urw_gng_022_a}
				{456	364	urw_gng_021_a}
				{516	364	urw_gng_022_a}
				{488	364	urw_gng_021_a}
				{548	344	urw_gng_024_a}
				{552	372	urw_gng_023_b}
				{571	360	urw_gng_022_a}
				{523	364	urw_gng_021_a}
				{619	360	urw_gng_022_a}
				{575	360	urw_gng_021_a}
				{292	280	urw_gng_021_a}
				{340	280	urw_gng_022_a}
				{292	360	urw_gng_021_a}
				{340	360	urw_gng_022_a}
				{mat {0 -12 -12 631 7} {0 -12 -4 7 615} {0 612 -4 7 615} {0 -12 612 631 7} {0 300 -8 3 247} {0 300 268 3 55} {0 300 348 3 267} }
				}

;# Friedenswand (Mod pt_wall): Minuten Spielzeit, dann werden diese Fels-Rechtecke (stehen auch oben in mat) grabbare Erde.
;# Werte wie in mat umgerechnet (Fels-Versatz ausgeglichen, siehe oben). Ohne den Mod bleibt die Wand fester Fels.
set dre_ptwall {120 {{300 -8 3 247} {300 268 3 55} {300 348 3 267}}}

;# Baustein-Aenderungen (Mod baustein_aend): {baustein x y aktion klasse ox oy ?wert?} - ox/oy = Lage im Baustein;
;# del = loeschen, mov = verschieben nach {ox oy}, info = Editor_Set_Info, neu = zusaetzlich {z drehung besitzer physik info}
set dre_bs_aend {
	{lava_unq_troll_004 232 268 neu Schatztonne 38.5 14.5 {9.11 {0 0 0} -1 false {}}}
	{lava_unq_troll_004 232 268 neu Amulett_2 38.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_004 232 268 neu Schatzbuch 14.75 14.5 {9.01 {0 0 0} -1 false {{exp_F_Twohanded 0.15}}}}
	{swf_unq_troll_002_a 180 272 del Eisenerz 5.365 14.5}
	{swf_unq_troll_002_a 180 272 del Eisenerz 5.365 14.5}
	{swf_unq_troll_002_a 180 272 del Eisenerz 5.365 14.5}
	{swf_unq_troll_002_a 180 272 neu PfeilUndBogen 5.372 14.5 {3.06 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a 180 272 del Golderz 20.34 14.5}
	{swf_unq_troll_002_a 180 272 neu Schild_unq_1 20.343 14.5 {8.36 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a 180 272 del Grillhamster 29.576 10.5}
	{swf_unq_troll_002_a 180 272 neu Eisen 29.575 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a 180 272 neu Eisen 29.575 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a 180 272 neu Eisen 29.575 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a 180 272 neu Eisen 29.575 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a 180 272 neu Eisen 29.575 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a 180 272 neu Eisen 29.575 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{urw_unq_troll_014_a 148 276 del Grillhamster 9.012 10.5}
	{urw_unq_troll_014_a 148 276 del Grillhamster 9.012 10.5}
	{urw_unq_troll_014_a 148 276 del Grillhamster 9.012 10.5}
	{urw_unq_troll_014_a 148 276 neu Axt_2 9.024 10.468 {13.84 {0 0 0} -1 true {{lock 1}}}}
	{urw_unq_troll_014_a 148 276 neu Steinschleuder 10.2 10.5 {14.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 268 del Grillhamster 38.5 18.5}
	{multi_kris_start_010_a_2 64 268 del Grillhamster 38.5 18.5}
	{multi_kris_start_010_a_2 64 268 del Grillhamster 38.5 18.5}
	{multi_kris_start_010_a_2 64 268 neu Grillhamster 38.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 268 neu Grillhamster 38.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 268 neu Grillhamster 38.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 268 neu Grillhamster 38.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 268 neu Grillhamster 38.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 268 neu Grillhamster 38.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 268 neu Grillhamster 38.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 268 neu Grillhamster 38.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 268 mov Raupe 29.5 18.5 {30.25 18.5}}
	{multi_kris_start_010_a_2 64 268 neu Pilz 29.5 18.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a 16 268 neu Pilz 28.5 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a 16 268 neu Pilz 27.5 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a 16 268 neu Pilz 26.5 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a 16 268 neu Pilz 14.5 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a 16 268 neu Pilz 15.75 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a 16 268 neu Schatztonne 10.5 14.5 {9.11 {0 0 0} -1 false {}}}
	{kris_hol_038_a 16 268 neu Schatztonne 9.5 14.5 {9.11 {0 0 0} -1 false {}}}
	{kris_hol_038_a 16 268 neu Keule 9.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a 16 268 neu Keule 9.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a 16 268 neu Keule 9.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a 16 268 neu Kristallstrahl 10.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a 16 268 neu Kristallstrahl 10.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a 16 268 neu Kristallstrahl 10.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a 16 268 del Pilzstamm 16.5 14.5}
	{kris_hol_038_a 16 268 del Pilzstamm 16.5 14.5}
	{kris_hol_038_a 16 268 del Pilzstamm 16.5 14.5}
	{kris_hol_038_a 16 268 neu Schild_1 16.5 14.5 {5.01 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a 16 268 neu Schild_1 16.5 14.5 {5.01 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a 16 268 neu Schild_1 16.5 14.5 {5.01 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_004_dres 348 268 neu Schatztonne 13.5 14.5 {9.11 {0 0 0} -1 false {}}}
	{lava_unq_troll_004_dres 348 268 neu Amulett_2 13.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_004_dres 348 268 neu Schatzbuch 37.25 14.5 {9.01 {0 0 0} -1 false {{exp_F_Twohanded 0.15}}}}
	{swf_unq_troll_002_a_dres 408 272 del Eisenerz 38.635 14.5}
	{swf_unq_troll_002_a_dres 408 272 del Eisenerz 38.635 14.5}
	{swf_unq_troll_002_a_dres 408 272 del Eisenerz 38.635 14.5}
	{swf_unq_troll_002_a_dres 408 272 neu PfeilUndBogen 38.628 14.5 {3.06 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a_dres 408 272 del Golderz 23.66 14.5}
	{swf_unq_troll_002_a_dres 408 272 neu Schild_unq_1 23.657 14.5 {8.36 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a_dres 408 272 del Grillhamster 14.424 10.5}
	{swf_unq_troll_002_a_dres 408 272 neu Eisen 14.425 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a_dres 408 272 neu Eisen 14.425 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a_dres 408 272 neu Eisen 14.425 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a_dres 408 272 neu Eisen 14.425 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a_dres 408 272 neu Eisen 14.425 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a_dres 408 272 neu Eisen 14.425 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{urw_unq_troll_014_a_dres 460 276 del Grillhamster 14.988 10.5}
	{urw_unq_troll_014_a_dres 460 276 del Grillhamster 14.988 10.5}
	{urw_unq_troll_014_a_dres 460 276 del Grillhamster 14.988 10.5}
	{urw_unq_troll_014_a_dres 460 276 neu Axt_2 14.976 10.468 {13.84 {0 0 0} -1 true {{lock 1}}}}
	{urw_unq_troll_014_a_dres 460 276 neu Steinschleuder 13.8 10.5 {14.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 268 del Grillhamster 5.5 18.5}
	{multi_kris_start_010_dres_2 527 268 del Grillhamster 5.5 18.5}
	{multi_kris_start_010_dres_2 527 268 del Grillhamster 5.5 18.5}
	{multi_kris_start_010_dres_2 527 268 neu Grillhamster 5.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 268 neu Grillhamster 5.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 268 neu Grillhamster 5.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 268 neu Grillhamster 5.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 268 neu Grillhamster 5.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 268 neu Grillhamster 5.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 268 neu Grillhamster 5.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 268 neu Grillhamster 5.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 268 mov Raupe 14.5 18.5 {13.75 18.5}}
	{multi_kris_start_010_dres_2 527 268 neu Pilz 14.5 18.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a_dres 579 268 neu Pilz 11.5 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a_dres 579 268 neu Pilz 12.5 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a_dres 579 268 neu Pilz 13.5 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a_dres 579 268 neu Pilz 25.5 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a_dres 579 268 neu Pilz 24.25 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a_dres 579 268 neu Schatztonne 29.5 14.5 {9.11 {0 0 0} -1 false {}}}
	{kris_hol_038_a_dres 579 268 neu Schatztonne 30.5 14.5 {9.11 {0 0 0} -1 false {}}}
	{kris_hol_038_a_dres 579 268 neu Keule 30.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a_dres 579 268 neu Keule 30.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a_dres 579 268 neu Keule 30.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a_dres 579 268 neu Kristallstrahl 29.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a_dres 579 268 neu Kristallstrahl 29.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a_dres 579 268 neu Kristallstrahl 29.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a_dres 579 268 del Pilzstamm 23.5 14.5}
	{kris_hol_038_a_dres 579 268 del Pilzstamm 23.5 14.5}
	{kris_hol_038_a_dres 579 268 del Pilzstamm 23.5 14.5}
	{kris_hol_038_a_dres 579 268 neu Schild_1 23.5 14.5 {5.01 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a_dres 579 268 neu Schild_1 23.5 14.5 {5.01 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a_dres 579 268 neu Schild_1 23.5 14.5 {5.01 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_004 232 348 neu Schatztonne 38.5 14.5 {9.11 {0 0 0} -1 false {}}}
	{lava_unq_troll_004 232 348 neu Amulett_2 38.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_004 232 348 neu Schatzbuch 14.75 14.5 {9.01 {0 0 0} -1 false {{exp_F_Twohanded 0.15}}}}
	{swf_unq_troll_002_a 180 352 del Eisenerz 5.365 14.5}
	{swf_unq_troll_002_a 180 352 del Eisenerz 5.365 14.5}
	{swf_unq_troll_002_a 180 352 del Eisenerz 5.365 14.5}
	{swf_unq_troll_002_a 180 352 neu PfeilUndBogen 5.372 14.5 {3.06 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a 180 352 del Golderz 20.34 14.5}
	{swf_unq_troll_002_a 180 352 neu Schild_unq_1 20.343 14.5 {8.36 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a 180 352 del Grillhamster 29.576 10.5}
	{swf_unq_troll_002_a 180 352 neu Eisen 29.575 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a 180 352 neu Eisen 29.575 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a 180 352 neu Eisen 29.575 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a 180 352 neu Eisen 29.575 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a 180 352 neu Eisen 29.575 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a 180 352 neu Eisen 29.575 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{urw_unq_troll_014_a 148 356 del Grillhamster 9.012 10.5}
	{urw_unq_troll_014_a 148 356 del Grillhamster 9.012 10.5}
	{urw_unq_troll_014_a 148 356 del Grillhamster 9.012 10.5}
	{urw_unq_troll_014_a 148 356 neu Axt_2 9.024 10.468 {13.84 {0 0 0} -1 true {{lock 1}}}}
	{urw_unq_troll_014_a 148 356 neu Steinschleuder 10.2 10.5 {14.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 348 del Grillhamster 38.5 18.5}
	{multi_kris_start_010_a_2 64 348 del Grillhamster 38.5 18.5}
	{multi_kris_start_010_a_2 64 348 del Grillhamster 38.5 18.5}
	{multi_kris_start_010_a_2 64 348 neu Grillhamster 38.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 348 neu Grillhamster 38.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 348 neu Grillhamster 38.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 348 neu Grillhamster 38.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 348 neu Grillhamster 38.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 348 neu Grillhamster 38.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 348 neu Grillhamster 38.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 348 neu Grillhamster 38.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_a_2 64 348 mov Raupe 29.5 18.5 {30.25 18.5}}
	{multi_kris_start_010_a_2 64 348 neu Pilz 29.5 18.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a 16 348 neu Pilz 28.5 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a 16 348 neu Pilz 27.5 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a 16 348 neu Pilz 26.5 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a 16 348 neu Pilz 14.5 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a 16 348 neu Pilz 15.75 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a 16 348 neu Schatztonne 10.5 14.5 {9.11 {0 0 0} -1 false {}}}
	{kris_hol_038_a 16 348 neu Schatztonne 9.5 14.5 {9.11 {0 0 0} -1 false {}}}
	{kris_hol_038_a 16 348 neu Keule 9.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a 16 348 neu Keule 9.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a 16 348 neu Keule 9.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a 16 348 neu Kristallstrahl 10.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a 16 348 neu Kristallstrahl 10.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a 16 348 neu Kristallstrahl 10.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a 16 348 del Pilzstamm 16.5 14.5}
	{kris_hol_038_a 16 348 del Pilzstamm 16.5 14.5}
	{kris_hol_038_a 16 348 del Pilzstamm 16.5 14.5}
	{kris_hol_038_a 16 348 neu Schild_1 16.5 14.5 {5.01 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a 16 348 neu Schild_1 16.5 14.5 {5.01 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a 16 348 neu Schild_1 16.5 14.5 {5.01 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_004_dres 348 348 neu Schatztonne 13.5 14.5 {9.11 {0 0 0} -1 false {}}}
	{lava_unq_troll_004_dres 348 348 neu Amulett_2 13.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_004_dres 348 348 neu Schatzbuch 37.25 14.5 {9.01 {0 0 0} -1 false {{exp_F_Twohanded 0.15}}}}
	{swf_unq_troll_002_a_dres 408 352 del Eisenerz 38.635 14.5}
	{swf_unq_troll_002_a_dres 408 352 del Eisenerz 38.635 14.5}
	{swf_unq_troll_002_a_dres 408 352 del Eisenerz 38.635 14.5}
	{swf_unq_troll_002_a_dres 408 352 neu PfeilUndBogen 38.628 14.5 {3.06 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a_dres 408 352 del Golderz 23.66 14.5}
	{swf_unq_troll_002_a_dres 408 352 neu Schild_unq_1 23.657 14.5 {8.36 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a_dres 408 352 del Grillhamster 14.424 10.5}
	{swf_unq_troll_002_a_dres 408 352 neu Eisen 14.425 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a_dres 408 352 neu Eisen 14.425 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a_dres 408 352 neu Eisen 14.425 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a_dres 408 352 neu Eisen 14.425 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a_dres 408 352 neu Eisen 14.425 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{swf_unq_troll_002_a_dres 408 352 neu Eisen 14.425 10.5 {9.56 {0 0 0} -1 true {{lock 1}}}}
	{urw_unq_troll_014_a_dres 460 356 del Grillhamster 14.988 10.5}
	{urw_unq_troll_014_a_dres 460 356 del Grillhamster 14.988 10.5}
	{urw_unq_troll_014_a_dres 460 356 del Grillhamster 14.988 10.5}
	{urw_unq_troll_014_a_dres 460 356 neu Axt_2 14.976 10.468 {13.84 {0 0 0} -1 true {{lock 1}}}}
	{urw_unq_troll_014_a_dres 460 356 neu Steinschleuder 13.8 10.5 {14.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 348 del Grillhamster 5.5 18.5}
	{multi_kris_start_010_dres_2 527 348 del Grillhamster 5.5 18.5}
	{multi_kris_start_010_dres_2 527 348 del Grillhamster 5.5 18.5}
	{multi_kris_start_010_dres_2 527 348 neu Grillhamster 5.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 348 neu Grillhamster 5.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 348 neu Grillhamster 5.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 348 neu Grillhamster 5.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 348 neu Grillhamster 5.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 348 neu Grillhamster 5.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 348 neu Grillhamster 5.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 348 neu Grillhamster 5.5 18.5 {7.01 {0 0 0} -1 true {{lock 1}}}}
	{multi_kris_start_010_dres_2 527 348 mov Raupe 14.5 18.5 {13.75 18.5}}
	{multi_kris_start_010_dres_2 527 348 neu Pilz 14.5 18.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a_dres 579 348 neu Pilz 11.5 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a_dres 579 348 neu Pilz 12.5 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a_dres 579 348 neu Pilz 13.5 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a_dres 579 348 neu Pilz 25.5 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a_dres 579 348 neu Pilz 24.25 14.5 {12.52 {0 0 0} -1 true {{age 3}}}}
	{kris_hol_038_a_dres 579 348 neu Schatztonne 29.5 14.5 {9.11 {0 0 0} -1 false {}}}
	{kris_hol_038_a_dres 579 348 neu Schatztonne 30.5 14.5 {9.11 {0 0 0} -1 false {}}}
	{kris_hol_038_a_dres 579 348 neu Keule 30.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a_dres 579 348 neu Keule 30.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a_dres 579 348 neu Keule 30.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a_dres 579 348 neu Kristallstrahl 29.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a_dres 579 348 neu Kristallstrahl 29.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a_dres 579 348 neu Kristallstrahl 29.5 14.5 {9.11 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a_dres 579 348 del Pilzstamm 23.5 14.5}
	{kris_hol_038_a_dres 579 348 del Pilzstamm 23.5 14.5}
	{kris_hol_038_a_dres 579 348 del Pilzstamm 23.5 14.5}
	{kris_hol_038_a_dres 579 348 neu Schild_1 23.5 14.5 {5.01 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a_dres 579 348 neu Schild_1 23.5 14.5 {5.01 {0 0 0} -1 true {{lock 1}}}}
	{kris_hol_038_a_dres 579 348 neu Schild_1 23.5 14.5 {5.01 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_006_a 296 256 del Buechse 37.5 26.5}
	{lava_unq_troll_006_a 296 256 del Grillhamster 21.471 13.5}
	{lava_unq_troll_006_a 296 256 del Grillhamster 21.471 13.5}
	{lava_unq_troll_006_a 296 256 del Grillhamster 21.471 13.5}
	{lava_unq_troll_006_a 296 256 del Grillhamster 21.471 13.5}
	{lava_unq_troll_006_a 296 256 del Grillhamster 21.471 13.5}
	{lava_unq_troll_006_a 296 256 neu Buechse 21.458 13.5 {5.12 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_006_a 296 256 del Schatzbuch 19.123 9.5}
	{lava_unq_troll_006_a 296 256 neu Unverwundbarkeitstrank 19.132 9.5 {5.12 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_006_a 296 256 del Kristallerz 10.027 17.5}
	{lava_unq_troll_006_a 296 256 del Kristallerz 10.027 17.5}
	{lava_unq_troll_006_a 296 256 del Kristallerz 10.027 17.5}
	{lava_unq_troll_006_a 296 256 del Kristallerz 10.027 17.5}
	{lava_unq_troll_006_a 296 256 del Kristallerz 10.027 17.5}
	{lava_unq_troll_006_a 296 256 neu Kristallschild 9.999 17.5 {4.72 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_006_a 296 256 neu Kristallschild 9.999 17.5 {4.72 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_006_a 296 256 del Schatzbuch 18.118 9.5}
	{lava_unq_troll_006_a 296 256 neu Hoverboard 18.121 9.5 {3.02 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_006_a 296 256 neu Hoverboard 18.121 9.5 {3.02 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_006_a 296 256 del Gold 18.265 9.5}
	{lava_unq_troll_006_a 296 256 del Gold 18.265 9.5}
	{lava_unq_troll_006_a 296 256 neu Jungbrunnentrank 18.253 9.5 {6.52 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_006_a 296 256 neu Jungbrunnentrank 18.253 9.5 {6.52 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_006_a 296 336 del Buechse 37.5 26.5}
	{lava_unq_troll_006_a 296 336 del Grillhamster 21.471 13.5}
	{lava_unq_troll_006_a 296 336 del Grillhamster 21.471 13.5}
	{lava_unq_troll_006_a 296 336 del Grillhamster 21.471 13.5}
	{lava_unq_troll_006_a 296 336 del Grillhamster 21.471 13.5}
	{lava_unq_troll_006_a 296 336 del Grillhamster 21.471 13.5}
	{lava_unq_troll_006_a 296 336 neu Buechse 21.458 13.5 {5.12 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_006_a 296 336 del Schatzbuch 19.123 9.5}
	{lava_unq_troll_006_a 296 336 neu Unverwundbarkeitstrank 19.132 9.5 {5.12 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_006_a 296 336 del Kristallerz 10.027 17.5}
	{lava_unq_troll_006_a 296 336 del Kristallerz 10.027 17.5}
	{lava_unq_troll_006_a 296 336 del Kristallerz 10.027 17.5}
	{lava_unq_troll_006_a 296 336 del Kristallerz 10.027 17.5}
	{lava_unq_troll_006_a 296 336 del Kristallerz 10.027 17.5}
	{lava_unq_troll_006_a 296 336 neu Kristallschild 9.999 17.5 {4.72 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_006_a 296 336 neu Kristallschild 9.999 17.5 {4.72 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_006_a 296 336 del Schatzbuch 18.118 9.5}
	{lava_unq_troll_006_a 296 336 neu Hoverboard 18.121 9.5 {3.02 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_006_a 296 336 neu Hoverboard 18.121 9.5 {3.02 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_006_a 296 336 del Gold 18.265 9.5}
	{lava_unq_troll_006_a 296 336 del Gold 18.265 9.5}
	{lava_unq_troll_006_a 296 336 neu Jungbrunnentrank 18.253 9.5 {6.52 {0 0 0} -1 true {{lock 1}}}}
	{lava_unq_troll_006_a 296 336 neu Jungbrunnentrank 18.253 9.5 {6.52 {0 0 0} -1 true {{lock 1}}}}
}

;# Schonzone um die Startbasen (Mod DreSchonzone): Umkreis in Feldern, 0 = aus - gilt statt der Einstellung im Modmanager
set dre_schonzone 0
