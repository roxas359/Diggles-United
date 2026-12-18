// Diggles-RE eigener Mod DreVererbung: Vererbung bei der Zeugung (store_parents_attribs)
$start
$replace
[expr {[hmax $mother $father]+0.2}]
$with
[expr {[hmax $mother $father]+$print:GEHIRN_ZUWACHS/100.0}]
$end

$start
$replace
[expr {($mother+$father)*0.3}]
$with
[expr {($mother+$father)*$print:ERBANTEIL/100.0}]
$end
