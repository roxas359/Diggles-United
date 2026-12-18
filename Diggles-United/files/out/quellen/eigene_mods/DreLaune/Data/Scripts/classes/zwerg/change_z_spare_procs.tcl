// Diggles-RE eigener Mod DreLaune: Suchradius fuer das Krankenhaus (Original 40; RevisedPlanner-Idee 160)
$start
$replace
-class Krankenhaus -range 40 -owner own -flagneg boxed
$with
-class Krankenhaus -range $print:KRANKENHAUS_RADIUS -owner own -flagneg boxed
$end
