// Diggles-RE eigener Mod DreWaffenkammer 1 (29.11., eigener Code, Nutzerwunsch T2-17) - erzeugt von decomp/tools/waffenkammer_bauen.py
$start
$replace
fight_weapon Steinschleuder 	0.3 	0.0 	6.0		ballist		exp_F_Ballistic	2 		0			katschi  	{ 13 }
$with
fight_weapon Steinschleuder 	[expr {$print:WERT_STEINSCHLEUDER / 100.0}] 	0.0 	6.0		ballist		exp_F_Ballistic	2 		[expr {$print:MIN_STEINSCHLEUDER / 100.0}]			katschi  	{ 13 }   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon PfeilUndBogen 		0.75 	0.0 	9.0		ballist		exp_F_Ballistic	1.5 	0.04		bogen       { 9 }
$with
fight_weapon PfeilUndBogen 		[expr {$print:WERT_PFEILUNDBOGEN / 100.0}] 	0.0 	9.0		ballist		exp_F_Ballistic	1.5 	[expr {$print:MIN_PFEILUNDBOGEN / 100.0}]		bogen       { 9 }   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Buechse 			1.2 	0.0 	15.0	ballist		exp_F_Ballistic	1 		0.1         flinte      { -1 4 }
$with
fight_weapon Buechse 			[expr {$print:WERT_BUECHSE / 100.0}] 	0.0 	15.0	ballist		exp_F_Ballistic	1 		[expr {$print:MIN_BUECHSE / 100.0}]         flinte      { -1 4 }   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Keule				0.65 	0.0 	1.0		sword		exp_F_Sword		2.5		0
$with
fight_weapon Keule				[expr {$print:WERT_KEULE / 100.0}] 	0.0 	1.0		sword		exp_F_Sword		2.5		[expr {$print:MIN_KEULE / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Dolch_2         	0.7 	0.0 	1.0		sword		exp_F_Sword		2.4		0.01
$with
fight_weapon Dolch_2         	[expr {$print:WERT_DOLCH_2 / 100.0}] 	0.0 	1.0		sword		exp_F_Sword		2.4		[expr {$print:MIN_DOLCH_2 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Axt_1 				0.75 	0.0 	1.0		sword		exp_F_Sword		2.3		0.02
$with
fight_weapon Axt_1 				[expr {$print:WERT_AXT_1 / 100.0}] 	0.0 	1.0		sword		exp_F_Sword		2.3		[expr {$print:MIN_AXT_1 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Schwert_1          0.8 	0.0 	1.0		sword		exp_F_Sword		2.2		0.03
$with
fight_weapon Schwert_1          [expr {$print:WERT_SCHWERT_1 / 100.0}] 	0.0 	1.0		sword		exp_F_Sword		2.2		[expr {$print:MIN_SCHWERT_1 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Axt_unq_1          0.82 	0.0 	1.0		sword		exp_F_Sword		2		0.05
$with
fight_weapon Axt_unq_1          [expr {$print:WERT_AXT_UNQ_1 / 100.0}] 	0.0 	1.0		sword		exp_F_Sword		2		[expr {$print:MIN_AXT_UNQ_1 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Dolch_1     		1.0 	0.0 	1.0		sword		exp_F_Sword		1		0
$with
fight_weapon Dolch_1     		[expr {$print:WERT_DOLCH_1 / 100.0}] 	0.0 	1.0		sword		exp_F_Sword		1		[expr {$print:MIN_DOLCH_1 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Schwert 			1.0 	0.0 	1.0		sword		exp_F_Sword		2		0.07
$with
fight_weapon Schwert 			[expr {$print:WERT_SCHWERT / 100.0}] 	0.0 	1.0		sword		exp_F_Sword		2		[expr {$print:MIN_SCHWERT / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Axt_3            	1.5 	0.0 	1.0		sword		exp_F_Sword		1.5		0.08
$with
fight_weapon Axt_3            	[expr {$print:WERT_AXT_3 / 100.0}] 	0.0 	1.0		sword		exp_F_Sword		1.5		[expr {$print:MIN_AXT_3 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Streitkolben  	    1.5 	0.0 	1.0		sword		exp_F_Sword		1		0
$with
fight_weapon Streitkolben  	    [expr {$print:WERT_STREITKOLBEN / 100.0}] 	0.0 	1.0		sword		exp_F_Sword		1		[expr {$print:MIN_STREITKOLBEN / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Krumsaebel       	2.0		0.0 	1.0		sword		exp_F_Sword		1		0
$with
fight_weapon Krumsaebel       	[expr {$print:WERT_KRUMSAEBEL / 100.0}]		0.0 	1.0		sword		exp_F_Sword		1		[expr {$print:MIN_KRUMSAEBEL / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Schwert_4         	2.0 	0.0 	1.0		sword		exp_F_Sword		1.2		0.12
$with
fight_weapon Schwert_4         	[expr {$print:WERT_SCHWERT_4 / 100.0}] 	0.0 	1.0		sword		exp_F_Sword		1.2		[expr {$print:MIN_SCHWERT_4 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Axt_unq_3          2.5 	0.0 	1.0		sword		exp_F_Sword		1		0.18
$with
fight_weapon Axt_unq_3          [expr {$print:WERT_AXT_UNQ_3 / 100.0}] 	0.0 	1.0		sword		exp_F_Sword		1		[expr {$print:MIN_AXT_UNQ_3 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Lanze_1            0.75 	0.0 	1.0		twohand		exp_F_Twohanded	1		0
$with
fight_weapon Lanze_1            [expr {$print:WERT_LANZE_1 / 100.0}] 	0.0 	1.0		twohand		exp_F_Twohanded	1		[expr {$print:MIN_LANZE_1 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Streitaxt     	   	1.2 	0.0 	1.0		twohand		exp_F_Twohanded	2.5		0
$with
fight_weapon Streitaxt     	   	[expr {$print:WERT_STREITAXT / 100.0}] 	0.0 	1.0		twohand		exp_F_Twohanded	2.5		[expr {$print:MIN_STREITAXT / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Schwert_2         	1.4 	0.0 	1.0		twohand		exp_F_Twohanded	2		0.02
$with
fight_weapon Schwert_2         	[expr {$print:WERT_SCHWERT_2 / 100.0}] 	0.0 	1.0		twohand		exp_F_Twohanded	2		[expr {$print:MIN_SCHWERT_2 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Axt_2            	1.5 	0.0 	1.0		twohand		exp_F_Twohanded	2.3		0.03
$with
fight_weapon Axt_2            	[expr {$print:WERT_AXT_2 / 100.0}] 	0.0 	1.0		twohand		exp_F_Twohanded	2.3		[expr {$print:MIN_AXT_2 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Lanze_2       		1.7 	0.0 	1.0		twohand		exp_F_Twohanded	1		0
$with
fight_weapon Lanze_2       		[expr {$print:WERT_LANZE_2 / 100.0}] 	0.0 	1.0		twohand		exp_F_Twohanded	1		[expr {$print:MIN_LANZE_2 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Axt_unq_2        	1.7 	0.0 	1.0		twohand		exp_F_Twohanded	1.5		0.07
$with
fight_weapon Axt_unq_2        	[expr {$print:WERT_AXT_UNQ_2 / 100.0}] 	0.0 	1.0		twohand		exp_F_Twohanded	1.5		[expr {$print:MIN_AXT_UNQ_2 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Schwert_3         	1.9 	0.0 	1.0		twohand		exp_F_Twohanded	1.7		0.08
$with
fight_weapon Schwert_3         	[expr {$print:WERT_SCHWERT_3 / 100.0}] 	0.0 	1.0		twohand		exp_F_Twohanded	1.7		[expr {$print:MIN_SCHWERT_3 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Lichtschwert 		2.2 	0.0 	1.0		twohand		exp_F_Twohanded	1.5		0.12
$with
fight_weapon Lichtschwert 		[expr {$print:WERT_LICHTSCHWERT / 100.0}] 	0.0 	1.0		twohand		exp_F_Twohanded	1.5		[expr {$print:MIN_LICHTSCHWERT / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Axt_4            	2.5 	0.0 	1.0		twohand		exp_F_Twohanded	1.3		0.15
$with
fight_weapon Axt_4            	[expr {$print:WERT_AXT_4 / 100.0}] 	0.0 	1.0		twohand		exp_F_Twohanded	1.3		[expr {$print:MIN_AXT_4 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Hellebarde       	2.7 	0.0 	1.0		twohand		exp_F_Twohanded	1		0
$with
fight_weapon Hellebarde       	[expr {$print:WERT_HELLEBARDE / 100.0}] 	0.0 	1.0		twohand		exp_F_Twohanded	1		[expr {$print:MIN_HELLEBARDE / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Axt_unq_4          2.7 	0.0 	1.0		twohand		exp_F_Twohanded	1		0.2
$with
fight_weapon Axt_unq_4          [expr {$print:WERT_AXT_UNQ_4 / 100.0}] 	0.0 	1.0		twohand		exp_F_Twohanded	1		[expr {$print:MIN_AXT_UNQ_4 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Zauberstab      	2.9 	0.0 	1.0		twohand		exp_F_Twohanded	1		0
$with
fight_weapon Zauberstab      	[expr {$print:WERT_ZAUBERSTAB / 100.0}] 	0.0 	1.0		twohand		exp_F_Twohanded	1		[expr {$print:MIN_ZAUBERSTAB / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Schild 			0.0 	0.3 	0.0		shield		exp_F_Defense	3		0
$with
fight_weapon Schild 			0.0 	[expr {$print:WERT_SCHILD / 100.0}] 	0.0		shield		exp_F_Defense	3		[expr {$print:MIN_SCHILD / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Trollschild_1      0.0 	0.3 	1.0		shield		exp_F_Defense	1		0
$with
fight_weapon Trollschild_1      0.0 	[expr {$print:WERT_TROLLSCHILD_1 / 100.0}] 	1.0		shield		exp_F_Defense	1		[expr {$print:MIN_TROLLSCHILD_1 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Schild_1       	0.0 	0.35 	1.0		shield		exp_F_Defense	2		0
$with
fight_weapon Schild_1       	0.0 	[expr {$print:WERT_SCHILD_1 / 100.0}] 	1.0		shield		exp_F_Defense	2		[expr {$print:MIN_SCHILD_1 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Schild_2         	0.0 	0.4 	1.0		shield		exp_F_Defense	2		0.01
$with
fight_weapon Schild_2         	0.0 	[expr {$print:WERT_SCHILD_2 / 100.0}] 	1.0		shield		exp_F_Defense	2		[expr {$print:MIN_SCHILD_2 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Metallschild 		0.0 	0.45	0.0		shield		exp_F_Defense	2		0.03
$with
fight_weapon Metallschild 		0.0 	[expr {$print:WERT_METALLSCHILD / 100.0}]	0.0		shield		exp_F_Defense	2		[expr {$print:MIN_METALLSCHILD / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Schild_3         	0.0 	0.5 	1.0		shield		exp_F_Defense	2		0.04
$with
fight_weapon Schild_3         	0.0 	[expr {$print:WERT_SCHILD_3 / 100.0}] 	1.0		shield		exp_F_Defense	2		[expr {$print:MIN_SCHILD_3 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Trollschild_2      0.0		0.55 	1.0		shield		exp_F_Defense	1		0
$with
fight_weapon Trollschild_2      0.0		[expr {$print:WERT_TROLLSCHILD_2 / 100.0}] 	1.0		shield		exp_F_Defense	1		[expr {$print:MIN_TROLLSCHILD_2 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Kristallschild 	0.0 	0.55 	0.0		shield		exp_F_Defense	2		0.06
$with
fight_weapon Kristallschild 	0.0 	[expr {$print:WERT_KRISTALLSCHILD / 100.0}] 	0.0		shield		exp_F_Defense	2		[expr {$print:MIN_KRISTALLSCHILD / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Schild_unq_1       0.0 	0.57	1.0		shield		exp_F_Defense	1.5		0.07
$with
fight_weapon Schild_unq_1       0.0 	[expr {$print:WERT_SCHILD_UNQ_1 / 100.0}]	1.0		shield		exp_F_Defense	1.5		[expr {$print:MIN_SCHILD_UNQ_1 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Schild_unq_2       0.0 	0.6 	1.0		shield		exp_F_Defense	1.5		0.08
$with
fight_weapon Schild_unq_2       0.0 	[expr {$print:WERT_SCHILD_UNQ_2 / 100.0}] 	1.0		shield		exp_F_Defense	1.5		[expr {$print:MIN_SCHILD_UNQ_2 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Trollschild_3      0.0 	0.65 	1.0		shield		exp_F_Defense	1		0
$with
fight_weapon Trollschild_3      0.0 	[expr {$print:WERT_TROLLSCHILD_3 / 100.0}] 	1.0		shield		exp_F_Defense	1		[expr {$print:MIN_TROLLSCHILD_3 / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Drachenschuppe     0.0 	0.65 	1.0		shield		exp_F_Defense	1		0.1
$with
fight_weapon Drachenschuppe     0.0 	[expr {$print:WERT_DRACHENSCHUPPE / 100.0}] 	1.0		shield		exp_F_Defense	1		[expr {$print:MIN_DRACHENSCHUPPE / 100.0}]   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon MP5				1.0 	0.0 	6.0		ballist		exp_F_Ballistic	1 		0			mp5         { -1 1 3 5 7 9 }
$with
fight_weapon MP5				[expr {$print:WERT_MP5 / 100.0}] 	0.0 	6.0		ballist		exp_F_Ballistic	1 		[expr {$print:MIN_MP5 / 100.0}]			mp5         { -1 1 3 5 7 9 }   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Duals				1.0	 	0.0 	6.0		ballist		exp_F_Ballistic	1 		0			duals       { -1 1 4 7 10 13 16 }
$with
fight_weapon Duals				[expr {$print:WERT_DUALS / 100.0}]	 	0.0 	6.0		ballist		exp_F_Ballistic	1 		[expr {$print:MIN_DUALS / 100.0}]			duals       { -1 1 4 7 10 13 16 }   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon M4					2.0 	0.0 	10.0	ballist		exp_F_Ballistic	1 		0			m4          { -1 1 4 7 }
$with
fight_weapon M4					[expr {$print:WERT_M4 / 100.0}] 	0.0 	10.0	ballist		exp_F_Ballistic	1 		[expr {$print:MIN_M4 / 100.0}]			m4          { -1 1 4 7 }   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Deagle				5.0 	0.0 	11.0	ballist		exp_F_Ballistic	1 		0			deagle     	{ -1 1 9 }
$with
fight_weapon Deagle				[expr {$print:WERT_DEAGLE / 100.0}] 	0.0 	11.0	ballist		exp_F_Ballistic	1 		[expr {$print:MIN_DEAGLE / 100.0}]			deagle     	{ -1 1 9 }   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon AK47				3.0 	0.0 	8.0		ballist		exp_F_Ballistic	1 		0			ak          { -1 1 3 5 7 9 11 }
$with
fight_weapon AK47				[expr {$print:WERT_AK47 / 100.0}] 	0.0 	8.0		ballist		exp_F_Ballistic	1 		[expr {$print:MIN_AK47 / 100.0}]			ak          { -1 1 3 5 7 9 11 }   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon M3_super_90		100.0 	0.0 	3.0		ballist		exp_F_Ballistic	1 		0			m3_super_90	{ -1 1 }
$with
fight_weapon M3_super_90		[expr {$print:WERT_M3_SUPER_90 / 100.0}] 	0.0 	3.0		ballist		exp_F_Ballistic	1 		[expr {$print:MIN_M3_SUPER_90 / 100.0}]			m3_super_90	{ -1 1 }   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Para				5.5 	0.0 	3.5		ballist		exp_F_Ballistic	1 		0			para        { -1 1 4 7 10 13 16 19 22 25 28}
$with
fight_weapon Para				[expr {$print:WERT_PARA / 100.0}] 	0.0 	3.5		ballist		exp_F_Ballistic	1 		[expr {$print:MIN_PARA / 100.0}]			para        { -1 1 4 7 10 13 16 19 22 25 28}   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon Awp				100.0 	0.0 	50.0	ballist		exp_F_Ballistic	1 		0			awp       	{ -1 1 }
$with
fight_weapon Awp				[expr {$print:WERT_AWP / 100.0}] 	0.0 	50.0	ballist		exp_F_Ballistic	1 		[expr {$print:MIN_AWP / 100.0}]			awp       	{ -1 1 }   ;# DreWaffenkammer
$end
$start
$replace
fight_weapon_kombi	{ Schwert_2 Amulett_3 } { 2.5 0 }
$with
fight_weapon_kombi	{ Schwert_2 Amulett_3 } { 2.5 0 }

;# DreWaffenkammer (Diggles-RE): Bauplan-Attribute neuer herstellbarer Items erst HIER (nach allen Klassen) -> bisherige Attribut-Nummern
;# bleiben (Spielstand speichert nach Nummer). Hoechstens 25 (Platz 512, belegt 459 am 29.11.).
set ::dre_wk_neu 0
$if:AN_DOLCH_2
if {$::dre_wk_neu < 25} { def_attrib BpDolch_2 0 1 0; def_attrib AtDolch_2 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Dolch_2 ausgelassen" }
$ifend
$if:AN_AXT_1
if {$::dre_wk_neu < 25} { def_attrib BpAxt_1 0 1 0; def_attrib AtAxt_1 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Axt_1 ausgelassen" }
$ifend
$if:AN_SCHWERT_1
if {$::dre_wk_neu < 25} { def_attrib BpSchwert_1 0 1 0; def_attrib AtSchwert_1 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Schwert_1 ausgelassen" }
$ifend
$if:AN_AXT_UNQ_1
if {$::dre_wk_neu < 25} { def_attrib BpAxt_unq_1 0 1 0; def_attrib AtAxt_unq_1 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Axt_unq_1 ausgelassen" }
$ifend
$if:AN_DOLCH_1
if {$::dre_wk_neu < 25} { def_attrib BpDolch_1 0 1 0; def_attrib AtDolch_1 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Dolch_1 ausgelassen" }
$ifend
$if:AN_AXT_3
if {$::dre_wk_neu < 25} { def_attrib BpAxt_3 0 1 0; def_attrib AtAxt_3 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Axt_3 ausgelassen" }
$ifend
$if:AN_STREITKOLBEN
if {$::dre_wk_neu < 25} { def_attrib BpStreitkolben 0 1 0; def_attrib AtStreitkolben 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Streitkolben ausgelassen" }
$ifend
$if:AN_KRUMSAEBEL
if {$::dre_wk_neu < 25} { def_attrib BpKrumsaebel 0 1 0; def_attrib AtKrumsaebel 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Krumsaebel ausgelassen" }
$ifend
$if:AN_SCHWERT_4
if {$::dre_wk_neu < 25} { def_attrib BpSchwert_4 0 1 0; def_attrib AtSchwert_4 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Schwert_4 ausgelassen" }
$ifend
$if:AN_AXT_UNQ_3
if {$::dre_wk_neu < 25} { def_attrib BpAxt_unq_3 0 1 0; def_attrib AtAxt_unq_3 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Axt_unq_3 ausgelassen" }
$ifend
$if:AN_LANZE_1
if {$::dre_wk_neu < 25} { def_attrib BpLanze_1 0 1 0; def_attrib AtLanze_1 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Lanze_1 ausgelassen" }
$ifend
$if:AN_SCHWERT_2
if {$::dre_wk_neu < 25} { def_attrib BpSchwert_2 0 1 0; def_attrib AtSchwert_2 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Schwert_2 ausgelassen" }
$ifend
$if:AN_AXT_2
if {$::dre_wk_neu < 25} { def_attrib BpAxt_2 0 1 0; def_attrib AtAxt_2 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Axt_2 ausgelassen" }
$ifend
$if:AN_LANZE_2
if {$::dre_wk_neu < 25} { def_attrib BpLanze_2 0 1 0; def_attrib AtLanze_2 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Lanze_2 ausgelassen" }
$ifend
$if:AN_AXT_UNQ_2
if {$::dre_wk_neu < 25} { def_attrib BpAxt_unq_2 0 1 0; def_attrib AtAxt_unq_2 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Axt_unq_2 ausgelassen" }
$ifend
$if:AN_SCHWERT_3
if {$::dre_wk_neu < 25} { def_attrib BpSchwert_3 0 1 0; def_attrib AtSchwert_3 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Schwert_3 ausgelassen" }
$ifend
$if:AN_AXT_4
if {$::dre_wk_neu < 25} { def_attrib BpAxt_4 0 1 0; def_attrib AtAxt_4 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Axt_4 ausgelassen" }
$ifend
$if:AN_HELLEBARDE
if {$::dre_wk_neu < 25} { def_attrib BpHellebarde 0 1 0; def_attrib AtHellebarde 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Hellebarde ausgelassen" }
$ifend
$if:AN_AXT_UNQ_4
if {$::dre_wk_neu < 25} { def_attrib BpAxt_unq_4 0 1 0; def_attrib AtAxt_unq_4 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Axt_unq_4 ausgelassen" }
$ifend
$if:AN_ZAUBERSTAB
if {$::dre_wk_neu < 25} { def_attrib BpZauberstab 0 1 0; def_attrib AtZauberstab 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Zauberstab ausgelassen" }
$ifend
$if:AN_TROLLSCHILD_1
if {$::dre_wk_neu < 25} { def_attrib BpTrollschild_1 0 1 0; def_attrib AtTrollschild_1 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Trollschild_1 ausgelassen" }
$ifend
$if:AN_SCHILD_1
if {$::dre_wk_neu < 25} { def_attrib BpSchild_1 0 1 0; def_attrib AtSchild_1 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Schild_1 ausgelassen" }
$ifend
$if:AN_SCHILD_2
if {$::dre_wk_neu < 25} { def_attrib BpSchild_2 0 1 0; def_attrib AtSchild_2 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Schild_2 ausgelassen" }
$ifend
$if:AN_SCHILD_3
if {$::dre_wk_neu < 25} { def_attrib BpSchild_3 0 1 0; def_attrib AtSchild_3 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Schild_3 ausgelassen" }
$ifend
$if:AN_TROLLSCHILD_2
if {$::dre_wk_neu < 25} { def_attrib BpTrollschild_2 0 1 0; def_attrib AtTrollschild_2 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Trollschild_2 ausgelassen" }
$ifend
$if:AN_SCHILD_UNQ_1
if {$::dre_wk_neu < 25} { def_attrib BpSchild_unq_1 0 1 0; def_attrib AtSchild_unq_1 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Schild_unq_1 ausgelassen" }
$ifend
$if:AN_SCHILD_UNQ_2
if {$::dre_wk_neu < 25} { def_attrib BpSchild_unq_2 0 1 0; def_attrib AtSchild_unq_2 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Schild_unq_2 ausgelassen" }
$ifend
$if:AN_TROLLSCHILD_3
if {$::dre_wk_neu < 25} { def_attrib BpTrollschild_3 0 1 0; def_attrib AtTrollschild_3 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Trollschild_3 ausgelassen" }
$ifend
$if:AN_DRACHENSCHUPPE
if {$::dre_wk_neu < 25} { def_attrib BpDrachenschuppe 0 1 0; def_attrib AtDrachenschuppe 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Drachenschuppe ausgelassen" }
$ifend
$if:AN_AMULETT_1
if {$::dre_wk_neu < 25} { def_attrib BpAmulett_1 0 1 0; def_attrib AtAmulett_1 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Amulett_1 ausgelassen" }
$ifend
$if:AN_AMULETT_2
if {$::dre_wk_neu < 25} { def_attrib BpAmulett_2 0 1 0; def_attrib AtAmulett_2 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Amulett_2 ausgelassen" }
$ifend
$if:AN_AMULETT_3
if {$::dre_wk_neu < 25} { def_attrib BpAmulett_3 0 1 0; def_attrib AtAmulett_3 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Amulett_3 ausgelassen" }
$ifend
$if:AN_HAMSTERKARREN
if {$::dre_wk_neu < 25} { def_attrib BpHamsterkarren 0 1 0; def_attrib AtHamsterkarren 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Hamsterkarren ausgelassen" }
$ifend
$if:AN_MP5
if {$::dre_wk_neu < 25} { def_attrib BpMP5 0 1 0; def_attrib AtMP5 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - MP5 ausgelassen" }
$ifend
$if:AN_DUALS
if {$::dre_wk_neu < 25} { def_attrib BpDuals 0 1 0; def_attrib AtDuals 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Duals ausgelassen" }
$ifend
$if:AN_M4
if {$::dre_wk_neu < 25} { def_attrib BpM4 0 1 0; def_attrib AtM4 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - M4 ausgelassen" }
$ifend
$if:AN_DEAGLE
if {$::dre_wk_neu < 25} { def_attrib BpDeagle 0 1 0; def_attrib AtDeagle 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Deagle ausgelassen" }
$ifend
$if:AN_AK47
if {$::dre_wk_neu < 25} { def_attrib BpAK47 0 1 0; def_attrib AtAK47 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - AK47 ausgelassen" }
$ifend
$if:AN_M3_SUPER_90
if {$::dre_wk_neu < 25} { def_attrib BpM3_super_90 0 1 0; def_attrib AtM3_super_90 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - M3_super_90 ausgelassen" }
$ifend
$if:AN_PARA
if {$::dre_wk_neu < 25} { def_attrib BpPara 0 1 0; def_attrib AtPara 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Para ausgelassen" }
$ifend
$if:AN_AWP
if {$::dre_wk_neu < 25} { def_attrib BpAwp 0 1 0; def_attrib AtAwp 0 1 0; incr ::dre_wk_neu } else { log "DreWaffenkammer: zu viele neue Items - Awp ausgelassen" }
$ifend
$end
