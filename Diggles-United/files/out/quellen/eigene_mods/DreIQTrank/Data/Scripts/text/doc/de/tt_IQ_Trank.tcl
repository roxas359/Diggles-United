textwin clear
call /scripts/misc/onlinehelputils.tcl
ohlp_initstyle
textwin print "/(is10)/(ildata/gui/icons/IQ_Trank.tga)"

// ---- text starts here - do not change anything above this line ---

ohlp_ttheadlinestyle
textwin print "IQ-Trank"
ohlp_tttextbodystyle
textwin print "Ein teurer Trank aus dem Labor: Wer ihn trinkt, bekommt ein größeres Gehirn und kann mehr Erfahrung behalten. Jeder Trank hebt die Gehirngröße um $print:IQ_PLUS Prozentpunkte, auch über die Grenze des Spiels hinaus."

// ---- do not change anything below this line ---

textwin print "/p"
