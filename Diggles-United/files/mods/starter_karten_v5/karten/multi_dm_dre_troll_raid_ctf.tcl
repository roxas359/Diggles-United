// 4P_Troll_Raid_CTF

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
				{240	268	lava_unq_troll_004}
				{192	272	swf_unq_troll_002_a}
				{164	276	urw_unq_troll_014_a}
				{136	276	urw_unq_troll_012_a}
				{80	268	multi_kris_start_010_a_2	0}
				{36	268	kris_hol_038_a}
				{347	268	lava_unq_troll_004_dres}
				{403	272	swf_unq_troll_002_a_dres}
				{451	276	urw_unq_troll_014_a_dres}
				{479	276	urw_unq_troll_012_a_dres}
				{515	268	multi_kris_start_010_dres_2	1}
				{563	268	kris_hol_038_a_dres}
				{240	348	lava_unq_troll_004}
				{192	352	swf_unq_troll_002_a}
				{164	356	urw_unq_troll_014_a}
				{136	356	urw_unq_troll_012_a}
				{80	348	multi_kris_start_010_a_2	2}
				{36	348	kris_hol_038_a}
				{347	348	lava_unq_troll_004_dres}
				{404	352	swf_unq_troll_002_a_dres}
				{452	356	urw_unq_troll_014_a_dres}
				{480	356	urw_unq_troll_012_a_dres}
				{515	348	multi_kris_start_010_dres_2	3}
				{564	348	kris_hol_038_a_dres}
				{296	256	lava_unq_troll_006_a}
				{296	336	lava_unq_troll_006_a}
				{236	284	urw_gng_021_a}
				{292	280	urw_gng_022_a}
				{188	284	urw_gng_021_a}
				{160	284	urw_gng_021_a}
				{132	284	urw_gng_021_a}
				{100	264	urw_gng_024_a}
				{96	292	urw_gng_023_b}
				{76	280	urw_gng_021_a}
				{124	284	urw_gng_022_a}
				{32	280	urw_gng_021_a}
				{399	284	urw_gng_022_a}
				{343	280	urw_gng_021_a}
				{447	284	urw_gng_022_a}
				{475	284	urw_gng_022_a}
				{503	284	urw_gng_022_a}
				{535	264	urw_gng_024_a}
				{539	292	urw_gng_023_b}
				{559	280	urw_gng_022_a}
				{511	284	urw_gng_021_a}
				{603	280	urw_gng_022_a}
				{236	364	urw_gng_021_a}
				{292	360	urw_gng_022_a}
				{188	364	urw_gng_021_a}
				{160	364	urw_gng_021_a}
				{132	364	urw_gng_021_a}
				{100	344	urw_gng_024_a}
				{96	372	urw_gng_023_b}
				{76	360	urw_gng_021_a}
				{124	364	urw_gng_022_a}
				{32	360	urw_gng_021_a}
				{399	364	urw_gng_022_a}
				{343	360	urw_gng_021_a}
				{448	364	urw_gng_022_a}
				{476	364	urw_gng_022_a}
				{504	364	urw_gng_022_a}
				{535	344	urw_gng_024_a}
				{539	372	urw_gng_023_b}
				{559	360	urw_gng_022_a}
				{511	364	urw_gng_021_a}
				{604	360	urw_gng_022_a}
				{mat {0 -12 -12 631 7} {0 -12 -4 7 615} {0 612 -4 7 615} {0 -12 612 631 7} {0 296 -8 3 247} {0 296 276 3 43} {0 296 356 3 259} }
				}

;# Friedenswand (Mod pt_wall): Minuten Spielzeit, dann werden diese Fels-Rechtecke (stehen auch oben in mat) grabbare Erde.
;# Werte wie in mat umgerechnet (Fels-Versatz ausgeglichen, siehe oben). Ohne den Mod bleibt die Wand fester Fels.
set dre_ptwall {120 {{296 -8 3 247} {296 276 3 43} {296 356 3 259}}}

;# Schonzone um die Startbasen (Mod DreSchonzone): Umkreis in Feldern, 0 = aus - gilt statt der Einstellung im Modmanager
set dre_schonzone 0
