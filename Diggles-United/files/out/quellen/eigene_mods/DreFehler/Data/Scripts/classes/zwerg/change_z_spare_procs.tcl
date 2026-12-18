// Diggles-RE eigener Mod DreFehler
// Tippfehler sparetime_checkin (Proc heisst sparetime_check_in) - verschwundenes Krankenhaus fuehrte zu einem Skriptfehler
$if:KRANKENHAUS
$start
$replace
{sparetime_checkin 0}
$with
{sparetime_check_in 0}
$end
$ifend

