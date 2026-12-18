// Diggles-RE eigener Mod DreVererbung: Schule (school_knowledge_transfer)
$start
$replace
	set transfactor 0.2
$with
	set transfactor [expr {$print:SCHULE/100.0}]
$end
