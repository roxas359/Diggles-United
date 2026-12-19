// 2P_1v1_Troll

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
				{488	228	kris_unq_trollburg}
				{428	260	multi_kris_start_012_a_0	0}
				{384	264	kris_hol_038_a}
				{488	336	kris_unq_trollburg}
				{428	368	multi_kris_start_012_a_0	1}
				{380	372	kris_hol_038_a}
				{484	276	kris_gng_021_a}
				{452	256	kris_gng_024_a}
				{448	284	kris_gng_023_a}
				{424	276	kris_gng_021_a}
				{472	276	kris_gng_022_a}
				{380	276	kris_gng_021_a}
				{484	384	kris_gng_021_a}
				{452	364	kris_gng_024_a}
				{448	392	kris_gng_023_a}
				{424	384	kris_gng_021_a}
				{472	384	kris_gng_022_a}
				{376	384	kris_gng_021_a}
				{420	384	kris_gng_022_a}
				{mat {0 -12 -12 631 7} {0 -12 -4 7 615} {0 612 -4 7 615} {0 -12 612 631 7} {0 -8 300 623 7} }
				}

;# Friedenswand (Mod pt_wall): Minuten Spielzeit, dann werden diese Fels-Rechtecke (stehen auch oben in mat) grabbare Erde.
;# Werte wie in mat umgerechnet (Fels-Versatz ausgeglichen, siehe oben). Ohne den Mod bleibt die Wand fester Fels.
set dre_ptwall {30 {{-8 300 623 7}}}

;# Baustein-Aenderungen (Mod baustein_aend): {baustein x y aktion klasse ox oy ?wert?} - ox/oy = Lage im Baustein;
;# del = loeschen, mov = verschieben nach {ox oy}, info = Editor_Set_Info, neu = zusaetzlich {z drehung besitzer physik info}
set dre_bs_aend {
	{kris_unq_trollburg 488 228 del Info_Fog_Aufdecker 30.066 18.908}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 34.547 26.5}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 45.027 30.5}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 44.724 30.5}
	{kris_unq_trollburg 488 228 del Info_Alarm_Troll 44.486 30.5}
	{kris_unq_trollburg 488 228 del Info_Alarm_Troll 63.178 18.5}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 54.817 30.5}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 66.683 18.5}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 71.679 18.5}
	{kris_unq_trollburg 488 228 del Info_Fog_Aufdecker 76.496 18.087}
	{kris_unq_trollburg 488 228 del Info_Alarm_Troll 84.886 18.5}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 81.02 18.5}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 82.587 18.5}
	{kris_unq_trollburg 488 228 del Info_Alarm_Troll 45.341 46.5}
	{kris_unq_trollburg 488 228 del Info_Fog_Aufdecker 34.2 37.98}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 59.036 42.5}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 48.074 42.5}
	{kris_unq_trollburg 488 228 del Info_Alarm_Troll 50.551 42.5}
	{kris_unq_trollburg 488 228 del Info_Alarm_Troll 59.893 46.5}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 58.368 42.5}
	{kris_unq_trollburg 488 228 del Info_Alarm_Troll 59.324 34.5}
	{kris_unq_trollburg 488 228 del Info_Fog_Aufdecker 57.082 45.74}
	{kris_unq_trollburg 488 228 del Info_Fog_Aufdecker 61.039 41.427}
	{kris_unq_trollburg 488 228 del Info_Fog_Aufdecker 60.212 33.976}
	{kris_unq_trollburg 488 228 del Info_Alarm_Troll 78.508 38.5}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 79.648 42.5}
	{kris_unq_trollburg 488 228 del Info_Fog_Aufdecker 78.146 38.081}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 20.225 50.5}
	{kris_unq_trollburg 488 228 del Trigger_soundmarker 20.1 50.16}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 36.368 50.5}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 42.727 50.5}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 42.618 50.5}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 58.739 50.5}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 59.154 50.5}
	{kris_unq_trollburg 488 228 del Info_Fog_Aufdecker 57.278 50.3}
	{kris_unq_trollburg 488 228 del Info_Fog_Aufdecker 73.591 49.938}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 89.419 58.5}
	{kris_unq_trollburg 488 228 del Info_Alarm_Troll 92.122 58.5}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 95.072 58.5}
	{kris_unq_trollburg 488 228 del Info_Fog_Aufdecker 95.381 50.3}
	{kris_unq_trollburg 488 228 del Info_Fog_Aufdecker 93.406 57.706}
	{kris_unq_trollburg 488 228 del Info_Pos_TrollSpeier 91.594 58.5}
	{kris_unq_trollburg 488 228 del Info_Pos_Troll 97.585 58.5}
	{kris_unq_trollburg 488 336 del Info_Fog_Aufdecker 30.066 18.908}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 34.547 26.5}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 45.027 30.5}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 44.724 30.5}
	{kris_unq_trollburg 488 336 del Info_Alarm_Troll 44.486 30.5}
	{kris_unq_trollburg 488 336 del Info_Alarm_Troll 63.178 18.5}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 54.817 30.5}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 66.683 18.5}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 71.679 18.5}
	{kris_unq_trollburg 488 336 del Info_Fog_Aufdecker 76.496 18.087}
	{kris_unq_trollburg 488 336 del Info_Alarm_Troll 84.886 18.5}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 81.02 18.5}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 82.587 18.5}
	{kris_unq_trollburg 488 336 del Info_Alarm_Troll 45.341 46.5}
	{kris_unq_trollburg 488 336 del Info_Fog_Aufdecker 34.2 37.98}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 59.036 42.5}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 48.074 42.5}
	{kris_unq_trollburg 488 336 del Info_Alarm_Troll 50.551 42.5}
	{kris_unq_trollburg 488 336 del Info_Alarm_Troll 59.893 46.5}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 58.368 42.5}
	{kris_unq_trollburg 488 336 del Info_Alarm_Troll 59.324 34.5}
	{kris_unq_trollburg 488 336 del Info_Fog_Aufdecker 57.082 45.74}
	{kris_unq_trollburg 488 336 del Info_Fog_Aufdecker 61.039 41.427}
	{kris_unq_trollburg 488 336 del Info_Fog_Aufdecker 60.212 33.976}
	{kris_unq_trollburg 488 336 del Info_Alarm_Troll 78.508 38.5}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 79.648 42.5}
	{kris_unq_trollburg 488 336 del Info_Fog_Aufdecker 78.146 38.081}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 20.225 50.5}
	{kris_unq_trollburg 488 336 del Trigger_soundmarker 20.1 50.16}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 36.368 50.5}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 42.727 50.5}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 42.618 50.5}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 58.739 50.5}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 59.154 50.5}
	{kris_unq_trollburg 488 336 del Info_Fog_Aufdecker 57.278 50.3}
	{kris_unq_trollburg 488 336 del Info_Fog_Aufdecker 73.591 49.938}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 89.419 58.5}
	{kris_unq_trollburg 488 336 del Info_Alarm_Troll 92.122 58.5}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 95.072 58.5}
	{kris_unq_trollburg 488 336 del Info_Fog_Aufdecker 95.381 50.3}
	{kris_unq_trollburg 488 336 del Info_Fog_Aufdecker 93.406 57.706}
	{kris_unq_trollburg 488 336 del Info_Pos_TrollSpeier 91.594 58.5}
	{kris_unq_trollburg 488 336 del Info_Pos_Troll 97.585 58.5}
}
