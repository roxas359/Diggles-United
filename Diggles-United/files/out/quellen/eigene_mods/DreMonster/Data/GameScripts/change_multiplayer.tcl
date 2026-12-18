// Diggles-RE eigener Mod DreMonster: gleiche Zaehigkeit aller Zwerge im Mehrspieler. init/fight.tcl gibt Zwergen je
// Spielernummer andere Werte (gedacht fuer die Kampagnen-Voelker: 0 Wiggle 2.0/0.15, 1 Voodoo 1.7/0.3, 2 Knocker 2.2/0.1,
// 3 Brain 1.5/0.5, 4 Vampyr 2.4) - im Mehrspieler waere Platz 2 damit schwaecher als Platz 1. multiplayer.tcl laeuft auf allen PCs.
$if:GLEICHE_ZAEHIGKEIT
$start
$replace
set bServer [expr {$ClientID == 0}]
$with
set bServer [expr {$ClientID == 0}]
for {set dre_o 0} {$dre_o < 8} {incr dre_o} { catch { def_hp_ratio Zwerg $dre_o 2.0 0.15 } } ;# DreMonster
$end
$ifend
