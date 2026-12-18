textwin clear
call /scripts/misc/onlinehelputils.tcl
ohlp_initstyle
textwin print "/(is10)/(ildata/gui/icons/IQ_Trank.tga)"

// ---- text starts here - do not change anything above this line ---

ohlp_ttheadlinestyle
textwin print "IQ Potion"
ohlp_tttextbodystyle
textwin print "An expensive potion from the laboratory: whoever drinks it gets a bigger brain and can keep more experience. Each potion raises the brain size by $print:IQ_PLUS percentage points, even beyond the limit of the game."

// ---- do not change anything below this line ---

textwin print "/p"
