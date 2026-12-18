call /scripts/misc/onlinehelputils.tcl
layout clear
ohlp_initstyle

// ---- do not change anything above this line ---

layout print "/(ac)/(fn4) CounterWiggles /p"

layout print "/(ab,fn1)/(is5)/(irdata/gui/docpix/CounterWiggles.tga)"
paragraph "Rules:"
paragraph "In CounterWiggles there are 2 sides: the Terrorists and the Counterwiggles. Depending on the map, the two teams have different tasks:"
paragraph "In the hostage missions, the Terrorists have taken hostages - the Counterwiggles want to free them. If they succeed, they win... but the Terrorists will defend their hostages! /p You can talk to hostages and tell them to follow you or to stay where they are."
set dre_cwz ""; catch { set dre_f [open diggles_re_cw_zeit_anzeige.txt r]; set dre_cwz [string trim [read $dre_f]]; close $dre_f }   ;# DRE mp_fenster_en v1: Rundenzeit-Hinweis nur, wenn cw_rundenzeit die Anzeige-Datei geschrieben hat
if {$dre_cwz == ""} {} elseif {[catch {expr {$dre_cwz > 0}} dre_an] || $dre_an} { paragraph "Round time (hostage missions only): if not all hostages have been freed after $dre_cwz minutes of game time, the Terrorists win. The host sets the round time in the mod manager." } else { paragraph "Round time (hostage missions only): off (the host can set it in the mod manager) - the Terrorists then only win once all Counterwiggles have been defeated." }
paragraph "In the bomb missions, the Terrorists have a bomb that they must plant at one of the marked spots. If the bomb explodes, the Terrorists win. Of course, the Counterwiggles will try to stop the bomb from being planted, or at least defuse it in time."

// ---- do not change anything below this line ---

layout print "/p"
