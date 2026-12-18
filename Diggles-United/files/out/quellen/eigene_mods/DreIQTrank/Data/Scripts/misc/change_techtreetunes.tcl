$start
$replace
		set tttitems_Labor					{Pilzschnaps Grosser_Heiltrank Liebestrank Unverwundbarkeitstrank}
$with
		set tttitems_Labor					{Pilzschnaps Grosser_Heiltrank Liebestrank Unverwundbarkeitstrank IQ_Trank}
$end

$start
$before
	"Liebestrank" {
$put
	"IQ_Trank" {
		;# DreIQTrank (Diggles-RE, Extras): teuer, Kosten im Modmanager einstellbar (alle 0 -> 1 Kristall)
		set tttmaterial_IQ_Trank			[concat [string repeat "Kristall " $print:KRISTALL] [string repeat "Gold " $print:GOLD] [string repeat "Pilzschnaps " $print:PILZSCHNAPS]]
		if {[llength $tttmaterial_IQ_Trank] == 0} { set tttmaterial_IQ_Trank {Kristall} }
		set tttinvent_IQ_Trank				{{exp_Service 0.35} {exp_Energie 0.3}}
		set tttgain_IQ_Trank				{{exp_Energie 0.03} {exp_Service 0.02}}
		set tttinfluence_IQ_Trank			{{exp_Energie 0.3}}
	}

$end
