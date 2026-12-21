@echo off
rem Diggles United: Modmanager starten. Danach oeffnet sich http://127.0.0.1:8765 im Browser.
rem Dieses Fenster offen lassen, solange der Modmanager gebraucht wird (Schliessen beendet ihn).
cd /d "%~dp0files\modmanager"
if not exist "%~dp0files\python\python.exe" goto ohne
"%~dp0files\python\python.exe" dre_modmanager.py & goto :eof
:ohne
where /q py && (py dre_modmanager.py & goto :eof)
where /q python && (python dre_modmanager.py & goto :eof)
echo Python was not found. Please unpack the ZIP again (folder files\python is missing) or install Python 3 (python.org).
echo Python wurde nicht gefunden. Bitte die ZIP neu entpacken (Ordner python fehlt) oder Python 3 installieren (python.org).
pause
