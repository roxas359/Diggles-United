// Diggles-RE eigener Mod DreLaune: Fruchtbarkeit. Zeugungschance = (LP x Nahrung x Laune beider)^2 x ... x 0.0001 -> x FRUCHTBARKEIT %
$start
$replace
*$spt_sex_desire*$otdesire*0.0001}]
$with
*$spt_sex_desire*$otdesire*0.0001*$print:FRUCHTBARKEIT/100.0}] ;# DreLaune
$end
