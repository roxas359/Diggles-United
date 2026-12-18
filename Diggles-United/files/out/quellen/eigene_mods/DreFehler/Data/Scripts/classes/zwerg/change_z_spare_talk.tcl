// Diggles-RE eigener Mod DreFehler
// Laune-Gewinn beim Zuhoeren: "0.00$waitcnt" haengt Text an (12 ergab 0,0012 < 9 ergab 0,009) -> rechnen
$start
$replace
sparetime_fun_relief 0.00$waitcnt
$with
sparetime_fun_relief [expr {$waitcnt * 0.001}]
$end
$if:ZUHOEREN

$ifend

