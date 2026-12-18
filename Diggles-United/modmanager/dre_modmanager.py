# Diggles United: Uebergang (v1.0.15). Der Modmanager liegt jetzt in files/modmanager - diese Datei startet ihn nur
# (z. B. nach dem Update aus v1.0.14) und wird beim ersten Start mit dem alten Ordner nach alt/ verschoben.
import os, runpy, sys
neu = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "files", "modmanager")
neu = os.path.normpath(neu)
for d in ("modmanager", "mods", "karteneditor", "scripts"):
    p = os.path.normpath(os.path.join(neu, "..", d))
    if p not in sys.path: sys.path.insert(0, p)
os.chdir(neu)
sys.argv[0] = os.path.join(neu, "dre_modmanager.py")
runpy.run_path(sys.argv[0], run_name="__main__")
