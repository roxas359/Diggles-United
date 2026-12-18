call /scripts/misc/onlinehelputils.tcl
layout clear
ohlp_initstyle

// ---- do not change anything above this line ---

layout print "/(ac)/(fn4) Deathmatch /p"

layout print "/(ac,fn1)/p"
pickone {	"You have lost..."
			"You have failed..."
			"You have been defeated..."
			"That's it for you..."
			"Your mission has failed..."
			"It was all in vain..."
			"The vultures are already waiting..."
			"The hamsters eat the last one..."
			"You've hung up your pickaxe..."
		}
layout print "/p/p/(ac)/(iidata/gui/docpix/Deathmatch_l.tga)/p"

// ---- do not change anything below this line ---

layout print "/p"
