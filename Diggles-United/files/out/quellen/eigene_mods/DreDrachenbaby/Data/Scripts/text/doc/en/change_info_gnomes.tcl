// DreDrachenbaby 0.22 (en, 15.12.: wie de) (Diggles-RE, eigener Code, Nutzerwunsch 29.11.): eigene Drachenbabys mit Namen unten in der Zwergliste (Infofenster "Zwerge"), Klick holt die Kamera.
$start
$replace
	layout print "/p"
}

layout print "/p"
$with
	layout print "/p"
}

layout print "/p"
set dre_drb [obj_query 0 -class Drachenbaby -owner $playerid]
if {$dre_drb != 0} { foreach dre_d $dre_drb { layout print "[lmsg Drachenbaby]: [gnomename $dre_d]/p" } }
$end
