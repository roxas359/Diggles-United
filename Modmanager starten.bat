@echo off
rem Diggles United: Modmanager starten. Danach oeffnet sich http://127.0.0.1:8765 im Browser.
rem Dieses Fenster offen lassen, solange der Modmanager gebraucht wird (Schliessen beendet ihn).
cd /d "%~dp0modmanager"
where /q py && (py dre_modmanager.py & goto :eof)
where /q python && (python dre_modmanager.py & goto :eof)
echo Python wurde nicht gefunden. Bitte Python 3 installieren (python.org) und erneut starten.
pause
