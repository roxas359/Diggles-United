// Diggles-RE eigener Mod DreLaune: Laune im Spaetspiel (Freizeit-Anspruch je Zivilisationsstufe).
// Toleranz nur auf echte Staetten (nicht auf die _0-Werte: die dienen in z_spare_procs auch als Auswahlfilter fuer Bett/Bad).
// stt_disapp_factor/max nicht mehr veraendert: sparetime_set_disapp wird im Original nie aufgerufen (toter Code, 10.11.).
$start
$replace
		set stt_slpciv_Zelt						0.0
$with
		set stt_slpciv_Zelt						[expr {0.0 + $print:TOLERANZ / 100.0}]
$end

$start
$replace
		set stt_slpciv_Mittelalterschlafzimmer	0.20
$with
		set stt_slpciv_Mittelalterschlafzimmer	[expr {0.20 + $print:TOLERANZ / 100.0}]
$end

$start
$replace
		set stt_slpciv_Industrieschlafzimmer	0.35
$with
		set stt_slpciv_Industrieschlafzimmer	[expr {0.35 + $print:TOLERANZ / 100.0}]
$end

$start
$replace
		set stt_slpciv_Luxusschlafzimmer		0.50
$with
		set stt_slpciv_Luxusschlafzimmer		[expr {0.50 + $print:TOLERANZ / 100.0}]
$end

$start
$replace
		set stt_eatciv_Feuerstelle				0.10
$with
		set stt_eatciv_Feuerstelle				[expr {0.10 + $print:TOLERANZ / 100.0}]
$end

$start
$replace
		set stt_eatciv_Mittelalterkueche		0.30
$with
		set stt_eatciv_Mittelalterkueche		[expr {0.30 + $print:TOLERANZ / 100.0}]
$end

$start
$replace
		set stt_eatciv_Industriekueche			0.40
$with
		set stt_eatciv_Industriekueche			[expr {0.40 + $print:TOLERANZ / 100.0}]
$end

$start
$replace
		set stt_eatciv_Luxuskueche				0.50
$with
		set stt_eatciv_Luxuskueche				[expr {0.50 + $print:TOLERANZ / 100.0}]
$end

$start
$replace
		set stt_bthciv_Mittelalterbad			0.25
$with
		set stt_bthciv_Mittelalterbad			[expr {0.25 + $print:TOLERANZ / 100.0}]
$end

$start
$replace
		set stt_bthciv_Industriebad				0.40
$with
		set stt_bthciv_Industriebad				[expr {0.40 + $print:TOLERANZ / 100.0}]
$end

$start
$replace
		set stt_bthciv_Luxusbad					0.55
$with
		set stt_bthciv_Luxusbad					[expr {0.55 + $print:TOLERANZ / 100.0}]
$end

$start
$replace
		set stt_homeciv_Mittelalterwohnzimmer	0.25
$with
		set stt_homeciv_Mittelalterwohnzimmer	[expr {0.25 + $print:TOLERANZ / 100.0}]
$end

$start
$replace
		set stt_homeciv_Industriewohnzimmer		0.40
$with
		set stt_homeciv_Industriewohnzimmer		[expr {0.40 + $print:TOLERANZ / 100.0}]
$end

$start
$replace
		set stt_homeciv_Luxuswohnzimmer			0.55
$with
		set stt_homeciv_Luxuswohnzimmer			[expr {0.55 + $print:TOLERANZ / 100.0}]
$end

