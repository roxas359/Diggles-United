// Diggles-RE eigener Mod DreLaune: Merker fuer die Start-Erfahrung je Zwerg (fuer "Start-Erfahrung zaehlt nicht")
$start
$replace
def_attrib fight_Counter	0 8 0	;#Kampf Ausdauer
$with
def_attrib fight_Counter	0 8 0	;#Kampf Ausdauer
def_attrib atr_DreStartExp	0 1000 0	;# DreLaune: Erfahrungssumme beim Spielstart
def_attrib atr_DreStartSet	0 1 0	;# DreLaune: 1 = Start-Erfahrung gemerkt
$end
