$start
$before
"Pilzschnaps"
$put
"Powerpotion" {
		set tttmaterial_Powerpotion				[concat [string repeat "Pilzstamm " $print:PILZSTAMM] [string repeat "Raupe " $print:RAUPE] [string repeat "Pilzhut " $print:PILZHUT]]
		if {[llength $tttmaterial_Powerpotion] == 0} { set tttmaterial_Powerpotion {Raupe} } ;# Diggles-RE: Kosten einstellbar
		set tttinvent_Powerpotion					{{exp_Nahrung 0.3} {exp_Energie 0.15}}
		set tttgain_Powerpotion					{{exp_Nahrung 0.003} {exp_Service 0.002}}
		set tttinfluence_Powerpotion				{{exp_Nahrung 0.3}}
	}
	
$end

$start
$after
set tttitems_Brauerei				{Bier 
$put
Powerpotion 
$end