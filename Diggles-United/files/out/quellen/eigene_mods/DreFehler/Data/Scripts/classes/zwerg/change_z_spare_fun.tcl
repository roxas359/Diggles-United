// Diggles-RE eigener Mod DreFehler
// Tippfehler sparetime_talkanser -> sparetime_talkanswer (die richtige Variable wurde nie zurueckgesetzt)
$start
$replace
set sparetime_talkanser 0
$with
set sparetime_talkanswer 0
$end
$if:GESPRAECHSANTWORT

$ifend

