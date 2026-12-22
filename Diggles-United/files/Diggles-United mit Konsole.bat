@echo off
rem Diggles United mit sichtbarem Konsolenfenster (Fehlersuche). Normal: "Diggles-United starten.bat" eine Ebene hoeher.
cd /d "%~dp0modmanager"
if not exist "%~dp0python\python.exe" goto ohne
"%~dp0python\python.exe" dre_modmanager.py & pause & goto :eof
:ohne
where /q py && (py dre_modmanager.py & pause & goto :eof)
where /q python && (python dre_modmanager.py & pause & goto :eof)
echo Python not found / Python nicht gefunden.
pause
