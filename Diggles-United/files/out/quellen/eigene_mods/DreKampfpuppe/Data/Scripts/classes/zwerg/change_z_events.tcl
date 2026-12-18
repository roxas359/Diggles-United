// Diggles-RE eigener Mod DreKampfpuppe 1.1 (14.12.2026, eigener Code, Nutzertest 14.12.)
$start
$replace
	handle_event evt_task_prodattack {
		evt_task_prodattack_proc
	}
$with
	handle_event evt_task_prodattack {
		;# DreKampfpuppe 1.1 (Diggles-RE, Nutzertest 14.12.): Alt+Klick auf eine Kampfpuppe schickt die Engine als "Gebaeude angreifen" -
		;# daraus wurde ein echter Kampf (Nachbarn halfen mit, Fehlerflut "can't change own diplomacy state" in genericfight.tcl).
		;# Sicherung zu change_eventgen: kommt der Angriff auf die EIGENE Puppe trotzdem (z. B. Skript), wird daraus Zuweisen; fremde Puppe = Angriff.
		if {![catch {get_objclass [event_get this -subject1]} dre_pk] && $dre_pk == "Kampfpuppe" && [get_owner [event_get this -subject1]] == [get_owner this]} {
			evt_task_workprod_prefer_proc
		} else {
			evt_task_prodattack_proc
		}
	}
$end
