// Diggles-RE eigener Mod DreFehler: Original-Fehler in der Vermehrung
// Verwandtschaftspruefung fragte zweimal den Vater ab (Mutter und Sohn galten nicht als verwandt)
$if:VERWANDTSCHAFT
$start
$replace
set mo1 [partner_info getfather this]
$with
set mo1 [partner_info getmother this]
$end
$ifend

// dito fuer den Partner
$if:VERWANDTSCHAFT
$start
$replace
set mo2 [partner_info getfather $gnome]
$with
set mo2 [partner_info getmother $gnome]
$end
$ifend

// Babyliste wurde nie bereinigt (set $current_babies statt set current_babies)
$if:BABYLISTE
$start
$replace
set $current_babies [lnand $baby $current_babies]
$with
set current_babies [lnand $baby $current_babies]
$end
$ifend

