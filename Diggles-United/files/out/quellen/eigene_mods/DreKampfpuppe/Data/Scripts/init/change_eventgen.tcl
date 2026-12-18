// Diggles-RE eigener Mod DreKampfpuppe 1.1 (14.12.2026, eigener Code, Nutzertest 14.12.)
$start
$replace
			if {$can_attack==1 || [string match -nocase "*puppe*" $subclass]} {
$with
			;# DreKampfpuppe 1.1 (Nutzer 14.12.): "*puppe*" machte auch die EIGENE Kampfpuppe zum Angriffsziel (Alt-Zeiger Angriff, echter Kampf
			;# gegen das eigene Gebaeude). Eigene Kampfpuppe -> weiter unten wie jedes Arbeitsgebaeude (Alt = zuweisen); fremde bleibt angreifbar.
			if {$can_attack==1 || ([string match -nocase "*puppe*" $subclass] && !($subclass == "Kampfpuppe" && [get_owner $subpar] == [get_owner $objpar]))} {
$end
